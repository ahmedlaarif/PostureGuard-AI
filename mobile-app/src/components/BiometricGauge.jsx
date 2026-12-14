import React from 'react';

/**
 * Circular SVG Biometric Gauge with dynamic stroke-dashoffset arc.
 * Adheres strictly to PostureGuard AI Clinical Design Tokens.
 */
export default function BiometricGauge({
  label,
  value,
  thresholdLabel,
  isRisk,
  progress,
}) {
  const size = 86;
  const strokeWidth = 7;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clampedProgress = Math.max(0.08, Math.min(1, progress));
  const strokeDashoffset = circumference * (1 - clampedProgress);

  const strokeColor = isRisk ? '#FF3B30' : '#34C759';
  const badgeBg = isRisk ? 'bg-[#FF3B30]/10 text-[#FF3B30]' : 'bg-[#34C759]/12 text-[#248A3D]';

  return (
    <div className="pg-card flex flex-col items-center px-2 py-3 text-center">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90 transform">
          {/* Background track */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#E5E5EA"
            strokeWidth={strokeWidth}
          />
          {/* Dynamic biometric value arc */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className="transition-all duration-500 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-[15px] font-bold tracking-tight text-[#1C1C1E]">
            {Number(value).toFixed(1)}°
          </span>
          <span className="text-[9px] font-medium text-[#8E8E93]">{thresholdLabel}</span>
        </div>
      </div>

      <p className="mt-2 text-[11px] font-semibold leading-tight text-[#1C1C1E]">{label}</p>

      <span
        className={`mt-1.5 inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-semibold ${badgeBg}`}
      >
        {isRisk ? 'Risque' : 'Normal'}
      </span>
    </div>
  );
}
