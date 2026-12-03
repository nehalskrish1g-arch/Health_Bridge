"""
Central Multilingual Medical Terminology & Explanation System for CareAI (en, ta, te, hi).

Covers:
1. Colorectal cancer terminology (16 terms)
2. Colorectal screening terminology (11 terms)
3. General medical terminology (16 terms)

All explanations use simple, understandable, educational language in English, Tamil,
Telugu, and Hindi without diagnosing conditions or prescribing treatment.
"""
from __future__ import annotations

import re
from typing import Any

# Definition/terminology cue (used for general terms that could otherwise be symptom reports)
_DEFINITION_CUE_RE = re.compile(
    r"(?:"
    r"\b(?:what\s+is|what\s+are|what\s+does|define|definition|meaning\s+of|explain|term|terminology|understand)\b"
    r"|என்றால்\s*என்ன|பொருள்\s*என்ன|விளக்கவும்|அர்த்தம்"
    r"|అంటే\s*ఏమిటి|అర్థం\s*ఏమిటి|వివరించండి"
    r"|क्या\s*(?:है|होता\s*है|होती\s*है|मतलब)|मतलब\s*क्या|परिभाषा|समझाइए"
    r")",
    re.I,
)

# Each entry: (term_key, require_definition_cue_if_symptom_overlap, pattern, {en, ta, te, hi})
MEDICAL_TERMINOLOGY_ENTRIES: tuple[tuple[str, bool, re.Pattern[str], dict[str, str]], ...] = (
    # --- 1. Colorectal Cancer Terminology (16 terms) ---
    (
        "colorectal_cancer",
        True,
        re.compile(r"(?:\bcolorectal\s+cancer\b|பெருங்குடல்\s*மற்றும்\s*மலக்குடல்\s*புற்றுநோய்|కొలొరెక్టల్\s*క్యాన్సర్|कोलोरेक्टल\s*कैंसर)", re.I),
        {
            "en": "Colorectal cancer is a cancer that starts in the large intestine—either the colon or the rectum. It often begins slowly as small non-cancerous growths called polyps, which is why regular screening helps detect changes early.",
            "ta": "பெருங்குடல் மற்றும் மலக்குடல் புற்றுநோய் (Colorectal cancer) என்பது பெருங்குடல் அல்லது மலக்குடலில் தொடங்கும் புற்றுநோயாகும். இது பெரும்பாலும் பாலிப் எனப்படும் சிறிய கட்டிகளாக மெதுவாகத் தொடங்குவதால், வழக்கமான பரிசோதனை மூலம் முன்கூட்டியே கண்டறிய உதவும்.",
            "te": "కొలొరెక్టల్ క్యాన్సర్ అనేది పెద్ద పేగు (కోలన్) లేదా మలద్వారం (రెక్టమ్) లో మొదలయ్యే క్యాన్సర్. ఇది సాధారణంగా పాలిప్స్ అనే చిన్న కణుతుల నుండి నెమ్మదిగా ప్రారంభమవుతుంది, అందుకే నియమిత స్క్రీనింగ్ త్వరగా గుర్తించడానికి సహాయపడుతుంది.",
            "hi": "कोलोरेक्टल कैंसर बड़ी आंत (कोलन) या मलाशय (रेक्टम) में शुरू होने वाला कैंसर है। यह अक्सर पॉलिप नामक छोटे उभारों से धीरे-धीरे शुरू होता है, इसलिए नियमित जांच से इसे शुरुआती अवस्था में पकड़ने में मदद मिलती है।",
        },
    ),
    (
        "colon_cancer",
        True,
        re.compile(r"(?:\bcolon\s+cancer\b|பெருங்குடல்\s*புற்றுநோய்|కోలన్\s*క్యాన్సర్|పెద్ద\s*పేగు\s*క్యాన్సర్|कोलन\s*कैंसर|बड़ी\s*आंत\s*का\s*कैंसर)", re.I),
        {
            "en": "Colon cancer begins in the colon, the main upper part of the large intestine that absorbs water and nutrients. Early screening can find polyps before they turn into cancer.",
            "ta": "பெருங்குடல் புற்றுநோய் (Colon cancer) என்பது நீரையும் சத்துக்களையும் உறிஞ்சும் பெரிய குடலின் மேல் பகுதியில் தொடங்குகிறது. ஆரம்பப் பரிசோதனைகள் பாலிப்களை புற்றுநோயாக மாறும் முன் கண்டறிய உதவும்.",
            "te": "కోలన్ క్యాన్సర్ పెద్ద పేగు యొక్క ప్రధాన భాగమైన కోలన్‌లో మొదలవుతుంది. ముందస్తు స్క్రీనింగ్ ద్వారా పాలిప్స్ క్యాన్సర్‌గా మారకముందే గుర్తించవచ్చు.",
            "hi": "कोलन कैंसर बड़ी आंत के मुख्य भाग (कोलन) में शुरू होता है। शुरुआती स्क्रीनिंग से पॉलिप्स को कैंसर बनने से पहले ही पहचाना जा सकता है।",
        },
    ),
    (
        "rectal_cancer",
        True,
        re.compile(r"(?:\brectal\s+cancer\b|மலக்குடல்\s*புற்றுநோய்|రెక్టల్\s*క్యాన్సర్|మలద్వార\s*క్యాన్సర్|रेक्टल\s*कैंसर|मलाशय\s*का\s*कैंसर)", re.I),
        {
            "en": "Rectal cancer starts in the rectum, the final few inches of the large intestine just before the anus. Because it is near pelvic structures, its diagnosis and treatment planning differ slightly from colon cancer.",
            "ta": "மலக்குடல் புற்றுநோய் (Rectal cancer) என்பது பெரிய குடலின் இறுதிப் பகுதியான மலக்குடலில் தொடங்குகிறது. இதன் அமைவிடத்தைப் பொறுத்து சிகிச்சைத் திட்டம் பெருங்குடல் புற்றுநோயிலிருந்து சற்று மாறுபடலாம்.",
            "te": "రెక్టల్ క్యాన్సర్ పెద్ద పేగు చివరి భాగమైన మలద్వార మార్గం (రెక్టమ్) లో మొదలవుతుంది. దీని స్థానం కారణంగా చికిత్స ప్రణాళిక కోలన్ క్యాన్సర్ నుండి కొంత భిన్నంగా ఉంటుంది.",
            "hi": "रेक्टल कैंसर बड़ी आंत के अंतिम हिस्से (मलाशय/रेक्टम) में शुरू होता है। इसके स्थान के कारण इसकी जांच और उपचार की योजना कोलन कैंसर से थोड़ी अलग हो सकती है।",
        },
    ),
    (
        "colon",
        True,
        re.compile(r"(?:\bcolon\b(?!\s+(?:cancer|vs|and))|பெருங்குடல்(?!\s*புற்றுநோய்)|కోలన్|పెద్ద\s*పేగు|कोलन(?!\s*कैंसर)|बड़ी\s*आंत)", re.I),
        {
            "en": "The colon is the longest part of your large intestine. It absorbs water and salts from digested food and moves remaining waste toward the rectum.",
            "ta": "பெருங்குடல் (Colon) என்பது பெரிய குடலின் நீளமான பகுதியாகும். இது செரிமானமான உணவிலிருந்து நீரையும் உப்புகளையும் உறிஞ்சி, கழிவை மலக்குடலுக்கு அனுப்புகிறது.",
            "te": "కోలన్ (పెద్ద పేగు) జీర్ణమైన ఆహారం నుండి నీరు మరియు లవణాలను గ్రహించి, వ్యర్థాలను రెక్టమ్ వైపుకు పంపే పేగు యొక్క పొడవైన భాగం.",
            "hi": "कोलन (बड़ी आंत) पाचन तंत्र का वह लंबा हिस्सा है जो पचे हुए भोजन से पानी और खनिज सोखता है और मल को मलाशय तक पहुंचाता है।",
        },
    ),
    (
        "rectum",
        True,
        re.compile(r"(?:\brectum\b|மலக்குடல்(?!\s*புற்றுநோய்)|రెక్టమ్|మలాశయం|रेक्टम|मलाशय(?!\s*का\s*कैंसर))", re.I),
        {
            "en": "The rectum is the final straight section of the large intestine that holds stool briefly before it leaves the body during a bowel movement.",
            "ta": "மலக்குடல் (Rectum) என்பது மலம் வெளியேறுவதற்கு முன் சிறிது நேரம் தங்கும் பெரிய குடலின் இறுதிப் பகுதியாகும்.",
            "te": "రెక్టమ్ (మలాశయం) అనేది మలం శరీరం నుండి బయటకు వెళ్లే ముందు కొద్దిసేపు నిల్వ ఉండే పెద్ద పేగు చివరి భాగం.",
            "hi": "रेक्टम (मलाशय) बड़ी आंत का अंतिम हिस्सा है, जहां शरीर से बाहर निकलने से पहले मल थोड़ी देर रुकता है।",
        },
    ),
    (
        "tumour",
        False,
        re.compile(r"(?:\btumou?rs?\b|கட்டி|కణితి|ట్యూమర్|ट्यूमर|गांठ)", re.I),
        {
            "en": "A tumour is an abnormal lump or growth of cells. Some tumours are benign (non-cancerous and do not spread), while others are malignant (cancerous) and need medical evaluation.",
            "ta": "கட்டி (Tumour) என்பது செல்களின் அசாதாரண வளர்ச்சியாகும். சில கட்டிகள் சாதாரணமானவை (புற்றுநோய் அல்லாதவை); சில புற்றுநோய் கட்டிகளாக இருக்கலாம், எனவே மருத்துவப் பரிசோதனை அவசியம்.",
            "te": "ట్యూమర్ (కణితి) అనేది కణాల అసాధారణ పెరుగుదల. కొన్ని కణుతులు హానికరం కానివి (క్యాన్సర్ కానివి), మరికొన్ని క్యాన్సర్ కణుతులు కావచ్చు కాబట్టి వైద్య పరీక్ష అవసరం.",
            "hi": "ट्यूमर कोशिकाओं की असामान्य गांठ या वृद्धि होती है। कुछ ट्यूमर सामान्य (गैर-कैंसर) होते हैं और कुछ कैंसरयुक्त हो सकते हैं, इसलिए चिकित्सकीय जांच जरूरी होती है।",
        },
    ),
    (
        "polyp",
        False,
        re.compile(r"(?:\bpolyps?\b|பாலிப்|పాలిప్|పాలిప్స్|पॉलिप|पॉलिप्स)", re.I),
        {
            "en": "A polyp is a small growth on the inner lining of the colon or rectum. Most polyps are harmless at first, but certain types can slowly turn into cancer over many years if not removed.",
            "ta": "பாலிப் (Polyp) என்பது பெருங்குடல் அல்லது மலக்குடலின் உள் சுவரில் தோன்றும் சிறிய வளர்ச்சியாகும். பல பாலிப்கள் தீங்கற்றவை, ஆனால் சில வகைகள் பல ஆண்டுகளில் புற்றுநோயாக மாறக்கூடும்.",
            "te": "పాలిప్ అనేది కోలన్ లేదా రెక్టమ్ లోపలి పొరపై ఏర్పడే చిన్న పెరుగుదల. చాలా పాలిప్స్ మొదట హానికరం కావు, కానీ కొన్ని రకాలు సంవత్సరాల తర్వాత క్యాన్సర్‌గా మారే అవకాశం ఉంటుంది.",
            "hi": "पॉलिप बड़ी आंत या मलाशय की अंदरूनी परत पर बनने वाला छोटा उभार है। अधिकतर पॉलिप शुरू में नुकसानदेह नहीं होते, लेकिन कुछ प्रकार कई वर्षों में कैंसर में बदल सकते हैं।",
        },
    ),
    (
        "screening",
        True,
        re.compile(r"(?:\bscreening\b(?!\s+(?:interval|eligibilit|overview|methods|options))|பரிசோதனை(?!\s*இடைவெளி|\s*தகுதி)|ஸ்கிரீனிங்|స్క్రీనింగ్(?!\s*వ్యవధి|\s*అర్హత)|स्क्रीनिंग(?!\s*अंतराल|\s*पात्रता)|\bनियमित\s*जांच\b)", re.I),
        {
            "en": "Screening means checking for a health condition before you have any symptoms. In colorectal care, screening helps find polyps or early cancer when it is easiest to treat.",
            "ta": "ஸ்கிரீனிங் (Screening) என்பது அறிகுறிகள் தோன்றுவதற்கு முன்பே நோயை அல்லது மாற்றங்களைக் கண்டறியும் முன்னெச்சரிக்கை பரிசோதனையாகும்.",
            "te": "స్క్రీనింగ్ అంటే లక్షణాలు కనిపించకముందే ఆరోగ్య సమస్యను గుర్తించే పరీక్ష. ఇది పాలిప్స్ లేదా క్యాన్సర్‌ను ప్రారంభ దశలోనే గుర్తించడానికి సహాయపడుతుంది.",
            "hi": "स्क्रीनिंग का अर्थ है लक्षण दिखने से पहले ही किसी बीमारी या बदलाव की जांच करना। इससे पॉलिप या शुरुआती कैंसर को समय रहते पकड़ा जा सकता है।",
        },
    ),
    (
        "early_detection",
        False,
        re.compile(r"(?:\bearly\s+detection\b|ஆரம்ப\s*கண்டறிதல்|ముందస్తు\s*గుర్తింపు|शुरुआती\s*पहचान|समय\s*पर\s*पहचान)", re.I),
        {
            "en": "Early detection means finding a condition or pre-cancerous change at its earliest stage—often before symptoms start—when care and treatment are typically most effective.",
            "ta": "ஆரம்ப கண்டறிதல் (Early detection) என்பது நோயை மிக ஆரம்ப நிலையிலேயே கண்டறிவதாகும்; இந்த நிலையில் சிகிச்சை மிகவும் பயனுள்ளதாக இருக்கும்.",
            "te": "ముందస్తు గుర్తింపు (Early detection) అంటే వ్యాధిని ప్రారంభ దశలోనే గుర్తించడం; ఈ దశలో చికిత్స ఎక్కువ ఫలితాన్నిస్తుంది.",
            "hi": "शुरुआती पहचान (Early detection) का मतलब है किसी बीमारी को सबसे प्रारंभिक अवस्था में ही पकड़ लेना, जब उपचार सबसे अधिक प्रभावी होता है।",
        },
    ),
    (
        "warning_signs",
        True,
        re.compile(r"(?:\bwarning\s+signs?\b|\bred\s+flags?\b|அபாய\s*அறிகுறிகள்|எச்சரிக்கை\s*அறிகுறிகள்|హెచ్చరిక\s*లక్షణాలు|चेतावनी\s*संकेत)", re.I),
        {
            "en": "Warning signs are symptoms that deserve prompt or urgent medical evaluation—such as blood in stool, unexplained weight loss, persistent abdominal pain, chest pain, or trouble breathing.",
            "ta": "எச்சரிக்கை அறிகுறிகள் (Warning signs) என்பவை உடனடி மருத்துவப் பரிசோதனை தேவைப்படும் அறிகுறிகளாகும்—உதாரணமாக மலத்தில் ரத்தம், காரணமற்ற எடை குறைவு, நெஞ்சு வலி அல்லது மூச்சுத் திணறல்.",
            "te": "హెచ్చరిక లక్షణాలు (Warning signs) అంటే తక్షణ వైద్య పరీక్ష అవసరమయ్యే సంకేతాలు—మలంలో రక్తం, కారణం లేని బరువు తగ్గడం, ఛాతీ నొప్పి లేదా శ్వాస ఇబ్బంది వంటివి.",
            "hi": "चेतावनी संकेत (Warning signs) वे लक्षण हैं जिन पर तुरंत डॉक्टर की सलाह जरूरी होती है—जैसे मल में खून, बिना कारण वजन घटना, सीने में दर्द या सांस लेने में कठिनाई।",
        },
    ),
    (
        "symptoms_term",
        True,
        re.compile(r"(?:\bsymptoms?\b|அறிகுறிகள்|లక్షణాలు|लक्षण)", re.I),
        {
            "en": "Symptoms are physical changes you feel or notice—such as fever, pain, fatigue, or cough—that signal your body may need rest, monitoring, or medical evaluation.",
            "ta": "அறிகுறிகள் (Symptoms) என்பவை காய்ச்சல், வலி, சோர்வு அல்லது இருமல் போன்று உங்கள் உடலில் நீங்கள் உணரும் மாற்றங்களாகும்.",
            "te": "లక్షణాలు (Symptoms) అంటే జ్వరం, నొప్పి, అలసట లేదా దగ్గు వంటి మీ శరీరంలో మీరు గమనించే మార్పులు.",
            "hi": "लक्षण (Symptoms) वे शारीरिक बदलाव हैं जिन्हें आप महसूस करते हैं—जैसे बुखार, दर्द, थकान या खांसी।",
        },
    ),
    (
        "risk_factors",
        True,
        re.compile(r"(?:\brisk\s+factors?\b|ஆபத்து\s*காரணிகள்|ప్రమాద\s*కారకాలు|जोखिम\s*कारक)", re.I),
        {
            "en": "Risk factors are traits or habits—such as age, family history, smoking, or low activity—that make a condition statistically more likely, though having a risk factor does not mean you will definitely get the disease.",
            "ta": "ஆபத்து காரணிகள் (Risk factors) என்பவை வயது, குடும்ப வரலாறு அல்லது வாழ்க்கை முறை போன்று நோய்க்கான வாய்ப்பை அதிகரிக்கும் காரணிகளாகும்; ஆனால் இவை இருந்தால் நோய் வரும் என்பது நிச்சயமல்ல.",
            "te": "ప్రమాద కారకాలు (Risk factors) అంటే వయసు, కుటుంబ చరిత్ర లేదా అలవాట్లు వంటి వ్యాధి వచ్చే అవకాశాన్ని పెంచే అంశాలు; కానీ అవి ఉన్నంత మాత్రాన వ్యాధి తప్పకుండా వస్తుందని కాదు.",
            "hi": "जोखिम कारक (Risk factors) वे स्थितियां या आदतें हैं—जैसे उम्र, पारिवारिक इतिहास या धूम्रपान—जो किसी बीमारी की संभावना बढ़ा सकती हैं, लेकिन इनका होना बीमारी की निश्चित पुष्टि नहीं है।",
        },
    ),
    (
        "family_history",
        False,
        re.compile(r"(?:\bfamily\s+history\b|குடும்ப\s*வரலாறு|కుటుంబ\s*చరిత్ర|पारिवारिक\s*इतिहास|परिवार\s*में\s*बीमारी)", re.I),
        {
            "en": "Family history means a record of health conditions (such as colorectal cancer or polyps) in close blood relatives. Sharing this with your doctor helps decide when to start screening.",
            "ta": "குடும்ப வரலாறு (Family history) என்பது நெருங்கிய இரத்த உறவுகளுக்கு ஏற்பட்ட உடல்நலப் பிரச்சனைகளின் பதிவாகும். இதை மருத்துவரிடம் பகிர்வது சரியான பரிசோதனை நேரத்தைத் தீர்மானிக்க உதவும்.",
            "te": "కుటుంబ చరిత్ర (Family history) అంటే దగ్గరి రక్తసంబంధీకులలో ఉన్న ఆరోగ్య సమస్యల వివరాలు. దీనిని వైద్యుడికి చెప్పడం వల్ల స్క్రీనింగ్ ఎప్పుడు ప్రారంభించాలో నిర్ణయించడానికి సహాయపడుతుంది.",
            "hi": "पारिवारिक इतिहास (Family history) का अर्थ है करीबी रक्त संबंधियों में रही बीमारियों का विवरण। इसे डॉक्टर को बताने से यह तय करने में मदद मिलती है कि जांच कब शुरू करनी चाहिए।",
        },
    ),
    (
        "prevention",
        True,
        re.compile(r"(?:\bprevention\b|தடுப்பு|முன்னெச்சரிக்கை|నివారణ|रोकथाम|बचाव)", re.I),
        {
            "en": "Prevention means steps that lower your chance of developing illness—such as healthy eating, regular exercise, avoiding tobacco, and staying up to date with recommended screenings.",
            "ta": "தடுப்பு (Prevention) என்பது ஆரோக்கியமான உணவு, உடற்பயிற்சி, புகையிலையைத் தவிர்த்தல் மற்றும் வழக்கமான பரிசோதனைகள் மூலம் நோய் அபாயத்தைக் குறைக்கும் நடவடிக்கைகளாகும்.",
            "te": "నివారణ (Prevention) అంటే ఆరోగ్యకరమైన ఆహారం, వ్యాయామం, పొగాకు మానడం మరియు నియమిత పరీక్షల ద్వారా వ్యాధి ప్రమాదాన్ని తగ్గించే చర్యలు.",
            "hi": "रोकथाम (Prevention) का अर्थ है संतुलित आहार, नियमित व्यायाम, तंबाकू से बचाव और समय पर जांच जैसे कदमों से बीमारी का जोखिम कम करना।",
        },
    ),
    (
        "diagnosis",
        True,
        re.compile(r"(?:\bdiagnosis\b|நோய்\s*கண்டறிதல்|వ్యాధి\s*నిర్ధారణ|निदान|बीमारी\s*की\s*पुष्टि)", re.I),
        {
            "en": "Diagnosis is the formal medical process a qualified doctor uses—combining exams, lab tests, or imaging—to confirm what condition is causing symptoms. CareAI cannot diagnose conditions.",
            "ta": "நோய் கண்டறிதல் (Diagnosis) என்பது பரிசோதனைகள் மற்றும் ஆய்வுகளின் அடிப்படையில் மருத்துவர் நோயை உறுதி செய்யும் முறையாகும். CareAI நோய்களைக் கண்டறியாது.",
            "te": "వ్యాధి నిర్ధారణ (Diagnosis) అంటే పరీక్షలు మరియు నివేదికల ఆధారంగా వైద్యులు వ్యాధిని ఖచ్చితంగా గుర్తించే ప్రక్రియ. CareAI వ్యాధి నిర్ధారణ చేయదు.",
            "hi": "निदान (Diagnosis) वह चिकित्सीय प्रक्रिया है जिसके द्वारा डॉक्टर जांच और परीक्षणों के आधार पर बीमारी की पुष्टि करते हैं। CareAI निदान नहीं करता।",
        },
    ),
    (
        "treatment",
        True,
        re.compile(r"(?:\btreatment\b|சிகிச்சை|చికిత్స|उपचार|इलाज)", re.I),
        {
            "en": "Treatment is the medical care plan—such as medicines, procedures, or lifestyle support—recommended by a doctor after a confirmed diagnosis.",
            "ta": "சிகிச்சை (Treatment) என்பது நோய் உறுதி செய்யப்பட்ட பிறகு மருத்துவர் பரிந்துரைக்கும் மருந்துகள் அல்லது மருத்துவ முறைகளாகும்.",
            "te": "చికిత్స (Treatment) అంటే వ్యాధి నిర్ధారణ తర్వాత వైద్యులు సూచించే మందులు లేదా వైద్య విధానాలు.",
            "hi": "उपचार (Treatment) वह चिकित्सीय देखभाल है—जैसे दवाएं या प्रक्रियाएं—जिसे डॉक्टर निदान के बाद तय करते हैं।",
        },
    ),
    # --- 2. Colorectal Screening Terminology (11 terms) ---
    (
        "colonoscopy_term",
        True,
        re.compile(r"(?:\bcolonoscopy\b|கொலோனோஸ்கோபி|కోలనోస్కోపీ|कोलोनोस्कोपी)", re.I),
        {
            "en": "A colonoscopy is an examination where a doctor uses a thin, flexible tube with a tiny camera to view the entire colon and rectum, and can remove polyps during the same procedure.",
            "ta": "கொலோனோஸ்கோபி (Colonoscopy) என்பது மெல்லிய கேமரா குழாய் மூலம் மருத்துவர் முழு பெருங்குடல் மற்றும் மலக்குடலைப் பரிசோதித்து, தேவைப்பட்டால் பாலிப்களை அகற்றும் பரிசோதனையாகும்.",
            "te": "కోలనోస్కోపీ (Colonoscopy) అనేది సన్నని కెమెరా ట్యూబ్ ద్వారా వైద్యులు పెద్ద పేగు మరియు మలద్వారాన్ని పూర్తిగా పరిశీలించి, అవసరమైతే పాలిప్స్‌ను తొలగించే పరీక్ష.",
            "hi": "कोलोनोस्कोपी (Colonoscopy) एक जांच है जिसमें डॉक्टर कैमरे वाली पतली लचीली नली से पूरी बड़ी आंत और मलाशय को देखते हैं और जरूरत पड़ने पर पॉलिप्स को हटा भी सकते हैं।",
        },
    ),
    (
        "fit_term",
        False,
        re.compile(r"(?:\bfit\b(?:\s+test)?|faecal\s+immunochemical|fecal\s+immunochemical|எஃப்\.?ஐ\.?டி|ఎఫ్\.?ఐ\.?టి|एफआईटी)", re.I),
        {
            "en": "FIT (Faecal Immunochemical Test) is an easy at-home stool test that checks for tiny, invisible amounts of hidden blood in stool, which can be an early sign of polyps or colorectal issues.",
            "ta": "FIT (மல இம்யூனோకెமிக்கல் பரிசோதனை) என்பது வீட்டிலிருந்தே மலத்தில் கண்ணுக்குத் தெரியாத ரத்தம் உள்ளதா எனப் பரிசோதிக்கும் எளிய பரிசோதனையாகும்.",
            "te": "FIT (ఫీకల్ ఇమ్యునోకెమికల్ టెస్ట్) అనేది మలంలో కంటికి కనిపించని రక్తపు జాడలను గుర్తించడానికి ఇంట్లోనే చేసే సులభమైన మల పరీక్ష.",
            "hi": "FIT (फीकल इम्यूनोकेमिकल टेस्ट) घर पर किया जाने वाला एक सरल मल परीक्षण है जो मल में छिपे हुए सूक्ष्म खून की जांच करता है।",
        },
    ),
    (
        "fobt_term",
        False,
        re.compile(r"(?:\bg?fobt\b|faecal\s+occult\s+blood|fecal\s+occult\s+blood|எஃப்\.?ஓ\.?பி\.?டி|ఎఫ్\.?ఓ\.?బి\.?టి|एफओबीटी)", re.I),
        {
            "en": "FOBT (Faecal Occult Blood Test) is a stool test that checks for hidden (occult) blood in stool samples. If blood is found, a doctor usually recommends a follow-up colonoscopy.",
            "ta": "FOBT (மல மறைந்த ரத்தப் பரிசோதனை) என்பது மலத்தில் மறைந்திருக்கும் ரத்தத்தைக் கண்டறியும் பரிசோதனையாகும். ரத்தம் கண்டறியப்பட்டால் மருத்துவர் கொலோனோஸ்கோபியைப் பரிந்துரைக்கலாம்.",
            "te": "FOBT (ఫీకల్ అకల్ట్ బ్లడ్ టెస్ట్) అనేది మలంలో దాగి ఉన్న రక్తాన్ని గుర్తించే పరీక్ష. రక్తం కనిపిస్తే తదుపరి కోలనోస్కోపీ చేయమని వైద్యులు సూచిస్తారు.",
            "hi": "FOBT (फीकल ऑकल्ट ब्लड टेस्ट) एक मल जांच है जो मल में छिपे खून की जांच करती है। खून मिलने पर डॉक्टर आगे कोलोनोस्कोपी की सलाह दे सकते हैं।",
        },
    ),
    (
        "stool_test_term",
        True,
        re.compile(r"(?:\bstool\s+tests?\b|\bstool[- ]based\s+tests?\b|மலப்\s*பரிசோதனை|మల\s*పరీక్ష|मल\s*जांच|मल\s*परीक्षण)", re.I),
        {
            "en": "A stool test checks a small stool sample for hidden blood or abnormal DNA markers linked to colorectal polyps or cancer. Examples include FIT, FOBT, and stool DNA tests.",
            "ta": "மலப் பரிசோதனை (Stool test) என்பது மலத்தில் மறைந்த ரத்தம் அல்லது அசாதாரண மரபணு மாற்றங்கள் உள்ளதா எனச் சோதிக்கும் பரிசோதனையாகும் (எ.கா. FIT, FOBT).",
            "te": "మల పరీక్ష (Stool test) అనేది మల నమూనాలో దాగి ఉన్న రక్తం లేదా అసాధారణ DNA మార్పులను తనిఖీ చేసే పరీక్ష (ఉదా. FIT, FOBT).",
            "hi": "मल जांच (Stool test) में मल के छोटे नमूने में छिपे खून या असामान्य डीएनए संकेतों की जांच की जाती है (जैसे FIT और FOBT)।",
        },
    ),
    (
        "sigmoidoscopy",
        False,
        re.compile(r"(?:\bsigmoidoscopy\b|சிக்மாய்டோஸ்கோபி|సిగ్మోయిడోస్కోపీ|सिग्मोइडोस्कोपी)", re.I),
        {
            "en": "Sigmoidoscopy is a procedure similar to colonoscopy, but it examines only the rectum and the lower section (sigmoid colon) of the large intestine rather than the whole colon.",
            "ta": "சிக்மாய்டோஸ்கோபி (Sigmoidoscopy) என்பது முழு பெருங்குடலுக்கும் பதிலாக மலக்குடல் மற்றும் கீழ்ப்பகுதி பெருங்குடலை மட்டும் கேமரா மூலம் பரிசோதிக்கும் முறையாகும்.",
            "te": "సిగ్మోయిడోస్కోపీ (Sigmoidoscopy) అనేది పూర్తి పెద్ద పేగు కాకుండా రెక్టమ్ మరియు పెద్ద పేగు కింది భాగాన్ని మాత్రమే పరిశీలించే పరీక్ష.",
            "hi": "सिग्मोइडोस्कोपी (Sigmoidoscopy) एक ऐसी जांच है जिसमें पूरी बड़ी आंत के बजाय केवल मलाशय और बड़ी आंत के निचले हिस्से को देखा जाता है।",
        },
    ),
    (
        "ct_colonography",
        False,
        re.compile(r"(?:\bct\s+colonography\b|\bvirtual\s+colonoscopy\b|(?:ct|சி\.?டி)\s*கொலோனோகிராபி|(?:ct|సిటి)\s*కోలనోగ్రఫీ|(?:ct|सीटी)\s*कोलोनोग्राफी)", re.I),
        {
            "en": "CT colonography (virtual colonoscopy) uses a low-dose CT scan to create detailed images of the colon and rectum without inserting a long scope. If polyps are seen, a standard colonoscopy is needed to remove them.",
            "ta": "CT கொலோனோகிராபி (CT colonography) என்பது நீண்ட குழாய் இல்லாமல் CT ஸ்கேன் மூலம் பெருங்குடலின் படங்களை எடுக்கும் பரிசோதனையாகும். பாலிப் தெரிந்தால் அகற்ற கொலோனோஸ்கோபி தேவைப்படும்.",
            "te": "CT కోలనోగ్రఫీ (వర్చువల్ కోలనోస్కోపీ) అనేది లోపలికి పొడవైన ట్యూబ్ పంపకుండా CT స్కాన్ ద్వారా పెద్ద పేగు చిత్రాలను తీసే పరీక్ష. పాలిప్స్ కనిపిస్తే కోలనోస్కోపీ ద్వారా తొలగించాలి.",
            "hi": "CT कोलोनोग्राफी (वर्चुअल कोलोनोस्कोपी) में बिना लंबी नली डाले CT स्कैन से बड़ी आंत की तस्वीरें ली जाती हैं। पॉलिप दिखने पर उसे हटाने के लिए सामान्य कोलोनोस्कोपी की जरूरत होती है।",
        },
    ),
    (
        "screening_interval",
        False,
        re.compile(r"(?:\bscreening\s+intervals?\b|பரிசோதனை\s*இடைவெளி|స్క్రీనింగ్\s*వ్యవధి|स्क्रीनिंग\s*अंतराल|जांच\s*का\s*अंतराल)", re.I),
        {
            "en": "Screening interval is the recommended time between routine screening tests—for example, every year for FIT or every 10 years for an average-risk normal colonoscopy, as guided by your doctor.",
            "ta": "பரிசோதனை இடைவெளி (Screening interval) என்பது பரிசோதனைகளுக்கு இடையிலான பரிந்துரைக்கப்பட்ட கால அளவாகும் (எ.கா. FIT ஆண்டுதோறும், சாதாரண கொலோனோஸ்கோபி 10 ஆண்டுகளுக்கு ஒருமுறை).",
            "te": "స్క్రీనింగ్ వ్యవధి (Screening interval) అంటే పరీక్షల మధ్య సూచించే కాలపరిమితి (ఉదా. FIT ప్రతి సంవత్సరం, సాధారణ కోలనోస్కోపీ 10 సంవత్సరాలకు ఒకసారి).",
            "hi": "स्क्रीनिंग अंतराल (Screening interval) दो नियमित जांचों के बीच का अनुशंसित समय है (जैसे FIT हर साल या सामान्य औसत-जोखिम कोलोनोस्कोपी हर 10 साल में, डॉक्टर की सलाह अनुसार)।",
        },
    ),
    (
        "screening_eligibility",
        False,
        re.compile(r"(?:\bscreening\s+eligibilit\w*\b|பரிசோதனை\s*தகுதி|స్క్రీనింగ్\s*అర్హత|स्क्रीनिंग\s*पात्रता|जांच\s*की\s*पात्रता)", re.I),
        {
            "en": "Screening eligibility depends on age, personal health, and family history. Many clinical guidelines start routine colorectal screening around age 45 for average-risk adults, or earlier if high risk.",
            "ta": "பரிசோதனை தகுதி (Screening eligibility) வயது, உடல்நிலை மற்றும் குடும்ப வரலாற்றைப் பொறுத்தது. சராசரி ஆபத்து உள்ளவர்களுக்கு வழக்கமாக 45 வயதிலிருந்து பரிந்துரைக்கப்படுகிறது.",
            "te": "స్క్రీనింగ్ అర్హత (Screening eligibility) వయసు, ఆరోగ్యం మరియు కుటుంబ చరిత్రపై ఆధారపడి ఉంటుంది. సాధారణ ప్రమాదం ఉన్నవారికి సాధారణంగా 45 ఏళ్ల నుండి సూచిస్తారు.",
            "hi": "स्क्रीनिंग पात्रता (Screening eligibility) उम्र, स्वास्थ्य और पारिवारिक इतिहास पर निर्भर करती है। सामान्य जोखिम वाले वयस्कों के लिए अक्सर 45 वर्ष की उम्र से जांच की सलाह दी जाती है।",
        },
    ),
    (
        "up_to_date_screening",
        False,
        re.compile(r"(?:\bup[- ]to[- ]date\s+screening\b|புதுப்பிக்கப்பட்ட\s*பரிசோதனை|అప్\s*టు\s*డేట్\s*స్క్రీనింగ్|अद्यतन\s*स्क्रीनिंग)", re.I),
        {
            "en": "Up-to-date screening means you have completed a recommended colorectal screening test within its required time window (for instance, FIT within the past year or colonoscopy within 10 years).",
            "ta": "புதுப்பிக்கப்பட்ட பரிசோதனை (Up-to-date screening) என்பது பரிந்துரைக்கப்பட்ட கால அளவிற்குள் நீங்கள் கொலொரெக்டல் பரிசோதனையை முடித்திருப்பதைக் குறிக்கிறது.",
            "te": "అప్-టు-డేట్ స్క్రీనింగ్ అంటే సూచించిన కాలపరిమితిలోపు మీరు కొలొరెక్టల్ స్క్రీనింగ్ పరీక్షను పూర్తి చేశారని అర్థం.",
            "hi": "अद्यतन स्क्रीनिंग (Up-to-date screening) का अर्थ है कि आपने निर्धारित समय सीमा के भीतर अपनी अनुशंसित कोलोरेक्टल जांच पूरी कर ली है।",
        },
    ),
    (
        "not_up_to_date_screening",
        False,
        re.compile(r"(?:\bnot\s+up[- ]to[- ]date\s+screening\b|overdue\s+screening|புதுப்பிக்கப்படாத\s*பரிசோதனை|అప్\s*టు\s*డేట్\s*కాని\s*స్క్రీనింగ్|स्क्रीनिंग\s*बकाया)", re.I),
        {
            "en": "Not up-to-date screening means no recommended screening test was completed within the standard interval—or the due date has passed. A clinician can help plan the right next test.",
            "ta": "புதுப்பிக்கப்படாத பரிசோதனை (Not up-to-date screening) என்பது உரிய காலத்திற்குள் பரிசோதனை செய்யப்படவில்லை அல்லது காலாவதியாகிவிட்டது என்பதைக் குறிக்கிறது.",
            "te": "అప్-టు-డేట్ కాని స్క్రీనింగ్ అంటే నిర్ణీత సమయంలోపు స్క్రీనింగ్ పరీక్ష జరగలేదని లేదా గడువు దాటిందని అర్థం.",
            "hi": "अद्यतन न होना (Not up-to-date screening) का मतलब है कि तय समय के भीतर जांच पूरी नहीं हुई है या अगली जांच का समय बीत चुका है।",
        },
    ),
    (
        "followup_examination",
        False,
        re.compile(r"(?:\bfollow[- ]up\s+examinations?\b|\bfollow[- ]up\s+tests?\b|தொடர்\s*பரிசோதனை|తదుపరి\s*పరీక్ష|फॉलो-अप\s*जांच|आगे\s*की\s*जांच)", re.I),
        {
            "en": "A follow-up examination is an additional test—often a colonoscopy—ordered after an abnormal stool test (such as FIT/FOBT) or after polyps are found, to check closely and ensure proper care.",
            "ta": "தொடர் பரிசோதனை (Follow-up examination) என்பது FIT/FOBT போன்ற சோதனையில் மாற்றம் தெரிந்தால் மேற்கொள்ளப்படும் மேலதிகப் பரிசோதனையாகும் (பெரும்பாலும் கொலோனோஸ்கோபி).",
            "te": "తదుపరి పరీక్ష (Follow-up examination) అంటే FIT/FOBT పరీక్షలో తేడా కనిపించిన తర్వాత లేదా పాలిప్స్ గుర్తించిన తర్వాత చేసే తదుపరి పరీక్ష (సాధారణంగా కోలనోస్కోపీ).",
            "hi": "फॉलो-अप जांच (Follow-up examination) वह अतिरिक्त परीक्षण है—अक्सर कोलोनोस्कोपी—जो असामान्य मल जांच (FIT/FOBT) या पॉलिप मिलने के बाद की जाती है।",
        },
    ),
    # --- 3. General Medical Terminology (16 terms) ---
    (
        "blood_pressure",
        True,
        re.compile(r"(?:\bblood\s+pressure\b|\bhypertension\b|இரத்த\s*அழுத்தம்|ரத்த\s*அழுத்தம்|రక్తపోటు|బీపీ|रक्तचाप|ब्लड\s*प्रेशर)", re.I),
        {
            "en": "Blood pressure is the force of blood pushing against artery walls as the heart pumps. Consistently high blood pressure (hypertension) strains blood vessels over time and is checked with a cuff.",
            "ta": "இரத்த அழுத்தம் (Blood pressure) என்பது இதயம் இரத்தத்தை அனுப்பும்போது இரத்தக் குழாய் சுவர்களில் ஏற்படும் அழுத்தமாகும். தொடர்ந்து அதிகமாக இருப்பதை மருத்துவர் கண்காணிப்பார்.",
            "te": "రక్తపోటు (Blood pressure) అంటే గుండె రక్తాన్ని పంపేటప్పుడు రక్తనాళాల గోడలపై పడే ఒత్తిడి. దీనిని బిపి యంత్రంతో కొలుస్తారు.",
            "hi": "रक्तचाप (Blood pressure) वह दबाव है जो हृदय द्वारा रक्त पंप करते समय धमनियों की दीवारों पर पड़ता है। लगातार उच्च रक्तचाप की जांच और देखभाल डॉक्टर द्वारा की जाती है।",
        },
    ),
    (
        "blood_glucose",
        True,
        re.compile(r"(?:\bblood\s+glucose\b|\bblood\s+sugar\b|இரத்த\s*சர்க்கரை|ரத்த\s*சர்க்கரை|రక్తంలో\s*చక్కెర|బ్లడ్\s*షుగర్|ब्लड\s*शुगर|रक्त\s*शर्करा|ग्लूकोज)", re.I),
        {
            "en": "Blood glucose (blood sugar) is the amount of sugar circulating in your blood for body energy. Doctors measure fasting or HbA1c levels to monitor metabolic health.",
            "ta": "இரத்த சர்க்கரை (Blood glucose) என்பது உடலுக்கு ஆற்றல் தரும் இரத்தத்தில் உள்ள சர்க்கரையின் அளவாகும்.",
            "te": "బ్లడ్ గ్లూకోజ్ (రక్తంలో చక్కెర) అంటే శరీరానికి శక్తినిచ్చే రక్తంలోని చక్కెర స్థాయి.",
            "hi": "ब्लड ग्लूकोज (रक्त शर्करा) शरीर को ऊर्जा देने के लिए रक्त में मौजूद शुगर की मात्रा है।",
        },
    ),
    (
        "diabetes",
        True,
        re.compile(r"(?:\bdiabetes\b|சர்க்கரை\s*நோய்|நீரிழிவு|మధుమేహం|డయాబెటిస్|मधुमेह|डायबिटीज|शुगर\s*की\s*बीमारी)", re.I),
        {
            "en": "Diabetes is a chronic condition where blood sugar stays higher than normal because the body does not make enough insulin or cannot use it effectively. A clinician guides diagnosis and long-term care.",
            "ta": "நீரிழிவு நோய் (Diabetes) என்பது இன்சுலின் குறைபாடு அல்லது பயன்பாட்டுக் குறைவால் இரத்த சர்க்கரை அளவு அதிகமாக இருக்கும் நீண்டகால நிலையாகும்.",
            "te": "మధుమేహం (Diabetes) అనేది ఇన్సులిన్ లోపం లేదా సరిగ్గా పనిచేయకపోవడం వల్ల రక్తంలో చక్కెర స్థాయి ఎక్కువగా ఉండే దీర్ఘకాలిక స్థితి.",
            "hi": "मधुमेह (Diabetes) एक दीर्घकालिक स्थिति है जिसमें इंसुलिन की कमी या सही उपयोग न होने के कारण ब्लड शुगर सामान्य से अधिक बनी रहती है।",
        },
    ),
    (
        "infection",
        True,
        re.compile(r"(?:\binfection\b|தொற்று|இன்பெக்ஷன்|ఇన్ఫెక్షన్|సంక్రమణ|संक्रमण|इन्फेक्शन)", re.I),
        {
            "en": "An infection happens when germs—such as bacteria, viruses, or fungi—enter the body and multiply, causing reactions like fever, redness, or coughing. Only a clinician can confirm the cause.",
            "ta": "தொற்று (Infection) என்பது பாக்டீரியா அல்லது வைரஸ் போன்ற கிருமிகள் உடலில் நுழைந்து பெருகி காய்ச்சல், சிவப்பு அல்லது இருமலை ஏற்படுத்தும் நிலையாகும்.",
            "te": "ఇన్ఫెక్షన్ (సంక్రమణ) అంటే బ్యాక్టీరియా లేదా వైరస్ వంటి సూక్ష్మజీవులు శరీరంలోకి ప్రవేశించి జ్వరం, ఎరుపు లేదా దగ్గు వంటి ప్రతిస్పందనలను కలిగించడం.",
            "hi": "संक्रमण (Infection) तब होता है जब बैक्टीरिया या वायरस जैसे रोगाणु शरीर में प्रवेश कर बढ़ते हैं और बुखार, लालिमा या खांसी जैसे लक्षण पैदा करते हैं।",
        },
    ),
    (
        "inflammation",
        False,
        re.compile(r"(?:\binflammation\b|வீக்கம்\s*மற்றும்\s*எரிச்சல்|அழற்சி|వాపు\s*మంట|सूजन\s*और\s*जलन|प्रदाह)", re.I),
        {
            "en": "Inflammation is your immune system's natural response to injury, irritation, or germs, often showing as warmth, redness, swelling, or pain.",
            "ta": "அழற்சி (Inflammation) என்பது காயம், எரிச்சல் அல்லது கிருமிகளுக்கு எதிராக உடலின் நோய் எதிர்ப்பு அமைப்பு காட்டும் இயற்கையான எதிர்வினையாகும்.",
            "te": "వాపు మరియు మంట (Inflammation) అంటే గాయం లేదా ఇన్ఫెక్షన్‌కు వ్యతిరేకంగా శరీరం యొక్క రోగనిరోధक వ్యవస్థ చూపే సహజ ప్రతిస్పందన.",
            "hi": "प्रदाह/सूजन (Inflammation) चोट, जलन या संक्रमण के प्रति शरीर की प्रतिरक्षा प्रणाली की स्वाभाविक प्रतिक्रिया है।",
        },
    ),
    (
        "fever_term",
        True,
        re.compile(r"(?:\bfever\b|காய்ச்சல்|జ్వరం|बुखार)", re.I),
        {
            "en": "Fever is a temporary rise in body temperature (often above 100.4°F / 38°C), usually showing your immune system is fighting an infection or illness.",
            "ta": "காய்ச்சல் (Fever) என்பது உடலின் வெப்பநிலை தற்காலிகமாக உயர்வதாகும்; இது பொதுவாக தொற்றுக்கு எதிராக உடல் போராடுவதைக் காட்டுகிறது.",
            "te": "జ్వరం (Fever) అంటే శరీర ఉష్ణోగ్రత తాత్కాలికంగా పెరగడం; ఇది సాధారణంగా శరీరం ఇన్ఫెక్షన్‌తో పోరాడుతోందని సూచిస్తుంది.",
            "hi": "बुखार (Fever) शरीर के तापमान का अस्थायी रूप से बढ़ना है, जो अक्सर बताता है कि शरीर किसी संक्रमण से लड़ रहा है।",
        },
    ),
    (
        "headache_term",
        True,
        re.compile(r"(?:\bheadache\b|தலைவலி|తలనొప్పి|सिरदर्द)", re.I),
        {
            "en": "A headache is pain or pressure anywhere in the head or neck, commonly linked to tension, dehydration, lack of sleep, sinus congestion, or migraines.",
            "ta": "தலைவலி (Headache) என்பது தலையில் ஏற்படும் வலி அல்லது அழுத்தமாகும்; இது மன அழுத்தம், நீர்ச்சத்து குறைவு அல்லது தூக்கமின்மையால் ஏற்படலாம்.",
            "te": "తలనొప్పి (Headache) అంటే తల లేదా మెడ భాగంలో కలిగే నొప్పి; ఇది ఒత్తిడి, నీటి లోపం లేదా నిద్ర లేమి వల్ల రావచ్చు.",
            "hi": "सिरदर्द (Headache) सिर या गर्दन में होने वाला दर्द या दबाव है, जो तनाव, पानी की कमी या नींद पूरी न होने से हो सकता है।",
        },
    ),
    (
        "dizziness_term",
        True,
        re.compile(r"(?:\bdizziness\b|\bvertigo\b|தலைச்சுற்றல்|తలతిరగడం|चक्कर\s*आना|चक्कर)", re.I),
        {
            "en": "Dizziness describes feeling lightheaded, unsteady, or as if the room is spinning (vertigo). Common triggers include dehydration, standing up quickly, inner-ear issues, or fatigue.",
            "ta": "தலைச்சுற்றல் (Dizziness) என்பது தலை இலேசாக உணர்வது அல்லது சுற்றி சுழல்வது போன்ற உணர்வாகும்; நீர்ச்சத்து குறைவு அல்லது சோர்வால் ஏற்படலாம்.",
            "te": "తలతిరగడం (Dizziness) అంటే తల తేలికగా అనిపించడం లేదా చుట్టూ తిరుగుతున్నట్లు అనిపించడం; నీటి లోపం లేదా అలసట వల్ల కలగవచ్చు.",
            "hi": "चक्कर आना (Dizziness) सिर हल्का लगने, अस्थिरता या आसपास सब घूमता महसूस होने की स्थिति है, जो पानी की कमी या थकान से हो सकती है।",
        },
    ),
    (
        "breathing_difficulty_term",
        True,
        re.compile(r"(?:\bbreathing\s+difficulty\b|\bshortness\s+of\s+breath\b|மூச்சு\s*திணறல்|శ్వాస\s*ఇబ్బంది|सांस\s*लेने\s*में\s*कठिनाई)", re.I),
        {
            "en": "Breathing difficulty (shortness of breath) means feeling unable to catch your breath or needing extra effort to breathe. Sudden or severe breathing trouble needs emergency medical care immediately.",
            "ta": "மூச்சுத் திணறல் (Breathing difficulty) என்பது மூச்சு விட சிரமமாக உணர்வதாகும். திடீர் அல்லது கடுமையான மூச்சுத் திணறலுக்கு உடனடி அவசர உதவி தேவை.",
            "te": "శ్వాస ఇబ్బంది అంటే ఊపిరి తీసుకోవడంలో కష్టంగా అనిపించడం. అకస్మాత్తుగా లేదా తీవ్రంగా ఉంటే వెంటనే అత్యవసర వైద్య సహాయం తీసుకోవాలి.",
            "hi": "सांस लेने में कठिनाई का अर्थ है सांस भरने में दिक्कत या अतिरिक्त प्रयास लगना। अचानक या गंभीर सांस की तकलीफ में तुरंत आपातकालीन सहायता लें।",
        },
    ),
    (
        "digestive_problems_term",
        True,
        re.compile(r"(?:\bdigestive\s+problems?\b|செரிமான\s*பிரச்சனை|జీర్ణ\s*సమస్యలు|पाचन\s*समस्या)", re.I),
        {
            "en": "Digestive problems refer to stomach discomfort, acidity, bloating, nausea, diarrhoea, or constipation—issues affecting how the stomach and intestines process food.",
            "ta": "செரிமானப் பிரச்சனைகள் என்பவை வயிற்று வலி, அமிலத்தன்மை, குமட்டல், வயிற்றுப்போக்கு அல்லது மலச்சிக்கல் போன்ற செரிமான அறிகுறிகளைக் குறிக்கின்றன.",
            "te": "జీర్ణ సమస్యలు అంటే కడుపు నొప్పి, అసిడిటీ, వికారం, విరేచనాలు లేదా మలబద్ధకం వంటి జీర్ణవ్యవస్థ అసౌకర్యాలు.",
            "hi": "पाचन समस्याएं पेट दर्द, एसिडिटी, मतली, दस्त या कब्ज जैसी परेशानियों को दर्शाती हैं।",
        },
    ),
    (
        "fatigue_term",
        True,
        re.compile(r"(?:\bfatigue\b|சோர்வு|అలసట|थकान)", re.I),
        {
            "en": "Fatigue is persistent physical or mental tiredness and low energy that does not fully improve with brief rest. Poor sleep, stress, dehydration, or illness can contribute.",
            "ta": "சோர்வு (Fatigue) என்பது ஓய்வுக்குப் பிறகும் தொடரும் உடல் அல்லது மன களைப்பாகும்.",
            "te": "అలసట (Fatigue) అంటే విశ్రాంతి తర్వాత కూడా తగ్గని శారీరక లేదా మానసిక నీరసం.",
            "hi": "थकान (Fatigue) लगातार महसूस होने वाली शारीरिक या मानसिक कमजोरी और ऊर्जा की कमी है।",
        },
    ),
    (
        "dehydration",
        False,
        re.compile(r"(?:\bdehydration\b|நீர்ச்சத்து\s*குறைவு|నిర్జలీకరణం|డీహైడ్రేషన్|निर्जलीकरण|पानी\s*की\s*कमी)", re.I),
        {
            "en": "Dehydration occurs when your body loses more water and salts than you take in—for example through fever, vomiting, diarrhoea, or heat—leading to thirst, dry mouth, or dizziness.",
            "ta": "நீர்ச்சத்து குறைவு (Dehydration) என்பது உடல் எடுக்கும் நீரை விட அதிக நீர் மற்றும் உப்புகளை இழப்பதால் ஏற்படும் நிலையாகும்.",
            "te": "నిర్జలీకరణం (Dehydration) అంటే శరీరం తీసుకునే నీటి కంటే ఎక్కువ నీరు మరియు లవణాలను కోల్పోవడం.",
            "hi": "निर्जलीकरण (Dehydration) तब होता है जब शरीर में पानी और लवण की कमी हो जाती है, जिससे प्यास, मुंह सूखना या चक्कर आ सकते हैं।",
        },
    ),
    (
        "medication",
        True,
        re.compile(r"(?:\bmedications?\b|\bmedicine\b|மருந்து|மருந்துகள்|మందులు|औषधि|दवा|दवाई)", re.I),
        {
            "en": "Medication refers to medicines used to treat, relieve, or manage a health condition under medical guidance. CareAI cannot prescribe medicines or suggest dosage changes.",
            "ta": "மருந்து (Medication) என்பது மருத்துவரின் ஆலோசனைப்படி நோயைக் குணப்படுத்த அல்லது கட்டுப்படுத்தப் பயன்படும் மருந்துகளாகும். CareAI மருந்துகளைப் பரிந்துரைக்காது.",
            "te": "మందులు (Medication) అంటే వైద్య సలహాతో ఆరోగ్య సమస్యను తగ్గించడానికి లేదా నియంత్రించడానికి వాడే ఔషధాలు. CareAI మందులు సూచించదు.",
            "hi": "दवा (Medication) डॉक्टर के मार्गदर्शन में बीमारी के उपचार या नियंत्रण के लिए ली जाने वाली औषधि है। CareAI दवाएं नहीं लिखता।",
        },
    ),
    (
        "prescription",
        True,
        re.compile(r"(?:\bprescriptions?\b|மருந்துச்\s*சீட்டு|మందుల\s*చీటీ|ప్రిస్క్రిప్షన్|प्रिस्क्रिप्शन|डॉक्टर\s*का\s*पर्चा)", re.I),
        {
            "en": "A prescription is an official written or digital order from a licensed clinician authorizing specific medicines and dosages for a patient.",
            "ta": "மருந்துச் சீட்டு (Prescription) என்பது உரிமம் பெற்ற மருத்துவர் நோயாளிக்குத் தேவையான மருந்துகளையும் அளவையும் குறிப்பிட்டு வழங்கும் அதிகாரப்பூர்வ ஆணையாகும்.",
            "te": "ప్రిస్క్రిప్షన్ (మందుల చీటీ) అంటే అర్హత కలిగిన వైద్యులు రోగికి అవసరమైన మందులు మరియు మోతాదులను సూచిస్తూ ఇచ్చే అధికారిక ఆదేశం.",
            "hi": "प्रिस्क्रिप्शन (डॉक्टर का पर्चा) एक पंजीकृत चिकित्सक द्वारा रोगी के लिए लिखी गई दवाओं और खुराक का आधिकारिक निर्देश है।",
        },
    ),
    (
        "doctor_consultation",
        False,
        re.compile(r"(?:\bdoctor\s+consultation\b|மருத்துவர்\s*ஆலோசனை|వైద్య\s*సంప్రదింపు|डॉक्टर\s*परामर्श|चिकित्सक\s*परामर्श)", re.I),
        {
            "en": "A doctor consultation is a clinical visit—in person or by telehealth—where a licensed clinician reviews your symptoms, medical history, and examination to give personal advice.",
            "ta": "மருத்துவர் ஆலோசனை (Doctor consultation) என்பது மருத்துவர் உங்கள் அறிகுறிகளையும் மருத்துவ வரலாற்றையும் ஆய்வு செய்து தனிப்பட்ட ஆலோசனை வழங்கும் சந்திப்பாகும்.",
            "te": "వైద్య సంప్రదింపు (Doctor consultation) అంటే వైద్యులు మీ లక్షణాలు మరియు ఆరోగ్య చరిత్రను పరిశీలించి వ్యక్తిగత సలహా ఇచ్చే ప్రక్రియ.",
            "hi": "डॉक्टर परामर्श (Doctor consultation) वह चिकित्सकीय भेंट है जिसमें डॉक्टर आपके लक्षणों और इतिहास को समझकर व्यक्तिगत सलाह देते हैं।",
        },
    ),
    (
        "emergency_medical_attention",
        False,
        re.compile(r"(?:\bemergency\s+medical\s+attention\b|\bemergency\s+care\b|அவசர\s*மருத்துவ\s*உதவி|అత్యవసర\s*వైద్య\s*సహాయం|आपातकालीन\s*चिकित्सा\s*सहायता)", re.I),
        {
            "en": "Emergency medical attention means immediate care from an ambulance or emergency department for life-threatening warning signs such as severe chest pain, breathing trouble, or unconsciousness.",
            "ta": "அவசர மருத்துவ உதவி என்பது கடுமையான நெஞ்சு வலி, மூச்சுத் திணறல் அல்லது மயக்கம் போன்ற ஆபத்தான அறிகுறிகளுக்கு உடனடியாகப் பெறப்படும் அவசர சிகிச்சையாகும்.",
            "te": "అత్యవసర వైద్య సహాయం అంటే తీవ్రమైన ఛాతీ నొప్పి, శ్వాస ఇబ్బంది లేదా స్పృహ కోల్పోవడం వంటి ప్రమాదకర లక్షణాలకు వెంటనే తీసుకునే అత్యవసర చికిత్స.",
            "hi": "आपातकालीन चिकित्सा सहायता का अर्थ है गंभीर सीने में दर्द, सांस की तकलीफ या बेहोशी जैसे जानलेवा संकेतों में तुरंत एंबुलेंस या आपातकालीन विभाग से मदद लेना।",
        },
    ),
)


def resolve_medical_terminology_response(
    text: str,
    lang: str,
    provider_configured: bool,
) -> dict[str, Any] | None:
    """
    Match medical terminology queries in English, Tamil, Telugu, or Hindi and return
    an understandable educational explanation in the requested language.
    """
    safe_lang = lang if lang in ("en", "ta", "te", "hi") else "en"
    has_cue = bool(_DEFINITION_CUE_RE.search(text))

    for term_key, needs_cue, pat, translations in MEDICAL_TERMINOLOGY_ENTRIES:
        if pat.search(text):
            if needs_cue and not has_cue:
                continue
            return {
                "status": "ok",
                "language": safe_lang,
                "safety_category": "educational_awareness",
                "source_mode": "curated_educational_library",
                "response_key": f"careai.term_{term_key}",
                "response_text": translations[safe_lang],
                "disclaimer_key": "careai.chat_disclaimer",
                "provider_configured": provider_configured,
                "persisted": False,
            }
    return None
