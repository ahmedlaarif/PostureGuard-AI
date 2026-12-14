"""PostureGuard AI — SQLite Persistence Layer & Realistic Pediatric Seed Data."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
import os
from pathlib import Path
import random
import re
import sqlite3
from typing import Any, Dict, Iterator, List, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "postureguard.db"

FRENCH_WEEKDAYS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
FRENCH_MONTHS = [
    "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc.",
]


def parse_duration_seconds(duration_str: str) -> int:
    """Extract integer seconds from strings such as '31s' or '45s'."""
    match = re.search(r"(\d+)", duration_str or "")
    return int(match.group(1)) if match else 30


def classify_pathology(neck_angle: float, back_angle: float, shoulder_tilt: float) -> str:
    """Identify the primary clinical area from angle measurements."""
    issues: List[str] = []
    if neck_angle < 150.0:
        issues.append("neck")
    if back_angle < 165.0:
        issues.append("kyphosis")
    if shoulder_tilt > 5.0:
        issues.append("tilt")
    if not issues:
        return "general"
    return ",".join(issues)


class Database:
    """Thread-safe SQLite wrapper (swappable for PostgreSQL in production)."""

    def __init__(self, db_path: Optional[str | Path] = None) -> None:
        env_path = os.getenv("POSTUREGUARD_DB_PATH")
        self.db_path = Path(db_path or env_path or DEFAULT_DB_PATH)
        self._init_schema()
        self._seed_if_empty()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    status TEXT NOT NULL,
                    duration TEXT NOT NULL,
                    duration_seconds INTEGER NOT NULL,
                    neck_angle REAL NOT NULL,
                    back_angle REAL NOT NULL,
                    shoulder_tilt REAL NOT NULL,
                    pathology TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_stats (
                    date TEXT PRIMARY KEY,
                    total_seconds REAL NOT NULL,
                    bad_seconds REAL NOT NULL,
                    avg_neck_angle REAL NOT NULL,
                    avg_back_angle REAL NOT NULL,
                    avg_shoulder_tilt REAL NOT NULL,
                    alert_count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    def _seed_if_empty(self) -> None:
        """Seed 90 days of realistic pediatric posture trends & recent silent alerts."""
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM daily_stats").fetchone()
            if row["cnt"] > 0:
                return

            today = date.today()
            rng = random.Random(2026)

            # Craft last 7 days so the 7-day average posture score lands right around 78/100
            # with a reassuring +5% improvement over the prior 7-day block (~73/100).
            last_7_scores = [72, 76, 84, 65, 81, 88, 80]  # avg = 78.0
            prev_7_scores = [68, 74, 71, 76, 66, 79, 77]  # avg = 73.0 (+5 delta)

            rows_to_insert = []
            for offset in range(89, -1, -1):
                day = today - timedelta(days=offset)
                if offset < 7:
                    target_score = last_7_scores[6 - offset]
                elif offset < 14:
                    target_score = prev_7_scores[13 - offset]
                else:
                    # Gradual improvement trend over 90 days (62 -> 78)
                    progress = (89 - offset) / 76.0
                    base = 63 + progress * 12
                    target_score = int(max(44, min(92, round(base + rng.uniform(-11, 10)))))

                # Daily monitored study/screen time: 3.2h to 5.4h
                total_hours = round(rng.uniform(3.4, 5.2), 2)
                total_seconds = round(total_hours * 3600.0, 1)
                bad_ratio = max(0.05, min(0.60, (100.0 - target_score) / 100.0))
                bad_seconds = round(total_seconds * bad_ratio, 1)

                # Realistic clinical averages correlated with daily score
                neck_avg = round(144.0 + (target_score / 100.0) * 24.0 + rng.uniform(-2.0, 2.0), 1)
                back_avg = round(156.0 + (target_score / 100.0) * 18.0 + rng.uniform(-1.5, 1.5), 1)
                tilt_avg = round(max(1.0, 5.8 - (target_score / 100.0) * 3.8 + rng.uniform(-0.5, 0.5)), 1)
                alert_count = max(0, int(round((100 - target_score) / 9.0 + rng.uniform(-0.8, 0.8))))

                rows_to_insert.append(
                    (
                        day.isoformat(),
                        total_seconds,
                        bad_seconds,
                        neck_avg,
                        back_avg,
                        tilt_avg,
                        alert_count,
                    )
                )

            conn.executemany(
                """
                INSERT INTO daily_stats (
                    date, total_seconds, bad_seconds,
                    avg_neck_angle, avg_back_angle, avg_shoulder_tilt, alert_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                rows_to_insert,
            )

            # Seed realistic recent silent alerts (French reassuring phrasing)
            now_utc = datetime.now(timezone.utc)
            seed_alerts = [
                (
                    "bad_posture",
                    "34s",
                    34,
                    144.2,
                    158.4,
                    3.1,
                    "neck,kyphosis",
                    "alert",
                    "Tête penchée vers l'avant pendant 34s pendant les devoirs",
                    (now_utc - timedelta(minutes=28)).isoformat().replace("+00:00", "Z"),
                ),
                (
                    "bad_posture",
                    "31s",
                    31,
                    146.8,
                    167.2,
                    2.4,
                    "neck",
                    "warning",
                    "Inclinaison cervicale détectée pendant 31s (lecture)",
                    (now_utc - timedelta(hours=2, minutes=15)).isoformat().replace("+00:00", "Z"),
                ),
                (
                    "bad_posture",
                    "42s",
                    42,
                    152.1,
                    159.0,
                    3.6,
                    "kyphosis",
                    "alert",
                    "Dos légèrement arrondi maintenu pendant 42s",
                    (now_utc - timedelta(hours=5, minutes=40)).isoformat().replace("+00:00", "Z"),
                ),
                (
                    "bad_posture",
                    "32s",
                    32,
                    155.4,
                    168.5,
                    6.2,
                    "tilt",
                    "warning",
                    "Épaule droite affaissée observée pendant 32s",
                    (now_utc - timedelta(days=1, hours=3)).isoformat().replace("+00:00", "Z"),
                ),
                (
                    "bad_posture",
                    "36s",
                    36,
                    143.5,
                    161.2,
                    2.9,
                    "neck,kyphosis",
                    "alert",
                    "Mauvaise posture détectée pendant plus de 30 secondes",
                    (now_utc - timedelta(days=1, hours=6)).isoformat().replace("+00:00", "Z"),
                ),
            ]

            conn.executemany(
                """
                INSERT INTO alerts (
                    status, duration, duration_seconds, neck_angle, back_angle,
                    shoulder_tilt, pathology, severity, message, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_alerts,
            )
            conn.commit()

    def insert_alert(
        self,
        status: str,
        duration: str,
        neck_angle: float,
        back_angle: float,
        shoulder_tilt: float,
        timestamp: str,
        message: str,
    ) -> Dict[str, Any]:
        duration_seconds = parse_duration_seconds(duration)
        pathology = classify_pathology(neck_angle, back_angle, shoulder_tilt)
        severity = "alert" if (neck_angle < 145.0 or back_angle < 160.0 or duration_seconds >= 35) else "warning"

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO alerts (
                    status, duration, duration_seconds, neck_angle, back_angle,
                    shoulder_tilt, pathology, severity, message, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    status,
                    duration,
                    duration_seconds,
                    round(neck_angle, 1),
                    round(back_angle, 1),
                    round(shoulder_tilt, 1),
                    pathology,
                    severity,
                    message,
                    timestamp,
                ),
            )
            alert_id = int(cur.lastrowid)

            # Update today's running daily_stats row
            today_str = date.today().isoformat()
            existing = conn.execute(
                "SELECT * FROM daily_stats WHERE date = ?", (today_str,)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE daily_stats
                    SET alert_count = alert_count + 1,
                        bad_seconds = bad_seconds + ?,
                        total_seconds = total_seconds + ?
                    WHERE date = ?
                    """,
                    (float(duration_seconds), float(duration_seconds), today_str),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO daily_stats (
                        date, total_seconds, bad_seconds,
                        avg_neck_angle, avg_back_angle, avg_shoulder_tilt, alert_count
                    ) VALUES (?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        today_str,
                        max(3600.0, float(duration_seconds)),
                        float(duration_seconds),
                        round(neck_angle, 1),
                        round(back_angle, 1),
                        round(shoulder_tilt, 1),
                    ),
                )
            conn.commit()

        return {
            "id": alert_id,
            "status": status,
            "duration": duration,
            "duration_seconds": duration_seconds,
            "neck_angle": round(neck_angle, 1),
            "back_angle": round(back_angle, 1),
            "shoulder_tilt": round(shoulder_tilt, 1),
            "pathology": pathology,
            "severity": severity,
            "message": message,
            "timestamp": timestamp,
        }

    def record_telemetry_sample(
        self,
        neck_angle: float,
        back_angle: float,
        shoulder_tilt: float,
        is_bad: bool,
        sample_seconds: float = 1.0,
    ) -> None:
        """Gently blend live telemetry into today's running averages."""
        today_str = date.today().isoformat()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM daily_stats WHERE date = ?", (today_str,)
            ).fetchone()
            if row is None:
                conn.execute(
                    """
                    INSERT INTO daily_stats (
                        date, total_seconds, bad_seconds,
                        avg_neck_angle, avg_back_angle, avg_shoulder_tilt, alert_count
                    ) VALUES (?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        today_str,
                        sample_seconds,
                        sample_seconds if is_bad else 0.0,
                        round(neck_angle, 1),
                        round(back_angle, 1),
                        round(shoulder_tilt, 1),
                    ),
                )
            else:
                alpha = 0.05
                new_neck = round(row["avg_neck_angle"] * (1 - alpha) + neck_angle * alpha, 1)
                new_back = round(row["avg_back_angle"] * (1 - alpha) + back_angle * alpha, 1)
                new_tilt = round(row["avg_shoulder_tilt"] * (1 - alpha) + shoulder_tilt * alpha, 1)
                conn.execute(
                    """
                    UPDATE daily_stats
                    SET total_seconds = total_seconds + ?,
                        bad_seconds = bad_seconds + ?,
                        avg_neck_angle = ?,
                        avg_back_angle = ?,
                        avg_shoulder_tilt = ?
                    WHERE date = ?
                    """,
                    (
                        sample_seconds,
                        sample_seconds if is_bad else 0.0,
                        new_neck,
                        new_back,
                        new_tilt,
                        today_str,
                    ),
                )
            conn.commit()

    def get_recent_alerts(self, limit: int = 12) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def get_daily_stats(self, days: int) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM daily_stats
                ORDER BY date DESC
                LIMIT ?
                """,
                (days,),
            ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def get_today_score(self) -> int:
        stats = self.get_daily_stats(1)
        if not stats:
            return 78
        s = stats[-1]
        total = max(float(s["total_seconds"]), 1.0)
        bad = min(float(s["bad_seconds"]), total)
        return int(round((1.0 - bad / total) * 100.0))

    @staticmethod
    def format_date_label(iso_date: str, period: str) -> str:
        d = date.fromisoformat(iso_date)
        if period == "7d":
            return FRENCH_WEEKDAYS[d.weekday()]
        return f"{d.day} {FRENCH_MONTHS[d.month - 1]}"
