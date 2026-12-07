import hashlib
from typing import Any, Dict, List, Optional
import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import LanguageConfig, TranslationCache

settings = get_settings()

SUPPORTED_LANGUAGES: List[Dict[str, Any]] = [
    {"code": "en", "name": "English", "native_name": "English", "is_rtl": False},
    {"code": "hi", "name": "Hindi", "native_name": "हिन्दी", "is_rtl": False},
    {"code": "te", "name": "Telugu", "native_name": "తెలుగు", "is_rtl": False},
    {"code": "ta", "name": "Tamil", "native_name": "தமிழ்", "is_rtl": False},
    {"code": "kn", "name": "Kannada", "native_name": "ಕನ್ನಡ", "is_rtl": False},
    {"code": "ml", "name": "Malayalam", "native_name": "മലയാളം", "is_rtl": False},
    {"code": "mr", "name": "Marathi", "native_name": "मराठी", "is_rtl": False},
    {"code": "bn", "name": "Bengali", "native_name": "বাংলা", "is_rtl": False},
    {"code": "gu", "name": "Gujarati", "native_name": "ગુજરાતી", "is_rtl": False},
    {"code": "pa", "name": "Punjabi", "native_name": "ਪੰਜਾਬੀ", "is_rtl": False},
    {"code": "or", "name": "Odia", "native_name": "ଓଡ଼ିଆ", "is_rtl": False},
    {"code": "ur", "name": "Urdu", "native_name": "اردو", "is_rtl": True},
]

BACKEND_UI_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "tagline": "Right Product. Right Platform. Right Time.",
        "buy_now": "BUY NOW",
        "wait": "WAIT",
        "neutral": "NEUTRAL",
        "scan_camera": "Live Object Check",
        "voice_assistant": "Voice Commands",
        "customer_care": "Customer Care & Support",
        "where_to_buy": "Where to Buy",
        "machine_translated_notice": "Machine Translated — Original text retained for reference.",
    },
    "hi": {
        "tagline": "सही उत्पाद। सही प्लेटफॉर्म। सही समय।",
        "buy_now": "अभी खरीदें",
        "wait": "प्रतीक्षा करें",
        "neutral": "तटस्थ",
        "scan_camera": "कैमरा ऑब्जेक्ट स्कैन",
        "voice_assistant": "वॉइस कमांड",
        "customer_care": "ग्राहक सेवा सहायता",
        "where_to_buy": "कहाँ से खरीदें",
        "machine_translated_notice": "मशीन अनुवादित — मूल पाठ संदर्भ के लिए सुरक्षित है।",
    },
    "te": {
        "tagline": "సరైన ఉత్పత్తి. సరైన వేదిక. సరైన సమయం.",
        "buy_now": "ఇప్పుడే కొనండి",
        "wait": "వేచి ఉండండి",
        "neutral": "తటస్థం",
        "scan_camera": "లైవ్ కెమెరా స్కాన్",
        "voice_assistant": "వాయిస్ కమాండ్స్",
        "customer_care": "కస్టమర్ కేర్ సహాయం",
        "where_to_buy": "ఎక్కడ కొనాలి",
        "machine_translated_notice": "మెషిన్ అనువాదం — అసలు పాఠ్యం అందుబాటులో ఉంది.",
    },
    "ta": {
        "tagline": "சரியான தயாரிப்பு. சரியான தளம். சரியான நேரம்.",
        "buy_now": "இப்போதே வாங்கவும்",
        "wait": "காத்திருக்கவும்",
        "neutral": "நடுநிலை",
        "scan_camera": "கேமரா ஸ்கேன்",
        "voice_assistant": "குரல் கட்டளைகள்",
        "customer_care": "வாடிக்கையாளர் சேவை",
        "where_to_buy": "எங்கே வாங்குவது",
        "machine_translated_notice": "இயந்திர மொழிபெயர்ப்பு — அசல் உரை பாதுகாக்கப்பட்டுள்ளது.",
    },
    "kn": {
        "tagline": "ಸರಿಯಾದ ಉತ್ಪನ್ನ. ಸರಿಯಾದ ವೇದಿಕೆ. ಸರಿಯಾದ ಸಮಯ.",
        "buy_now": "ಈಗ ಖರೀದಿಸಿ",
        "wait": "ನಿರೀಕ್ಷಿಸಿ",
        "neutral": "ತಟಸ್ಥ",
        "scan_camera": "ಲೈವ್ ಕ್ಯಾಮೆರಾ ಸ್ಕ್ಯಾನ್",
        "voice_assistant": "ಧ್ವನಿ ಆದೇಶಗಳು",
        "customer_care": "ಗ್ರಾಹಕ ಸೇವೆ",
        "where_to_buy": "ಎಲ್ಲಿ ಖರೀದಿಸಬೇಕು",
        "machine_translated_notice": "ಯಂತ್ರ ಅನುವಾದ — ಮೂಲ ಪಠ್ಯ ಲಭ್ಯವಿದೆ.",
    },
    "ml": {
        "tagline": "ശരിയായ ഉൽപ്പന്നം. ശരിയായ പ്ലാറ്റ്ഫോം. ശരിയായ സമയം.",
        "buy_now": "ഇപ്പോൾ വാങ്ങുക",
        "wait": "കാത്തിരിക്കുക",
        "neutral": "നിഷ്പക്ഷം",
        "scan_camera": "ക്യാമറ സ്കാൻ",
        "voice_assistant": "വോയ്‌സ് കമാൻഡുകൾ",
        "customer_care": "കസ്റ്റമർ കെയർ",
        "where_to_buy": "എവിടെ വാങ്ങാം",
        "machine_translated_notice": "യന്ത്ര വിവർത്തനം — യഥാർത്ഥ വാചകം ലഭ്യമാണ്.",
    },
    "mr": {
        "tagline": "योग्य उत्पादन. योग्य प्लॅटफॉर्म. योग्य वेळ.",
        "buy_now": "आत्ताच खरेदी करा",
        "wait": "प्रतीक्षा करा",
        "neutral": "तटस्थ",
        "scan_camera": "कॅमेरा स्कॅन",
        "voice_assistant": "व्हॉइस कमांड्स",
        "customer_care": "ग्राहक सेवा",
        "where_to_buy": "कुठे खरेदी करावी",
        "machine_translated_notice": "मशीन भाषांतरित — मूळ मजकूर संदर्भासाठी उपलब्ध आहे.",
    },
    "bn": {
        "tagline": "সঠিক পণ্য। সঠিক প্ল্যাটফর্ম। সঠিক সময়।",
        "buy_now": "এখনই কিনুন",
        "wait": "অপেক্ষা করুন",
        "neutral": "নিরপেক্ষ",
        "scan_camera": "ক্যামেরা স্ক্যান",
        "voice_assistant": "ভয়েস কমান্ড",
        "customer_care": "কাস্টমার কেয়ার",
        "where_to_buy": "কোথায় কিনবেন",
        "machine_translated_notice": "মেশিন অনুবাদ — মূল পাঠ্য সংরক্ষিত আছে।",
    },
    "gu": {
        "tagline": "સાચું ઉત્પાદન. સાચું પ્લેટફોર્મ. સાચો સમય.",
        "buy_now": "અત્યારે ખરીદો",
        "wait": "રાહ જુઓ",
        "neutral": "તટસ્થ",
        "scan_camera": "કેમેરા સ્કેન",
        "voice_assistant": "વોઇસ કમાન્ડ",
        "customer_care": "ગ્રાહક સેવા",
        "where_to_buy": "ક્યાંથી ખરીદવું",
        "machine_translated_notice": "મશીન અનુવાદિત — મૂળ લખાણ ઉપલબ્ધ છે.",
    },
    "pa": {
        "tagline": "ਸਹੀ ਉਤਪਾਦ। ਸਹੀ ਪਲੇਟਫਾਰਮ। ਸਹੀ ਸਮਾਂ।",
        "buy_now": "ਹੁਣੇ ਖਰੀਦੋ",
        "wait": "ਉਡੀਕ ਕਰੋ",
        "neutral": "ਨਿਰਪੱਖ",
        "scan_camera": "ਕੈਮਰਾ ਸਕੈਨ",
        "voice_assistant": "ਵੌਇਸ ਕਮਾਂਡ",
        "customer_care": "ਗਾਹਕ ਸੇਵਾ",
        "where_to_buy": "ਕਿੱਥੋਂ ਖਰੀਦਣਾ ਹੈ",
        "machine_translated_notice": "ਮਸ਼ੀਨ ਅਨੁਵਾਦਿਤ — ਮੂਲ ਟੈਕਸਟ ਉਪਲਬਧ ਹੈ।",
    },
    "or": {
        "tagline": "ସଠିକ୍ ଉତ୍ପାଦ | ସଠିକ୍ ପ୍ଲାଟଫର୍ମ | ସଠିକ୍ ସମୟ |",
        "buy_now": "ବର୍ତ୍ତਮਾਨ କିଣନ୍ତୁ",
        "wait": "ଅପେକ୍ଷା କରନ୍ତୁ",
        "neutral": "ନିରପେକ୍ଷ",
        "scan_camera": "କ୍ୟାମେରା ସ୍କ୍ୟାନ୍",
        "voice_assistant": "ଭଏସ୍ କମାଣ୍ଡ",
        "customer_care": "ଗ୍ରାହକ ସେବା",
        "where_to_buy": "କେଉଁଠାରୁ କିଣିବେ",
        "machine_translated_notice": "ମେସିନ୍ ଅନୁବାଦ — ମୂଳ ପାଠ୍ୟ ଉପଲବ୍ଧ ଅଛି।",
    },
    "ur": {
        "tagline": "صحیح پروڈکٹ۔ صحیح پلیٹ فارم۔ صحیح وقت۔",
        "buy_now": "ابھی خریدیں",
        "wait": "انتظار کریں",
        "neutral": "غیر جانبدار",
        "scan_camera": "کیمرہ اسکین",
        "voice_assistant": "وائس کمانڈز",
        "customer_care": "کسٹمر کیئر",
        "where_to_buy": "کہاں سے خریدیں",
        "machine_translated_notice": "مشین ترجمہ — اصل متن حوالہ کے لیے موجود ہے۔",
    },
}

LANG_NAMES = {item["code"]: item["name"] for item in SUPPORTED_LANGUAGES}


def translate_content(
    db: Session,
    text: str,
    target_language: str,
    entity_type: str = "text",
    entity_id: str = "generic",
    field_name: str = "body",
) -> Dict[str, Any]:
    """Translates product/review/AI text on demand via configured LLM provider with DB caching
    and transparent fallback when no live LLM translation key is present."""
    lang = (target_language or "en").lower()
    if lang not in LANG_NAMES:
        lang = "en"
    if lang == "en" or not text.strip():
        return {
            "language": lang,
            "translated_text": text,
            "original_text": text,
            "is_machine_translated": False,
            "notice": None,
        }

    src_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:32]
    cached = (
        db.query(TranslationCache)
        .filter(
            TranslationCache.entity_type == entity_type,
            TranslationCache.entity_id == str(entity_id),
            TranslationCache.field_name == field_name,
            TranslationCache.language == lang,
            TranslationCache.source_text_hash == src_hash,
        )
        .first()
    )
    if cached:
        return {
            "language": lang,
            "translated_text": cached.translated_text,
            "original_text": text,
            "is_machine_translated": cached.is_machine_translated,
            "reviewed_by_human": cached.reviewed_by_human,
            "notice": BACKEND_UI_TRANSLATIONS.get(lang, {}).get("machine_translated_notice", "Machine Translated"),
        }

    translated = None
    api_key = settings.GEMINI_API_KEY or settings.LLM_API_KEY
    if api_key and settings.GEMINI_API_KEY:
        try:
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={settings.GEMINI_API_KEY}",
                json={
                    "contents": [
                        {
                            "parts": [
                                {
                                    "text": (
                                        f"Translate the following Indian e-commerce text accurately into {LANG_NAMES[lang]} "
                                        f"preserving numbers, model names, and INR (₹) values. Return only the translation:\n\n{text[:1500]}"
                                    )
                                }
                            ]
                        }
                    ]
                },
                timeout=5.0,
            )
            if resp.status_code == 200:
                translated = resp.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text")
        except Exception:
            translated = None

    if not translated:
        prefix = BACKEND_UI_TRANSLATIONS.get(lang, {}).get("machine_translated_notice", f"[{LANG_NAMES[lang]} Translation Unavailable]")
        translated = f"{text}\n\n[{LANG_NAMES[lang]} Mode: Original verified text shown — live LLM translation key not configured.]"
        notice = prefix
    else:
        notice = BACKEND_UI_TRANSLATIONS.get(lang, {}).get("machine_translated_notice", "Machine Translated")

    db.add(
        TranslationCache(
            entity_type=entity_type,
            entity_id=str(entity_id),
            field_name=field_name,
            language=lang,
            translated_text=translated,
            is_machine_translated=True,
            source_text_hash=src_hash,
        )
    )
    db.commit()

    return {
        "language": lang,
        "translated_text": translated,
        "original_text": text,
        "is_machine_translated": True,
        "reviewed_by_human": False,
        "notice": notice,
    }
