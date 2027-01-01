export type DisplayLocale = "en" | "en-XA" | "ar-XA";

export interface Copy {
  pairTitle: string;
  pairSubtitle: string;
  connect: string;
  modeAsk: string;
  modePlan: string;
  modeAgent: string;
  modeResearch: string;
  send: string;
  dictate: string;
  finishDictation: string;
  cancel: string;
  approvePlan: string;
  settingsTitle: string;
  conversation: string;
  searchPlaceholder: string;
  floatingOrb: string;
  resetAppearance: string;
  idlePrompt: string;
  stop: string;
  pause: string;
  resume: string;
  hideOrb: string;
  orbVoice: string;
  phaseListening: string;
  phaseUnderstanding: string;
  phaseSpeaking: string;
  phasePaused: string;
  phaseTestingMic: string;
  phaseCheckingMic: string;
  phaseLoadingSpeech: string;
  navAssistant: string;
  navInspector: string;
  navActivity: string;
  navMemory: string;
  navPermissions: string;
  settingsGeneral: string;
  settingsVoice: string;
  settingsAppearance: string;
  settingsFloating: string;
  settingsAi: string;
  settingsTools: string;
  settingsPrivacy: string;
  settingsAccessibility: string;
  settingsOwner: string;
  settingsAbout: string;
  settingsAiHeading: string;
  settingsToolsHeading: string;
  settingsPrivacyHeading: string;
  settingsAboutHeading: string;
}

const en: Copy = {
  pairTitle: "Pair your device",
  pairSubtitle: "Enter the pairing key from your private Vayu engine.",
  connect: "Connect",
  modeAsk: "Ask",
  modePlan: "Plan",
  modeAgent: "Agent",
  modeResearch: "Research",
  send: "Send",
  dictate: "Dictate",
  finishDictation: "Finish dictation",
  cancel: "Cancel",
  approvePlan: "Approve plan",
  settingsTitle: "Settings",
  conversation: "Conversation",
  searchPlaceholder: "Search",
  floatingOrb: "Floating orb",
  resetAppearance: "Reset appearance only",
  idlePrompt: "What’s on your mind?",
  stop: "Stop",
  pause: "Pause",
  resume: "Resume",
  hideOrb: "Hide orb",
  orbVoice: "Voice",
  phaseListening: "Listening",
  phaseUnderstanding: "Understanding",
  phaseSpeaking: "Speaking",
  phasePaused: "Paused",
  phaseTestingMic: "Testing mic",
  phaseCheckingMic: "Checking microphone",
  phaseLoadingSpeech: "Loading local speech",
  navAssistant: "Assistant",
  navInspector: "Inspector",
  navActivity: "Activity",
  navMemory: "Memory",
  navPermissions: "Permissions",
  settingsGeneral: "General",
  settingsVoice: "Voice",
  settingsAppearance: "Appearance",
  settingsFloating: "Floating assistant",
  settingsAi: "AI",
  settingsTools: "Tools & devices",
  settingsPrivacy: "Privacy",
  settingsAccessibility: "Accessibility",
  settingsOwner: "Owner AI Vault",
  settingsAbout: "About",
  settingsAiHeading: "AI provider",
  settingsToolsHeading: "Tools & paired devices",
  settingsPrivacyHeading: "Privacy center",
  settingsAboutHeading: "About & Diagnostics",
};

// Synthetic long-string pseudo-locale for AT-015 overflow verification
const enXA: Copy = {
  pairTitle: "[Pàîr ýöür prîvàtè Vàyü dèvîcè nòw]",
  pairSubtitle: "[Èntèr thè sècürè pàîrîng kèý fròm ýöür prîvàtè Vàyü èngînè.]",
  connect: "[Cònnèct sècürèlý]",
  modeAsk: "[Àsk (rèàd-ònlý)]",
  modePlan: "[Plàn (nò èxèc)]",
  modeAgent: "[Àgènt (gàtèd)]",
  modeResearch: "[Rèsèàrch (wèb)]",
  send: "[Sènd còmmànd]",
  dictate: "[Dîctàtè nòw]",
  finishDictation: "[Fînîsh dîctàtîòn]",
  cancel: "[Càncèl àctîòn]",
  approvePlan: "[Àppròvè èxècütîòn plàn]",
  settingsTitle: "[Sèttîngs & prèfèrèncès]",
  conversation: "[Cònvèrsàtîòn hîstòrý]",
  searchPlaceholder: "[Sèàrch hîstòrý]",
  floatingOrb: "[Flòàtîng àssîstànt òrb]",
  resetAppearance: "[Rèsèt àppèàràncè prèfèrèncès ònlý]",
  idlePrompt: "[Whàt'ś ön ýöür mînd rîght nöw?]",
  stop: "[Stöp nöw]",
  pause: "[Pàüsè plàybàck]",
  resume: "[Rèsümè plàybàck]",
  hideOrb: "[Hîdè thè flòàtîng örb]",
  orbVoice: "[Vöîcè înpüt]",
  phaseListening: "[Lîstènîng nöw]",
  phaseUnderstanding: "[Ündèrstàndîng]",
  phaseSpeaking: "[Spèàkîng àlöüd]",
  phasePaused: "[Pàüsèd plàybàck]",
  phaseTestingMic: "[Tèstîng thè mîcröphönè]",
  phaseCheckingMic: "[Chèckîng thè mîcröphönè]",
  phaseLoadingSpeech: "[Löàdîng löcàl spèèch]",
  navAssistant: "[Àssîstànt wörkspàcè]",
  navInspector: "[Înspèctör plàn]",
  navActivity: "[Àctîvîtý lögs]",
  navMemory: "[Mèmörý stöàrè]",
  navPermissions: "[Pèrmîssîöns cèntrè]",
  settingsGeneral: "[Gènèràl sèttîngs]",
  settingsVoice: "[Vöîcè sèttîngs]",
  settingsAppearance: "[Àppèàràncè sèttîngs]",
  settingsFloating: "[Flòàtîng àssîstànt sèttîngs]",
  settingsAi: "[ÀÎ prövîdèr]",
  settingsTools: "[Tööls ànd dèvîcès]",
  settingsPrivacy: "[Prîvàcý cèntrè]",
  settingsAccessibility: "[Àccèssîbîlîtý sèttîngs]",
  settingsOwner: "[Öwnèr ÀÎ vàült]",
  settingsAbout: "[Àböüt ànd dîàgnöstîcs]",
  settingsAiHeading: "[ÀÎ prövîdèr sèttîngs]",
  settingsToolsHeading: "[Tööls ànd pàîrèd dèvîcès]",
  settingsPrivacyHeading: "[Prîvàcý cèntrè sèttîngs]",
  settingsAboutHeading: "[Àböüt ànd dîàgnöstîcs pàgè]",
};

// RTL layout-test catalog. These strings are layout-test catalog text, not verified translations.
const arXA: Copy = {
  pairTitle: "ربط جهازك الخاص",
  pairSubtitle: "أدخل مفتاح الربط الخاص بمحرك Vayu.",
  connect: "اتصال",
  modeAsk: "سؤال",
  modePlan: "خطة",
  modeAgent: "وكيل",
  modeResearch: "بحث",
  send: "إرسال",
  dictate: "إملاء",
  finishDictation: "إنهاء",
  cancel: "إلغاء",
  approvePlan: "اعتماد الخطة",
  settingsTitle: "الإعدادات",
  conversation: "المحادثة",
  searchPlaceholder: "بحث",
  floatingOrb: "الكرة العائمة",
  resetAppearance: "إعادة ضبط المظهر فقط",
  idlePrompt: "ما الذي يشغل بالك؟",
  stop: "إيقاف",
  pause: "إيقاف مؤقت",
  resume: "استئناف",
  hideOrb: "إخفاء الكرة",
  orbVoice: "صوت",
  phaseListening: "يستمع",
  phaseUnderstanding: "يفهم",
  phaseSpeaking: "يتحدث",
  phasePaused: "متوقف مؤقتاً",
  phaseTestingMic: "اختبار الميكروفون",
  phaseCheckingMic: "التحقق من الميكروفون",
  phaseLoadingSpeech: "تحميل الكلام المحلي",
  navAssistant: "المساعد",
  navInspector: "المفتش",
  navActivity: "النشاط",
  navMemory: "الذاكرة",
  navPermissions: "الأذونات",
  settingsGeneral: "عام",
  settingsVoice: "الصوت",
  settingsAppearance: "المظهر",
  settingsFloating: "المساعد العائم",
  settingsAi: "الذكاء",
  settingsTools: "الأدوات والأجهزة",
  settingsPrivacy: "الخصوصية",
  settingsAccessibility: "إمكانية الوصول",
  settingsOwner: "خزنة المالك",
  settingsAbout: "حول",
  settingsAiHeading: "مزود الذكاء",
  settingsToolsHeading: "الأدوات والأجهزة المقترنة",
  settingsPrivacyHeading: "مركز الخصوصية",
  settingsAboutHeading: "حول والتشخيص",
};

/** Display text for a voice phase. The internal phase name stays unchanged. */
export function phaseLabel(copy: Copy, phase: string) {
  switch (phase) {
    case "Listening":
      return copy.phaseListening;
    case "Understanding":
      return copy.phaseUnderstanding;
    case "Speaking":
      return copy.phaseSpeaking;
    case "Paused":
      return copy.phasePaused;
    case "Testing mic":
      return copy.phaseTestingMic;
    case "Checking microphone":
      return copy.phaseCheckingMic;
    case "Loading local speech":
      return copy.phaseLoadingSpeech;
    default:
      return phase;
  }
}

export function navLabel(copy: Copy, tab: string) {
  switch (tab) {
    case "command":
      return copy.navAssistant;
    case "live":
      return copy.navInspector;
    case "audit":
      return copy.navActivity;
    case "memory":
      return copy.navMemory;
    case "security":
      return copy.navPermissions;
    case "settings":
      return copy.settingsTitle;
    default:
      return tab;
  }
}

export const LOCALES: Record<DisplayLocale, Copy> = {
  en,
  "en-XA": enXA,
  "ar-XA": arXA,
};

export function formatLocalTime(iso: string, locale: DisplayLocale): string {
  const loc = locale === "ar-XA" ? "ar" : "en";
  try {
    return new Intl.DateTimeFormat(loc, {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function formatDateTime(iso: string, locale: DisplayLocale, timeZone?: string): string {
  const loc = locale === "ar-XA" ? "ar" : "en";
  try {
    return new Intl.DateTimeFormat(loc, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: timeZone || undefined,
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}
