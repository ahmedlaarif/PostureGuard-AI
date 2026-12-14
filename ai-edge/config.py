"""PostureGuard AI — Edge Pipeline Configuration & Demonstration Thresholds."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PostureThresholds:
    """Demonstration posture thresholds (in degrees) and timing rules (not clinically validated)."""

    neck_min_angle: float = 150.0        # < 150° => Bad Posture (forward head)
    back_min_angle: float = 165.0        # < 165° => Bad Posture (kyphosis / slouch)
    shoulder_max_tilt: float = 5.0       # > 5°   => Shoulder Asymmetry Risk
    min_landmark_visibility: float = 0.5 # Visibility Gate cutoff
    alert_duration_seconds: float = 30.0 # The 30-Second Golden Rule


# MediaPipe Pose landmark indices for the 6 monitored anatomical points
LANDMARK_INDICES = {
    "left_ear": 7,
    "right_ear": 8,
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_hip": 23,
    "right_hip": 24,
}

DEFAULT_BACKEND_URL = "http://localhost:8000"
TARGET_FPS = 20
TELEMETRY_INTERVAL_SECONDS = 1.0
THRESHOLDS = PostureThresholds()
