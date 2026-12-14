"""PostureGuard AI — Deterministic Persistence Engine (The 30-Second Golden Rule).

Implements a deterministic Finite State Machine:
  - IDLE: Good posture (timer = 0).
  - COUNTING: Bad posture detected, accumulating continuous duration.
  - ALERT_SENT: Bad posture sustained >= 30s; silent JSON alert dispatched.

When a frame fails the Visibility Gate (metrics is None), the FSM holds its
current state and timer unchanged to prevent false alerts or premature resets.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import time
from typing import Callable, Dict, Optional

import requests

from angles import PostureMetrics
from config import DEFAULT_BACKEND_URL, THRESHOLDS


class PostureState(str, Enum):
    IDLE = "IDLE"
    COUNTING = "COUNTING"
    ALERT_SENT = "ALERT_SENT"


@dataclass(frozen=True)
class PersistenceUpdate:
    """Result returned on each processed frame."""

    state: PostureState
    duration_seconds: float
    alert_triggered: bool
    alert_payload: Optional[Dict[str, object]]
    visibility_ok: bool


class PersistenceManager:
    """Deterministic FSM enforcing the 30-second bad posture persistence rule."""

    ALERT_DURATION_SECONDS: float = THRESHOLDS.alert_duration_seconds

    def __init__(
        self,
        alert_duration_seconds: float = ALERT_DURATION_SECONDS,
        backend_url: str = DEFAULT_BACKEND_URL,
        clock: Callable[[], float] = time.monotonic,
        http_timeout: float = 3.0,
    ) -> None:
        self.alert_duration_seconds = float(alert_duration_seconds)
        self.backend_url = backend_url.rstrip("/")
        self._clock = clock
        self.http_timeout = http_timeout

        self.state: PostureState = PostureState.IDLE
        self._last_valid_time: Optional[float] = None
        self._accumulated_duration: float = 0.0
        self._alert_dispatched: bool = False

    @staticmethod
    def build_alert_payload(
        metrics: PostureMetrics,
        duration_seconds: float,
    ) -> Dict[str, object]:
        """Construct the privacy-first JSON alert payload (zero media data)."""
        rounded_seconds = max(int(round(duration_seconds)), int(THRESHOLDS.alert_duration_seconds))
        return {
            "status": "bad_posture",
            "duration_seconds": rounded_seconds,
            "neck_angle": round(metrics.neck_angle, 1),
            "back_angle": round(metrics.back_angle, 1),
            "shoulder_tilt": round(metrics.shoulder_tilt, 1),
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "message": "Mauvaise posture détectée pendant plus de 30 secondes",
        }

    def update(self, metrics: Optional[PostureMetrics]) -> PersistenceUpdate:
        """Advance the FSM using the latest frame metrics.

        Args:
            metrics: Computed PostureMetrics, or ``None`` if frame was rejected
                by the Visibility Gate.
        """
        now = self._clock()

        # Visibility Gate rejection: hold timer and state completely unchanged
        if metrics is None:
            self._last_valid_time = None
            return PersistenceUpdate(
                state=self.state,
                duration_seconds=round(self._accumulated_duration, 1),
                alert_triggered=False,
                alert_payload=None,
                visibility_ok=False,
            )

        # Good posture: immediate reset to IDLE
        if not metrics.is_bad_posture:
            self.state = PostureState.IDLE
            self._last_valid_time = None
            self._accumulated_duration = 0.0
            self._alert_dispatched = False
            return PersistenceUpdate(
                state=self.state,
                duration_seconds=0.0,
                alert_triggered=False,
                alert_payload=None,
                visibility_ok=True,
            )

        # Bad posture branch
        if self.state == PostureState.IDLE:
            self.state = PostureState.COUNTING
            self._last_valid_time = now
            self._accumulated_duration = 0.0
            self._alert_dispatched = False
            return PersistenceUpdate(
                state=self.state,
                duration_seconds=0.0,
                alert_triggered=False,
                alert_payload=None,
                visibility_ok=True,
            )

        if self._last_valid_time is not None:
            self._accumulated_duration += max(0.0, now - self._last_valid_time)
        self._last_valid_time = now
        elapsed = self._accumulated_duration

        if self.state == PostureState.COUNTING and elapsed >= self.alert_duration_seconds:
            self.state = PostureState.ALERT_SENT
            payload = self.build_alert_payload(metrics, elapsed)
            self._alert_dispatched = True
            return PersistenceUpdate(
                state=self.state,
                duration_seconds=round(elapsed, 1),
                alert_triggered=True,
                alert_payload=payload,
                visibility_ok=True,
            )

        return PersistenceUpdate(
            state=self.state,
            duration_seconds=round(elapsed, 1),
            alert_triggered=False,
            alert_payload=None,
            visibility_ok=True,
        )

    def send_alert(self, payload: Dict[str, object]) -> bool:
        """Dispatch silent JSON alert payload to ``POST /api/alerts``."""
        try:
            response = requests.post(
                f"{self.backend_url}/api/alerts",
                json=payload,
                timeout=self.http_timeout,
            )
            response.raise_for_status()
            return True
        except requests.RequestException as exc:
            print(f"[AI-Edge] Warning: Failed to deliver alert to backend: {exc}")
            return False

    def send_telemetry(
        self,
        metrics: Optional[PostureMetrics],
        update: PersistenceUpdate,
    ) -> bool:
        """Send live privacy-safe angle telemetry (zero video) to ``POST /api/telemetry``."""
        if metrics is None:
            return False

        payload = {
            "state": update.state.value,
            "duration_seconds": round(update.duration_seconds, 1),
            "neck_angle": round(metrics.neck_angle, 1),
            "back_angle": round(metrics.back_angle, 1),
            "shoulder_tilt": round(metrics.shoulder_tilt, 1),
            "visibility_ok": update.visibility_ok,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        try:
            response = requests.post(
                f"{self.backend_url}/api/telemetry",
                json=payload,
                timeout=self.http_timeout,
            )
            response.raise_for_status()
            return True
        except requests.RequestException:
            return False
