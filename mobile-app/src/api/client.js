/**
 * PostureGuard AI — API & WebSocket Client for Application Mère
 * Connects via Vite proxy (/api, /ws) or VITE_API_BASE_URL.
 * Offline fake fallback data is only used when VITE_DEMO_MODE=true.
 */

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export const IS_FRONTEND_DEMO_MODE = import.meta.env.VITE_DEMO_MODE === 'true';

export function getWebSocketUrl() {
  if (import.meta.env.VITE_WS_URL) {
    return import.meta.env.VITE_WS_URL;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}/ws/live`;
}

export const FALLBACK_DASHBOARD = {
  caregiver_name: 'Marie',
  child_name: 'Léo',
  child_age: 10,
  sensor_connected: false,
  privacy_mode: 'Aucune vidéo enregistrée ou stockée',
  state: 'IDLE',
  status_label: 'Bonne Posture',
  status_subtitle: 'Alignement équilibré. Tout va bien pour Léo.',
  duration_seconds: 720,
  visibility_ok: true,
  angles: {
    neck_angle: 166.4,
    back_angle: 172.1,
    shoulder_tilt: 1.8,
    neck_status: 'normal',
    back_status: 'normal',
    tilt_status: 'normal',
  },
  today_score: 80,
  recent_alerts: [
    {
      id: 1,
      status: 'bad_posture',
      duration_seconds: 34,
      neck_angle: 144.2,
      back_angle: 158.4,
      shoulder_tilt: 3.1,
      pathology: 'neck,kyphosis',
      severity: 'alert',
      message: "Tête penchée vers l'avant pendant 34s pendant les devoirs",
      timestamp: new Date(Date.now() - 28 * 60 * 1000).toISOString(),
    },
    {
      id: 2,
      status: 'bad_posture',
      duration_seconds: 31,
      neck_angle: 146.8,
      back_angle: 167.2,
      shoulder_tilt: 2.4,
      pathology: 'neck',
      severity: 'warning',
      message: 'Inclinaison cervicale détectée pendant 31s (lecture)',
      timestamp: new Date(Date.now() - 135 * 60 * 1000).toISOString(),
    },
  ],
  last_updated: new Date().toISOString(),
};

export const FALLBACK_TRENDS = {
  period: '7d',
  posture_score: 78,
  score_delta: 5,
  daily_points: [
    { date: '2026-12-08', label: 'Mar', score: 72, good_hours: 3.1, bad_hours: 1.2, total_hours: 4.3, alert_count: 3, avg_neck_angle: 161.2, avg_back_angle: 168.4, avg_shoulder_tilt: 2.8 },
    { date: '2026-12-09', label: 'Mer', score: 76, good_hours: 3.4, bad_hours: 1.1, total_hours: 4.5, alert_count: 2, avg_neck_angle: 163.5, avg_back_angle: 169.8, avg_shoulder_tilt: 2.4 },
    { date: '2026-12-10', label: 'Jeu', score: 84, good_hours: 3.6, bad_hours: 0.7, total_hours: 4.3, alert_count: 1, avg_neck_angle: 166.1, avg_back_angle: 171.6, avg_shoulder_tilt: 1.9 },
    { date: '2026-12-11', label: 'Ven', score: 65, good_hours: 2.8, bad_hours: 1.5, total_hours: 4.3, alert_count: 4, avg_neck_angle: 158.0, avg_back_angle: 166.0, avg_shoulder_tilt: 3.3 },
    { date: '2026-12-12', label: 'Sam', score: 81, good_hours: 3.2, bad_hours: 0.8, total_hours: 4.0, alert_count: 2, avg_neck_angle: 164.8, avg_back_angle: 171.0, avg_shoulder_tilt: 2.1 },
    { date: '2026-12-13', label: 'Dim', score: 88, good_hours: 3.5, bad_hours: 0.5, total_hours: 4.0, alert_count: 1, avg_neck_angle: 167.4, avg_back_angle: 172.9, avg_shoulder_tilt: 1.6 },
    { date: '2026-12-14', label: 'Lun', score: 80, good_hours: 3.4, bad_hours: 0.8, total_hours: 4.2, alert_count: 2, avg_neck_angle: 164.9, avg_back_angle: 170.5, avg_shoulder_tilt: 2.2 },
  ],
  averages: { neck_angle: 163.7, back_angle: 170.0, shoulder_tilt: 2.3 },
  good_hours_avg: 3.3,
  bad_hours_avg: 0.9,
  good_percentage: 78,
  alert_summary: {
    total_alerts: 15,
    avg_duration_seconds: 34,
    primary_area: 'Zone cervicale (tête penchée)',
    reassuring_note: 'Très belle progression : Léo maintient une posture équilibrée la majorité du temps.',
  },
};

export const FALLBACK_EXERCISES = {
  high_risk: false,
  risk_reason: null,
  current_score: 78,
  chronic_kyphosis_detected: false,
  detected_pathologies: ['neck'],
  demo_mode: true,
  demo_preview: null,
  exercises: [
    {
      id: 'chin-tucks',
      title: 'Rentré du menton',
      english_name: 'Chin Tucks',
      icon: 'target',
      target_muscles: ['Fléchisseurs profonds du cou', 'Nuque'],
      pathologies: ['neck'],
      duration: '2 min',
      difficulty: 'Facile',
      recommended: true,
      clinical_rationale:
        "Réaligne doucement la tête au-dessus des épaules et soulage la tension cervicale (angle < 150°).",
      steps: [
        "S'asseoir bien droit, regard à l'horizontale.",
        "Rentrer doucement le menton vers l'arrière sans crispation.",
        'Maintenir 5 secondes, puis relâcher. Répéter 8 fois.',
      ],
    },
  ],
};

export async function fetchDashboard() {
  const res = await fetch(`${API_BASE}/api/dashboard`);
  if (!res.ok) throw new Error('Dashboard API unavailable');
  return res.json();
}

export async function fetchTrends(period = '7d') {
  const res = await fetch(`${API_BASE}/api/trends?period=${encodeURIComponent(period)}`);
  if (!res.ok) throw new Error('Trends API unavailable');
  return res.json();
}

export async function fetchExercises() {
  const res = await fetch(`${API_BASE}/api/exercises`);
  if (!res.ok) throw new Error('Exercises API unavailable');
  return res.json();
}

export async function triggerDemoAlert() {
  const res = await fetch(`${API_BASE}/api/demo/simulate-alert`, { method: 'POST' });
  if (!res.ok) throw new Error('Demo alert failed');
  return res.json();
}

export async function triggerDemoResetGood() {
  const res = await fetch(`${API_BASE}/api/demo/reset-good`, { method: 'POST' });
  if (!res.ok) throw new Error('Demo reset failed');
  return res.json();
}

export async function toggleDemoHighRisk(enabled) {
  const res = await fetch(`${API_BASE}/api/demo/toggle-high-risk?enabled=${enabled}`, {
    method: 'POST',
  });
  if (!res.ok) throw new Error('Toggle high risk failed');
  return res.json();
}
