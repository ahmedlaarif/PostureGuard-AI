import React, { useCallback, useEffect, useRef, useState } from 'react';
import { RefreshCw, WifiOff } from 'lucide-react';
import {
  FALLBACK_DASHBOARD,
  FALLBACK_EXERCISES,
  FALLBACK_TRENDS,
  IS_FRONTEND_DEMO_MODE,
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

function OfflineNotice({ onRetry, retrying }) {
  return (
    <div className="flex h-full flex-col items-center justify-center px-6 py-10 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[#FF9500]/12 text-[#FF9500]">
        <WifiOff className="h-7 w-7" />
      </div>
      <h2 className="mt-4 text-[17px] font-bold text-[#1C1C1E]">Serveur backend hors ligne</h2>
      <p className="mt-2 text-[12.5px] leading-relaxed text-[#8E8E93]">
        Impossible de joindre l&apos;API locale sur{' '}
        <code className="rounded bg-white px-1.5 py-0.5 text-[11px] text-[#1C1C1E]">
          http://127.0.0.1:8000
        </code>
        . Aucune donnée fictive n&apos;est affichée en mode normal.
      </p>
      <button
        type="button"
        disabled={retrying}
        onClick={onRetry}
        className="mt-5 inline-flex items-center gap-2 rounded-xl bg-[#007AFF] px-4 py-2.5 text-[13px] font-semibold text-white shadow-sm transition hover:bg-[#0066D6] disabled:opacity-60"
      >
        <RefreshCw className={`h-4 w-4 ${retrying ? 'animate-spin' : ''}`} />
        {retrying ? 'Reconnexion…' : 'Réessayer'}
      </button>
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [dashboard, setDashboard] = useState(IS_FRONTEND_DEMO_MODE ? FALLBACK_DASHBOARD : null);
  const [period, setPeriod] = useState('7d');
  const [trends, setTrends] = useState(IS_FRONTEND_DEMO_MODE ? FALLBACK_TRENDS : null);
  const [trendsLoading, setTrendsLoading] = useState(false);
  const [exercisesData, setExercisesData] = useState(
    IS_FRONTEND_DEMO_MODE ? FALLBACK_EXERCISES : null
  );
  const [wsConnected, setWsConnected] = useState(false);
  const [apiOffline, setApiOffline] = useState(false);
  const [retrying, setRetrying] = useState(false);
  const [highRiskPreview, setHighRiskPreview] = useState(false);

  // Keep latest period in a ref so the WebSocket effect never reconnects on period changes
  const periodRef = useRef(period);
  useEffect(() => {
    periodRef.current = period;
  }, [period]);

  const loadDashboard = useCallback(async () => {
    try {
      const data = await fetchDashboard();
      setDashboard(data);
      setApiOffline(false);
    } catch {
      if (IS_FRONTEND_DEMO_MODE) {
        setDashboard((prev) => prev || FALLBACK_DASHBOARD);
      } else {
        setApiOffline(true);
      }
    }
  }, []);

  const loadTrends = useCallback(async (selectedPeriod) => {
    setTrendsLoading(true);
    try {
      const data = await fetchTrends(selectedPeriod);
      setTrends(data);
      setApiOffline(false);
    } catch {
      if (IS_FRONTEND_DEMO_MODE) {
        setTrends((prev) => prev || FALLBACK_TRENDS);
      } else {
        setApiOffline(true);
      }
    } finally {
      setTrendsLoading(false);
    }
  }, []);

  const loadExercises = useCallback(async () => {
    try {
      const data = await fetchExercises();
      setExercisesData(data);
      setApiOffline(false);
    } catch {
      if (IS_FRONTEND_DEMO_MODE) {
        setExercisesData((prev) => prev || FALLBACK_EXERCISES);
      } else {
        setApiOffline(true);
      }
    }
  }, []);

  // Initial load on mount
  useEffect(() => {
    loadDashboard();
    loadTrends(periodRef.current);
    loadExercises();
  }, [loadDashboard, loadTrends, loadExercises]);

  // Real-time WebSocket subscription (/ws/live) — independent of `period`
  useEffect(() => {
    let ws;
    let reconnectTimer;
    let isMounted = true;

    const connect = () => {
      try {
        ws = new WebSocket(getWebSocketUrl());
        ws.onopen = () => {
          if (isMounted) {
            setWsConnected(true);
            setApiOffline(false);
          }
        };
        ws.onmessage = (event) => {
          if (!isMounted) return;
          try {
            const msg = JSON.parse(event.data);
            if (msg.dashboard) {
              setDashboard(msg.dashboard);
              setApiOffline(false);
            }
            if (msg.type === 'alert') {
              loadTrends(periodRef.current);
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
  }, [loadExercises, loadTrends]);

  const handleRetry = async () => {
    setRetrying(true);
    try {
      await Promise.all([loadDashboard(), loadTrends(periodRef.current), loadExercises()]);
    } finally {
      setRetrying(false);
    }
  };

  const handlePeriodChange = (newPeriod) => {
    setPeriod(newPeriod);
    loadTrends(newPeriod);
  };

  const handleSimulateAlert = async () => {
    await triggerDemoAlert();
    await loadDashboard();
    await loadTrends(periodRef.current);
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
    await loadExercises();
    if (enabled) setActiveTab('exercises');
  };

  const renderMainContent = () => {
    if (!IS_FRONTEND_DEMO_MODE && apiOffline && !dashboard) {
      return <OfflineNotice onRetry={handleRetry} retrying={retrying} />;
    }

    if (activeTab === 'dashboard') {
      if (!dashboard) return <OfflineNotice onRetry={handleRetry} retrying={retrying} />;
      return <DashboardScreen dashboard={dashboard} wsConnected={wsConnected} />;
    }
    if (activeTab === 'trends') {
      if (!trends) return <OfflineNotice onRetry={handleRetry} retrying={retrying} />;
      return (
        <TrendsScreen
          trends={trends}
          period={period}
          onPeriodChange={handlePeriodChange}
          loading={trendsLoading}
        />
      );
    }
    if (activeTab === 'exercises') {
      if (!exercisesData) return <OfflineNotice onRetry={handleRetry} retrying={retrying} />;
      return <ExercisesScreen exercisesData={exercisesData} />;
    }
    if (!dashboard) return <OfflineNotice onRetry={handleRetry} retrying={retrying} />;
    return (
      <ProfileScreen
        dashboard={dashboard}
        demoModeEnabled={Boolean(exercisesData?.demo_mode)}
        highRiskPreview={highRiskPreview}
        onSimulateAlert={handleSimulateAlert}
        onResetGood={handleResetGood}
        onToggleHighRisk={handleToggleHighRisk}
      />
    );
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
          <div className="hidden h-4 w-24 rounded-full bg-[#1C1C1E]/90 sm:block" />
          <span className="text-[10.5px] text-[#8E8E93]">PostureGuard</span>
        </div>

        {/* Scrollable Screen Content */}
        <main className="mobile-scroll flex-1 overflow-y-auto">{renderMainContent()}</main>

        {/* Bottom Navigation */}
        <BottomNav
          activeTab={activeTab}
          onChange={setActiveTab}
          hasActiveAlert={dashboard?.state === 'ALERT_SENT'}
        />
      </div>
    </div>
  );
}
