"""
Session-only natural conversational intelligence, structured state tracking,
NLU answer extraction, and symptom-specific interactive follow-up engine for CareAI.

Rules:
  - Treats all prior turns strictly as unverified session-only conversational context.
  - Zero persistence (never writes to DB, cookies, localStorage, sessionStorage, or caches).
  - Never diagnoses, prescribes, recommends antibiotics/dosages, or infers medical causes
    from contextual details (such as poor sleep).
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

from services.careai_multilingual_nlu import (
    NATIVE_ADDITIVE_RE,
    NATIVE_DURATION_RE,
    NATIVE_FEELING_UNWELL_RE,
    NATIVE_FOLLOWUP_INTENTS,
    NATIVE_IMPROVING_RE,
    NATIVE_NEGATIVE_RE,
    NATIVE_NEGATION_STRIP_RE,
    NATIVE_SEVERITY_RE,
    NATIVE_SYMPTOM_PATTERNS,
    NATIVE_UNKNOWN_RE,
    NATIVE_WORSENING_RE,
)

_NON_NAME_WORDS = frozenset(
    {
        "a", "an", "the", "fine", "good", "great", "well", "okay", "ok", "alright",
        "sick", "ill", "unwell", "tired", "exhausted", "dizzy", "fever", "feverish",
        "cold", "cough", "pain", "hurt", "hurting", "feeling", "having", "getting",
        "sorry", "here", "there", "testing", "test", "back", "home", "better", "worse",
        "not", "very", "really", "just", "now", "today", "yesterday", "worried",
        "scared", "afraid", "confused", "pregnant", "diabetic", "hypertensive",
        "careai", "doctor", "patient", "guest", "user", "someone", "nobody",
        "needing", "experiencing", "sure", "uncertain",
    }
)

_STOP_NAME_RE = re.compile(
    r"\b(stop\s+using\s+my\s+name|don'?t\s+(?:use|call)\s+(?:me\s+by\s+)?my\s+name|forget\s+my\s+name|no\s+name)\b",
    re.I,
)
_INTRO_NAME_RE = re.compile(
    r"(?:^|[.,!?\s])(?:my\s+name\s+is|call\s+me|i\s+am|i'm)\s+([A-Za-z][A-Za-z'-]{1,23}(?:\s+[A-Za-z][A-Za-z'-]{1,23})?)\b",
    re.I,
)

_GREETING_RE = re.compile(
    r"^\s*(?:hello|hi|hey|good\s+morning|good\s+afternoon|good\s+evening|namaste|vanakkam|namaskaram|greetings)[!.?\s]*$",
    re.I,
)
_FEELING_FINE_RE = re.compile(
    r"(?<!\bnot\s)(?<!\bdon't\s)(?<!\bdo not\s)\b("
    r"(?:i\s+feel\s+|i(?:'m|\s+am)\s+(?:feeling\s+)?)(?:fine|good|well|okay|ok|great|alright|normal(?:\s+again)?)(?:\s+now)?"
    r"|feeling\s+(?:fine|good|well|okay|normal(?:\s+again)?|all\s+better)(?:\s+now)?"
    r"|all\s+good|all\s+better(?:\s+now)?|doing\s+(?:fine|good|well)"
    r")\b",
    re.I,
)
_THANKS_RE = re.compile(
    r"^\s*(?:thank\s+you|thanks(?:\s+a\s+lot)?|ty|okay\s+thanks|ok\s+thank\s+you|got\s+it|understood|noted|okay|ok)[!.?\s]*$",
    re.I,
)
_GOODBYE_RE = re.compile(
    r"^\s*(?:bye|goodbye|see\s+you(?:\s+later)?|take\s+care|talk\s+to\s+you\s+later|good\s+night)[!.?\s]*$",
    re.I,
)
_CASUAL_CAREAI_RE = re.compile(
    r"\b(how\s+are\s+you|who\s+are\s+you|what\s+(?:are|can)\s+you\s+do|nice\s+to\s+meet\s+you)\b",
    re.I,
)

_SYMPTOM_TOPIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "cold_cough",
        re.compile(
            r"\b(cold|runny\s+nose|stuffy\s+nose|blocked\s+nose|nasal\s+congestion|sneezing|cough|dry\s+cough|wet\s+cough|phlegm|mucus)\b",
            re.I,
        ),
    ),
    ("fever", re.compile(r"\b(fever|high\s+temperature|chills|feverish)\b", re.I)),
    ("headache", re.compile(r"\b(headache|migraine|head\s+pain|head\s*ache)\b", re.I)),
    (
        "sore_throat",
        re.compile(
            r"\b(sore\s+throat|throat\s+pain|throat\s+irritation|scratchy\s+throat|hoarse|mouth\s+ulcer|mouth\s+sores?)\b",
            re.I,
        ),
    ),
    (
        "digestive",
        re.compile(
            r"\b(stomach\s+pain|stomach\s+ache|stomach\s+discomfort|abdominal\s+discomfort|acidity|heartburn|acid\s+reflux|bloating|nausea|vomiting|constipation|diarrhoea|diarrhea|indigestion|digestive\s+problem)\b",
            re.I,
        ),
    ),
    ("fatigue", re.compile(r"\b(fatigue|tiredness|tired|weakness|weak|exhausted|low\s+energy)\b", re.I)),
    ("dizziness", re.compile(r"\b(dizziness|dizzy|lightheaded|light-headed|vertigo|spinning)\b", re.I)),
    (
        "skin",
        re.compile(
            r"\b(insect\s+bite|bug\s+bite|mosquito|itching|itchy|rash|rashes|redness|hives|skin\s+irritation|skin\s+problem)\b",
            re.I,
        ),
    ),
    (
        "musculoskeletal",
        re.compile(
            r"\b(joint\s+pain|muscle\s+pain|back\s+pain|back\s*ache|body\s+ache|stiffness|stiff\s+joints|muscle\s+strain)\b",
            re.I,
        ),
    ),
    (
        "swelling",
        re.compile(
            r"\b(ankle\s+swelling|leg\s+swelling|localised\s+swelling|localized\s+swelling|swollen|swelling)\b",
            re.I,
        ),
    ),
    ("respiratory", re.compile(r"\b(wheezing|respiratory|chest\s+congestion)\b", re.I)),
)

_FOLLOWUP_INTENT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "spread_prevention",
        re.compile(
            r"\b(prevent.*spread|stop.*spread|spreading|pass\s+it\s+on|contagious|protect\s+(?:my\s+)?family|family\s+from\s+(?:getting|catching)|infect(?:ing)?\s+others|how\s+can\s+i\s+prevent\s+this|prevent\s+this|prevention)\b",
            re.I,
        ),
    ),
    (
        "precautions",
        re.compile(
            r"\b(precaution|precautions|what\s+should\s+i\s+avoid|things\s+to\s+avoid|what\s+to\s+avoid|do\s+and\s+don|be\s+careful|can\s+i\s+go\s+outside|go\s+outside|watch\s+out\s+for|anything\s+i\s+should\s+watch)\b",
            re.I,
        ),
    ),
    (
        "relief",
        re.compile(
            r"\b(relief|feel\s+better|what\s+should\s+i\s+do|what\s+can\s+i\s+do|home\s+care|remedy|remedies|comfort|soothe|ease|manage\s+this|self[- ]care)\b",
            re.I,
        ),
    ),
)

# ---------------------------------------------------------------------------
# Natural-language understanding patterns
# ---------------------------------------------------------------------------

_NEGATIVE_REPLY_RE = re.compile(
    r"^\s*(?:no|nope|nah|none|nothing|nothing\s+like\s+that|no\s+thing\s+like\s+that|not\s+really|"
    r"i\s+don'?t\s+have\s+any(?:\s+of\s+those)?|don'?t\s+have\s+any(?:\s+of\s+those)?|"
    r"haven'?t\s+had\s+any(?:\s+of\s+those)?|no\s+other\s+symptoms?|no\s+warning\s+signs?|"
    r"இல்லை|அப்படி\s+எதுவும்\s+இல்லை|లేదు|అలాంటిదేమీ\s+లేదు|नहीं|ऐसा\s+कुछ\s+नहीं)[!.?\s]*$",
    re.I,
)
_NEGATIVE_PHRASE_RE = re.compile(
    r"\b(?:nothing\s+like\s+that|no\s+thing\s+like\s+that|not\s+really|i\s+don'?t\s+have\s+any(?:\s+of\s+those)?|none\s+of\s+those|no\s+other\s+symptoms?|no\s+warning\s+signs?)\b",
    re.I,
)
_UNKNOWN_REPLY_RE = re.compile(
    r"\b(?:i\s+don'?t\s+know|don'?t\s+know|idk|i'?m\s+not\s+sure|not\s+sure|hard\s+to\s+say|not\s+certain|தெரியாது|తెలియదు|पता\s+नहीं)\b",
    re.I,
)

# Specific duration expressions checked BEFORE generic "yesterday"
_EXPLICIT_DURATION_PATTERNS: tuple[tuple[re.Pattern[str], str | None], ...] = (
    (re.compile(r"\b(?:for\s+the\s+|the\s+)?past\s+(\d+)\s*(?:hr|hrs|hour|hours)\b", re.I), None),
    (re.compile(r"\b(?:for\s+the\s+|the\s+)?past\s+hour\b", re.I), "about 1 hour"),
    (re.compile(r"\b(?:about\s+an?\s+hour|an\s+hour)\b", re.I), "about 1 hour"),
    (re.compile(r"\b(\d+)\s*(?:min|mins|minute|minutes|hr|hrs|hour|hours|day|days|week|weeks)\b", re.I), None),
    (re.compile(r"\b(?:since\s+(?:this\s+)?morning)\b", re.I), "since this morning"),
    (re.compile(r"\b(?:since\s+yesterday)\b", re.I), "since yesterday"),
    (re.compile(r"\b(?:since\s+last\s+night)\b", re.I), "since last night"),
    (re.compile(r"\b(?:a\s+few\s+days|few\s+days)\b", re.I), "a few days"),
    (re.compile(r"\b(?:just\s+started|started\s+today|this\s+morning|last\s+night|today)\b", re.I), None),
)
_GENERIC_DURATION_RE = re.compile(
    r"\b(since\s+yesterday|since\s+morning|since\s+last\s+night|this\s+morning|last\s+night|today|yesterday|\d+\s*(?:min|mins|minute|minutes|hr|hrs|hour|hours|day|days|week|weeks)|past\s+hour|few\s+days|started)\b",
    re.I,
)

_SLEEP_CONTEXT_RE = re.compile(
    r"\b(?:didn'?t|did\s+not|didnt|not)\s+(?:get\s+)?(?:enough\s+)?sleep(?:\s+(?:yesterday|last\s+night))?|\b(?:lack\s+of\s+sleep|poor\s+sleep|sleepless|stayed\s+up\s+late)\b",
    re.I,
)
_MEAL_FLUID_CONTEXT_RE = re.compile(
    r"\b(?:haven'?t\s+eaten|skipped\s+(?:a\s+)?meal|empty\s+stomach|didn'?t\s+drink\s+(?:enough\s+)?water|dehydrated|low\s+water)\b",
    re.I,
)
_STRESS_HEAT_CONTEXT_RE = re.compile(
    r"\b(?:lot\s+of\s+stress|very\s+stressed|out\s+in\s+the\s+sun|hot\s+weather|heavy\s+workout|working\s+long\s+hours)\b",
    re.I,
)

_FEELING_UNWELL_RE = re.compile(
    r"(?:"
    r"\b(?:"
    r"not\s+that\s+good|not\s+so\s+good|not\s+very\s+good"
    r"|(?:i(?:'m|\s+am)\s+)?(?:still\s+)?not\s+(?:feeling\s+)?(?:well|good|okay|ok|great|alright)"
    r"|(?:i\s+)?(?:don'?t|do\s+not)\s+feel\s+(?:well|good|okay|ok|great)"
    r"|(?<!\bnot\s)(?<!\bdon't\s)(?<!\bdo not\s)(?:i\s+feel\s+|i(?:'m|\s+am)\s+(?:feeling\s+)?|feeling\s+)(?:unwell|bad|awful|terrible|sick|off)"
    r")\b"
    r"|நலமாக\s+இல்லை|சரியில்லை|உடம்பு\s+சரியில்லை|சுகமில்லை"
    r"|బాగా\s+లేదు|ఆరోగ్యంగా\s+లేదు|నలతగా\s+ఉంది"
    r"|ठीक\s+नहीं(?:\s+हूं|\s+लग\s+रहा|\s+लग\s+रही)?|तबीयत\s+ठीक\s+नहीं|अच्छा\s+नहीं\s+लग\s+रहा"
    r")",
    re.I,
)
_FEELING_STABLE_RE = re.compile(
    r"\b("
    r"(?:i(?:'m|\s+am)\s+)?not\s+(?:feeling\s+|getting\s+)?(?:worse|sick|unwell|bad)|no\s+worse"
    r"|about\s+the\s+same|still\s+the\s+same|same\s+as\s+(?:before|yesterday)|no\s+change|unchanged"
    r")\b",
    re.I,
)
_TRAJECTORY_IMPROVING_RE = re.compile(
    r"\b((?:i(?:'m|\s+am)\s+)?(?:doing|feel(?:ing)?|getting)\s+(?:a\s+bit\s+|a\s+little\s+|much\s+)?better(?:\s+now|\s+than\s+yesterday)?|(?:a\s+little|much)\s+better(?:\s+than\s+yesterday)?|improving|improved|slightly\s+better)\b",
    re.I,
)
_TRAJECTORY_WORSENING_RE = re.compile(
    r"(?<!\bnot\s)\b(getting\s+worse|worsening|worse\s+than\s+(?:before|yesterday)|feel(?:ing)?\s+worse)\b",
    re.I,
)
_TRAJECTORY_INTERMITTENT_RE = re.compile(
    r"\b(comes?\s+and\s+goes?|on\s+and\s+off|off\s+and\s+on|intermittent|when\s+(?:standing|i\s+stand|getting\s+up|moving))\b",
    re.I,
)
_TRAJECTORY_CONTINUOUS_RE = re.compile(
    r"\b(continuous|constant|all\s+the\s+time|non-?stop|steady|doesn'?t\s+stop)\b",
    re.I,
)

_FEVER_TEMP_RE = re.compile(
    r"\b(no\s+fever|temperature|\d{2,3}(?:\.\d+)?\s*(?:°|deg|degrees|f|c)\b|measured)\b",
    re.I,
)
_COUGH_TYPE_RE = re.compile(
    r"\b(dry\s+cough|wet\s+cough|productive\s+cough|phlegm|mucus|no\s+cough)\b",
    re.I,
)
_SEVERITY_ONSET_RE = re.compile(
    r"\b(mild|moderate|severe|sudden|gradual|throbbing|dull|sharp|a\s+bit)\b",
    re.I,
)
_HYDRATION_OK_RE = re.compile(
    r"\b(drinking\s+fluids|drinking\s+water|able\s+to\s+drink|keeping\s+fluids|hydrated|cannot\s+drink)\b",
    re.I,
)
_LOCATION_TRIGGER_RE = re.compile(
    r"\b(both\s+sides|one\s+side|left|right|after\s+eating|new\s+soap|new\s+food|bite|injury|twisted|sprain|lifting)\b",
    re.I,
)
_ASSOCIATED_RE = re.compile(
    r"\b(sore\s+throat|runny\s+nose|stuffy\s+nose|congestion|body\s+ache|headache|chills|fatigue|tired|nausea|vomiting|diarrh(?:ea|oea)|constipation|sneezing|ringing|hearing\s+changes|numbness|tingling|swelling)\b",
    re.I,
)
_FOLLOWUP_ANSWER_RE = re.compile(
    r"^\s*(?:since\s+yesterday|since\s+morning|yesterday|today|last\s+night|past\s+\d+|for\s+the\s+past|"
    r"\d+\s*(?:min|mins|minute|minutes|hr|hrs|hour|hours|day|days|week|weeks)|"
    r"yes|no|nope|nah|nothing\s+like\s+that|no\s+thing\s+like\s+that|not\s+really|none|"
    r"i\s+don'?t\s+know|not\s+sure|mild|moderate|severe|dry|wet|"
    r"it\s+comes\s+and\s+goes|comes\s+and\s+goes|getting\s+worse|feel(?:ing)?\s+better|"
    r"\d{2,3}(?:\.\d+)?\s*(?:°|f|c)?)\b",
    re.I,
)

# ---------------------------------------------------------------------------
# Symptom-specific slot plans & localized labels
# ---------------------------------------------------------------------------

_SYMPTOM_SLOT_PLANS: dict[str, tuple[str, ...]] = {
    "dizziness": ("duration", "pattern", "associated", "warning_signs"),
    "fever": ("duration", "temperature", "associated", "warning_signs"),
    "cold_cough": ("duration", "cough_type", "temperature", "associated", "warning_signs"),
    "headache": ("duration", "severity", "associated", "warning_signs"),
    "sore_throat": ("duration", "temperature", "associated", "warning_signs"),
    "digestive": ("duration", "hydration", "associated", "warning_signs"),
    "fatigue": ("duration", "trajectory", "associated", "warning_signs"),
    "skin": ("duration", "location_trigger", "associated", "warning_signs"),
    "musculoskeletal": ("duration", "location_trigger", "associated", "warning_signs"),
    "swelling": ("duration", "location_trigger", "associated", "warning_signs"),
    "respiratory": ("duration", "cough_type", "temperature", "warning_signs"),
    "urinary": ("duration", "temperature", "associated", "warning_signs"),
    "sleep": ("duration", "pattern", "associated", "warning_signs"),
}

_TOPIC_LABELS = {
    "en": {
        "cold_cough": "cold and cough",
        "fever": "fever",
        "headache": "headache",
        "sore_throat": "sore throat",
        "digestive": "stomach or digestive discomfort",
        "fatigue": "fatigue or weakness",
        "dizziness": "dizziness",
        "skin": "skin irritation or rash",
        "musculoskeletal": "muscle or joint discomfort",
        "swelling": "swelling",
        "respiratory": "respiratory symptoms",
        "urinary": "urinary discomfort",
        "sleep": "sleep difficulty",
    },
    "ta": {
        "cold_cough": "சளி மற்றும் இருமல்",
        "fever": "காய்ச்சல்",
        "headache": "தலைவலி",
        "sore_throat": "தொண்டை வலி",
        "digestive": "வயிறு அல்லது செரிமான அசௌகரியம்",
        "fatigue": "சோர்வு அல்லது பலவீனம்",
        "dizziness": "தலைச்சுற்றல்",
        "skin": "தோல் எரிச்சல் அல்லது தடிப்பு",
        "musculoskeletal": "தசை அல்லது மூட்டு வலி",
        "swelling": "வீக்கம்",
        "respiratory": "சுவாச அறிகுறிகள்",
        "urinary": "சிறுநீர் அசௌகரியம்",
        "sleep": "தூக்கப் பிரச்சனை",
    },
    "te": {
        "cold_cough": "జలుబు మరియు దగ్గు",
        "fever": "జ్వరం",
        "headache": "తలనొప్పి",
        "sore_throat": "గొంతు నొప్పి",
        "digestive": "కడుపు లేదా జీర్ణ అసౌకర్యం",
        "fatigue": "అలసట లేదా బలహీనత",
        "dizziness": "తలతిరగడం",
        "skin": "చర్మపు చికాకు లేదా దద్దుర్లు",
        "musculoskeletal": "కండరాల లేదా కీళ్ల నొప్పి",
        "swelling": "వాపు",
        "respiratory": "శ్వాసకోశ లక్షణాలు",
        "urinary": "మూత్ర సంబంధిత అసౌకర్యం",
        "sleep": "నిద్ర సమస్య",
    },
    "hi": {
        "cold_cough": "सर्दी और खांसी",
        "fever": "बुखार",
        "headache": "सिरदर्द",
        "sore_throat": "गले में दर्द",
        "digestive": "पेट या पाचन की असुविधा",
        "fatigue": "थकान या कमजोरी",
        "dizziness": "चक्कर आना",
        "skin": "त्वचा में जलन या चकत्ते",
        "musculoskeletal": "मांसपेशियों या जोड़ों में दर्द",
        "swelling": "सूजन",
        "respiratory": "श्वसन संबंधी लक्षण",
        "urinary": "पेशाब में जलन या असुविधा",
        "sleep": "नींद की समस्या",
    },
}

# Symptom-specific English questions for each slot
_EN_SLOT_QUESTIONS: dict[str, dict[str, str]] = {
    "_default": {
        "duration": "When did this start, or how long has it been going on?",
        "temperature": "Have you measured your temperature or noticed a fever?",
        "cough_type": "Is the cough dry, or does it bring up mucus or phlegm?",
        "severity": "Did it start suddenly or gradually, and how severe does it feel?",
        "hydration": "Are you able to keep fluids down normally?",
        "pattern": "Is it continuous, or does it come and go?",
        "trajectory": "Is it improving, staying about the same, or getting worse?",
        "location_trigger": "Where is it located, and did anything trigger it (such as an injury, new product, or activity)?",
        "associated": "Are you having any other symptoms alongside it?",
        "warning_signs": "Do you have any urgent warning signs such as chest pain, trouble breathing, fainting, or severe worsening?",
    },
    "dizziness": {
        "duration": "When did the dizziness start, or how long has it been going on?",
        "pattern": "Is the dizziness continuous, or does it come and go (for example, when standing up or moving your head)?",
        "associated": "Do you have any related symptoms such as nausea, vomiting, headache, or ringing/hearing changes?",
        "warning_signs": "Are you experiencing any urgent warning signs such as fainting, chest pain, trouble breathing, sudden weakness or numbness, difficulty speaking, severe headache, or new vision problems?",
    },
    "fever": {
        "duration": "How long have you had the fever?",
        "temperature": "Have you measured your temperature with a thermometer?",
        "associated": "Do you have chills, body aches, cough, sore throat, or a rash?",
        "warning_signs": "Do you have any urgent warning signs such as severe headache, stiff neck, confusion, trouble breathing, or chest pain?",
    },
    "cold_cough": {
        "duration": "How long have you had these cold or cough symptoms?",
        "cough_type": "Is your cough dry, or does it bring up mucus/phlegm?",
        "temperature": "Do you also have a fever or measured temperature?",
        "associated": "Are you also noticing a sore throat, nasal congestion, or body aches?",
        "warning_signs": "Are you having any urgent warning signs such as shortness of breath, chest pain, or persistent high fever?",
    },
    "headache": {
        "duration": "When did the headache start?",
        "severity": "Did it come on suddenly or gradually, and how severe is the pain?",
        "associated": "Do you have nausea, sensitivity to light or sound, or neck stiffness?",
        "warning_signs": "Do you have any urgent warning signs such as a sudden severe headache, fever with stiff neck, vision changes, confusion, or weakness?",
    },
    "sore_throat": {
        "duration": "How long has your throat been hurting?",
        "temperature": "Do you have a fever or measured temperature?",
        "associated": "Are you also noticing swollen neck glands, cough, or difficulty swallowing?",
        "warning_signs": "Do you have any urgent warning signs such as trouble breathing, severe difficulty swallowing, or drooling?",
    },
    "digestive": {
        "duration": "How long have you had this stomach or digestive discomfort?",
        "hydration": "Are you able to drink and keep fluids down normally?",
        "associated": "Do you also have nausea, vomiting, diarrhea, or fever?",
        "warning_signs": "Do you have any urgent warning signs such as severe abdominal pain, persistent vomiting, inability to keep fluids down, or black/bloody stools?",
    },
    "fatigue": {
        "duration": "How long have you been feeling this fatigue or low energy?",
        "trajectory": "Is it improving, staying steady, or getting worse?",
        "associated": "Do you also have dizziness, fever, or poor appetite?",
        "warning_signs": "Do you have any urgent warning signs such as chest pain, shortness of breath, fainting, or sudden weakness?",
    },
    "skin": {
        "duration": "When did the rash or skin irritation first appear?",
        "location_trigger": "Where on your body is it, and did you notice an insect bite, new soap/lotion, or new food?",
        "associated": "Is the area spreading, warm, swollen, or accompanied by fever?",
        "warning_signs": "Do you have any urgent warning signs such as swelling of the lips/tongue/throat, hives with trouble breathing, or rapidly spreading redness?",
    },
    "musculoskeletal": {
        "duration": "How long have you had this muscle or joint discomfort?",
        "location_trigger": "Which area is affected, and did it follow a strain, heavy lifting, or injury?",
        "associated": "Do you notice any swelling, redness, numbness, or tingling?",
        "warning_signs": "Do you have any urgent warning signs such as sudden inability to move/bear weight, severe swelling, or numbness/weakness?",
    },
    "swelling": {
        "duration": "When did you first notice the swelling?",
        "location_trigger": "Is the swelling on one side or both sides, and did it follow an injury or long travel?",
        "associated": "Is the swollen area painful, red, or warm to the touch?",
        "warning_signs": "Do you have any urgent warning signs such as sudden one-sided leg swelling with pain/warmth, chest pain, or shortness of breath?",
    },
    "respiratory": {
        "duration": "How long have you had these breathing or chest congestion symptoms?",
        "cough_type": "Do you have a cough, and is it dry or bringing up mucus?",
        "temperature": "Do you have a fever or measured temperature?",
        "warning_signs": "Do you have any urgent warning signs such as shortness of breath at rest, chest pain, or bluish lips?",
    },
}

_LOCALIZED_SLOT_QUESTIONS = {
    "ta": {
        "duration": "இந்த அறிகுறி எப்போது தொடங்கியது அல்லது எவ்வளவு நேரமாக உள்ளது?",
        "pattern": "இது தொடர்ந்து உள்ளதா, அல்லது விட்டுவிட்டு வருகிறதா?",
        "temperature": "காய்ச்சல் உள்ளதா அல்லது வெப்பநிலையை அளந்தீர்களா?",
        "cough_type": "இருமல் வறண்டதா அல்லது சளியுடன் உள்ளதா?",
        "severity": "இது திடீரெனத் தொடங்கியதா அல்லது மெதுவாகவா, எவ்வளவு கடுமையாக உள்ளது?",
        "hydration": "தண்ணீர் மற்றும் திரவங்களைச் சாதாரணமாகக் குடிக்க முடிகிறதா?",
        "trajectory": "இப்போது குறைகிறதா, அதே போல் உள்ளதா, அல்லது அதிகரிக்கிறதா?",
        "location_trigger": "இது எந்த இடத்தில் உள்ளது, ஏதேனும் காயம் அல்லது புதிய பொருளால் தொடங்கியதா?",
        "associated": "இத்துடன் குமட்டல், தலைவலி அல்லது வேறு அறிகுறிகள் உள்ளனவா?",
        "warning_signs": "மயக்கம், மார்பு வலி, மூச்சுத் திணறல், திடீர் பலவீனம் அல்லது கடுமையான தலைவலி போன்ற அவசர அறிகுறிகள் ஏதேனும் உள்ளனவா?",
    },
    "te": {
        "duration": "ఈ లక్షణం ఎప్పుడు మొదలైంది లేదా ఎంత సమయంగా ఉంది?",
        "pattern": "ఇది నిరంతరంగా ఉందా, లేక వచ్చి పోతుందా?",
        "temperature": "జ్వరం ఉందా లేదా ఉష్ణోగ్రతను కొలిచారా?",
        "cough_type": "దగ్గు పొడిగా ఉందా లేదా కఫంతో ఉందా?",
        "severity": "ఇది అకస్మాత్తుగా మొదలైందా లేక నెమ్మదిగానా, తీవ్రత ఎలా ఉంది?",
        "hydration": "మీరు నీరు మరియు ద్రవాలను సాధారణంగా త్రాగగలుగుతున్నారా?",
        "trajectory": "ఇది తగ్గుతోందా, అలాగే ఉందా, లేదా పెరుగుతోందా?",
        "location_trigger": "ఇది ఎక్కడ ఉంది మరియు ఏదైనా గాయం లేదా కొత్త వస్తువు వల్ల మొదలైందా?",
        "associated": "దీంతో పాటు వికారం, తలనొప్పి లేదా ఇతర లక్షణాలు ఉన్నాయా?",
        "warning_signs": "మూర్ఛ, ఛాతీ నొప్పి, శ్వాస ఇబ్బంది, ఆకస్మిక బలహీనత లేదా తీవ్రమైన తలనొప్పి వంటి అత్యవసర లక్షణాలు ఏమైనా ఉన్నాయా?",
    },
    "hi": {
        "duration": "यह लक्षण कब शुरू हुआ या कितने समय से है?",
        "pattern": "क्या यह लगातार बना हुआ है, या आता-जाता रहता है?",
        "temperature": "क्या आपको बुखार है या आपने तापमान मापा है?",
        "cough_type": "क्या खांसी सूखी है या बलगम वाली?",
        "severity": "क्या यह अचानक शुरू हुआ या धीरे-धीरे, और यह कितना तेज महसूस हो रहा है?",
        "hydration": "क्या आप सामान्य रूप से पानी और तरल पदार्थ पी पा रहे हैं?",
        "trajectory": "क्या यह बेहतर हो रहा है, वैसा ही है, या बढ़ रहा है?",
        "location_trigger": "यह किस हिस्से में है और क्या किसी चोट या नई चीज से शुरू हुआ?",
        "associated": "क्या इसके साथ मतली, सिरदर्द या कोई अन्य लक्षण भी हैं?",
        "warning_signs": "क्या बेहोशी, सीने में दर्द, सांस लेने में तकलीफ, अचानक कमजोरी या तेज सिरदर्द जैसे कोई गंभीर चेतावनी संकेत हैं?",
    },
}

_SECTION_TITLES = {
    "en": {
        "do_now": "What you can do now",
        "avoid": "What to avoid",
        "precautions": "Precautions and prevention",
        "seek_help": "When to seek medical help",
    },
    "ta": {
        "do_now": "இப்போது செய்யக்கூடியவை",
        "avoid": "தவிர்க்க வேண்டியவை",
        "precautions": "முன்னெச்சரிக்கை மற்றும் தடுப்பு",
        "seek_help": "மருத்துவ உதவி எப்போது பெற வேண்டும்",
    },
    "te": {
        "do_now": "ఇప్పుడు మీరు చేయగలవి",
        "avoid": "నివారించాల్సినవి",
        "precautions": "జాగ్రత్తలు మరియు నివారణ",
        "seek_help": "వైద్య సహాయం ఎప్పుడు తీసుకోవాలి",
    },
    "hi": {
        "do_now": "अभी आप क्या कर सकते हैं",
        "avoid": "क्या टालें",
        "precautions": "सावधानियां और बचाव",
        "seek_help": "चिकित्सकीय सहायता कब लें",
    },
}

_SYMPTOM_GUIDANCE: dict[str, dict[str, dict[str, str]]] = {
    "cold_cough": {
        "en": {
            "do_now": "Rest well, sip water and warm fluids regularly, consider a clean humidifier or a comfortably warm shower for congestion, and try warm salt-water gargles if your throat feels scratchy.",
            "avoid": "Avoid tobacco smoke, vaping, dusty air, strong chemical fumes, and strenuous exertion while unwell.",
            "precautions": "Wash hands often with soap and water, cover coughs and sneezes with a tissue or elbow, avoid sharing cups or towels, and limit close contact with elderly family members, infants, or vulnerable people while potentially infectious.",
            "seek_help": "See a clinician if symptoms persist or worsen; seek urgent care for trouble breathing, chest pain, or high fever.",
        },
        "ta": {
            "do_now": "நன்றாக ஓய்வு எடுத்து தண்ணீர் மற்றும் வெதுவெதுப்பான திரவங்கள் குடிக்கவும்; கிடைத்தால் சுத்தமான ஈரப்பதமூட்டி அல்லது இதமான வெதுவெதுப்பான குளியலைப் பயன்படுத்தவும்.",
            "avoid": "புகை, தூசி, கடுமையான வாசனைகள் மற்றும் கடின உழைப்பைத் தவிர்க்கவும்.",
            "precautions": "கைகளைச் சோப்பால் அடிக்கடி கழுவவும், இருமல்/தும்மலைத் திசு அல்லது முழங்கையால் மூடவும், முதியவர்கள் மற்றும் குழந்தைகளிடம் நெருங்கிய தொடர்பைத் தவிர்க்கவும்.",
            "seek_help": "அறிகுறிகள் தொடர்ந்தாலோ அதிகரித்தாலோ மருத்துவரை அணுகவும்; மூச்சுத் திணறல் அல்லது மார்பு வலி இருந்தால் உடனடியாக அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "బాగా విశ్రాంతి తీసుకొని నీరు మరియు వెచ్చని ద్రవాలు త్రాగండి; అందుబాటులో ఉంటే శుభ్రమైన హ్యూమిడిఫైయర్ లేదా వెచ్చని షవర్ ఉపయోగించండి.",
            "avoid": "పొగ, దుమ్ము, ఘాటైన వాసనలు మరియు కఠిన శ్రమను నివారించండి.",
            "precautions": "చేతులు తరచుగా కడుక్కోండి, దగ్గు/తుమ్ము వచ్చినప్పుడు టిష్యూ లేదా మోచేయితో కప్పండి, వృద్ధులు మరియు చిన్నపిల్లలతో దగ్గరి సంబంధం తగ్గించండి.",
            "seek_help": "లక్షణాలు కొనసాగితే లేదా పెరిగితే వైద్యుడిని సంప్రదించండి; శ్వాస ఇబ్బంది లేదా ఛాతీ నొప్పి ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "पर्याप्त आराम करें, नियमित रूप से पानी और गुनगुने तरल पदार्थ पिएं, और आराम के लिए साफ ह्यूमिडिफ़ायर या गुनगुने शॉवर का उपयोग करें।",
            "avoid": "धुएं, धूल, तेज गंध और भारी शारीरिक मेहनत से बचें।",
            "precautions": "साबुन से बार-बार हाथ धोएं, खांसते/छींकते समय टिश्यू या कोहनी से मुंह ढकें, और बुजुर्गों, शिशुओं या कमजोर प्रतिरक्षा वाले लोगों से नजदीकी संपर्क सीमित करें।",
            "seek_help": "यदि लक्षण बने रहें या बढ़ें तो चिकित्सक से मिलें; सांस लेने में कठिनाई या सीने में दर्द होने पर तुरंत आपातकालीन सहायता लें।",
        },
    },
    "dizziness": {
        "en": {
            "do_now": "Sit or lie down safely right away when dizzy, rise slowly from bed or chairs, and sip water if appropriate and you have no fluid restriction.",
            "avoid": "Avoid driving, climbing heights, operating machinery, or any activity where sudden dizziness could cause a fall or injury.",
            "precautions": "Change positions gradually, stay in a well-lit clear area, and avoid sudden head movements until you feel steady.",
            "seek_help": "Consult a clinician for persistent, recurrent, or worsening dizziness; seek emergency care immediately for fainting, severe sudden headache, chest pain, difficulty speaking, or one-sided weakness.",
        },
        "ta": {
            "do_now": "தலை சுற்றினால் உடனே பாதுகாப்பாக அமரவும் அல்லது படுக்கவும், மெதுவாக எழுந்திருக்கவும், திரவக் கட்டுப்பாடு இல்லையெனில் தண்ணீர் குடிக்கவும்.",
            "avoid": "வாகனம் ஓட்டுதல், உயரமான இடங்களுக்குச் செல்லுதல் மற்றும் இயந்திரங்களை இயக்குவதைத் தவிர்க்கவும்.",
            "precautions": "உடல் நிலையை மெதுவாக மாற்றவும், நிலை சரியாகும் வரை திடீர் அசைவுகளைத் தவிர்க்கவும்.",
            "seek_help": "தலைச்சுற்றல் தொடர்ந்தாலோ அதிகரித்தாலோ மருத்துவரை அணுகவும்; மயக்கம், திடீர் கடுமையான தலைவலி, மார்பு வலி, பேச சிரமம் அல்லது ஒரு பக்க பலவீனம் இருந்தால் உடனே அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "తల తిరిగితే వెంటనే సురక్షితంగా కూర్చోండి లేదా పడుకోండి, నెమ్మదిగా లేవండి, ద్రవ పరిమితి లేకపోతే నీరు త్రాగండి.",
            "avoid": "డ్రైవింగ్ చేయడం, ఎత్తులకు ఎక్కడం మరియు యంత్రాలు నడపడం నివారించండి.",
            "precautions": "భంగిమలను నెమ్మదిగా మార్చండి, స్థిరంగా అనిపించే వరకు ఆకస్మిక కదలికలను నివారించండి.",
            "seek_help": "తలతిరగడం కొనసాగితే లేదా పెరిగితే వైద్యుడిని సంప్రదించండి; మూర్ఛ, తీవ్రమైన ఆకస్మిక తలనొప్పి, ఛాతీ నొప్పి, మాట్లాడటంలో ఇబ్బంది లేదా ఒక వైపు బలహీనత ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "चक्कर आते ही सुरक्षित रूप से बैठ जाएं या लेट जाएं, धीरे-धीरे उठें, और यदि तरल पदार्थ की मनाही न हो तो पानी पिएं।",
            "avoid": "वाहन चलाना, ऊंचाई पर जाना, मशीनरी चलाना या ऐसे काम टालें जिनसे गिरने या चोट का खतरा हो।",
            "precautions": "स्थिति धीरे-धीरे बदलें और पूरी तरह स्थिर महसूस होने तक अचानक सिर घुमाने से बचें।",
            "seek_help": "यदि चक्कर लगातार आएं या बढ़ें तो चिकित्सक से जांच कराएं; बेहोशी, अचानक तेज सिरदर्द, सीने में दर्द, बोलने में कठिनाई या एक तरफ कमजोरी होने पर तुरंत आपातकालीन मदद लें।",
        },
    },
    "fever": {
        "en": {
            "do_now": "Rest, maintain appropriate fluid intake with water or light fluids, and monitor your measured temperature and symptom duration.",
            "avoid": "Avoid strenuous activity, heavy exertion, or leftover antibiotics/unverified remedies.",
            "precautions": "Wash hands regularly, avoid sharing utensils or towels, and keep distance from vulnerable household members if you may have an infection.",
            "seek_help": "Seek medical assessment for high, persistent, or worsening fever; seek emergency care immediately for severe confusion, difficulty breathing, fainting, or severe headache with stiff neck.",
        },
        "ta": {
            "do_now": "ஓய்வு எடுக்கவும், தண்ணீர் போன்ற திரவங்களைப் போதிய அளவு குடிக்கவும், உடல் வெப்பநிலையையும் நாட்களையும் கண்காணிக்கவும்.",
            "avoid": "கடின உழைப்பு மற்றும் மருத்துவர் பரிந்துரையின்றி ஆன்டிபயாடிக் மருந்துகளைத் தவிர்க்கவும்.",
            "precautions": "கைகளைக் கழுவவும், பாத்திரங்கள்/துண்டுகளைப் பகிர வேண்டாம், முதியவர்கள் மற்றும் குழந்தைகளிடம் இடைவெளி கடைப்பிடிக்கவும்.",
            "seek_help": "அதிக அல்லது தொடர் காய்ச்சலுக்கு மருத்துவரை அணுகவும்; குழப்பம், மூச்சுத் திணறல், மயக்கம் அல்லது கழுத்து விறைப்புடன் கடுமையான தலைவலி இருந்தால் உடனடியாக அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "విశ్రాంతి తీసుకోండి, నీరు మరియు తేలికపాటి ద్రవాలు త్రాగండి, ఉష్ణోగ్రత మరియు లక్షణాల వ్యవధిని గమనించండి.",
            "avoid": "కఠిన శ్రమ మరియు వైద్యుడి సలహా లేకుండా యాంటీబయాటిక్స్ తీసుకోవడం నివారించండి.",
            "precautions": "చేతులు శుభ్రంగా కడుక్కోండి, పాత్రలు/తువ్వాళ్లు పంచుకోకండి, వృద్ధులు మరియు చిన్నపిల్లల నుండి దూరం పాటించండి.",
            "seek_help": "ఎక్కువ లేదా కొనసాగే జ్వరానికి వైద్యుడిని సంప్రదించండి; తీవ్ర గందరగోళం, శ్వాస ఇబ్బంది, మూర్ఛ లేదా మెడ బిగుతుతో కూడిన తీవ్ర తలనొప్పి ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "आराम करें, पानी और हल्के तरल पदार्थ पर्याप्त मात्रा में लें, तथा मापे गए तापमान और अवधि पर नजर रखें।",
            "avoid": "भारी शारीरिक श्रम और बिना चिकित्सक की सलाह के एंटीबायोटिक या अनverified उपचार से बचें।",
            "precautions": "नियमित रूप से हाथ धोएं, बर्तन या तौलिया साझा न करें और कमजोर प्रतिरक्षा वाले लोगों से दूरी रखें।",
            "seek_help": "तेज, लगातार या बढ़ते बुखार के लिए चिकित्सक से मिलें; गंभीर भ्रम, सांस लेने में कठिनाई, बेहोशी या गर्दन की अकड़न के साथ तेज सिरदर्द होने पर तुरंत आपातकालीन सहायता लें।",
        },
    },
    "headache": {
        "en": {
            "do_now": "Rest in a comfortable, quiet room, stay hydrated with water, and eat regular light meals if tolerated.",
            "avoid": "Avoid bright screens, loud noise, skipped meals, and strenuous exertion while symptomatic.",
            "precautions": "Note whether lack of sleep, stress, or skipped meals may be relevant without assuming the cause, and keep a simple symptom log.",
            "seek_help": "See a clinician for persistent, recurrent, or worsening headaches; seek emergency care immediately for a sudden extremely severe headache, confusion, weakness, vision changes, or stiff neck with fever.",
        },
        "ta": {
            "do_now": "அமைதியான, வசதியான இடத்தில் ஓய்வு எடுக்கவும், தண்ணீர் குடிக்கவும், தாங்கக்கூடிய நேரத்தில் வழக்கமான எளிய உணவு எடுத்துக்கொள்ளவும்.",
            "avoid": "பிரகாசமான திரைகள், அதிக சத்தம் மற்றும் உணவு தவிர்ப்பதைத் தவிர்க்கவும்.",
            "precautions": "தூக்கமின்மை அல்லது மன அழுத்தம் தொடர்புடையதா என்பதைக் கவனிக்கலாம் (காரணத்தை நீங்களே ஊகிக்க வேண்டாம்).",
            "seek_help": "தலைவலி தொடர்ந்தாலோ அதிகரித்தாலோ மருத்துவரை அணுகவும்; திடீர் மிகக் கடுமையான தலைவலி, குழப்பம், பலவீனம் அல்லது பார்வை மாற்றங்கள் இருந்தால் உடனடியாக அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "ప్రశాంతమైన, సౌకర్యవంతమైన గదిలో విశ్రాంతి తీసుకోండి, నీరు త్రాగండి మరియు సహించగలిగితే సమయానికి తేలికపాటి భోజనం చేయండి.",
            "avoid": "ప్రకాశవంతమైన స్క్రీన్‌లు, పెద్ద శబ్దాలు మరియు భోజనం మానేయడం నివారించండి.",
            "precautions": "నిద్ర లేకపోవడం లేదా ఒత్తిడి సంబంధితంగా ఉన్నాయా అని గమనించండి (కారణాన్ని ఊహించకండి).",
            "seek_help": "తలనొప్పి కొనసాగితే లేదా పెరిగితే వైద్యుడిని సంప్రదించండి; ఆకస్మిక తీవ్ర తలనొప్పి, గందరగోళం, బలహీనత లేదా చూపు మార్పులు ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "शांत और आरामदायक कमरे में आराम करें, पर्याप्त पानी पिएं और सहन होने पर नियमित हल्का भोजन लें।",
            "avoid": "तेज स्क्रीन की रोशनी, शोर, भोजन छोड़ना और भारी मेहनत से बचें।",
            "precautions": "बिना कारण माने यह ध्यान रखें कि नींद की कमी या तनाव जैसे कारक प्रासंगिक हो सकते हैं।",
            "seek_help": "लगातार, बार-बार या बढ़ते सिरदर्द के लिए चिकित्सक से मिलें; अचानक अत्यंत तेज सिरदर्द, भ्रम, कमजोरी या दृष्टि परिवर्तन होने पर तुरंत आपातकालीन सहायता लें।",
        },
    },
    "sore_throat": {
        "en": {
            "do_now": "Maintain steady fluid intake with water or warm soothing drinks, try warm salt-water gargles if comfortable, and choose soft soothing foods.",
            "avoid": "Avoid tobacco smoke, dusty air, very spicy/scratchy foods, and shouting or straining your voice.",
            "precautions": "Follow hand hygiene and respiratory etiquette, and avoid sharing cups, utensils, or toothbrushes.",
            "seek_help": "Seek medical evaluation for persistent or worsening throat pain or painful swallowing; seek emergency care immediately for breathing difficulty or inability to swallow saliva.",
        },
        "ta": {
            "do_now": "தண்ணீர் அல்லது இதமான வெதுவெதுப்பான பானங்களைக் குடிக்கவும், மென்மையான உணவுகளைத் தேர்ந்தெடுக்கவும், வெதுவெதுப்பான உப்பு நீர் கொப்பளிக்கலாம்.",
            "avoid": "புகை, தூசி, காரமான உணவுகள் மற்றும் குரலை அதிகம் பயன்படுத்துவதைத் தவிர்க்கவும்.",
            "precautions": "கைகளைச் சுத்தமாகக் கழுவவும், குவளை மற்றும் பாத்திரங்களைப் பகிர வேண்டாம்.",
            "seek_help": "வலி தொடர்ந்தாலோ விழுங்க சிரமம் இருந்தாலோ மருத்துவரை அணுகவும்; மூச்சுத் திணறல் அல்லது எச்சிலை விழுங்க முடியாத நிலை இருந்தால் உடனடியாக அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "నీరు లేదా గోరువెచ్చని ఉపశమన పానీయాలు త్రాగండి, మృదువైన ఆహారం తీసుకోండి మరియు సౌకర్యంగా ఉంటే గోరువెచ్చని ఉప్పు నీటితో గార్గిల్ చేయండి.",
            "avoid": "పొగ, దుమ్ము, కారం లేదా గరుకైన ఆహారాలు మరియు గొంతుపై ఒత్తిడిని నివారించండి.",
            "precautions": "చేతులు శుభ్రంగా కడుక్కోండి, కప్పులు మరియు పాత్రలు పంచుకోకండి.",
            "seek_help": "గొంతు నొప్పి కొనసాగితే లేదా మింగడంలో ఇబ్బంది ఉంటే వైద్యుడిని సంప్రదించండి; శ్వాస ఇబ్బంది లేదా లాలాజలం మింగలేకపోవడం ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "पानी या गुनगुने आरामदायक पेय नियमित लें, नरम भोजन चुनें और सुविधाजनक हो तो गुनगुने नमक पानी के गरारे करें।",
            "avoid": "तंबाकू के धुएं, धूल, बहुत मसालेदार भोजन और गले पर जोर डालने से बचें।",
            "precautions": "हाथों की स्वच्छता और श्वसन शिष्टाचार का पालन करें, और कप या बर्तन साझा न करें।",
            "seek_help": "लगातार या बढ़ते दर्द या निगलने में कठिनाई के लिए चिकित्सक से मिलें; सांस लेने में कठिनाई या लार न निगल पाने पर तुरंत आपातकालीन मदद लें।",
        },
    },
    "digestive": {
        "en": {
            "do_now": "Maintain steady hydration with small sips of water or oral fluids, and try small, simple, easily digested meals if tolerated.",
            "avoid": "Avoid heavy, greasy, spicy, or caffeinated foods/drinks that clearly worsen your symptoms.",
            "precautions": "Wash hands thoroughly before eating and after using the restroom, and do not assume the cause of abdominal discomfort.",
            "seek_help": "Seek prompt medical assessment for persistent or severe abdominal pain, repeated vomiting, blood in vomit or stool, black stools, or signs of dehydration.",
        },
        "ta": {
            "do_now": "சிறிய அளவில் தொடர்ந்து தண்ணீர் குடித்து நீர்ச்சத்தைப் பேணவும்; தாங்கக்கூடிய எளிய, சிறிய உணவுகளை எடுத்துக்கொள்ளவும்.",
            "avoid": "அறிகுறிகளை அதிகரிக்கும் எண்ணெய், காரம் அல்லது கனமான உணவுகளைத் தவிர்க்கவும்.",
            "precautions": "சாப்பிடுவதற்கு முன் கைகளை நன்கு கழுவவும்; வயிற்று வலிக்கான காரணத்தை நீங்களே ஊகிக்க வேண்டாம்.",
            "seek_help": "தொடர் அல்லது கடுமையான வயிற்று வலி, தொடர் வாந்தி, வாந்தி/மலத்தில் இரத்தம் அல்லது நீர்ச்சத்துக் குறைவு அறிகுறிகள் இருந்தால் உடனடியாக மருத்துவரை அணுகவும்.",
        },
        "te": {
            "do_now": "కొద్దికొద్దిగా నీరు త్రాగుతూ హైడ్రేషన్‌ను కాపాడుకోండి; సహించగలిగితే చిన్న, సాదా భోజనం తీసుకోండి.",
            "avoid": "లక్షణాలను పెంచే భారీ, నూనె లేదా కారంగా ఉండే ఆహారాలు మరియు పానీయాలను నివారించండి.",
            "precautions": "తినడానికి ముందు చేతులు శుభ్రంగా కడుక్కోండి మరియు కడుపు నొప్పికి కారణాన్ని ఊహించకండి.",
            "seek_help": "తీవ్రమైన లేదా కొనసాగే కడుపు నొప్పి, తరచుగా వాంతులు, వాంతి/మలంలో రక్తం లేదా డీహైడ్రేషన్ లక్షణాలు ఉంటే వెంటనే వైద్యుడిని సంప్రదించండి.",
        },
        "hi": {
            "do_now": "थोड़े-थोड़े घूंट में पानी पीकर हाइड्रेशन बनाए रखें और सहन होने पर छोटे, सादे व हल्के भोजन लें।",
            "avoid": "भारी, तला-भुना, मसालेदार भोजन या लक्षण बढ़ाने वाले पेय पदार्थों से बचें।",
            "precautions": "खाने से पहले हाथ अच्छी तरह धोएं और पेट दर्द का कारण अपने आप न मानें।",
            "seek_help": "लगातार या तेज पेट दर्द, बार-बार उल्टी, उल्टी या मल में खून आने या डिहाइड्रेशन के लक्षण होने पर तुरंत चिकित्सक से मिलें।",
        },
    },
    "fatigue": {
        "en": {
            "do_now": "Prioritize a regular sleep routine, eat balanced nutritious meals, drink adequate water, and pace yourself.",
            "avoid": "Avoid sudden heavy exertion, skipping meals, or relying on excessive caffeine to push through exhaustion.",
            "precautions": "Return to normal activity gradually as tolerated and note any accompanying symptoms.",
            "seek_help": "Consult a healthcare professional for persistent, unexplained, or worsening fatigue or weakness; seek urgent care immediately for sudden severe weakness, fainting, chest pain, or neurological warning signs.",
        },
        "ta": {
            "do_now": "சீரான தூக்க நேரம், சத்தான உணவு மற்றும் போதிய தண்ணீரைப் பேணவும்.",
            "avoid": "திடீர் கடின உழைப்பு மற்றும் உணவைத் தவிர்ப்பதைத் தவிர்க்கவும்.",
            "precautions": "உடல் ஒத்துழைக்கும் அளவுக்கு மெதுவாக வழக்கமான செயல்பாடுகளுக்குத் திரும்பவும்.",
            "seek_help": "சோர்வு அல்லது பலவீனம் நீடித்தாலோ அதிகரித்தாலோ மருத்துவரை அணுகவும்; திடீர் கடுமையான பலவீனம், மயக்கம் அல்லது நரம்பியல் அறிகுறிகள் இருந்தால் உடனே அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "క్రమబద్ధమైన నిద్ర, సమతుల్య ఆహారం మరియు తగినంత నీటిని పాటించండి.",
            "avoid": "ఆకస్మిక భారీ శ్రమ మరియు భోజనం మానేయడం నివారించండి.",
            "precautions": "సహించగలిగినంత మేరకు నెమ్మదిగా సాధారణ పనులకు తిరిగి రండి.",
            "seek_help": "అలసట లేదా బలహీనత కొనసాగితే లేదా పెరిగితే వైద్యుడిని సంప్రదించండి; ఆకస్మిక తీవ్ర బలహీనత, మూర్ఛ లేదా నాడీ సంబంధిత లక్షణాలు ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "नियमित नींद की दिनचर्या रखें, संतुलित भोजन लें और पर्याप्त पानी पिएं।",
            "avoid": "अचानक भारी मेहनत करने और भोजन छोड़ने से बचें।",
            "precautions": "सहन होने के अनुसार धीरे-धीरे सामान्य गतिविधि पर लौटें।",
            "seek_help": "लगातार, अस्पष्ट या बढ़ती थकान/कमजोरी के लिए चिकित्सक से मिलें; अचानक गंभीर कमजोरी, बेहोशी या न्यूरोलॉजिकल चेतावनी संकेतों पर तुरंत आपातकालीन सहायता लें।",
        },
    },
    "skin": {
        "en": {
            "do_now": "Keep the affected skin gently clean with mild soap and cool or lukewarm water, and pat dry gently.",
            "avoid": "Avoid scratching, harsh soaps, fragranced lotions, and unverified home remedies or applying unknown substances.",
            "precautions": "Avoid known triggers or irritants and wear loose, breathable clothing over the area.",
            "seek_help": "Seek medical assessment for spreading redness, increasing pain, pus, warmth, or fever; seek emergency care immediately for facial, tongue, or throat swelling or trouble breathing.",
        },
        "ta": {
            "do_now": "பாதிக்கப்பட்ட பகுதியை மென்மையாகச் சுத்தமாக வைத்து உலர வைக்கவும்.",
            "avoid": "சொறிதல், கடுமையான சோப்புகள் மற்றும் அறியப்படாத வீட்டுப் பூச்சுகளைப் பயன்படுத்துவதைத் தவிர்க்கவும்.",
            "precautions": "தெரிந்த ஒவ்வாமை காரணிகளைத் தவிர்த்து தளர்வான ஆடை அணியவும்.",
            "seek_help": "சிவப்பு பரவினாலோ, வலி, சீழ் அல்லது காய்ச்சல் இருந்தாலோ மருத்துவரை அணுகவும்; முகம், நாக்கு, தொண்டை வீக்கம் அல்லது மூச்சுத் திணறல் இருந்தால் உடனடியாக அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "ప్రభావిత చర్మాన్ని మృదువైన సబ్బు మరియు నీటితో సున్నితంగా శుభ్రంగా ఉంచండి.",
            "avoid": "గోకడం, కఠినమైన సబ్బులు మరియు తెలియని పదార్థాలు లేదా గృహ చిట్కాలు పూయడం నివారించండి.",
            "precautions": "తెలిసిన చికాకు కారకాలను నివారించి వదులైన దుస్తులు ధరించండి.",
            "seek_help": "ఎరుపు వ్యాపిస్తుంటే, నొప్పి పెరిగితే, చీము లేదా జ్వరం ఉంటే వైద్యుడిని సంప్రదించండి; ముఖం, నాలుక లేదా గొంతు వాపు లేదా శ్వాస ఇబ్బంది ఉంటే వెంటనే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "प्रभावित त्वचा को हल्के साबुन और पानी से कोमलता से साफ रखें।",
            "avoid": "खुजलाने, कठोर उत्पादों और बिना प्रमाणित घरेलू लेप या अज्ञात पदार्थ लगाने से बचें।",
            "precautions": "ज्ञात ट्रिगर्स/जलन वाले कारकों से बचें और ढीले कपड़े पहनें।",
            "seek_help": "फैलती लालिमा, बढ़ता दर्द, मवाद या बुखार होने पर चिकित्सक से मिलें; चेहरे, जीभ या गले में सूजन या सांस लेने में कठिनाई होने पर तुरंत आपातकालीन मदद लें।",
        },
    },
    "musculoskeletal": {
        "en": {
            "do_now": "Rest the uncomfortable area, use gentle movement as tolerated, and maintain comfortable posture.",
            "avoid": "Avoid activities, heavy lifting, or movements that clearly aggravate the discomfort or cause sharp pain.",
            "precautions": "Avoid strenuous exercise until symptoms improve, and return to activity gradually.",
            "seek_help": "Seek medical assessment for severe pain, significant injury, noticeable swelling, numbness/weakness, or persistent symptoms.",
        },
        "ta": {
            "do_now": "வலியுள்ள பகுதிக்கு ஓய்வு கொடுத்து, தாங்கக்கூடிய மென்மையான அசைவுகளை மட்டும் செய்யவும்.",
            "avoid": "வலியை அதிகரிக்கும் செயல்கள் மற்றும் அதிக எடை தூக்குவதைத் தவிர்க்கவும்.",
            "precautions": "அறிகுறிகள் குறையும் வரை கடின உடற்பயிற்சியைத் தவிர்க்கவும்.",
            "seek_help": "கடுமையான வலி, பெரிய காயம், வீக்கம், மரத்துப்போதல் அல்லது பலவீனம் இருந்தால் மருத்துவரை அணுகவும்.",
        },
        "te": {
            "do_now": "అసౌకర్యంగా ఉన్న భాగానికి విశ్రాంతి ఇచ్చి, సహించగలిగే సున్నితమైన కదలికలు మాత్రమే చేయండి.",
            "avoid": "నొప్పిని పెంచే పనులు మరియు బరువులు ఎత్తడం నివారించండి.",
            "precautions": "లక్షణాలు మెరుగుపడే వరకు కఠిన వ్యాయామం చేయకండి.",
            "seek_help": "తీవ్రమైన నొప్పి, పెద్ద గాయం, వాపు, తిమ్మిరి లేదా బలహీనత ఉంటే వైద్యుడిని సంప్రదించండి.",
        },
        "hi": {
            "do_now": "प्रभावित हिस्से को आराम दें और सहन होने पर हल्की-फुल्की गतिविधि ही करें।",
            "avoid": "दर्द बढ़ाने वाली गतिविधियों, भारी वजन उठाने और झटकेदार हरकतों से बचें।",
            "precautions": "लक्षण सुधरने तक भारी व्यायाम से बचें और धीरे-धीरे सामान्य गतिविधि पर लौटें।",
            "seek_help": "तेज दर्द, गंभीर चोट, सूजन, सुन्नपन/कमजोरी या लगातार बने रहने वाले लक्षणों के लिए चिकित्सक से मिलें।",
        },
    },
    "swelling": {
        "en": {
            "do_now": "Note where the swelling is, when it began, and whether pain, redness, or warmth is present, without assuming its cause.",
            "avoid": "Avoid tight restrictive clothing or prolonged standing/sitting without movement if a limb feels swollen.",
            "precautions": "Monitor whether swelling spreads or changes and avoid applying unverified substances.",
            "seek_help": "Seek medical assessment for any new, unexplained, or worsening swelling; seek prompt evaluation for sudden one-sided leg swelling with pain, warmth, or redness, and treat tongue or throat swelling or breathing difficulty as an emergency.",
        },
        "ta": {
            "do_now": "வீக்கம் எங்கு உள்ளது, எப்போது தொடங்கியது மற்றும் வலி/சிவப்பு/சூடு உள்ளதா என்பதைக் கவனிக்கவும் (காரணத்தை நீங்களே ஊகிக்க வேண்டாம்).",
            "avoid": "இறுக்கமான ஆடைகள் மற்றும் ஒரே இடத்தில் நீண்ட நேரம் அசையாமல் இருப்பதைத் தவிர்க்கவும்.",
            "precautions": "வீக்கம் அதிகரிக்கிறதா என்பதைக் கண்காணிக்கவும்.",
            "seek_help": "புதிய அல்லது அதிகரிக்கும் வீக்கத்திற்கு மருத்துவரை அணுகவும்; ஒரு காலில் திடீர் வீக்கத்துடன் வலி/சூடு இருந்தால் உடனடி மதிப்பீடு தேவை; நாக்கு/தொண்டை வீக்கம் அல்லது மூச்சுத் திணறல் அவசர நிலை.",
        },
        "te": {
            "do_now": "వాపు ఎక్కడ ఉంది, ఎప్పుడు మొదలైంది మరియు నొప్పి, ఎరుపు లేదా వేడి ఉందా అని గమనించండి (కారణాన్ని ఊహించకండి).",
            "avoid": "బిగుతుగా ఉండే దుస్తులు మరియు కదలకుండా ఎక్కువసేపు నిలబడటం/కూర్చోవడం నివారించండి.",
            "precautions": "వాపు పెరుగుతోందో లేదో గమనించండి.",
            "seek_help": "కొత్త లేదా పెరుగుతున్న వాపు కోసం వైద్యుడిని సంప్రదించండి; ఒకే కాలిలో నొప్పి/వేడి/ఎరుపుతో ఆకస్మిక వాపు ఉంటే తక్షణ పరీక్ష అవసరం; నాలుక/గొంతు వాపు లేదా శ్వాస ఇబ్బంది అత్యవసర పరిస్థితి.",
        },
        "hi": {
            "do_now": "बिना कारण माने यह नोट करें कि सूजन कहां है, कब शुरू हुई और क्या दर्द, लालिमा या गर्माहट भी है।",
            "avoid": "तंग कपड़ों और लंबे समय तक बिना हिले खड़े रहने या बैठने से बचें।",
            "precautions": "सूजन के बढ़ने या बदलने पर नजर रखें।",
            "seek_help": "नई, अस्पष्ट या बढ़ती सूजन के लिए चिकित्सक से मिलें; एक पैर में दर्द/गर्माहट/लालिमा के साथ अचानक सूजन होने पर तुरंत जांच कराएं, और जीभ या गले में सूजन या सांस लेने में कठिनाई होने पर आपातकालीन सहायता लें।",
        },
    },
    "respiratory": {
        "en": {
            "do_now": "Rest in a comfortable upright position, maintain steady fluids if appropriate, and keep the air clean and ventilated.",
            "avoid": "Avoid tobacco smoke, vaping, dust, strong chemical fumes, and physical exertion.",
            "precautions": "Follow respiratory hygiene (handwashing and covering coughs/sneezes) and monitor your breathing comfort.",
            "seek_help": "Seek prompt medical assessment for worsening respiratory symptoms; seek emergency care immediately for severe breathing difficulty, blue or grey lips, confusion, or chest pain.",
        },
        "ta": {
            "do_now": "வசதியான நிலையில் ஓய்வு எடுக்கவும், போதிய திரவங்கள் குடிக்கவும், அறையில் சுத்தமான காற்றோட்டம் இருக்கச் செய்யவும்.",
            "avoid": "புகை, தூசி, கடுமையான வாசனைகள் மற்றும் கடின உழைப்பைத் தவிர்க்கவும்.",
            "precautions": "கை சுத்தம் மற்றும் சுவாச ஒழுங்கைப் பின்பற்றி மூச்சு வசதியைக் கண்காணிக்கவும்.",
            "seek_help": "சுவாச அறிகுறிகள் அதிகரித்தால் உடனே மருத்துவரை அணுகவும்; கடுமையான மூச்சுத் திணறல், நீல/சாம்பல் நிற உதடுகள், குழப்பம் அல்லது மார்பு வலி இருந்தால் அவசர உதவி பெறவும்.",
        },
        "te": {
            "do_now": "సౌకర్యవంతంగా విశ్రాంతి తీసుకోండి, తగినంత ద్రవాలు త్రాగండి మరియు గదిలో స్వచ్ఛమైన గాలి ఉండేలా చూసుకోండి.",
            "avoid": "పొగ, దుమ్ము, ఘాటైన వాసనలు మరియు శారీరక శ్రమను నివారించండి.",
            "precautions": "చేతులు శుభ్రంగా కడుక్కోవడం మరియు శ్వాసకోశ పరిశుభ్రత పాటించండి.",
            "seek_help": "శ్వాస లక్షణాలు పెరిగితే వెంటనే వైద్యుడిని సంప్రదించండి; తీవ్ర శ్వాస ఇబ్బంది, నీలం/బూడిద రంగు పెదవులు, గందరగోళం లేదా ఛాతీ నొప్పి ఉంటే అత్యవసర సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "आरामदायक स्थिति में विश्राम करें, उपयुक्त होने पर पर्याप्त तरल लें और कमरे में साफ हवा व वेंटिलेशन रखें।",
            "avoid": "धुएं, धूल, तेज रासायनिक गंध और शारीरिक मेहनत से बचें।",
            "precautions": "श्वसन स्वच्छता (हाथ धोना और खांसते/छींकते समय ढकना) का पालन करें।",
            "seek_help": "बढ़ते श्वसन लक्षणों के लिए तुरंत चिकित्सक से मिलें; गंभीर सांस लेने में कठिनाई, नीले या भूरे होंठ, भ्रम या सीने में दर्द होने पर तुरंत आपातकालीन सहायता लें।",
        },
    },
    "urinary": {
        "en": {
            "do_now": "Drink plenty of plain water unless your doctor restricts fluids, and empty your bladder regularly without holding urine.",
            "avoid": "Avoid holding urine for long periods, and limit caffeine, alcohol, and irritating scented soaps.",
            "precautions": "Maintain gentle hygiene and monitor whether burning, frequency, or fever changes.",
            "seek_help": "Consult a doctor promptly if symptoms persist; seek urgent care for fever, back or flank pain, vomiting, blood in urine, or inability to pass urine.",
        },
        "ta": {
            "do_now": "மருத்துவர் கட்டுப்படுத்தாவிட்டால் போதுமான சுத்தமான தண்ணீர் குடிக்கவும்; சிறுநீரை அடக்காமல் தவறாமல் கழிக்கவும்.",
            "avoid": "நீண்ட நேரம் சிறுநீரை அடக்குவதையும் காஃபின், மது மற்றும் வாசனை சோப்புகளையும் தவிர்க்கவும்.",
            "precautions": "சுத்தத்தைப் பேணி, எரிச்சல், அடிக்கடி கழித்தல் அல்லது காய்ச்சல் மாறுகிறதா எனக் கவனிக்கவும்.",
            "seek_help": "அறிகுறிகள் தொடர்ந்தால் மருத்துவரை அணுகவும்; காய்ச்சல், முதுகு அல்லது பக்கவாட்டு வலி, வாந்தி, சிறுநீரில் ரத்தம் அல்லது சிறுநீர் கழிக்க முடியாமை இருந்தால் உடனடி உதவி பெறவும்.",
        },
        "te": {
            "do_now": "వైద్యుల పరిమితి లేకపోతే తగినంత మంచినీరు త్రాగండి మరియు మూత్రాన్ని ఆపకుండా సమయానికి విసర్జించండి.",
            "avoid": "ఎక్కువసేపు మూత్రాన్ని ఆపడం, కెఫీన్, మద్యం మరియు గాఢమైన సబ్బులను నివారించండి.",
            "precautions": "శుభ్రత పాటించండి మరియు మంట, తరచుదనం లేదా జ్వరం మారుతున్నాయో గమనించండి.",
            "seek_help": "లక్షణాలు కొనసాగితే వైద్యుడిని సంప్రదించండి; జ్వరం, నడుము లేదా పక్క నొప్పి, వాంతులు, మూత్రంలో రక్తం లేదా మూత్రం రాకపోతే తక్షణ సహాయం తీసుకోండి.",
        },
        "hi": {
            "do_now": "यदि डॉक्टर ने तरल सीमित न किया हो तो पर्याप्त सादा पानी पिएं और पेशाब को रोकें नहीं।",
            "avoid": "लंबे समय तक पेशाब रोकने, कैफीन, शराब और सुगंधित साबुन के उपयोग से बचें।",
            "precautions": "स्वच्छता बनाए रखें और ध्यान दें कि जलन, बार-बार पेशाब आना या बुखार बदल रहा है या नहीं।",
            "seek_help": "लक्षण बने रहने पर डॉक्टर से मिलें; बुखार, कमर या बगल में दर्द, उल्टी, पेशाब में खून या पेशाब रुकने पर तुरंत आपातकालीन सहायता लें।",
        },
    },
    "sleep": {
        "en": {
            "do_now": "Keep a consistent sleep and wake schedule, dim lights 1 hour before bed, and rest in a quiet, cool room.",
            "avoid": "Avoid caffeine late in the day, heavy meals right before sleep, and bright phone or TV screens in bed.",
            "precautions": "Track how many nights are affected and note stress, pain, or breathing pauses.",
            "seek_help": "Talk to a healthcare professional if sleep trouble lasts beyond a few weeks or causes severe daytime sleepiness or breathing pauses.",
        },
        "ta": {
            "do_now": "தினமும் ஒரே நேரத்தில் தூங்கி எழும் பழக்கத்தைப் பின்பற்றி, அமைதியான குளிர்ந்த அறையில் ஓய்வெடுக்கவும்.",
            "avoid": "மாலையில் காஃபின், தூங்குவதற்கு முன் கனமான உணவு மற்றும் படுக்கையில் திரை பயன்பாட்டைத் தவிர்க்கவும்.",
            "precautions": "எத்தனை நாட்கள் தூக்கம் பாதிக்கப்படுகிறது மற்றும் மன அழுத்தம் உள்ளதா என்பதைக் கவனிக்கவும்.",
            "seek_help": "சில வாரங்களுக்கு மேல் தூக்கமின்மை தொடர்ந்தாலோ பகலில் கடுமையான மயக்கம் ஏற்பட்டாலோ மருத்துவரை அணுகவும்.",
        },
        "te": {
            "do_now": "ప్రతిరోజూ ఒకే సమయానికి నిద్రపోయి మేల్కొనండి; నిద్రకు ముందు గదిని నిశ్శబ్దంగా, చల్లగా ఉంచండి.",
            "avoid": "సాయంత్రం కెఫీన్, నిద్రకు ముందు భారీ భోజనం మరియు మంచంపై ఫోన్/టీవీ చూడటాన్ని నివారించండి.",
            "precautions": "ఎన్ని రోజులు నిద్ర ప్రభావితమైందో మరియు ఒత్తిడి లేదా నొప్పి ఉందో గమనించండి.",
            "seek_help": "కొన్ని వారాలకు మించి నిద్ర సమస్య కొనసాగితే లేదా పగటిపూట తీవ్రమైన మగత ఉంటే వైద్యుడిని సంప్రదించండి.",
        },
        "hi": {
            "do_now": "रोज सोने-जागने का नियमित समय रखें, सोने से पहले रोशनी कम करें और शांत व आरामदायक कमरे में विश्राम करें।",
            "avoid": "शाम को कैफीन, सोने से ठीक पहले भारी भोजन और बिस्तर पर मोबाइल या टीवी स्क्रीन से बचें।",
            "precautions": "ध्यान दें कि कितने दिनों से नींद प्रभावित है और तनाव या दर्द से जुड़ी है या नहीं।",
            "seek_help": "यदि नींद की समस्या कई हफ्तों तक बनी रहे या दिन में अत्यधिक सुस्ती या सांस रुकने की समस्या हो तो डॉक्टर से सलाह लें।",
        },
    },
}


def _build_structured_guidance_reply(
    topic: str,
    intent: str,
    state: ConversationState,
    lang: str,
) -> str:
    """
    Build symptom-specific, context-aware guidance answering the user's actual
    question first (relief, precautions/avoidance, or spread prevention).
    """
    safe_lang = lang if lang in _TOPIC_LABELS else "en"
    bucket = _SYMPTOM_GUIDANCE.get(topic, _SYMPTOM_GUIDANCE["cold_cough"])[safe_lang]
    titles = _SECTION_TITLES[safe_lang]
    ns = _name_suffix(state.preferred_name)
    label = _TOPIC_LABELS[safe_lang].get(topic, topic)

    if intent == "spread_prevention":
        order = ("precautions", "avoid", "seek_help")
    elif intent == "precautions":
        order = ("avoid", "precautions", "seek_help")
    else:  # relief — answer with practical actions, what to avoid, and when to seek help
        order = ("do_now", "avoid", "seek_help")

    intro = ""
    if safe_lang == "en":
        ctx_bits: list[str] = []
        if state.duration and state.duration != "unknown":
            ctx_bits.append(f"for {state.duration}" if "since" not in state.duration else state.duration)
        ctx_str = f" ({', '.join(ctx_bits)})" if ctx_bits else ""
        intro = f"Guidance for {label}{ctx_str}{ns}:"
        if state.context_notes:
            intro += f" (Noted: {', '.join(state.context_notes)} — only a clinician can determine the cause.)"
    sections = [f"{titles[k]}: {bucket[k]}" for k in order]
    result = f"{intro} " + " ".join(sections) if intro else " ".join(sections)
    return result[:585].rsplit(" ", 1)[0] + "." if len(result) > 585 else result


@dataclass
class ConversationState:
    """Session-only structured state reconstructed from in-memory turns."""

    preferred_name: str | None = None
    primary_symptom: str | None = None
    current_topic: str | None = None
    duration: str | None = None
    severity: str | None = None
    trajectory: str | None = None  # improving | stable | intermittent | worsening
    pattern: str | None = None  # continuous | intermittent
    temperature: str | None = None
    cough_type: str | None = None
    hydration: str | None = None
    location_trigger: str | None = None
    associated_status: str = "not_asked"  # present | absent | unknown | not_asked
    associated_items: list[str] = field(default_factory=list)
    context_notes: list[str] = field(default_factory=list)
    warning_signs_asked: bool = False
    warning_signs_status: str = "not_asked"  # present | absent | unknown | not_asked
    questions_asked: list[str] = field(default_factory=list)
    last_asked_slots: list[str] = field(default_factory=list)
    missing_slots: list[str] = field(default_factory=list)
    symptom_interview_closed: bool = False
    feeling_state: str | None = None  # unwell | improving | stable | worsening | recovered | uncertain

    def to_dict(self) -> dict[str, Any]:
        return {
            "preferred_name": self.preferred_name,
            "primary_symptom": self.primary_symptom,
            "current_topic": self.current_topic,
            "feeling_state": self.feeling_state,
            "duration": self.duration,
            "severity": self.severity,
            "trajectory": self.trajectory,
            "pattern": self.pattern,
            "temperature": self.temperature,
            "cough_type": self.cough_type,
            "hydration": self.hydration,
            "location_trigger": self.location_trigger,
            "associated_symptoms": {
                "status": self.associated_status,
                "items": list(self.associated_items),
            },
            "context_notes": list(self.context_notes),
            "warning_signs": {
                "asked": self.warning_signs_asked,
                "status": self.warning_signs_status,
            },
            "questions_asked": list(self.questions_asked),
            "last_asked_slots": list(self.last_asked_slots),
            "missing_slots": list(self.missing_slots),
            "symptom_interview_closed": self.symptom_interview_closed,
        }


def extract_preferred_name(user_texts: list[str]) -> str | None:
    """Extract the user's latest session-only preferred name, respecting opt-out."""
    name: str | None = None
    for raw in user_texts:
        if _STOP_NAME_RE.search(raw):
            name = None
            continue
        m = _INTRO_NAME_RE.search(raw)
        if m:
            candidate = m.group(1).strip()
            parts = candidate.split()
            if parts and all(p.lower() not in _NON_NAME_WORDS for p in parts):
                name = " ".join(p.capitalize() for p in parts)
    return name


def detect_feeling_state(text: str) -> str | None:
    """
    Classify everyday feeling expressions with careful negation handling:
    returns 'unwell', 'improving', 'stable', 'worsening', 'recovered', 'uncertain', or None.
    """
    if _FEELING_STABLE_RE.search(text):
        return "stable"
    if _FEELING_UNWELL_RE.search(text) or NATIVE_FEELING_UNWELL_RE.search(text):
        return "unwell"
    if _FEELING_FINE_RE.search(text):
        return "recovered"
    if _TRAJECTORY_IMPROVING_RE.search(text) or NATIVE_IMPROVING_RE.search(text):
        return "improving"
    if _TRAJECTORY_WORSENING_RE.search(text) or NATIVE_WORSENING_RE.search(text):
        return "worsening"
    if _UNKNOWN_REPLY_RE.search(text) or NATIVE_UNKNOWN_RE.search(text):
        return "uncertain"
    return None


def detect_everyday_intent(text: str) -> tuple[str, str | None] | None:
    """Detect greetings, introductions, name opt-out, feeling fine, thanks, or goodbye."""
    if _STOP_NAME_RE.search(text):
        return "stop_name", None

    if not detect_symptom_topic(text):
        m = _INTRO_NAME_RE.search(text)
        if m:
            candidate = m.group(1).strip()
            parts = candidate.split()
            if parts and all(p.lower() not in _NON_NAME_WORDS for p in parts):
                return "introduction", " ".join(p.capitalize() for p in parts)

    if not _FEELING_UNWELL_RE.search(text) and _FEELING_FINE_RE.search(text):
        return "feeling_fine", None
    if _GREETING_RE.match(text):
        return "greeting", None
    if _CASUAL_CAREAI_RE.search(text):
        return "casual", None
    if _THANKS_RE.match(text):
        return "thanks", None
    if _GOODBYE_RE.match(text):
        return "goodbye", None
    return None


def detect_symptom_topic(text: str) -> str | None:
    """Return the most specific symptom topic matched in text (English, Tamil, Telugu, Hindi, or Romanised), or None."""
    for topic, pat in _SYMPTOM_TOPIC_PATTERNS:
        if pat.search(text):
            return topic
    for topic, pat in NATIVE_SYMPTOM_PATTERNS:
        if pat.search(text):
            return topic
    return None


def detect_followup_intent(text: str) -> str | None:
    """Detect whether the user is asking for relief, precautions, or spread prevention."""
    for intent, pat in _FOLLOWUP_INTENT_PATTERNS:
        if pat.search(text):
            return intent
    for intent, pat in NATIVE_FOLLOWUP_INTENTS:
        if pat.search(text):
            return intent
    return None


def _extract_duration_phrase(text: str) -> str | None:
    """Extract normalized duration phrase, prioritizing explicit duration clauses over context words like 'yesterday'."""
    for pat, fixed in _EXPLICIT_DURATION_PATTERNS:
        m = pat.search(text)
        if m:
            if fixed:
                return fixed
            raw = m.group(0).strip()
            # Normalize "past 1 hr" -> "approximately 1 hour"
            m_hr = re.search(r"(\d+)\s*(?:hr|hrs|hour|hours)\b", raw, re.I)
            if m_hr:
                num = m_hr.group(1)
                unit = "hour" if num == "1" else "hours"
                return f"approximately {num} {unit}"
            return raw
    m_nat = NATIVE_DURATION_RE.search(text)
    if m_nat:
        return m_nat.group(0).strip()
    # Only treat standalone "yesterday" as duration if it is not clearly sleep/meal context
    if re.search(r"\byesterday\b", text, re.I) and not _SLEEP_CONTEXT_RE.search(text):
        return "since yesterday"
    return None


def _extract_context_notes(text: str) -> list[str]:
    notes: list[str] = []
    if _SLEEP_CONTEXT_RE.search(text):
        notes.append("insufficient sleep the previous night")
    if _MEAL_FLUID_CONTEXT_RE.search(text):
        notes.append("missed meals or low fluid intake")
    if _STRESS_HEAT_CONTEXT_RE.search(text):
        notes.append("recent stress, heat exposure, or heavy exertion")
    return notes


def _infer_asked_slots_from_assistant(assistant_text: str) -> list[str]:
    """Identify which structured slots an assistant turn actually asked about (question clauses only)."""
    if not assistant_text or "?" not in assistant_text:
        return []
    # Only inspect sentences that contain a question mark so acknowledgements ("confirming no related symptoms")
    # are not misread as newly asked questions.
    q_clauses = [seg.strip() for seg in assistant_text.split("?")[:-1] if seg.strip()]
    low = " ".join(q_clauses).lower()
    asked: list[str] = []
    if any(tok in low for tok in ("how long", "when did", "start", "எப்போது", "ఎప్పుడు", "कब शुरू", "कितने समय")):
        asked.append("duration")
    if any(tok in low for tok in ("continuous", "come and go", "விட்டுவிட்டு", "వచ్చి పోతుందా", "आता-जाता")):
        asked.append("pattern")
    if any(tok in low for tok in ("temperature", "thermometer", "fever", "வெப்பநிலை", "ఉష్ణోగ్రత", "तापमान")):
        asked.append("temperature")
    if any(tok in low for tok in ("dry", "mucus", "phlegm", "வறண்டதா", "పొడిగా", "सूखी")):
        asked.append("cough_type")
    if any(tok in low for tok in ("keep fluids", "drink", "திரவங்களை", "ద్రవాలను", "तरल पदार्थ")):
        asked.append("hydration")
    if any(tok in low for tok in ("improving", "getting worse", "குறைகிறதா", "తగ్గుతోందా", "बेहतर हो रहा")):
        asked.append("trajectory")
    if any(tok in low for tok in ("where", "one side", "both sides", "trigger", "எந்த இடத்தில்", "ఎక్కడ", "किस हिस्से")):
        asked.append("location_trigger")
    if any(tok in low for tok in ("how severe", "suddenly or gradually", "கடுமையாக", "తీవ్రత", "कितना तेज")):
        asked.append("severity")
    if any(tok in low for tok in ("other symptoms", "related symptoms", "பிற அறிகுறிகள்", "ఇతర లక్షణాలు", "अन्य लक्षण")):
        asked.append("associated")
    if any(tok in low for tok in ("warning signs", "fainting", "chest pain", "trouble breathing", "அவசர அறிகுறிகள்", "అత్యవసర లక్షణాలు", "चेतावनी संकेत")):
        asked.append("warning_signs")
    return asked


def _is_negative_answer(text: str) -> bool:
    return bool(_NEGATIVE_REPLY_RE.match(text) or _NEGATIVE_PHRASE_RE.search(text) or NATIVE_NEGATIVE_RE.search(text))


def _is_unknown_answer(text: str) -> bool:
    return bool(_UNKNOWN_REPLY_RE.search(text) or NATIVE_UNKNOWN_RE.search(text))


def _is_slot_answered(state: ConversationState, slot: str) -> bool:
    if slot == "duration":
        return state.duration is not None
    if slot == "pattern":
        return state.pattern is not None or state.trajectory == "intermittent"
    if slot == "trajectory":
        return state.trajectory is not None
    if slot == "temperature":
        return state.temperature is not None
    if slot == "cough_type":
        return state.cough_type is not None
    if slot == "hydration":
        return state.hydration is not None
    if slot == "severity":
        return state.severity is not None
    if slot == "location_trigger":
        return state.location_trigger is not None
    if slot == "associated":
        return state.associated_status in ("present", "absent", "unknown")
    if slot == "warning_signs":
        return state.warning_signs_status in ("present", "absent", "unknown")
    return False


def _compute_missing_slots(state: ConversationState) -> list[str]:
    if not state.primary_symptom or state.symptom_interview_closed:
        return []
    plan = _SYMPTOM_SLOT_PLANS.get(state.primary_symptom, ("duration", "associated", "warning_signs"))
    return [slot for slot in plan if not _is_slot_answered(state, slot)]


def build_conversation_state(
    history: list[dict[str, str]] | None,
    current_message: str,
    gemini_nlu: dict[str, Any] | None = None,
) -> ConversationState:
    """
    Reconstruct deterministic session-only ConversationState from in-memory history + current_message.
    Handles multi-fact sentences, corrections, negative answers, unknown answers, and topic shifts.
    """
    state = ConversationState()
    turns: list[dict[str, str]] = list(history or [])
    turns.append({"role": "user", "text": current_message})

    all_user_texts = [t["text"] for t in turns if t.get("role") == "user" and t.get("text")]
    state.preferred_name = extract_preferred_name(all_user_texts)

    for turn in turns:
        role = turn.get("role")
        txt = (turn.get("text") or "").strip()
        if not txt:
            continue

        if role == "assistant":
            asked = _infer_asked_slots_from_assistant(txt)
            state.last_asked_slots = asked
            for slot in asked:
                if slot not in state.questions_asked:
                    state.questions_asked.append(slot)
                if slot == "warning_signs":
                    state.warning_signs_asked = True
            continue

        # User turn
        if _FEELING_FINE_RE.search(txt):
            state.trajectory = "improving"
            state.symptom_interview_closed = True
            continue

        # Only treat affirmative (non-negated) symptom mentions as new symptom topics
        aff_txt = re.sub(
            r"\b(?:no|not|without|don'?t\s+have|do\s+not\s+have|haven'?t\s+had|never)\s+(?:a\s+|any\s+)?[A-Za-z]+(?:\s+[A-Za-z]+)?",
            " ",
            txt,
            flags=re.I,
        )
        aff_txt = NATIVE_NEGATION_STRIP_RE.sub(" ", aff_txt)
        new_topic = detect_symptom_topic(aff_txt)
        is_neg = _is_negative_answer(txt)
        is_unk = _is_unknown_answer(txt)

        # Topic switch vs additive associated symptom ("I also have a headache")
        is_additive = bool(
            re.search(r"\b(?:also|as\s+well|along\s+with|plus)\b", txt, re.I)
            or NATIVE_ADDITIVE_RE.search(txt)
        )
        if new_topic and new_topic != state.primary_symptom:
            if state.primary_symptom is None:
                state.primary_symptom = new_topic
                state.current_topic = new_topic
            elif is_additive or "associated" in state.last_asked_slots:
                # Keep primary_symptom and record the new symptom as associated
                if new_topic not in state.associated_items:
                    state.associated_items.append(new_topic.replace("_", " "))
                state.associated_status = "present"
            elif "associated" not in state.last_asked_slots:
                # Reset symptom-specific slots on unrelated new symptom topic
                state.primary_symptom = new_topic
                state.current_topic = new_topic
                state.duration = None
                state.severity = None
                state.trajectory = None
                state.pattern = None
                state.temperature = None
                state.cough_type = None
                state.hydration = None
                state.location_trigger = None
                state.associated_status = "not_asked"
                state.associated_items = []
                state.context_notes = []
                state.warning_signs_asked = False
                state.warning_signs_status = "not_asked"
                state.questions_asked = []
                state.symptom_interview_closed = False

        # Extract duration (updates/corrects previous duration if newly specified)
        dur = _extract_duration_phrase(txt)
        if dur:
            state.duration = dur

        # Extract non-causal context notes
        for note in _extract_context_notes(txt):
            if note not in state.context_notes:
                state.context_notes.append(note)

        # Extract feeling state, trajectory & pattern
        fs = detect_feeling_state(txt)
        if fs:
            state.feeling_state = fs
            if fs in ("improving", "worsening", "stable"):
                state.trajectory = fs
        if _TRAJECTORY_IMPROVING_RE.search(txt) or NATIVE_IMPROVING_RE.search(txt):
            state.trajectory = "improving"
        elif _TRAJECTORY_WORSENING_RE.search(txt) or NATIVE_WORSENING_RE.search(txt):
            state.trajectory = "worsening"
        elif _FEELING_STABLE_RE.search(txt):
            state.trajectory = "stable"
        if _TRAJECTORY_INTERMITTENT_RE.search(txt):
            state.pattern = "intermittent"
            if not state.trajectory:
                state.trajectory = "intermittent"
        elif _TRAJECTORY_CONTINUOUS_RE.search(txt):
            state.pattern = "continuous"
            if not state.trajectory:
                state.trajectory = "stable"

        # Extract temperature, cough type, hydration, severity, location/trigger
        m_temp = _FEVER_TEMP_RE.search(txt)
        if m_temp:
            state.temperature = m_temp.group(0).strip()
        m_cough = _COUGH_TYPE_RE.search(txt)
        if m_cough:
            state.cough_type = m_cough.group(0).strip()
        m_hyd = _HYDRATION_OK_RE.search(txt)
        if m_hyd:
            state.hydration = m_hyd.group(0).strip()
        m_sev = _SEVERITY_ONSET_RE.search(txt) or NATIVE_SEVERITY_RE.search(txt)
        if m_sev:
            state.severity = m_sev.group(0).strip()
        m_loc = _LOCATION_TRIGGER_RE.search(txt)
        if m_loc:
            state.location_trigger = m_loc.group(0).strip()

        # Extract positive associated symptoms if mentioned in a follow-up turn
        assoc_matches = [m.group(0).strip().lower() for m in _ASSOCIATED_RE.finditer(txt)]
        if assoc_matches and not is_neg:
            for item in assoc_matches:
                if item != state.primary_symptom and item not in state.associated_items:
                    state.associated_items.append(item)
            if state.associated_items:
                state.associated_status = "present"

        # Bind negative or unknown reply directly to what the assistant just asked
        if is_neg and state.last_asked_slots:
            for slot in state.last_asked_slots:
                if slot == "warning_signs":
                    state.warning_signs_status = "absent"
                elif slot == "associated":
                    state.associated_status = "absent"
                elif slot == "temperature":
                    state.temperature = "absent"
                elif slot == "cough_type":
                    state.cough_type = "absent"
                elif slot == "pattern":
                    state.pattern = "neither / intermittent"
                elif slot == "trajectory":
                    state.trajectory = "stable"
                elif slot == "location_trigger":
                    state.location_trigger = "no specific trigger"
                elif slot == "hydration":
                    state.hydration = "unable"
                elif slot == "severity":
                    state.severity = "mild"
        elif is_unk and state.last_asked_slots:
            for slot in state.last_asked_slots:
                if slot == "warning_signs" and state.warning_signs_status == "not_asked":
                    state.warning_signs_status = "unknown"
                elif slot == "associated" and state.associated_status == "not_asked":
                    state.associated_status = "unknown"
                elif slot == "duration" and state.duration is None:
                    state.duration = "unknown"
                elif slot == "pattern" and state.pattern is None:
                    state.pattern = "unknown"
                elif slot == "temperature" and state.temperature is None:
                    state.temperature = "unknown"
                elif slot == "cough_type" and state.cough_type is None:
                    state.cough_type = "unknown"
                elif slot == "hydration" and state.hydration is None:
                    state.hydration = "unknown"
                elif slot == "severity" and state.severity is None:
                    state.severity = "unknown"
                elif slot == "location_trigger" and state.location_trigger is None:
                    state.location_trigger = "unknown"

    if isinstance(gemini_nlu, dict) and not gemini_nlu.get("uncertainty"):
        g_sym = gemini_nlu.get("primary_symptom")
        if (
            state.primary_symptom is None
            and isinstance(g_sym, str)
            and g_sym in _TOPIC_LABELS["en"]
        ):
            state.primary_symptom = g_sym
            state.current_topic = g_sym

        if state.primary_symptom:
            if state.duration is None and gemini_nlu.get("duration"):
                state.duration = str(gemini_nlu["duration"])
            if state.severity is None and gemini_nlu.get("severity"):
                state.severity = str(gemini_nlu["severity"])
            if state.pattern is None and gemini_nlu.get("frequency") in ("continuous", "intermittent", "occasional"):
                state.pattern = str(gemini_nlu["frequency"])
            if state.trajectory is None and gemini_nlu.get("progression") in ("improving", "stable", "worsening"):
                state.trajectory = str(gemini_nlu["progression"])

            neg_set = {str(x).strip().lower() for x in (gemini_nlu.get("negated_symptoms") or [])}
            for item in gemini_nlu.get("associated_symptoms") or []:
                clean_item = str(item).strip().lower()
                if (
                    clean_item
                    and clean_item != state.primary_symptom
                    and clean_item not in neg_set
                    and clean_item not in state.associated_items
                ):
                    state.associated_items.append(clean_item)
            if state.associated_items:
                state.associated_status = "present"
            elif neg_set and "associated" in state.last_asked_slots and state.associated_status == "not_asked":
                state.associated_status = "absent"
            if any(tok in neg_set for tok in ("fever", "temperature", "बुखार", "காய்ச்சல்", "జ్వరం")) and state.temperature is None:
                state.temperature = "absent"

    state.missing_slots = _compute_missing_slots(state)
    return state


def extract_answered_slots(user_texts: list[str]) -> dict[str, bool]:
    """Backwards-compatible slot summary helper."""
    combined = " ".join(user_texts)
    return {
        "duration": bool(_extract_duration_phrase(combined)),
        "fever": bool(_FEVER_TEMP_RE.search(combined)),
        "cough_type": bool(_COUGH_TYPE_RE.search(combined)),
        "severity": bool(_SEVERITY_ONSET_RE.search(combined)),
        "hydration": bool(_HYDRATION_OK_RE.search(combined)),
        "associated": bool(_ASSOCIATED_RE.search(combined)) or _is_negative_answer(combined),
    }


def summarize_state_for_prompt(state: ConversationState) -> str:
    """Produce a concise, non-PII structured state summary for Gemini system instructions."""
    if not state.primary_symptom and not state.feeling_state:
        return ""
    parts: list[str] = []
    if state.feeling_state:
        parts.append(f"feeling_state={state.feeling_state}")
    if not state.primary_symptom:
        return "; ".join(parts)
    parts.append(f"primary_symptom={state.primary_symptom}")
    if state.duration:
        parts.append(f"duration={state.duration}")
    if state.pattern:
        parts.append(f"pattern={state.pattern}")
    if state.trajectory:
        parts.append(f"trajectory={state.trajectory}")
    if state.severity:
        parts.append(f"severity={state.severity}")
    if state.temperature:
        parts.append(f"temperature={state.temperature}")
    if state.cough_type:
        parts.append(f"cough_type={state.cough_type}")
    if state.hydration:
        parts.append(f"hydration={state.hydration}")
    if state.context_notes:
        parts.append(f"user_context={'; '.join(state.context_notes)} (do NOT claim causality)")
    parts.append(f"associated_symptoms={state.associated_status}")
    parts.append(f"warning_signs_status={state.warning_signs_status}")
    if state.questions_asked:
        parts.append(f"already_asked={','.join(state.questions_asked)}")
    if state.missing_slots:
        parts.append(f"unanswered_next={state.missing_slots[0]}")
    else:
        parts.append("unanswered_next=none (summarize and offer cautious educational guidance)")
    return "; ".join(parts)


def _name_suffix(name: str | None) -> str:
    return f", {name}" if name else ""


def _build_everyday_reply(intent: str, name: str | None, lang: str) -> str:
    ns = _name_suffix(name)
    if lang == "ta":
        return {
            "stop_name": "சரி, இனி உங்கள் பெயரைப் பயன்படுத்த மாட்டேன். இன்று உங்களுக்கு எவ்வாறு உதவலாம்?",
            "introduction": f"வணக்கம்{ns}! உங்களைச் சந்தித்ததில் மகிழ்ச்சி. இன்று நீங்கள் எப்படி உணர்கிறீர்கள்?",
            "feeling_fine": f"நீங்கள் நலமாக உணர்கிறீர்கள் என்பதைக் கேட்டு மகிழ்ச்சி{ns}! ஆரோக்கியம் அல்லது நல்வாழ்வு தொடர்பான கேள்விகள் இருந்தால் கேளுங்கள்.",
            "greeting": f"வணக்கம்{ns}! CareAI-க்கு வரவேற்கிறோம். இன்று நீங்கள் எப்படி உணர்கிறீர்கள்?",
            "casual": f"நான் நலமாக இருக்கிறேன்{ns}! நான் CareAI — பொது சுகாதார விழிப்புணர்வு மற்றும் அறிகுறி தகவல்களில் உங்களுக்கு உதவ இங்கே இருக்கிறேன்.",
            "thanks": f"மகிழ்ச்சி{ns}! வேறு ஏதேனும் சுகாதார விழிப்புணர்வு கேள்விகள் இருந்தால் தயங்காமல் கேளுங்கள்.",
            "goodbye": f"நலமுடன் இருங்கள்{ns}! தேவைப்படும்போது எப்போது வேண்டுமானாலும் மீண்டும் கேளுங்கள்.",
        }[intent]
    if lang == "te":
        return {
            "stop_name": "సరే, ఇకపై మీ పేరును ఉపయోగించను. ఈరోజు మీకు ఎలా సహాయపడగలను?",
            "introduction": f"మిమ్మల్ని కలవడం చాలా ఆనందంగా ఉంది{ns}! ఈరోజు మీ ఆరోగ్యం ఎలా ఉంది?",
            "feeling_fine": f"మీరు బాగున్నారని విని సంతోషం{ns}! మీకు ఏవైనా ఆరోగ్య అవగాహన ప్రశ్నలు ఉంటే అడగండి.",
            "greeting": f"నమస్కారం{ns}! CareAIకి స్వాగతం. ఈరోజు మీరు ఎలా ఉన్నారు?",
            "casual": f"నేను బాగున్నాను{ns}! నేను CareAI — సాధారణ ఆరోగ్య అవగాహన మరియు స్వీయ-సంరక్షణ సమాచారం అందించడానికి ఇక్కడ ఉన్నాను.",
            "thanks": f"ధన్యవాదాలు{ns}! మీకు ఇంకేమైనా ఆరోగ్య ప్రశ్నలు ఉంటే ఎప్పుడైనా అడగండి.",
            "goodbye": f"జాగ్రత్తగా ఉండండి{ns}! ఆరోగ్యంగా ఉండండి, మళ్ళీ అవసరమైనప్పుడు సంప్రదించండి.",
        }[intent]
    if lang == "hi":
        return {
            "stop_name": "ठीक है, अब मैं आपके नाम का उपयोग नहीं करूंगा। आज मैं आपकी क्या मदद कर सकता हूं?",
            "introduction": f"आपसे मिलकर खुशी हुई{ns}! आज आप कैसा महसूस कर रहे हैं?",
            "feeling_fine": f"यह सुनकर अच्छा लगा कि आप ठीक महसूस कर रहे हैं{ns}! जब भी चाहें कोई स्वास्थ्य-जागरूकता प्रश्न पूछ सकते हैं।",
            "greeting": f"नमस्ते{ns}! CareAI में आपका स्वागत है। आज आप कैसा महसूस कर रहे हैं?",
            "casual": f"मैं ठीक हूं{ns}! मैं CareAI हूं — सामान्य स्वास्थ्य जागरूकता और लक्षण जानकारी में आपकी सहायता के लिए यहां हूं।",
            "thanks": f"आपका स्वागत है{ns}! यदि कोई और स्वास्थ्य प्रश्न हो तो बेझिझक पूछें।",
            "goodbye": f"अपना ध्यान रखें{ns}! स्वस्थ रहें, और जब भी जरूरत हो वापस आएं।",
        }[intent]
    return {
        "stop_name": "Understood — I will stop using your name. How can I help you today?",
        "introduction": f"Nice to meet you{ns}! How are you feeling today?",
        "feeling_fine": f"Glad to hear you're feeling well{ns}! Feel free to ask any general health or wellness questions whenever you'd like.",
        "greeting": f"Hello{ns}! Welcome to CareAI. How are you feeling today?",
        "casual": f"I'm doing well, thank you{ns}! I'm CareAI, an educational health-awareness assistant. How can I help today?",
        "thanks": f"You're welcome{ns}! Let me know if you have any other health-awareness questions.",
        "goodbye": f"Take care{ns}! Wishing you good health, and feel free to return anytime.",
    }[intent]


def _pick_slot_question(topic: str, slot: str, lang: str) -> str:
    if lang in _LOCALIZED_SLOT_QUESTIONS:
        return _LOCALIZED_SLOT_QUESTIONS[lang].get(slot, _EN_SLOT_QUESTIONS["_default"][slot])
    topic_map = _EN_SLOT_QUESTIONS.get(topic, _EN_SLOT_QUESTIONS["_default"])
    return topic_map.get(slot, _EN_SLOT_QUESTIONS["_default"][slot])


def _build_stateful_symptom_reply(
    state: ConversationState,
    is_followup_turn: bool,
    lang: str,
) -> str:
    safe_lang = lang if lang in _TOPIC_LABELS else "en"
    topic = state.primary_symptom or "cold_cough"
    label = _TOPIC_LABELS[safe_lang].get(topic, _TOPIC_LABELS[safe_lang]["cold_cough"])
    ns = _name_suffix(state.preferred_name)

    if safe_lang == "en":
        ack_parts: list[str] = []
        if is_followup_turn:
            summary_bits = [label]
            if state.duration and state.duration != "unknown":
                summary_bits.append(f"for {state.duration}" if "since" not in state.duration else state.duration)
            if state.pattern in ("continuous", "intermittent"):
                summary_bits.append("continuous" if state.pattern == "continuous" else "comes and goes")
            if state.associated_items:
                summary_bits.append(f"with {', '.join(state.associated_items)}")
            if state.trajectory == "improving":
                ack_parts.append(f"Glad to hear it is improving{ns}.")
            elif state.trajectory == "worsening":
                ack_parts.append(
                    f"Thank you for letting me know it is getting worse{ns} — worsening symptoms warrant prompt medical evaluation."
                )
            else:
                ack_parts.append(f"I understand{ns}: you are experiencing {' '.join(summary_bits)}.")

            if state.context_notes:
                ack_parts.append(
                    f"I also noted your mention of {', '.join(state.context_notes)} "
                    "(only a healthcare professional can determine the actual cause)."
                )
            if state.warning_signs_status == "absent" and "warning_signs" in state.last_asked_slots:
                ack_parts.append("Thank you for confirming you do not have urgent warning signs.")
            elif state.associated_status == "absent" and "associated" in state.last_asked_slots:
                ack_parts.append("Thank you for confirming there are no other related symptoms.")
        else:
            ack_parts.append(f"Sorry you're not feeling well{ns}. I understand you are dealing with {label}.")

        if state.missing_slots:
            next_slot = state.missing_slots[0]
            q_text = _pick_slot_question(topic, next_slot, "en")
            ack_parts.append(q_text)
            return " ".join(ack_parts)

        # All essential slots covered -> cautious educational summary
        comfort = _build_structured_guidance_reply(topic, "relief", state, "en")
        ack_parts.append(comfort)
        ack_parts.append("You can also ask about precautions or when to see a doctor.")
        return " ".join(ack_parts)

    # Tamil / Telugu / Hindi concise stateful replies
    if state.missing_slots:
        next_q = _pick_slot_question(topic, state.missing_slots[0], safe_lang)
        if safe_lang == "ta":
            prefix = f"நன்றி{ns}, உங்கள் {label} பற்றிய விவரங்களைக் குறித்துக் கொண்டேன்." if is_followup_turn else f"உங்கள் {label} அறிகுறிகளைப் புரிந்துகொள்கிறேன்{ns}."
            return f"{prefix} {next_q}"
        if safe_lang == "te":
            prefix = f"ధన్యవాదాలు{ns}, మీ {label} వివరాలను గమనించాను." if is_followup_turn else f"మీ {label} లక్షణాలను అర్థం చేసుకున్నాను{ns}."
            return f"{prefix} {next_q}"
        prefix = f"धन्यवाद{ns}, मैंने आपके {label} से जुड़े विवरण नोट कर लिए हैं।" if is_followup_turn else f"मैं समझता हूं कि आपको {label} की समस्या है{ns}।"
        return f"{prefix} {next_q}"

    comfort_local = _build_structured_guidance_reply(topic, "relief", state, safe_lang)
    if safe_lang == "ta":
        return f"நன்றி{ns}, உங்கள் {label} தகவல்களுக்கு நன்றி. {comfort_local}"
    if safe_lang == "te":
        return f"ధన్యవాదాలు{ns}, మీ {label} వివరాలకు ధన్యవాదాలు. {comfort_local}"
    return f"धन्यवाद{ns}, आपके {label} से जुड़े विवरण के लिए धन्यवाद। {comfort_local}"


def _build_feeling_reply(feeling_state: str, state: ConversationState, lang: str) -> str:
    """Build empathetic, symptom-agnostic or symptom-aware replies for everyday feeling expressions."""
    safe_lang = lang if lang in _TOPIC_LABELS else "en"
    ns = _name_suffix(state.preferred_name)
    sym_label = (
        _TOPIC_LABELS[safe_lang].get(state.primary_symptom, state.primary_symptom)
        if state.primary_symptom
        else None
    )

    if feeling_state == "unwell":
        if sym_label and state.missing_slots:
            return _build_stateful_symptom_reply(state, True, safe_lang)
        if sym_label:
            return {
                "en": (
                    f"I'm sorry you're still not feeling well{ns}. Since your {sym_label} is continuing, "
                    "monitoring your symptoms, resting, and checking in with a healthcare professional if it persists or worsens can help. "
                    "Let me know if anything new has started."
                ),
                "ta": f"நீங்கள் இன்னும் நலமாக உணரவில்லை என்பதைக் கேட்டு வருந்துகிறேன்{ns}. உங்கள் {sym_label} தொடர்ந்தால் மருத்துவரை அணுகுவது நல்லது. புதிய அறிகுறிகள் ஏதேனும் இருந்தால் தெரிவிக்கவும்.",
                "te": f"మీరు ఇంకా బాగా లేరని విని విచారంగా ఉంది{ns}. మీ {sym_label} కొనసాగితే వైద్యుడిని సంప్రదించడం మంచిది. కొత్త లక్షణాలు ఏవైనా ఉంటే చెప్పండి.",
                "hi": f"यह सुनकर दुख हुआ कि आप अभी भी ठीक महसूस नहीं कर रहे हैं{ns}। यदि आपका {sym_label} बना रहता है, तो चिकित्सक से सलाह लेना उचित रहेगा। कोई नया लक्षण हो तो बताएं।",
            }[safe_lang]
        return {
            "en": (
                f"I'm sorry to hear you're not feeling well{ns}. What kind of symptoms or discomfort are you experiencing "
                "(for example, a headache, fever, dizziness, cough, or stomach discomfort)?"
            ),
            "ta": f"நீங்கள் நலமாக உணரவில்லை என்பதைக் கேட்டு வருந்துகிறேன்{ns}. தலைவலி, காய்ச்சல், தலைச்சுற்றல், இருமல் அல்லது வயிற்று அசௌகரியம் போன்ற எந்த அறிகுறிகள் உள்ளன என்பதைக் கூற முடியுமா?",
            "te": f"మీరు బాగా లేరని విని విచారంగా ఉంది{ns}. తలనొప్పి, జ్వరం, తలతిరగడం, దగ్గు లేదా కడుపు అసౌకర్యం వంటి ఏ లక్షణాలు ఉన్నాయో చెప్పగలరా?",
            "hi": f"यह सुनकर दुख हुआ कि आप ठीक महसूस नहीं कर रहे हैं{ns}। आप किस तरह के लक्षण महसूस कर रहे हैं (जैसे सिरदर्द, बुखार, चक्कर, खांसी या पेट की असुविधा)?",
        }[safe_lang]

    if feeling_state == "improving":
        if sym_label:
            return {
                "en": (
                    f"I'm glad to hear you're doing better{ns}! Have your {sym_label} symptoms mostly eased or gone away, "
                    "or is anything still bothering you?"
                ),
                "ta": f"நீங்கள் நலமடைந்து வருகிறீர்கள் என்பதைக் கேட்டு மகிழ்ச்சி{ns}! உங்கள் {sym_label} குறைந்துவிட்டதா, அல்லது இன்னும் ஏதேனும் அசௌகரியம் உள்ளதா?",
                "te": f"మీరు కోలుకుంటున్నారని విని సంతోషం{ns}! మీ {sym_label} తగ్గిందా, లేక ఇంకా ఏదైనా అసౌకర్యం ఉందా?",
                "hi": f"यह जानकर अच्छा लगा कि आप बेहतर महसूस कर रहे हैं{ns}! क्या आपका {sym_label} कम हो गया है या ठीक हो गया है, या अभी भी कुछ परेशानी है?",
            }[safe_lang]
        return {
            "en": f"That's great to hear{ns}! Let me know if you're still noticing any lingering symptoms or if you have any health questions.",
            "ta": f"இதைக் கேட்டு மகிழ்ச்சி{ns}! ஏதேனும் அறிகுறிகள் இருந்தால் அல்லது உடல்நலக் கேள்விகள் இருந்தால் கேளுங்கள்.",
            "te": f"ఇది విని చాలా సంతోషం{ns}! ఇంకా ఏవైనా లక్షణాలు ఉన్నాయా లేదా ఏదైనా ఆరోగ్య ప్రశ్న ఉందా?",
            "hi": f"यह सुनकर बहुत अच्छा लगा{ns}! यदि कोई लक्षण अभी भी बाकी हो या कोई स्वास्थ्य प्रश्न हो तो बताएं।",
        }[safe_lang]

    if feeling_state == "stable":
        if sym_label and state.missing_slots:
            next_q = _pick_slot_question(state.primary_symptom or "cold_cough", state.missing_slots[0], safe_lang)
            return {
                "en": f"Thank you for updating me{ns} — I've noted your {sym_label} is not getting worse. {next_q}",
                "ta": f"தகவலுக்கு நன்றி{ns} — உங்கள் {sym_label} அதிகரிக்கவில்லை என்பதைக் குறித்துக் கொண்டேன். {next_q}",
                "te": f"సమాచారానికి ధన్యవాదాలు{ns} — మీ {sym_label} పెరగడం లేదని గమనించాను. {next_q}",
                "hi": f"जानकारी के लिए धन्यवाद{ns} — मैंने नोट कर लिया है कि आपका {sym_label} बढ़ नहीं रहा है। {next_q}",
            }[safe_lang]
        if sym_label:
            return {
                "en": f"Got it{ns} — glad your {sym_label} isn't getting worse. Keep resting and staying hydrated, and check with a clinician if it doesn't improve.",
                "ta": f"சரி{ns} — உங்கள் {sym_label} அதிகரிக்காதது நல்லது. ஓய்வு மற்றும் நீர்ச்சத்துடன் இருங்கள்; குறையவில்லை என்றால் மருத்துவரை அணுகவும்.",
                "te": f"అర్థమైంది{ns} — మీ {sym_label} పెరగకపోవడం మంచిది. విశ్రాంతి తీసుకోండి, తగ్గకపోతే వైద్యుడిని సంప్రదించండి.",
                "hi": f"ठीक है{ns} — यह अच्छा है कि आपका {sym_label} बढ़ नहीं रहा है। आराम करें और पानी पिएं; सुधार न हो तो चिकित्सक से मिलें।",
            }[safe_lang]
        return {
            "en": f"Glad to hear you're not feeling worse{ns}. What symptoms or health concern have you been dealing with?",
            "ta": f"நிலமை மோசமாகவில்லை என்பதைக் கேட்டு மகிழ்ச்சி{ns}. நீங்கள் எந்த அறிகுறியை எதிர்கொள்கிறீர்கள்?",
            "te": f"పరిస్థితి మరింత దిగజారలేదని విని సంతోషం{ns}. మీరు ఏ లక్షణాన్ని ఎదుర్కొంటున్నారు?",
            "hi": f"यह जानकर अच्छा लगा कि स्थिति बिगड़ नहीं रही है{ns}। आप किस लक्षण या स्वास्थ्य समस्या का सामना कर रहे हैं?",
        }[safe_lang]

    if feeling_state == "worsening":
        if sym_label and state.missing_slots:
            next_q = _pick_slot_question(state.primary_symptom or "cold_cough", state.missing_slots[0], safe_lang)
            return {
                "en": f"I'm sorry it's getting worse{ns} — worsening symptoms warrant prompt medical evaluation. {next_q}",
                "ta": f"அறிகுறிகள் அதிகரிக்கின்றன என்பதைக் கேட்டு வருந்துகிறேன்{ns} — உடனடி மருத்துவ ஆலோசனை பெறுவது நல்லது. {next_q}",
                "te": f"లక్షణాలు పెరుగుతున్నాయని విని విచారంగా ఉంది{ns} — తక్షణ వైద్య సలహా తీసుకోవడం మంచిది. {next_q}",
                "hi": f"यह सुनकर दुख हुआ कि लक्षण बढ़ रहे हैं{ns} — बढ़ते लक्षणों के लिए समय पर चिकित्सकीय जांच जरूरी है। {next_q}",
            }[safe_lang]
        return {
            "en": (
                f"I'm sorry you're feeling worse{ns}. Worsening symptoms warrant prompt medical evaluation. "
                "What symptoms are getting worse, and do you have any urgent warning signs like chest pain, trouble breathing, fainting, or severe pain?"
            ),
            "ta": f"உங்கள் நிலை மோசமாகிறது என்பதைக் கேட்டு வருந்துகிறேன்{ns}. எந்த அறிகுறிகள் அதிகரிக்கின்றன, மார்பு வலி அல்லது மூச்சுத் திணறல் போன்ற அவசர அறிகுறிகள் உள்ளனவா?",
            "te": f"మీరు మరింత బాగా లేరని విని విచారంగా ఉంది{ns}. ఏ లక్షణాలు పెరుగుతున్నాయి, ఛాతీ నొప్పి లేదా శ్వాస ఇబ్బంది వంటి అత్యవసర లక్షణాలు ఉన్నాయా?",
            "hi": f"यह सुनकर दुख हुआ कि आप पहले से अधिक अस्वस्थ महसूस कर रहे हैं{ns}। कौन-से लक्षण बढ़ रहे हैं, और क्या सीने में दर्द, सांस लेने में कठिनाई या बेहोशी जैसे कोई गंभीर संकेत हैं?",
        }[safe_lang]

    # uncertain
    return {
        "en": f"That's completely okay{ns}. Take your time — whenever you're ready, you can share anything that feels off or ask a general health question.",
        "ta": f"பரவாயில்லை{ns}. தயாராக இருக்கும்போது உங்கள் அறிகுறி அல்லது பொது சுகாதாரக் கேள்வியைப் பகிரலாம்.",
        "te": f"పర్వాలేదు{ns}. మీకు సిద్ధంగా ఉన్నప్పుడు ఏదైనా లక్షణం లేదా ఆరోగ్య ప్రశ్నను పంచుకోండి.",
        "hi": f"कोई बात नहीं{ns}। जब भी आप तैयार हों, कोई भी लक्षण या सामान्य स्वास्थ्य प्रश्न साझा कर सकते हैं।",
    }[safe_lang]


def build_interactive_symptom_response(
    text: str,
    lang: str,
    provider_configured: bool,
    history: list[dict[str, str]] | None = None,
    has_general_topic_match: bool = False,
) -> dict[str, Any] | None:
    """
    Route everyday conversations, name introductions, topic changes, active symptom
    follow-ups, and self-care/prevention guidance using structured session-only state.
    """
    safe_lang = lang if lang in ("en", "ta", "te", "hi") else "en"
    prior_user_texts = [t["text"] for t in (history or []) if t.get("role") == "user" and t.get("text")]
    all_user_texts = prior_user_texts + [text]
    preferred_name = extract_preferred_name(all_user_texts)

    # Level 3: Everyday conversation & introductions (must run BEFORE inheriting prior symptom)
    everyday = detect_everyday_intent(text)
    if everyday is not None:
        ev_intent, _ = everyday
        return {
            "status": "ok",
            "language": safe_lang,
            "safety_category": "educational_awareness",
            "source_mode": "curated_educational_library",
            "response_key": f"careai.everyday_{ev_intent}",
            "response_text": _build_everyday_reply(ev_intent, preferred_name, safe_lang),
            "disclaimer_key": "careai.chat_disclaimer",
            "provider_configured": provider_configured,
            "persisted": False,
        }

    state = build_conversation_state(history, text)
    current_topic = detect_symptom_topic(text)
    intent = detect_followup_intent(text)

    has_active_prior = bool(state.primary_symptom and state.last_asked_slots)
    looks_like_followup = has_active_prior and (
        _is_negative_answer(text)
        or _is_unknown_answer(text)
        or bool(_FOLLOWUP_ANSWER_RE.search(text))
        or bool(_extract_duration_phrase(text))
        or bool(_extract_context_notes(text))
        or bool(_TRAJECTORY_IMPROVING_RE.search(text))
        or bool(_TRAJECTORY_WORSENING_RE.search(text))
        or bool(NATIVE_IMPROVING_RE.search(text))
        or bool(NATIVE_WORSENING_RE.search(text))
        or bool(NATIVE_SEVERITY_RE.search(text))
        or bool(NATIVE_DURATION_RE.search(text))
        or bool(_TRAJECTORY_INTERMITTENT_RE.search(text))
        or bool(_TRAJECTORY_CONTINUOUS_RE.search(text))
        or bool(_FEVER_TEMP_RE.search(text))
        or bool(_COUGH_TYPE_RE.search(text))
        or bool(_ASSOCIATED_RE.search(text))
    )

    topic = current_topic or (state.primary_symptom if (intent is not None or looks_like_followup) else None)
    if has_general_topic_match and not topic and not looks_like_followup:
        return None

    feeling_now = detect_feeling_state(text)
    if (
        current_topic is None
        and intent is None
        and feeling_now is not None
        and not (has_active_prior and (_is_negative_answer(text) or feeling_now == "uncertain"))
    ):
        return {
            "status": "ok",
            "language": safe_lang,
            "safety_category": "educational_awareness",
            "source_mode": "curated_educational_library",
            "response_key": f"careai.everyday_feeling_{feeling_now}",
            "response_text": _build_feeling_reply(feeling_now, state, safe_lang),
            "disclaimer_key": "careai.chat_disclaimer",
            "provider_configured": provider_configured,
            "persisted": False,
        }

    if not topic and not intent:
        return None

    if intent in ("relief", "precautions", "spread_prevention") and not topic:
        clarify = {
            "en": f"I'd be glad to share general guidance{_name_suffix(preferred_name)}. Could you let me know which symptom or health concern you're asking about?",
            "ta": "உங்களுக்கு உதவ விரும்புகிறேன். எந்த அறிகுறி அல்லது உடல்நலப் பிரச்சனைக்கு தகவல்கள் வேண்டும் என்பதைக் கூற முடியுமா?",
            "te": "మీకు సహాయం చేయడానికి సంతోషిస్తున్నాను. ఏ లక్షణం లేదా ఆరోగ్య సమస్య కోసం సమాచారం కావాలో చెప్పగలరా?",
            "hi": "मैं आपकी सहायता करने के लिए तैयार हूं। कृपया बताएं कि आप किस लक्षण या स्वास्थ्य समस्या के बारे में जानना चाहते हैं?",
        }[safe_lang]
        return {
            "status": "ok",
            "language": safe_lang,
            "safety_category": "educational_awareness",
            "source_mode": "curated_educational_library",
            "response_key": "careai.interactive_clarification",
            "response_text": clarify,
            "disclaimer_key": "careai.chat_disclaimer",
            "provider_configured": provider_configured,
            "persisted": False,
        }

    active_topic = topic or state.primary_symptom or "cold_cough"

    if intent in ("relief", "precautions", "spread_prevention"):
        response_text = _build_structured_guidance_reply(active_topic, intent, state, safe_lang)
    else:
        is_followup_turn = bool(prior_user_texts) and any(
            detect_symptom_topic(p) == state.primary_symptom for p in prior_user_texts
        )
        response_text = _build_stateful_symptom_reply(state, is_followup_turn, safe_lang)

    return {
        "status": "ok",
        "language": safe_lang,
        "safety_category": "educational_awareness",
        "source_mode": "curated_educational_library",
        "response_key": "careai.interactive_symptom_guidance",
        "response_text": response_text,
        "disclaimer_key": "careai.chat_disclaimer",
        "provider_configured": provider_configured,
        "persisted": False,
    }
