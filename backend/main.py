"""PostureGuard AI — FastAPI Backend Server.

Endpoints:
  - POST /api/alerts              Ingest 30s confirmed alerts, persist in SQLite, broadcast via WS.
  - POST /api/telemetry           Accept live angle telemetry (zero video) & push to Dashboard.
  - GET  /api/dashboard           Current posture status, live angles, and Silent Alert Log.
  - GET  /api/trends?period=...   Compute daily scores S_d = (1 - B_d / T_d) * 100 & summaries.
  - GET  /api/exercises           Sample posture exercises + high-risk flag.
  - WS   /ws/live                 Real-time silent updates for Application Mère.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Literal, Optional, Set

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

_AI_EDGE_DIR = str(Path(__file__).resolve().parents[1] / "ai-edge")
if _AI_EDGE_DIR not in sys.path:
    sys.path.insert(0, _AI_EDGE_DIR)

from config import THRESHOLDS  # noqa: E402
from database import Database  # noqa: E402
from exercises_data import EXERCISES_CATALOG  # noqa: E402
from models import (  # noqa: E402
    AlertIn,
    AlertRecord,
    AlertSummary,
    DailyTrendPoint,
    DashboardResponse,
    DemoHighRiskPreview,
    ExerciseItem,
    ExercisesResponse,
    LiveAngles,
    MetricAverages,
    TelemetryIn,
    TrendsResponse,
)

DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def get_allowed_origins() -> List[str]:
    """Read allowed CORS/WebSocket origins from POSTUREGUARD_ALLOWED_ORIGINS.

    Defaults to the local Vite dev origins (http://localhost:5173 and
    http://127.0.0.1:5173). Wildcards ('*') are ignored to prevent opening CORS.
    """
    raw = os.getenv("POSTUREGUARD_ALLOWED_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_ALLOWED_ORIGINS)
    parsed = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    return parsed or list(DEFAULT_ALLOWED_ORIGINS)


ALLOWED_CORS_ORIGINS = get_allowed_origins()


def is_demo_mode() -> bool:
    """Return True only when POSTUREGUARD_DEMO=1 is explicitly set."""
    return os.getenv("POSTUREGUARD_DEMO", "").strip() == "1"


def _require_demo_mode() -> None:
    if not is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail="Demo endpoints are disabled. Set POSTUREGUARD_DEMO=1 to enable demo mode.",
        )


db: Optional[Database] = None


def init_db(db_path: Optional[str | Path] = None) -> Database:
    """Initialize the SQLite database (called at app startup, not on module import)."""
    global db
    db = Database(db_path=db_path)
    return db


def get_db() -> Database:
    """Return the active Database instance initialized at startup."""
    if db is None:
        raise RuntimeError(
            "Database is not initialized. Start the FastAPI app lifespan or call init_db()."
        )
    return db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="PostureGuard AI — Caregiver Backend",
    description="Privacy-first pediatric posture monitoring API (zero video storage).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class LiveConnectionManager:
    """Manages active WebSocket clients for /ws/live."""

    def __init__(self) -> None:
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)

    async def broadcast(self, message: Dict[str, Any]) -> None:
        stale: List[WebSocket] = []
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for conn in stale:
            self.disconnect(conn)


ws_manager = LiveConnectionManager()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


# In-memory live biometric snapshot (updated by /api/telemetry and /api/alerts)
live_state: Dict[str, Any] = {
    "state": "IDLE",
    "duration_seconds": 0.0,
    "neck_angle": 166.4,
    "back_angle": 172.1,
    "shoulder_tilt": 1.8,
    "visibility_ok": True,
    "sensor_connected": True,
    "last_updated": _utc_now_iso(),
    "good_posture_since": datetime.now(timezone.utc),
    "simulated_high_risk": False,
}


def _build_live_angles() -> LiveAngles:
    neck = round(float(live_state["neck_angle"]), 1)
    back = round(float(live_state["back_angle"]), 1)
    tilt = round(float(live_state["shoulder_tilt"]), 1)
    return LiveAngles(
        neck_angle=neck,
        back_angle=back,
        shoulder_tilt=tilt,
        neck_status="risk" if neck < THRESHOLDS.neck_min_angle else "normal",
        back_status="risk" if back < THRESHOLDS.back_min_angle else "normal",
        tilt_status="risk" if tilt > THRESHOLDS.shoulder_max_tilt else "normal",
    )


def _status_copy(state: str, duration_seconds: float) -> tuple[str, str]:
    alert_secs = int(THRESHOLDS.alert_duration_seconds)
    if state == "ALERT_SENT":
        return (
            f"Mauvaise posture confirmée — {alert_secs}s dépassées",
            "Alerte silencieuse enregistrée. Un rappel doux peut aider Léo à se redresser.",
        )
    if state == "COUNTING":
        return (
            "Posture à surveiller",
            f"Relâchement observé ({int(round(duration_seconds))}s / {alert_secs}s) — confirmation en cours.",
        )
    return (
        "Bonne Posture",
        "Alignement équilibré. Tout va bien pour Léo.",
    )


def build_dashboard_payload() -> DashboardResponse:
    active_db = get_db()
    state = live_state["state"]
    duration = float(live_state["duration_seconds"])
    if state == "IDLE":
        elapsed_good = (datetime.now(timezone.utc) - live_state["good_posture_since"]).total_seconds()
        duration = max(0.0, elapsed_good)

    label, subtitle = _status_copy(state, duration)
    recent_alerts = [AlertRecord(**row) for row in active_db.get_recent_alerts(limit=10)]

    return DashboardResponse(
        caregiver_name="Marie",
        child_name="Léo",
        child_age=10,
        sensor_connected=bool(live_state["sensor_connected"]),
        privacy_mode="Aucune vidéo enregistrée ou stockée",
        state=state,
        status_label=label,
        status_subtitle=subtitle,
        duration_seconds=round(duration, 1),
        visibility_ok=bool(live_state["visibility_ok"]),
        angles=_build_live_angles(),
        today_score=active_db.get_today_score(),
        recent_alerts=recent_alerts,
        last_updated=live_state["last_updated"],
    )


@app.get("/api/health")
async def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "postureguard-backend",
        "demo_mode": is_demo_mode(),
    }


@app.post("/api/alerts")
async def ingest_alert(payload: AlertIn) -> Dict[str, Any]:
    """Ingest a 30-second confirmed alert from /ai-edge, persist it, and push via WebSocket."""
    active_db = get_db()
    saved = active_db.insert_alert(
        status=payload.status,
        duration_seconds=payload.duration_seconds,
        neck_angle=payload.neck_angle,
        back_angle=payload.back_angle,
        shoulder_tilt=payload.shoulder_tilt,
        timestamp=payload.timestamp or _utc_now_iso(),
        message=payload.message,
    )

    live_state["state"] = "ALERT_SENT"
    live_state["duration_seconds"] = float(saved["duration_seconds"])
    live_state["neck_angle"] = saved["neck_angle"]
    live_state["back_angle"] = saved["back_angle"]
    live_state["shoulder_tilt"] = saved["shoulder_tilt"]
    live_state["visibility_ok"] = True
    live_state["sensor_connected"] = True
    live_state["last_updated"] = _utc_now_iso()

    dashboard_snapshot = build_dashboard_payload().model_dump()
    await ws_manager.broadcast(
        {
            "type": "alert",
            "alert": saved,
            "dashboard": dashboard_snapshot,
        }
    )
    return {"ok": True, "alert": saved}


@app.post("/api/telemetry")
async def ingest_telemetry(payload: TelemetryIn) -> Dict[str, Any]:
    """Accept live privacy-safe angle telemetry (without video) and push real-time gauge updates."""
    active_db = get_db()
    prev_state = live_state["state"]
    live_state["state"] = payload.state
    live_state["duration_seconds"] = round(float(payload.duration_seconds), 1)
    live_state["neck_angle"] = round(float(payload.neck_angle), 1)
    live_state["back_angle"] = round(float(payload.back_angle), 1)
    live_state["shoulder_tilt"] = round(float(payload.shoulder_tilt), 1)
    live_state["visibility_ok"] = bool(payload.visibility_ok)
    live_state["sensor_connected"] = True
    live_state["last_updated"] = payload.timestamp or _utc_now_iso()

    if payload.state == "IDLE" and prev_state != "IDLE":
        live_state["good_posture_since"] = datetime.now(timezone.utc)

    is_bad = (
        payload.neck_angle < THRESHOLDS.neck_min_angle
        or payload.back_angle < THRESHOLDS.back_min_angle
        or payload.shoulder_tilt > THRESHOLDS.shoulder_max_tilt
    )
    if payload.visibility_ok:
        active_db.record_telemetry_sample(
            neck_angle=payload.neck_angle,
            back_angle=payload.back_angle,
            shoulder_tilt=payload.shoulder_tilt,
            is_bad=is_bad,
            sample_seconds=1.0,
        )

    dashboard_snapshot = build_dashboard_payload().model_dump()
    await ws_manager.broadcast(
        {
            "type": "telemetry",
            "dashboard": dashboard_snapshot,
        }
    )
    return {"ok": True, "state": payload.state}


@app.get("/api/dashboard", response_model=DashboardResponse)
async def get_dashboard() -> DashboardResponse:
    """Return current posture status, latest biometric angles, and recent Silent Alert Log."""
    return build_dashboard_payload()


def _compute_daily_score(row: Dict[str, Any]) -> int:
    total = max(float(row["total_seconds"]), 1.0)
    bad = min(float(row["bad_seconds"]), total)
    return int(round((1.0 - bad / total) * 100.0))


@app.get("/api/trends", response_model=TrendsResponse)
async def get_trends(
    period: Literal["7d", "30d", "90d"] = Query(default="7d"),
) -> TrendsResponse:
    """Compute daily posture scores S_d = (1 - B_d / T_d) * 100 and aggregated summaries."""
    active_db = get_db()
    days = {"7d": 7, "30d": 30, "90d": 90}[period]
    window_rows = active_db.get_daily_stats(days * 2)

    current_rows = window_rows[-days:] if len(window_rows) >= days else window_rows
    previous_rows = (
        window_rows[:-days] if len(window_rows) > days else current_rows
    )

    daily_points: List[DailyTrendPoint] = []
    for row in current_rows:
        total_h = round(float(row["total_seconds"]) / 3600.0, 2)
        bad_h = round(float(row["bad_seconds"]) / 3600.0, 2)
        good_h = round(max(0.0, total_h - bad_h), 2)
        daily_points.append(
            DailyTrendPoint(
                date=row["date"],
                label=Database.format_date_label(row["date"], period),
                score=_compute_daily_score(row),
                good_hours=good_h,
                bad_hours=bad_h,
                total_hours=total_h,
                alert_count=int(row["alert_count"]),
                avg_neck_angle=round(float(row["avg_neck_angle"]), 1),
                avg_back_angle=round(float(row["avg_back_angle"]), 1),
                avg_shoulder_tilt=round(float(row["avg_shoulder_tilt"]), 1),
            )
        )

    n = max(len(daily_points), 1)
    posture_score = int(round(sum(p.score for p in daily_points) / n))
    prev_score = int(
        round(sum(_compute_daily_score(r) for r in previous_rows) / max(len(previous_rows), 1))
    )
    score_delta = posture_score - prev_score

    averages = MetricAverages(
        neck_angle=round(sum(p.avg_neck_angle for p in daily_points) / n, 1),
        back_angle=round(sum(p.avg_back_angle for p in daily_points) / n, 1),
        shoulder_tilt=round(sum(p.avg_shoulder_tilt for p in daily_points) / n, 1),
    )

    good_hours_avg = round(sum(p.good_hours for p in daily_points) / n, 1)
    bad_hours_avg = round(sum(p.bad_hours for p in daily_points) / n, 1)
    total_avg = max(good_hours_avg + bad_hours_avg, 0.1)
    good_percentage = int(round((good_hours_avg / total_avg) * 100))

    total_alerts = sum(p.alert_count for p in daily_points)
    recent_alerts = active_db.get_recent_alerts(limit=30)
    avg_alert_dur = (
        int(round(sum(a["duration_seconds"] for a in recent_alerts) / len(recent_alerts)))
        if recent_alerts
        else int(THRESHOLDS.alert_duration_seconds)
    )

    area_counts = {"neck": 0, "kyphosis": 0, "tilt": 0}
    for a in recent_alerts:
        for p_key in area_counts:
            if p_key in (a.get("pathology") or ""):
                area_counts[p_key] += 1

    primary_key = max(area_counts, key=lambda k: area_counts[k])
    primary_labels = {
        "neck": "Zone cervicale (tête penchée)",
        "kyphosis": "Haut du dos (cyphose)",
        "tilt": "Symétrie des épaules",
    }

    if posture_score >= 70:
        note = "Très belle progression : Léo maintient une posture équilibrée la majorité du temps."
    elif posture_score >= 50:
        note = "Posture encourageante avec quelques moments de fatigue en fin de journée."
    else:
        note = "Plusieurs épisodes prolongés détectés : des exercices doux et un bilan kiné sont recommandés."

    return TrendsResponse(
        period=period,
        posture_score=posture_score,
        score_delta=score_delta,
        daily_points=daily_points,
        averages=averages,
        good_hours_avg=good_hours_avg,
        bad_hours_avg=bad_hours_avg,
        good_percentage=good_percentage,
        alert_summary=AlertSummary(
            total_alerts=total_alerts,
            avg_duration_seconds=avg_alert_dur,
            primary_area=primary_labels[primary_key],
            reassuring_note=note,
        ),
    )


@app.get("/api/exercises", response_model=ExercisesResponse)
async def get_exercises() -> ExercisesResponse:
    """Return sample posture exercises mapped to detected posture areas.

    Always returns the real computed score and risk status. Demo high-risk
    previews are only attached in a separate ``demo_preview`` field when
    ``POSTUREGUARD_DEMO=1`` is set.
    """
    active_db = get_db()
    last_7 = active_db.get_daily_stats(7)
    n = max(len(last_7), 1)
    avg_score = int(round(sum(_compute_daily_score(r) for r in last_7) / n))
    avg_back = round(sum(float(r["avg_back_angle"]) for r in last_7) / n, 1)

    recent_alerts = active_db.get_recent_alerts(limit=15)
    kyphosis_alerts = sum(1 for a in recent_alerts if "kyphosis" in (a.get("pathology") or ""))
    chronic_kyphosis = avg_back < THRESHOLDS.back_min_angle or kyphosis_alerts >= 6

    detected: List[str] = []
    if live_state["neck_angle"] < THRESHOLDS.neck_min_angle or any(
        "neck" in (a.get("pathology") or "") for a in recent_alerts[:5]
    ):
        detected.append("neck")
    if live_state["back_angle"] < THRESHOLDS.back_min_angle or any(
        "kyphosis" in (a.get("pathology") or "") for a in recent_alerts[:5]
    ):
        detected.append("kyphosis")
    if live_state["shoulder_tilt"] > THRESHOLDS.shoulder_max_tilt or any(
        "tilt" in (a.get("pathology") or "") for a in recent_alerts[:5]
    ):
        detected.append("tilt")

    high_risk = avg_score < 50 or chronic_kyphosis

    risk_reason: Optional[str] = None
    if high_risk:
        if avg_score < 50 and chronic_kyphosis:
            risk_reason = (
                f"Score postural hebdomadaire à {avg_score}/100 et signes répétés "
                f"de dos arrondi (< {int(THRESHOLDS.back_min_angle)}°). Un bilan préventif "
                "avec un professionnel est conseillé."
            )
        elif avg_score < 50:
            risk_reason = (
                f"Le score postural est descendu à {avg_score}/100. Un avis doux "
                "d'un professionnel peut accompagner Léo sereinement."
            )
        else:
            risk_reason = (
                f"Des épisodes récurrents de dos arrondi (< {int(THRESHOLDS.back_min_angle)}°) "
                "ont été observés. Un accompagnement préventif est recommandé."
            )

    demo_enabled = is_demo_mode()
    demo_preview: Optional[DemoHighRiskPreview] = None
    if demo_enabled and bool(live_state["simulated_high_risk"]):
        demo_preview = DemoHighRiskPreview(
            high_risk=True,
            score=44,
            risk_reason=(
                "Aperçu démo (POSTUREGUARD_DEMO=1) : score simulé à 44/100 et signes "
                f"répétés de dos arrondi (< {int(THRESHOLDS.back_min_angle)}°). "
                "Un bilan préventif est conseillé."
            ),
        )

    exercises: List[ExerciseItem] = []
    for item in EXERCISES_CATALOG:
        item_pathologies = list(item["pathologies"])  # type: ignore[arg-type]
        is_recommended = bool(set(item_pathologies) & set(detected)) or (
            chronic_kyphosis and "kyphosis" in item_pathologies
        )
        exercises.append(
            ExerciseItem(
                id=str(item["id"]),
                title=str(item["title"]),
                english_name=str(item["english_name"]),
                icon=str(item["icon"]),
                target_muscles=list(item["target_muscles"]),  # type: ignore[arg-type]
                pathologies=item_pathologies,
                duration=str(item["duration"]),
                difficulty=item["difficulty"],  # type: ignore[arg-type]
                recommended=is_recommended,
                clinical_rationale=str(item["clinical_rationale"]),
                steps=list(item["steps"]),  # type: ignore[arg-type]
            )
        )

    exercises.sort(key=lambda e: (not e.recommended))

    return ExercisesResponse(
        high_risk=high_risk,
        risk_reason=risk_reason,
        current_score=avg_score,
        chronic_kyphosis_detected=chronic_kyphosis,
        detected_pathologies=detected,
        demo_mode=demo_enabled,
        demo_preview=demo_preview,
        exercises=exercises,
    )


@app.get("/api/demo/exercises-preview", response_model=DemoHighRiskPreview)
async def demo_exercises_preview() -> DemoHighRiskPreview:
    """Return a fabricated high-risk preview payload only when POSTUREGUARD_DEMO=1."""
    _require_demo_mode()
    return DemoHighRiskPreview(
        high_risk=True,
        score=44,
        risk_reason=(
            "Aperçu démo (POSTUREGUARD_DEMO=1) : score simulé à 44/100 et signes "
            f"répétés de dos arrondi (< {int(THRESHOLDS.back_min_angle)}°). "
            "Un bilan préventif est conseillé."
        ),
    )


@app.post("/api/demo/simulate-alert")
async def demo_simulate_alert() -> Dict[str, Any]:
    """Trigger a simulated 30s silent alert (requires POSTUREGUARD_DEMO=1)."""
    _require_demo_mode()
    sample = AlertIn(
        status="bad_posture",
        duration_seconds=31,
        neck_angle=144.2,
        back_angle=158.0,
        shoulder_tilt=3.2,
        timestamp=_utc_now_iso(),
        message="Mauvaise posture détectée pendant plus de 30 secondes",
    )
    return await ingest_alert(sample)


@app.post("/api/demo/reset-good")
async def demo_reset_good() -> Dict[str, Any]:
    """Restore calm upright posture state (requires POSTUREGUARD_DEMO=1)."""
    _require_demo_mode()
    sample = TelemetryIn(
        state="IDLE",
        duration_seconds=0.0,
        neck_angle=168.5,
        back_angle=173.4,
        shoulder_tilt=1.5,
        visibility_ok=True,
        timestamp=_utc_now_iso(),
    )
    return await ingest_telemetry(sample)


@app.post("/api/demo/toggle-high-risk")
async def demo_toggle_high_risk(enabled: bool = Query(...)) -> Dict[str, Any]:
    """Toggle high-risk banner preview state (requires POSTUREGUARD_DEMO=1)."""
    _require_demo_mode()
    live_state["simulated_high_risk"] = enabled
    return {"ok": True, "simulated_high_risk": enabled}


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket) -> None:
    """Real-time WebSocket stream pushing silent alerts & angle updates to Application Mère."""
    origin = websocket.headers.get("origin")
    if not origin or origin.rstrip("/") not in get_allowed_origins():
        await websocket.close(code=1008)
        return

    await ws_manager.connect(websocket)
    try:
        await websocket.send_json(
            {
                "type": "snapshot",
                "dashboard": build_dashboard_payload().model_dump(),
            }
        )
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
