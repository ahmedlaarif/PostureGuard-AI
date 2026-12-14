"""Unit tests for PostureGuard AI Edge module (angles, visibility gate, 30s FSM)."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from angles import AngleCalculator
from persistence import PersistenceManager, PostureState
from pipeline import PosePipeline


def _make_upright_landmarks():
    return {
        "left_ear": (0.40, 0.20),
        "right_ear": (0.60, 0.20),
        "left_shoulder": (0.40, 0.40),
        "right_shoulder": (0.60, 0.40),
        "left_hip": (0.40, 0.75),
        "right_hip": (0.60, 0.75),
    }


def _make_slouched_landmarks():
    # ~35.8 deg neck forward lean -> ~144.2 deg neck angle
    # ~22.0 deg back lean -> ~158.0 deg back angle
    neck_rad = math.radians(35.8)
    back_rad = math.radians(22.0)
    sh_y = 0.45
    hip_y = 0.75
    torso = hip_y - sh_y
    sh_x_shift = torso * math.sin(back_rad)
    neck_len = 0.20
    return {
        "left_hip": (0.40, hip_y),
        "right_hip": (0.60, hip_y),
        "left_shoulder": (0.40 + sh_x_shift, hip_y - torso * math.cos(back_rad)),
        "right_shoulder": (0.60 + sh_x_shift, hip_y - torso * math.cos(back_rad) + 0.011),
        "left_ear": (
            0.40 + sh_x_shift + neck_len * math.sin(neck_rad),
            hip_y - torso * math.cos(back_rad) - neck_len * math.cos(neck_rad),
        ),
        "right_ear": (
            0.60 + sh_x_shift + neck_len * math.sin(neck_rad),
            hip_y - torso * math.cos(back_rad) + 0.011 - neck_len * math.cos(neck_rad),
        ),
    }


def test_upright_angles_are_good():
    calc = AngleCalculator()
    metrics = calc.evaluate(_make_upright_landmarks())
    assert metrics.neck_angle == 180.0
    assert metrics.back_angle == 180.0
    assert metrics.shoulder_tilt == 0.0
    assert not metrics.is_bad_posture


def test_slouched_angles_breach_thresholds():
    calc = AngleCalculator()
    metrics = calc.evaluate(_make_slouched_landmarks())
    assert 143.5 <= metrics.neck_angle <= 145.0
    assert 157.0 <= metrics.back_angle <= 159.0
    assert metrics.neck_bad is True
    assert metrics.back_bad is True
    assert metrics.is_bad_posture is True


def test_visibility_gate_rejects_any_landmark_below_0_5():
    raw = {
        "left_ear": (0.4, 0.2, 0.92),
        "right_ear": (0.6, 0.2, 0.88),
        "left_shoulder": (0.4, 0.4, 0.95),
        "right_shoulder": (0.6, 0.4, 0.49),  # below 0.5!
        "left_hip": (0.4, 0.75, 0.85),
        "right_hip": (0.6, 0.75, 0.84),
    }
    assert PosePipeline.filter_landmarks_with_gate(raw) is None

    raw["right_shoulder"] = (0.6, 0.4, 0.50)
    res = PosePipeline.filter_landmarks_with_gate(raw)
    assert res is not None
    assert len(res.points) == 6


def test_30_second_golden_rule_and_visibility_hold():
    now = [0.0]
    fsm = PersistenceManager(alert_duration_seconds=30.0, clock=lambda: now[0])
    calc = AngleCalculator()
    good = calc.evaluate(_make_upright_landmarks())
    bad = calc.evaluate(_make_slouched_landmarks())

    # Start IDLE
    upd = fsm.update(good)
    assert upd.state == PostureState.IDLE
    assert upd.duration_seconds == 0.0

    # Bad posture starts COUNTING
    now[0] = 10.0
    upd = fsm.update(bad)
    assert upd.state == PostureState.COUNTING
    assert upd.duration_seconds == 0.0

    # 20s later: still COUNTING
    now[0] = 30.0
    upd = fsm.update(bad)
    assert upd.state == PostureState.COUNTING
    assert upd.duration_seconds == 20.0
    assert upd.alert_triggered is False

    # Occlusion for 15s (Visibility Gate returns None): timer MUST hold at 20s!
    now[0] = 45.0
    upd = fsm.update(None)
    assert upd.state == PostureState.COUNTING
    assert upd.visibility_ok is False
    assert upd.duration_seconds == 20.0
    assert upd.alert_triggered is False

    # Bad posture resumes at t=45s -> after 10 more seconds (t=55s), total=30s -> ALERT_SENT
    upd = fsm.update(bad)
    assert upd.state == PostureState.COUNTING
    assert upd.duration_seconds == 20.0

    now[0] = 56.0  # 20 + 11 = 31s
    upd = fsm.update(bad)
    assert upd.state == PostureState.ALERT_SENT
    assert upd.alert_triggered is True
    assert upd.alert_payload is not None
    assert upd.alert_payload["status"] == "bad_posture"
    assert upd.alert_payload["duration_seconds"] == 31
    assert upd.alert_payload["message"] == "Mauvaise posture détectée pendant plus de 30 secondes"

    # Good posture immediately resets to IDLE
    now[0] = 57.0
    upd = fsm.update(good)
    assert upd.state == PostureState.IDLE
    assert upd.duration_seconds == 0.0
