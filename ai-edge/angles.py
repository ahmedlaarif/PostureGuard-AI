"""PostureGuard AI — Biomechanical Angle Calculator.

Computes bilateral neck flexion, dorsal kyphosis/back alignment, and shoulder
asymmetry tilt from the 6 tracked anatomical landmarks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np

from config import THRESHOLDS, ClinicalThresholds

Point2D = Tuple[float, float]


@dataclass(frozen=True)
class PostureMetrics:
    """Computed postural angles and clinical threshold evaluations."""

    neck_angle: float
    back_angle: float
    shoulder_tilt: float
    neck_bad: bool
    back_bad: bool
    tilt_risk: bool

    @property
    def is_bad_posture(self) -> bool:
        """True if any clinical threshold is breached."""
        return self.neck_bad or self.back_bad or self.tilt_risk

    @property
    def detected_issues(self) -> list[str]:
        issues: list[str] = []
        if self.neck_bad:
            issues.append("neck")
        if self.back_bad:
            issues.append("kyphosis")
        if self.tilt_risk:
            issues.append("tilt")
        return issues

    def to_dict(self) -> Dict[str, object]:
        return {
            "neck_angle": round(self.neck_angle, 1),
            "back_angle": round(self.back_angle, 1),
            "shoulder_tilt": round(self.shoulder_tilt, 1),
            "is_bad_posture": self.is_bad_posture,
            "neck_bad": self.neck_bad,
            "back_bad": self.back_bad,
            "tilt_risk": self.tilt_risk,
            "issues": self.detected_issues,
        }


class AngleCalculator:
    """Calculates pediatric posture metrics from 2D normalized image landmarks.

    Coordinate convention:
    MediaPipe provides normalized image coordinates where ``x`` increases to the
    right and ``y`` increases downward. Converting to Cartesian coordinates
    (``y_cart = -y_img``) ensures that an upright ear-to-shoulder vector
    ``v = P_shoulder - P_ear`` points straight down ``(0, -1)`` so its angle
    against the upward vertical axis ``y_hat = (0, 1)`` is ``180.0°``.
    Slouching or forward head tilt decreases the angle below ``180°``:
      - Neck Angle < 150° -> Bad Posture
      - Back / Kyphosis Angle < 165° -> Bad Posture
      - Shoulder Tilt > 5° -> Asymmetry Risk
    """

    VERTICAL_AXIS = np.array([0.0, 1.0], dtype=np.float64)

    def __init__(self, thresholds: ClinicalThresholds = THRESHOLDS) -> None:
        self.thresholds = thresholds

    @staticmethod
    def _to_cartesian(point: Point2D) -> np.ndarray:
        """Convert image-space (x, y_down) to Cartesian (x, y_up)."""
        return np.array([float(point[0]), -float(point[1])], dtype=np.float64)

    @classmethod
    def angle_with_vertical(cls, upper: Point2D, lower: Point2D) -> float:
        """Compute angle (in degrees) between vector (P_lower - P_upper) and vertical (0, 1).

        Returns ~180° when perfectly upright and decreases with forward/lateral lean.
        """
        p_upper = cls._to_cartesian(upper)
        p_lower = cls._to_cartesian(lower)
        vec = p_lower - p_upper
        norm = float(np.linalg.norm(vec))
        if norm < 1e-8:
            return 180.0

        cos_theta = float(np.dot(vec, cls.VERTICAL_AXIS) / norm)
        cos_theta = float(np.clip(cos_theta, -1.0, 1.0))
        return float(np.degrees(np.arccos(cos_theta)))

    @classmethod
    def compute_neck_angle(
        cls,
        left_ear: Point2D,
        right_ear: Point2D,
        left_shoulder: Point2D,
        right_shoulder: Point2D,
    ) -> float:
        """Bilateral average Neck Angle (theta_neck) between ear-to-shoulder vector and vertical."""
        left_angle = cls.angle_with_vertical(left_ear, left_shoulder)
        right_angle = cls.angle_with_vertical(right_ear, right_shoulder)
        return round((left_angle + right_angle) / 2.0, 1)

    @classmethod
    def compute_back_angle(
        cls,
        left_shoulder: Point2D,
        right_shoulder: Point2D,
        left_hip: Point2D,
        right_hip: Point2D,
    ) -> float:
        """Bilateral average Kyphosis/Back Angle (theta_back) between shoulder-to-hip vector and vertical."""
        left_angle = cls.angle_with_vertical(left_shoulder, left_hip)
        right_angle = cls.angle_with_vertical(right_shoulder, right_hip)
        return round((left_angle + right_angle) / 2.0, 1)

    @staticmethod
    def compute_shoulder_tilt(left_shoulder: Point2D, right_shoulder: Point2D) -> float:
        """Angular deviation (in degrees) of the inter-shoulder line from horizontal."""
        dx = abs(float(right_shoulder[0]) - float(left_shoulder[0]))
        dy = abs(float(right_shoulder[1]) - float(left_shoulder[1]))
        if dx < 1e-8 and dy < 1e-8:
            return 0.0
        tilt_rad = np.arctan2(dy, max(dx, 1e-8))
        return round(float(np.degrees(tilt_rad)), 1)

    def evaluate(self, landmarks: Dict[str, Point2D]) -> PostureMetrics:
        """Evaluate all 3 clinical posture metrics from the 6 anatomical points."""
        neck_angle = self.compute_neck_angle(
            left_ear=landmarks["left_ear"],
            right_ear=landmarks["right_ear"],
            left_shoulder=landmarks["left_shoulder"],
            right_shoulder=landmarks["right_shoulder"],
        )
        back_angle = self.compute_back_angle(
            left_shoulder=landmarks["left_shoulder"],
            right_shoulder=landmarks["right_shoulder"],
            left_hip=landmarks["left_hip"],
            right_hip=landmarks["right_hip"],
        )
        shoulder_tilt = self.compute_shoulder_tilt(
            left_shoulder=landmarks["left_shoulder"],
            right_shoulder=landmarks["right_shoulder"],
        )

        return PostureMetrics(
            neck_angle=neck_angle,
            back_angle=back_angle,
            shoulder_tilt=shoulder_tilt,
            neck_bad=neck_angle < self.thresholds.neck_min_angle,
            back_bad=back_angle < self.thresholds.back_min_angle,
            tilt_risk=shoulder_tilt > self.thresholds.shoulder_max_tilt,
        )
