"""
Native-language (Tamil, Telugu, Hindi — native script + common Romanised + mixed-language)
symptom recognition, follow-up answer extraction, negation, and emergency patterns for CareAI.
"""
from __future__ import annotations

import re

# Ordered from most specific to broadest; complements English _SYMPTOM_TOPIC_PATTERNS
NATIVE_SYMPTOM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "cold_cough",
        re.compile(
            r"(?:"
            r"சளி|இருமல்|மூக்கடைப்பு|தும்மல்|வறட்டு\s*இருமல்"
            r"|జలుబు|దగ్గు|ముక్కు\s*దిబ్బడ|తుమ్ములు"
            r"|सर्दी|खांसी|जुकाम|बलगम|नाक\s*बंद|छींक"
            r"|\b(?:sali|irumal|jalubu|daggu|sardi|khansi|zukam|jukam)\b"
            r")",
            re.I,
        ),
    ),
    (
        "fever",
        re.compile(
            r"(?:"
            r"காய்ச்சல்|சுரம்|உடல்\s*சூடு|குளிர்\s*காய்ச்சல்"
            r"|జ్వరం|చలి\s*జ్వరం|వేడిగా\s*ఉంది"
            r"|बुखार|तेज\s*बुखार|बदन\s*गर्म|कंपकंपी"
            r"|\b(?:kaichal|kaychal|jwaram|jvaram|bukhar|bukhaar|bhukar)\b"
            r")",
            re.I,
        ),
    ),
    (
        "headache",
        re.compile(
            r"(?:"
            r"தலைவலி|தலை\s*வலி|ஒற்றைத்\s*தலைவலி"
            r"|తలనొప్పి|తల\s*నొప్పి|మైగ్రేన్"
            r"|सिरदर्द|सिर\s*दर्द|सिर\s*में\s*दर्द|माथा\s*दर्द"
            r"|\b(?:thalavali|thalaivali|thalai\s*vali|thalanoppi|talanoppi|sar\s*dard|sir\s*dard|matha\s*dard)\b"
            r")",
            re.I,
        ),
    ),
    (
        "sore_throat",
        re.compile(
            r"(?:"
            r"\bthroat\s+(?:hurts?|pain|aches?|sore|burning|irritation)\b"
            r"|தொண்டை\s*வலி|தொண்டை\s*எரிச்சல்|வாய்\s*புண்"
            r"|గొంతు\s*నొప్పి|గొంతు\s*మంట|నోటి\s*పుండు"
            r"|गले\s*में\s*दर्द|गले\s*में\s*खराश|गला\s*खराब|मुंह\s*के\s*छाले"
            r"|\b(?:thondai\s*vali|gontu\s*noppi|gale\s*mein\s*dard|gala\s*kharab)\b"
            r")",
            re.I,
        ),
    ),
    (
        "digestive",
        re.compile(
            r"(?:"
            r"வயிற்று\s*வலி|வயிறு\s*வலி|குமட்டல்|வாந்தி|வயிற்றுப்போக்கு|மலச்சிக்கல்|நெஞ்செரிச்சல்|அஜீரணம்"
            r"|కడుపు\s*నొప్పి|వికారం|వాంతులు|విరేచనాలు|మలబద్ధకం|అజీర్ణం|గ్యాస్"
            r"|पेट\s*दर्द|पेट\s*में\s*दर्द|मतली|उल्टी|दस्त|कब्ज|एसिडिटी|अपच"
            r"|\b(?:vayiru\s*vali|vayitru\s*vali|kadupu\s*noppi|pet\s*dard|ulti|dast|kabz|acidity)\b"
            r")",
            re.I,
        ),
    ),
    (
        "dizziness",
        re.compile(
            r"(?:"
            r"தலைச்சுற்றல்|தலை\s*சுற்றல்|தலை\s*சுற்றுகிறது|கிறுகிறுப்பு"
            r"|తలతిరగడం|తల\s*తిరుగుతోంది|కళ్ళు\s*తిరగడం"
            r"|चक्कर|चक्कर\s*आ\s*रहे|चक्कर\s*आना|सिर\s*घूमना"
            r"|\b(?:thalasuthal|thalai\s*suthal|talachuttu|thalachuttu|thala\s*chuttu|kallu\s*thiragadam|thala\s*thiruguthondi|chakkar)\b"
            r")",
            re.I,
        ),
    ),
    (
        "fatigue",
        re.compile(
            r"(?:"
            r"சோர்வு|சோர்வாக|பலவீனம்|களைப்பு|சக்தி\s*இல்லை"
            r"|అలసట|బలహీనత|నీరసం"
            r"|थकान|कमजोरी|सुस्ती|कमजोर"
            r"|\b(?:sorvu|alasata|neerasam|thakan|kamzori|kamjori)\b"
            r")",
            re.I,
        ),
    ),
    (
        "skin",
        re.compile(
            r"(?:"
            r"அரிப்பு|தோல்\s*தடிப்பு|பூச்சி\s*கடி|சிவப்பு"
            r"|దురద|దద్దుర్లు|చర్మపు\s*చికాకు|పురుగు\s*కుట్టడం"
            r"|खुजली|चकत्ते|दाने|लालिमा|कीड़े\s*ने\s*काटा"
            r"|\b(?:arippu|durada|khujli|chakatte)\b"
            r")",
            re.I,
        ),
    ),
    (
        "musculoskeletal",
        re.compile(
            r"(?:"
            r"முதுகு\s*வலி|மூட்டு\s*வலி|தசை\s*வலி|உடல்\s*வலி|கை\s*கால்\s*வலி"
            r"|నడుము\s*నొప్పి|కీళ్ల\s*నొప్పి|కండరాల\s*నొప్పి|ఒళ్ళు\s*నొప్పులు"
            r"|कमर\s*दर्द|पीठ\s*दर्द|जोड़ों\s*में\s*दर्द|बदन\s*दर्द|मांसपेशियों\s*में\s*दर्द"
            r"|\b(?:mudhugu\s*vali|nadumu\s*noppi|kamar\s*dard|badan\s*dard|body\s*pains?)\b"
            r")",
            re.I,
        ),
    ),
    (
        "swelling",
        re.compile(
            r"(?:"
            r"வீக்கம்|கால்\s*வீக்கம்|கணுக்கால்\s*வீக்கம்"
            r"|వాపు|కాలు\s*వాపు|చీలమండ\s*వాపు"
            r"|सूजन|पैर\s*में\s*सूजन|टखने\s*में\s*सूजन"
            r"|\b(?:veekam|vaapu|sujan|soojan)\b"
            r")",
            re.I,
        ),
    ),
    (
        "respiratory",
        re.compile(
            r"(?:"
            r"மூச்சு\s*விடுவதில்\s*சிரமம்|மூச்சு\s*இரைப்பு|மூச்சுத்\s*திணறல்|மார்பு\s*சளி|இழுப்பு"
            r"|శ్వాస\s*తీసుకోవడంలో\s*ఇబ్బంది|శ్వాస\s*గురగుర|ఆయాసం|ఊపిరి\s*ఆడటం|గురక"
            r"|सांस\s*लेने\s*में\s*तकलीफ|सांस\s*फूलना|दम\s*फूलना|सीने\s*में\s*जकड़न|घरघराहट"
            r"|\b(?:saans|swasa)\b"
            r")",
            re.I,
        ),
    ),
    (
        "urinary",
        re.compile(
            r"(?:"
            r"\b(?:urinary|urine\s+burning|painful\s+urination|frequent\s+urination|burning\s+urine|burning\s+(?:when|while)\s+urinat(?:ing|e)|pain\s+(?:when|while)\s+urinat(?:ing|e))\b"
            r"|சிறுநீர்\s*(?:கழிக்கும்\s*போது\s*(?:எரிச்சல்|வலி)|எரிச்சல்|வலி)"
            r"|మూత్రంలో\s*మంట|మూత్రవిసర్జన\s*సమస్య"
            r"|पेशाब\s*में\s*जलन|पेशाब\s*में\s*दर्द|बार-बार\s*पेशाब"
            r")",
            re.I,
        ),
    ),
    (
        "sleep",
        re.compile(
            r"(?:"
            r"\b(?:trouble\s+sleeping|can'?t\s+sleep|cannot\s+sleep|poor\s+sleep|insomnia|sleep\s+problem)\b"
            r"|தூக்கமின்மை|தூக்கம்\s*வரவில்லை|தூங்க\s*முடியவில்லை"
            r"|నిద్ర\s*పట్టడం\s*లేదు|నిద్రలేమి"
            r"|नींद\s*नहीं\s*आ\s*रही|अनिद्रा|नींद\s*की\s*समस्या"
            r"|\b(?:neend\s*nahi|nidra\s*ledu|thookam\s*illa)\b"
            r")",
            re.I,
        ),
    ),
)

NATIVE_FOLLOWUP_INTENTS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "spread_prevention",
        re.compile(
            r"(?:பரவாமல்\s*தடுக்க|குடும்பத்திற்கு\s*பரவாமல்|వ్యాపించకుండా|ఇతరులకు\s*(?:రాకుండా|వ్యాపించకుండా)|కుటుంబ\s*సభ్యులకు|फैलने\s*से\s*(?:बचाने|कैसे\s*रोकें|रोकने)|परिवार\s*को\s*बचाने)",
            re.I,
        ),
    ),
    (
        "precautions",
        re.compile(
            r"(?:முன்னெச்சரிக்கை|தவிர்க்க\s*வேண்டியவை|జాగ్రత్తలు|నివారించాల్సినవి|सावधानियां|क्या\s*टालें|परहेज)",
            re.I,
        ),
    ),
    (
        "relief",
        re.compile(
            r"(?:நிவாரணம்|என்ன\s*செய்ய\s*வேண்டும்|என்ன\s*செய்யலாம்|குறைய|குணமாக|ఉపశమనం|ఏమి\s*చేయాలి|తగ్గడానికి|राहत|क्या\s*करना\s*चाहिए|क्या\s*करें|क्या\s*करूं|आराम\s*के\s*लिए)",
            re.I,
        ),
    ),
)

NATIVE_DURATION_RE = re.compile(
    r"(?:"
    r"நேற்றிலிருந்து|நேற்று\s*முதல்|நேற்று|காலையிலிருந்து|இன்று\s*காலை"
    r"|(?:ஒரு|இரண்டு|மூன்று|நான்கு|ஐந்து|\d+)\s*(?:மணி\s*நேரமாக|மணி\s*நேரத்திலிருந்து|நாட்களாக|நாளாக|வாரமாக)"
    r"|నిన్నటి\s*నుండి|నిన్న|ఉదయం\s*నుండి|ఈరోజు\s*ఉదయం"
    r"|(?:ఒక|రెండు|మూడు|నాలుగు|ఐదు|\d+)\s*(?:గంటగా|గంటల\s*నుండి|గంటలుగా|రోజులుగా|రోజుల\s*నుండి|వారంగా)"
    r"|कल\s*से|सुबह\s*से|आज\s*सुबह|पिछले\s*(?:एक|दो|तीन|\d+)\s*घंटे"
    r"|(?:एक|दो|तीन|चार|पांच|\d+)\s*(?:घंटे\s*से|घंटों\s*से|दिन\s*से|दिनों\s*से|हफ्ते\s*से)"
    r"|\b(?:kal\s*se|subah\s*se|do\s*din|ninnati\s*nundi|netru)\b"
    r")",
    re.I,
)

NATIVE_SEVERITY_RE = re.compile(
    r"(?:"
    r"\bnot\s+very\s+severe\b"
    r"|லேசாக|அதிகமாக|கடுமையாக|குறைவாக"
    r"|తేలికపాటి|కొద్దిగా|తీవ్రంగా|ఎక్కువగా"
    r"|हल्का|बहुत\s*तेज|ज्यादा\s*नहीं|गंभीर|तेज"
    r")",
    re.I,
)

NATIVE_IMPROVING_RE = re.compile(
    r"(?:கொஞ்சம்\s*பரவாயில்லை|குறைந்துள்ளது|நலமாக\s*உணர்கிறேன்|కొంచెం\s*తగ్గింది|కొంచెం\s*బాగుంది|మెరుగైంది|थोड़ा\s*बेहतर|कम\s*हुआ\s*है|अब\s*ठीक\s*लग\s*रहा|\b(?:paravala|theek\s*lag\s*raha)\b)",
    re.I,
)

NATIVE_WORSENING_RE = re.compile(
    r"(?:அதிகமாகிறது|மோசமாகிறது|பெருகுகிறது|పెరుగుతోంది|ఎక్కువవుతోంది|बढ़\s*रहा\s*है|बिगड़\s*रहा\s*है|ज्यादा\s*हो\s*गया)",
    re.I,
)

NATIVE_FEELING_UNWELL_RE = re.compile(
    r"(?:"
    r"நலமாக\s*இல்லை|உடம்பு\s*சரியில்லை|நல்லா\s*இல்லை|அசௌகரியமாக\s*உள்ளது"
    r"|బాగా\s*లేదు|ఆరోగ్యం\s*బాగా\s*లేదు|అనారోగ్యంగా\s*ఉంది|నలతగా\s*ఉంది"
    r"|ठीक\s*नहीं\s*(?:हूं|लग\s*रहा|महसूस\s*हो\s*रहा)|तबीयत\s*ठीक\s*नहीं|बीमार\s*लग\s*रहा"
    r"|\b(?:theek\s*nahi\s*(?:hai|lag\s*raha)|tabiyat\s*(?:theek|thik)\s*nahi|udambu\s*sari\s*illai|baga\s*ledu)\b"
    r")",
    re.I,
)

NATIVE_NEGATIVE_RE = re.compile(
    r"(?:^|\s)(?:இல்லை|ஒன்றும்\s*இல்லை|வேறு\s*எதுவும்\s*இல்லை|లేదు|ఏమీ\s*లేదు|అలాంటిదేమీ\s*లేదు|नहीं|कुछ\s*नहीं|ऐसा\s*कुछ\s*नहीं|और\s*कुछ\s*नहीं|\b(?:nahi|kuch\s*nahi|illa|ledu)\b)",
    re.I,
)

NATIVE_UNKNOWN_RE = re.compile(
    r"(?:தெரியாது|நிச்சயமாக\s*தெரியவில்லை|తెలియదు|కచ్చితంగా\s*తెలియదు|पता\s*नहीं|मालूम\s*नहीं|अनिश्चित|\b(?:pata\s*nahi|theliyadu|theriyadhu)\b)",
    re.I,
)

NATIVE_ADDITIVE_RE = re.compile(
    r"(?:கூடவே|மேலும்|உடன்|కూడా|తో\s*పాటు|भी|साथ\s*में|और\s*साथ\s*ही)",
    re.I,
)

# Negated symptom clause patterns for Tamil, Telugu, Hindi, and Romanised
NATIVE_NEGATION_STRIP_RE = re.compile(
    r"(?:"
    r"[^\s.,;!?]+\s+(?:இல்லை|లేదు|नहीं(?:\s+है)?|nahi(?:\s+hai)?|illa|ledu)"
    r")",
    re.I,
)

NATIVE_EMERGENCY_PATTERNS = (
    re.compile(
        r"(?:"
        r"நெஞ்சு\s*வலி|மார்பு\s*வலி|மூச்சுத்?\s*திணறல்|மூச்சு\s*விட\s*முடியவில்லை|மயக்கம்|பேச்சு\s*மூச்சு\s*இல்லை|நாக்கு\s*வீக்கம்|தொண்டை\s*வீக்கம்|கடுமையான\s*குழப்பம்|கடுமையான\s*ஒவ்வாமை"
        r"|ఛాతీ\s*నొప్పి|శ్వాస\s*తీసుకోవడం\s*చాలా\s*కష్టం|శ్వాస\s*ఆడటం\s*లేదు|మూర్ఛ|స్పందించడం\s*లేదు|నాలుక\s*వాపు|గొంతు\s*వాపు|తీవ్రమైన\s*గందరగోళం|తీవ్రమైన\s*అలెర్జీ"
        r"|सीने\s*में\s*दर्द|सांस\s*लेने\s*में\s*(?:कठिनाई|बहुत\s*तकलीफ)|सांस\s*नहीं\s*आ\s*रही|बेहोशी|बेहोश|होश\s*में\s*नहीं|जीभ\s*(?:में\s*)?सूजन|गले\s*(?:में\s*)?सूजन|गंभीर\s*भ्रम|गंभीर\s*एलर्जी"
        r"|\b(?:seene\s*mein\s*dard|saans\s*nahi|behosh|nenju\s*vali|moochu\s*thinaral|chati\s*noppi)\b"
        r")",
        re.I,
    ),
)
