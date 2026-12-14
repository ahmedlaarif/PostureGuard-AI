import React from 'react';
import {
  BellOff,
  CheckCircle2,
  Clock,
  Lock,
  ShieldCheck,
  AlertCircle,
  Timer,
} from 'lucide-react';
import BiometricGauge from '../components/BiometricGauge';

function formatDuration(seconds) {
  const s = Math.max(0, Math.round(seconds || 0));
  if (s < 60) return `${s}s`;
  const mins = Math.floor(s / 60);
  const rem = s % 60;
  if (mins < 60) return rem > 0 ? `${mins} min ${rem}s` : `${mins} min`;
  const hrs = Math.floor(mins / 60);
  return `${hrs}h ${mins % 60}m`;
}

function formatFrenchTime(isoStr) {
  try {
    const dt = new Date(isoStr);
    const now = new Date();
    const diffMs = now.getTime() - dt.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    if (diffMins < 1) return "À l'instant";
    if (diffMins < 60) return `Il y a ${diffMins} min`;
    const isToday = dt.toDateString() === now.toDateString();
    const timePart = dt.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
    if (isToday) return `Aujourd'hui · ${timePart}`;
    return `Hier · ${timePart}`;
  } catch {
    return 'Récent';
  }
}

export default function DashboardScreen({ dashboard, wsConnected, isStandaloneDemo = false }) {
  const {
    caregiver_name,
    child_name,
    child_age,
    state,
    status_label,
    status_subtitle,
    duration_seconds,
    visibility_ok,
    angles,
    recent_alerts,
  } = dashboard;

  const isAlert = state === 'ALERT_SENT';
  const isCounting = state === 'COUNTING';

  const statusBorderColor = isAlert
    ? '#FF3B30'
    : isCounting
      ? '#FF9500'
      : '#34C759';

  const statusBadgeClasses = isAlert
    ? 'bg-[#FF3B30]/10 text-[#FF3B30]'
    : isCounting
      ? 'bg-[#FF9500]/12 text-[#B26A00]'
      : 'bg-[#34C759]/12 text-[#248A3D]';

  // Map angles cleanly to [0..1] gauge arc progress
  const neckProgress = (angles.neck_angle - 110) / (180 - 110);
  const backProgress = (angles.back_angle - 130) / (180 - 130);
  const tiltProgress = Math.max(0.12, 1 - angles.shoulder_tilt / 12);

  return (
    <div className="space-y-4 px-4 pb-6 pt-4">
      {/* Header: Greeting + Child Name + Connection Status Dot */}
      <header className="flex items-start justify-between">
        <div>
          <p className="text-[12px] font-medium text-[#8E8E93]">PostureGuard AI · Application Mère</p>
          <h1 className="mt-0.5 text-[21px] font-bold tracking-tight text-[#1C1C1E]">
            Bonjour, {caregiver_name}
          </h1>
          <div className="mt-1 flex items-center gap-2">
            <span className="inline-flex items-center rounded-full bg-[#007AFF]/10 px-2.5 py-0.5 text-[11px] font-semibold text-[#007AFF]">
              Suivi de {child_name} · {child_age} ans
            </span>
          </div>
        </div>

        <div className="flex flex-col items-end gap-1 pt-1">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-[#E5E5EA] bg-white px-2.5 py-1 shadow-sm">
            <span
              className={`h-2 w-2 rounded-full ${
                isStandaloneDemo
                  ? 'bg-[#007AFF]'
                  : wsConnected
                    ? 'animate-pulse bg-[#34C759]'
                    : 'bg-[#FF9500]'
              }`}
            />
            <span className="text-[10px] font-semibold text-[#1C1C1E]">
              {isStandaloneDemo ? 'Mode démo' : wsConnected ? 'En direct' : 'Hors ligne'}
            </span>
          </div>
          <span className="inline-flex items-center gap-1 text-[10px] text-[#8E8E93]">
            <BellOff className="h-3 w-3" /> Mode silencieux
          </span>
        </div>
      </header>

      {/* Live Status Card */}
      <section
        className="pg-card overflow-hidden p-4 transition-all duration-300"
        style={{ borderLeft: `5px solid ${statusBorderColor}` }}
      >
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2">
            {isAlert ? (
              <AlertCircle className="h-5 w-5 shrink-0 text-[#FF3B30]" />
            ) : isCounting ? (
              <Timer className="h-5 w-5 shrink-0 text-[#FF9500]" />
            ) : (
              <CheckCircle2 className="h-5 w-5 shrink-0 text-[#34C759]" />
            )}
            <h2 className="text-[15px] font-bold leading-snug text-[#1C1C1E]">
              {status_label}
            </h2>
          </div>
          <span
            className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${statusBadgeClasses}`}
          >
            {isAlert ? 'Alerte 30s+' : isCounting ? `${Math.round(duration_seconds)}s / 30s` : 'Serein'}
          </span>
        </div>

        <p className="mt-1.5 text-[12.5px] leading-relaxed text-[#8E8E93]">{status_subtitle}</p>

        {/* Counting progress bar toward 30-second Golden Rule */}
        {isCounting && (
          <div className="mt-3">
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#E5E5EA]">
              <div
                className="h-full rounded-full bg-[#FF9500] transition-all duration-300"
                style={{ width: `${Math.min(100, (duration_seconds / 30) * 100)}%` }}
              />
            </div>
          </div>
        )}

        <div className="mt-3 flex items-center justify-between border-t border-[#E5E5EA] pt-2.5 text-[11.5px]">
          <span className="inline-flex items-center gap-1.5 font-medium text-[#8E8E93]">
            <Clock className="h-3.5 w-3.5 text-[#007AFF]" />
            Durée maintenue
          </span>
          <span className="font-semibold text-[#1C1C1E]">
            {formatDuration(duration_seconds)}
            {!visibility_ok && ' (pause occlusion)'}
          </span>
        </div>
      </section>

      {/* 3 Circular SVG Biometric Gauges */}
      <section>
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-[13px] font-semibold text-[#1C1C1E]">Mesures biométriques en direct</h3>
          <span className="text-[11px] text-[#8E8E93]">Seuils de démo</span>
        </div>
        <div className="grid grid-cols-3 gap-2.5">
          <BiometricGauge
            label="Angle Cervical"
            value={angles.neck_angle}
            thresholdLabel="Min 150°"
            isRisk={angles.neck_status === 'risk'}
            progress={neckProgress}
          />
          <BiometricGauge
            label="Dos / Cyphose"
            value={angles.back_angle}
            thresholdLabel="Min 165°"
            isRisk={angles.back_status === 'risk'}
            progress={backProgress}
          />
          <BiometricGauge
            label="Épaules"
            value={angles.shoulder_tilt}
            thresholdLabel="Max 5°"
            isRisk={angles.tilt_status === 'risk'}
            progress={tiltProgress}
          />
        </div>
      </section>

      {/* Silent Alert Log */}
      <section className="pg-card p-4">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BellOff className="h-4 w-4 text-[#007AFF]" />
            <h3 className="text-[14px] font-semibold text-[#1C1C1E]">
              Journal des alertes silencieuses
            </h3>
          </div>
          <span className="rounded-full bg-[#F2F2F7] px-2 py-0.5 text-[10.5px] font-semibold text-[#8E8E93]">
            {recent_alerts.length} récentes
          </span>
        </div>

        {recent_alerts.length === 0 ? (
          <p className="py-4 text-center text-[12.5px] text-[#8E8E93]">
            Aucune alerte silencieuse enregistrée aujourd&apos;hui. Bravo à {child_name} !
          </p>
        ) : (
          <ul className="divide-y divide-[#E5E5EA]">
            {recent_alerts.slice(0, 5).map((alert) => {
              const isHigh = alert.severity === 'alert';
              return (
                <li key={alert.id} className="flex items-start gap-3 py-2.5 first:pt-0 last:pb-0">
                  <span
                    className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: isHigh ? '#FF3B30' : '#FF9500' }}
                  />
                  <div className="min-w-0 flex-1">
                    <p className="text-[12.5px] font-medium leading-snug text-[#1C1C1E]">
                      {alert.message}
                    </p>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-[10.5px] text-[#8E8E93]">
                      <span className="rounded bg-[#F2F2F7] px-1.5 py-0.5 font-semibold text-[#1C1C1E]">
                        Durée : {alert.duration_seconds}s
                      </span>
                      <span>Cou {alert.neck_angle}°</span>
                      <span>·</span>
                      <span>Dos {alert.back_angle}°</span>
                      <span>·</span>
                      <span>{formatFrenchTime(alert.timestamp)}</span>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      {/* Prominent Privacy First Badge */}
      <section className="flex items-center gap-3 rounded-[16px] border border-[#007AFF]/20 bg-[#007AFF]/[0.06] px-4 py-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#007AFF]/12 text-[#007AFF]">
          <Lock className="h-4 w-4" />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-[#007AFF]" />
            <p className="text-[12px] font-bold text-[#1C1C1E]">
              Privacy First · Confidentialité garantie
            </p>
          </div>
          <p className="mt-0.5 text-[11px] leading-snug text-[#8E8E93]">
            Aucune vidéo enregistrée ou stockée · No video is recorded or stored.
          </p>
        </div>
      </section>
    </div>
  );
}
