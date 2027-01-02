import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Globe,
  Info,
  Link2,
  Pin,
  RefreshCw,
  ShieldCheck,
  Square,
  XCircle,
} from "lucide-react";
import { sessionAccount, sessionAuthorization, sessionEpoch, sessionToken, vayuApi } from "../api/client";
import { displayFormatLocale } from "../i18n";
import { displayLocale } from "../voice";
import { AnswerBody, AnswerBoundary } from "./AnswerBody";
import type {
  FetchedUrlResult,
  ResearchProviderCapabilities,
  ResearchResult,
} from "../types";

type ResearchCopy = {
  groundedResearch: string;
  heading: string;
  ssrfBadge: string;
  providerAvailability: string;
  webSearchEnabled: string;
  webSearchOff: string;
  researchQuery: string;
  queryPlaceholder: string;
  researchPreset: string;
  quick: string;
  standard: string;
  deep: string;
  domainFilter: string;
  domainPlaceholder: string;
  freshnessFilter: string;
  anyDate: string;
  last30: string;
  lastYear: string;
  search: string;
  cancel: string;
  publicUrl: string;
  urlPlaceholder: string;
  reading: string;
  readUrl: string;
  urlPreview: string;
  close: string;
  answer: string;
  revision: string;
  cached: string;
  conflict: string;
  outline: string;
  note: string;
  retrievedEvidence: string;
  hideDrawer: string;
  showDrawer: string;
  resynthesize: string;
  noCitations: string;
  evidenceDrawer: string;
  opened: string;
  pinned: string;
  excluded: string;
  quarantined: string;
  published: string;
  openedAt: string;
  pin: string;
  unpin: string;
  include: string;
  exclude: string;
  source: string;
  stopNotice: string;
  unavailableNotice: string;
  queryFailed: string;
  resynthesizeFailed: string;
  urlFailed: string;
  revisionNotice: string;
  sensitiveInput: string;
  originDenied: string;
  sessionLimit: string;
  pairAgain: string;
  updateEngine: string;
  httpsRequired: string;
  engineUnavailable: string;
  providerStatusUnavailable: string;
  checkedClaims: string;
  verifiedNumbers: string;
  unverifiedNumbers: string;
  linkBlocked: string;
  sourceHost: string;
  searching: string;
  progressLabel: string;
  progressStarted: string;
  progressWaiting: string;
  progressCancelReady: string;
  searched: string;
  sourcesFound: string;
  refineSearch: string;
  searchProviders: string;
  providerConfigured: string;
  providerMissing: string;
  citations: string;
  readAnswer: string;
  copyAnswer: string;
  saveBrief: string;
  voiceTranscript: string;
  copied: string;
  copyCode: string;
  answerTable: string;
  weakEvidence: string;
  answerRecovered: string;
  researchSession: string;
  savedSources: string;
  readSource: string;
  discoveredOnly: string;
  unavailableSource: string;
  needsConfirmation: string;
  exportSources: string;
  sourceReference: string;
};

const RESEARCH_EN: ResearchCopy = {
  groundedResearch: "Grounded Research",
  heading: "Grounded live research",
  ssrfBadge: "SSRF-guarded · HTTPS only",
  providerAvailability: "Search provider availability",
  webSearchEnabled: "General web search enabled",
  webSearchOff: "General web search: not configured",
  researchQuery: "Research query",
  queryPlaceholder: "Search verified sources (e.g. Python programming language)",
  researchPreset: "Research preset",
  quick: "Quick (2)",
  standard: "Standard (4)",
  deep: "Deep (outline)",
  domainFilter: "Domain filter",
  domainPlaceholder: "Domain (e.g. wikipedia.org)",
  freshnessFilter: "Freshness filter",
  anyDate: "Any date",
  last30: "Last 30 days",
  lastYear: "Last year",
  search: "Search",
  cancel: "Cancel",
  publicUrl: "Public HTTPS URL",
  urlPlaceholder: "Or read a public HTTPS doc URL directly (e.g. https://docs.python.org/3/)",
  reading: "Reading…",
  readUrl: "Read URL",
  urlPreview: "Retrieved URL preview",
  close: "Close",
  answer: "Answer",
  revision: "rev",
  cached: "cached",
  conflict: "conflict detected",
  outline: "Outline:",
  note: "Note:",
  retrievedEvidence: "Retrieved evidence",
  hideDrawer: "Hide evidence drawer",
  showDrawer: "Show evidence drawer",
  resynthesize: "Re-synthesize",
  noCitations: "No verified citations returned.",
  evidenceDrawer: "Evidence drawer",
  opened: "opened",
  pinned: "pinned",
  excluded: "excluded",
  quarantined: "quarantined",
  published: "Published:",
  openedAt: "Opened:",
  pin: "Pin",
  unpin: "Unpin",
  include: "Include",
  exclude: "Exclude",
  source: "Source",
  stopNotice: "Stopped waiting. A late result will be ignored.",
  unavailableNotice: "Search provider unavailable. No fabricated answer generated.",
  queryFailed: "Research query failed.",
  resynthesizeFailed: "Could not re-synthesize.",
  urlFailed: "URL fetch blocked or failed.",
  revisionNotice: "Re-synthesized answer (revision {revision}).",
  sensitiveInput: "That looks like a password, code or other secret, so Vayu didn’t use or save it.",
  originDenied: "This Vayu window is not an allowed engine origin.",
  sessionLimit: "This engine already has the maximum number of signed-in sessions. Disconnect another session, then pair again.",
  pairAgain: "Pair again with your engine key.",
  updateEngine: "Update Vayu to match this engine, then pair again.",
  httpsRequired: "HTTPS required for remote pairing.",
  engineUnavailable: "Engine unavailable",
  providerStatusUnavailable: "Search provider status is unavailable.",
  checkedClaims: "Checked claims",
  verifiedNumbers: "Verified numbers",
  unverifiedNumbers: "Unverified numbers",
  linkBlocked: "Link blocked",
  sourceHost: "Host:",
  searching: "Searching",
  progressLabel: "Research progress",
  progressStarted: "Search started",
  progressWaiting: "Waiting for the research response",
  progressCancelReady: "Cancel is available",
  searched: "Searched",
  sourcesFound: "Sources found",
  refineSearch: "Refine search",
  searchProviders: "Search providers",
  providerConfigured: "configured",
  providerMissing: "not configured",
  citations: "Citations",
  readAnswer: "Read answer",
  copyAnswer: "Copy answer",
  saveBrief: "Save research brief",
  voiceTranscript: "Voice transcript",
  copied: "Copied",
  copyCode: "Copy code",
  answerTable: "Answer table",
  weakEvidence: "The sources do not fully support this answer.",
  answerRecovered: "The answer is shown as plain text after a display problem.",
  researchSession: "Research session",
  savedSources: "Saved sources. They were not requested again.",
  readSource: "Read",
  discoveredOnly: "Discovered only",
  unavailableSource: "Unavailable",
  needsConfirmation: "Needs confirmation",
  exportSources: "Export sources",
  sourceReference: "Reference",
};

const RESEARCH_COPY: Record<string, ResearchCopy> = {
  en: RESEARCH_EN,
  "en-XA": {
    groundedResearch: "[Gröündèd Rèsèàrch]",
    heading: "[Gröündèd lîvè rèsèàrch]",
    ssrfBadge: "[SSRF-güàrdèd · HTTPS önlý]",
    providerAvailability: "[Sèàrch prövîdèr àvàîlàbîlîtý]",
    webSearchEnabled: "[Gènèràl wèb sèàrch ènàblèd]",
    webSearchOff: "[Gènèràl wèb sèàrch: nöt cönfîgürèd]",
    researchQuery: "[Rèsèàrch qüèrý]",
    queryPlaceholder: "[Sèàrch vèrîfîèd söürcès (è.g. Pýthön prögràmmîng làngüàgè)]",
    researchPreset: "[Rèsèàrch prèsèt]",
    quick: "[Qüìck (2)]",
    standard: "[Stàndàrd (4)]",
    deep: "[Dèèp (öütlînè)]",
    domainFilter: "[Dömàîn fîltèr]",
    domainPlaceholder: "[Dömàîn (è.g. wîkîpèdîà.örg)]",
    freshnessFilter: "[Frèshnèss fîltèr]",
    anyDate: "[Àný dàtè]",
    last30: "[Làst 30 dàýs]",
    lastYear: "[Làst ýèàr]",
    search: "[Sèàrch nöw]",
    cancel: "[Càncèl wàît]",
    publicUrl: "[Püblîc HTTPS URL]",
    urlPlaceholder: "[Ör rèàd à püblîc HTTPS döc URL dîrèctlý]",
    reading: "[Rèàdîng…]",
    readUrl: "[Rèàd URL nöw]",
    urlPreview: "[Rètrîèvèd URL prèvîèw]",
    close: "[Clösè]",
    answer: "[Ànswèr]",
    revision: "[rèv]",
    cached: "[càchèd]",
    conflict: "[cönflîct dètèctèd]",
    outline: "[Öütlînè:]",
    note: "[Nötè:]",
    retrievedEvidence: "[Rètrîèvèd èvîdèncè]",
    hideDrawer: "[Hîdè èvîdèncè dràwèr]",
    showDrawer: "[Shöw èvîdèncè dràwèr]",
    resynthesize: "[Rè-sýnthèsîzè]",
    noCitations: "[Nö vèrîfîèd cîtàtîöns rètürnèd.]",
    evidenceDrawer: "[Èvîdèncè dràwèr]",
    opened: "[öpènèd]",
    pinned: "[pînnèd]",
    excluded: "[èxclüdèd]",
    quarantined: "[qüàràntînèd]",
    published: "[Püblîshèd:]",
    openedAt: "[Öpènèd:]",
    pin: "[Pîn]",
    unpin: "[Ünpîn]",
    include: "[Înclüdè]",
    exclude: "[Èxclüdè]",
    source: "[Söürcè]",
    stopNotice: "[Stöppèd wàîtîng. À làtè rèsült wîll bè îgnörèd.]",
    unavailableNotice: "[Sèàrch prövîdèr ünàvàîlàblè. Nö fàbrîcàtèd ànswèr gènèràtèd.]",
    queryFailed: "[Rèsèàrch qüèrý fàîlèd.]",
    resynthesizeFailed: "[Cöüld nöt rè-sýnthèsîzè.]",
    urlFailed: "[URL fètch blöckèd ör fàîlèd.]",
    revisionNotice: "[Rè-sýnthèsîzèd ànswèr (rèvîsîön {revision}).]",
    sensitiveInput: "[Thàt lööks lîkè à pàsswörd, cödè ör öthèr sècrèt, sö Vàÿü dîdn’t üsè ör sàvè ìt.]",
    originDenied: "[Thîs Vàÿü wîndöw îs nöt àn àllöwèd èngînè örîgîn.]",
    sessionLimit: "[Thîs èngînè àlrèàdý hàs thè màxîmüm nümbèr öf sîgnèd-în sèssîöns. Dîscönnèct ànöthèr sèssîön, thèn pàîr àgàîn.]",
    pairAgain: "[Pàîr àgàîn wîth ýöür èngînè kèý.]",
    updateEngine: "[Üpdàtè Vàÿü tö màtch thîs èngînè, thèn pàîr àgàîn.]",
    httpsRequired: "[HTTPS rèqüîrèd för rèmötè pàîrîng.]",
    engineUnavailable: "[Èngînè ünàvàîlàblè]",
    providerStatusUnavailable: "[Sèàrch prövîdèr stàtüs îs ünàvàîlàblè.]",
    checkedClaims: "[Chèckèd clàîms]",
    verifiedNumbers: "[Vèrîfîèd nümbèrs]",
    unverifiedNumbers: "[Ünvèrîfîèd nümbèrs]",
    linkBlocked: "[Lînk blöckèd]",
    sourceHost: "[Höst:]",
    searching: "[Sèàrchîng]",
    progressLabel: "[Rèsèàrch prögrèss]",
    progressStarted: "[Sèàrch stàrtèd]",
    progressWaiting: "[Wàîtîng för thè rèsèàrch rèspönsè]",
    progressCancelReady: "[Càncèl îs àvàîlàblè]",
    searched: "[Sèàrchèd]",
    sourcesFound: "[Söürcès föünd]",
    refineSearch: "[Rèfînè sèàrch]",
    searchProviders: "[Sèàrch prövîdèrs]",
    providerConfigured: "[cönfîgürèd]",
    providerMissing: "[nöt cönfîgürèd]",
    citations: "[Cîtàtîöns]",
    readAnswer: "[Rèàd ànswèr]",
    copyAnswer: "[Cöpý ànswèr]",
    saveBrief: "[Sàvè rèsèàrch brîèf]",
    voiceTranscript: "[Vöîcè trànscript]",
    copied: "[Cöpîèd]",
    copyCode: "[Cöpý cödè]",
    answerTable: "[Ànswèr tàblè]",
    weakEvidence: "[Thè söürcès dö nöt füllý süppört thîs ànswèr.]",
    answerRecovered: "[Thè ànswèr îs shöwn às plàîn tèxt àftèr à dîsplày pröblèm.]",
    researchSession: "[Rèsèàrch sèssîön]",
    savedSources: "[Sàvèd söürcès. Thèý wèrè nöt rèqüèstèd àgàîn.]",
    readSource: "[Rèàd]",
    discoveredOnly: "[Dîscövèrèd önlý]",
    unavailableSource: "[Ünàvàîlàblè]",
    needsConfirmation: "[Nèèds cönfîrmàtîön]",
    exportSources: "[Èxpört söürcès]",
    sourceReference: "[Rèfèrèncè]",
  },
  // Layout-test catalog text, not a verified translation.
  "ar-XA": {
    groundedResearch: "بحث موثق",
    heading: "بحث مباشر موثق",
    ssrfBadge: "محمي من SSRF · HTTPS فقط",
    providerAvailability: "توفر مزود البحث",
    webSearchEnabled: "بحث الويب العام مفعّل",
    webSearchOff: "بحث الويب العام: غير مضبوط",
    researchQuery: "استعلام البحث",
    queryPlaceholder: "ابحث في مصادر موثقة",
    researchPreset: "إعداد البحث",
    quick: "سريع (2)",
    standard: "قياسي (4)",
    deep: "عميق (مخطط)",
    domainFilter: "مرشح النطاق",
    domainPlaceholder: "النطاق",
    freshnessFilter: "مرشح الحداثة",
    anyDate: "أي تاريخ",
    last30: "آخر 30 يوماً",
    lastYear: "العام الماضي",
    search: "بحث",
    cancel: "إلغاء الانتظار",
    publicUrl: "رابط HTTPS عام",
    urlPlaceholder: "أو اقرأ رابط مستند HTTPS عام مباشرة",
    reading: "جارٍ القراءة…",
    readUrl: "قراءة الرابط",
    urlPreview: "معاينة الرابط المسترجع",
    close: "إغلاق",
    answer: "الإجابة",
    revision: "مراجعة",
    cached: "مخزن",
    conflict: "تعارض مكتشف",
    outline: "المخطط:",
    note: "ملاحظة:",
    retrievedEvidence: "الأدلة المسترجعة",
    hideDrawer: "إخفاء درج الأدلة",
    showDrawer: "إظهار درج الأدلة",
    resynthesize: "إعادة الصياغة",
    noCitations: "لم تُرجع استشهادات موثقة.",
    evidenceDrawer: "درج الأدلة",
    opened: "مفتوح",
    pinned: "مثبت",
    excluded: "مستبعد",
    quarantined: "معزول",
    published: "نُشر:",
    openedAt: "فُتح:",
    pin: "تثبيت",
    unpin: "إلغاء التثبيت",
    include: "تضمين",
    exclude: "استبعاد",
    source: "المصدر",
    stopNotice: "توقف الانتظار. سيتم تجاهل النتيجة المتأخرة.",
    unavailableNotice: "مزود البحث غير متاح. لم يتم إنشاء إجابة مختلقة.",
    queryFailed: "فشل استعلام البحث.",
    resynthesizeFailed: "تعذرت إعادة الصياغة.",
    urlFailed: "تم حظر جلب الرابط أو فشل.",
    revisionNotice: "أُعيدت صياغة الإجابة (مراجعة {revision}).",
    sensitiveInput: "يبدو هذا كلمة مرور أو رمزاً أو سراً آخر، لذلك لم يستخدمه Vayu ولم يحفظه.",
    originDenied: "نافذة Vayu هذه ليست أصل محرك مسموحاً.",
    sessionLimit: "هذا المحرك لديه بالفعل الحد الأقصى من الجلسات المسجّلة. افصل جلسة أخرى ثم اربط مرة أخرى.",
    pairAgain: "اربط مرة أخرى بمفتاح المحرك.",
    updateEngine: "حدّث Vayu ليطابق هذا المحرك، ثم اربط مرة أخرى.",
    httpsRequired: "HTTPS مطلوب للربط البعيد.",
    engineUnavailable: "المحرك غير متاح",
    providerStatusUnavailable: "حالة مزود البحث غير متاحة.",
    checkedClaims: "ادعاءات مفحوصة",
    verifiedNumbers: "أرقام موثقة",
    unverifiedNumbers: "أرقام غير موثقة",
    linkBlocked: "الرابط محظور",
    sourceHost: "المضيف:",
    searching: "جارٍ البحث",
    progressLabel: "تقدم البحث",
    progressStarted: "بدأ البحث",
    progressWaiting: "في انتظار رد البحث",
    progressCancelReady: "الإلغاء متاح",
    searched: "تم البحث",
    sourcesFound: "المصادر الموجودة",
    refineSearch: "تنقيح البحث",
    searchProviders: "مزودو البحث",
    providerConfigured: "مضبوط",
    providerMissing: "غير مضبوط",
    citations: "الاستشهادات",
    readAnswer: "اقرأ الإجابة",
    copyAnswer: "انسخ الإجابة",
    saveBrief: "احفظ ملخص البحث",
    voiceTranscript: "نص الصوت",
    copied: "تم النسخ",
    copyCode: "انسخ الرمز",
    answerTable: "جدول الإجابة",
    weakEvidence: "المصادر لا تدعم هذه الإجابة بالكامل.",
    answerRecovered: "تُعرض الإجابة كنص عادي بعد مشكلة في العرض.",
    researchSession: "جلسة البحث",
    savedSources: "مصادر محفوظة. لم يُطلب جلبها مرة أخرى.",
    readSource: "مقروء",
    discoveredOnly: "مكتشف فقط",
    unavailableSource: "غير متاح",
    needsConfirmation: "يحتاج تأكيداً",
    exportSources: "صدّر المصادر",
    sourceReference: "المرجع",
  },
  te: {
    groundedResearch: "ఆధారిత పరిశోధన",
    heading: "ఆధారిత ప్రత్యక్ష పరిశోధన",
    ssrfBadge: "SSRF రక్షణ · HTTPS మాత్రమే",
    providerAvailability: "శోధన ప్రొవైడర్ లభ్యత",
    webSearchEnabled: "సాధారణ వెబ్ శోధన ప్రారంభించబడింది",
    webSearchOff: "సాధారణ వెబ్ శోధన: కాన్ఫిగర్ కాలేదు",
    researchQuery: "పరిశోధన ప్రశ్న",
    queryPlaceholder: "ధృవీకరించిన మూలాల్లో వెతకండి (ఉదా. Python programming language)",
    researchPreset: "పరిశోధన ప్రీసెట్",
    quick: "త్వరితం (2)",
    standard: "ప్రామాణికం (4)",
    deep: "లోతైనది (అవుట్‌లైన్)",
    domainFilter: "డొమైన్ వడపోత",
    domainPlaceholder: "డొమైన్ (ఉదా. wikipedia.org)",
    freshnessFilter: "తాజాదనం వడపోత",
    anyDate: "ఏ తేదీ అయినా",
    last30: "గత 30 రోజులు",
    lastYear: "గత సంవత్సరం",
    search: "వెతకండి",
    cancel: "రద్దు చేయండి",
    publicUrl: "పబ్లిక్ HTTPS URL",
    urlPlaceholder: "లేదా పబ్లిక్ HTTPS పత్ర URLను నేరుగా చదవండి (ఉదా. https://docs.python.org/3/)",
    reading: "చదువుతోంది…",
    readUrl: "URL చదవండి",
    urlPreview: "తిరిగి పొందిన URL ప్రివ్యూ",
    close: "మూసివేయండి",
    answer: "సమాధానం",
    revision: "సవరణ",
    cached: "కాష్ చేయబడింది",
    conflict: "వైరుధ్యం కనుగొనబడింది",
    outline: "అవుట్‌లైన్:",
    note: "గమనిక:",
    retrievedEvidence: "తిరిగి పొందిన సాక్ష్యం",
    hideDrawer: "సాక్ష్య డ్రాయర్‌ను దాచండి",
    showDrawer: "సాక్ష్య డ్రాయర్‌ను చూపండి",
    resynthesize: "మళ్లీ సంశ్లేషించండి",
    noCitations: "ధృవీకరించిన ఉల్లేఖనాలు రాలేదు.",
    evidenceDrawer: "సాక్ష్య డ్రాయర్",
    opened: "తెరిచారు",
    pinned: "పిన్ చేశారు",
    excluded: "మినహాయించారు",
    quarantined: "నిలిపివేయబడింది",
    published: "ప్రచురించబడింది:",
    openedAt: "తెరిచిన సమయం:",
    pin: "పిన్",
    unpin: "అన్‌పిన్",
    include: "చేర్చండి",
    exclude: "మినహాయించండి",
    source: "మూలం",
    stopNotice: "వేచి ఉండటం ఆగింది. ఆలస్య ఫలితం విస్మరించబడుతుంది.",
    unavailableNotice: "శోధన ప్రొవైడర్ అందుబాటులో లేదు. కల్పిత సమాధానం రూపొందించబడలేదు.",
    queryFailed: "పరిశోధన ప్రశ్న విఫలమైంది.",
    resynthesizeFailed: "మళ్లీ సంశ్లేషించలేకపోయాము.",
    urlFailed: "URL తీసుకురావడం నిరోధించబడింది లేదా విఫలమైంది.",
    revisionNotice: "మళ్లీ సంశ్లేషించిన సమాధానం (సవరణ {revision}).",
    sensitiveInput: "ఇది పాస్‌వర్డ్, కోడ్ లేదా ఇతర రహస్యంలా ఉంది, కాబట్టి Vayu దాన్ని ఉపయోగించలేదు లేదా సేవ్ చేయలేదు.",
    originDenied: "ఈ Vayu విండో అనుమతించిన ఇంజిన్ మూలం కాదు.",
    sessionLimit: "ఈ ఇంజిన్‌లో ఇప్పటికే గరిష్ట సైన్-ఇన్ సెషన్‌లు ఉన్నాయి. మరో సెషన్‌ను డిస్‌కనెక్ట్ చేసి మళ్లీ జత చేయండి.",
    pairAgain: "మీ ఇంజిన్ కీతో మళ్లీ జత చేయండి.",
    updateEngine: "ఈ ఇంజిన్‌కు సరిపోలేలా Vayuను నవీకరించి, తర్వాత మళ్లీ జత చేయండి.",
    httpsRequired: "రిమోట్ జత కోసం HTTPS అవసరం.",
    engineUnavailable: "ఇంజిన్ అందుబాటులో లేదు",
    providerStatusUnavailable: "శోధన ప్రొవైడర్ స్థితి అందుబాటులో లేదు.",
    checkedClaims: "తనిఖీ చేసిన వాదనలు",
    verifiedNumbers: "ధృవీకరించిన సంఖ్యలు",
    unverifiedNumbers: "ధృవీకరించని సంఖ్యలు",
    linkBlocked: "లింక్ నిరోధించబడింది",
    sourceHost: "హోస్ట్:",
    searching: "వెతుకుతోంది",
    progressLabel: "పరిశోధన పురోగతి",
    progressStarted: "శోధన ప్రారంభమైంది",
    progressWaiting: "పరిశోధన ప్రతిస్పందన కోసం వేచి ఉంది",
    progressCancelReady: "రద్దు అందుబాటులో ఉంది",
    searched: "వెతికింది",
    sourcesFound: "కనుగొన్న మూలాలు",
    refineSearch: "శోధనను మెరుగుపరచండి",
    searchProviders: "శోధన ప్రొవైడర్‌లు",
    providerConfigured: "కాన్ఫిగర్ అయింది",
    providerMissing: "కాన్ఫిగర్ కాలేదు",
    citations: "ఉల్లేఖనాలు",
    readAnswer: "సమాధానం చదవండి",
    copyAnswer: "సమాధానం కాపీ చేయండి",
    saveBrief: "పరిశోధన సారాంశాన్ని సేవ్ చేయండి",
    voiceTranscript: "వాయిస్ లిపి",
    copied: "కాపీ అయింది",
    copyCode: "కోడ్ కాపీ చేయండి",
    answerTable: "సమాధాన పట్టిక",
    weakEvidence: "మూలాలు ఈ సమాధానాన్ని పూర్తిగా మద్దతు ఇవ్వవు.",
    answerRecovered: "ప్రదర్శన సమస్య తర్వాత సమాధానం సాధారణ వచనంగా చూపబడుతుంది.",
    researchSession: "పరిశోధన సెషన్",
    savedSources: "సేవ్ చేసిన మూలాలు. అవి మళ్లీ అభ్యర్థించబడలేదు.",
    readSource: "చదివారు",
    discoveredOnly: "కనుగొనబడింది మాత్రమే",
    unavailableSource: "అందుబాటులో లేదు",
    needsConfirmation: "నిర్ధారణ అవసరం",
    exportSources: "మూలాలను ఎగుమతి చేయండి",
    sourceReference: "సూచన",
  },
};

function researchCopy() {
  return RESEARCH_COPY[displayLocale()] || RESEARCH_EN;
}

function revisionNotice(revision: number) {
  return researchCopy().revisionNotice.replace("{revision}", String(revision));
}

const FILTER_PREFIX = "vayu.research.filters.v1.";
const ENGINE = import.meta.env.VITE_VAYU_ENGINE_URL || "http://127.0.0.1:8420";

function filterKey() {
  return `${FILTER_PREFIX}${sessionAccount() || "none"}`;
}

export function clearResearchFilters() {
  try {
    const doomed = [];
    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);
      if (key && key.startsWith(FILTER_PREFIX)) doomed.push(key);
    }
    for (const key of doomed) sessionStorage.removeItem(key);
  } catch {
    // sessionStorage unavailable
  }
}

export function safeResearchHref(url: string) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "https:" || parsed.username || parsed.password) return null;
    return parsed.href;
  } catch {
    return null;
  }
}

function retrievalLabel(status: string | undefined, copy: ResearchCopy) {
  if (status === "opened") return copy.readSource;
  if (status === "unavailable" || status === "failed" || status === "blocked") return copy.unavailableSource;
  return copy.discoveredOnly;
}

function needsConfirmation(status: string | undefined) {
  return status === "unavailable" || status === "failed" || status === "blocked" || status === "discovered";
}

function citationLine(
  item: { title: string; url: string; domain: string; source_id?: string; retrieval_status?: string; locator?: string; section?: string },
  copy: ResearchCopy,
) {
  const href = safeResearchHref(item.url);
  const reference = [item.locator, item.section].filter(Boolean).join(" · ");
  const parts = [
    item.title,
    `${copy.sourceHost} ${item.domain}`,
    href || copy.linkBlocked,
  ];
  if (reference) parts.push(`${copy.sourceReference} ${reference}`);
  if (needsConfirmation(item.retrieval_status)) parts.push(copy.needsConfirmation);
  return parts.join(" · ");
}

function researchBrief(
  result: ResearchResult,
  copy: ResearchCopy,
  excludedIds: string[],
) {
  const lines = result.evidence
    .filter((item, index) => !excludedIds.includes(item.source_id || String(index)))
    .map((item) => citationLine(item, copy));
  return `${result.answer.text}\n\n${copy.citations}\n${lines.length ? lines.join("\n") : copy.noCitations}`;
}

function formatResearchDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(displayFormatLocale(displayLocale()));
}

function isAbort(err: unknown) {
  return (
    (err instanceof DOMException && err.name === "AbortError") ||
    (err instanceof Error && err.name === "AbortError")
  );
}

function sessionEnded() {
  return new DOMException("Session ended.", "AbortError");
}

function keepSession(epoch: number) {
  if (epoch !== sessionEpoch()) throw sessionEnded();
}

function redactResearchError(message: string, secret: string) {
  let text = message.replace(/Bearer\s+\S+/gi, "Bearer [redacted]");
  if (secret) text = text.split(secret).join("[redacted]");
  return text.replace(/\b[0-9a-f]{64}\b/gi, "[redacted]");
}

function explainResearchError(code: string, secret: string) {
  const safe = redactResearchError(code, secret);
  const copy = researchCopy();
  return safe === "sensitive_input"
    ? copy.sensitiveInput
    : safe === "origin_denied"
      ? copy.originDenied
      : safe === "session_limit"
        ? copy.sessionLimit
        : safe.replaceAll("_", " ");
}

async function enginePost<T>(
  path: string,
  payload: unknown,
  signal: AbortSignal,
  timeoutMs: number,
): Promise<T> {
  const epoch = sessionEpoch();
  const credential = sessionToken();
  keepSession(epoch);
  const authorization = sessionAuthorization();
  const url = new URL(ENGINE);
  if (
    url.protocol !== "https:" &&
    !["localhost", "127.0.0.1"].includes(url.hostname)
  )
    throw new Error(researchCopy().httpsRequired);
  const response = await fetch(ENGINE + path, {
    method: "POST",
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.any([signal, AbortSignal.timeout(timeoutMs)]),
    headers: {
      "Content-Type": "application/json",
      Authorization: authorization,
      "X-Vayu-Client-Version": "0.4.0",
    },
    body: JSON.stringify(payload),
  });
  keepSession(epoch);
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    keepSession(epoch);
    throw new Error(
      response.status === 401
        ? researchCopy().pairAgain
        : response.status === 426
          ? researchCopy().updateEngine
          : explainResearchError(
              String(detail.detail || researchCopy().engineUnavailable),
              credential,
            ),
    );
  }
  const body = (await response.json()) as T;
  keepSession(epoch);
  return body;
}

async function queryResearch(
  payload: {
    query: string;
    preset: "quick" | "standard" | "deep";
    domain_filter: string;
    freshness_days?: number;
    limit: number;
  },
  signal: AbortSignal,
): Promise<ResearchResult> {
  return enginePost<ResearchResult>("/research/query", payload, signal, 60000);
}

async function fetchResearchUrl(
  target: string,
  signal: AbortSignal,
): Promise<FetchedUrlResult> {
  return enginePost<FetchedUrlResult>(
    "/research/fetch-url",
    { url: target },
    signal,
    30000,
  );
}

async function updateResearchSources(
  researchId: string,
  payload: { pin_ids?: string[]; exclude_ids?: string[] },
  signal: AbortSignal,
): Promise<ResearchResult> {
  return enginePost<ResearchResult>(
    `/research/${researchId}/sources`,
    payload,
    signal,
    30000,
  );
}

interface Props {
  initialQuery?: string;
  onNotice: (msg: string) => void;
  onSpeak: (text: string) => void;
}

export function ResearchPanel({ initialQuery = "", onNotice, onSpeak }: Props) {
  const copy = researchCopy();
  const [query, setQuery] = useState(initialQuery);
  const queryRef = useRef<HTMLInputElement>(null);
  const [preset, setPreset] = useState<"quick" | "standard" | "deep">("standard");
  const [domainFilter, setDomainFilter] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem(filterKey()) || "{}").domainFilter || "";
    } catch {
      return "";
    }
  });
  const [freshnessDays, setFreshnessDays] = useState<string>(() => {
    try {
      return JSON.parse(sessionStorage.getItem(filterKey()) || "{}").freshnessDays || "";
    } catch {
      return "";
    }
  });
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState<string[]>([]);
  const [caps, setCaps] = useState<ResearchProviderCapabilities | null>(null);
  const [capsFailed, setCapsFailed] = useState(false);
  const [result, setResult] = useState<ResearchResult | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(true);
  const [pinnedIds, setPinnedIds] = useState<string[]>([]);
  const [excludedIds, setExcludedIds] = useState<string[]>([]);
  const [directUrl, setDirectUrl] = useState("");
  const [fetchedDoc, setFetchedDoc] = useState<FetchedUrlResult | null>(null);
  const [transcript, setTranscript] = useState("");
  const [copied, setCopied] = useState(false);
  const [fetchingUrl, setFetchingUrl] = useState(false);
  const searchGen = useRef(0);
  const searchAbort = useRef<AbortController | null>(null);
  const fetchGen = useRef(0);
  const fetchAbort = useRef<AbortController | null>(null);
  const synthGen = useRef(0);
  const synthAbort = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      searchGen.current += 1;
      fetchGen.current += 1;
      synthGen.current += 1;
      searchAbort.current?.abort();
      fetchAbort.current?.abort();
      synthAbort.current?.abort();
    };
  }, []);

  useEffect(() => {
    const stop = () => cancelActive();
    window.addEventListener("vayu-stop", stop);
    return () => window.removeEventListener("vayu-stop", stop);
  });

  useEffect(() => {
    if (initialQuery) setQuery(initialQuery);
  }, [initialQuery]);

  useEffect(() => {
    vayuApi
      .researchProviders()
      .then((next) => {
        if (!next || typeof next.general_web_search_enabled !== "boolean") {
          setCaps(null);
          setCapsFailed(true);
          return;
        }
        setCaps(next);
        setCapsFailed(false);
      })
      .catch(() => setCapsFailed(true));
  }, []);

  useEffect(() => {
    try {
      sessionStorage.setItem(filterKey(), JSON.stringify({ domainFilter, freshnessDays }));
    } catch {
      // sessionStorage unavailable
    }
  }, [domainFilter, freshnessDays]);

  async function runSearch(e: React.FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q || loading) return;
    searchAbort.current?.abort();
    if (synthAbort.current) {
      synthGen.current += 1;
      synthAbort.current.abort();
      synthAbort.current = null;
    }
    const gen = ++searchGen.current;
    const abort = new AbortController();
    searchAbort.current = abort;
    setLoading(true);
    setProgress([researchCopy().progressStarted, researchCopy().progressWaiting, researchCopy().progressCancelReady]);
    try {
      const res = await queryResearch(
        {
          query: q,
          preset,
          domain_filter: domainFilter.trim(),
          ...(freshnessDays ? { freshness_days: Number(freshnessDays) } : {}),
          limit: preset === "quick" ? 2 : preset === "deep" ? 6 : 4,
        },
        abort.signal,
      );
      if (gen !== searchGen.current || abort.signal.aborted) return;
      setResult(res);
      setPinnedIds(res.pinned_source_ids || []);
      setExcludedIds(res.excluded_source_ids || []);
      setDrawerOpen(true);
      if (res.status === "unavailable") {
        onNotice(researchCopy().unavailableNotice);
      }
    } catch (err) {
      if (gen !== searchGen.current || abort.signal.aborted || isAbort(err)) return;
      onNotice(err instanceof Error ? err.message : researchCopy().queryFailed);
    } finally {
      if (gen === searchGen.current) {
        searchAbort.current = null;
        setLoading(false);
        setProgress([]);
      }
    }
  }

  async function resynthesize(nextPinned: string[], nextExcluded: string[]) {
    if (!result || searchAbort.current) return;
    synthAbort.current?.abort();
    const gen = ++synthGen.current;
    const abort = new AbortController();
    synthAbort.current = abort;
    try {
      const updated = await updateResearchSources(
        result.research_id,
        {
          pin_ids: nextPinned,
          exclude_ids: nextExcluded,
        },
        abort.signal,
      );
      if (gen !== synthGen.current || abort.signal.aborted || searchAbort.current) return;
      setResult(updated);
      setPinnedIds(updated.pinned_source_ids || nextPinned);
      setExcludedIds(updated.excluded_source_ids || nextExcluded);
      onNotice(revisionNotice(updated.revision_id || 2));
    } catch (err) {
      if (gen !== synthGen.current || abort.signal.aborted || isAbort(err)) return;
      onNotice(err instanceof Error ? err.message : researchCopy().resynthesizeFailed);
    } finally {
      if (gen === synthGen.current) synthAbort.current = null;
    }
  }

  async function handleFetchUrl(e: React.FormEvent) {
    e.preventDefault();
    const u = directUrl.trim();
    if (!u || fetchingUrl) return;
    if (!safeResearchHref(u)) {
      onNotice(researchCopy().linkBlocked);
      return;
    }
    fetchAbort.current?.abort();
    const gen = ++fetchGen.current;
    const abort = new AbortController();
    fetchAbort.current = abort;
    setFetchingUrl(true);
    try {
      const doc = await fetchResearchUrl(u, abort.signal);
      if (gen !== fetchGen.current || abort.signal.aborted) return;
      setFetchedDoc(doc);
    } catch (err) {
      if (gen !== fetchGen.current || abort.signal.aborted || isAbort(err)) return;
      onNotice(err instanceof Error ? err.message : researchCopy().urlFailed);
    } finally {
      if (gen === fetchGen.current) {
        fetchAbort.current = null;
        setFetchingUrl(false);
      }
    }
  }

  function cancelActive() {
    // Agent B stores a running research record before provider work, but
    // /research/query still returns the id only when the request finishes.
    // This wait has no in-flight id. Abort the desktop request and ignore a late
    // result. Do not post /research/{id}/cancel without that id.
    const stoppedSearch = !!searchAbort.current;
    const stoppedFetch = !!fetchAbort.current;
    const stoppedSynth = !!synthAbort.current;
    if (!stoppedSearch && !stoppedFetch && !stoppedSynth) return;
    if (stoppedSearch) {
      searchGen.current += 1;
      searchAbort.current?.abort();
      searchAbort.current = null;
      setLoading(false);
      setProgress([]);
    }
    if (stoppedFetch) {
      fetchGen.current += 1;
      fetchAbort.current?.abort();
      fetchAbort.current = null;
      setFetchingUrl(false);
    }
    if (stoppedSynth) {
      synthGen.current += 1;
      synthAbort.current?.abort();
      synthAbort.current = null;
    }
    onNotice(researchCopy().stopNotice);
  }

  return (
    <section className="vayu-card research-panel" aria-label={copy.groundedResearch}>
      <div className="row" style={{ marginBottom: 4 }}>
        <Globe aria-hidden="true" />
        <h2 style={{ margin: 0 }}>{copy.heading}</h2>
        <span className="grow" />
        <span className="badge">{copy.ssrfBadge}</span>
      </div>

      {capsFailed && !caps && (
        <div className="review-box" role="status" aria-label={copy.providerAvailability}>
          <strong>{copy.providerStatusUnavailable}</strong>
        </div>
      )}

      {caps && (
        <div className="review-box" role="status" aria-label={copy.providerAvailability}>
          <div className="row">
            <Info aria-hidden="true" />
            <strong>
              {caps.general_web_search_enabled
                ? copy.webSearchEnabled
                : copy.webSearchOff}
            </strong>
            <span className="badge">{caps.active_scope.replaceAll("_", " ")}</span>
          </div>
          {caps.limitation_notice && (
            <div className="vayu-muted" style={{ fontSize: 12, marginTop: 4 }}>
              {caps.limitation_notice}
            </div>
          )}
          {(caps.providers ?? []).length > 0 && (
            <ul aria-label={copy.searchProviders} style={{ margin: "8px 0 0", paddingLeft: 18 }}>
              {(caps.providers ?? []).map((provider) => (
                <li key={provider.id}>
                  {provider.label}: {provider.configured ? copy.providerConfigured : copy.providerMissing}
                  {" · "}
                  {provider.scope.replaceAll("_", " ")}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      <form onSubmit={runSearch} className="research-form">
        <div className="row">
          <input
            ref={queryRef}
            type="search"
            aria-label={copy.researchQuery}
            placeholder={copy.queryPlaceholder}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            required
            style={{ flex: 1 }}
          />
          <select
            aria-label={copy.researchPreset}
            value={preset}
            onChange={(e) => setPreset(e.target.value as "quick" | "standard" | "deep")}
          >
            <option value="quick">{copy.quick}</option>
            <option value="standard">{copy.standard}</option>
            <option value="deep">{copy.deep}</option>
          </select>
          <input
            type="text"
            aria-label={copy.domainFilter}
            placeholder={copy.domainPlaceholder}
            value={domainFilter}
            onChange={(e) => setDomainFilter(e.target.value)}
            style={{ width: 165 }}
          />
          <select
            aria-label={copy.freshnessFilter}
            value={freshnessDays}
            onChange={(e) => setFreshnessDays(e.target.value)}
          >
            <option value="">{copy.anyDate}</option>
            <option value="30">{copy.last30}</option>
            <option value="365">{copy.lastYear}</option>
          </select>
          <button type="submit" className="primary" disabled={loading}>
            {copy.search}
          </button>
          {loading && (
            <button type="button" onClick={cancelActive}>
              <Square aria-hidden="true" /> {copy.cancel}
            </button>
          )}
        </div>
      </form>
      {loading && (
        <>
          <p role="status">{copy.searching} {query.trim()}</p>
          <ol aria-label={copy.progressLabel}>
            {progress.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ol>
        </>
      )}

      <form onSubmit={handleFetchUrl} className="research-form" style={{ marginTop: 4 }}>
        <div className="row">
          <Link2 aria-hidden="true" />
          <input
            type="url"
            aria-label={copy.publicUrl}
            placeholder={copy.urlPlaceholder}
            value={directUrl}
            onChange={(e) => setDirectUrl(e.target.value)}
            style={{ flex: 1 }}
          />
          <button type="submit" disabled={fetchingUrl || !directUrl.trim()}>
            {fetchingUrl ? copy.reading : copy.readUrl}
          </button>
        </div>
      </form>

      {fetchedDoc && (
        <div className="review-box" aria-label={copy.urlPreview}>
          <div className="row">
            <strong>{fetchedDoc.title || fetchedDoc.url}</strong>
            <span className="badge">{fetchedDoc.retrieval_status}</span>
            <span className="grow" />
            <button type="button" onClick={() => setFetchedDoc(null)}>
              {copy.close}
            </button>
          </div>
          {fetchedDoc.error ? (
            <p className="vayu-muted">{fetchedDoc.error}</p>
          ) : (
            <p className="vayu-muted">{(fetchedDoc.main_text || "").slice(0, 320)}…</p>
          )}
        </div>
      )}

      {result && (
        <div className="research-results" style={{ marginTop: 10 }}>
          <p role="status">{copy.searched} {result.query}. {copy.sourcesFound}: {result.evidence.length}</p>
          <p role="status" aria-label={copy.researchSession}>
            {copy.researchSession} {result.research_id} · {result.status}
          </p>
          {result.cached && <p role="status">{copy.savedSources}</p>}
          <button type="button" onClick={() => queryRef.current?.focus()}>{copy.refineSearch}</button>
          <div className="review-box">
            <div className="row">
              {result.answer.grounded ? (
                <ShieldCheck aria-hidden="true" />
              ) : (
                <AlertTriangle aria-hidden="true" />
              )}
              <strong>{copy.answer}</strong>
              <span className="badge">{result.status}</span>
              <span className="badge">{copy.revision} {result.revision_id || 1}</span>
              {result.cached && <span className="badge">{copy.cached}</span>}
              {result.conflict_detected && <span className="badge">{copy.conflict}</span>}
            </div>
            <AnswerBoundary
              text={result.answer.text}
              copy={{
                copyCode: copy.copyCode,
                copied: copy.copied,
                answerTable: copy.answerTable,
                linkBlocked: copy.linkBlocked,
                answerRecovered: copy.answerRecovered,
              }}
            >
              <AnswerBody
                text={result.answer.text}
                copy={{
                  copyCode: copy.copyCode,
                  copied: copy.copied,
                  answerTable: copy.answerTable,
                  linkBlocked: copy.linkBlocked,
                  answerRecovered: copy.answerRecovered,
                }}
              />
            </AnswerBoundary>
            {!result.answer.grounded && result.answer.text && (
              <p role="status">{copy.weakEvidence}</p>
            )}
            <section aria-label={copy.citations}>
              <strong>{copy.citations}</strong>
              {result.evidence.filter((item, index) => !excludedIds.includes(item.source_id || String(index))).length === 0 ? (
                <p className="vayu-muted">{copy.noCitations}</p>
              ) : (
                <ol>
                  {result.evidence.map((item, index) => {
                    const sid = item.source_id || String(index);
                    if (excludedIds.includes(sid)) return null;
                    return (
                      <li key={`${sid}-${index}`}>
                        {citationLine(item, copy)}
                      </li>
                    );
                  })}
                </ol>
              )}
            </section>
            <div className="row">
              <button
                type="button"
                onClick={() => {
                  const spoken = researchBrief(result, copy, excludedIds);
                  setTranscript(spoken);
                  onSpeak(spoken);
                }}
              >
                {copy.readAnswer}
              </button>
              <button
                type="button"
                onClick={() => {
                  void navigator.clipboard?.writeText(researchBrief(result, copy, excludedIds)).then(() => setCopied(true));
                }}
              >
                {copy.copyAnswer}{copied ? ` · ${copy.copied}` : ""}
              </button>
              <button
                type="button"
                onClick={() => {
                  const blob = new Blob([researchBrief(result, copy, excludedIds)], { type: "text/plain" });
                  const href = URL.createObjectURL(blob);
                  const link = document.createElement("a");
                  link.href = href;
                  link.download = "vayu-research-brief.txt";
                  link.click();
                  URL.revokeObjectURL(href);
                }}
              >
                {copy.saveBrief}
              </button>
              <button
                type="button"
                onClick={() => {
                  const lines = result.evidence.map((item) => `${item.source_id || ""} · ${citationLine(item, copy)}`.replace(/^ · /, ""));
                  const blob = new Blob([`${copy.researchSession} ${result.research_id}\n${lines.join("\n")}`], { type: "text/plain" });
                  const href = URL.createObjectURL(blob);
                  const link = document.createElement("a");
                  link.href = href;
                  link.download = "vayu-research-sources.txt";
                  link.click();
                  URL.revokeObjectURL(href);
                }}
              >
                {copy.exportSources}
              </button>
            </div>
            {transcript && (
              <p role="status" aria-label={copy.voiceTranscript}>{transcript}</p>
            )}
            {result.outline && result.outline.length > 0 && (
              <div className="vayu-muted" style={{ fontSize: 12 }}>
                <strong>{copy.outline}</strong> {result.outline.join(" · ")}
              </div>
            )}
            {result.uncertainty_note && (
              <p className="vayu-muted">
                <strong>{copy.note}</strong> {result.uncertainty_note}
              </p>
            )}
            {result.answer.claim_verification && (
              <div className="vayu-muted" aria-label={copy.checkedClaims}>
                <strong>{copy.checkedClaims}</strong>
                <div>{copy.verifiedNumbers} {result.answer.claim_verification.verified_numbers.join(", ") || "—"}</div>
                <div>{copy.unverifiedNumbers} {result.answer.claim_verification.unverified_numbers.join(", ") || "—"}</div>
              </div>
            )}
          </div>

          <div className="row" style={{ marginTop: 12 }}>
            <h3 style={{ margin: 0 }}>
              {copy.retrievedEvidence} ({result.evidence.length})
            </h3>
            <span className="grow" />
            <button
              type="button"
              aria-expanded={drawerOpen}
              onClick={() => setDrawerOpen((v) => !v)}
            >
              {drawerOpen ? <ChevronUp aria-hidden="true" /> : <ChevronDown aria-hidden="true" />}
              {drawerOpen ? copy.hideDrawer : copy.showDrawer}
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => void resynthesize(pinnedIds, excludedIds)}
            >
              <RefreshCw aria-hidden="true" /> {copy.resynthesize}
            </button>
          </div>

          {drawerOpen && (
            result.evidence.length === 0 ? (
              <p className="vayu-muted">{copy.noCitations}</p>
            ) : (
              <div className="evidence-list" aria-label={copy.evidenceDrawer}>
                {result.evidence.map((ev, idx) => {
                  const sid = ev.source_id || String(idx);
                  const isPinned = pinnedIds.includes(sid);
                  const isExcluded = excludedIds.includes(sid);
                  return (
                    <article
                      key={`${sid}-${idx}`}
                      className="review-box"
                    >
                      <div className="row">
                        <strong>{ev.title}</strong>
                        <span className="grow" />
                        <span className="badge">{ev.domain}</span>
                        {ev.retrieval_status === "opened" && <span className="badge">{copy.opened}</span>}
                        <span className="badge">{retrievalLabel(ev.retrieval_status, copy)}</span>
                        {needsConfirmation(ev.retrieval_status) && <span className="badge">{copy.needsConfirmation}</span>}
                        {isPinned && <span className="badge">{copy.pinned}</span>}
                        {isExcluded && <span className="badge">{copy.excluded}</span>}
                        {ev.quarantined && <span className="badge">{copy.quarantined}</span>}
                      </div>
                      <p className="vayu-muted">{ev.snippet}</p>
                      <div className="row" style={{ fontSize: 12 }}>
                        <span>{copy.sourceHost} {ev.domain}</span>
                        <span>{copy.published} {formatResearchDate(ev.published_at)}</span>
                        {ev.retrieved_at && (
                          <span>{copy.openedAt} {new Date(ev.retrieved_at).toLocaleString()}</span>
                        )}
                        <button
                          type="button"
                          onClick={() => {
                            const nextP = isPinned
                              ? pinnedIds.filter((x) => x !== sid)
                              : [...pinnedIds, sid];
                            const nextE = excludedIds.filter((x) => x !== sid);
                            setPinnedIds(nextP);
                            setExcludedIds(nextE);
                          }}
                        >
                          <Pin aria-hidden="true" /> {isPinned ? copy.unpin : copy.pin}
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            const nextE = isExcluded
                              ? excludedIds.filter((x) => x !== sid)
                              : [...excludedIds, sid];
                            const nextP = pinnedIds.filter((x) => x !== sid);
                            setExcludedIds(nextE);
                            setPinnedIds(nextP);
                          }}
                        >
                          <XCircle aria-hidden="true" /> {isExcluded ? copy.include : copy.exclude}
                        </button>
                        <span className="grow" />
                        {(ev.locator || ev.section) && (
                          <span>{copy.sourceReference} {[ev.locator, ev.section].filter(Boolean).join(" · ")}</span>
                        )}
                        {safeResearchHref(ev.url) ? (
                          <a href={safeResearchHref(ev.url) || undefined} target="_blank" rel="noreferrer">
                            {copy.source} <ExternalLink aria-hidden="true" />
                          </a>
                        ) : (
                          <span>{copy.linkBlocked}</span>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            )
          )}
        </div>
      )}
    </section>
  );
}
