import React, { useCallback, useEffect, useState } from 'react';
import {
  FALLBACK_DASHBOARD,
  FALLBACK_TRENDS,
  fetchDashboard,
  fetchExercises,
  fetchTrends,
  getWebSocketUrl,
  toggleDemoHighRisk,
  triggerDemoAlert,
  triggerDemoResetGood,
} from './api/client';
import BottomNav from './components/BottomNav';
import DashboardScreen from './screens/DashboardScreen';
import TrendsScreen from './screens/TrendsScreen';
import ExercisesScreen from './screens/ExercisesScreen';
import ProfileScreen from './screens/ProfileScreen';

const FALLBACK_EXERCISES = {
  high_risk: false,
  risk_reason: null,
  current_score: 78,
  chronic_kyphosis_detected: false,
  detected_pathologies: ['neck'],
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

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [dashboard, setDashboard] = useState(FALLBACK_DASHBOARD);
  const [period, setPeriod] = useState('7d');
  const [trends, setTrends] = useState(FALLBACK_TRENDS);
  const [trendsLoading, setTrendsLoading] = useState(false);
  const [exercisesData, setExercisesData] = useState(FALLBACK_EXERCISES);
  const [wsConnected, setWsConnected] = useState(false);
  const [highRiskPreview, setHighRiskPreview] = useState(false);

  const loadDashboard = useCallback(async () => {
    try {
      const data = await fetchDashboard();
      setDashboard(data);
    } catch {
      // Keep fallback state if backend is not yet started
    }
  }, []);

  const loadTrends = useCallback(async (selectedPeriod) => {
    setTrendsLoading(true);
    try {
      const data = await fetchTrends(selectedPeriod);
      setTrends(data);
    } catch {
      // Keep fallback trends
    } finally {
      setTrendsLoading(false);
    }
  }, []);

  const loadExercises = useCallback(async (overrideHighRisk = null) => {
    try {
      const data = await fetchExercises(overrideHighRisk);
      setExercisesData(data);
    } catch {
      // Keep fallback exercises
    }
  }, []);

  // Initial load
  useEffect(() => {
    loadDashboard();
    loadTrends(period);
    loadExercises();
  }, [loadDashboard, loadTrends, loadExercises, period]);

  // Real-time WebSocket subscription (/ws/live) with automatic reconnect
  useEffect(() => {
    let ws;
    let reconnectTimer;
    let isMounted = true;

    const connect = () => {
      try {
        ws = new WebSocket(getWebSocketUrl());
        ws.onopen = () => {
          if (isMounted) setWsConnected(true);
        };
        ws.onmessage = (event) => {
          if (!isMounted) return;
          try {
            const msg = JSON.parse(event.data);
            if (msg.dashboard) {
              setDashboard(msg.dashboard);
            }
            if (msg.type === 'alert') {
              loadTrends(period);
              loadExercises();
            }
          } catch {
            // Ignore malformed socket frames
          }
        };
        ws.onclose = () => {
          if (!isMounted) return;
          setWsConnected(false);
          reconnectTimer = setTimeout(connect, 3000);
        };
        ws.onerror = () => {
          ws.close();
        };
      } catch {
        reconnectTimer = setTimeout(connect, 3000);
      }
    };

    connect();

    return () => {
      isMounted = false;
      clearTimeout(reconnectTimer);
      if (ws) ws.close();
    };
  }, [loadExercises, loadTrends, period]);

  const handlePeriodChange = (newPeriod) => {
    setPeriod(newPeriod);
    loadTrends(newPeriod);
  };

  const handleSimulateAlert = async () => {
    await triggerDemoAlert();
    await loadDashboard();
    await loadTrends(period);
    setActiveTab('dashboard');
  };

  const handleResetGood = async () => {
    await triggerDemoResetGood();
    await loadDashboard();
    setActiveTab('dashboard');
  };

  const handleToggleHighRisk = async (enabled) => {
    setHighRiskPreview(enabled);
    await toggleDemoHighRisk(enabled);
    await loadExercises(enabled);
    if (enabled) setActiveTab('exercises');
  };

  return (
    <div className="flex min-h-screen w-full items-center justify-center bg-[#E5E5EA] sm:py-6">
      {/* Centered 390px Mobile Viewport Container */}
      <div className="relative flex h-screen w-full max-w-[390px] flex-col overflow-hidden bg-[#F2F2F7] sm:h-[844px] sm:rounded-[38px] sm:border-[8px] sm:border-[#1C1C1E] sm:shadow-2xl">
        {/* Subtle iOS-style status bar */}
        <div className="flex shrink-0 items-center justify-between bg-[#F2F2F7] px-6 pb-1.5 pt-2.5 text-[11px] font-semibold text-[#1C1C1E]">
          <span>
            {new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
          </span>
          <div className="h-4 w-24 rounded-full bg-[#1C1C1E]/90 sm:block hidden" />
          <span className="text-[10.5px] text-[#8E8E93]">PostureGuard</span>
        </div>

        {/* Scrollable Screen Content */}
        <main className="mobile-scroll flex-1 overflow-y-auto">
          {activeTab === 'dashboard' && (
            <DashboardScreen dashboard={dashboard} wsConnected={wsConnected} />
          )}
          {activeTab === 'trends' && (
            <TrendsScreen
              trends={trends}
              period={period}
              onPeriodChange={handlePeriodChange}
              loading={trendsLoading}
            />
          )}
          {activeTab === 'exercises' && <ExercisesScreen exercisesData={exercisesData} />}
          {activeTab === 'profile' && (
            <ProfileScreen
              dashboard={dashboard}
              highRiskPreview={highRiskPreview}
              onSimulateAlert={handleSimulateAlert}
              onResetGood={handleResetGood}
              onToggleHighRisk={handleToggleHighRisk}
            />
          )}
        </main>

        {/* Bottom Navigation */}
        <BottomNav
          activeTab={activeTab}
          onChange={setActiveTab}
          hasActiveAlert={dashboard.state === 'ALERT_SENT'}
        />
      </div>
    </div>
  );
}
