/**
 * PostureGuard AI — Bundled Synthetic Demo Data (zero network calls).
 * Used strictly when VITE_DEMO_MODE=true (e.g., standalone Android demo APK).
 * All names, measurements, and alerts are fictional.
 */

const FRENCH_WEEKDAYS = ['Dim', 'Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam'];
const FRENCH_MONTHS = [
  'janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin',
  'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.',
];

function buildDailySeries(days, period) {
  const last7Scores = [72, 76, 84, 65, 81, 88, 80]; // avg = 78
  const prev7Scores = [68, 74, 71, 76, 66, 79, 77]; // avg = 73 (+5 delta)
  const today = new Date();
  const points = [];

  for (let offset = days - 1; offset >= 0; offset--) {
    const dt = new Date(today);
    dt.setDate(today.getDate() - offset);
    const isoDate = dt.toISOString().slice(0, 10);

    let score;
    if (offset < 7) {
      score = last7Scores[6 - offset];
    } else if (offset < 14) {
      score = prev7Scores[13 - offset];
    } else {
      // Deterministic gentle upward wave (no Math.random so renders are stable)
      const wave = Math.round(Math.sin(offset * 0.7) * 9 + Math.cos(offset * 0.3) * 5);
      const progress = ((89 - Math.min(offset, 89)) / 76) * 12;
      score = Math.max(46, Math.min(92, Math.round(63 + progress + wave)));
    }

    const totalHours = Number((3.6 + ((offset * 17) % 15) * 0.1).toFixed(2));
    const badRatio = Math.max(0.05, Math.min(0.6, (100 - score) / 100));
    const badHours = Number((totalHours * badRatio).toFixed(2));
    const goodHours = Number(Math.max(0, totalHours - badHours).toFixed(2));

    const label =
      period === '7d'
        ? FRENCH_WEEKDAYS[dt.getDay()]
        : `${dt.getDate()} ${FRENCH_MONTHS[dt.getMonth()]}`;

    points.push({
      date: isoDate,
      label,
      score,
      good_hours: goodHours,
      bad_hours: badHours,
      total_hours: totalHours,
      alert_count: Math.max(0, Math.round((100 - score) / 9)),
      avg_neck_angle: Number((144 + (score / 100) * 24).toFixed(1)),
      avg_back_angle: Number((156 + (score / 100) * 18).toFixed(1)),
      avg_shoulder_tilt: Number(Math.max(1.1, 5.6 - (score / 100) * 3.6).toFixed(1)),
    });
  }

  return points;
}

export function buildDemoTrends(period = '7d') {
  const days = { '7d': 7, '30d': 30, '90d': 90 }[period] || 7;
  const daily_points = buildDailySeries(days, period);
  const n = daily_points.length;

  const posture_score = Math.round(daily_points.reduce((acc, p) => acc + p.score, 0) / n);
  const score_delta = period === '7d' ? 5 : period === '30d' ? 5 : 4;
  const avgNeck = Number((daily_points.reduce((a, p) => a + p.avg_neck_angle, 0) / n).toFixed(1));
  const avgBack = Number((daily_points.reduce((a, p) => a + p.avg_back_angle, 0) / n).toFixed(1));
  const avgTilt = Number(
    (daily_points.reduce((a, p) => a + p.avg_shoulder_tilt, 0) / n).toFixed(1)
  );
  const good_hours_avg = Number(
    (daily_points.reduce((a, p) => a + p.good_hours, 0) / n).toFixed(1)
  );
  const bad_hours_avg = Number((daily_points.reduce((a, p) => a + p.bad_hours, 0) / n).toFixed(1));
  const good_percentage = Math.round(
    (good_hours_avg / Math.max(good_hours_avg + bad_hours_avg, 0.1)) * 100
  );
  const total_alerts = daily_points.reduce((a, p) => a + p.alert_count, 0);

  return {
    period,
    posture_score,
    score_delta,
    daily_points,
    averages: {
      neck_angle: avgNeck,
      back_angle: avgBack,
      shoulder_tilt: avgTilt,
    },
    good_hours_avg,
    bad_hours_avg,
    good_percentage,
    alert_summary: {
      total_alerts,
      avg_duration_seconds: 35,
      primary_area: 'Zone cervicale (tête penchée)',
      reassuring_note:
        'Très belle progression : Léo maintient une posture équilibrée la majorité du temps.',
    },
  };
}

export function createInitialDemoDashboard() {
  const now = Date.now();
  return {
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
        id: 5,
        status: 'bad_posture',
        duration_seconds: 34,
        neck_angle: 144.2,
        back_angle: 158.4,
        shoulder_tilt: 3.1,
        pathology: 'neck,kyphosis',
        severity: 'alert',
        message: "Tête penchée vers l'avant pendant 34s pendant les devoirs",
        timestamp: new Date(now - 28 * 60 * 1000).toISOString(),
      },
      {
        id: 4,
        status: 'bad_posture',
        duration_seconds: 31,
        neck_angle: 146.8,
        back_angle: 167.2,
        shoulder_tilt: 2.4,
        pathology: 'neck',
        severity: 'warning',
        message: 'Inclinaison cervicale détectée pendant 31s (lecture)',
        timestamp: new Date(now - 135 * 60 * 1000).toISOString(),
      },
      {
        id: 3,
        status: 'bad_posture',
        duration_seconds: 42,
        neck_angle: 152.1,
        back_angle: 159.0,
        shoulder_tilt: 3.6,
        pathology: 'kyphosis',
        severity: 'alert',
        message: 'Dos légèrement arrondi maintenu pendant 42s',
        timestamp: new Date(now - 340 * 60 * 1000).toISOString(),
      },
      {
        id: 2,
        status: 'bad_posture',
        duration_seconds: 32,
        neck_angle: 155.4,
        back_angle: 168.5,
        shoulder_tilt: 6.2,
        pathology: 'tilt',
        severity: 'warning',
        message: 'Épaule droite affaissée observée pendant 32s',
        timestamp: new Date(now - 27 * 60 * 60 * 1000).toISOString(),
      },
      {
        id: 1,
        status: 'bad_posture',
        duration_seconds: 36,
        neck_angle: 143.5,
        back_angle: 161.2,
        shoulder_tilt: 2.9,
        pathology: 'neck,kyphosis',
        severity: 'alert',
        message: 'Mauvaise posture détectée pendant plus de 30 secondes',
        timestamp: new Date(now - 30 * 60 * 60 * 1000).toISOString(),
      },
    ],
    last_updated: new Date(now).toISOString(),
  };
}

export function createDemoExercises(highRiskPreview = false) {
  return {
    high_risk: false,
    risk_reason: null,
    current_score: 78,
    chronic_kyphosis_detected: false,
    detected_pathologies: ['neck', 'kyphosis'],
    demo_mode: true,
    demo_preview: highRiskPreview
      ? {
          high_risk: true,
          score: 44,
          risk_reason:
            'Aperçu démo (données fictives) : score simulé à 44/100 et signes répétés de dos arrondi (< 165°). Un bilan préventif est conseillé.',
        }
      : null,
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
          "Réaligne doucement la tête au-dessus des épaules et soulage la tension cervicale liée aux devoirs ou écrans (angle cervical < 150°).",
        steps: [
          "S'asseoir bien droit, le regard à l'horizontale.",
          "Rentrer doucement le menton vers l'arrière comme pour grandir le sommet du crâne.",
          'Maintenir 5 secondes sans crispation, puis relâcher. Répéter 8 fois.',
        ],
      },
      {
        id: 'cat-cow',
        title: 'Étirement Chat-Vache',
        english_name: 'Cat-Cow Stretches',
        icon: 'activity',
        target_muscles: ['Colonne dorsale', 'Lombaires', 'Abdominaux'],
        pathologies: ['kyphosis'],
        duration: '2 min',
        difficulty: 'Facile',
        recommended: true,
        clinical_rationale:
          'Mobilise en douceur la colonne thoracique pour prévenir le dos rond (cyphose posturale < 165°) et assouplir les vertèbres.',
        steps: [
          'Se placer à quatre pattes, mains sous les épaules et genoux sous les hanches.',
          'Inspirer en ouvrant doucement la poitrine (dos creux souple).',
          'Expirer en arrondissant le dos comme un chat. Effectuer 8 cycles lents.',
        ],
      },
      {
        id: 'wall-angels',
        title: 'Anges au mur',
        english_name: 'Wall Angels',
        icon: 'sparkles',
        target_muscles: ["Fixateurs d'omoplates", 'Pectoraux', 'Dos supérieur'],
        pathologies: ['kyphosis', 'neck', 'tilt'],
        duration: '2 min',
        difficulty: 'Modéré',
        recommended: true,
        clinical_rationale:
          'Renforce les muscles posturaux entre les omoplates et ouvre la cage thoracique pour corriger durablement la posture voûtée.',
        steps: [
          "S'adosser contre un mur, pieds légèrement avancés, dos et tête en contact doux.",
          'Plier les coudes à 90° contre le mur (en forme de chandelier).',
          'Faire glisser lentement les bras vers le haut puis revenir. Répéter 8 fois.',
        ],
      },
      {
        id: 'shoulder-rolls',
        title: "Cercles d'épaules",
        english_name: 'Shoulder Rolls',
        icon: 'rotate-cw',
        target_muscles: ['Trapèzes', 'Deltoïdes', 'Omoplates'],
        pathologies: ['tilt', 'neck'],
        duration: '2 min',
        difficulty: 'Facile',
        recommended: true,
        clinical_rationale:
          "Détend les trapèzes supérieurs et rétablit l'équilibre symétrique des épaules lorsque l'inclinaison dépasse 5°.",
        steps: [
          'Debout ou assis, bras détendus le long du corps.',
          "Effectuer de grands cercles lents des épaules vers le haut, l'arrière et le bas.",
          "Faire 10 cercles vers l'arrière en respirant calmement.",
        ],
      },
      {
        id: 'childs-pose',
        title: "Posture de l'enfant",
        english_name: "Child's Pose",
        icon: 'feather',
        target_muscles: ['Chaîne dorsale complète', 'Épaules', 'Hanches'],
        pathologies: ['kyphosis', 'general'],
        duration: '2 min',
        difficulty: 'Facile',
        recommended: false,
        clinical_rationale:
          'Offre une décompression douce de toute la colonne après les devoirs et favorise la détente respiratoire.',
        steps: [
          "S'agenouiller sur un tapis, fesses posées confortablement sur les talons.",
          'Allonger les bras loin devant soi en posant le front au sol.',
          'Respirer profondément dans le dos pendant 45 à 60 secondes.',
        ],
      },
    ],
  };
}
