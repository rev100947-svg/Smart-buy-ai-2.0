export type Language = 'en' | 'hi' | 'te' | 'ta' | 'kn' | 'ml' | 'mr' | 'bn' | 'gu' | 'pa' | 'or' | 'ur';
export type AIModeSlug = 'quick' | 'expert' | 'budget' | 'compare' | 'deal_hunter' | 'explain_new' | 'voice' | 'camera' | 'gift';

export interface LanguageOption {
  code: Language;
  name: string;
  nativeName: string;
  isRtl: boolean;
}

export const SUPPORTED_LANGUAGES: LanguageOption[] = [
  { code: 'en', name: 'English', nativeName: 'English', isRtl: false },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', isRtl: false },
  { code: 'te', name: 'Telugu', nativeName: 'తెలుగు', isRtl: false },
  { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', isRtl: false },
  { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ', isRtl: false },
  { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം', isRtl: false },
  { code: 'mr', name: 'Marathi', nativeName: 'मराठी', isRtl: false },
  { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', isRtl: false },
  { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી', isRtl: false },
  { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ', isRtl: false },
  { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ', isRtl: false },
  { code: 'ur', name: 'Urdu', nativeName: 'اردو', isRtl: true },
];

export const AI_MODE_OPTIONS: { slug: AIModeSlug; label: string; shortDesc: string }[] = [
  { slug: 'quick', label: 'Quick Mode', shortDesc: 'Top 1–3 picks & concise reasons' },
  { slug: 'expert', label: 'Expert Mode', shortDesc: 'Deep specs & trade-offs' },
  { slug: 'budget', label: 'Budget Mode', shortDesc: 'Best value per ₹' },
  { slug: 'compare', label: 'Compare Mode', shortDesc: 'Structured side-by-side matrix' },
  { slug: 'deal_hunter', label: 'Deal Hunter', shortDesc: 'History, offers & Buy/Wait timing' },
  { slug: 'explain_new', label: "Explain Like I'm New", shortDesc: 'Jargon-free plain explanations' },
  { slug: 'voice', label: 'Voice Mode', shortDesc: 'Hands-free short spoken answers' },
  { slug: 'camera', label: 'Camera Mode', shortDesc: 'Barcode & object recognition' },
  { slug: 'gift', label: 'Gift Mode', shortDesc: 'Curated recipient & occasion picks' },
];

export const SPEECH_LANG_MAP: Record<Language, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
  mr: 'mr-IN',
  bn: 'bn-IN',
  gu: 'gu-IN',
  pa: 'pa-IN',
  or: 'or-IN',
  ur: 'ur-IN',
};

export function detectInitialLanguage(): Language {
  const saved = localStorage.getItem('smartbuy_lang') as Language | null;
  if (saved && SUPPORTED_LANGUAGES.some((l) => l.code === saved)) return saved;
  const navLang = (navigator.language || 'en').slice(0, 2).toLowerCase() as Language;
  if (SUPPORTED_LANGUAGES.some((l) => l.code === navLang)) return navLang;
  return 'en';
}

export function applyDocumentDirection(lang: Language): void {
  const meta = SUPPORTED_LANGUAGES.find((l) => l.code === lang);
  const dir = meta?.isRtl ? 'rtl' : 'ltr';
  document.documentElement.setAttribute('dir', dir);
  document.documentElement.setAttribute('lang', lang);
}

export function formatINR(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return '—';
  return '₹' + Math.round(amount).toLocaleString('en-IN');
}

const TRANSLATIONS: Record<string, Record<string, string>> = {
  en: {
    tagline: 'Right Product. Right Platform. Right Time.',
    searchPlaceholder: 'Ask AI: "gaming laptop under 80000 with 16GB RAM" or Hinglish/Telugu...',
    searchBtn: 'Smart Search',
    dashboard: 'Dashboard',
    explore: 'Discover',
    compare: 'Compare',
    assistant: 'AI Assistant',
    budget: 'Budget Optimizer',
    events: 'Sale Calendar',
    alerts: 'Alerts & Watchlist',
    purchases: 'Price Guardian',
    scan: 'Camera Scan',
    support: 'Customer Care',
    videos: 'Video Hub',
    legal: 'Privacy & Legal',
    admin: 'Admin',
    login: 'Login',
    signup: 'Sign Up',
    logout: 'Logout',
    filters: 'Filters',
    clearAll: 'Clear All',
    buyNow: 'BUY NOW',
    wait: 'WAIT',
    neutral: 'NEUTRAL',
  },
  hi: {
    tagline: 'सही उत्पाद। सही प्लेटफॉर्म। सही समय।',
    searchPlaceholder: 'AI से पूछें: "₹80,000 के अंदर 16GB RAM लैपटॉप" या बोलें...',
    searchBtn: 'स्मार्ट खोज',
    dashboard: 'डैशबोर्ड',
    explore: 'खोजें',
    compare: 'तुलना करें',
    assistant: 'AI सहायक',
    budget: 'बजट ऑप्टिमाइज़र',
    events: 'सेल कैलेंडर',
    alerts: 'अलर्ट और वॉचलिस्ट',
    purchases: 'प्राइस गार्जियन',
    scan: 'कैमरा स्कैन',
    support: 'ग्राहक सेवा',
    videos: 'वीडियो हब',
    legal: 'गोपनीयता',
    admin: 'एडमिन',
    login: 'लॉगिन',
    signup: 'साइन अप',
    logout: 'लॉगआउट',
    filters: 'फ़िल्टर',
    clearAll: 'सब हटाएं',
    buyNow: 'अभी खरीदें',
    wait: 'प्रतीक्षा करें',
    neutral: 'तटस्थ',
  },
  te: {
    tagline: 'సరైన ఉత్పత్తి. సరైన వేదిక. సరైన సమయం.',
    searchPlaceholder: 'AIని అడగండి: "₹80,000 లోపు 16GB RAM లాప్‌టాప్"...',
    searchBtn: 'స్మార్ట్ సెర్చ్',
    dashboard: 'డ్యాష్‌బోర్డ్',
    explore: 'కనుగొనండి',
    compare: 'పోల్చండి',
    assistant: 'AI సహాయకుడు',
    budget: 'బడ్జెట్ ఆప్టిమైజర్',
    events: 'సేల్ క్యాలెండర్',
    alerts: 'అలర్ట్‌లు',
    purchases: 'ధర రక్షణ',
    scan: 'కెమెరా స్కాన్',
    support: 'కస్టమర్ కేర్',
    videos: 'వీడియో హబ్',
    legal: 'గోప్యత',
    admin: 'అడ్మిన్',
    login: 'లాగిన్',
    signup: 'సైన్ అప్',
    logout: 'లాగ్అవుట్',
    filters: 'ఫిల్టర్లు',
    clearAll: 'అన్నీ క్లియర్ చేయండి',
    buyNow: 'ఇప్పుడే కొనండి',
    wait: 'వేచి ఉండండి',
    neutral: 'తటస్థం',
  },
  ta: {
    tagline: 'சரியான தயாரிப்பு. சரியான தளம். சரியான நேரம்.',
    searchBtn: 'தேடு',
    explore: 'கண்டறிய',
    compare: 'ஒப்பிடு',
    scan: 'கேமரா ஸ்கேன்',
    support: 'வாடிக்கையாளர் சேவை',
    assistant: 'AI உதவியாளர்',
    login: 'உள்நுழைக',
    signup: 'பதிவு செய்க',
  },
  kn: {
    tagline: 'ಸರಿಯಾದ ಉತ್ಪನ್ನ. ಸರಿಯಾದ ವೇದಿಕೆ. ಸರಿಯಾದ ಸಮಯ.',
    searchBtn: 'ಹುಡುಕಿ',
    explore: 'ಅನ್ವೇಷಿಸಿ',
    compare: 'ಹೋಲಿಸಿ',
    scan: 'ಕ್ಯಾಮೆರಾ ಸ್ಕ್ಯಾನ್',
    support: 'ಗ್ರಾಹಕ ಸೇವೆ',
    assistant: 'AI ಸಹಾಯಕ',
  },
  ml: {
    tagline: 'ശരിയായ ഉൽപ്പന്നം. ശരിയായ പ്ലാറ്റ്ഫോം. ശരിയായ സമയം.',
    searchBtn: 'തിരയുക',
    scan: 'ക്യാമറ സ്കാൻ',
    support: 'കസ്റ്റമർ കെയർ',
  },
  mr: {
    tagline: 'योग्य उत्पादन. योग्य प्लॅटफॉर्म. योग्य वेळ.',
    searchBtn: 'शोध घ्या',
    scan: 'कॅमेरा स्कॅन',
    support: 'ग्राहक सेवा',
  },
  bn: {
    tagline: 'সঠিক পণ্য। সঠিক প্ল্যাটফর্ম। সঠিক সময়।',
    searchBtn: 'খুঁজুন',
    scan: 'ক্যামেরা স্ক্যান',
    support: 'কাস্টমার কেয়ার',
  },
  gu: {
    tagline: 'સાચું ઉત્પાદન. સાચું પ્લેટફોર્મ. સાચો સમય.',
    searchBtn: 'શોધો',
    scan: 'કેમેરા સ્કેન',
    support: 'ગ્રાહક સેવા',
  },
  pa: {
    tagline: 'ਸਹੀ ਉਤਪਾਦ। ਸਹੀ ਪਲੇਟਫਾਰਮ। ਸਹੀ ਸਮਾਂ।',
    searchBtn: 'ਖੋਜੋ',
    scan: 'ਕੈਮਰਾ ਸਕੈਨ',
    support: 'ਗਾਹਕ ਸੇਵਾ',
  },
  or: {
    tagline: 'ସଠିକ୍ ଉତ୍ପାଦ | ସଠିକ୍ ପ୍ଲାଟଫର୍ମ | ସଠିକ୍ ସମୟ |',
    searchBtn: 'ଖୋଜନ୍ତୁ',
    scan: 'କ୍ୟାମେରା ସ୍କ୍ୟାନ୍',
    support: 'ଗ୍ରାହକ ସେବା',
  },
  ur: {
    tagline: 'صحیح پروڈکٹ۔ صحیح پلیٹ فارم۔ صحیح وقت۔',
    searchPlaceholder: 'AI سے پوچھیں: 25,000 کے اندر اسمارٹ فون...',
    searchBtn: 'تلاش کریں',
    dashboard: 'ڈیش بورڈ',
    explore: 'تلاش',
    compare: 'موازنہ',
    assistant: 'AI اسسٹنٹ',
    scan: 'کیمرہ اسکین',
    support: 'کسٹمر کیئر',
    login: 'لاگ ان',
    signup: 'سائن اپ',
  },
};

export function t(lang: Language, key: string): string {
  return TRANSLATIONS[lang]?.[key] || TRANSLATIONS.en[key] || key;
}
