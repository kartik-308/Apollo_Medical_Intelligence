"""
Rule-based symptom-to-disease matching engine.
Uses a weighted symptom map to compute confidence scores.
"""

from typing import List, Optional, Dict

# Each disease maps to:
#   "symptoms": list of (symptom_keyword, weight) — higher weight = stronger signal
#   "description": short blurb
#   "common_in": age/gender hints (optional, used to boost score)
DISEASE_MAP = {
    "PCOS (Polycystic Ovary Syndrome)": {
        "description": "A hormonal disorder common in women of reproductive age causing irregular periods, excess androgen, and polycystic ovaries.",
        "common_in": {"gender": "female", "age_min": 13, "age_max": 45},
        "symptoms": [
            ("irregular periods", 9), ("missed periods", 8), ("heavy periods", 6),
            ("weight gain", 7), ("hair loss", 8), ("hair thinning", 8),
            ("acne", 7), ("facial hair", 9), ("excess hair", 9), ("hirsutism", 10),
            ("infertility", 9), ("difficulty conceiving", 9),
            ("insulin resistance", 8), ("fatigue", 4), ("mood swings", 5),
            ("ovarian cysts", 10), ("pelvic pain", 5), ("bloating", 4),
            ("dark patches", 7), ("acanthosis nigricans", 8),
        ]
    },
    "Hypothyroidism": {
        "description": "Underactive thyroid gland that doesn't produce enough thyroid hormone, slowing metabolism.",
        "common_in": {"gender": "any", "age_min": 20, "age_max": 80},
        "symptoms": [
            ("fatigue", 8), ("tiredness", 8), ("exhaustion", 7),
            ("weight gain", 8), ("cold intolerance", 9), ("feeling cold", 9),
            ("dry skin", 7), ("hair loss", 7), ("hair thinning", 7),
            ("constipation", 7), ("depression", 6), ("brain fog", 7),
            ("slow heart rate", 8), ("muscle weakness", 6), ("joint pain", 5),
            ("puffy face", 8), ("hoarse voice", 8), ("memory problems", 6),
            ("irregular periods", 5), ("heavy periods", 6),
        ]
    },
    "Hyperthyroidism": {
        "description": "Overactive thyroid producing too much thyroid hormone, speeding up metabolism.",
        "common_in": {"gender": "any", "age_min": 20, "age_max": 70},
        "symptoms": [
            ("weight loss", 9), ("rapid heartbeat", 9), ("heart palpitations", 9),
            ("anxiety", 7), ("nervousness", 8), ("irritability", 7),
            ("heat intolerance", 9), ("feeling hot", 8), ("sweating", 7),
            ("tremors", 8), ("shaking", 8), ("fatigue", 5),
            ("frequent bowel movements", 7), ("diarrhea", 5),
            ("hair loss", 6), ("muscle weakness", 6), ("insomnia", 6),
            ("bulging eyes", 10), ("goiter", 10), ("enlarged thyroid", 10),
        ]
    },
    "Type 2 Diabetes": {
        "description": "Chronic condition affecting how the body processes blood sugar (glucose).",
        "common_in": {"gender": "any", "age_min": 30, "age_max": 90},
        "symptoms": [
            ("frequent urination", 9), ("excessive thirst", 9), ("increased thirst", 9),
            ("hunger", 7), ("increased appetite", 7), ("fatigue", 7),
            ("blurred vision", 8), ("slow healing", 8), ("frequent infections", 7),
            ("weight loss", 6), ("tingling", 7), ("numbness", 7),
            ("dark patches", 7), ("acanthosis nigricans", 8),
            ("dry mouth", 6), ("headaches", 4),
        ]
    },
    "Endometriosis": {
        "description": "Tissue similar to the uterine lining grows outside the uterus, causing pain and fertility issues.",
        "common_in": {"gender": "female", "age_min": 15, "age_max": 50},
        "symptoms": [
            ("painful periods", 10), ("severe cramps", 10), ("pelvic pain", 9),
            ("pain during sex", 9), ("dyspareunia", 10),
            ("heavy periods", 8), ("irregular periods", 6),
            ("infertility", 8), ("difficulty conceiving", 8),
            ("fatigue", 6), ("bloating", 7), ("nausea", 5),
            ("painful bowel movements", 8), ("lower back pain", 6),
            ("spotting", 5), ("breakthrough bleeding", 5),
        ]
    },
    "Anemia (Iron Deficiency)": {
        "description": "Lack of healthy red blood cells due to insufficient iron, reducing oxygen delivery to tissues.",
        "common_in": {"gender": "any", "age_min": 10, "age_max": 80},
        "symptoms": [
            ("fatigue", 9), ("tiredness", 9), ("weakness", 8),
            ("pale skin", 9), ("shortness of breath", 8),
            ("dizziness", 7), ("lightheadedness", 7),
            ("cold hands", 7), ("cold feet", 7),
            ("headaches", 6), ("chest pain", 5),
            ("brittle nails", 8), ("hair loss", 6),
            ("rapid heartbeat", 6), ("palpitations", 6),
            ("cravings for ice", 7), ("pica", 7),
        ]
    },
    "Irritable Bowel Syndrome (IBS)": {
        "description": "Common disorder affecting the large intestine, causing cramping, bloating, and altered bowel habits.",
        "common_in": {"gender": "any", "age_min": 15, "age_max": 65},
        "symptoms": [
            ("abdominal pain", 9), ("stomach pain", 9), ("cramping", 8),
            ("bloating", 9), ("gas", 8), ("diarrhea", 8),
            ("constipation", 8), ("alternating diarrhea constipation", 9),
            ("mucus in stool", 8), ("urgency", 7),
            ("nausea", 5), ("fatigue", 5), ("anxiety", 5),
            ("food intolerances", 6), ("symptoms after eating", 7),
        ]
    },
    "Migraine": {
        "description": "Recurring headaches of moderate to severe intensity, often with nausea and light sensitivity.",
        "common_in": {"gender": "any", "age_min": 10, "age_max": 60},
        "symptoms": [
            ("severe headache", 10), ("throbbing headache", 10), ("migraine", 10),
            ("nausea", 7), ("vomiting", 6), ("light sensitivity", 9),
            ("sound sensitivity", 8), ("aura", 9), ("visual disturbances", 8),
            ("dizziness", 6), ("fatigue", 5), ("neck stiffness", 5),
            ("one-sided headache", 9), ("pulsating pain", 8),
        ]
    },
    "Depression": {
        "description": "A mood disorder causing persistent feelings of sadness, loss of interest, and various physical symptoms.",
        "common_in": {"gender": "any", "age_min": 12, "age_max": 90},
        "symptoms": [
            ("persistent sadness", 10), ("hopelessness", 10), ("worthlessness", 10),
            ("loss of interest", 9), ("anhedonia", 10),
            ("fatigue", 7), ("sleep problems", 7), ("insomnia", 6),
            ("appetite changes", 7), ("weight changes", 6),
            ("concentration problems", 7), ("brain fog", 6),
            ("suicidal thoughts", 10), ("self-harm", 10),
            ("crying spells", 8), ("social withdrawal", 8),
            ("low energy", 8), ("irritability", 6),
        ]
    },
    "Anxiety Disorder": {
        "description": "Excessive worry and fear that interferes with daily activities.",
        "common_in": {"gender": "any", "age_min": 12, "age_max": 80},
        "symptoms": [
            ("anxiety", 9), ("excessive worry", 10), ("nervousness", 8),
            ("panic attacks", 10), ("racing heart", 8), ("palpitations", 7),
            ("shortness of breath", 7), ("chest tightness", 7),
            ("sweating", 6), ("trembling", 7), ("shaking", 7),
            ("insomnia", 7), ("sleep problems", 6),
            ("irritability", 6), ("fatigue", 5), ("concentration problems", 6),
            ("dizziness", 5), ("nausea", 5),
        ]
    },
    "Acne Vulgaris": {
        "description": "A skin condition that occurs when hair follicles become clogged with oil and dead skin cells.",
        "common_in": {"gender": "any", "age_min": 10, "age_max": 40},
        "symptoms": [
            ("acne", 10), ("pimples", 10), ("breakouts", 10),
            ("blackheads", 9), ("whiteheads", 9), ("cysts", 8),
            ("oily skin", 8), ("facial redness", 6),
            ("scarring", 7), ("inflammation", 6),
            ("hormonal breakouts", 8), ("back acne", 7), ("chest acne", 7),
        ]
    },
    "Vitamin D Deficiency": {
        "description": "Insufficient vitamin D levels affecting bone health, immunity, and mood.",
        "common_in": {"gender": "any", "age_min": 10, "age_max": 90},
        "symptoms": [
            ("fatigue", 8), ("bone pain", 9), ("muscle weakness", 8),
            ("depression", 7), ("mood changes", 6),
            ("frequent infections", 7), ("hair loss", 6),
            ("back pain", 7), ("muscle pain", 7),
            ("impaired wound healing", 6), ("brain fog", 6),
        ]
    },
    "Celiac Disease": {
        "description": "An immune reaction to eating gluten that damages the small intestine lining.",
        "common_in": {"gender": "any", "age_min": 5, "age_max": 80},
        "symptoms": [
            ("diarrhea", 8), ("bloating", 8), ("abdominal pain", 8),
            ("fatigue", 7), ("weight loss", 7), ("nausea", 6),
            ("vomiting", 5), ("constipation", 5),
            ("anemia", 7), ("bone pain", 6), ("joint pain", 5),
            ("skin rash", 7), ("dermatitis herpetiformis", 9),
            ("mouth sores", 6), ("headaches", 5), ("brain fog", 6),
            ("symptoms after gluten", 9), ("symptoms after wheat", 9),
        ]
    },
    "Lupus (SLE)": {
        "description": "A systemic autoimmune disease where the immune system attacks its own tissues.",
        "common_in": {"gender": "female", "age_min": 15, "age_max": 50},
        "symptoms": [
            ("butterfly rash", 10), ("facial rash", 8), ("malar rash", 10),
            ("joint pain", 8), ("joint swelling", 8),
            ("fatigue", 8), ("fever", 7),
            ("hair loss", 7), ("photosensitivity", 8), ("sun sensitivity", 8),
            ("chest pain", 6), ("shortness of breath", 6),
            ("kidney problems", 7), ("mouth sores", 6),
            ("raynaud's", 7), ("cold fingers", 6),
        ]
    },
    "Polycythemia Vera": {
        "description": "A blood cancer where the bone marrow makes too many red blood cells.",
        "common_in": {"gender": "any", "age_min": 50, "age_max": 90},
        "symptoms": [
            ("itching after shower", 10), ("aquagenic pruritus", 10),
            ("headaches", 6), ("dizziness", 6), ("fatigue", 6),
            ("blurred vision", 5), ("redness of skin", 7),
            ("enlarged spleen", 8), ("night sweats", 6),
            ("blood clots", 8), ("burning sensation", 6),
        ]
    },
}


def predict_diseases(
    symptoms: List[str],
    age: Optional[int] = None,
    gender: Optional[str] = None,
    duration_weeks: Optional[int] = None,
    top_n: int = 5
) -> List[Dict]:
    """
    Match symptoms to diseases and return ranked results with confidence scores.
    """
    symptom_text = " ".join(symptoms).lower()
    results = []

    for disease, info in DISEASE_MAP.items():
        raw_score = 0.0
        matched = []
        max_possible = sum(w for _, w in info["symptoms"])

        for keyword, weight in info["symptoms"]:
            if keyword.lower() in symptom_text:
                raw_score += weight
                matched.append(keyword)

        if not matched:
            continue

        confidence = min(raw_score / max_possible, 1.0)

        # Demographic boost (up to +15%)
        boost = 0.0
        ci = info.get("common_in", {})
        if gender and ci.get("gender") not in ("any", None):
            if gender.lower() == ci["gender"].lower():
                boost += 0.08
            else:
                boost -= 0.15  # penalize wrong gender

        if age is not None:
            age_min = ci.get("age_min", 0)
            age_max = ci.get("age_max", 120)
            if age_min <= age <= age_max:
                boost += 0.07
            else:
                boost -= 0.10

        confidence = max(0.0, min(confidence + boost, 1.0))

        results.append({
            "disease": disease,
            "confidence": round(confidence * 100, 1),
            "matched_symptoms": matched,
            "description": info["description"],
            "symptom_count": len(matched),
        })

    results.sort(key=lambda x: x["confidence"], reverse=True)
    return results[:top_n]
