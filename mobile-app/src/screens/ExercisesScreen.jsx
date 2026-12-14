import React, { useState } from 'react';
import {
  Target,
  Activity,
  RotateCw,
  Sparkles,
  Feather,
  Clock,
  ChevronDown,
  ChevronUp,
  Stethoscope,
  MapPin,
  X,
  Info,
} from 'lucide-react';

const ICON_MAP = {
  target: Target,
  activity: Activity,
  'rotate-cw': RotateCw,
  sparkles: Sparkles,
  feather: Feather,
};

export default function ExercisesScreen({ exercisesData }) {
  const [expandedId, setExpandedId] = useState('chin-tucks');
  const [showKineModal, setShowKineModal] = useState(false);

  const {
    high_risk,
    risk_reason,
    current_score,
    demo_preview,
    exercises,
  } = exercisesData;

  const isPreviewBanner = !high_risk && Boolean(demo_preview?.high_risk);
  const showBanner = high_risk || isPreviewBanner;
  const bannerScore = isPreviewBanner ? demo_preview.score : current_score;
  const bannerReason = isPreviewBanner ? demo_preview.risk_reason : risk_reason;

  return (
    <div className="space-y-4 px-4 pb-6 pt-4">
      <header>
        <p className="text-[12px] font-medium text-[#8E8E93]">
          Exercices de démonstration (non validés cliniquement)
        </p>
        <h1 className="mt-0.5 text-[21px] font-bold tracking-tight text-[#1C1C1E]">
          Exercices doux
        </h1>
        <p className="mt-1 text-[12px] leading-relaxed text-[#8E8E93]">
          De courtes pauses ludiques de 2 minutes pour soulager le dos et la nuque de Léo.
        </p>
      </header>

      {/* Conditional High-Risk Banner (real score < 50 / chronic kyphosis, or explicit demo_preview) */}
      {showBanner && (
        <section className="rounded-[16px] border border-[#FF3B30]/30 bg-[#FF3B30]/[0.07] p-4 shadow-sm">
          <div className="flex items-start gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#FF3B30]/15 text-[#FF3B30]">
              <Stethoscope className="h-5 w-5" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-[13.5px] font-bold text-[#1C1C1E]">
                  {isPreviewBanner ? 'Aperçu démo — Accompagnement' : 'Accompagnement recommandé'}
                </h2>
                <span className="rounded-full bg-[#FF3B30] px-2 py-0.5 text-[10px] font-semibold text-white">
                  Score {bannerScore}/100
                </span>
              </div>
              <p className="mt-1 text-[12px] leading-relaxed text-[#1C1C1E]/80">
                {bannerReason}
              </p>
              <button
                type="button"
                onClick={() => setShowKineModal(true)}
                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#007AFF] px-4 py-2.5 text-[13px] font-semibold text-white shadow-sm transition hover:bg-[#0066D6] active:scale-[0.99]"
              >
                <MapPin className="h-4 w-4" />
                Trouver un kinésithérapeute
              </button>
            </div>
          </div>
        </section>
      )}

      {/* Exercise Library Cards */}
      <section className="space-y-3">
        {exercises.map((ex) => {
          const IconComponent = ICON_MAP[ex.icon] || Activity;
          const isExpanded = expandedId === ex.id;
          return (
            <article key={ex.id} className="pg-card overflow-hidden p-4">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-[#007AFF]/10 text-[#007AFF]">
                  <IconComponent className="h-5 w-5" />
                </div>

                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-[14.5px] font-bold text-[#1C1C1E]">{ex.title}</h3>
                      <p className="text-[11px] font-medium text-[#8E8E93]">{ex.english_name}</p>
                    </div>
                    {ex.recommended && (
                      <span className="shrink-0 rounded-full bg-[#34C759]/12 px-2 py-0.5 text-[10px] font-semibold text-[#248A3D]">
                        Recommandé
                      </span>
                    )}
                  </div>

                  {/* Metadata Badges: Duration + Difficulty */}
                  <div className="mt-2 flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex items-center gap-1 rounded-full bg-[#F2F2F7] px-2.5 py-0.5 text-[10.5px] font-semibold text-[#1C1C1E]">
                      <Clock className="h-3 w-3 text-[#007AFF]" />
                      {ex.duration}
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10.5px] font-semibold ${
                        ex.difficulty === 'Facile'
                          ? 'bg-[#34C759]/12 text-[#248A3D]'
                          : 'bg-[#FF9500]/15 text-[#B26A00]'
                      }`}
                    >
                      {ex.difficulty}
                    </span>
                  </div>

                  {/* Target Muscles */}
                  <div className="mt-2 flex flex-wrap gap-1">
                    {ex.target_muscles.map((muscle) => (
                      <span
                        key={muscle}
                        className="rounded-md border border-[#E5E5EA] bg-[#FAFAFC] px-2 py-0.5 text-[10px] font-medium text-[#8E8E93]"
                      >
                        {muscle}
                      </span>
                    ))}
                  </div>

                  {/* Clinical Rationale */}
                  <p className="mt-2.5 text-[12px] leading-relaxed text-[#1C1C1E]/85">
                    {ex.clinical_rationale}
                  </p>

                  {/* Expandable Gentle Steps */}
                  <button
                    type="button"
                    onClick={() => setExpandedId(isExpanded ? null : ex.id)}
                    className="mt-2.5 inline-flex items-center gap-1 text-[11.5px] font-semibold text-[#007AFF]"
                  >
                    {isExpanded ? 'Masquer les étapes' : 'Voir comment guider Léo'}
                    {isExpanded ? (
                      <ChevronUp className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" />
                    )}
                  </button>

                  {isExpanded && (
                    <ol className="mt-2.5 space-y-1.5 rounded-xl bg-[#F2F2F7] p-3 text-[11.5px] leading-relaxed text-[#1C1C1E]">
                      {ex.steps.map((step, index) => (
                        <li key={index} className="flex items-start gap-2">
                          <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#007AFF] text-[10px] font-bold text-white">
                            {index + 1}
                          </span>
                          <span>{step}</span>
                        </li>
                      ))}
                    </ol>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </section>

      {/* Guidance Modal (No invented practitioners) */}
      {showKineModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 backdrop-blur-[2px]">
          <div className="w-full max-w-[358px] rounded-[20px] bg-white p-5 shadow-xl">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <Stethoscope className="h-5 w-5 text-[#007AFF]" />
                <h3 className="text-[15px] font-bold text-[#1C1C1E]">
                  Consulter un professionnel
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setShowKineModal(false)}
                className="rounded-full p-1 text-[#8E8E93] hover:bg-[#F2F2F7]"
                aria-label="Fermer"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-2 text-[12px] leading-relaxed text-[#8E8E93]">
              Un bilan postural préventif peut être demandé auprès de votre pédiatre ou médecin
              traitant, qui pourra vous orienter vers un masseur-kinésithérapeute diplômé.
            </p>
            <div className="mt-3 rounded-xl border border-[#E5E5EA] bg-[#FAFAFC] p-3">
              <div className="flex items-start gap-2">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#007AFF]" />
                <div className="text-[11.5px] leading-relaxed text-[#1C1C1E]">
                  <p className="font-semibold">Prototype — Aucun annuaire intégré</p>
                  <p className="mt-1 text-[#8E8E93]">
                    Cette application de démonstration ne répertorie pas de praticiens réels. En
                    France, vous pouvez consulter l&apos;annuaire officiel de l&apos;Assurance
                    Maladie (annuairesante.ameli.fr).
                  </p>
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setShowKineModal(false)}
              className="mt-4 w-full rounded-xl bg-[#007AFF] py-2.5 text-[13px] font-semibold text-white"
            >
              Compris
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
