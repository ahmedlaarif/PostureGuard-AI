"""PostureGuard AI — MediaPipe Pose Vision Pipeline with Strict Privacy-by-Design.

Processes frames strictly in RAM without saving, buffering, or streaming video.
Only the 6 required anatomical landmarks pass through the Visibility Gate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import numpy as np

from config import LANDMARK_INDICES, THRESHOLDS

try:
    import cv2
except ImportError:  # pragma: no cover - optional when running headless mock tests
    cv2 = None  # type: ignore[assignment]

try:
    import mediapipe as mp
except ImportError:  # pragma: no cover - optional when running --mock without mediapipe
    mp = None  # type: ignore[assignment]

Point2D = Tuple[float, float]


@dataclass(frozen=True)
class PoseFrameResult:
    """Validated landmark coordinates extracted from a single camera frame."""

    points: Dict[str, Point2D]
    visibilities: Dict[str, float]


class PosePipeline:
    """Edge pose estimator wrapping ``mediapipe.solutions.pose``.

    Extracts 6 anatomical landmarks:
      - Left/Right Ears (7, 8)
      - Left/Right Shoulders (11, 12)
      - Left/Right Hips (23, 24)

    Visibility Gate:
      If ANY of the 6 landmarks has ``visibility < 0.5``, the entire frame is
      rejected (returns ``None``) so downstream persistence logic holds its
      timer unchanged.
    """

    def __init__(
        self,
        min_visibility: float = THRESHOLDS.min_landmark_visibility,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        if mp is None or cv2 is None:
            raise RuntimeError(
                "MediaPipe and OpenCV are required for webcam inference. "
                "Install dependencies with `pip install -r requirements.txt` "
                "or launch with `--mock`."
            )

        self.min_visibility = min_visibility
        self._mp_pose = mp.solutions.pose
        self._pose = self._mp_pose.Pose(
            static_image_mode=False,
            model_complexity=model_complexity,
            smooth_landmarks=True,
            enable_segmentation=False,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

    @staticmethod
    def filter_landmarks_with_gate(
        raw_landmarks: Dict[str, Tuple[float, float, float]],
        min_visibility: float = THRESHOLDS.min_landmark_visibility,
    ) -> Optional[PoseFrameResult]:
        """Apply the strict Visibility Gate to the 6 anatomical landmarks.

        Args:
            raw_landmarks: Mapping of landmark name -> (x, y, visibility).
            min_visibility: Minimum visibility score required for every landmark.

        Returns:
            PoseFrameResult if all 6 landmarks meet visibility >= min_visibility;
            otherwise ``None``.
        """
        points: Dict[str, Point2D] = {}
        visibilities: Dict[str, float] = {}

        for name in LANDMARK_INDICES:
            if name not in raw_landmarks:
                return None
            x, y, vis = raw_landmarks[name]
            if vis < min_visibility:
                return None
            points[name] = (float(x), float(y))
            visibilities[name] = float(vis)

        return PoseFrameResult(points=points, visibilities=visibilities)

    def process_frame(self, bgr_frame: np.ndarray) -> Optional[PoseFrameResult]:
        """Run MediaPipe Pose on a BGR OpenCV frame (in-memory only).

        Returns ``None`` if no person is detected or if any of the 6 tracked
        landmarks fails the Visibility Gate (``visibility < 0.5``).
        """
        rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
        rgb_frame.flags.writeable = False
        results = self._pose.process(rgb_frame)
        rgb_frame.flags.writeable = True

        if not results.pose_landmarks:
            return None

        lm_list = results.pose_landmarks.landmark
        raw_landmarks: Dict[str, Tuple[float, float, float]] = {}
        for name, idx in LANDMARK_INDICES.items():
            lm = lm_list[idx]
            raw_landmarks[name] = (lm.x, lm.y, lm.visibility)

        return self.filter_landmarks_with_gate(
            raw_landmarks=raw_landmarks,
            min_visibility=self.min_visibility,
        )

    def close(self) -> None:
        """Release MediaPipe resources."""
        if self._pose is not None:
            self._pose.close()

    def __enter__(self) -> "PosePipeline":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
