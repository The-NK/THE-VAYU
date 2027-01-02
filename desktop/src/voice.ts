import { useEffect, useRef, useState } from "react";
import { captureForEngine } from "./engineSpeech";

interface Recognition {
  lang: string;
  interimResults: boolean;
  processLocally?: boolean;
  onend: () => void;
  onerror: (e: { error: string }) => void;
  onresult: (e: {
    results: ArrayLike<
      ArrayLike<{ transcript: string; confidence?: number }> & { isFinal: boolean }
    >;
  }) => void;
  start: () => void;
  abort: () => void;
  stop: () => void;
}
type Provider = {
  new (): Recognition;
  available?: (o: {
    langs: string[];
    processLocally: boolean;
  }) => Promise<string>;
};
const win = window as Window & {
  SpeechRecognition?: Provider;
  webkitSpeechRecognition?: Provider;
};
const Provider = win.SpeechRecognition || win.webkitSpeechRecognition;

export interface AudioDeviceOption {
  deviceId: string;
  label: string;
  kind: MediaDeviceKind;
}

type DisplayLocale = "en" | "en-XA" | "ar-XA" | "te";

const SPEECH_LANGUAGE_EN: Array<[string, string]> = [
  ["quick", "Quick commands · EN"],
  ["en-US", "English (US)"],
  ["en-IN", "English (India)"],
  ["hi-IN", "हिन्दी"],
  ["hinglish", "Hinglish"],
  ["te-IN", "తెలుగు"],
  ["ta-IN", "தமிழ்"],
  ["es-ES", "Español"],
  ["fr-FR", "Français"],
  ["de-DE", "Deutsch"],
];

/** English labels stay the test contract. Other display locales rewrite the visible text. */
const SPEECH_LANGUAGE_LABELS: Record<DisplayLocale, Record<string, string>> = {
  en: Object.fromEntries(SPEECH_LANGUAGE_EN),
  "en-XA": {
    quick: "[Qüìck cömmànds · ÈN]",
    "en-US": "[Ènglîsh (ÜS)]",
    "en-IN": "[Ènglîsh (Îndîà)]",
    "hi-IN": "[Hîndî · हिन्दी]",
    hinglish: "[Hînglîsh]",
    "te-IN": "[Tèlügü · తెలుగు]",
    "ta-IN": "[Tàmîl · தமிழ்]",
    "es-ES": "[Spànîsh · Èspàñöl]",
    "fr-FR": "[Frènch · Fràñçàîs]",
    "de-DE": "[Gèrmàn · Dèütsch]",
  },
  // Layout-test catalog text, not a verified translation.
  "ar-XA": {
    quick: "أوامر سريعة · إنجليزي",
    "en-US": "الإنجليزية (أمريكا)",
    "en-IN": "الإنجليزية (الهند)",
    "hi-IN": "الهندية",
    hinglish: "هنجليش",
    "te-IN": "التيلوغوية",
    "ta-IN": "التاميلية",
    "es-ES": "الإسبانية",
    "fr-FR": "الفرنسية",
    "de-DE": "الألمانية",
  },
  te: {
    quick: "త్వరిత ఆదేశాలు · EN",
    "en-US": "ఇంగ్లీష్ (US)",
    "en-IN": "ఇంగ్లీష్ (భారతదేశం)",
    "hi-IN": "హిందీ",
    hinglish: "హింగ్లీష్",
    "te-IN": "తెలుగు",
    "ta-IN": "తమిళం",
    "es-ES": "స్పానిష్",
    "fr-FR": "ఫ్రెంచ్",
    "de-DE": "జర్మన్",
  },
};

export const SPEECH_LANGUAGES: Array<[string, string]> = SPEECH_LANGUAGE_EN.map(
  ([value, label]) => [value, label],
);

const VOICE_COPY: Record<DisplayLocale, Record<string, string>> = {
  en: {
    audioMuted: "Audio output is muted.",
    noPlaybackVoice: "No local playback voice available. Text remains readable.",
    noLanguageVoice: "No local playback voice for this language.",
    playbackInterrupted: "Playback interrupted. Text remains available.",
    synthUnavailable: "Speech synthesis unavailable in this browser.",
    playbackError: "Playback interrupted.",
    testHidden: "Open Vayu and unmute the microphone before testing.",
    micApiMissing: "Microphone API unavailable in this browser.",
    micDenied: "Microphone access denied. Check browser permissions.",
    micTestFailed: "Microphone test failed. Check device availability.",
    micMuted: "Microphone is muted in Voice settings.",
    backgroundListen: "Listening did not start because this window is in the background.",
    recognitionMissing: "Speech recognition is unavailable here. Use the keyboard.",
    micTimeout: "Microphone timeout. Try again.",
    quickNeedsEnglish:
      "Quick commands require the local English model. Select another language or type.",
    modelMissing: "The speech model for this language is not installed. Type a command.",
    wasmMissing: "Local speech recognition needs WebAssembly. Type a command or use another available speech path.",
    packConsent: "Local English speech uses browser storage. The pack is about {size} bytes and about {free} bytes are free. Allow this pack?",
    speechUnavailable: "Speech unavailable here. Type a command.",
    cloudConsent:
      "Local speech recognition is unavailable. Your browser may send audio to its speech provider. Allow this recording once?",
    micLost: "Microphone disconnected or permission revoked. Capture stopped.",
    micUnavailable: "No microphone is available. Type a command or connect a device.",
    recordLimit: "Recording limit reached. Review the draft.",
    noFinalSpeech: "No final speech detected. Check the draft.",
    noFinalTranscript: "No final transcript. Check the draft.",
    voiceUnavailable: "Voice input unavailable. Check your device or type.",
    localFailed: "Local recognition failed.",
    pairAgain: "Pair again with your engine key.",
    updateEngine: "Update Vayu to match this engine, then pair again.",
    engineUnavailable: "Engine unavailable",
    unsupportedSpeechFormat: "Unsupported speech model format",
    speechSmokeFailed: "Speech pack smoke decode failed",
    sensitiveInput:
      "That looks like a password, code or other secret, so Vayu didn’t use or save it.",
    originDenied: "This Vayu window is not an allowed engine origin.",
    sessionLimit:
      "This engine already has the maximum number of signed-in sessions. Disconnect another session, then pair again.",
    timingSuffix: " ms from last detected sound to final text",
    frameClock: "Microphone frames use a bounded buffer. Timestamps are increasing.",
    recognitionInput: "Recognition input",
  },
  "en-XA": {
    audioMuted: "[Àüdîö öütpüt îs mütèd.]",
    noPlaybackVoice: "[Nö löcàl plàybàck vöîcè àvàîlàblè. Tèxt rèmàîns rèàdàblè.]",
    noLanguageVoice: "[Nö löcàl plàybàck vöîcè för thîs làngüàgè.]",
    playbackInterrupted: "[Plàybàck întèrrüptèd. Tèxt rèmàîns àvàîlàblè.]",
    synthUnavailable: "[Spèèch synthèsîs ünàvàîlàblè în thîs bröwsèr.]",
    playbackError: "[Plàybàck întèrrüptèd.]",
    testHidden: "[Öpèn Vàÿü ànd ünmütè thè mîcröphönè bèförè tèstîng.]",
    micApiMissing: "[Mîcröphönè ÀPÎ ünàvàîlàblè în thîs bröwsèr.]",
    micDenied: "[Mîcröphönè àccèss dènîèd. Chèck bröwsèr pèrmîssîöns.]",
    micTestFailed: "[Mîcröphönè tèst fàîlèd. Chèck dèvîcè àvàîlàbîlîtÿ.]",
    micMuted: "[Mîcröphönè îs mütèd în Vöîcè sèttîngs.]",
    backgroundListen: "[Lîstènîng dîd nöt stàrt bècàüsè thîs wîndöw îs în thè bàckgröünd.]",
    recognitionMissing: "[Spèèch rècögnîtîön îs ünàvàîlàblè hèrè. Üsè thè kèÿböàrd.]",
    micTimeout: "[Mîcröphönè tîmèöüt. Trÿ àgàîn.]",
    quickNeedsEnglish:
      "[Qüìck cömmànds rèqüîrè thè löcàl Ènglîsh mödèl. Sèlèct ànöthèr làngüàgè ör tÿpè.]",
    modelMissing:
      "[Thè spèèch mödèl för thîs làngüàgè îs nöt înstàllèd. Tÿpè à cömmànd.]",
    wasmMissing:
      "[Löcàl spèèch rècögnîtîön nèèds WèbÀssèmblý. Týpè à cömmànd ör üsè ànöthèr àvàîlàblè spèèch pàth.]",
    packConsent:
      "[Löcàl Ènglîsh spèèch üsès bröwsèr störàgè. Thè pàck îs àböüt {size} býtrès ànd àböüt {free} býtrès àrè frèè. Àllöw thîs pàck?]",
    speechUnavailable: "[Spèèch ünàvàîlàblè hèrè. Tÿpè à cömmànd.]",
    cloudConsent:
      "[Löcàl spèèch rècögnîtîön îs ünàvàîlàblè. Ýöür bröwsèr màÿ sènd àüdîö tö îts spèèch prövîdèr. Àllöw thîs rècördîng öncè?]",
    micLost: "[Mîcröphönè dîscönnèctèd ör pèrmîssîön rèvökèd. Càptürè stöppèd.]",
    micUnavailable: "[Nö mîcröphönè îs àvàîlàblè. Tÿpè à cömmànd ör cönnèct à dèvîcè.]",
    recordLimit: "[Rècördîng lîmît rèàchèd. Rèvîèw thè dràft.]",
    noFinalSpeech: "[Nö fînàl spèèch dètèctèd. Chèck thè dràft.]",
    noFinalTranscript: "[Nö fînàl trànscript. Chèck thè dràft.]",
    voiceUnavailable: "[Vöîcè înpüt ünàvàîlàblè. Chèck ÿöür dèvîcè ör tÿpè.]",
    localFailed: "[Löcàl rècögnîtîön fàîlèd.]",
    pairAgain: "[Pàîr àgàîn wîth ýöür èngînè kèý.]",
    updateEngine: "[Üpdàtè Vàýü tö màtch thîs èngînè, thèn pàîr àgàîn.]",
    engineUnavailable: "[Èngînè ünàvàîlàblè]",
    unsupportedSpeechFormat: "[Ünsüppörtèd spèèch mödèl förmàt]",
    speechSmokeFailed: "[Spèèch pàck smökè dècödè fàîlèd]",
    sensitiveInput:
      "[Thàt lööks lîkè à pàsswörd, cödè ör öthèr sècrèt, sö Vàÿü dîdn’t üsè ör sàvè ìt.]",
    originDenied: "[Thîs Vàÿü wîndöw îs nöt àn àllöwèd èngînè örîgîn.]",
    sessionLimit:
      "[Thîs èngînè àlrèàdý hàs thè màxîmüm nümbèr öf sîgnèd-în sèssîöns. Dîscönnèct ànöthèr sèssîön, thèn pàîr àgàîn.]",
    timingSuffix: " [ms fröm làst dètèctèd söünd tö fînàl tèxt]",
    frameClock: "[Mîcröphönè fràmès üsè à böündèd büffèr. Tîmèstàmps àrè încrèàsîng.]",
    recognitionInput: "[Rècögnîtîön înpüt]",
  },
  // Layout-test catalog text, not a verified translation.
  "ar-XA": {
    audioMuted: "إخراج الصوت مكتوم.",
    noPlaybackVoice: "لا يوجد صوت تشغيل محلي. يبقى النص مقروءاً.",
    noLanguageVoice: "لا يوجد صوت تشغيل محلي لهذه اللغة.",
    playbackInterrupted: "انقطع التشغيل. يبقى النص متاحاً.",
    synthUnavailable: "تركيب الكلام غير متاح في هذا المتصفح.",
    playbackError: "انقطع التشغيل.",
    testHidden: "افتح Vayu وألغِ كتم الميكروفون قبل الاختبار.",
    micApiMissing: "واجهة الميكروفون غير متاحة في هذا المتصفح.",
    micDenied: "رُفض الوصول إلى الميكروفون. تحقق من أذونات المتصفح.",
    micTestFailed: "فشل اختبار الميكروفون. تحقق من توفر الجهاز.",
    micMuted: "الميكروفون مكتوم في إعدادات الصوت.",
    backgroundListen: "لم يبدأ الاستماع لأن هذه النافذة في الخلفية.",
    recognitionMissing: "التعرف على الكلام غير متاح هنا. استخدم لوحة المفاتيح.",
    micTimeout: "انتهت مهلة الميكروفون. حاول مرة أخرى.",
    quickNeedsEnglish: "الأوامر السريعة تحتاج نموذج الإنجليزية المحلي. اختر لغة أخرى أو اكتب.",
    modelMissing: "نموذج الكلام لهذه اللغة غير مثبت. اكتب أمراً.",
    wasmMissing: "التعرّف المحلي يحتاج WebAssembly. اكتب أمراً أو استخدم مسار كلام آخر متاح.",
    packConsent: "يستخدم الكلام الإنجليزي المحلي تخزين المتصفح. حجم الحزمة نحو {size} بايت ويتوفر نحو {free} بايت. هل تسمح بهذه الحزمة؟",
    speechUnavailable: "الكلام غير متاح هنا. اكتب أمراً.",
    cloudConsent:
      "التعرف المحلي على الكلام غير متاح. قد يرسل المتصفح الصوت إلى مزود الكلام. هل تسمح بهذا التسجيل مرة واحدة؟",
    micLost: "انقطع الميكروفون أو أُلغي الإذن. توقف الالتقاط.",
    micUnavailable: "لا يوجد ميكروفون متاح. اكتب أمراً أو وصّل جهازاً.",
    recordLimit: "بلغ التسجيل الحد. راجع المسودة.",
    noFinalSpeech: "لم يُكتشف كلام نهائي. تحقق من المسودة.",
    noFinalTranscript: "لا يوجد نص نهائي. تحقق من المسودة.",
    voiceUnavailable: "إدخال الصوت غير متاح. تحقق من الجهاز أو اكتب.",
    localFailed: "فشل التعرف المحلي.",
    pairAgain: "اربط مرة أخرى بمفتاح المحرك.",
    updateEngine: "حدّث Vayu ليطابق هذا المحرك، ثم اربط مرة أخرى.",
    engineUnavailable: "المحرك غير متاح",
    unsupportedSpeechFormat: "تنسيق نموذج الكلام غير مدعوم",
    speechSmokeFailed: "فشل فك ترميز فحص حزمة الكلام",
    sensitiveInput: "يبدو هذا كلمة مرور أو رمزاً أو سراً آخر، لذلك لم يستخدمه Vayu ولم يحفظه.",
    originDenied: "نافذة Vayu هذه ليست أصل محرك مسموحاً.",
    sessionLimit: "هذا المحرك لديه بالفعل الحد الأقصى من الجلسات المسجّلة. افصل جلسة أخرى ثم اربط مرة أخرى.",
    timingSuffix: " مللي ثانية من آخر صوت مكتشف إلى النص النهائي",
    frameClock: "إطارات الميكروفون تستخدم مخزناً محدوداً. الطوابع الزمنية تتزايد.",
    recognitionInput: "دخل التعرف",
  },
  te: {
    audioMuted: "ఆడియో అవుట్‌పుట్ మ్యూట్‌లో ఉంది.",
    noPlaybackVoice: "స్థానిక ప్లేబ్యాక్ వాయిస్ అందుబాటులో లేదు. వచనం చదవదగినదిగా ఉంటుంది.",
    noLanguageVoice: "ఈ భాషకు స్థానిక ప్లేబ్యాక్ వాయిస్ లేదు.",
    playbackInterrupted: "ప్లేబ్యాక్ అంతరాయం కలిగింది. వచనం అందుబాటులో ఉంటుంది.",
    synthUnavailable: "ఈ బ్రౌజర్‌లో వాక్ సంశ్లేషణ అందుబాటులో లేదు.",
    playbackError: "ప్లేబ్యాక్ అంతరాయం కలిగింది.",
    testHidden: "పరీక్షించే ముందు Vayu తెరిచి మైక్రోఫోన్ అన్‌మ్యూట్ చేయండి.",
    micApiMissing: "ఈ బ్రౌజర్‌లో మైక్రోఫోన్ API అందుబాటులో లేదు.",
    micDenied: "మైక్రోఫోన్ ప్రాప్యత నిరాకరించబడింది. బ్రౌజర్ అనుమతులను తనిఖీ చేయండి.",
    micTestFailed: "మైక్రోఫోన్ పరీక్ష విఫలమైంది. పరికరం అందుబాటులో ఉందో తనిఖీ చేయండి.",
    micMuted: "వాయిస్ సెట్టింగ్‌లలో మైక్రోఫోన్ మ్యూట్‌లో ఉంది.",
    backgroundListen: "ఈ విండో నేపథ్యంలో ఉన్నందున వినడం ప్రారంభం కాలేదు.",
    recognitionMissing: "ఇక్కడ వాక్ గుర్తింపు అందుబాటులో లేదు. కీబోర్డ్ ఉపయోగించండి.",
    micTimeout: "మైక్రోఫోన్ సమయం ముగిసింది. మళ్లీ ప్రయత్నించండి.",
    quickNeedsEnglish: "త్వరిత ఆదేశాలకు స్థానిక ఇంగ్లీష్ మోడల్ కావాలి. మరో భాషను ఎంచుకోండి లేదా టైప్ చేయండి.",
    modelMissing: "ఈ భాషకు వాక్ మోడల్ ఇన్‌స్టాల్ కాలేదు. ఆదేశాన్ని టైప్ చేయండి.",
    wasmMissing: "స్థానిక వాక్ గుర్తింపుకు WebAssembly కావాలి. ఆదేశాన్ని టైప్ చేయండి లేదా మరో అందుబాటులో ఉన్న వాక్ మార్గాన్ని ఉపయోగించండి.",
    packConsent: "స్థానిక ఇంగ్లీష్ వాక్ బ్రౌజర్ నిల్వను ఉపయోగిస్తుంది. ప్యాక్ సుమారు {size} బైట్‌లు, సుమారు {free} బైట్‌లు ఖాళీగా ఉన్నాయి. ఈ ప్యాక్‌ను అనుమతించాలా?",
    speechUnavailable: "ఇక్కడ వాక్ అందుబాటులో లేదు. ఆదేశాన్ని టైప్ చేయండి.",
    cloudConsent: "స్థానిక వాక్ గుర్తింపు అందుబాటులో లేదు. మీ బ్రౌజర్ ఆడియోను దాని వాక్ ప్రొవైడర్‌కు పంపవచ్చు. ఈ రికార్డింగ్‌ను ఒకసారి అనుమతించాలా?",
    micLost: "మైక్రోఫోన్ డిస్‌కనెక్ట్ అయింది లేదా అనుమతి రద్దయింది. సేకరణ ఆగింది.",
    micUnavailable: "మైక్రోఫోన్ అందుబాటులో లేదు. ఆదేశాన్ని టైప్ చేయండి లేదా పరికరాన్ని కనెక్ట్ చేయండి.",
    recordLimit: "రికార్డింగ్ పరిమితి చేరింది. చిత్తును సమీక్షించండి.",
    noFinalSpeech: "తుది వాక్ కనుగొనబడలేదు. చిత్తును తనిఖీ చేయండి.",
    noFinalTranscript: "తుది లిపి లేదు. చిత్తును తనిఖీ చేయండి.",
    voiceUnavailable: "వాయిస్ ఇన్‌పుట్ అందుబాటులో లేదు. మీ పరికరాన్ని తనిఖీ చేయండి లేదా టైప్ చేయండి.",
    localFailed: "స్థానిక గుర్తింపు విఫలమైంది.",
    pairAgain: "మీ ఇంజిన్ కీతో మళ్లీ జత చేయండి.",
    updateEngine: "ఈ ఇంజిన్‌కు సరిపోలేలా Vayuను నవీకరించి, తర్వాత మళ్లీ జత చేయండి.",
    engineUnavailable: "ఇంజిన్ అందుబాటులో లేదు",
    unsupportedSpeechFormat: "వాక్ నమూనా ఫార్మాట్‌కు మద్దతు లేదు",
    speechSmokeFailed: "వాక్ ప్యాక్ పొగ డీకోడ్ విఫలమైంది",
    sensitiveInput: "ఇది పాస్‌వర్డ్, కోడ్ లేదా ఇతర రహస్యంలా ఉంది, కాబట్టి Vayu దాన్ని ఉపయోగించలేదు లేదా సేవ్ చేయలేదు.",
    originDenied: "ఈ Vayu విండో అనుమతించిన ఇంజిన్ మూలం కాదు.",
    sessionLimit: "ఈ ఇంజిన్‌లో ఇప్పటికే గరిష్ట సైన్-ఇన్ సెషన్‌లు ఉన్నాయి. మరో సెషన్‌ను డిస్‌కనెక్ట్ చేసి మళ్లీ జత చేయండి.",
    timingSuffix: " చివరిగా గుర్తించిన ధ్వని నుంచి తుది వచనం వరకు ms",
    frameClock: "మైక్రోఫోన్ ఫ్రేమ్‌లు పరిమిత బఫర్‌ను ఉపయోగిస్తాయి. టైమ్‌స్టాంప్‌లు పెరుగుతున్నాయి.",
    recognitionInput: "గుర్తింపు ఇన్‌పుట్",
  },
};

/** Saved display locale. App does not pass it into useVoice. */
export function displayLocale(): DisplayLocale {
  try {
    const raw = localStorage.getItem("vayu.settings.v1");
    const parsed = raw ? (JSON.parse(raw) as { displayLocale?: string; activeAccount?: string; accounts?: Record<string, { displayLocale?: string }> }) : null;
    const scoped = parsed?.activeAccount ? parsed.accounts?.[parsed.activeAccount]?.displayLocale : undefined;
    const loc = scoped || parsed?.displayLocale || "en";
    return loc === "en-XA" || loc === "ar-XA" || loc === "te" ? loc : "en";
  } catch {
    return "en";
  }
}

function voiceText(key: string) {
  const locale = displayLocale();
  return VOICE_COPY[locale][key] || VOICE_COPY.en[key];
}

function deviceFallback(kind: "audioinput" | "audiooutput", index: number) {
  const locale = displayLocale();
  if (kind === "audioinput") {
    if (locale === "en-XA") return `[Mîcröphönè ${index}]`;
    if (locale === "ar-XA") return `الميكروفون ${index}`;
    if (locale === "te") return `మైక్రోఫోన్ ${index}`;
    return `Microphone ${index}`;
  }
  if (locale === "en-XA") return `[Spèàkèr ${index}]`;
  if (locale === "ar-XA") return `مكبر الصوت ${index}`;
  if (locale === "te") return `స్పీకర్ ${index}`;
  return `Speaker ${index}`;
}

function hideCaptureDetail(error: string) {
  return error
    .replace(/[A-Za-z]:\\[^\s]+/g, "[hidden path]")
    .replace(/\/(?:Users|home|var|tmp)\/[^\s]+/g, "[hidden path]");
}

function recognitionStopped(error: string) {
  const detail = hideCaptureDetail(error);
  const locale = displayLocale();
  if (locale === "en-XA")
    return `[Rècögnîtîön stöppèd · ${detail}. Tÿpè ör trÿ àgàîn.]`;
  if (locale === "ar-XA") return `توقف التعرف · ${detail}. اكتب أو حاول مرة أخرى.`;
  if (locale === "te") return `గుర్తింపు ఆగింది · ${detail}. టైప్ చేయండి లేదా మళ్లీ ప్రయత్నించండి.`;
  return "Recognition stopped · " + detail + ". Type or try again.";
}

function localizeSpeechDetail(detail: string) {
  if (detail === "Pair again with your engine key.") return voiceText("pairAgain");
  if (detail === "Update Vayu to match this engine, then pair again.")
    return voiceText("updateEngine");
  if (detail === "Engine unavailable") return voiceText("engineUnavailable");
  if (detail === "Unsupported speech model format") return voiceText("unsupportedSpeechFormat");
  if (detail === "Speech pack smoke decode failed") return voiceText("speechSmokeFailed");
  if (
    detail ===
    "That looks like a password, code or other secret, so Vayu didn’t use or save it."
  )
    return voiceText("sensitiveInput");
  if (detail === "This Vayu window is not an allowed engine origin.")
    return voiceText("originDenied");
  if (
    detail ===
    "This engine already has the maximum number of signed-in sessions. Disconnect another session, then pair again."
  )
    return voiceText("sessionLimit");
  return detail;
}

function speechFailed(detail: string) {
  const locale = displayLocale();
  const shown = localizeSpeechDetail(detail).replace(/\.(\]?)$/, "$1");
  if (locale === "en-XA") return `[Spèèch fàîlèd: ${shown}.]`;
  if (locale === "ar-XA") return `فشل الكلام: ${shown}.`;
  if (locale === "te") return `వాక్ విఫలమైంది: ${shown}.`;
  return `Speech failed: ${shown}.`;
}

/** App and Settings print these labels. Refresh them before that render. */
export function applySpeechLanguageLabels(locale = displayLocale()) {
  const labels = SPEECH_LANGUAGE_LABELS[locale] || SPEECH_LANGUAGE_LABELS.en;
  for (const row of SPEECH_LANGUAGES) {
    row[1] = labels[row[0]] || SPEECH_LANGUAGE_LABELS.en[row[0]];
  }
}

/** Engine packs are two-letter codes. Hinglish uses the Hindi pack. */
const SIMD_PROBE = Uint8Array.from([
  0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253, 15, 253, 98, 11,
]);

export function speechRuntime() {
  const wasm = typeof WebAssembly !== "undefined";
  let simd = false;
  if (wasm) {
    try {
      simd = WebAssembly.validate(SIMD_PROBE);
    } catch {
      simd = false;
    }
  }
  return { wasm, simd };
}

export async function removeEnglishPack() {
  if (packSession) throw new Error("The English speech pack is in use.");
  const local = await import("./local");
  local.releaseIdle();
  const packs = await import("./speechPack");
  await packs.clearSpeechPacks();
  const databases = await indexedDB.databases?.().catch(() => []);
  for (const database of databases || []) {
    if (database.name && /vosk|english/i.test(database.name)) indexedDB.deleteDatabase(database.name);
  }
  if (typeof caches !== "undefined") {
    for (const key of await caches.keys()) {
      if (/vosk|english/i.test(key)) await caches.delete(key);
    }
  }
}

let packSession = false;
export function englishPackInUse() {
  return packSession;
}

export function engineSpeechCode(lang: string) {
  if (lang === "hinglish" || lang.toLowerCase().startsWith("hi")) return "hi";
  if (lang.toLowerCase().startsWith("te")) return "te";
  if (lang === "quick" || lang.toLowerCase().startsWith("en")) return "en";
  return lang.split("-")[0];
}

/** Browser recognition locales. Hinglish is recognised as Hindi. */
export function recognitionLang(lang: string) {
  if (lang === "quick") return "en-US";
  if (lang === "hinglish") return "hi-IN";
  return lang;
}

function usesEnglishModel(lang: string) {
  return lang === "quick" || lang === "en-US" || lang === "en-IN";
}

export interface VoiceOptions {
  engineLanguages?: string[];
  /** Latest paired-engine languages. Null means capabilities are not known yet. */
  readEngineLanguages?: () => string[] | null;
  inputDeviceId?: string;
  rate?: number;
  voiceUri?: string;
  muted?: boolean;
  noiseSuppression?: boolean;
}

export function useVoice(
  draft: (s: string, final?: boolean, confidence?: number) => void,
  notice: (s: string) => void,
  options: VoiceOptions = {},
) {
  const [lang, setLangState] = useState(() => {
    try {
      return localStorage.getItem("vayu.speech.lang") || "en-US";
    } catch {
      return "en-US";
    }
  });
  const setLang = (next: string) => {
    setLangState(next);
    try {
      localStorage.setItem("vayu.speech.lang", next);
    } catch {
      // Storage unavailable; keep the in-memory language.
    }
  };
  const quick = lang === "quick";
  const [phase, set] = useState("");
  const [timing, time] = useState("");
  const [partialMs, setPartialMs] = useState<number | null>(null);
  const [finalMs, setFinalMs] = useState<number | null>(null);
  const [fallbackReady, setFallbackReady] = useState(false);
  const [decoding, setDecoding] = useState(false);
  const [captureFailed, setCaptureFailed] = useState(false);
  const [level, setLevel] = useState(0);
  const [micActive, setMicActive] = useState(false);
  const [devices, setDevices] = useState<AudioDeviceOption[]>([]);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [speechError, setSpeechError] = useState("");
  const canvas = useRef<HTMLCanvasElement>(null);
  const cleanup = useRef(() => {});
  const end = useRef(() => {});
  const endReason = useRef("");
  const [lastEnd, setLastEnd] = useState("");
  const [recognitionSession, setRecognitionSession] = useState(0);
  const [recognitionSeq, setRecognitionSeq] = useState(0);
  const [recognitionLocale, setRecognitionLocale] = useState("");
  const [engineLanguage, setEngineLanguage] = useState("");
  const [clipping, setClipping] = useState(false);
  const [captureFormat, setCaptureFormat] = useState("");
  const [recognitionFormat, setRecognitionFormat] = useState("");
  const [frameClock, setFrameClock] = useState("");
  const recognitionSessionRef = useRef(0);
  const ttsGen = useRef(0);
  const listenSeq = useRef(0);
  const shownLocale = useRef(displayLocale());
  const listenRef = useRef<() => void>(() => {});
  // App re-renders this hook when the display locale changes, then prints SPEECH_LANGUAGES.
  applySpeechLanguageLabels();

  async function refreshDevices() {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    try {
      const list = await navigator.mediaDevices.enumerateDevices();
      setDevices(
        list
          .filter((d) => d.kind === "audioinput" || d.kind === "audiooutput")
          .map((d, i) => ({
            deviceId: d.deviceId,
            kind: d.kind,
            label:
              d.label ||
              deviceFallback(d.kind === "audioinput" ? "audioinput" : "audiooutput", i + 1),
          })),
      );
    } catch {
      // Permission not yet granted or unsupported API
    }
  }

  useEffect(() => {
    void refreshDevices();
    const md = navigator.mediaDevices;
    const routeChanged = () => {
      void refreshDevices();
      if (listeningNow.current) listenRef.current();
    };
    md?.addEventListener?.("devicechange", routeChanged);
    const loadVoices = () => {
      if (window.speechSynthesis) {
        setVoices(window.speechSynthesis.getVoices().filter((v) => v.localService));
      }
    };
    loadVoices();
    window.speechSynthesis?.addEventListener?.("voiceschanged", loadVoices);
    return () => {
      md?.removeEventListener?.("devicechange", routeChanged);
      window.speechSynthesis?.removeEventListener?.("voiceschanged", loadVoices);
    };
  }, []);

  useEffect(() => {
    const next = displayLocale();
    if (shownLocale.current === next) return;
    shownLocale.current = next;
    // Unnamed inputs keep the fallback chosen at the last device scan.
    void refreshDevices();
  });

  const capturePaused = useRef(false);
  const listeningNow = useRef(false);
  listeningNow.current = phase === "Listening" || micActive;

  function stop() {
    if (!capturePaused.current && listeningNow.current) setLastEnd("manual");
    capturePaused.current = false;
    ttsGen.current += 1;
    listenSeq.current += 1;
    cleanup.current();
    window.speechSynthesis?.cancel();
    setLevel(0);
    setMicActive(false);
    setClipping(false);
    set("");
  }

  const previousInput = useRef(options.inputDeviceId);
  useEffect(() => {
    if (previousInput.current === options.inputDeviceId) return;
    previousInput.current = options.inputDeviceId;
    if (micActive) stop();
  }, [options.inputDeviceId, micActive]);

  useEffect(() => {
    const hide = () => {
      if (document.hidden) stop();
    };
    document.addEventListener("visibilitychange", hide);
    window.addEventListener("pagehide", stop);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      window.removeEventListener("pagehide", stop);
      stop();
    };
  }, []);

  useEffect(() => {
    if (options.muted) stop();
  }, [options.muted]);

  function speak(text: string) {
    stop();
    setSpeechError("");
    if (document.hidden) return;
    if (options.muted) return notice(voiceText("audioMuted"));
    const synth = window.speechSynthesis;
    if (!synth) {
      setSpeechError(voiceText("synthUnavailable"));
      return notice(voiceText("noPlaybackVoice"));
    }
    const localVoices = synth.getVoices().filter((v) => v.localService);
    const locale = recognitionLang(quick ? "en-US" : lang);
    const chosen =
      (options.voiceUri && localVoices.find((v) => v.voiceURI === options.voiceUri)) ||
      localVoices.find((v) => v.lang.split("-")[0] === locale.split("-")[0]);
    if (!chosen) {
      setSpeechError(voiceText("noLanguageVoice"));
      return notice(voiceText("noLanguageVoice"));
    }
    const gen = ++ttsGen.current;
    const parts = text
      .split(/(?<=[.!?])\s+/)
      .map((part) => part.trim())
      .filter(Boolean);
    const queue = parts.length ? parts : [text];
    const rate = Math.min(1.5, Math.max(0.75, options.rate ?? 1));
    let current: SpeechSynthesisUtterance | null = null;
    const play = (index: number) => {
      if (gen !== ttsGen.current) return;
      const u = new SpeechSynthesisUtterance(queue[index]);
      current = u;
      u.lang = locale;
      u.voice = chosen;
      u.rate = rate;
      u.onstart = () => {
        if (gen === ttsGen.current) set("Speaking");
      };
      u.onend = () => {
        if (gen !== ttsGen.current) return;
        if (index + 1 < queue.length) play(index + 1);
        else set("");
      };
      u.onerror = () => {
        if (gen === ttsGen.current) {
          set("");
          setSpeechError(voiceText("playbackError"));
          notice(voiceText("playbackInterrupted"));
        }
      };
      synth.speak(u);
    };
    cleanup.current = () => {
      if (!current) return;
      current.onstart = current.onerror = current.onend = null;
    };
    play(0);
    // Edge can start playback without firing onstart. The visible Stop control
    // depends on the Speaking phase, so enter that phase as soon as speech starts.
    if (gen === ttsGen.current) set("Speaking");
  }

  async function testMicrophone(durationMs = 3500) {
    stop();
    if (document.hidden || options.muted)
      return notice(voiceText("testHidden"));
    if (!navigator.mediaDevices?.getUserMedia) {
      return notice(voiceText("micApiMissing"));
    }
    let active = true;
    let frame = 0;
    let stream: MediaStream | undefined;
    let audio: AudioContext | undefined;
    const timeout = window.setTimeout(() => finishTest(), 30000);
    const finishTest = () => {
      if (!active) return;
      active = false;
      clearTimeout(timeout);
      cancelAnimationFrame(frame);
      stream?.getTracks().forEach((t) => t.stop());
      void audio?.close();
      setMicActive(false);
      setLevel(0);
      set("");
    };
    cleanup.current = finishTest;
    set("Testing mic");
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          ...(options.inputDeviceId ? { deviceId: { exact: options.inputDeviceId } } : {}),
          noiseSuppression: options.noiseSuppression ?? true,
          echoCancellation: true,
          autoGainControl: true,
          channelCount: 1,
        },
      });
      if (!active) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      const stopIfTrackEnded = () => {
        if (stream?.getTracks().some((track) => track.readyState !== "live"))
          finishTest();
      };
      stream.getTracks().forEach((track) => {
        track.addEventListener("ended", finishTest, { once: true });
        track.addEventListener("mute", stopIfTrackEnded);
      });
      setMicActive(true);
      void refreshDevices();
      audio = new AudioContext();
      await audio.resume();
      if (!active) return;
      const analyser = audio.createAnalyser();
      analyser.fftSize = 512;
      audio.createMediaStreamSource(stream).connect(analyser);
      const buf = new Float32Array(analyser.fftSize);
      const endAt = performance.now() + durationMs;
      const tick = () => {
        if (!active) return;
        analyser.getFloatTimeDomainData(buf);
        const rms = Math.sqrt(buf.reduce((a, x) => a + x * x, 0) / buf.length);
        setLevel(Math.min(1, rms * 5));
        stopIfTrackEnded();
        if (!active) return;
        if (performance.now() >= endAt) finishTest();
        else frame = requestAnimationFrame(tick);
      };
      tick();
    } catch (e) {
      if (!active) return;
      finishTest();
      notice(
        e instanceof DOMException && e.name === "NotAllowedError"
          ? voiceText("micDenied")
          : e instanceof DOMException && (e.name === "NotFoundError" || e.name === "NotReadableError")
            ? voiceText("micUnavailable")
            : voiceText("micTestFailed"),
      );
    }
  }

  async function listen(useFallback = false) {
    listenRef.current = () => { void listen(useFallback); };
    stop();
    setFallbackReady(false);
    setCaptureFailed(false);
    const seq = listenSeq.current;
    const live = () => seq === listenSeq.current;
    if (document.hidden) return notice(voiceText("backgroundListen"));
    if (options.muted) {
      return notice(voiceText("micMuted"));
    }
    if (!navigator.mediaDevices?.getUserMedia)
      return notice(voiceText("recognitionMissing"));
    const cancel = new AbortController();
    let active = true,
      frame = 0,
      timer = 0;
    let audio: AudioContext | undefined,
      stream: MediaStream | undefined,
      rec: Recognition | undefined;
    function finish(message = "") {
      if (!active) return;
      active = false;
      packSession = false;
      cancel.abort();
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      stream?.getTracks().forEach((track) => track.stop());
      void audio?.close();
      if (rec) {
        rec.onresult = () => {};
        rec.onerror = () => {};
        rec.onend = () => {};
        rec.abort();
      }
      setMicActive(false);
      setLevel(0);
      set("");
      setDecoding(false);
      if (message && live()) {
        setCaptureFailed(true);
        notice(message);
      }
    }
    const offerFallback = () => {
      if (live() && Provider) setFallbackReady(true);
    };
    cleanup.current = () => finish();
    set("Checking microphone");
    endReason.current = "";
    setLastEnd("");
    recognitionSessionRef.current += 1;
    setRecognitionSession(recognitionSessionRef.current);
    setRecognitionSeq(0);
    setRecognitionLocale(recognitionLang(lang));
    setEngineLanguage("");
    setClipping(false);
    setFrameClock("");
    setRecognitionFormat("");
    time("");
    setPartialMs(null);
    setFinalMs(null);
    const listenStarted = performance.now();
    let sawPartial = false;
    timer = window.setTimeout(
      () => finish(voiceText("micTimeout")),
      90000,
    );
    try {
      const packs = !useFallback && usesEnglishModel(lang) ? await import("./speechPack") : null;
      const storedBytes = packs ? await packs.storedPackBytes() : 0;
      const stored = packs ? await packs.hasVerifiedPack() : false;
      const packHead = !stored && !useFallback && usesEnglishModel(lang)
        ? await fetch("/english.tar.gz", {
            method: "HEAD",
            signal: cancel.signal,
          }).catch(() => null)
        : null;
      const installed =
        stored ||
        (!!packHead &&
          packHead.ok &&
          !packHead.headers.get("content-type")?.includes("text/html"));
      const packSize = stored ? String(storedBytes) : packHead?.headers.get("content-length") || "unknown";
      if (!active || !live()) return;
      const runtime = speechRuntime();
      const localReady = installed && runtime.wasm && runtime.simd;
      if (quick && !localReady)
        return finish(voiceText(installed ? "wasmMissing" : "quickNeedsEnglish"));
      if (localReady) {
        const estimate = await navigator.storage?.estimate?.().catch(() => null);
        const free =
          estimate?.quota != null && estimate.usage != null
            ? String(Math.max(0, estimate.quota - estimate.usage))
            : "unknown";
        if (!confirm(voiceText("packConsent").replace("{free}", free).replace("{size}", packSize))) return finish();
        packSession = true;
        set("Loading local speech");
      }
      const language = engineSpeechCode(lang);
      const offered =
        options.readEngineLanguages?.() ?? options.engineLanguages ?? null;
      // A paired engine that already offers at least one language owns the
      // missing-model report. Do not fall back to browser or stand-in recognition.
      if (
        !localReady &&
        offered &&
        offered.length > 0 &&
        !offered.includes(language)
      )
        return finish(voiceText("modelMissing"));
      let capture = null;
      try {
        capture = localReady
          ? await (await import("./local")).prepare(cancel.signal, quick)
          : !useFallback && offered?.includes(language)
            ? captureForEngine(language, cancel.signal, () => {
                if (live()) setFrameClock(voiceText("frameClock"));
              })
            : null;
      } catch (error) {
        if (!live()) return;
        offerFallback();
        throw error;
      }
      if (!Provider && !capture)
        return finish(voiceText("speechUnavailable"));
      const local =
        !!capture ||
        (await Provider?.available?.({
          langs: [recognitionLang(lang)],
          processLocally: true,
        }).catch(() => "unavailable")) === "available";
      if (!active || !live()) return;
      if (
        !local &&
        !confirm(voiceText("cloudConsent"))
      )
        return finish();
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          ...(options.inputDeviceId ? { deviceId: { exact: options.inputDeviceId } } : {}),
          noiseSuppression: options.noiseSuppression ?? true,
          echoCancellation: true,
          autoGainControl: true,
          channelCount: 1,
        },
      });
      if (!active || !live()) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      const settings = stream.getAudioTracks()[0]?.getSettings?.() ?? {};
      const rate = settings.sampleRate ? `${settings.sampleRate} Hz` : "sample rate not reported";
      const channels = settings.channelCount ? `${settings.channelCount} channel` : "channel count not reported";
      setCaptureFormat(`${rate}, ${channels}`);
      // Handle mid-capture disconnect or permission revocation (AT-020).
      // Some hosts mark a track ended without firing the event, so also watch readyState.
      let ending = false;
      const stopIfTrackEnded = () => {
        if (ending) return;
        if (stream?.getTracks().some((track) => track.readyState !== "live"))
          finish(voiceText("micLost"));
      };
      stream.getTracks().forEach((track) => {
        track.addEventListener("ended", stopIfTrackEnded);
        track.addEventListener("mute", stopIfTrackEnded);
      });
      void refreshDevices();
      setMicActive(true);
      set("Listening");
      setDecoding(true);
      clearTimeout(timer);
      timer = window.setTimeout(
        () =>
          localReady || !capture
            ? finish(voiceText("recordLimit"))
            : end.current(),
        capture && !localReady ? 40000 : 28000,
      );
      audio = new AudioContext(capture ? { sampleRate: 16000 } : {});
      await audio.resume();
      if (!active || !live()) return;
      if (capture) setRecognitionFormat(`${voiceText("recognitionInput")}: ${audio.sampleRate} Hz, 1 channel`);
      const analyser = audio.createAnalyser();
      analyser.fftSize = 1024;
      const source = audio.createMediaStreamSource(stream);
      source.connect(analyser);
      const samples = new Float32Array(analyser.fftSize);
      let last = 0,
        first = 0,
        floor = 0.006;
      let finalize = () => rec?.stop();
      function result(text: string, final: boolean, confidence?: number, language?: string) {
        if (!active || !live()) return;
        if (language) setEngineLanguage(language);
        if (text) {
          setDecoding(false);
          setRecognitionSeq((seq) => seq + 1);
          draft(text, final, confidence);
        }
        if (text && !final && !sawPartial) {
          sawPartial = true;
          setPartialMs(Math.max(0, Math.round(performance.now() - listenStarted)));
        }
        if (final) {
          setFinalMs(Math.max(0, Math.round(performance.now() - listenStarted)));
          if (last)
            time(Math.round(performance.now() - last) + voiceText("timingSuffix"));
          finish(text ? "" : voiceText("noFinalSpeech"));
        }
      }
      if (capture) {
        finalize = await capture(audio, source, result, (reason?: string) =>
          {
            offerFallback();
            finish(reason ? speechFailed(reason) : voiceText("localFailed"));
          },
          () => {
            if (live()) setFrameClock(voiceText("frameClock"));
          },
        );
      } else if (Provider) {
        rec = new Provider();
        if (local) rec.processLocally = true;
        rec.lang = recognitionLang(lang);
        rec.interimResults = true;
        rec.onresult = (e) => {
          if (!live()) return;
          const results = Array.from(e.results);
          const confidence = results.at(-1)?.[0]?.confidence;
          result(
            results
              .map((r) => r[0].transcript)
              .join(" ")
              .trim(),
            !!results.at(-1)?.isFinal,
            typeof confidence === "number" ? confidence : undefined,
          );
        };
        rec.onerror = (e) => {
          if (!live()) return;
          finish(recognitionStopped(e.error));
        };
        rec.onend = () => {
          if (!live()) return;
          finish();
        };
        rec.start();
      }
      end.current = () => {
        if (!active || ending || !live()) return;
        ending = true;
        if (endReason.current !== "silence") endReason.current = "finish";
        setLastEnd(endReason.current);
        set("Understanding");
        setDecoding(false);
        finalize();
        if (capture) stream?.getTracks().forEach((t) => t.stop());
        clearTimeout(timer);
        timer = window.setTimeout(
          () => finish(voiceText("noFinalTranscript")),
          localReady ? 20000 : capture ? 50000 : 4000,
        );
      };
      function draw() {
        if (!active || !live()) return;
        stopIfTrackEnded();
        if (!active || !live()) return;
        analyser.getFloatTimeDomainData(samples);
        const rms = Math.sqrt(
          samples.reduce((a, x) => a + x * x, 0) / samples.length,
        );
        setLevel(Math.min(1, rms * 5.2));
        if (samples.some((sample) => Math.abs(sample) >= 0.98)) setClipping(true);
        const now = performance.now();
        if (rms > Math.max(0.012, floor * 2.6)) {
          last = now;
          first ||= now;
        } else floor = 0.96 * floor + 0.04 * rms;
        if (first && now - last > 1450) {
          endReason.current = "silence";
          end.current();
        }
        const ctx = canvas.current?.getContext("2d");
        if (ctx) {
          ctx.clearRect(0, 0, 480, 70);
          ctx.fillStyle = "#27bba4";
          for (let i = 0; i < 80; i++) {
            const h = Math.min(68, 2 + Math.abs(samples[i * 12]) * 220);
            ctx.fillRect(i * 6, 35 - h / 2, 3, h);
          }
        }
        frame = requestAnimationFrame(draw);
      }
      draw();
    } catch (e) {
      if (!live()) return;
      finish(
        e instanceof DOMException && e.name === "NotAllowedError"
          ? voiceText("micDenied")
          : e instanceof DOMException && (e.name === "NotFoundError" || e.name === "NotReadableError")
            ? voiceText("micUnavailable")
            : e instanceof Error && (e.message === "Unsupported speech model format" || e.message === "Speech pack smoke decode failed")
              ? speechFailed(e.message)
              : voiceText("voiceUnavailable"),
      );
    }
  }
  return {
    lang,
    setLang,
    phase,
    level,
    micActive,
    devices,
    voices,
    speechError,
    refreshDevices,
    testMicrophone,
    canvas,
    listen,
    stop,
    end,
    speak,
    timing,
    partialMs,
    finalMs,
    fallbackReady,
    decoding,
    captureFailed,
    lastEnd,
    recognitionSession,
    recognitionSeq,
    recognitionLocale,
    engineLanguage,
    clipping,
    captureFormat,
    recognitionFormat,
    frameClock,
    pause: () => {
      if (phase === "Listening" || phase === "Testing mic" || micActive) {
        capturePaused.current = true;
        stop();
        capturePaused.current = true;
        set("Paused");
        return;
      }
      speechSynthesis.pause();
      set("Paused");
    },
    resume: () => {
      if (capturePaused.current) {
        capturePaused.current = false;
        void listen();
        return;
      }
      speechSynthesis.resume();
      set("Speaking");
    },
  };
}
