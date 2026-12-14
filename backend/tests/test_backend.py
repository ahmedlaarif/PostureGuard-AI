"""Integration tests for PostureGuard AI FastAPI backend."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

import httpx

# Use an isolated temporary database for tests
TEST_DB = Path(__file__).resolve().parent / "test_postureguard.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["POSTUREGUARD_DB_PATH"] = str(TEST_DB)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app, ws_manager  # noqa: E402


class _DummyWebSocket:
    """In-memory WebSocket double to verify live broadcasts deterministically."""

    def __init__(self) -> None:
        self.messages: List[Dict[str, Any]] = []

    async def send_json(self, data: Dict[str, Any]) -> None:
        self.messages.append(data)


async def _run_all_async() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Dashboard seeded out of the box
        res = await client.get("/api/dashboard")
        assert res.status_code == 200
        body = res.json()
        assert body["child_name"] == "Léo"
        assert body["privacy_mode"] == "Aucune vidéo enregistrée ou stockée"
        assert len(body["recent_alerts"]) >= 5

        # 2. Trends 7d / 30d / 90d & daily posture score formula
        for period, expected_len in [("7d", 7), ("30d", 30), ("90d", 90)]:
            res = await client.get(f"/api/trends?period={period}")
            assert res.status_code == 200
            tbody = res.json()
            assert tbody["period"] == period
            assert len(tbody["daily_points"]) == expected_len
            assert 0 <= tbody["posture_score"] <= 100
            if period == "7d":
                assert tbody["posture_score"] == 78
                assert tbody["score_delta"] == 5

        # 3. Nurse-curated exercises & conditional high-risk flag
        res = await client.get("/api/exercises")
        assert res.status_code == 200
        ebody = res.json()
        assert len(ebody["exercises"]) == 5
        names = {e["english_name"] for e in ebody["exercises"]}
        assert {
            "Chin Tucks",
            "Cat-Cow Stretches",
            "Shoulder Rolls",
            "Wall Angels",
            "Child's Pose",
        }.issubset(names)

        res_hr = await client.get("/api/exercises?simulate_high_risk=true")
        assert res_hr.status_code == 200
        assert res_hr.json()["high_risk"] is True
        assert res_hr.json()["risk_reason"] is not None

        # 4. Alert ingestion + WebSocket live push
        dummy_ws = _DummyWebSocket()
        ws_manager.active_connections.add(dummy_ws)  # type: ignore[arg-type]
        try:
            payload = {
                "status": "bad_posture",
                "duration": "31s",
                "neck_angle": 144.2,
                "back_angle": 158.0,
                "shoulder_tilt": 3.2,
                "timestamp": "2026-12-14T16:50:59Z",
                "message": "Mauvaise posture détectée pendant plus de 30 secondes",
            }
            post_res = await client.post("/api/alerts", json=payload)
            assert post_res.status_code == 200
            assert len(dummy_ws.messages) == 1
            ws_msg = dummy_ws.messages[0]
            assert ws_msg["type"] == "alert"
            assert ws_msg["alert"]["neck_angle"] == 144.2
            assert ws_msg["dashboard"]["state"] == "ALERT_SENT"

            # 5. Live telemetry updates Dashboard & broadcasts
            tel = {
                "state": "IDLE",
                "duration_seconds": 0.0,
                "neck_angle": 171.2,
                "back_angle": 174.0,
                "shoulder_tilt": 1.3,
                "visibility_ok": True,
                "timestamp": "2026-12-14T16:51:20Z",
            }
            res_tel = await client.post("/api/telemetry", json=tel)
            assert res_tel.status_code == 200
            dash = (await client.get("/api/dashboard")).json()
            assert dash["state"] == "IDLE"
            assert dash["angles"]["neck_angle"] == 171.2
            assert dash["angles"]["neck_status"] == "normal"
            assert len(dummy_ws.messages) == 2
            assert dummy_ws.messages[1]["type"] == "telemetry"
        finally:
            ws_manager.active_connections.discard(dummy_ws)  # type: ignore[arg-type]


def test_backend_end_to_end() -> None:
    asyncio.run(_run_all_async())


if __name__ == "__main__":
    test_backend_end_to_end()
    print("ALL BACKEND TESTS PASSED!")
    if TEST_DB.exists():
        TEST_DB.unlink()
