import React, { useState } from 'react';
import {
  User,
  ShieldCheck,
  Lock,
  BellOff,
  Sliders,
  AlertTriangle,
  CheckCircle2,
  Stethoscope,
} from 'lucide-react';

export default function ProfileScreen({
  dashboard,
  demoModeEnabled,
  highRiskPreview,
  onSimulateAlert,
  onResetGood,
  onToggleHighRisk,
}) {
  const [busyAction, setBusyAction] = useState(null);

  const runAction = async (key, fn) => {
    setBusyAction(key);
    try {
      await fn();
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <div className="space-y-4 px-4 pb-6 pt-4">
      <header>
        <p className="text-[12px] font-medium text-[#8E8E93]">Paramètres &amp; Confidentialité</p>
        <h1 className="mt-0.5 text-[21px] font-bold tracking-tight text-[#1C1C1E]">Profil</h1>
      </header>

      {/* Family Profile Card */}
      <section className="pg-card flex items-center gap-3.5 p-4">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-[#007AFF]/12 text-[#007AFF]">
          <User className="h-6 w-6" />
        </div>
        <div>
          <h2 className="text-[15px] font-bold text-[#1C1C1E]">
            {dashboard.caregiver_name} (Maman)
          </h2>
          <p className="text-[12px] text-[#8E8E93]">
            Enfant suivi : <span className="font-semibold text-[#1C1C1E]">{dashboard.child_name}</span> ·{' '}
            {dashboard.child_age} ans
          </p>
        </div>
      </section>

      {/* Privacy-by-Design Commitment */}
      <section className="pg-card space-y-3 p-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[#007AFF]" />
          <h3 className="text-[13.5px] font-semibold text-[#1C1C1E]">
            Architecture Privacy-by-Design
          </h3>
        </div>
        <ul className="space-y-2 text-[12px] text-[#8E8E93]">
          <li className="flex items-start gap-2">
            <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#34C759]" />
            <span>
              <strong className="text-[#1C1C1E]">Zéro vidéo stockée :</strong> les images restent en
              mémoire vive locale sur le capteur Edge AI.
            </span>
          </li>
          <li className="flex items-start gap-2">
            <BellOff className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#007AFF]" />
            <span>
              <strong className="text-[#1C1C1E]">Alertes 100% silencieuses :</strong> aucune alarme
              sonore stressante pour l&apos;enfant ou la famille.
            </span>
          </li>
        </ul>
      </section>

      {/* Demonstration Thresholds Reference */}
      <section className="pg-card p-4">
        <div className="mb-2.5 flex items-center gap-2">
          <Sliders className="h-4 w-4 text-[#007AFF]" />
          <h3 className="text-[13.5px] font-semibold text-[#1C1C1E]">
            Seuils de démonstration (non validés cliniquement)
          </h3>
        </div>
        <div className="divide-y divide-[#E5E5EA] text-[12px]">
          <div className="flex items-center justify-between py-2">
            <span className="text-[#8E8E93]">Angle cervical (cou)</span>
            <span className="font-semibold text-[#1C1C1E]">Alerte si &lt; 150°</span>
          </div>
          <div className="flex items-center justify-between py-2">
            <span className="text-[#8E8E93]">Angle dorsal (cyphose)</span>
            <span className="font-semibold text-[#1C1C1E]">Alerte si &lt; 165°</span>
          </div>
          <div className="flex items-center justify-between py-2">
            <span className="text-[#8E8E93]">Inclinaison épaules</span>
            <span className="font-semibold text-[#1C1C1E]">Asymétrie si &gt; 5°</span>
          </div>
          <div className="flex items-center justify-between py-2">
            <span className="text-[#8E8E93]">Règle d&apos;or de persistance</span>
            <span className="font-semibold text-[#007AFF]">30 secondes continues</span>
          </div>
        </div>
      </section>

      {/* Interactive Demo Controls (only active when backend runs with POSTUREGUARD_DEMO=1) */}
      <section className="pg-card space-y-2.5 p-4">
        <h3 className="text-[13.5px] font-semibold text-[#1C1C1E]">
          Outils de démonstration MVP
        </h3>
        {!demoModeEnabled ? (
          <p className="text-[11.5px] leading-relaxed text-[#8E8E93]">
            Les contrôles de simulation sont désactivés en mode normal. Démarrez le backend avec{' '}
            <code className="rounded bg-[#F2F2F7] px-1 py-0.5 text-[10.5px] text-[#1C1C1E]">
              POSTUREGUARD_DEMO=1
            </code>{' '}
            pour activer les aperçus simulés.
          </p>
        ) : (
          <>
            <p className="text-[11.5px] text-[#8E8E93]">
              Testez en un clic les alertes temps réel et l&apos;aperçu de bannière risque élevé.
            </p>

            <div className="grid grid-cols-2 gap-2 pt-1">
              <button
                type="button"
                disabled={busyAction !== null}
                onClick={() => runAction('alert', onSimulateAlert)}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-[#FF3B30]/30 bg-[#FF3B30]/10 px-3 py-2 text-[11.5px] font-semibold text-[#FF3B30] transition hover:bg-[#FF3B30]/15 disabled:opacity-50"
              >
                <AlertTriangle className="h-3.5 w-3.5" />
                Simuler alerte 30s
              </button>

              <button
                type="button"
                disabled={busyAction !== null}
                onClick={() => runAction('good', onResetGood)}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-[#34C759]/30 bg-[#34C759]/12 px-3 py-2 text-[11.5px] font-semibold text-[#248A3D] transition hover:bg-[#34C759]/20 disabled:opacity-50"
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                Bonne posture
              </button>
            </div>

            <button
              type="button"
              disabled={busyAction !== null}
              onClick={() => runAction('risk', () => onToggleHighRisk(!highRiskPreview))}
              className={`flex w-full items-center justify-between rounded-xl border px-3 py-2.5 text-[12px] font-semibold transition ${
                highRiskPreview
                  ? 'border-[#FF3B30]/40 bg-[#FF3B30]/10 text-[#FF3B30]'
                  : 'border-[#E5E5EA] bg-[#F2F2F7] text-[#1C1C1E]'
              }`}
            >
              <span className="inline-flex items-center gap-2">
                <Stethoscope className="h-4 w-4" />
                Prévisualiser bannière Risque Élevé (&lt;50)
              </span>
              <span>{highRiskPreview ? 'Actif' : 'Inactif'}</span>
            </button>
          </>
        )}
      </section>
    </div>
  );
}
