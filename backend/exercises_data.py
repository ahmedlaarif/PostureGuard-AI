"""PostureGuard AI — Demonstration Pediatric Posture Exercises (not clinically validated)."""

from __future__ import annotations

from typing import Dict, List

EXERCISES_CATALOG: List[Dict[str, object]] = [
    {
        "id": "chin-tucks",
        "title": "Rentré du menton",
        "english_name": "Chin Tucks",
        "icon": "target",
        "target_muscles": ["Fléchisseurs profonds du cou", "Nuque"],
        "pathologies": ["neck"],
        "duration": "2 min",
        "difficulty": "Facile",
        "clinical_rationale": (
            "Réaligne doucement la tête au-dessus des épaules et soulage la "
            "tension cervicale liée aux devoirs ou écrans (angle cervical < 150°)."
        ),
        "steps": [
            "S'asseoir bien droit, le regard à l'horizontale.",
            "Rentrer doucement le menton vers l'arrière comme pour grandir le sommet du crâne.",
            "Maintenir 5 secondes sans crispation, puis relâcher. Répéter 8 fois.",
        ],
    },
    {
        "id": "cat-cow",
        "title": "Étirement Chat-Vache",
        "english_name": "Cat-Cow Stretches",
        "icon": "activity",
        "target_muscles": ["Colonne dorsale", "Lombaires", "Abdominaux"],
        "pathologies": ["kyphosis"],
        "duration": "2 min",
        "difficulty": "Facile",
        "clinical_rationale": (
            "Mobilise en douceur la colonne thoracique pour prévenir le dos "
            "rond (cyphose posturale < 165°) et assouplir les vertèbres."
        ),
        "steps": [
            "Se placer à quatre pattes, mains sous les épaules et genoux sous les hanches.",
            "Inspirer en ouvrant doucement la poitrine (dos creux souple).",
            "Expirer en arrondissant le dos comme un chat. Effectuer 8 cycles lents.",
        ],
    },
    {
        "id": "shoulder-rolls",
        "title": "Cercles d'épaules",
        "english_name": "Shoulder Rolls",
        "icon": "rotate-cw",
        "target_muscles": ["Trapèzes", "Deltoïdes", "Omoplates"],
        "pathologies": ["tilt", "neck"],
        "duration": "2 min",
        "difficulty": "Facile",
        "clinical_rationale": (
            "Détend les trapèzes supérieurs et rétablit l'équilibre symétrique "
            "des épaules lorsque l'inclinaison dépasse 5°."
        ),
        "steps": [
            "Debout ou assis, bras détendus le long du corps.",
            "Effectuer de grands cercles lents des épaules vers le haut, l'arrière et le bas.",
            "Faire 10 cercles vers l'arrière en respirant calmement.",
        ],
    },
    {
        "id": "wall-angels",
        "title": "Anges au mur",
        "english_name": "Wall Angels",
        "icon": "sparkles",
        "target_muscles": ["Fixateurs d'omoplates", "Pectoraux", "Dos supérieur"],
        "pathologies": ["kyphosis", "neck", "tilt"],
        "duration": "2 min",
        "difficulty": "Modéré",
        "clinical_rationale": (
            "Renforce les muscles posturaux entre les omoplates et ouvre la cage "
            "thoracique pour corriger durablement la posture voûtée."
        ),
        "steps": [
            "S'adosser contre un mur, pieds légèrement avancés, dos et tête en contact doux.",
            "Plier les coudes à 90° contre le mur (en forme de chandelier).",
            "Faire glisser lentement les bras vers le haut puis revenir. Répéter 8 fois.",
        ],
    },
    {
        "id": "childs-pose",
        "title": "Posture de l'enfant",
        "english_name": "Child's Pose",
        "icon": "feather",
        "target_muscles": ["Chaîne dorsale complète", "Épaules", "Hanches"],
        "pathologies": ["kyphosis", "general"],
        "duration": "2 min",
        "difficulty": "Facile",
        "clinical_rationale": (
            "Offre une décompression douce de toute la colonne après les "
            "devoirs et favorise la détente respiratoire."
        ),
        "steps": [
            "S'agenouiller sur un tapis, fesses posées confortablement sur les talons.",
            "Allonger les bras loin devant soi en posant le front au sol.",
            "Respirer profondément dans le dos pendant 45 à 60 secondes.",
        ],
    },
]
