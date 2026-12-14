"""PostureGuard AI — Edge Vision Runner (Webcam + Realistic --mock Simulator).

Strict Privacy-by-Design:
  - Camera frames are analyzed transiently in memory and immediately discarded.
  - Zero video recording, zero image snapshots, zero media streaming.
  - Only lightweight JSON telemetry and 30-second confirmed alerts leave the edge.

Usage:
  Webcam mode: python main.py --backend-url http://localhost:8000
  Mock mode:   python main.py --mock --backend-url http://localhost:8000
"""

from __future__ import annotations

import argparse
import math
import random
import sys
import time
from typing import Dict, Optional, Tuple

from angles import AngleCalculator, PostureMetrics
from config import DEFAULT_BACKEND_URL, TARGET_FPS, TELEMETRY_INTERVAL_SECONDS
from persistence import PersistenceManager, PersistenceUpdate, PostureState
from pipeline import PoseFrameResult, PosePipeline

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None  # type: ignore[assignment]

# BGR color constants for OpenCV tri-state LED overlay
LED_COLORS_BGR = {
    PostureState.IDLE: (89, 199, 52),       # Clinical Success Green (#34C759)
    PostureState.COUNTING: (0, 149, 255),   # Warning Amber/Orange (#FF9500)
    PostureState.ALERT_SENT: (48, 59, 255), # Alert Red (#FF3B30)
}

LED_LABELS = {
    PostureState.IDLE: "LED VERT - BONNE POSTURE",
    PostureState.COUNTING: "LED ORANGE - SURVEILLANCE",
    PostureState.ALERT_SENT: "LED ROUGE - ALERTE ENVOYEE",
}


def draw_overlay(
    frame,
    pose_result: Optional[PoseFrameResult],
    metrics: Optional[PostureMetrics],
    update: PersistenceUpdate,
    fps: float,
) -> None:
    """Draw local-only skeleton, biometric angles, and tri-state LED indicator."""
    h, w = frame.shape[:2]

    # Draw skeleton connections between the 6 tracked landmarks
    if pose_result is not None:
        pts = {
            name: (int(x * w), int(y * h))
            for name, (x, y) in pose_result.points.items()
        }
        skeleton_edges = [
            ("left_ear", "left_shoulder"),
            ("right_ear", "right_shoulder"),
            ("left_shoulder", "right_shoulder"),
            ("left_shoulder", "left_hip"),
            ("right_shoulder", "right_hip"),
            ("left_hip", "right_hip"),
        ]
        for start, end in skeleton_edges:
            cv2.line(frame, pts[start], pts[end], (255, 122, 0), 2, cv2.LINE_AA)
        for pt in pts.values():
            cv2.circle(frame, pt, 6, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, pt, 4, (255, 122, 0), -1, cv2.LINE_AA)

    # Top translucent HUD panel
    overlay = frame.copy()
    cv2.rectangle(overlay, (12, 12), (420, 178), (28, 28, 30), -1)
    cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)

    led_color = LED_COLORS_BGR[update.state]
    cv2.circle(frame, (36, 40), 11, led_color, -1, cv2.LINE_AA)
    cv2.circle(frame, (36, 40), 12, (255, 255, 255), 1, cv2.LINE_AA)

    cv2.putText(
        frame,
        LED_LABELS[update.state],
        (58, 46),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.58,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )

    if not update.visibility_ok:
        cv2.putText(
            frame,
            "VISIBILITY GATE: Pause timer (occlusion)",
            (24, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (0, 190, 255),
            1,
            cv2.LINE_AA,
        )
    elif metrics is not None:
        neck_c = (48, 59, 255) if metrics.neck_bad else (89, 199, 52)
        back_c = (48, 59, 255) if metrics.back_bad else (89, 199, 52)
        tilt_c = (48, 59, 255) if metrics.tilt_risk else (89, 199, 52)

        cv2.putText(
            frame,
            f"Neck Angle: {metrics.neck_angle:5.1f} deg  (min 150)",
            (24, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            neck_c,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            f"Back Angle: {metrics.back_angle:5.1f} deg  (min 165)",
            (24, 106),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            back_c,
            1,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            f"Shoulder Tilt: {metrics.shoulder_tilt:4.1f} deg (max 5)",
            (24, 132),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            tilt_c,
            1,
            cv2.LINE_AA,
        )

    cv2.putText(
        frame,
        f"Timer: {update.duration_seconds:4.1f}s / 30s  |  {fps:4.1f} FPS",
        (24, 162),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.52,
        (210, 210, 215),
        1,
        cv2.LINE_AA,
    )

    # Privacy-first footer banner
    cv2.putText(
        frame,
        "PRIVACY FIRST: Analyse 100% locale - Aucune video enregistree",
        (16, h - 16),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (230, 230, 235),
        1,
        cv2.LINE_AA,
    )


def _synthesize_landmarks(
    neck_dev_deg: float,
    back_dev_deg: float,
    tilt_deg: float,
) -> Dict[str, Tuple[float, float]]:
    """Generate realistic normalized 6-point landmarks for a given posture profile."""
    hip_y = 0.78
    torso_len = 0.28
    neck_len = 0.14
    half_width = 0.11

    back_rad = math.radians(back_dev_deg)
    neck_rad = math.radians(neck_dev_deg)
    tilt_rad = math.radians(tilt_deg)

    # Shoulders relative to hips
    sh_center_x = 0.50 + torso_len * math.sin(back_rad)
    sh_center_y = hip_y - torso_len * math.cos(back_rad)

    tilt_dy = half_width * math.tan(tilt_rad)
    left_shoulder = (sh_center_x - half_width, sh_center_y - tilt_dy)
    right_shoulder = (sh_center_x + half_width, sh_center_y + tilt_dy)

    # Ears relative to shoulders
    ear_dx = neck_len * math.sin(neck_rad)
    ear_dy = neck_len * math.cos(neck_rad)
    left_ear = (left_shoulder[0] + ear_dx, left_shoulder[1] - ear_dy)
    right_ear = (right_shoulder[0] + ear_dx, right_shoulder[1] - ear_dy)

    left_hip = (0.50 - half_width * 0.85, hip_y)
    right_hip = (0.50 + half_width * 0.85, hip_y)

    return {
        "left_ear": left_ear,
        "right_ear": right_ear,
        "left_shoulder": left_shoulder,
        "right_shoulder": right_shoulder,
        "left_hip": left_hip,
        "right_hip": right_hip,
    }


def run_mock_mode(backend_url: str, speed: float = 1.0, cycles: int = 0) -> None:
    """Simulate realistic pediatric study sessions without requiring a webcam.

    Scenario phases (in simulated seconds):
      1. 0–10s   : Good upright reading posture (IDLE / Green LED)
      2. 10–22s  : Brief forward head slouch (COUNTING / Orange LED) -> self-corrects
      3. 22–30s  : Good upright posture (IDLE / Green LED)
      4. 30–66s  : Sustained forward head & kyphosis (COUNTING -> ALERT_SENT at 30s!)
                   includes a 3s visibility-gate occlusion window around t=45s
      5. 66–76s  : Child straightens up -> instant reset to IDLE
    """
    sim_time = 0.0

    def sim_clock() -> float:
        return sim_time

    calculator = AngleCalculator()
    persistence = PersistenceManager(
        backend_url=backend_url,
        clock=sim_clock,
    )

    print("=" * 68)
    print(" PostureGuard AI — Edge Simulator (--mock mode)")
    print(f" Backend target : {backend_url}")
    print(f" Speed factor   : {speed}x (30s Golden Rule = {30.0 / speed:.1f}s real time)")
    print(" Privacy Mode   : STRICT (Zero video capture — JSON telemetry only)")
    print("=" * 68)

    cycle_length = 76.0
    step_sim_seconds = 1.0
    completed_cycles = 0
    rng = random.Random(42)

    try:
        while True:
            t = sim_time % cycle_length
            noise = rng.uniform(-0.8, 0.8)

            # Simulate realistic phases
            if 44.0 <= t < 47.0:
                # Visibility gate rejection test (e.g., child reaches off-camera)
                metrics = None
                phase_label = "VISIBILITY GATE (occlusion — timer maintenu)"
            elif t < 10.0:
                lm = _synthesize_landmarks(12.0 + noise, 6.0 + noise, 1.4 + abs(noise) * 0.4)
                metrics = calculator.evaluate(lm)
                phase_label = "Bonne posture (lecture droite)"
            elif t < 22.0:
                lm = _synthesize_landmarks(33.5 + noise, 17.5 + noise, 2.8 + abs(noise) * 0.4)
                metrics = calculator.evaluate(lm)
                phase_label = "Relâchement bref (<30s, auto-correction à venir)"
            elif t < 30.0:
                lm = _synthesize_landmarks(11.0 + noise, 5.5 + noise, 1.2 + abs(noise) * 0.3)
                metrics = calculator.evaluate(lm)
                phase_label = "Bonne posture retrouvée"
            elif t < 66.0:
                # Sustained bad posture crossing the 30-second Golden Rule
                lm = _synthesize_landmarks(36.0 + noise, 22.0 + noise, 3.4 + abs(noise) * 0.5)
                metrics = calculator.evaluate(lm)
                phase_label = "Mauvaise posture prolongée (tête penchée + dos rond)"
            else:
                lm = _synthesize_landmarks(10.5 + noise, 5.0 + noise, 1.1 + abs(noise) * 0.3)
                metrics = calculator.evaluate(lm)
                phase_label = "Posture corrigée — retour au calme"

            update = persistence.update(metrics)

            led_icon = {
                PostureState.IDLE: "[GREEN  | IDLE      ]",
                PostureState.COUNTING: "[ORANGE | COUNTING  ]",
                PostureState.ALERT_SENT: "[RED    | ALERT_SENT]",
            }[update.state]

            if metrics is not None:
                print(
                    f"{led_icon} t={t:4.0f}s | timer={update.duration_seconds:4.1f}s | "
                    f"Neck={metrics.neck_angle:5.1f}° Back={metrics.back_angle:5.1f}° "
                    f"Tilt={metrics.shoulder_tilt:3.1f}° | {phase_label}"
                )
                persistence.send_telemetry(metrics, update)
            else:
                print(
                    f"{led_icon} t={t:4.0f}s | timer={update.duration_seconds:4.1f}s | "
                    f"Frame rejetée (<0.5 vis) | {phase_label}"
                )

            if update.alert_triggered and update.alert_payload is not None:
                print(f"  >>> ALERTE SILENCIEUSE 30s -> POST /api/alerts: {update.alert_payload}")
                delivered = persistence.send_alert(update.alert_payload)
                if delivered:
                    print("  >>> Alerte enregistrée et diffusée en temps réel sur Application Mère.")

            sim_time += step_sim_seconds
            if int(sim_time // cycle_length) > completed_cycles:
                completed_cycles = int(sim_time // cycle_length)
                if cycles > 0 and completed_cycles >= cycles:
                    print(f"[AI-Edge] Completed {completed_cycles} mock cycle(s). Exiting.")
                    break

            time.sleep(step_sim_seconds / max(speed, 0.1))
    except KeyboardInterrupt:
        print("\n[AI-Edge] Arrêt propre du simulateur PostureGuard AI.")


def run_webcam_mode(backend_url: str, camera_index: int = 0) -> None:
    """Run live Edge AI vision inference on the local webcam (zero video saved)."""
    if cv2 is None:
        print("OpenCV is required for webcam mode. Use `--mock` or install requirements.")
        sys.exit(1)

    calculator = AngleCalculator()
    persistence = PersistenceManager(backend_url=backend_url)

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(
            f"[AI-Edge] Impossible d'ouvrir la caméra (index {camera_index}). "
            "Relancez avec `--mock` pour tester sans webcam."
        )
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FPS, TARGET_FPS)
    last_telemetry_sent = 0.0
    prev_frame_time = time.monotonic()

    print("[AI-Edge] Webcam active — Analyse 100% locale. Appuyez sur 'q' pour quitter.")

    with PosePipeline() as pipeline:
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                now = time.monotonic()
                fps = 1.0 / max(now - prev_frame_time, 1e-3)
                prev_frame_time = now

                pose_result = pipeline.process_frame(frame)
                metrics = (
                    calculator.evaluate(pose_result.points)
                    if pose_result is not None
                    else None
                )
                update = persistence.update(metrics)

                if update.alert_triggered and update.alert_payload is not None:
                    print(f"[AI-Edge] Alerte 30s confirmée -> {update.alert_payload}")
                    persistence.send_alert(update.alert_payload)

                if metrics is not None and (now - last_telemetry_sent) >= TELEMETRY_INTERVAL_SECONDS:
                    persistence.send_telemetry(metrics, update)
                    last_telemetry_sent = now

                draw_overlay(frame, pose_result, metrics, update, fps)
                cv2.imshow("PostureGuard AI - Edge Vision (Local Only)", frame)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            cap.release()
            cv2.destroyAllWindows()
            print("[AI-Edge] Caméra libérée. Aucune donnée vidéo conservée.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PostureGuard AI — Privacy-First Edge Vision Pipeline"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run realistic simulated posture sessions without a webcam.",
    )
    parser.add_argument(
        "--backend-url",
        default=DEFAULT_BACKEND_URL,
        help=f"FastAPI backend base URL (default: {DEFAULT_BACKEND_URL}).",
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Webcam device index for live mode (default: 0).",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Simulation speed multiplier in --mock mode (e.g. 2.0 for 2x speed).",
    )
    parser.add_argument(
        "--cycles",
        type=int,
        default=0,
        help="Number of mock cycles before exiting (0 = infinite).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.mock:
        run_mock_mode(backend_url=args.backend_url, speed=args.speed, cycles=args.cycles)
    else:
        run_webcam_mode(backend_url=args.backend_url, camera_index=args.camera)
