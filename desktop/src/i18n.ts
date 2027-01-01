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
  statusOffline: string;
  statusWorking: string;
  statusPaired: string;
  singleOwnerSession: string;
  paletteGoAssistant: string;
  searchSettings: string;
  searchSettingsPlaceholder: string;
  displayLanguage: string;
  microphoneInput: string;
  microphoneDevice: string;
  refreshAudioDevices: string;
  speechRecognitionLanguage: string;
  voiceLanguageSetting: string;
  muteMicrophonePlayback: string;
  muteVoice: string;
  handsFreeMode: string;
  handsFreeOptIn: string;
  noiseSuppressionRequest: string;
  noiseSuppression: string;
  theme: string;
  themeMode: string;
  layoutDensity: string;
  density: string;
  textScale: string;
  reducedMotion: string;
  enableDurableMemory: string;
  paletteGoInspector: string;
  paletteGoActivity: string;
  paletteGoMemory: string;
  paletteGoPermissions: string;
  paletteGoSettings: string;
  rtlLayoutVisible: string;
  rtlLayout: string;
  outputDevice: string;
  localTtsVoice: string;
  ttsVoice: string;
  playbackSpeed: string;
  highContrast: string;
  defaultAgentMode: string;
  microphoneTest: string;
  showFloatingVoiceOrb: string;
  accessibilityHighContrast: string;
  accessibilityThemeMode: string;
  testMic: string;
  testingMic: string;
  settingsMicMeter: string;
  defaultMode: string;
  accessibilityDensity: string;
  accessibilityTextScale: string;
  accessibilityReducedMotion: string;
  settingsSections: string;
  showFloatingOrb: string;
  orbSnapEdge: string;
  snapEdge: string;
  alwaysOnTop: string;
  telemetryOptOut: string;
  keepDraftsOnError: string;
  telemetryOptOutVisible: string;
  keepDraftsVisible: string;
  activeProvider: string;
  measuredLatency: string;
  pairedDevices: string;
  capabilityInventory: string;
  hideCode: string;
  exportPersonalData: string;
  clearSessionHistory: string;
  wipeMemory: string;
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
  statusOffline: "Offline",
  statusWorking: "Working…",
  statusPaired: "Paired",
  singleOwnerSession: "Single-owner session",
  paletteGoAssistant: "Go to Assistant",
  searchSettings: "Search settings",
  searchSettingsPlaceholder: "Search settings…",
  displayLanguage: "Display language",
  microphoneInput: "Microphone input",
  microphoneDevice: "Microphone device",
  refreshAudioDevices: "Refresh audio devices",
  speechRecognitionLanguage: "Speech recognition language",
  voiceLanguageSetting: "Voice language setting",
  muteMicrophonePlayback: "Mute microphone & playback",
  muteVoice: "Mute voice",
  handsFreeMode: "Hands-free mode (opt-in)",
  handsFreeOptIn: "Hands-free opt-in",
  noiseSuppressionRequest: "Noise suppression request",
  noiseSuppression: "Noise suppression",
  theme: "Theme",
  themeMode: "Theme mode",
  layoutDensity: "Layout density",
  density: "Density",
  textScale: "Text scale",
  reducedMotion: "Reduced motion",
  enableDurableMemory: "Enable durable memory",
  paletteGoInspector: "Go to Inspector",
  paletteGoActivity: "Go to Activity",
  paletteGoMemory: "Go to Memory",
  paletteGoPermissions: "Go to Permissions",
  paletteGoSettings: "Go to Settings",
  rtlLayoutVisible: "Right-to-left (RTL) layout",
  rtlLayout: "RTL layout",
  outputDevice: "Output device",
  localTtsVoice: "Local TTS voice",
  ttsVoice: "TTS voice",
  playbackSpeed: "Playback speed",
  highContrast: "High contrast",
  defaultAgentMode: "Default agent mode",
  microphoneTest: "Microphone test",
  showFloatingVoiceOrb: "Show floating voice orb",
  accessibilityHighContrast: "Accessibility high contrast",
  accessibilityThemeMode: "Accessibility theme mode",
  testMic: "Test mic",
  testingMic: "Testing…",
  settingsMicMeter: "Settings mic meter",
  defaultMode: "Default mode",
  accessibilityDensity: "Accessibility density",
  accessibilityTextScale: "Accessibility text scale",
  accessibilityReducedMotion: "Accessibility reduced motion",
  settingsSections: "Settings sections",
  showFloatingOrb: "Show floating orb",
  orbSnapEdge: "Orb snap edge",
  snapEdge: "Snap edge",
  alwaysOnTop: "Always on top",
  telemetryOptOut: "Telemetry opt-out",
  keepDraftsOnError: "Keep drafts on error",
  telemetryOptOutVisible: "Opt out of optional telemetry",
  keepDraftsVisible: "Keep unsent draft on error",
  activeProvider: "Active provider",
  measuredLatency: "Measured latency",
  pairedDevices: "Paired devices",
  capabilityInventory: "Capability inventory",
  hideCode: "Hide code",
  exportPersonalData: "Export personal data",
  clearSessionHistory: "Clear session history",
  wipeMemory: "Wipe memory",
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
  statusOffline: "[Öfflînè stàtüs]",
  statusWorking: "[Wörkîng nöw…]",
  statusPaired: "[Pàîrèd ànd rèàdý]",
  singleOwnerSession: "[Sînglè-öwnèr sèssîön]",
  paletteGoAssistant: "[Gö tö thè Àssîstànt wörkspàcè]",
  searchSettings: "[Sèàrch sèttîngs fîèlds]",
  searchSettingsPlaceholder: "[Sèàrch sèttîngs fîèlds…]",
  displayLanguage: "[Dîsplày làngüàgè]",
  microphoneInput: "[Mîcröphönè înpüt dèvîcè]",
  microphoneDevice: "[Mîcröphönè dèvîcè chöîcè]",
  refreshAudioDevices: "[Rèfrèsh àüdîö dèvîcès]",
  speechRecognitionLanguage: "[Spèèch rècögnîtîön làngüàgè]",
  voiceLanguageSetting: "[Vöîcè làngüàgè sèttîng]",
  muteMicrophonePlayback: "[Mütè mîcröphönè ànd plàybàck]",
  muteVoice: "[Mütè vöîcè oütpüt]",
  handsFreeMode: "[Hànds-frèè mödè öpt-în]",
  handsFreeOptIn: "[Hànds-frèè öpt-în]",
  noiseSuppressionRequest: "[Nöîsè süpprèssîön rèqüèst]",
  noiseSuppression: "[Nöîsè süpprèssîön]",
  theme: "[Thèmè chöîcè]",
  themeMode: "[Thèmè mödè sèlèctîön]",
  layoutDensity: "[Làyöüt dènsîtý]",
  density: "[Dènsîtý sèlèctîön]",
  textScale: "[Tèxt scàlè sèttîng]",
  reducedMotion: "[Rèdücèd mötîön]",
  enableDurableMemory: "[Ènàblè düràblè mèmörý]",
  paletteGoInspector: "[Gö tö thè Înspèctör plàn]",
  paletteGoActivity: "[Gö tö thè Àctîvîtý lögs]",
  paletteGoMemory: "[Gö tö thè Mèmörý stöàrè]",
  paletteGoPermissions: "[Gö tö thè Pèrmîssîöns cèntrè]",
  paletteGoSettings: "[Gö tö Sèttîngs & prèfèrèncès]",
  rtlLayoutVisible: "[Rîght-tö-lèft (RTL) làýöüt]",
  rtlLayout: "[RTL làýöüt]",
  outputDevice: "[Oütpüt dèvîcè chöîcè]",
  localTtsVoice: "[Löcàl TTS vöîcè]",
  ttsVoice: "[TTS vöîcè sèlèctîön]",
  playbackSpeed: "[Plàybàck spèèd]",
  highContrast: "[Hîgh còntràst]",
  defaultAgentMode: "[Dèfàült àgènt mödè]",
  microphoneTest: "[Mîcröphönè tèst]",
  showFloatingVoiceOrb: "[Shöw flòàtîng vöîcè örb]",
  accessibilityHighContrast: "[Àccèssîbîlîtý hîgh còntràst]",
  accessibilityThemeMode: "[Àccèssîbîlîtý thèmè mödè]",
  testMic: "[Tèst mîc înpüt]",
  testingMic: "[Tèstîng mîc înpüt…]",
  settingsMicMeter: "[Sèttîngs mîc mètèr]",
  defaultMode: "[Dèfàült mödè]",
  accessibilityDensity: "[Àccèssîbîlîtý dènsîtý]",
  accessibilityTextScale: "[Àccèssîbîlîtý tèxt scàlè]",
  accessibilityReducedMotion: "[Àccèssîbîlîtý rèdücèd mötîön]",
  settingsSections: "[Sèttîngs sèctîöns]",
  showFloatingOrb: "[Shöw flòàtîng örb]",
  orbSnapEdge: "[Örb snàp èdgè]",
  snapEdge: "[Snàp èdgè]",
  alwaysOnTop: "[Àlwàýs ön töp]",
  telemetryOptOut: "[Tèlèmètrý öpt-öüt]",
  keepDraftsOnError: "[Kèèp dràfts ön èrrör]",
  telemetryOptOutVisible: "[Öpt öüt öf öptîönàl tèlèmètrý]",
  keepDraftsVisible: "[Kèèp ünsènt dràft ön èrrör]",
  activeProvider: "[Àctîvè prövîdèr]",
  measuredLatency: "[Mèàsürèd làtèncý]",
  pairedDevices: "[Pàîrèd dèvîcès]",
  capabilityInventory: "[Càpàbîlîtý învèntörý]",
  hideCode: "[Hîdè cödè]",
  exportPersonalData: "[Èxpört pèrsönàl dàtà]",
  clearSessionHistory: "[Clèàr sèssîön hîstörý]",
  wipeMemory: "[Wîpè mèmörý]",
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
  statusOffline: "غير متصل",
  statusWorking: "جارٍ العمل…",
  statusPaired: "مقترن",
  singleOwnerSession: "جلسة المالك الواحد",
  paletteGoAssistant: "الانتقال إلى المساعد",
  searchSettings: "البحث في الإعدادات",
  searchSettingsPlaceholder: "البحث في الإعدادات…",
  displayLanguage: "لغة العرض",
  microphoneInput: "دخل الميكروفون",
  microphoneDevice: "جهاز الميكروفون",
  refreshAudioDevices: "تحديث أجهزة الصوت",
  speechRecognitionLanguage: "لغة التعرف على الكلام",
  voiceLanguageSetting: "إعداد لغة الصوت",
  muteMicrophonePlayback: "كتم الميكروفون والتشغيل",
  muteVoice: "كتم الصوت",
  handsFreeMode: "وضع اليدين الحرتين (اختياري)",
  handsFreeOptIn: "تفعيل وضع اليدين الحرتين",
  noiseSuppressionRequest: "طلب كتم الضوضاء",
  noiseSuppression: "كتم الضوضاء",
  theme: "السمة",
  themeMode: "وضع السمة",
  layoutDensity: "كثافة التخطيط",
  density: "الكثافة",
  textScale: "مقياس النص",
  reducedMotion: "تقليل الحركة",
  enableDurableMemory: "تفعيل الذاكرة الدائمة",
  paletteGoInspector: "الانتقال إلى المفتش",
  paletteGoActivity: "الانتقال إلى النشاط",
  paletteGoMemory: "الانتقال إلى الذاكرة",
  paletteGoPermissions: "الانتقال إلى الأذونات",
  paletteGoSettings: "الانتقال إلى الإعدادات",
  rtlLayoutVisible: "تخطيط من اليمين إلى اليسار",
  rtlLayout: "تخطيط RTL",
  outputDevice: "جهاز الإخراج",
  localTtsVoice: "صوت النطق المحلي",
  ttsVoice: "صوت النطق",
  playbackSpeed: "سرعة التشغيل",
  highContrast: "تباين عالٍ",
  defaultAgentMode: "وضع الوكيل الافتراضي",
  microphoneTest: "اختبار الميكروفون",
  showFloatingVoiceOrb: "إظهار كرة الصوت العائمة",
  accessibilityHighContrast: "تباين إمكانية الوصول العالي",
  accessibilityThemeMode: "وضع سمة إمكانية الوصول",
  testMic: "اختبار الميكروفون",
  testingMic: "جارٍ الاختبار…",
  settingsMicMeter: "مقياس ميكروفون الإعدادات",
  defaultMode: "الوضع الافتراضي",
  accessibilityDensity: "كثافة إمكانية الوصول",
  accessibilityTextScale: "مقياس نص إمكانية الوصول",
  accessibilityReducedMotion: "تقليل حركة إمكانية الوصول",
  settingsSections: "أقسام الإعدادات",
  showFloatingOrb: "إظهار الكرة العائمة",
  orbSnapEdge: "حافة تثبيت الكرة",
  snapEdge: "حافة التثبيت",
  alwaysOnTop: "دائماً في المقدمة",
  telemetryOptOut: "إلغاء الاشتراك في القياس",
  keepDraftsOnError: "الاحتفاظ بالمسودات عند الخطأ",
  telemetryOptOutVisible: "إلغاء الاشتراك في القياس الاختياري",
  keepDraftsVisible: "الاحتفاظ بالمسودة غير المرسلة عند الخطأ",
  activeProvider: "المزود النشط",
  measuredLatency: "زمن الاستجابة المقاس",
  pairedDevices: "الأجهزة المقترنة",
  capabilityInventory: "جرد القدرات",
  hideCode: "إخفاء الرمز",
  exportPersonalData: "تصدير البيانات الشخصية",
  clearSessionHistory: "مسح سجل الجلسة",
  wipeMemory: "مسح الذاكرة",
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
