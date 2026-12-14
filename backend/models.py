"""PostureGuard AI — Pydantic Data Schemas."""

from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AlertIn(BaseModel):
    """JSON alert payload emitted by /ai-edge when bad posture >= 30s."""

    status: str = Field(default="bad_posture")
    duration: str = Field(default="31s")
    neck_angle: float
    back_angle: float
    shoulder_tilt: float
    timestamp: str
    message: str = Field(
        default="Mauvaise posture détectée pendant plus de 30 secondes"
    )


class TelemetryIn(BaseModel):
    """Live angle telemetry payload emitted by /ai-edge (strictly zero video)."""

    state: Literal["IDLE", "COUNTING", "ALERT_SENT"] = "IDLE"
    duration_seconds: float = 0.0
    neck_angle: float
    back_angle: float
    shoulder_tilt: float
    visibility_ok: bool = True
    timestamp: Optional[str] = None


class AlertRecord(BaseModel):
    id: int
    status: str
    duration: str
    duration_seconds: int
    neck_angle: float
    back_angle: float
    shoulder_tilt: float
    pathology: str
    severity: Literal["warning", "alert"]
    message: str
    timestamp: str


class LiveAngles(BaseModel):
    neck_angle: float
    back_angle: float
    shoulder_tilt: float
    neck_status: Literal["normal", "risk"]
    back_status: Literal["normal", "risk"]
    tilt_status: Literal["normal", "risk"]


class DashboardResponse(BaseModel):
    caregiver_name: str
    child_name: str
    child_age: int
    sensor_connected: bool
    privacy_mode: str
    state: Literal["IDLE", "COUNTING", "ALERT_SENT"]
    status_label: str
    status_subtitle: str
    duration_seconds: float
    visibility_ok: bool
    angles: LiveAngles
    today_score: int
    recent_alerts: List[AlertRecord]
    last_updated: str


class DailyTrendPoint(BaseModel):
    date: str
    label: str
    score: int
    good_hours: float
    bad_hours: float
    total_hours: float
    alert_count: int
    avg_neck_angle: float
    avg_back_angle: float
    avg_shoulder_tilt: float


class MetricAverages(BaseModel):
    neck_angle: float
    back_angle: float
    shoulder_tilt: float


class AlertSummary(BaseModel):
    total_alerts: int
    avg_duration_seconds: int
    primary_area: str
    reassuring_note: str


class TrendsResponse(BaseModel):
    period: Literal["7d", "30d", "90d"]
    posture_score: int
    score_delta: int
    daily_points: List[DailyTrendPoint]
    averages: MetricAverages
    good_hours_avg: float
    bad_hours_avg: float
    good_percentage: int
    alert_summary: AlertSummary


class ExerciseItem(BaseModel):
    id: str
    title: str
    english_name: str
    icon: str
    target_muscles: List[str]
    pathologies: List[str]
    duration: str
    difficulty: Literal["Facile", "Modéré"]
    recommended: bool
    clinical_rationale: str
    steps: List[str]


class DemoHighRiskPreview(BaseModel):
    high_risk: bool
    score: int
    risk_reason: str


class ExercisesResponse(BaseModel):
    high_risk: bool
    risk_reason: Optional[str]
    current_score: int
    chronic_kyphosis_detected: bool
    detected_pathologies: List[str]
    demo_mode: bool = False
    demo_preview: Optional[DemoHighRiskPreview] = None
    exercises: List[ExerciseItem]
