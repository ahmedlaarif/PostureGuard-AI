"""Named integration and unit tests for PostureGuard AI FastAPI backend."""

from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Coroutine, Dict, List, TypeVar

from fastapi import HTTPException, WebSocketDisconnect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main  # noqa: E402
from models import AlertIn, TelemetryIn  # noqa: E402

T = TypeVar("T")

_INITIAL_DB_ON_IMPORT = main.db


def _run_coro(coro: Coroutine[Any, Any, T]) -> T:
    """Execute a non-blocking coroutine deterministically without requiring OS sockets."""
    try:
        coro.send(None)
    except StopIteration as stop:
        return stop.value
    raise RuntimeError("Coroutine yielded unexpectedly during unit test.")


class _DummyWebSocket:
    """In-memory WebSocket double to verify live broadcasts and origin checks."""

    def __init__(self, origin: str | None = "http://localhost:5173") -> None:
        self.headers: Dict[str, str] = {"origin": origin} if origin is not None else {}
        self.accepted: bool = False
        self.closed_code: int | None = None
        self.messages: List[Dict[str, Any]] = []

    async def accept(self) -> None:
        self.accepted = True

    async def close(self, code: int = 1000) -> None:
        self.closed_code = code

    async def send_json(self, data: Dict[str, Any]) -> None:
        self.messages.append(data)

    async def receive_text(self) -> str:
        raise WebSocketDisconnect(code=1000)


def _with_isolated_db():
    """Context manager creating a clean temporary SQLite DB and resetting live state."""
    tmp_dir = tempfile.TemporaryDirectory()
    db_path = Path(tmp_dir.name) / "test_postureguard.db"
    main.init_db(db_path=db_path)
    main.live_state.update(
        {
            "state": "IDLE",
            "duration_seconds": 0.0,
            "neck_angle": 166.4,
            "back_angle": 172.1,
            "shoulder_tilt": 1.8,
            "visibility_ok": True,
            "sensor_connected": True,
            "good_posture_since": datetime.now(timezone.utc),
            "simulated_high_risk": False,
        }
    )
    return tmp_dir


def test_import_has_no_db_side_effect() -> None:
    """Importing backend.main must not instantiate or seed a SQLite file."""
    assert _INITIAL_DB_ON_IMPORT is None


def test_dashboard_seed() -> None:
    """Dashboard returns seeded child profile, silent alerts, and real elapsed duration."""
    with _with_isolated_db():
        dash = _run_coro(main.get_dashboard())
        assert dash.child_name == "Léo"
        assert dash.privacy_mode == "Aucune vidéo enregistrée ou stockée"
        assert len(dash.recent_alerts) >= 5
        assert dash.duration_seconds < 10.0  # Real elapsed time, never floored at 60s
        assert all(isinstance(a.duration_seconds, int) for a in dash.recent_alerts)


def test_trends_7d_30d_90d() -> None:
    """Trends endpoint computes daily posture scores for 7d, 30d, and 90d windows."""
    with _with_isolated_db():
        for period, expected_len in [("7d", 7), ("30d", 30), ("90d", 90)]:
            trends = _run_coro(main.get_trends(period=period))
            assert trends.period == period
            assert len(trends.daily_points) == expected_len
            assert 0 <= trends.posture_score <= 100
            if period == "7d":
                assert trends.posture_score == 78
                assert trends.score_delta == 5


def test_exercises_and_high_risk_flag() -> None:
    """Normal mode returns real computed score; demo preview requires POSTUREGUARD_DEMO=1."""
    prev_demo = os.environ.pop("POSTUREGUARD_DEMO", None)
    try:
        with _with_isolated_db():
            # Normal mode: real score (78), no fabricated high-risk preview
            ex_normal = _run_coro(main.get_exercises())
            assert len(ex_normal.exercises) == 5
            names = {e.english_name for e in ex_normal.exercises}
            assert {
                "Chin Tucks",
                "Cat-Cow Stretches",
                "Shoulder Rolls",
                "Wall Angels",
                "Child's Pose",
            }.issubset(names)
            assert ex_normal.current_score == 78
            assert ex_normal.demo_mode is False
            assert ex_normal.demo_preview is None

            # Demo endpoint must reject requests when POSTUREGUARD_DEMO != 1
            try:
                _run_coro(main.demo_exercises_preview())
                raise AssertionError("Expected HTTPException(403) when demo mode is off")
            except HTTPException as exc:
                assert exc.status_code == 403

            # With POSTUREGUARD_DEMO=1: preview endpoint works and /api/exercises keeps real score
            os.environ["POSTUREGUARD_DEMO"] = "1"
            preview = _run_coro(main.demo_exercises_preview())
            assert preview.high_risk is True
            assert preview.score == 44

            _run_coro(main.demo_toggle_high_risk(enabled=True))
            ex_demo = _run_coro(main.get_exercises())
            assert ex_demo.current_score == 78  # Real score preserved
            assert ex_demo.demo_mode is True
            assert ex_demo.demo_preview is not None
            assert ex_demo.demo_preview.high_risk is True
            assert ex_demo.demo_preview.score == 44
    finally:
        if prev_demo is None:
            os.environ.pop("POSTUREGUARD_DEMO", None)
        else:
            os.environ["POSTUREGUARD_DEMO"] = prev_demo


def test_alert_ingestion() -> None:
    """POST /api/alerts stores integer duration_seconds in SQLite and updates live state."""
    with _with_isolated_db():
        payload = AlertIn(
            status="bad_posture",
            duration_seconds=31,
            neck_angle=144.2,
            back_angle=158.0,
            shoulder_tilt=3.2,
            timestamp="2026-12-14T16:50:59Z",
            message="Mauvaise posture détectée pendant plus de 30 secondes",
        )
        result = _run_coro(main.ingest_alert(payload))
        assert result["ok"] is True
        assert result["alert"]["duration_seconds"] == 31
        assert result["alert"]["neck_angle"] == 144.2

        dash = _run_coro(main.get_dashboard())
        assert dash.state == "ALERT_SENT"
        assert dash.angles.neck_status == "risk"
        assert dash.angles.back_status == "risk"
        assert dash.recent_alerts[0].duration_seconds == 31


def test_websocket_broadcast() -> None:
    """Alert and telemetry ingestion broadcast live payloads to connected WebSocket clients."""
    with _with_isolated_db():
        dummy_ws = _DummyWebSocket()
        main.ws_manager.active_connections.add(dummy_ws)  # type: ignore[arg-type]
        try:
            _run_coro(
                main.ingest_alert(
                    AlertIn(
                        status="bad_posture",
                        duration_seconds=33,
                        neck_angle=143.0,
                        back_angle=159.0,
                        shoulder_tilt=2.5,
                        timestamp="2026-12-14T16:50:59Z",
                        message="Mauvaise posture détectée pendant plus de 30 secondes",
                    )
                )
            )
            _run_coro(
                main.ingest_telemetry(
                    TelemetryIn(
                        state="IDLE",
                        duration_seconds=0.0,
                        neck_angle=170.0,
                        back_angle=173.0,
                        shoulder_tilt=1.4,
                        visibility_ok=True,
                        timestamp="2026-12-14T16:51:20Z",
                    )
                )
            )
            assert len(dummy_ws.messages) == 2
            assert dummy_ws.messages[0]["type"] == "alert"
            assert dummy_ws.messages[0]["dashboard"]["state"] == "ALERT_SENT"
            assert dummy_ws.messages[1]["type"] == "telemetry"
            assert dummy_ws.messages[1]["dashboard"]["state"] == "IDLE"
        finally:
            main.ws_manager.active_connections.discard(dummy_ws)  # type: ignore[arg-type]


def test_telemetry_ingestion() -> None:
    """POST /api/telemetry updates live gauges and evaluates shared thresholds."""
    with _with_isolated_db():
        res = _run_coro(
            main.ingest_telemetry(
                TelemetryIn(
                    state="IDLE",
                    duration_seconds=0.0,
                    neck_angle=171.2,
                    back_angle=174.0,
                    shoulder_tilt=1.3,
                    visibility_ok=True,
                    timestamp="2026-12-14T16:51:20Z",
                )
            )
        )
        assert res == {"ok": True, "state": "IDLE"}
        dash = _run_coro(main.get_dashboard())
        assert dash.state == "IDLE"
        assert dash.angles.neck_angle == 171.2
        assert dash.angles.neck_status == "normal"
        assert dash.angles.back_status == "normal"
        assert dash.angles.tilt_status == "normal"


def test_websocket_rejects_unauthorised_origin() -> None:
    """WebSocket refuses connections with missing or disallowed Origin headers (code 1008)."""
    with _with_isolated_db():
        for bad_origin in ["https://evil.example", None]:
            ws = _DummyWebSocket(origin=bad_origin)
            _run_coro(main.websocket_live(ws))  # type: ignore[arg-type]
            assert ws.accepted is False
            assert ws.closed_code == 1008
            assert ws.messages == []
            assert ws not in main.ws_manager.active_connections


def test_websocket_accepts_allowed_origin() -> None:
    """WebSocket accepts connections from ALLOWED_CORS_ORIGINS and sends initial snapshot."""
    with _with_isolated_db():
        ws = _DummyWebSocket(origin="http://localhost:5173")
        _run_coro(main.websocket_live(ws))  # type: ignore[arg-type]
        assert ws.accepted is True
        assert ws.closed_code is None
        assert len(ws.messages) == 1
        assert ws.messages[0]["type"] == "snapshot"
        assert ws.messages[0]["dashboard"]["child_name"] == "Léo"


def test_allowed_origins_env_override() -> None:
    """POSTUREGUARD_ALLOWED_ORIGINS configures allowed origins without weakening defaults."""
    prev = os.environ.pop("POSTUREGUARD_ALLOWED_ORIGINS", None)
    try:
        assert main.get_allowed_origins() == [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
        # Wildcards are ignored and fall back to safe defaults
        os.environ["POSTUREGUARD_ALLOWED_ORIGINS"] = "*"
        assert main.get_allowed_origins() == main.DEFAULT_ALLOWED_ORIGINS

        # Vite preview origin can be explicitly added via env var
        os.environ["POSTUREGUARD_ALLOWED_ORIGINS"] = (
            "http://localhost:5173, http://localhost:4173/"
        )
        assert main.get_allowed_origins() == [
            "http://localhost:5173",
            "http://localhost:4173",
        ]
        with _with_isolated_db():
            ws_ok = _DummyWebSocket(origin="http://localhost:4173")
            _run_coro(main.websocket_live(ws_ok))  # type: ignore[arg-type]
            assert ws_ok.accepted is True
            assert ws_ok.closed_code is None

            ws_bad = _DummyWebSocket(origin="https://evil.example")
            _run_coro(main.websocket_live(ws_bad))  # type: ignore[arg-type]
            assert ws_bad.accepted is False
            assert ws_bad.closed_code == 1008
    finally:
        if prev is None:
            os.environ.pop("POSTUREGUARD_ALLOWED_ORIGINS", None)
        else:
            os.environ["POSTUREGUARD_ALLOWED_ORIGINS"] = prev


if __name__ == "__main__":
    for test_fn in [
        test_import_has_no_db_side_effect,
        test_dashboard_seed,
        test_trends_7d_30d_90d,
        test_exercises_and_high_risk_flag,
        test_alert_ingestion,
        test_websocket_broadcast,
        test_telemetry_ingestion,
        test_websocket_rejects_unauthorised_origin,
        test_websocket_accepts_allowed_origin,
        test_allowed_origins_env_override,
    ]:
        test_fn()
        print("PASS:", test_fn.__name__)
