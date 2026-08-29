"""
Basic multi-language support — deliberately limited in scope.

Per the design goal ("do not mechanically translate technical terminology
if it makes meaning incorrect"), this module only provides hand-written
translations for a handful of short, high-value PUBLIC-FACING phrases used
in Simple Mode (the audience most likely to need a non-English UI: coastal
residents / fisherfolk). Technical content (Researcher/Professional/
Developer modes, raw data labels, agent names) intentionally stays in
English, since mistranslating a scientific term is worse than not
translating it. These strings should be reviewed by a native speaker
before real-world/field use — they are a starting point, not a
certified translation.
"""

LANGUAGES = ["English", "தமிழ் (Tamil)", "తెలుగు (Telugu)", "हिन्दी (Hindi)", "മലയാളം (Malayalam)"]

PHRASES = {
    "English": {
        "caution_today": "Conditions need caution today.",
        "normal_today": "Conditions look normal today.",
        "check_official": "If you're going to sea, please check the latest official marine warning before leaving.",
        "disclaimer": "This is an ORCA analytical indication, not an official government warning.",
    },
    "தமிழ் (Tamil)": {
        "caution_today": "இன்று கடல் நிலைமைகளில் எச்சரிக்கை தேவை.",
        "normal_today": "இன்று கடல் நிலைமைகள் சாதாரணமாக உள்ளன.",
        "check_official": "கடலுக்குச் செல்ல இருந்தால், புறப்படும் முன் அதிகாரப்பூர்வ கடல் எச்சரிக்கையைச் சரிபார்க்கவும்.",
        "disclaimer": "இது ORCA இன் பகுப்பாய்வு குறிப்பு மட்டுமே, அரசாங்கத்தின் அதிகாரப்பூர்வ எச்சரிக்கை அல்ல.",
    },
    "తెలుగు (Telugu)": {
        "caution_today": "ఈ రోజు సముద్ర పరిస్థితుల్లో జాగ్రత్త అవసరం.",
        "normal_today": "ఈ రోజు సముద్ర పరిస్థితులు సాధారణంగా ఉన్నాయి.",
        "check_official": "మీరు సముద్రానికి వెళ్తున్నట్లయితే, బయలుదేరే ముందు అధికారిక హెచ్చరికను తనిఖీ చేయండి.",
        "disclaimer": "ఇది ORCA యొక్క విశ్లేషణాత్మక సూచన మాత్రమే, అధికారిక ప్రభుత్వ హెచ్చరిక కాదు.",
    },
    "हिन्दी (Hindi)": {
        "caution_today": "आज समुद्री परिस्थितियों में सावधानी बरतने की जरूरत है।",
        "normal_today": "आज समुद्री परिस्थितियाँ सामान्य लग रही हैं।",
        "check_official": "यदि आप समुद्र में जा रहे हैं, तो निकलने से पहले नवीनतम आधिकारिक चेतावनी अवश्य देखें।",
        "disclaimer": "यह केवल ORCA का विश्लेषणात्मक संकेत है, कोई आधिकारिक सरकारी चेतावनी नहीं।",
    },
    "മലയാളം (Malayalam)": {
        "caution_today": "ഇന്ന് കടൽ സാഹചര്യങ്ങളിൽ ജാഗ്രത ആവശ്യമാണ്.",
        "normal_today": "ഇന്ന് കടൽ സാഹചര്യങ്ങൾ സാധാരണമായി തോന്നുന്നു.",
        "check_official": "കടലിൽ പോകുകയാണെങ്കിൽ, പുറപ്പെടുന്നതിന് മുമ്പ് ഏറ്റവും പുതിയ ഔദ്യോഗിക മുന്നറിയിപ്പ് പരിശോധിക്കുക.",
        "disclaimer": "ഇത് ORCA യുടെ വിശകലന സൂചന മാത്രമാണ്, ഔദ്യോഗിക സർക്കാർ മുന്നറിയിപ്പല്ല.",
    },
}


def t(lang: str, key: str) -> str:
    return PHRASES.get(lang, PHRASES["English"]).get(key, PHRASES["English"][key])
