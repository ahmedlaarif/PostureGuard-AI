/**
 * PostureGuard AI — API & WebSocket Client for Application Mère
 * Connects via Vite proxy (/api, /ws) or VITE_API_BASE_URL.
 * When VITE_DEMO_MODE=true, App.jsx runs strictly on bundled synthetic data
 * with zero network calls.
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
