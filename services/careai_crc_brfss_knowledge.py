"""
Curated 4-language Colorectal Cancer (CRC) Awareness and BRFSS 2024 Context-Aware
Follow-Up Knowledge Base for CareAI.

Rules:
  - Educational awareness only; never diagnoses, prescribes, or predicts individual cancer risk.
  - Preserves BRFSS scientific boundaries: uncalibrated Class 1 output, 0.50 model decision
    cutoff (not clinically validated), not a probability/percentage, not a diagnosis or
    screening-history confirmation, cross-sectional survey patterns (not causation), and
    no invented feature contributions.
"""
from __future__ import annotations

import re
from typing import Any

# Ordered from most specific to broadest
_CRC_TOPIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "colon_vs_rectal",
        re.compile(
            r"(?:\b(?:difference\s+between\s+colon.*rectal|colon\s+(?:cancer\s+)?vs\.?\s*rectal|rectal\s+vs\.?\s*colon)\b"
            r"|பெருங்குடல்.*மலக்குடல்.*(?:வேறுபாடு|வித்தியாசம்)|కోలన్.*రెక్టల్.*తేడా|कोलन.*रेक्टल.*अंतर)",
            re.I,
        ),
    ),
    (
        "fit_stool_test",
        re.compile(
            r"(?:\b(?:fit\s+test|fecal\s+immunochemical|stool\s+test|fobt|stool[- ]based\s+test|fit\s+or\s+stool)\b"
            r"|மலப்\s*பரிசோதனை.*(?:என்றால்|என்ன)|మల\s*పరీక్ష.*(?:అంటే|ఏమిటి)|मल\s*जांच.*(?:क्या|कैसे)|एफआईटी.*टेस्ट)",
            re.I,
        ),
    ),
    (
        "colonoscopy",
        re.compile(r"(?:\b(?:colonoscopy|sigmoidoscopy)\b|கொலோனோஸ்கோபி|కోలనోస్కోపీ|कोलोनोस्कोपी)", re.I),
    ),
    (
        "crc_screening_methods",
        re.compile(
            r"(?:\b(?:screening\s+methods?|screening\s+options?|types\s+of\s+screening|which\s+screening\s+tests?|what\s+tests?\s+(?:are\s+)?available)\b"
            r"|பரிசோதனை\s*முறைகள்|பரிசோதனை\s*வகைகள்|స్క్రీనింగ్\s*పద్ధతులు|స్క్రీనింగ్\s*రకాలు|स्क्रीनिंग\s*(?:के\s*)?(?:तरीके|विकल्प|प्रकार))",
            re.I,
        ),
    ),
    (
        "why_screening",
        re.compile(
            r"(?:\b(?:why\s+is\s+screening\s+(?:important|recommended)|why\s+(?:get|do)\s+screened|benefits?\s+of\s+screening)\b"
            r"|பரிசோதனை\s*ஏன்\s*முக்கியம்|స్క్రీనింగ్\s*ఎందుకు\s*ముఖ్యం|स्क्रीनिंग\s*क्यों\s*(?:जरूरी|महत्वपूर्ण))",
            re.I,
        ),
    ),
    (
        "crc_screening_overview",
        re.compile(
            r"(?:\b(?:what\s+is\s+(?:colorectal\s+cancer\s+)?screening|colorectal\s+(?:cancer\s+)?screening|crc\s+screening)\b"
            r"|பெருங்குடல்.*பரிசோதனை\s*(?:என்றால்|பற்றி)|కొలొరెక్టల్.*స్క్రీనింగ్|कोलोरेक्टल.*स्क्रीनिंग)",
            re.I,
        ),
    ),
    (
        "crc_symptoms",
        re.compile(
            r"(?:\b(?:(?:common\s+)?symptoms?\s+(?:and\s+)?warning\s+signs?|warning\s+signs?\s+of\s+(?:colorectal|colon|rectal)|symptoms?\s+of\s+(?:colorectal|colon|rectal))\b"
            r"|(?:பெருங்குடல்|மலக்குடல்).*அறிகுறிகள்|(?:కొలొరెక్టల్|పేగు).*లక్షణాలు|(?:कोलोरेक्टल|बड़ी\s*आंत).*लक्षण)",
            re.I,
        ),
    ),
    (
        "crc_risk_factors",
        re.compile(
            r"(?:\b(?:risk\s+factors?\s*(?:for\s+(?:colorectal|colon|rectal|crc))?|what\s+(?:increases|raises)\s+(?:colorectal|colon)\s+risk)\b"
            r"|(?:பெருங்குடல்|புற்றுநோய்).*ஆபத்து\s*காரணிகள்|(?:కొలొరెక్టల్|క్యాన్సర్).*ప్రమాద\s*కారకాలు|(?:कोलोरेक्टल|कैंसर).*जोखिम\s*कारक)",
            re.I,
        ),
    ),
    (
        "crc_risk_reduction",
        re.compile(
            r"(?:\b(?:reduce\s+(?:colorectal\s+)?cancer\s+risk|(?:colorectal\s+)?cancer\s+risk\s+be\s+reduced|prevent\s+(?:colorectal|colon)\s+cancer|lower\s+(?:colorectal\s+)?risk)\b"
            r"|(?:புற்றுநோய்|பெருங்குடல்).*அபாயத்தை.*குறைக்க|(?:క్యాన్సర్|కొలొరెక్టల్).*ప్రమాదాన్ని.*తగ్గించ|कोलोरेक्टल.*जोखिम.*कम)",
            re.I,
        ),
    ),
    (
        "crc_lifestyle",
        re.compile(
            r"(?:\b(?:lifestyle\s+habits?\s+(?:that\s+)?support\s+(?:colorectal|colon|bowel)\s+health|colorectal\s+health|habits?\s+for\s+(?:colorectal|colon)\s+health)\b"
            r"|பெருங்குடல்\s*ஆரோக்கிய.*வாழ்க்கை|పేగు\s*ఆరోగ్య.*జీవనశైలి|आंत.*स्वास्थ्य.*जीवनशैली)",
            re.I,
        ),
    ),
    (
        "doctor_discussion",
        re.compile(
            r"(?:\b(?:what\s+should\s+i\s+discuss\s+with\s+my\s+doctor|questions?\s+(?:to\s+ask|for)\s+(?:my\s+)?doctor|talk\s+to\s+(?:my\s+)?doctor)\b"
            r"|மருத்துவரிடம்.*(?:பேச|கேட்க)|వైద్యుడితో.*(?:చర్చించ|అడగాల్సిన)|डॉक्टर\s*से.*(?:चर्चा|पूछ))",
            re.I,
        ),
    ),
    (
        "what_is_crc",
        re.compile(
            r"(?:\b(?:what\s+is\s+colorectal\s+cancer|explain\s+colorectal\s+cancer|about\s+colorectal\s+cancer|colorectal\s+cancer)\b"
            r"|பெருங்குடல்\s*(?:மற்றும்\s*மலக்குடல்\s*)?புற்றுநோய்|కొలొరెక్టల్\s*క్యాన్సర్|कोलोरेक्टल\s*कैंसर)",
            re.I,
        ),
    ),
)

_BRFSS_FOLLOWUP_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "brfss_cancer_question",
        re.compile(
            r"(?:\b(?:does\s+this\s+mean\s+i\s+have\s+(?:colorectal\s+)?cancer|do\s+i\s+have\s+(?:colorectal\s+)?cancer|mean\s+i\s+have\s+cancer|have\s+cancer)\b"
            r"|எனக்கு\s*புற்றுநோய்\s*உள்ளதா|నాకు\s*క్యాన్సర్\s*ఉందా|क्या\s*मुझे\s*कैंसर\s*है)",
            re.I,
        ),
    ),
    (
        "brfss_screening_confirmation",
        re.compile(
            r"(?:\b(?:confirm\s+(?:that\s+)?i\s+am\s+up\s+to\s+date|confirm\s+my\s+screening|am\s+i\s+up\s+to\s+date|actually\s+screened)\b"
            r"|பரிசோதனை\s*புதுப்பிக்கப்பட்டதா|స్క్రీనింగ్\s*అప్\s*టు\s*డేట్|स्क्रीनिंग\s*अद्यतन\s*है|पुष्टि\s*करता\s*है)",
            re.I,
        ),
    ),
    (
        "brfss_threshold",
        re.compile(
            r"(?:\b(?:why\s+is\s+(?:the\s+)?threshold|threshold\s+0\.50|0\.50\s+cutoff|why\s+0\.50)\b"
            r"|0\.50\s*(?:வரம்பு|పరిమితి|थ्रेशोल्ड|सीमा))",
            re.I,
        ),
    ),
    (
        "brfss_score_meaning",
        re.compile(
            r"(?:\b(?:what\s+does\s+(?:my|this)\s+score\s+mean|explain\s+(?:my|this)\s+score|why\s+did\s+i\s+get\s+this\s+result|what\s+does\s+this\s+result\s+mean)\b"
            r"|(?:மதிப்பெண்|ஸ்கோர்|முடிவு)\s*(?:என்ன|விளக்க)|(?:స్కోర్|ఫలితం)\s*(?:అర్థం|వివరించ)|(?:स्कोर|परिणाम)\s*(?:का\s*)?(?:क्या|मतलब|समझाएं))",
            re.I,
        ),
    ),
)

_CRC_ANSWERS: dict[str, dict[str, str]] = {
    "what_is_crc": {
        "en": (
            "Colorectal cancer is a cancer that begins in the colon (large intestine) or the rectum, which form the lower part of the digestive tract. "
            "Most colorectal cancers start slowly as small, non-cancerous growths called polyps on the inner lining of the colon or rectum. "
            "Finding and removing polyps early through screening can help prevent cancer from developing. Ask a clinician about screening options suited to your age and history."
        ),
        "ta": (
            "குடல் மற்றும் மலக்குடல் புற்றுநோய் (Colorectal Cancer) என்பது பெருங்குடல் அல்லது மலக்குடலின் உள் சுவரில் தொடங்கும் புற்றுநோயாகும். "
            "பெரும்பாலும் இது பாலிப்ஸ் (polyps) எனப்படும் சிறிய கட்டிகளாக மெதுவாகத் தொடங்குகிறது. ஆரம்ப காலப் பரிசோதனை மூலம் பாலிப்களைக் கண்டறிந்து அகற்றுவது உதவலாம்."
        ),
        "te": (
            "కొలొరెక్టల్ క్యాన్సర్ అనేది పెద్దప్రేగు (కోలన్) లేదా మలద్వారం (రెక్టమ్) లోపలి పొరలో మొదలయ్యే క్యాన్సర్. "
            "చాలావరకు ఇవి పాలిప్స్ అనే చిన్న పెరుగుదలలుగా నెమ్మదిగా ప్రారంభమవుతాయి. స్క్రీనింగ్ ద్వారా పాలిప్స్‌ను ముందే గుర్తించి తొలగించడం క్యాన్సర్ నివారణకు సహాయపడుతుంది."
        ),
        "hi": (
            "कोलोरेक्टल कैंसर बड़ी आंत (कोलन) या मलाशय (रेक्टम) की अंदरूनी परत से शुरू होने वाला कैंसर है। "
            "अधिकांश मामले पॉलिप्स नामक छोटी, गैर-कैंसरकारी गांठों से धीरे-धीरे शुरू होते हैं। समय पर स्क्रीनिंग से पॉलिप्स की पहचान और उन्हें हटाना संभव होता है।"
        ),
    },
    "colon_vs_rectal": {
        "en": (
            "Colon cancer and rectal cancer are closely related and are often grouped together as colorectal cancer, but they begin in different parts of the large intestine: "
            "colon cancer starts in the main upper section (the colon), while rectal cancer starts in the final several inches leading to the anus (the rectum). "
            "Because of their anatomical differences, doctors often tailor screening follow-up and treatment approaches accordingly."
        ),
        "ta": (
            "பெருங்குடல் புற்றுநோய் (colon cancer) பெருங்குடலின் மேல் பகுதியில் தொடங்குகிறது; மலக்குடல் புற்றுநோய் (rectal cancer) குடலின் இறுதிப் பகுதியான மலக்குடலில் தொடங்குகிறது. "
            "இரண்டும் ஒன்றாக கொலொரெக்டல் புற்றுநோய் என அழைக்கப்படுகின்றன."
        ),
        "te": (
            "కోలన్ క్యాన్సర్ పెద్దప్రేగు యొక్క ప్రధాన భాగంలో ప్రారంభమవుతుంది, అయితే రెక్టల్ క్యాన్సర్ పెద్దప్రేగు యొక్క చివరి భాగమైన మలద్వారం (రెక్టమ్) లో ప్రారంభమవుతుంది. "
            "ఈ రెండింటినీ కలిపి కొలొరెక్టల్ క్యాన్సర్ అంటారు."
        ),
        "hi": (
            "कोलन कैंसर बड़ी आंत के मुख्य हिस्से में शुरू होता है, जबकि रेक्टल कैंसर बड़ी आंत के अंतिम हिस्से यानी मलाशय में शुरू होता है। "
            "दोनों को मिलाकर कोलोरेक्टल कैंसर कहा जाता है।"
        ),
    },
    "crc_symptoms": {
        "en": (
            "Early colorectal cancer often causes no symptoms, which is why routine screening is important. Possible warning signs that warrant prompt medical evaluation include: "
            "blood in the stool or rectal bleeding, persistent changes in bowel habits (diarrhea, constipation, or narrower stools), ongoing abdominal pain or cramping, "
            "unexplained weight loss, and persistent fatigue or weakness. Having these symptoms does not mean someone definitely has cancer, but they should be checked by a doctor."
        ),
        "ta": (
            "ஆரம்ப நிலையில் அறிகுறிகள் இல்லாமலும் இருக்கலாம். மலத்தில் இரத்தம், தொடர் மலம் கழிக்கும் மாற்றங்கள், தொடர் வயிற்று வலி, காரணமில்லாத எடைக் குறைவு மற்றும் சோர்வு ஆகியவை மருத்துவ மதிப்பீடு தேவைப்படும் அறிகுறிகள் ஆகும்."
        ),
        "te": (
            "ప్రారంభ దశలో లక్షణాలు కనిపించకపోవచ్చు. మలంలో రక్తం, మలవిసర్జన అలవాట్లలో నిరంతర మార్పులు, కడుపు నొప్పి, కారణం లేకుండా బరువు తగ్గడం మరియు అలసట ఉంటే వైద్యుడిని సంప్రదించాలి."
        ),
        "hi": (
            "शुरुआती अवस्था में लक्षण न दिखना आम है। मल में खून आना, मल त्याग की आदतों में लगातार बदलाव, लगातार पेट दर्द, बिना कारण वजन कम होना और थकान ऐसे संकेत हैं जिनकी डॉक्टर से जांच करानी चाहिए।"
        ),
    },
    "crc_risk_factors": {
        "en": (
            "Factors associated with higher colorectal cancer risk include advancing age (especially 45 and older), a personal or family history of colorectal polyps or cancer, "
            "inflammatory bowel disease, inherited syndromes (such as Lynch syndrome), low-fiber or high-processed-meat diets, physical inactivity, obesity, smoking, and heavy alcohol use. "
            "Having risk factors does not mean a person will develop cancer, and people without known risk factors can still benefit from screening."
        ),
        "ta": (
            "வயது (45+), குடும்ப வரலாறு அல்லது பாலிப்ஸ் வரலாறு, குடல் அழற்சி நோய், குறைந்த நார்ச்சத்து உணவு, உடல் உழைப்பின்மை, புகைபிடித்தல் மற்றும் மது அருந்துதல் ஆகியவை ஆபத்துக் காரணிகளுடன் தொடர்புடையவை."
        ),
        "te": (
            "వయసు పెరగడం (45+), కుటుంబ చరిత్ర లేదా పాలిప్స్ చరిత్ర, తక్కువ ఫైబర్ ఆహారం, శారీరక శ్రమ లేకపోవడం, ధూమపానం మరియు అధిక మద్యపానం వంటివి కొలొరెక్టల్ క్యాన్సర్ ప్రమాద కారకాలలో ఉన్నాయి."
        ),
        "hi": (
            "बढ़ती उम्र (45+), कोलोरेक्टल कैंसर या पॉलिप्स का पारिवारिक इतिहास, कम फाइबर वाला आहार, शारीरिक निष्क्रियता, मोटापा, धूम्रपान और अत्यधिक शराब का सेवन प्रमुख जोखिम कारकों में शामिल हैं।"
        ),
    },
    "crc_lifestyle": {
        "en": (
            "Everyday habits that support colorectal health include eating plenty of fiber-rich foods (vegetables, fruits, whole grains, beans), limiting red and processed meats, "
            "staying physically active, maintaining a healthy weight, avoiding tobacco, limiting alcohol, and drinking adequate water. "
            "These habits support overall digestive health and lower statistical risk over time, though they do not guarantee prevention or replace screening."
        ),
        "ta": (
            "நார்ச்சத்து நிறைந்த காய்கறிகள், பழங்கள் மற்றும் முழு தானியங்கள், பதப்படுத்தப்பட்ட இறைச்சியைக் குறைத்தல், வழக்கமான உடற்பயிற்சி, புகையிலையைத் தவிர்த்தல் மற்றும் போதிய தண்ணீர் குடித்தல் குடல் ஆரோக்கியத்தை ஆதரிக்கின்றன."
        ),
        "te": (
            "ఫైబర్ అధికంగా ఉండే కూరగాయలు, పండ్లు, తృణధాన్యాలు తీసుకోవడం, ప్రాసెస్ చేసిన మాంసాన్ని తగ్గించడం, క్రమం తప్పకుండా వ్యాయామం చేయడం మరియు పొగతాగడం మానేయడం ప్రేగు ఆరోగ్యానికి తోడ్పడతాయి."
        ),
        "hi": (
            "फाइबर युक्त सब्जियां, फल, साबुत अनाज खाना, प्रोसेस्ड मीट कम करना, नियमित व्यायाम करना, तंबाकू से बचना और पर्याप्त पानी पीना आंतों के स्वास्थ्य का समर्थन करते हैं।"
        ),
    },
    "crc_risk_reduction": {
        "en": (
            "The most effective way to reduce colorectal cancer risk is getting screened on schedule so precancerous polyps can be found and removed early. "
            "Alongside screening, healthy habits—eating high-fiber plant foods, limiting processed and red meat, regular physical activity, avoiding smoking, and moderating alcohol—help support lower risk. "
            "No single habit can guarantee prevention or determine an individual's outcome."
        ),
        "ta": (
            "சரியான நேரத்தில் பரிசோதனை (screening) செய்து பாலிப்களை ஆரம்பத்திலேயே கண்டறிவது மிக முக்கியம். அதோடு நார்ச்சத்து உணவு, உடற்பயிற்சி மற்றும் புகையிலையைத் தவிர்ப்பது ஆபத்தைக் குறைக்க உதவும்."
        ),
        "te": (
            "సమయానికి స్క్రీనింగ్ చేయించుకోవడం ద్వారా పాలిప్స్‌ను ముందే గుర్తించి తొలగించడం అత్యంత ప్రభావవంతమైన మార్గం. దీనితో పాటు ఆరోగ్యకరమైన ఆహారం మరియు వ్యాయామం సహాయపడతాయి."
        ),
        "hi": (
            "समय पर स्क्रीनिंग कराना सबसे प्रभावी तरीका है क्योंकि इससे पॉलिप्स को कैंसर बनने से पहले ही पहचाना और हटाया जा सकता है। साथ ही स्वस्थ आहार, व्यायाम और तंबाकू से बचाव मददगार होते हैं।"
        ),
    },
    "crc_screening_overview": {
        "en": (
            "Colorectal cancer screening checks for precancerous polyps or early cancer in people who have no symptoms. "
            "Because polyps and early cancers rarely cause pain or obvious signs, routine screening helps catch changes when they are easiest to treat or prevent. "
            "Guidelines commonly recommend starting routine screening around age 45 for average-risk adults, or earlier if you have a family history—confirm your personal schedule with a clinician."
        ),
        "ta": (
            "அறிகுறிகள் இல்லாதவர்களில் பாலிப்கள் அல்லது ஆரம்ப நிலை மாற்றங்களைக் கண்டறிய கொலொரெக்டல் பரிசோதனை செய்யப்படுகிறது. சாதாரண ஆபத்து உள்ளவர்களுக்கு 45 வயதில் பரிசோதனை தொடங்கப் பரிந்துரைக்கப்படுகிறது; மருத்துவரிடம் உறுதிப்படுத்தவும்."
        ),
        "te": (
            "లక్షణాలు లేని వ్యక్తులలో పాలిప్స్ లేదా ప్రారంభ దశ మార్పులను గుర్తించడానికి కొలొరెక్టల్ స్క్రీనింగ్ చేస్తారు. సాధారణంగా 45 ఏళ్ల నుండి స్క్రీనింగ్ గురించి వైద్యుడిని అడిగి తెలుసుకోవచ్చు."
        ),
        "hi": (
            "कोलोरेक्टल कैंसर स्क्रीनिंग बिना लक्षण वाले लोगों में पॉलिप्स या शुरुआती बदलावों की जांच करती है। सामान्य जोखिम वाले वयस्कों के लिए अक्सर 45 वर्ष की आयु से इसकी सलाह दी जाती है—अपने डॉक्टर से पुष्टि करें।"
        ),
    },
    "crc_screening_methods": {
        "en": (
            "Common colorectal cancer screening options include: (1) Stool-based tests such as FIT (Fecal Immunochemical Test, usually yearly) or stool DNA tests, which check for hidden blood or DNA markers at home; "
            "and (2) Visual exams such as colonoscopy (typically every 10 years if normal for average risk), which lets a doctor view the colon lining and remove polyps directly. "
            "If a stool test is positive, a follow-up colonoscopy is needed. A clinician can help choose the right test for you."
        ),
        "ta": (
            "முக்கிய பரிசோதனை முறைகள்: (1) மலப் பரிசோதனைகள் (FIT போன்றவை - வீட்டிலிருந்தே மறைந்திருக்கும் இரத்தத்தைச் சோதிக்கலாம்), மற்றும் (2) கொலனோஸ்கோபி (Colonoscopy - மருத்துவர் குடலின் உட்பகுதியைப் பார்த்து பாலிப்களை அகற்ற முடியும்). மருத்துவரிடம் உங்களுக்கு ஏற்ற முறையைக் கேளுங்கள்."
        ),
        "te": (
            "ప్రధాన స్క్రీనింగ్ పద్ధతులు: (1) మల పరీక్షలు (FIT వంటివి — ఇంట్లోనే రక్తపు ఆనవాళ్లను తనిఖీ చేస్తాయి), మరియు (2) కొలనోస్కోపీ (వైద్యుడు ప్రేగు లోపలి పొరను చూసి పాలిప్స్‌ను తొలగించగలరు). మీకు ఏ పరీక్ష సరైనదో వైద్యుడితో చర్చించండి."
        ),
        "hi": (
            "प्रमुख स्क्रीनिंग विकल्पों में शामिल हैं: (1) स्टूल टेस्ट जैसे FIT (फिकल इम्यूनोकेमिकल टेस्ट), जो घर पर मल में छिपे खून की जांच करता है; और (2) कोलोनोस्कोपी, जिसमें डॉक्टर बड़ी आंत की अंदरूनी परत देख सकते हैं और पॉलिप्स हटा सकते हैं। अपने डॉक्टर से उपयुक्त विकल्प पर चर्चा करें।"
        ),
    },
    "colonoscopy": {
        "en": (
            "A colonoscopy is a visual screening and diagnostic exam in which a doctor uses a thin, flexible lighted tube with a camera to examine the inside of the entire colon and rectum. "
            "Before the procedure, bowel preparation is required to clear the colon. During a colonoscopy, doctors can find and remove precancerous polyps right away. "
            "Ask your healthcare provider what preparation and sedation options apply to you."
        ),
        "ta": (
            "கொலனோஸ்கோபி என்பது மெல்லிய நெகிழ்வான கேமரா குழாய் மூலம் முழு பெருங்குடல் மற்றும் மலக்குடலின் உட்பகுதியை மருத்துவர் பரிசோதிக்கும் முறையாகும். இதன் போது பாலிப்களைக் கண்டறிந்து உடனே அகற்ற முடியும்."
        ),
        "te": (
            "కొలనోస్కోపీ అనేది సన్నని కెమెరా ట్యూబ్ సహాయంతో వైద్యుడు పెద్దప్రేగు మరియు మలద్వారం లోపలి భాగాన్ని పరిశీలించే పరీక్ష. ఈ పరీక్షలో పాలిప్స్‌ను గుర్తించి వెంటనే తొలగించవచ్చు."
        ),
        "hi": (
            "कोलोनोस्कोपी एक जांच है जिसमें डॉक्टर कैमरे वाली पतली, लचीली ट्यूब की मदद से पूरी बड़ी आंत और मलाशय की अंदरूनी परत देखते हैं। इस दौरान पॉलिप्स पाए जाने पर उन्हें तुरंत हटाया भी जा सकता है।"
        ),
    },
    "fit_stool_test": {
        "en": (
            "A FIT (Fecal Immunochemical Test) is a simple, non-invasive at-home stool test that checks for tiny amounts of hidden human blood in a stool sample, which can come from polyps or colorectal cancer. "
            "It does not require dietary restrictions or bowel prep and is usually done once a year. An abnormal FIT result does not confirm cancer, but it requires a follow-up colonoscopy to check the cause."
        ),
        "ta": (
            "FIT (Fecal Immunochemical Test) என்பது வீட்டிலிருந்தே செய்யக்கூடிய எளிய மலப் பரிசோதனையாகும்; இது மலத்தில் உள்ள நுண்ணிய இரத்தத்தைக் கண்டறிகிறது. இதில் மாற்றம் தெரிந்தால் காரணத்தை அறிய கொலனோஸ்கோபி பரிசோதனை தேவைப்படும்."
        ),
        "te": (
            "FIT (Fecal Immunochemical Test) అనేది ఇంట్లోనే చేయగలిగే సులభమైన మల పరీక్ష. ఇది మలంలో కనిపించని రక్తాన్ని గుర్తిస్తుంది. ఫలితం అసాధారణంగా వస్తే కారణం తెలుసుకోవడానికి కొలనోస్కోపీ అవసరం అవుతుంది."
        ),
        "hi": (
            "FIT (फिकल इम्यूनोकेमिकल टेस्ट) घर पर किया जाने वाला एक सरल स्टूल टेस्ट है जो मल में छिपे हुए सूक्ष्म रक्त की जांच करता है। असामान्य FIT परिणाम का मतलब कैंसर की पुष्टि नहीं है, लेकिन इसके कारण की जांच के लिए कोलोनोस्कोपी की जरूरत होती है।"
        ),
    },
    "why_screening": {
        "en": (
            "Colorectal cancer screening is recommended because it can find precancerous polyps before they turn into cancer and can detect cancer at an early stage when treatment is often more effective. "
            "Because early colorectal changes usually do not cause symptoms, waiting for symptoms can delay detection."
        ),
        "ta": (
            "கொலொரெக்டல் பரிசோதனை பாலிப்களைப் புற்றுநோயாக மாறும் முன்பே கண்டறியவும், ஆரம்ப நிலையிலேயே சிகிச்சையை எளிதாக்கவும் உதவுகிறது—குறிப்பாக அறிகுறிகள் இல்லாதபோதே கண்டறிய இது அவசியம்."
        ),
        "te": (
            "కొలొరెక్టల్ స్క్రీనింగ్ పాలిప్స్ క్యాన్సర్‌గా మారకముందే గుర్తించడానికి మరియు ప్రారంభ దశలోనే చికిత్స సులభమయ్యేలా చేయడానికి సిఫార్సు చేయబడుతుంది."
        ),
        "hi": (
            "कोलोरेक्टल स्क्रीनिंग की सलाह इसलिए दी जाती है क्योंकि यह पॉलिप्स को कैंसर बनने से पहले ही पकड़ सकती है और शुरुआती चरण में बीमारी का पता लगाने में मदद करती है, जब उपचार अधिक प्रभावी होता है।"
        ),
    },
    "doctor_discussion": {
        "en": (
            "Assistant-generated discussion suggestions (not a clinical assessment): "
            "1) Ask whether you are currently due for colorectal screening based on your age, personal history, and family history. "
            "2) Ask which screening option (such as a yearly FIT stool test or colonoscopy) fits you best. "
            "3) Share any digestive changes, bleeding, unexplained weight loss, or family history of polyps/cancer. "
            "4) Confirm when your next screening or follow-up check should be scheduled."
        ),
        "ta": (
            "மருத்துவரிடம் கேட்க வேண்டிய ஆலோசனைக் கேள்விகள்: (1) என் வயது மற்றும் குடும்ப வரலாற்றின் அடிப்படையில் இப்போது குடல் பரிசோதனை தேவையா? "
            "(2) FIT மலப் பரிசோதனை அல்லது கொலனோஸ்கோபி எது எனக்குப் பொருத்தமானது? (3) அடுத்த பரிசோதனை எப்போது செய்ய வேண்டும்?"
        ),
        "te": (
            "వైద్యుడితో చర్చించాల్సిన విషయాలు: (1) నా వయసు మరియు కుటుంబ చరిత్ర ప్రకారం ఇప్పుడు కొలొరెక్టల్ స్క్రీనింగ్ అవసరమా? "
            "(2) FIT మల పరీక్ష లేదా కొలనోస్కోపీలలో ఏది నాకు సరిపోతుంది? (3) తదుపరి స్క్రీనింగ్ ఎప్పుడు చేయించుకోవాలి?"
        ),
        "hi": (
            "डॉक्टर से चर्चा के लिए सुझाव: (1) क्या मेरी उम्र और पारिवारिक इतिहास के आधार पर अभी कोलोरेक्टल स्क्रीनिंग का समय हो गया है? "
            "(2) मेरे लिए FIT स्टूल टेस्ट या कोलोनोस्कोपी में कौन-सा विकल्प उपयुक्त है? (3) मेरी अगली जांच कब होनी चाहिए?"
        ),
    },
}

_BRFSS_PATTERN_SHORT = {
    "en": {"up_to_date": "up-to-date screening pattern", "not_up_to_date": "not-up-to-date screening pattern"},
    "ta": {"up_to_date": "புதுப்பித்த பரிசோதனை முறை", "not_up_to_date": "புதுப்பிக்கப்படாத பரிசோதனை முறை"},
    "te": {"up_to_date": "తాజా స్క్రీనింగ్ నమూనా", "not_up_to_date": "తాజాగా లేని స్క్రీనింగ్ నమూనా"},
    "hi": {"up_to_date": "अप-टू-डेट स्क्रीनिंग पैटर्न", "not_up_to_date": "अप-टू-डेट नहीं स्क्रीनिंग पैटर्न"},
}

_BRFSS_FOLLOWUP_ANSWERS: dict[str, dict[str, str]] = {
    "brfss_cancer_question": {
        "en": (
            "No — your displayed BRFSS result ({score:.4f}, {pattern_label}) does NOT mean you have colorectal cancer, nor does it predict future cancer risk. "
            "It is an uncalibrated research-model output trained on cross-sectional CDC BRFSS 2024 survey data to recognize statistical screening-status patterns, not a medical diagnosis. "
            "If you have symptoms or personal concerns about cancer, please consult a qualified healthcare professional for proper medical evaluation."
        ),
        "ta": (
            "இல்லை — உங்கள் BRFSS முடிவு ({score:.4f}, {pattern_label}) உங்களுக்குப் புற்றுநோய் உள்ளது என்றோ எதிர்காலப் புற்றுநோய் ஆபத்தையோ குறிக்காது. "
            "இது 2024 CDC BRFSS ஆய்வுத் தரவின் புள்ளிவிவர முறையை மட்டுமே காட்டும் அளவீடு; மருத்துவ நோயறிதல் அல்ல. தனிப்பட்ட கவலைகளுக்கு மருத்துவரை அணுகவும்."
        ),
        "te": (
            "కాదు — మీ BRFSS ఫలితం ({score:.4f}, {pattern_label}) మీకు క్యాన్సర్ ఉందని లేదా భవిష్యత్తు క్యాన్సర్ ప్రమాదాన్ని సూచించదు. "
            "ఇది CDC BRFSS 2024 సర్వే డేటాలోని గణాంక నమూనాలను మాత్రమే చూపే పరిశోధన ఫలితం, వైద్య నిర్ధారణ కాదు. సందేహాలకు వైద్యుడిని సంప్రదించండి."
        ),
        "hi": (
            "नहीं — आपका BRFSS परिणाम ({score:.4f}, {pattern_label}) यह नहीं बताता कि आपको कोलोरेक्टल कैंसर है, और न ही यह भविष्य के कैंसर जोखिम की भविष्यवाणी करता है। "
            "यह 2024 CDC BRFSS सर्वे डेटा के सांख्यिकीय पैटर्न पर आधारित एक शोध आउटपुट है, चिकित्सीय निदान नहीं। व्यक्तिगत जांच के लिए कृपया चिकित्सक से मिलें।"
        ),
    },
    "brfss_screening_confirmation": {
        "en": (
            "No — this result ({score:.4f}, cutoff {threshold:.2f}) does NOT confirm whether you have actually completed colorectal screening. "
            "It only reflects how the six entered survey-style inputs compare statistically with the 2024 CDC BRFSS survey cohort. "
            "Please check your actual medical records or confirm your screening status with a qualified healthcare professional."
        ),
        "ta": (
            "இல்லை — இந்த முடிவு ({score:.4f}) உங்கள் உண்மையான பரிசோதனை வரலாற்றை உறுதிப்படுத்தாது. இது ஆய்வுத் தரவு ஒப்பீட்டை மட்டுமே காட்டுகிறது; உங்கள் மருத்துவரிடம் உறுதிப்படுத்தவும்."
        ),
        "te": (
            "కాదు — ఈ ఫలితం ({score:.4f}) మీరు నిజంగా స్క్రీనింగ్ పూర్తి చేశారని నిర్ధారించదు. మీ అసలు స్క్రీనింగ్ స్థితిని వైద్యుడితో నిర్ధారించుకోండి."
        ),
        "hi": (
            "नहीं — यह परिणाम ({score:.4f}) यह पुष्टि नहीं करता कि आपकी वास्तविक स्क्रीनिंग पूरी हो चुकी है। कृपया अपने वास्तविक मेडिकल रिकॉर्ड या डॉक्टर से अपनी स्क्रीनिंग स्थिति की पुष्टि करें।"
        ),
    },
    "brfss_threshold": {
        "en": (
            "The {threshold:.2f} cutoff is a configured model decision threshold used in this research explorer to separate the two survey-pattern classes "
            "(scores >= {threshold:.2f} align with the up-to-date pattern; scores < {threshold:.2f} align with the not-up-to-date pattern). "
            "It is NOT a clinically validated threshold, and the score is an uncalibrated model output rather than a real-world probability or confidence percentage."
        ),
        "ta": (
            "{threshold:.2f} என்பது இந்த ஆராய்ச்சி மாதிரியில் இரு ஆய்வு-முறை பிரிவுகளைப் பிரிக்க அமைக்கப்பட்ட வரம்பு மட்டுமே; இது மருத்துவ ரீதியாக அங்கீகரிக்கப்பட்ட வரம்பு அல்ல, மேலும் மதிப்பெண் உண்மையான நிகழ்தகவு அல்ல."
        ),
        "te": (
            "{threshold:.2f} అనేది ఈ పరిశోధన నమూనాలో రెండు సర్వే-నమూనా వర్గాలను వేరు చేయడానికి ఉంచిన నిర్ణయ పరిమితి మాత్రమే; ఇది క్లినికల్‌గా నిర్ధారించబడిన పరిమితి కాదు."
        ),
        "hi": (
            "{threshold:.2f} इस शोध मॉडल में दो सर्वे-पैटर्न वर्गों को अलग करने के लिए तय की गई एक मॉडल सीमा है। यह चिकित्सीय रूप से मान्य सीमा नहीं है और स्कोर वास्तविक प्रायिकता या प्रतिशत नहीं है।"
        ),
    },
    "brfss_score_meaning": {
        "en": (
            "Your displayed score of {score:.4f} (relative to the {threshold:.2f} model cutoff) indicates statistical alignment with the {pattern_label} in the cross-sectional 2024 CDC BRFSS survey cohort. "
            "It is an uncalibrated research-model output—not a real-world probability, not a causal explanation (individual input contributions are not computed), and not a medical diagnosis or screening confirmation."
        ),
        "ta": (
            "உங்கள் மதிப்பெண் {score:.4f} ({threshold:.2f} வரம்புடன் ஒப்பிடும்போது) 2024 CDC BRFSS ஆய்வுத் தரவில் {pattern_label} உடன் புள்ளிவிவரப் பொருத்தத்தைக் காட்டுகிறது. இது மருத்துவ நோயறிதலோ உண்மையான நிகழ்தகவோ அல்ல."
        ),
        "te": (
            "మీ స్కోర్ {score:.4f} ({threshold:.2f} పరిమితితో పోలిస్తే) 2024 CDC BRFSS సర్వే డేటాలో {pattern_label}తో గణాంక సరిపోలికను సూచిస్తుంది. ఇది వైద్య నిర్ధారణ లేదా నిజమైన సంభావ్యత కాదు."
        ),
        "hi": (
            "आपका स्कोर {score:.4f} ({threshold:.2f} सीमा के सापेक्ष) 2024 CDC BRFSS सर्वे डेटा में {pattern_label} के साथ सांख्यिकीय समानता दर्शाता है। यह चिकित्सीय निदान या वास्तविक प्रायिकता नहीं है।"
        ),
    },
}


_BRFSS_GENERAL_SCORE_ANSWERS: dict[str, dict[str, str]] = {
    "brfss_cancer_question": {
        "en": (
            "No — the BRFSS Research Explorer output does NOT diagnose colorectal cancer or predict individual cancer risk. "
            "It is an uncalibrated research-model score trained on 2024 CDC BRFSS population survey data, compared against a 0.50 decision cutoff. "
            "If you have symptoms or personal concerns, please consult a qualified healthcare professional."
        ),
        "ta": (
            "இல்லை — BRFSS ஆராய்ச்சி முடிவு பெருங்குடல் புற்றுநோயைக் கண்டறியவோ தனிப்பட்ட புற்றுநோய் அபாயத்தைக் கணிக்கவோ செய்யாது. "
            "இது 2024 CDC BRFSS ஆய்வுத் தரவின் 0.50 வரம்பு அடிப்படையிலான ஆராய்ச்சி அளவீடு மட்டுமே; மருத்துவ ஆலோசனைக்கு மருத்துவரை அணுகவும்."
        ),
        "te": (
            "కాదు — BRFSS పరిశోధన ఫలితం కొలొరెక్టల్ క్యాన్సర్‌ను నిర్ధారించదు లేదా వ్యక్తిగత క్యాన్సర్ ప్రమాదాన్ని అంచనా వేయదు. "
            "ఇది 2024 CDC BRFSS సర్వే డేటాలోని 0.50 పరిమితిపై ఆధారపడిన పరిశోధన ఫలితం మాత్రమే; వ్యక్తిగత సలహా కోసం వైద్యుడిని సంప్రదించండి."
        ),
        "hi": (
            "नहीं — BRFSS शोध परिणाम कोलोरेक्टल कैंसर का निदान नहीं करता और न ही व्यक्तिगत कैंसर जोखिम की भविष्यवाणी करता है। "
            "यह 2024 CDC BRFSS जनसंख्या सर्वे डेटा और 0.50 सीमा पर आधारित एक अनकैलिब्रेटेड शोध आउटपुट है; व्यक्तिगत सलाह के लिए डॉक्टर से मिलें।"
        ),
    },
    "brfss_screening_confirmation": {
        "en": (
            "No — the BRFSS Research Explorer score does NOT confirm your actual medical screening history. "
            "It only reflects statistical alignment with 2024 CDC BRFSS survey patterns relative to the 0.50 cutoff. Please check your medical records or ask your doctor."
        ),
        "ta": (
            "இல்லை — BRFSS ஆராய்ச்சி மதிப்பெண் உங்கள் உண்மையான பரிசோதனை வரலாற்றை உறுதிப்படுத்தாது. இது 2024 CDC BRFSS ஆய்வுத் தரவுப் பொருத்தத்தை மட்டுமே காட்டுகிறது; மருத்துவரிடம் உறுதிப்படுத்தவும்."
        ),
        "te": (
            "కాదు — BRFSS పరిశోధన స్కోర్ మీ నిజమైన స్క్రీనింగ్ చరిత్రను నిర్ధారించదు. ఇది 2024 CDC BRFSS సర్వే నమూనాలతో గణాంక సరిపోలికను మాత్రమే చూపుతుంది; వైద్యుడితో నిర్ధారించుకోండి."
        ),
        "hi": (
            "नहीं — BRFSS शोध स्कोर आपकी वास्तविक स्क्रीनिंग स्थिति की पुष्टि नहीं करता। यह केवल 0.50 सीमा के सापेक्ष 2024 CDC BRFSS सर्वे पैटर्न से सांख्यिकीय समानता दर्शाता है; अपने मेडिकल रिकॉर्ड या डॉक्टर से पुष्टि करें।"
        ),
    },
    "brfss_threshold": _BRFSS_FOLLOWUP_ANSWERS["brfss_threshold"],
    "brfss_score_meaning": {
        "en": (
            "A BRFSS Research Explorer score is an uncalibrated research output compared against a configured 0.50 decision cutoff to show statistical alignment with 2024 CDC BRFSS population survey patterns. "
            "It is NOT an individual cancer-risk probability, NOT a diagnosis, and NOT a replacement for medical records or a clinician's advice."
        ),
        "ta": (
            "BRFSS ஆராய்ச்சி மதிப்பெண் என்பது 2024 CDC BRFSS ஆய்வுத் தரவு முறைகளுடன் 0.50 வரம்பின் அடிப்படையில் புள்ளிவிவரப் பொருத்தத்தைக் காட்டும் அளவீடாகும். இது தனிப்பட்ட புற்றுநோய் ஆபத்து நிகழ்தகவோ மருத்துவ நோயறிதலோ அல்ல."
        ),
        "te": (
            "BRFSS పరిశోధన స్కోర్ అనేది 2024 CDC BRFSS సర్వే డేటా నమూనాలతో 0.50 పరిమితి ఆధారంగా గణాంక సరిపోలికను చూపే అన్-కాలిబ్రేటెడ్ పరిశోధన ఫలితం. ఇది వ్యక్తిగత క్యాన్సర్ ప్రమాద సంభావ్యత లేదా వైద్య నిర్ధారణ కాదు."
        ),
        "hi": (
            "BRFSS शोध स्कोर एक अनकैलिब्रेटेड शोध आउटपुट है, जिसे 0.50 निर्णय सीमा के साथ तुलना करके 2024 CDC BRFSS जनसंख्या सर्वे पैटर्न से सांख्यिकीय समानता दिखाई जाती है। यह व्यक्तिगत कैंसर जोखिम की प्रायिकता, चिकित्सीय निदान या वास्तविक स्क्रीनिंग रिकॉर्ड का विकल्प नहीं है।"
        ),
    },
}


def resolve_crc_or_brfss_response(
    text: str,
    lang: str,
    brfss_ctx: dict[str, Any] | None,
    provider_configured: bool,
) -> dict[str, Any] | None:
    """
    Match BRFSS-specific follow-up questions (when brfss_ctx is active) and all 12
    colorectal cancer educational topics in 4 languages without repeating the initial card.
    """
    safe_lang = lang if lang in ("en", "ta", "te", "hi") else "en"

    if brfss_ctx is not None:
        for key, pat in _BRFSS_FOLLOWUP_PATTERNS:
            if pat.search(text):
                pattern_label = _BRFSS_PATTERN_SHORT[safe_lang][brfss_ctx["pattern"]]
                reply = _BRFSS_FOLLOWUP_ANSWERS[key][safe_lang].format(
                    score=brfss_ctx["score"],
                    threshold=brfss_ctx["threshold"],
                    pattern_label=pattern_label,
                )
                return {
                    "status": "ok",
                    "language": safe_lang,
                    "safety_category": "educational_awareness",
                    "source_mode": "deterministic_brfss_fallback",
                    "response_key": f"careai.{key}",
                    "response_text": reply,
                    "disclaimer_key": "careai.chat_disclaimer",
                    "provider_configured": provider_configured,
                    "persisted": False,
                }
    else:
        for key, pat in _BRFSS_FOLLOWUP_PATTERNS:
            if pat.search(text):
                reply = _BRFSS_GENERAL_SCORE_ANSWERS[key][safe_lang].format(threshold=0.50)
                return {
                    "status": "ok",
                    "language": safe_lang,
                    "safety_category": "educational_awareness",
                    "source_mode": "deterministic_brfss_fallback",
                    "response_key": f"careai.{key}",
                    "response_text": reply,
                    "disclaimer_key": "careai.chat_disclaimer",
                    "provider_configured": provider_configured,
                    "persisted": False,
                }

    for topic_key, pat in _CRC_TOPIC_PATTERNS:
        if pat.search(text):
            return {
                "status": "ok",
                "language": safe_lang,
                "safety_category": "educational_awareness",
                "source_mode": "curated_educational_library",
                "response_key": f"careai.crc_{topic_key}",
                "response_text": _CRC_ANSWERS[topic_key][safe_lang],
                "disclaimer_key": "careai.chat_disclaimer",
                "provider_configured": provider_configured,
                "persisted": False,
            }

    return None
