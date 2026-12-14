import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  ReferenceLine,
} from 'recharts';
import { ArrowUpRight, ArrowDownRight, BellOff, Clock, ShieldCheck } from 'lucide-react';

const PERIODS = [
  { id: '7d', label: '7 Jours' },
  { id: '30d', label: '30 Jours' },
  { id: '90d', label: '90 Jours' },
];

function getScoreColor(score) {
  if (score >= 70) return '#34C759';
  if (score >= 50) return '#FF9500';
  return '#FF3B30';
}

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const pt = payload[0].payload;
  return (
    <div className="rounded-xl border border-[#E5E5EA] bg-white px-3 py-2 text-[11px] shadow-md">
      <p className="font-semibold text-[#1C1C1E]">{pt.label} ({pt.date})</p>
      <p className="mt-0.5 font-bold" style={{ color: getScoreColor(pt.score) }}>
        Score : {pt.score}/100
      </p>
      <p className="text-[#8E8E93]">
        Bonne : {pt.good_hours}h · À corriger : {pt.bad_hours}h
      </p>
    </div>
  );
}

export default function TrendsScreen({ trends, period, onPeriodChange, loading }) {
  const {
    posture_score,
    score_delta,
    daily_points,
    averages,
    good_hours_avg,
    bad_hours_avg,
    good_percentage,
    alert_summary,
  } = trends;

  const isPositive = score_delta >= 0;
  // For 30d/90d charts, keep X-axis readable by thinning ticks
  const tickInterval = period === '7d' ? 0 : period === '30d' ? 5 : 14;

  return (
    <div className="space-y-4 px-4 pb-6 pt-4">
      <header>
        <p className="text-[12px] font-medium text-[#8E8E93]">Évolution posturale de Léo</p>
        <h1 className="mt-0.5 text-[21px] font-bold tracking-tight text-[#1C1C1E]">Tendances</h1>
      </header>

      {/* Segmented Control: 7 Jours | 30 Jours | 90 Jours */}
      <div className="grid grid-cols-3 rounded-xl bg-[#E5E5EA]/70 p-1">
        {PERIODS.map((p) => {
          const active = period === p.id;
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => onPeriodChange(p.id)}
              className={`rounded-lg py-1.5 text-[12px] font-semibold transition-all ${
                active
                  ? 'bg-white text-[#007AFF] shadow-sm'
                  : 'text-[#8E8E93] hover:text-[#1C1C1E]'
              }`}
            >
              {p.label}
            </button>
          );
        })}
      </div>

      {/* Posture Score Card + Recharts BarChart */}
      <section className="pg-card p-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-[12px] font-medium text-[#8E8E93]">Score de posture moyen</p>
            <div className="mt-1 flex items-baseline gap-2">
              <span className="text-[32px] font-bold tracking-tight text-[#1C1C1E]">
                {posture_score}
                <span className="text-[16px] font-medium text-[#8E8E93]">/100</span>
              </span>
              <span
                className={`inline-flex items-center gap-0.5 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                  isPositive
                    ? 'bg-[#34C759]/12 text-[#248A3D]'
                    : 'bg-[#FF9500]/15 text-[#B26A00]'
                }`}
              >
                {isPositive ? (
                  <ArrowUpRight className="h-3.5 w-3.5" />
                ) : (
                  <ArrowDownRight className="h-3.5 w-3.5" />
                )}
                {isPositive ? `↑${Math.abs(score_delta)}%` : `↓${Math.abs(score_delta)}%`}
              </span>
            </div>
          </div>
          {loading && <span className="text-[10px] text-[#8E8E93]">Actualisation…</span>}
        </div>

        {/* Color Legend */}
        <div className="mt-2 flex items-center gap-3 text-[10px] font-medium text-[#8E8E93]">
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-[#34C759]" /> ≥ 70 Optimal
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-[#FF9500]" /> 50–69 Modéré
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-[#FF3B30]" /> &lt; 50 Vigilance
          </span>
        </div>

        <div className="mt-3 h-[175px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={daily_points} margin={{ top: 8, right: 4, left: -24, bottom: 0 }}>
              <XAxis
                dataKey="label"
                axisLine={false}
                tickLine={false}
                interval={tickInterval}
                tick={{ fill: '#8E8E93', fontSize: 10 }}
              />
              <YAxis
                domain={[0, 100]}
                ticks={[0, 50, 70, 100]}
                axisLine={false}
                tickLine={false}
                tick={{ fill: '#8E8E93', fontSize: 10 }}
              />
              <ReferenceLine y={70} stroke="#34C759" strokeDasharray="3 3" strokeOpacity={0.5} />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(0, 122, 255, 0.06)' }} />
              <Bar dataKey="score" radius={[6, 6, 0, 0]} maxBarSize={period === '7d' ? 28 : 12}>
                {daily_points.map((entry, idx) => (
                  <Cell key={`bar-${idx}`} fill={getScoreColor(entry.score)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* 3 Metric Average Cards */}
      <section className="grid grid-cols-3 gap-2.5">
        <div className="pg-card p-3 text-center">
          <p className="text-[10.5px] font-medium text-[#8E8E93]">Cou moyen</p>
          <p className="mt-1 text-[17px] font-bold text-[#1C1C1E]">{averages.neck_angle}°</p>
          <span
            className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[9.5px] font-semibold ${
              averages.neck_angle < 150
                ? 'bg-[#FF3B30]/10 text-[#FF3B30]'
                : 'bg-[#34C759]/12 text-[#248A3D]'
            }`}
          >
            Cible ≥ 150°
          </span>
        </div>

        <div className="pg-card p-3 text-center">
          <p className="text-[10.5px] font-medium text-[#8E8E93]">Dos moyen</p>
          <p className="mt-1 text-[17px] font-bold text-[#1C1C1E]">{averages.back_angle}°</p>
          <span
            className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[9.5px] font-semibold ${
              averages.back_angle < 165
                ? 'bg-[#FF3B30]/10 text-[#FF3B30]'
                : 'bg-[#34C759]/12 text-[#248A3D]'
            }`}
          >
            Cible ≥ 165°
          </span>
        </div>

        <div className="pg-card p-3 text-center">
          <p className="text-[10.5px] font-medium text-[#8E8E93]">Épaules</p>
          <p className="mt-1 text-[17px] font-bold text-[#1C1C1E]">{averages.shoulder_tilt}°</p>
          <span
            className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[9.5px] font-semibold ${
              averages.shoulder_tilt > 5
                ? 'bg-[#FF3B30]/10 text-[#FF3B30]'
                : 'bg-[#34C759]/12 text-[#248A3D]'
            }`}
          >
            Cible ≤ 5°
          </span>
        </div>
      </section>

      {/* Daily Posture Time Stacked Horizontal Bar */}
      <section className="pg-card p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#007AFF]" />
            <h3 className="text-[13.5px] font-semibold text-[#1C1C1E]">
              Temps de posture quotidien
            </h3>
          </div>
          <span className="text-[11px] font-semibold text-[#248A3D]">
            {good_percentage}% équilibré
          </span>
        </div>

        <div className="mt-3 flex h-3.5 w-full overflow-hidden rounded-full bg-[#E5E5EA]">
          <div
            className="h-full bg-[#34C759] transition-all duration-500"
            style={{ width: `${good_percentage}%` }}
          />
          <div
            className="h-full bg-[#FF9500] transition-all duration-500"
            style={{ width: `${100 - good_percentage}%` }}
          />
        </div>

        <div className="mt-2.5 flex items-center justify-between text-[11.5px]">
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#34C759]" />
            <span className="text-[#8E8E93]">Bonne posture :</span>
            <span className="font-semibold text-[#1C1C1E]">{good_hours_avg}h / j</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-[#FF9500]" />
            <span className="text-[#8E8E93]">À corriger :</span>
            <span className="font-semibold text-[#1C1C1E]">{bad_hours_avg}h / j</span>
          </div>
        </div>
      </section>

      {/* Weekly Alert Summary */}
      <section className="pg-card p-4">
        <div className="flex items-center gap-2">
          <BellOff className="h-4 w-4 text-[#007AFF]" />
          <h3 className="text-[13.5px] font-semibold text-[#1C1C1E]">
            Bilan des alertes silencieuses
          </h3>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2.5">
          <div className="rounded-xl bg-[#F2F2F7] p-3">
            <p className="text-[10.5px] text-[#8E8E93]">Total sur la période</p>
            <p className="mt-0.5 text-[18px] font-bold text-[#1C1C1E]">
              {alert_summary.total_alerts}
            </p>
          </div>
          <div className="rounded-xl bg-[#F2F2F7] p-3">
            <p className="text-[10.5px] text-[#8E8E93]">Durée moyenne</p>
            <p className="mt-0.5 text-[18px] font-bold text-[#1C1C1E]">
              {alert_summary.avg_duration_seconds}s
            </p>
          </div>
        </div>

        <div className="mt-3 rounded-xl border border-[#E5E5EA] bg-[#FAFAFC] p-3">
          <p className="text-[11px] font-semibold text-[#1C1C1E]">
            Zone la plus sollicitée :{' '}
            <span className="text-[#007AFF]">{alert_summary.primary_area}</span>
          </p>
          <p className="mt-1 flex items-start gap-1.5 text-[11.5px] leading-relaxed text-[#8E8E93]">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#34C759]" />
            {alert_summary.reassuring_note}
          </p>
        </div>
      </section>
    </div>
  );
}
