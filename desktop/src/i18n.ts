import { te } from "./locales/te";

export type DisplayLocale = "en" | "en-XA" | "ar-XA" | "te";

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
  attachFile: string;
  removeAttachment: string;
  attachmentReady: string;
  attachmentUnsupported: string;
  attachmentTooLarge: string;
  attachmentInspectFailed: string;
  reviewRecognizedText: string;
  deleteTranscript: string;
  useBrowserSpeech: string;
  speechFallbackHelp: string;
  textModelConsent: string;
  textModelDeclined: string;
  recognitionPartial: string;
  recognitionFinal: string;
  recognitionConfidence: string;
  finishDictation: string;
  cancel: string;
  approvePlan: string;
  settingsTitle: string;
  settingsPath: string;
  settingsBack: string;
  settingsBackToAssistant: string;
  conversation: string;
  openConversation: string;
  conversationSession: string;
  approvalDialog: string;
  closeApproval: string;
  reviewApproval: string;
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
  captureState: string;
  captureIdle: string;
  captureStarting: string;
  captureListening: string;
  captureDecoding: string;
  captureFinalizing: string;
  capturePaused: string;
  captureError: string;
  silencePolicy: string;
  endManual: string;
  endFinish: string;
  endSilence: string;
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
  pairingKey: string;
  pairingKeyRequired: string;
  connecting: string;
  unsavedKeyNote: string;
  speechLanguage: string;
  mixedLanguageNote: string;
  speechLanguageSelected: string;
  recognitionLanguage: string;
  engineLanguageSelected: string;
  engineLanguageNotReported: string;
  languageIdUnverified: string;
  recognitionNotPerfect: string;
  recognitionSessionLabel: string;
  recognitionSequenceLabel: string;
  localTranscriptsStay: string;
  deviceIdsHidden: string;
  sendNeedsText: string;
  sendNeedsDictationEnd: string;
  browserLocalSpeechUnavailable: string;
  homeRegion: string;
  homeRecent: string;
  homeNoRecent: string;
  runningWork: string;
  pendingApproval: string;
  resetLocalEffects: string;
  appearanceDefaults: string;
  presentationLocal: string;
  loadingDevices: string;
  loadingCapabilities: string;
  loadingHistory: string;
  loadingReminders: string;
  assistantState: string;
  stateIdle: string;
  stateListening: string;
  stateTranscribing: string;
  stateThinking: string;
  statePlanning: string;
  suggestionsFollow: string;
  recognitionPath: string;
  speechStaysLocal: string;
  transcriptStayLocal: string;
  requestKeptDraft: string;
  duplicateDeviceNote: string;
  voiceCloneRefused: string;
  voiceUnavailable: string;
  exportPreferences: string;
  preferencesExported: string;
  providerChecked: string;
  settingsScopeNote: string;
  demoPreview: string;
  suggestedNext: string;
  paletteDeviceScope: string;
  translateAction: string;
  translateTarget: string;
  translateSend: string;
  translationPreserved: string;
  actionDevice: string;
  actionDeviceDesktop: string;
  runsLocally: string;
  runsOnDevice: string;
  runsBackend: string;
  stageProposal: string;
  expectedChange: string;
  stageAccepted: string;
  stageVerified: string;
  stageUnverified: string;
  uncertainKnown: string;
  uncertainNeedsCheck: string;
  approvedParameters: string;
  approvedMismatch: string;
  deviceRevokedNotice: string;
  notifyTaskUpdates: string;
  notifyTaskUpdatesHelp: string;
  taskUpdateDone: string;
  taskUpdateBlocked: string;
  taskUpdateDecision: string;
  taskUpdatePrivate: string;
  taskUpdateDelivery: string;
  openNotifiedTask: string;
  notifiedTaskHidden: string;
  doNotDisturb: string;
  doNotDisturbHelp: string;
  muteCompletedNotices: string;
  muteBlockedNotices: string;
  muteDecisionNotices: string;
  muteFailedNotices: string;
  muteNoticeHelp: string;
  osNoticePermission: string;
  osNoticeHelp: string;
  osNoticeUnavailable: string;
  hideFloatingOrb: string;
  displayLanguageHelp: string;
  localeEnglish: string;
  localeLongStrings: string;
  localeArabicRtl: string;
  localeTelugu: string;
  rtlHelp: string;
  defaultModeHelp: string;
  revisitOnboarding: string;
  resetLocalPreferences: string;
  resetLocalConfirm: string;
  localPreferencesReset: string;
  processingLabel: string;
  processingEngine: string;
  processingModelMissing: string;
  processingVosk: string;
  processingWasmMissing: string;
  processingSimdMissing: string;
  lastUsedSpeechLanguage: string;
  engineSpeechPacks: string;
  engineSpeechPacksUnknown: string;
  clippingDetected: string;
  speechRuntime: string;
  speechRuntimeWasm: string;
  speechRuntimeNoWasm: string;
  speechRuntimeSimd: string;
  speechRuntimeNoSimd: string;
  removeEnglishPack: string;
  removeEnglishPackConfirm: string;
  removeEnglishPackDone: string;
  removeEnglishPackBusy: string;
  processingBrowser: string;
  offlineSpeechLimit: string;
  micInputHelp: string;
  systemDefault: string;
  outputDetected: string;
  outputUnavailable: string;
  outputSpeechUsesSystem: string;
  micTestHelp: string;
  sampleCommand: string;
  speechTimingOnly: string;
  privateInputHidden: string;
  captureFormat: string;
  speechIsolation: string;
  speechPackPin: string;
  downloadEnglishPack: string;
  restoreEnglishPack: string;
  speechPackReady: string;
  speechPackAbsent: string;
  speechPackFailed: string;
  speechPackCompatibility: string;
  speechPackConsent: string;
  switchControlsUnavailable: string;
  speechLangHelp: string;
  muteHelp: string;
  handsFreeHelp: string;
  handsFreeConfirm: string;
  noiseHelp: string;
  noLocalTts: string;
  localVoicesAvailable: string;
  defaultLocalVoice: string;
  playbackHelp: string;
  testPlayback: string;
  playbackSample: string;
  resetVoiceSettings: string;
  voicePreferencesReset: string;
  themeHelp: string;
  optionSystem: string;
  optionLight: string;
  optionDark: string;
  densityHelp: string;
  optionComfortable: string;
  optionCompact: string;
  textScaleHelp: string;
  scale100: string;
  scale115: string;
  scale130: string;
  scale200: string;
  highContrastHelp: string;
  reducedMotionHelp: string;
  appearanceResetNotice: string;
  resetAppearanceConfirm: string;
  resetVoiceConfirm: string;
  settingsDeviceLocal: string;
  settingsAccountMemory: string;
  floatingHelp: string;
  snapHelp: string;
  optionLeft: string;
  optionRight: string;
  alwaysOnTopNative: string;
  alwaysOnTopBrowser: string;
  resetOrbPosition: string;
  orbResetLeft: string;
  orbResetRight: string;
  aiHelp: string;
  cooldown: string;
  ready: string;
  samplesLabel: string;
  latencyConditions: string;
  sessionMeasurements: string;
  latencyUi: string;
  latencyFirstPhase: string;
  latencySpeech: string;
  latencyTts: string;
  latencyTool: string;
  latencyNotMeasured: string;
  latencyWorkflow: string;
  latencyNotProduction: string;
  latencySmallSample: string;
  latencyWindow: string;
  latencyStop: string;
  firstPartialLatency: string;
  finalTranscriptLatency: string;
  recognitionLatencyNote: string;
  recognitionBudget: string;
  recognitionBudgetHelp: string;
  recognitionOverBudget: string;
  checkConnection: string;
  statusPrefix: string;
  loadingProvider: string;
  configuredModels: string;
  modelAvailable: string;
  modelUnavailable: string;
  loadingModels: string;
  modelsUnavailable: string;
  noConfiguredModels: string;
  usageNotIncluded: string;
  createPairingChallenge: string;
  challengeFailed: string;
  accountId: string;
  singleUseChallenge: string;
  expiresLabel: string;
  deviceRevoked: string;
  deviceActive: string;
  deviceConnected: string;
  deviceDisconnected: string;
  deviceLinkHelp: string;
  lastSeen: string;
  revokeDevice: string;
  deviceRevokeConfirm: string;
  unavailable: string;
  granted: string;
  permissionRequired: string;
  privacyHelp: string;
  recordingUploadHelp: string;
  diagnosticsRedaction: string;
  memoryHelp: string;
  telemetryHelp: string;
  draftsHelp: string;
  exportDone: string;
  exportFailed: string;
  a11yHelp: string;
  shortcutFocusComposer: string;
  shortcutSubmit: string;
  shortcutEscape: string;
  shortcutToggleOrb: string;
  shortcutPalette: string;
  a11yThemeHelp: string;
  a11yDensityHelp: string;
  a11yScaleHelp: string;
  a11yContrastHelp: string;
  a11yMotionHelp: string;
  aboutBody: string;
  assetProvenance: string;
  componentStates: string;
  sampleAction: string;
  sampleDisabled: string;
  sampleField: string;
  sampleError: string;
  sampleLoading: string;
  sampleRan: string;
  diagVersion: string;
  diagEnvironment: string;
  diagRequestId: string;
  diagCheckpoints: string;
  diagMemoryEnabled: string;
  diagTelemetryOptedOut: string;
  diagTelemetryLocal: string;
  micMutedStatus: string;
  handsFreeMicOn: string;
  diagTasks: string;
  diagReminders: string;
  diagPairedDevices: string;
  secretsExposed: string;
  loadingDiagnostics: string;
  paletteAskMode: string;
  paletteNewTopic: string;
  paletteLightTheme: string;
  paletteDarkTheme: string;
  paletteOpenApp: string;
  preferenceName: string;
  preferenceValue: string;
  filterCommands: string;
  testMicrophone: string;
  skipOnboarding: string;
  palettePlanMode: string;
  paletteAgentMode: string;
  paletteResearchMode: string;
  switchTheme: string;
  openCommandPalette: string;
  toggleFloatingOrb: string;
  refresh: string;
  disconnect: string;
  agentModeGroup: string;
  liveMicActivity: string;
  micCaptureActive: string;
  commandLabel: string;
  newTopic: string;
  hidePrivatePreviews: string;
  filterTasksByStatus: string;
  searchHistory: string;
  clearHistory: string;
  showPrivatePreviews: string;
  commandPlaceholder: string;
  filterAllTasks: string;
  filterActivePending: string;
  filterCompletedTasks: string;
  clearHistoryConfirm: string;
  freshTopicNotice: string;
  privatePreviewsHidden: string;
  presentationHistoryMasked: string;
  sensitiveHistoryMasked: string;
  noCommandsYet: string;
  emptyHistoryHelp: string;
  noMatchingCommands: string;
  noMatchingHelp: string;
  onboardingWelcome: string;
  onboardingStep: string;
  onboardingSkip: string;
  onboardingTitlePrivate: string;
  onboardingBodyPrivate: string;
  onboardingTitleSpeech: string;
  onboardingBodySpeech: string;
  onboardingTitleMic: string;
  onboardingBodyMic: string;
  onboardingListening: string;
  onboardingMicLevel: string;
  onboardingTitleSample: string;
  onboardingBodySample: string;
  onboardingTrySample: string;
  onboardingWorkflow: string;
  onboardingTitleProviders: string;
  onboardingBodyProviders: string;
  onboardingProvidersUnavailable: string;
  onboardingBack: string;
  onboardingNext: string;
  onboardingFinish: string;
  nativeOrbCommand: string;
  nativeOrbSpeak: string;
  nativeOrbFinish: string;
  nativeOrbSend: string;
  nativeOrbNotPaired: string;
  nativeOrbStopListening: string;
  nativeOrbStop: string;
  nativeOrbMicOn: string;
  nativeOrbPcOn: string;
  nativeOrbOpen: string;
  nativeOrbCollapse: string;
  nativeOrbDialog: string;
  nativeOrbCancel: string;
  nativeOrbSwap: string;
  nativeOrbApprove: string;
  nativeOrbUndo: string;
  nativeOrbPairFirst: string;
  nativeOrbPlaceholder: string;
  nativeOrbChangeOrAsk: string;
  nativeOrbButton: string;
  nativeOrbExpand: string;
  nativeOrbMicActive: string;
  taskRunInAgent: string;
  taskProposedPlan: string;
  taskChooseWindow: string;
  taskReviewBefore: string;
  taskApprovalId: string;
  taskExpires: string;
  taskRecipient: string;
  taskPath: string;
  taskUpdatedRecipient: string;
  taskExactRecipient: string;
  taskUpdateReverify: string;
  taskPreviewOnly: string;
  taskSwapSides: string;
  taskEditTarget: string;
  taskWhichContact: string;
  taskStopCheckpoint: string;
  replacePendingPlan: string;
  taskOutcomeUncertain: string;
  taskVerifyState: string;
  taskReadAloud: string;
  taskCopySummary: string;
  taskCitations: string;
  taskLinkBlocked: string;
  taskVoiceTranscript: string;
  taskCopied: string;
  taskEdit: string;
  taskCorrect: string;
  taskCorrectNotice: string;
  taskBlockedPlain: string;
  taskBlockedAlternative: string;
  taskAskInstead: string;
  taskSteps: string;
  taskPutWindowsBack: string;
  taskUndo: string;
  taskUndoN: string;
  taskDeleteNote: string;
  taskIdDevice: string;
  taskRuleRisk: string;
  taskStatusPlanned: string;
  taskStatusAwaiting: string;
  taskStatusExecuting: string;
  taskStatusCompleted: string;
  taskStatusCancelled: string;
  taskStatusFailed: string;
  taskStatusBlocked: string;
  taskStatusUncertain: string;
  taskElapsed: string;
  taskSecretHidden: string;
  taskEvidence: string;
  taskApprovalExpired: string;
  taskApprovalUnbound: string;
  taskApprovalInvalidated: string;
  orbStateIdle: string;
  orbStateTranscribing: string;
  orbStateThinking: string;
  orbStatePlanning: string;
  orbStateWaiting: string;
  orbStateApplying: string;
  orbStateStopped: string;
  orbStateCompleted: string;
  orbStateFailed: string;
  orbDialog: string;
  orbMicOn: string;
  orbMute: string;
  orbUnmute: string;
  orbCollapse: string;
  orbModeSelector: string;
  orbLiveMic: string;
  orbDraft: string;
  orbPlaceholder: string;
  orbHint: string;
  orbButton: string;
  orbExpandAction: string;
  orbCollapseAction: string;
  orbMicActiveSuffix: string;
  paletteTitle: string;
  palettePlaceholder: string;
  paletteClose: string;
  paletteCommands: string;
  paletteNoMatch: string;
  paletteUnavailable: string;
  paletteCategoryMode: string;
  paletteCategoryTab: string;
  paletteCategoryWorkspace: string;
  paletteCategoryView: string;
  paletteCategoryNative: string;
  paletteStopWork: string;
  paletteTitleHint: string;
  sessionExpiredNotice: string;
  engineUnreachableNotice: string;
  requestInterruptedNotice: string;
  requestTimedOutNotice: string;
  requestAlreadyRunning: string;
  settingsLastWrite: string;
  permissionGrantConfirm: string;
  dictateListeningStatus: string;
  requestFailedNotice: string;
  enableMicNotice: string;
  secretNotSaved: string;
  replaceDraftConfirm: string;
  disconnectConfirm: string;
  signedOutUnconfirmed: string;
  modeAskNotice: string;
  modePlanNotice: string;
  modeResearchNotice: string;
  modeAgentNotice: string;
  undoStepConfirm: string;
  deletePreferenceConfirm: string;
  deleteProjectConfirm: string;
  deleteContactConfirm: string;
  wipeMemoryConfirm: string;
  checkingPc: string;
  pcControlUnavailable: string;
  grantPcControl: string;
  couldntCheckPc: string;
  chooseReminderTime: string;
  checkRemindersAfterReconnect: string;
  sensitiveSearchDisabled: string;
  enableBrowserLinks: string;
  dueNow: string;
  privateReminderAlert: string;
  dismissReminder: string;
  scheduledReminders: string;
  postponeReminder: string;
  cancelReminder: string;
  removeReminder: string;
  completedReminders: string;
  failedReminders: string;
  editReminderTime: string;
  saveReminderTime: string;
  reminderSaved: string;
  reminderMuted: string;
  reminderDelivery: string;
  latestPlan: string;
  allowedResearchHosts: string;
  noTaskActive: string;
  activityLog: string;
  presentationOrbHidden: string;
  openVayuForLink: string;
  earlierRequestWaiting: string;
  primaryNavigation: string;
  voiceAssistantLabel: string;
  restoringSessionTitle: string;
  restoringSessionHelp: string;
  encryptedMemoryTitle: string;
  wipeMemoryAction: string;
  memoryCounts: string;
  collectionPaused: string;
  fieldName: string;
  fieldValue: string;
  save: string;
  edit: string;
  delete: string;
  routinesTitle: string;
  noRoutines: string;
  securityPermissionsTitle: string;
  accountPermissionsHelp: string;
  localPermissionsHelp: string;
  permissionInventoryHelp: string;
  permissionDataSources: string;
  permissionIntegrations: string;
  permissionTools: string;
  permissionDevices: string;
  permissionScope: string;
  permissionWrites: string;
  permissionNoWrites: string;
  permissionExternal: string;
  permissionNoExternal: string;
  permissionReview: string;
  permissionReviewing: string;
  grantOs: string;
  grantBackend: string;
  grantIntegration: string;
  grantDevice: string;
  grantTaskContext: string;
  allowMic: string;
  allowCalendar: string;
  allowResearch: string;
  allowPc: string;
  allowUnknown: string;
  hardBlockedCategories: string;
  browserLinks: string;
  browserLinksHelp: string;
  calendarEventsHelp: string;
  revoked: string;
  controlThisPc: string;
  pcControlHelp: string;
  pcOn: string;
  pcOff: string;
  turnOn: string;
  turnOff: string;
  grantPcControlAbove: string;
  openFloatingControl: string;
  stopAndTurnOff: string;
  allowedApps: string;
  allowedAppsHelp: string;
  findAnApp: string;
  readingInstalledApps: string;
  installedAppsUnavailable: string;
  pcRefusedChange: string;
  pairingQr: string;
  phonesCantReach: string;
  phoneStatusUnavailable: string;
  pcStatusUnavailable: string;
  noPairedDevices: string;
  pairAPhone: string;
  phoneStepNetwork: string;
  phoneStepScan: string;
  phoneStepCode: string;
  pairingLinkCopied: string;
  couldntCopyLink: string;
  copyLink: string;
  vaultTitle: string;
  reauthFresh: string;
  reauthRequired: string;
  vaultHelp: string;
  reauthKeyLabel: string;
  reauthPlaceholder: string;
  reauthenticate: string;
  addCredentialHeading: string;
  vaultProvider: string;
  credentialLabel: string;
  credentialLabelPlaceholder: string;
  projectGroup: string;
  apiSecret: string;
  apiSecretPlaceholder: string;
  saveCredential: string;
  clear: string;
  storedCredentials: string;
  searchVault: string;
  searchLabelGroup: string;
  filterProvider: string;
  allProviders: string;
  filterStatus: string;
  allStatuses: string;
  enabled: string;
  disabled: string;
  noCredentials: string;
  hintGroup: string;
  reentryRequired: string;
  test: string;
  impact: string;
  rotate: string;
  disable: string;
  enable: string;
  revoke: string;
  revokeNamed: string;
  revokeConfirm: string;
  revokedDeleted: string;
  credentialStatus: string;
  previous: string;
  next: string;
  showingRange: string;
  rotateHeading: string;
  newRotatedSecret: string;
  newSecretValue: string;
  applyRotation: string;
  impactPreview: string;
  close: string;
  modelCatalog: string;
  configured: string;
  notConfigured: string;
  enableModel: string;
  couldNotToggleModel: string;
  spendOversight: string;
  estimate: string;
  usageLine: string;
  hardStopOn: string;
  hardStopOff: string;
  monthlyBudget: string;
  perTaskBudget: string;
  updateCaps: string;
  budgetUpdated: string;
  vaultAudit: string;
  vaultLoadFailed: string;
  vaultLoading: string;
  vaultLoaded: string;
  ownerDashboardHelp: string;
  showAdvancedInspection: string;
  hideAdvancedInspection: string;
  providerInstruction: string;
  duplicateCredential: string;
  credentialHealthy: string;
  credentialUntested: string;
  credentialExpired: string;
  credentialLimited: string;
  credentialInvalid: string;
  credentialDisabledState: string;
  credentialRevokedState: string;
  lastValidated: string;
  lastValidatedMissing: string;
  credentialRetryHint: string;
  retryCredentialSave: string;
  retryCredentialAction: string;
  couldNotUpdateCredential: string;
  reauthVerified: string;
  reauthFailed: string;
  credentialSaved: string;
  couldNotAddCredential: string;
  rotatedOverlap: string;
  rotationFailed: string;
  onlyInThisTab: string;
  ideaNote: string;
  ideaEvent: string;
  ideaRemind: string;
  ideaSearch: string;
  exampleCategoryNotes: string;
  exampleCategoryCalendar: string;
  exampleCategoryReminders: string;
  exampleCategorySearch: string;
  filterTasksByDate: string;
  filterAllDates: string;
  filterToday: string;
  filterTasksByDevice: string;
  filterAllDevices: string;
  taskReuseAnswer: string;
  taskOpenAnswer: string;
  taskOpenedAnswer: string;
  feedbackLabel: string;
  feedbackUnclear: string;
  feedbackWrong: string;
  feedbackSlow: string;
  feedbackOther: string;
  feedbackSaved: string;
  paletteFavorite: string;
  paletteUnfavorite: string;
  paletteHarmless: string;
  taskRename: string;
  taskSaveTitle: string;
  taskPin: string;
  taskUnpin: string;
  taskArchive: string;
  taskRestore: string;
  taskExport: string;
  showArchived: string;
  taskKindConversation: string;
  taskKindPlan: string;
  taskKindJob: string;
  taskCopyCode: string;
  taskAnswerTable: string;
  taskWeakEvidence: string;
  taskAnswerRecovered: string;
  modeHelpAsk: string;
  modeHelpPlan: string;
  modeHelpAgent: string;
  modeNotUpgraded: string;
  modeHelpQuick: string;
  modeHelpReview: string;
  noResearchHosts: string;
  composerMode: string;
  modeHeldNotice: string;
  modeUnavailable: string;
  shareLinkPrompt: string;
  openInNewTab: string;
  composerShortcuts: string;
  composerStatus: string;
  modelStatusUnavailable: string;
  modelStatus: string;
  deviceThisSession: string;
  browserNativeMissing: string;
  pcControlOn: string;
  pcControlOff: string;
  noMatchingSettings: string;
  capabilityUnavailable: string;
  taskRetry: string;
  taskRetryNeedsSend: string;
  taskBranch: string;
  deviceStatusUnavailable: string;
  devicePairedCount: string;
  providerStatusUnavailable: string;
  noToolsListed: string;
  composerNoPairedDevice: string;
  taskAction: string;
  taskTarget: string;
  taskPayload: string;
  taskConsequence: string;
  taskEditRequest: string;
  taskExternalConsequence: string;
  suggestionUnavailable: string;
  suggestionsNeedInventory: string;
  taskUserText: string;
  taskAssistantOutput: string;
  taskToolResults: string;
  taskNoToolResult: string;
  taskNotComplete: string;
  taskObjective: string;
  taskContext: string;
  taskExecutesOn: string;
  taskChecklist: string;
  taskProgress: string;
  taskStepReason: string;
  taskNeedsApproval: string;
  taskNeedsHardware: string;
  taskNoEstimate: string;
  stepPending: string;
  stepInProgress: string;
  stepSucceeded: string;
  stepFailed: string;
  stepCanceled: string;
  stepSkipped: string;
  stepUncertain: string;
  stepStopping: string;
  deviceListUnavailable: string;
  diagnosticsUnavailable: string;
  reminderMeta: string;
  reminderAlarm: string;
  reminderPreview: string;
  untestedDisplayLanguages: string;
  reminderPreviewTab: string;
  reminderPreviewAccount: string;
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
  attachFile: "Attach file",
  removeAttachment: "Remove attachment",
  attachmentReady: "Attachment checked in the local sandbox. File contents were not sent.",
  attachmentUnsupported: "This attachment cannot be used.",
  attachmentTooLarge: "Attachment is larger than 5 MB.",
  attachmentInspectFailed: "Attachment could not be checked.",
  reviewRecognizedText: "Review the recognized text before sending.",
  deleteTranscript: "Delete transcript",
  useBrowserSpeech: "Use browser speech recognition",
  speechFallbackHelp: "Local speech failed. The draft was kept. Browser speech asks before it starts.",
  textModelConsent: "Send this text to the Vayu engine for reasoning? This is separate from microphone audio consent.",
  textModelDeclined: "The text was not sent. The draft is still here.",
  recognitionPartial: "Partial recognition.",
  recognitionFinal: "Final recognition.",
  recognitionConfidence: "Recognizer confidence {value}.",
  finishDictation: "Finish dictation",
  cancel: "Cancel",
  approvePlan: "Approve plan",
  settingsTitle: "Settings",
  settingsPath: "Settings path",
  settingsBack: "Back to settings",
  settingsBackToAssistant: "Back to Assistant",
  conversation: "Conversation",
  openConversation: "Open conversation",
  conversationSession: "Conversation session",
  approvalDialog: "Approval required",
  closeApproval: "Close approval",
  reviewApproval: "Review approval",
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
  captureState: "Capture state",
  captureIdle: "Idle",
  captureStarting: "Starting",
  captureListening: "Listening",
  captureDecoding: "Decoding",
  captureFinalizing: "Finalizing",
  capturePaused: "Paused",
  captureError: "Error",
  silencePolicy: "After speech starts, listening ends after 1.5 seconds of silence.",
  endManual: "Dictation stopped manually.",
  endFinish: "Dictation finished manually.",
  endSilence: "Dictation ended after silence.",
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
  pairingKey: "Pairing key",
  pairingKeyRequired: "Enter a pairing key.",
  connecting: "Connecting…",
  unsavedKeyNote: "One-hour session · Key never saved by Vayu in this browser",
  speechLanguage: "Speech language",
  mixedLanguageNote: "Mixed-language text stays as typed. Recognition and translation depend on the selected language and the model.",
  speechLanguageSelected: "Speech language selected",
  recognitionLanguage: "Recognition language",
  engineLanguageSelected: "Engine selected language",
  engineLanguageNotReported: "The engine has not reported a selected language.",
  languageIdUnverified: "Language identification is not verified.",
  recognitionNotPerfect: "Recognition is not claimed to be perfect.",
  recognitionSessionLabel: "Recognition session",
  recognitionSequenceLabel: "sequence",
  localTranscriptsStay: "Local transcripts stay on this device unless you choose to synchronize them.",
  deviceIdsHidden: "Device identifiers are not shown.",
  sendNeedsText: "Send is unavailable until the command has text.",
  sendNeedsDictationEnd: "Send is unavailable while dictation is listening.",
  browserLocalSpeechUnavailable: "Local-only browser transcription is unavailable until it is tested.",
  homeRegion: "Assistant home",
  homeRecent: "Recent tasks",
  homeNoRecent: "No recent tasks.",
  runningWork: "Running work",
  pendingApproval: "Pending approval",
  resetLocalEffects: "This resets theme, density, text size, contrast, motion, voice, and other device-local preferences. Server memory stays untouched.",
  appearanceDefaults: "Defaults: theme system, density comfortable, text scale 100%.",
  presentationLocal: "Display, density, and theme stay on this device. Owner provider administration is separate.",
  loadingDevices: "Loading paired devices…",
  loadingCapabilities: "Loading capability inventory…",
  loadingHistory: "Loading conversation history…",
  loadingReminders: "Loading reminders…",
  assistantState: "Assistant state",
  stateIdle: "Idle",
  stateListening: "Listening",
  stateTranscribing: "Transcribing",
  stateThinking: "Thinking",
  statePlanning: "Planning",
  suggestionsFollow: "Suggestions follow current permissions and saved favorites.",
  recognitionPath: "Recognition path: browser speech. This window does not claim local or cloud processing unless the browser reports it.",
  speechStaysLocal: "Speech stays in this browser. Microphone audio is not sent to the engine.",
  transcriptStayLocal: "Recognized text stays in this session unless you send it. This window does not synchronize transcripts to another device.",
  requestKeptDraft: "The request did not finish. The draft stays in the command box.",
  duplicateDeviceNote: "Devices with the same name stay separate. Identifiers are not shown.",
  voiceCloneRefused: "Cloned or imitated voices are not offered.",
  voiceUnavailable: "The selected voice is not available on this device.",
  exportPreferences: "Export local preferences",
  preferencesExported: "Exported local preferences. Pairing keys and tokens are not included.",
  providerChecked: "Last provider check:",
  settingsScopeNote: "Settings use a versioned schema scoped to the signed-in account on this device.",
  demoPreview: "Demo preview. Nothing was sent to a device.",
  suggestedNext: "Suggested next actions",
  paletteDeviceScope: "This action is outside the selected device or conversation.",
  translateAction: "Translate",
  translateTarget: "Translate to",
  translateSend: "Translate request",
  translationPreserved: "Names, numbers, and links from the request were kept.",
  actionDevice: "Action device",
  actionDeviceDesktop: "This PC",
  runsLocally: "This task runs on this PC.",
  runsOnDevice: "This task runs on {device}.",
  runsBackend: "This task runs in the authorized backend.",
  stageProposal: "Action proposal",
  expectedChange: "Expected change: {change}",
  stageAccepted: "Accepted job",
  stageVerified: "Verified completion",
  stageUnverified: "Completed without verification evidence",
  uncertainKnown: "Known so far: {summary}",
  uncertainNeedsCheck: "Still needs verification before this action is sent again.",
  approvedParameters: "Approved parameters: {parameters}",
  approvedMismatch: "The running task no longer matches the approved parameters.",
  deviceRevokedNotice: "{device} was revoked. Commands stay on this PC until you choose another device.",
  notifyTaskUpdates: "Notify me about task updates",
  notifyTaskUpdatesHelp: "Shows an in-app notice when a task completes, is blocked, or needs a decision.",
  taskUpdateDone: "Task completed: {title}",
  taskUpdateBlocked: "Task blocked: {title}",
  taskUpdateDecision: "A decision is required: {title}",
  taskUpdatePrivate: "A task update is ready.",
  taskUpdateDelivery: "Shown in this app. OS delivery is not verifiable.",
  openNotifiedTask: "Open notified task",
  notifiedTaskHidden: "The notified task stays hidden while private previews are hidden.",
  doNotDisturb: "Do not disturb",
  doNotDisturbHelp: "Stops in-app task notices until you turn this off.",
  muteCompletedNotices: "Mute completion notices",
  muteBlockedNotices: "Mute blocker notices",
  muteDecisionNotices: "Mute decision notices",
  muteFailedNotices: "Mute failure notices",
  muteNoticeHelp: "A muted category stays silent. Other task notices still appear.",
  osNoticePermission: "OS notification permission",
  osNoticeHelp: "Vayu does not request notification permission. OS delivery is not verifiable.",
  osNoticeUnavailable: "unavailable",
  hideFloatingOrb: "Hide floating orb",
  displayLanguageHelp: "Independent of speech language. Pseudo-locales test wrapping & RTL.",
  localeEnglish: "English (en)",
  localeLongStrings: "Long strings test (en-XA)",
  localeArabicRtl: "Arabic RTL test (ar-XA · partial)",
  localeTelugu: "Telugu (te · తెలుగు)",
  rtlHelp: "Mirrors workspace flow for RTL languages.",
  defaultModeHelp: "Ask (read-only), Plan (proposal), or Agent (gated).",
  revisitOnboarding: "Revisit onboarding",
  resetLocalPreferences: "Reset local preferences",
  resetLocalConfirm: "Reset all device-local preferences? Server memory stays untouched.",
  localPreferencesReset: "Local preferences reset.",
  processingLabel: "Processing:",
  processingEngine: "By your paired Vayu engine. This path does not keep the recording. Browser speech, when used, asks before audio may go to its speech provider.",
  offlineSpeechLimit: "Offline transcription does not mean offline reasoning or offline text-to-speech.",
  processingModelMissing: "The speech model for this language is not installed. Type a command.",
  processingVosk: "Local Vosk WASM when model installed (browser fallback asks consent).",
  processingWasmMissing: "Local speech recognition needs WebAssembly. Typing stays available.",
  processingSimdMissing: "Local speech recognition needs SIMD. Browser speech stays available.",
  lastUsedSpeechLanguage: "Last used speech language",
  engineSpeechPacks: "Engine speech packs",
  engineSpeechPacksUnknown: "not reported",
  clippingDetected: "Input is clipping. Transcription quality is not claimed.",
  speechRuntime: "Browser speech runtime",
  speechRuntimeWasm: "WebAssembly available",
  speechRuntimeNoWasm: "WebAssembly unavailable",
  speechRuntimeSimd: "SIMD available",
  speechRuntimeNoSimd: "SIMD unavailable",
  removeEnglishPack: "Remove unused English speech pack",
  removeEnglishPackConfirm: "Remove the unused local English speech pack from this browser? It can be downloaded again later.",
  removeEnglishPackDone: "Unused English speech pack removed from this browser.",
  removeEnglishPackBusy: "The English speech pack is in use and was not removed.",
  processingBrowser: "Browser speech recognition (explicit consent required if cloud).",
  micInputHelp: "Switch input cleanly without stale streams.",
  systemDefault: "System default",
  outputDetected: "Detected outputs (routing depends on browser support).",
  outputUnavailable: "Browser does not expose output device switching.",
  outputSpeechUsesSystem: "Spoken replies use the system output. This playback path cannot choose a different device.",
  micTestHelp: "Real RMS signal meter from live input.",
  sampleCommand: "Use sample command",
  speechTimingOnly: "Speech timing is local and does not keep the transcript.",
  privateInputHidden: "Private input hidden",
  captureFormat: "Capture format",
  speechIsolation: "Local speech uses the pinned vosk-browser worker and does not require cross-origin isolation.",
  speechPackPin: "Pinned speech pack",
  downloadEnglishPack: "Download English speech pack",
  restoreEnglishPack: "Restore previous English speech pack",
  speechPackReady: "Verified English speech pack is ready.",
  speechPackAbsent: "No verified English speech pack is installed.",
  speechPackFailed: "English speech pack was rejected.",
  speechPackCompatibility: "Compatibility: vosk-browser 0.0.8 with vosk-model-small-en-us-0.15.",
  speechPackConsent: "Download the verified English speech pack? It stays on this device.",
  switchControlsUnavailable: "Switch controls are not available in this browser.",
  speechLangHelp: "Independent of display language.",
  muteHelp: "Prevents listening and spoken output immediately.",
  handsFreeHelp: "Push-to-talk is default. Hands-free shows a persistent mic indicator when active.",
  handsFreeConfirm: "Enable optional hands-free mode? Vayu still requires clicking voice to start and shows an active mic indicator.",
  noiseHelp: "Requested from OS/browser audio driver (no synthetic fake filter).",
  noLocalTts: "No local TTS voices reported by browser.",
  localVoicesAvailable: "local voice(s) available",
  defaultLocalVoice: "Default local voice",
  playbackHelp: "Applies to local speech synthesis playback.",
  testPlayback: "Test playback",
  playbackSample: "Vayu voice playback check.",
  resetVoiceSettings: "Reset voice settings",
  voicePreferencesReset: "Voice preferences reset.",
  themeHelp: "Persists per device. System follows OS changes live.",
  optionSystem: "System",
  optionLight: "Light",
  optionDark: "Dark",
  densityHelp: "Switch between comfortable and compact spacing.",
  optionComfortable: "Comfortable",
  optionCompact: "Compact",
  textScaleHelp: "Enlarge UI text without clipping actions.",
  scale100: "100%",
  scale115: "115%",
  scale130: "130%",
  scale200: "200%",
  highContrastHelp: "Strengthens borders and foreground contrast ratios.",
  reducedMotionHelp: "Disables continuous orb rings and transitions.",
  appearanceResetNotice: "Appearance reset. Privacy, voice, and permissions unchanged.",
  resetAppearanceConfirm: "Reset appearance only? Voice, privacy, and permissions stay as they are.",
  resetVoiceConfirm: "Reset voice settings only? Appearance and permissions stay as they are.",
  settingsDeviceLocal: "These preferences stay on this device. Account memory is separate.",
  settingsAccountMemory: "Durable memory is an account setting. It is not stored only on this device.",
  floatingHelp: "Draggable assistant shortcut sharing the active draft & mode.",
  snapHelp: "Dock the in-page orb to the left or right edge. Dragging near an edge also snaps.",
  optionLeft: "Left",
  optionRight: "Right",
  alwaysOnTopNative: "Keep the floating control above other windows.",
  alwaysOnTopBrowser: "Available in the Vayu app for Windows. In a browser it floats inside this page.",
  resetOrbPosition: "Reset orb position",
  orbResetLeft: "Orb position reset to the bottom left.",
  orbResetRight: "Orb position reset to the bottom right.",
  aiHelp: "Server-side credentials stay on the engine and are never bundled into this client.",
  cooldown: "Cooldown",
  ready: "Ready",
  samplesLabel: "Samples:",
  latencyConditions: "These figures are provider-check latency reported by this engine.",
  sessionMeasurements: "Session measurements",
  latencyUi: "UI response",
  latencyFirstPhase: "First phase",
  latencySpeech: "Speech recognition",
  latencyTts: "Text-to-speech start",
  latencyTool: "Verified tool completion",
  latencyNotMeasured: "Not measured this session",
  latencyWorkflow: "These figures come from commands in this window, not from an empty health check.",
  latencyNotProduction: "Loopback or this browser session is not production latency.",
  latencySmallSample: "This sample is too small for a speed guarantee.",
  latencyWindow: "This window became ready in",
  latencyStop: "Stop stays available while a command is in flight.",
  firstPartialLatency: "First partial",
  finalTranscriptLatency: "Final transcript",
  recognitionLatencyNote: "These recognition figures are from this session and are not a production benchmark.",
  recognitionBudget: "Recognition budget ms",
  recognitionBudgetHelp: "This budget is a local target. Reported p50 and p95 are this session only.",
  recognitionOverBudget: "The latest recognition sample is over the local budget.",
  checkConnection: "Check connection",
  statusPrefix: "Status",
  loadingProvider: "Loading provider status…",
  configuredModels: "Configured models",
  modelAvailable: "available",
  modelUnavailable: "unavailable",
  loadingModels: "Loading model choices…",
  modelsUnavailable: "Model choices are unavailable.",
  noConfiguredModels: "No configured model choices were returned.",
  usageNotIncluded: "API usage is not included unless the engine reports a verified plan.",
  createPairingChallenge: "Create pairing challenge",
  challengeFailed: "Could not create a code. Check the session and retry.",
  accountId: "Account ID",
  singleUseChallenge: "Single-use challenge code",
  expiresLabel: "expires",
  deviceRevoked: "Revoked",
  deviceActive: "Active",
  deviceConnected: "Connected",
  deviceDisconnected: "Disconnected",
  deviceLinkHelp: "Connected means the device is not revoked and was seen in the last 2 minutes.",
  lastSeen: "Last seen",
  revokeDevice: "Revoke",
  deviceRevokeConfirm: "Revoke {device}? That device must pair again before it can use this account.",
  unavailable: "Unavailable",
  granted: "Granted",
  permissionRequired: "Permission required",
  privacyHelp: "Only submitted text is sent to your configured engine. Raw audio is never sent to FastAPI. Notes and audit logs stay in your engine’s isolated data directory. Deleting local history does not erase notes, trash, or audit records.",
  recordingUploadHelp: "Recordings are not uploaded for telemetry, crash reports, or model improvement by default.",
  diagnosticsRedaction: "Ordinary diagnostics hide file paths, raw text, and speaker identifiers.",
  memoryHelp: "When off, Vayu refuses to save new preferences, contacts, or projects.",
  telemetryHelp: "Opt-out is on by default. Only local redacted diagnostics run.",
  draftsHelp: "Preserves text in memory if offline or interrupted.",
  exportDone: "Exported personal data JSON.",
  exportFailed: "Export failed. Check engine connection.",
  a11yHelp: "Every orb and task status exposes a text label alongside its icon. Keyboard shortcuts:",
  shortcutFocusComposer: "Focus command composer",
  shortcutSubmit: "Submit / insert newline",
  shortcutEscape: "Stop voice capture or cancel active stream",
  shortcutToggleOrb: "Toggle floating voice orb",
  shortcutPalette: "Open command palette",
  a11yThemeHelp: "Light, dark, or follow the system.",
  a11yDensityHelp: "Comfortable spacing or a tighter compact layout.",
  a11yScaleHelp: "Enlarge text on every screen, including settings and the orb.",
  a11yContrastHelp: "Strengthens text, borders, and control contrast.",
  a11yMotionHelp: "Suppress decorative motion across all surfaces.",
  aboutBody: "Vayu v0.4.0 — Private, single-owner voice & action assistant. Development candidate; open release gates documented in docs/verification.md.",
  assetProvenance: "The Vayu mark is an original wind glyph. Interface icons come from Lucide under the ISC license.",
  componentStates: "Component states",
  sampleAction: "Sample action",
  sampleDisabled: "Sample disabled",
  sampleField: "Sample field",
  sampleError: "Sample error",
  sampleLoading: "Sample loading",
  sampleRan: "Sample action ran.",
  diagVersion: "Version",
  diagEnvironment: "Environment",
  diagRequestId: "Request ID",
  diagCheckpoints: "Checkpoints healthy",
  diagMemoryEnabled: "Memory enabled",
  diagTelemetryOptedOut: "Optional telemetry: opted out",
  diagTelemetryLocal: "Optional telemetry: local diagnostics only",
  micMutedStatus: "Microphone and playback are muted.",
  handsFreeMicOn: "Hands-free microphone is on.",
  diagTasks: "Tasks",
  diagReminders: "Reminders",
  diagPairedDevices: "Active paired devices",
  secretsExposed: "Secrets exposed",
  loadingDiagnostics: "Loading diagnostics…",
  paletteAskMode: "Switch to Ask mode (read-only)",
  paletteNewTopic: "Start new topic",
  paletteLightTheme: "Switch to light theme",
  paletteDarkTheme: "Switch to dark theme",
  paletteOpenApp: "Open an app on your PC",
  preferenceName: "Preference name",
  preferenceValue: "Preference value",
  filterCommands: "Filter commands",
  testMicrophone: "Test microphone",
  skipOnboarding: "Skip onboarding",
  palettePlanMode: "Switch to Plan mode (proposals)",
  paletteAgentMode: "Switch to Agent mode (policy-gated)",
  paletteResearchMode: "Switch to Research mode (live search)",
  switchTheme: "Switch theme",
  openCommandPalette: "Open command palette",
  toggleFloatingOrb: "Toggle floating orb",
  refresh: "Refresh",
  disconnect: "Disconnect",
  agentModeGroup: "Agent mode",
  liveMicActivity: "Live microphone activity",
  micCaptureActive: "Microphone capture is active.",
  commandLabel: "Command",
  newTopic: "New topic",
  hidePrivatePreviews: "Hide private previews",
  filterTasksByStatus: "Filter tasks by status",
  searchHistory: "Search history",
  clearHistory: "Clear history",
  showPrivatePreviews: "Show private previews",
  commandPlaceholder: "Type a command",
  filterAllTasks: "All tasks",
  filterActivePending: "Active / pending",
  filterCompletedTasks: "Completed",
  clearHistoryConfirm:
    "Clear all session conversations and pending plans? Files and audit records remain.",
  freshTopicNotice: "Started a fresh topic context.",
  privatePreviewsHidden: "Private previews hidden.",
  presentationHistoryMasked:
    "Presentation mode is on, so task history stays masked.",
  sensitiveHistoryMasked: "Sensitive task history is masked on shared screens.",
  noCommandsYet: "No commands yet",
  emptyHistoryHelp:
    "Choose a suggestion above. Manage tool access in Permissions.",
  noMatchingCommands: "No matching commands",
  noMatchingHelp:
    "Clear the search or choose All tasks to see the rest of this history.",
  onboardingWelcome: "Welcome to Vayu setup",
  onboardingStep: "WELCOME · STEP {step} OF 5",
  onboardingSkip: "Skip",
  onboardingTitlePrivate: "Private, policy-gated action assistance",
  onboardingBodyPrivate:
    "Vayu helps you ask questions, review step-by-step plans, and run approved actions without touching banking, passwords, or 2FA apps. Basic text commands work immediately.",
  onboardingTitleSpeech: "Local vs. cloud speech processing",
  onboardingBodySpeech:
    "When the local English model is installed, audio stays inside this browser. If another language falls back to browser speech services, Vayu asks your permission before every recording. Microphone access is requested only when you choose voice.",
  onboardingTitleMic: "Optional microphone check",
  onboardingBodyMic:
    "Test your microphone signal live, or skip to continue with keyboard-only input.",
  onboardingListening: "Listening…",
  onboardingMicLevel: "Onboarding microphone level",
  onboardingTitleSample: "Try a safe synthetic command",
  onboardingBodySample:
    "Load a harmless preview command into the composer. You can revisit this guide anytime in Settings → General.",
  onboardingTrySample: "Try “List events”",
  onboardingWorkflow: "Example workflow: type a command, review the plan, then approve only if you want the action.",
  onboardingTitleProviders: "Provider setup",
  onboardingBodyProviders: "Provider keys stay in the engine. This screen shows whether each provider is configured and never asks for a secret.",
  onboardingProvidersUnavailable: "Provider status is unavailable.",
  onboardingBack: "Back",
  onboardingNext: "Next",
  onboardingFinish: "Finish",
  nativeOrbCommand: "Command",
  nativeOrbSpeak: "Speak",
  nativeOrbFinish: "Finish",
  nativeOrbSend: "Send",
  nativeOrbNotPaired: "Not paired",
  nativeOrbStopListening: "Stop listening",
  nativeOrbStop: "Stop",
  nativeOrbMicOn: "Mic on",
  nativeOrbPcOn: "PC control on",
  nativeOrbOpen: "Open Vayu",
  nativeOrbCollapse: "Collapse",
  nativeOrbDialog: "Vayu floating control",
  nativeOrbCancel: "Cancel",
  nativeOrbSwap: "Swap sides",
  nativeOrbApprove: "Approve",
  nativeOrbUndo: "Undo",
  nativeOrbPairFirst: "Open Vayu and pair to start.",
  nativeOrbPlaceholder: "Try: open Notepad",
  nativeOrbChangeOrAsk: "Change it or ask about it",
  nativeOrbButton:
    "Vayu, {state}{mic}. {action} the floating control. Drag or use arrow keys to move.",
  nativeOrbExpand: "Open",
  nativeOrbMicActive: ", microphone active",
  taskRunInAgent: "Run in Agent mode",
  taskProposedPlan: "Proposed plan (v{version}) · Not executed",
  taskChooseWindow: "Choose a window",
  taskReviewBefore: "Review before approval · v{version}",
  taskApprovalId: "Approval ID: {id}",
  taskExpires: " · Expires {time}",
  taskRecipient: " · Recipient: {name}",
  taskPath: " · Path: {path}",
  taskUpdatedRecipient: "Updated recipient",
  taskExactRecipient: "Exact recipient name",
  taskUpdateReverify: "Update & re-verify",
  taskPreviewOnly: "Preview only · Messaging unavailable",
  taskSwapSides: "Swap sides",
  taskEditTarget: "Edit target",
  taskWhichContact: "Which contact?",
  taskStopCheckpoint: "Stop cancels at the next safe checkpoint.",
  replacePendingPlan: "Replace the pending plan with this new request?",
  taskOutcomeUncertain: "Outcome uncertain — verify before retrying",
  taskVerifyState: "Verify current state",
  taskReadAloud: "Read aloud",
  taskCopySummary: "Copy summary",
  taskCitations: "Citations",
  taskLinkBlocked: "Link blocked",
  taskVoiceTranscript: "Voice transcript",
  taskCopied: "Copied",
  taskEdit: "Edit",
  taskCorrect: "Correct request",
  taskCorrectNotice: "Correct the request. The earlier task stays in history.",
  taskBlockedPlain: "This action was blocked and did not run.",
  taskBlockedAlternative: "You can ask for a read-only answer instead.",
  taskAskInstead: "Ask instead",
  taskSteps: "Steps ({count})",
  taskPutWindowsBack: "Put windows back",
  taskUndo: "Undo",
  taskUndoN: "Undo {n}",
  taskDeleteNote: "Delete that note",
  taskIdDevice: "Task {id} · Device: {device}",
  taskRuleRisk: "Rule: {rule} · Risk: {risk} · ID: {id}",
  taskStatusPlanned: "planned",
  taskStatusAwaiting: "awaiting confirmation",
  taskStatusExecuting: "executing",
  taskStatusCompleted: "completed",
  taskStatusCancelled: "cancelled",
  taskStatusFailed: "failed",
  taskStatusBlocked: "blocked",
  taskStatusUncertain: "uncertain",
  taskElapsed: "Elapsed {ms} ms",
  taskSecretHidden: "[hidden]",
  taskEvidence: "Evidence {id}",
  taskApprovalExpired: "This approval expired. Ask again before approving.",
  taskApprovalUnbound: "This approval is missing its binding. Ask again before approving.",
  taskApprovalInvalidated: "The previous approval no longer applies. Review the updated request.",
  orbStateIdle: "Idle",
  orbStateTranscribing: "Transcribing",
  orbStateThinking: "Thinking",
  orbStatePlanning: "Planning",
  orbStateWaiting: "Waiting for approval",
  orbStateApplying: "Applying",
  orbStateStopped: "Stopped",
  orbStateCompleted: "Completed",
  orbStateFailed: "Failed",
  orbDialog: "Vayu floating assistant",
  orbMicOn: " · Mic ON",
  orbMute: "Mute microphone",
  orbUnmute: "Unmute microphone",
  orbCollapse: "Collapse floating panel",
  orbModeSelector: "Floating mode selector",
  orbLiveMic: "Live microphone signal level",
  orbDraft: "Floating command draft",
  orbPlaceholder: "Type a {mode} command…",
  orbHint: "Stays inside this page. The Windows and Android apps float over other apps.",
  orbButton: "Vayu floating orb: {state}{mic}. Drag or use arrow keys to move, or press to {action}.",
  orbExpandAction: "expand",
  orbCollapseAction: "collapse",
  orbMicActiveSuffix: ", microphone active",
  paletteTitle: "Command palette",
  palettePlaceholder: "Jump to mode, tab, or setting… (↑↓ Enter Esc)",
  paletteClose: "Close command palette",
  paletteCommands: "Palette commands",
  paletteNoMatch: "No matching commands.",
  paletteUnavailable: "unavailable",
  paletteCategoryMode: "Mode",
  paletteCategoryTab: "Tab",
  paletteCategoryWorkspace: "Workspace",
  paletteCategoryView: "View",
  paletteCategoryNative: "Native",
  paletteStopWork: "Stop current work",
  paletteTitleHint: "Command palette (Ctrl+Shift+P)",
  sessionExpiredNotice: "Session expired. Pair again.",
  engineUnreachableNotice: "Engine unreachable. Check the connection and refresh history.",
  requestInterruptedNotice: "Request interrupted. Check history before retrying.",
  requestTimedOutNotice: "Request timed out. Check history before retrying.",
  requestAlreadyRunning: "A request is already running. Cancel it or wait for it to finish.",
  settingsLastWrite: "Settings used the latest write. This window does not merge two edits.",
  permissionGrantConfirm: "Grant {title} on this device?",
  dictateListeningStatus: "Dictate status: listening.",
  requestFailedNotice: "Request failed",
  enableMicNotice: "Enable Microphone & Voice in Permissions first.",
  secretNotSaved: "That looks like a password, code or other secret, so Vayu didn’t use or save it.",
  replaceDraftConfirm: "Replace the current draft with dictation?",
  disconnectConfirm: "Disconnect and dismiss tab reminders?",
  signedOutUnconfirmed: "Signed out here. The engine didn’t confirm, so its session ends within the hour.",
  modeAskNotice: "Ask mode: strictly read-only.",
  modePlanNotice: "Plan mode: proposals only, zero execution.",
  modeResearchNotice: "Research mode: grounded live search (read-only).",
  modeAgentNotice: "Agent mode: policy-gated execution.",
  undoStepConfirm: "Undo this step?",
  deletePreferenceConfirm: "Delete preference?",
  deleteProjectConfirm: "Delete project?",
  deleteContactConfirm: "Delete contact?",
  wipeMemoryConfirm: "Delete preferences, projects, contacts, patterns and routines?",
  checkingPc: "Checking your PC…",
  pcControlUnavailable: "PC control isn’t available.",
  grantPcControl: "Grant PC control in Permissions first.",
  couldntCheckPc: "Couldn’t check your PC. Try again.",
  chooseReminderTime: "Choose a time between one second and 24 hours.",
  checkRemindersAfterReconnect: "Check the saved reminders after reconnecting before retrying.",
  sensitiveSearchDisabled: "Sensitive searches are disabled.",
  enableBrowserLinks: "Enable browser links in Permissions first.",
  dueNow: "Due now",
  privateReminderAlert: "Private reminder alert",
  dismissReminder: "Dismiss",
  scheduledReminders: "Scheduled reminders",
  postponeReminder: "Postpone 10 min",
  cancelReminder: "Cancel reminder",
  removeReminder: "Remove",
  completedReminders: "Completed reminders",
  failedReminders: "Failed reminder delivery",
  editReminderTime: "New reminder time",
  saveReminderTime: "Save reminder time",
  reminderSaved: "Saved by the engine. This window does not keep a cloud timer if the engine stops.",
  reminderMuted: "Reminder sound is muted.",
  reminderDelivery: "Delivery",
  latestPlan: "Latest plan",
  allowedResearchHosts: "Allowed research hosts:",
  noTaskActive: "No task active.",
  activityLog: "Activity log",
  presentationOrbHidden: "Private preview hidden during presentation.",
  openVayuForLink: "Open Vayu to review this link.",
  earlierRequestWaiting: "An earlier request is waiting. Open Vayu to review it.",
  primaryNavigation: "Primary navigation",
  voiceAssistantLabel: "VOICE ASSISTANT",
  restoringSessionTitle: "Restoring this PC session",
  restoringSessionHelp: "Checking the saved session. The pairing key is not stored.",
  encryptedMemoryTitle: "Encrypted Memory",
  wipeMemoryAction: "Wipe Memory",
  memoryCounts: "Preferences: {preferences} · Contacts: {contacts} · Projects: {projects}",
  collectionPaused: " · Collection paused",
  fieldName: "Name",
  fieldValue: "Value",
  save: "Save",
  edit: "Edit",
  delete: "Delete",
  routinesTitle: "Routines",
  noRoutines: "No routines configured yet.",
  securityPermissionsTitle: "Security & Granular Permissions",
  accountPermissionsHelp: "These account permissions are stored by the engine.",
  localPermissionsHelp: "Local PC control is a device permission. It is separate from account permissions.",
  permissionInventoryHelp: "Each permission is listed on its own. Review shows the scope without changing the grant.",
  permissionDataSources: "Data sources",
  permissionIntegrations: "Integrations",
  permissionTools: "Tools",
  permissionDevices: "Device permissions",
  permissionScope: "Scope: {scope}",
  permissionWrites: "Includes writes",
  permissionNoWrites: "Does not include writes",
  permissionExternal: "Includes external communication",
  permissionNoExternal: "Does not include external communication",
  permissionReview: "Review {title}",
  permissionReviewing: "Reviewing {title}. Scope: {scope}.",
  grantOs: "Granted by the operating system or this device",
  grantBackend: "Granted by the backend",
  grantIntegration: "Granted by an integration",
  grantDevice: "Granted for this device",
  grantTaskContext: "Current task context: {context}",
  allowMic: "Captures microphone audio on this device.",
  allowCalendar: "Reads and writes Vayu calendar events and reminders.",
  allowResearch: "Sends a research query to an external search provider.",
  allowPc: "Allows approved actions on this PC.",
  allowUnknown: "The engine did not list what this scope allows.",
  hardBlockedCategories: "Hard-blocked categories:",
  browserLinks: "Browser links",
  browserLinksHelp: "Review search, Maps, Calendar or YouTube links before opening.",
  calendarEventsHelp: "Durable Vayu calendar & reminders (encrypted checkpoints).",
  revoked: "Revoked",
  controlThisPc: "Control this PC",
  pcControlHelp: "While this is on, approved commands from your paired devices run here. It turns off when Vayu closes. Press {stopKey} to stop at any time, or Escape while an action runs.",
  pcOn: "On",
  pcOff: "Off",
  turnOn: "Turn on",
  turnOff: "Turn off",
  grantPcControlAbove: "Grant PC control above before turning this on.",
  openFloatingControl: "Open the floating control",
  stopAndTurnOff: "Stop and turn off",
  allowedApps: "Allowed apps",
  allowedAppsHelp: "Vayu can only open and control the apps you allow here.",
  findAnApp: "Find an app",
  readingInstalledApps: "Reading installed apps…",
  installedAppsUnavailable: "Installed apps are unavailable.",
  pcRefusedChange: "This PC refused the change.",
  pairingQr: "Pairing QR code for your phone",
  phonesCantReach: "Phones can’t reach this engine yet. Restart it with the --lan option to pair one.",
  phoneStatusUnavailable: "Phone pairing status is unavailable.",
  pcStatusUnavailable: "PC control status is unavailable.",
  noPairedDevices: "No phone or other device is paired.",
  pairAPhone: "Pair a phone",
  phoneStepNetwork: "Connect the phone to the same network as this PC.",
  phoneStepScan: "Scan the QR code, or paste the copied link into Vayu on the phone.",
  phoneStepCode: "Check that the phone shows {address}, then enter the one-time code.",
  pairingLinkCopied: "Pairing link copied.",
  couldntCopyLink: "Couldn’t copy the link.",
  copyLink: "Copy link",
  vaultTitle: "Owner AI Vault (Owner-Only)",
  reauthFresh: "Reauth fresh ({seconds}s)",
  reauthRequired: "Reauth required",
  vaultHelp: "Write-only encrypted credential registry. Raw API keys are never returned by the server, stored in localStorage, or exposed to the assistant chat.",
  reauthKeyLabel: "Owner re-authentication key",
  reauthPlaceholder: "Owner pairing key to re-authenticate",
  reauthenticate: "Re-authenticate",
  addCredentialHeading: "Add provider credential (write-only)",
  vaultProvider: "Vault provider",
  credentialLabel: "Credential label",
  credentialLabelPlaceholder: "Label (e.g. Prod Key 1)",
  projectGroup: "Project group",
  apiSecret: "API secret value",
  apiSecretPlaceholder: "Paste API key (cleared on submit or cancel)",
  saveCredential: "Save credential",
  clear: "Clear",
  storedCredentials: "Stored credentials ({count})",
  searchVault: "Search vault credentials",
  searchLabelGroup: "Search label/group",
  filterProvider: "Filter vault provider",
  allProviders: "All providers",
  filterStatus: "Filter vault status",
  allStatuses: "All statuses",
  enabled: "Enabled",
  disabled: "Disabled",
  noCredentials: "No credentials match the current filter.",
  hintGroup: "Hint: {hint} · Group: {group} · v{version}",
  reentryRequired: " · Re-entry required",
  test: "Test",
  impact: "Impact",
  rotate: "Rotate",
  disable: "Disable",
  enable: "Enable",
  revoke: "Revoke",
  revokeNamed: "Revoke {label}",
  revokeConfirm: "Revoke and remove '{label}' from the owner vault? Later requests cannot use this key. Other credentials stay unchanged.",
  revokedDeleted: "Credential revoked and deleted immediately.",
  credentialStatus: "Credential {status}.",
  previous: "Previous",
  next: "Next",
  showingRange: "Showing {from}–{to} of {total}",
  rotateHeading: "Rotate credential (v{from} → v{to})",
  newRotatedSecret: "New rotated secret",
  newSecretValue: "New secret value",
  applyRotation: "Apply rotation",
  impactPreview: "Impact preview ({provider})",
  close: "Close",
  modelCatalog: "Model catalog",
  configured: "configured",
  notConfigured: "not configured",
  enableModel: "Enable model {id}",
  couldNotToggleModel: "Could not toggle model.",
  spendOversight: "Spend oversight (estimated)",
  estimate: "estimate",
  usageLine: "{tokens} tokens · {pct}% utilized · Hard stop: {stop}",
  hardStopOn: "on",
  hardStopOff: "off",
  monthlyBudget: "Monthly budget USD",
  perTaskBudget: "Per task budget USD",
  updateCaps: "Update caps",
  budgetUpdated: "Budget caps updated.",
  vaultAudit: "Sanitized vault audit",
  vaultLoadFailed: "Failed to load owner vault.",
  vaultLoading: "Loading owner vault.",
  vaultLoaded: "Owner vault loaded.",
  ownerDashboardHelp: "This owner dashboard is separate from the assistant. Ordinary commands stay on Assistant.",
  showAdvancedInspection: "Show advanced inspection",
  hideAdvancedInspection: "Hide advanced inspection",
  providerInstruction: "Paste the {provider} key from that provider. It is stored write-only and is not shown again.",
  duplicateCredential: "A credential named {label} is already stored. Saving adds another key with the same label.",
  credentialHealthy: "Healthy",
  credentialUntested: "Untested",
  credentialExpired: "Expired",
  credentialLimited: "Limited",
  credentialInvalid: "Invalid",
  credentialDisabledState: "Disabled",
  credentialRevokedState: "Revoked",
  lastValidated: "Last validated {time}",
  lastValidatedMissing: "Last validated time is not available.",
  credentialRetryHint: "The credential change did not finish. Enter the secret again if needed, then retry.",
  retryCredentialSave: "Retry credential save",
  retryCredentialAction: "Retry credential action",
  couldNotUpdateCredential: "Could not update the credential.",
  reauthVerified: "Owner re-authentication verified.",
  reauthFailed: "Re-authentication failed.",
  credentialSaved: "Credential saved securely (write-only; raw value cleared from browser).",
  couldNotAddCredential: "Could not add credential.",
  rotatedOverlap: "Credential rotated with 300s overlap.",
  rotationFailed: "Rotation failed.",
  onlyInThisTab: "Only in this tab",
  ideaNote: "Take a note",
  ideaEvent: "Plan an event",
  ideaRemind: "Remind me",
  ideaSearch: "Search the web",
  exampleCategoryNotes: "Notes",
  exampleCategoryCalendar: "Calendar",
  exampleCategoryReminders: "Reminders",
  exampleCategorySearch: "Search",
  filterTasksByDate: "Filter tasks by date",
  filterAllDates: "All dates",
  filterToday: "Today",
  filterTasksByDevice: "Filter tasks by device",
  filterAllDevices: "All devices",
  taskReuseAnswer: "Reuse answer",
  taskOpenAnswer: "Open answer",
  taskOpenedAnswer: "Opened answer",
  feedbackLabel: "What went wrong?",
  feedbackUnclear: "Unclear",
  feedbackWrong: "Wrong result",
  feedbackSlow: "Too slow",
  feedbackOther: "Something else",
  feedbackSaved: "Feedback saved for this session. No free-text note was stored.",
  paletteFavorite: "Favorite",
  paletteUnfavorite: "Remove favorite",
  paletteHarmless: "Harmless example",
  taskRename: "Rename task",
  taskSaveTitle: "Save title",
  taskPin: "Pin task",
  taskUnpin: "Unpin task",
  taskArchive: "Archive task",
  taskRestore: "Restore task",
  taskExport: "Export task",
  showArchived: "Show archived",
  taskKindConversation: "Conversation task",
  taskKindPlan: "Saved plan",
  taskKindJob: "Running job",
  taskCopyCode: "Copy code",
  taskAnswerTable: "Answer table",
  taskWeakEvidence: "The sources do not fully support this answer.",
  taskAnswerRecovered: "The answer is shown as plain text after a display problem.",
  modeHelpAsk: "Read-only answers",
  modeHelpPlan: "Proposal only · no mutation",
  modeHelpAgent: "Policy-gated actions",
  modeNotUpgraded: "The result used {returned}. Your selected mode stayed {requested}.",
  modeHelpQuick: "List events · Show my calendar · Open Maps, Calendar or YouTube",
  modeHelpReview: "Review before sending",
  noResearchHosts: "None",
  composerMode: "Composer mode",
  modeHeldNotice: "{mode} applies after this task finishes.",
  modeUnavailable: "{mode} is unavailable. {reason}",
  shareLinkPrompt: "Share this address with an external site?",
  openInNewTab: "Open in new tab",
  composerShortcuts: "Enter · Shift+Enter newline · Ctrl/⌘K · Shift+P",
  composerStatus: "Composer status",
  modelStatusUnavailable: "Model status unavailable",
  modelStatus: "Model {model}",
  deviceThisSession: "This session",
  browserNativeMissing: "This browser page cannot use the tray, always-on-top control, or PC control. Open the Windows app to enable those.",
  pcControlOn: "PC control on",
  pcControlOff: "PC control off",
  noMatchingSettings: "No matching settings.",
  capabilityUnavailable: "Capability inventory is unavailable.",
  taskRetry: "Retry",
  taskRetryNeedsSend: "Send again only after you review this action.",
  taskBranch: "Branch",
  deviceStatusUnavailable: "Device status unavailable",
  devicePairedCount: "{count} paired devices",
  providerStatusUnavailable: "Provider status is unavailable.",
  noToolsListed: "No tools are listed.",
  composerNoPairedDevice: "No paired device",
  taskAction: "Action {action}",
  taskTarget: "Target {target}",
  taskPayload: "Payload {payload}",
  taskConsequence: "Consequence: {reason}",
  taskEditRequest: "Edit request",
  taskExternalConsequence: "This sends information outside Vayu.",
  suggestionUnavailable: "{name} is unavailable. {reason}",
  suggestionsNeedInventory: "Suggestions wait for the capability inventory.",
  taskUserText: "Your request",
  taskAssistantOutput: "Assistant result",
  taskToolResults: "Tool results",
  taskNoToolResult: "No tool result yet.",
  taskNotComplete: "This result is not complete. A step is still pending, in progress, or uncertain.",
  taskObjective: "Objective",
  taskContext: "Context: {device}",
  taskExecutesOn: "This action will run on {device}.",
  taskChecklist: "Checklist",
  taskProgress: "{done} of {total} steps succeeded.",
  taskStepReason: "Reason: {reason}",
  taskNeedsApproval: "This step needs approval before it runs.",
  taskNeedsHardware: "This step needs {target}.",
  taskNoEstimate: "No time estimate is shown because this task has no measured duration.",
  stepPending: "Pending",
  stepInProgress: "In progress",
  stepSucceeded: "Succeeded",
  stepFailed: "Failed",
  stepCanceled: "Canceled",
  stepSkipped: "Skipped",
  stepUncertain: "Uncertain",
  stepStopping: "Stopping",
  deviceListUnavailable: "Paired device list is unavailable.",
  diagnosticsUnavailable: "Diagnostics are unavailable.",
  reminderMeta: "{when} · {status} · {deliveryLabel} {delivery}",
  reminderAlarm: "{when} · {title} · {scope}",
  reminderPreview: "Preview only · {title} · {when} ({tz}) · {target}. Nothing scheduled. Use Agent to schedule.",
  untestedDisplayLanguages: "English is the checked display language. Telugu has a complete display catalog that has not had a native-speaker readability review. en-XA and ar-XA are layout tests, and ar-XA is partial. Other languages are not display-tested.",
  reminderPreviewTab: "this tab only",
  reminderPreviewAccount: "your paired account",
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
  attachFile: "[Àttàch fîlè]",
  removeAttachment: "[Rèmòvè àttàchmènt]",
  attachmentReady: "[Àttàchmènt chèckèd în thè löcàl sàndböx. Fîlè cöntènts wèrè nöt sènt.]",
  attachmentUnsupported: "[Thîs àttàchmènt cànnöt bè üsèd.]",
  attachmentTooLarge: "[Àttàchmènt îs làrgèr thàn 5 MB.]",
  attachmentInspectFailed: "[Àttàchmènt còüld nöt bè chèckèd.]",
  reviewRecognizedText: "[Rèvîèw thè rècögnîzèd tèxt bèförè sèndîng.]",
  deleteTranscript: "[Dèlètè trànscript]",
  useBrowserSpeech: "[Üsè bröwsèr spèèch rècögnîtîön]",
  speechFallbackHelp: "[Löcàl spèèch fàîlèd. Thè dràft wàs kèpt. Bröwsèr spèèch àsks bèförè ìt stàrts.]",
  textModelConsent: "[Sènd thîs tèxt tö thè Vàýü èngînè för rèàsönîng? Thîs îs sèpàràtè fröm mîcröphönè àüdîö cönsènt.]",
  textModelDeclined: "[Thè tèxt wàs nöt sènt. Thè dràft îs stîll hèrè.]",
  recognitionPartial: "[Pàrtîàl rècögnîtîön.]",
  recognitionFinal: "[Fînàl rècögnîtîön.]",
  recognitionConfidence: "[Rècögnîzèr cönfîdèncè {value}.]",
  finishDictation: "[Fînîsh dîctàtîòn]",
  cancel: "[Càncèl àctîòn]",
  approvePlan: "[Àppròvè èxècütîòn plàn]",
  settingsTitle: "[Sèttîngs & prèfèrèncès]",
  settingsPath: "[Sèttîngs pàth]",
  settingsBack: "[Bàck tö sèttîngs]",
  settingsBackToAssistant: "[Bàck tö Àssîstànt]",
  conversation: "[Cònvèrsàtîòn hîstòrý]",
  openConversation: "[Öpèn cönvèrsàtîön]",
  conversationSession: "[Cönvèrsàtîön sèssîön]",
  approvalDialog: "[Àpprövàl rèqüîrèd]",
  closeApproval: "[Clösè àpprövàl]",
  reviewApproval: "[Rèvîèw àpprövàl]",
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
  captureState: "[Càptürè stàtè]",
  captureIdle: "[Îdlè]",
  captureStarting: "[Stàrtîng]",
  captureListening: "[Lîstènîng]",
  captureDecoding: "[Dècödîng]",
  captureFinalizing: "[Fînàlîzîng]",
  capturePaused: "[Pàüsèd]",
  captureError: "[Èrrör]",
  silencePolicy: "[Àftèr spèèch stàrts, lîstènîng ènds àftèr 1.5 sècönds öf sîlèncè.]",
  endManual: "[Dîctàtîön stöppèd mànüàllý.]",
  endFinish: "[Dîctàtîön fînîshèd mànüàllý.]",
  endSilence: "[Dîctàtîön èndèd àftèr sîlèncè.]",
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
  pairingKey: "[Pàîrîng kèý]",
  pairingKeyRequired: "[Èntèr à pàîrîng kèý.]",
  connecting: "[Cònnèctîng sècürèlý…]",
  unsavedKeyNote: "[Önè-höür sèssîön · Kèý nèvèr sàvèd bý Vàýü în thîs bröwsèr]",
  speechLanguage: "[Spèèch làngüàgè]",
  mixedLanguageNote: "[Mîxèd-làngüàgè tèxt stàýs às týpèd. Rècögnîtîön ànd trànsàtîön dèpènd ön thè sèlèctèd làngüàgè ànd thè mödèl.]",
  speechLanguageSelected: "[Spèèch làngüàgè sèlèctèd]",
  recognitionLanguage: "[Rècögnîtîön làngüàgè]",
  engineLanguageSelected: "[Èngînè sèlèctèd làngüàgè]",
  engineLanguageNotReported: "[Thè èngînè hàs nöt rèpörtèd à sèlèctèd làngüàgè.]",
  languageIdUnverified: "[Làngüàgè îdèntîfîcàtîön îs nöt vèrîfîèd.]",
  recognitionNotPerfect: "[Rècögnîtîön îs nöt clàîmèd tö bè pèrfèct.]",
  recognitionSessionLabel: "[Rècögnîtîön sèssîön]",
  recognitionSequenceLabel: "[sèqüèncè]",
  localTranscriptsStay: "[Löcàl trànscripts stày ön thîs dèvîcè ünlèss ýöü chöösè tö sýnchrönîzè thèm.]",
  deviceIdsHidden: "[Dèvîcè îdèntîfîèrs àrè nöt shöwn.]",
  sendNeedsText: "[Sènd îs ünàvàîlàblè üntîl thè cömmànd hàs tèxt.]",
  sendNeedsDictationEnd: "[Sènd îs ünàvàîlàblè whîlè dîctàtîön îs lîstènîng.]",
  browserLocalSpeechUnavailable: "[Löcàl-önlý bröwsèr trànscriptîön îs ünàvàîlàblè üntîl ìt îs tèstèd.]",
  homeRegion: "[Àssîstànt hömè]",
  homeRecent: "[Rècènt tàsks]",
  homeNoRecent: "[Nö rècènt tàsks.]",
  runningWork: "[Rünnîng wörk]",
  pendingApproval: "[Pèndîng àpprövàl]",
  resetLocalEffects: "[Thîs rèsèts thèmè, dènsîtý, tèxt sîzè, cöntràst, mötîön, vöîcè, ànd öthèr dèvîcè-löcàl prèfèrèncès. Sèrvèr mèmörý stàýs üntöüchèd.]",
  appearanceDefaults: "[Dèfàülts: thèmè sýstèm, dènsîtý cömförtàblè, tèxt scàlè 100%.]",
  presentationLocal: "[Dîsplày, dènsîtý, ànd thèmè stày ön thîs dèvîcè. Öwnèr prövîdèr àdmînîstràtîön îs sèpàràtè.]",
  loadingDevices: "[Löàdîng pàîrèd dèvîcès…]",
  loadingCapabilities: "[Löàdîng càpàbîlîtý învèntörý…]",
  loadingHistory: "[Löàdîng cönvèrsàtîön hîstörý…]",
  loadingReminders: "[Löàdîng rèmîndèrs…]",
  assistantState: "[Àssîstànt stàtè]",
  stateIdle: "[Îdlè]",
  stateListening: "[Lîstènîng]",
  stateTranscribing: "[Trànscrîbîng]",
  stateThinking: "[Thînkîng]",
  statePlanning: "[Plànnîng]",
  suggestionsFollow: "[Süggèstîöns föllöw cürrènt pèrmîssîöns ànd sàvèd fàvörîtès.]",
  recognitionPath: "[Rècögnîtîön pàth: bröwsèr spèèch. Thîs wîndöw döès nöt clàîm löcàl ör clöüd pröcessîng ünlèss thè bröwsèr rèpörts ìt.]",
  speechStaysLocal: "[Spèèch pröcessîng: thîs bröwsèr. Mîcröphönè àüdîö îs nöt sènt tö thè èngînè.]",
  transcriptStayLocal: "[Rècögnîzèd tèxt stàýs în thîs sèssîön ünlèss ýöü sènd ìt. Thîs wîndöw döès nöt sýnchrönîzè trànscripts tö ànöthèr dèvîcè.]",
  requestKeptDraft: "[Thè rèqüèst dîd nöt fînîsh. Thè dràft stàýs în thè cömmànd böx.]",
  duplicateDeviceNote: "[Dèvîcès wîth thè sàmè nàmè stàý sèpàràtè. Îdèntîfîèrs àrè nöt shöwn.]",
  voiceCloneRefused: "[Clönèd ör îmîtàtèd vöîcès àrè nöt öffèrèd.]",
  voiceUnavailable: "[Thè sèlèctèd vöîcè îs nöt àvàîlàblè ön thîs dèvîcè.]",
  exportPreferences: "[Èxpört löcàl prèfèrèncès]",
  preferencesExported: "[Èxpörtèd löcàl prèfèrèncès. Pàîrîng kèýs ànd tökèns àrè nöt înclüdèd.]",
  providerChecked: "[Làst prövîdèr chèck:]",
  settingsScopeNote: "[Sèttîngs üsè à vèrsîönèd schèmà scöpèd tö thè sîgnèd-în àccöünt ön thîs dèvîcè.]",
  demoPreview: "[Dèmò prèvîèw. Nöthîng wàs sènt tö à dèvîcè.]",
  suggestedNext: "[Süggèstèd nèxt àctîöns]",
  paletteDeviceScope: "[Thîs àctîön îs öütsîdè thè sèlèctèd dèvîcè ör cönvèrsàtîön.]",
  translateAction: "[Trànslàtè]",
  translateTarget: "[Trànslàtè tö]",
  translateSend: "[Trànslàtè rèqüèst]",
  translationPreserved: "[Nàmès, nümbèrs, ànd lînks fröm thè rèqüèst wèrè kèpt.]",
  actionDevice: "[Àctîön dèvîcè]",
  actionDeviceDesktop: "[Thîs PC]",
  runsLocally: "[Thîs tàsk rüns ön thîs PC.]",
  runsOnDevice: "[Thîs tàsk rüns ön {device}.]",
  runsBackend: "[Thîs tàsk rüns în thè àüthörîzèd bàckènd.]",
  stageProposal: "[Àctîön pröpösàl]",
  expectedChange: "[Èxpèctèd chàngè: {change}]",
  stageAccepted: "[Àccèptèd jöb]",
  stageVerified: "[Vèrîfîèd cömplètîön]",
  stageUnverified: "[Cömplètèd wîthöüt vèrîfîcàtîön èvîdèncè]",
  uncertainKnown: "[Knówn sö fàr: {summary}]",
  uncertainNeedsCheck: "[Stîll nèèds vèrîfîcàtîön bèförè thîs àctîön îs sènt àgàîn.]",
  approvedParameters: "[Àpprövèd pàràmétèrs: {parameters}]",
  approvedMismatch: "[Thè rünnîng tàsk nö löngèr màtchès thè àpprövèd pàràmétèrs.]",
  deviceRevokedNotice: "[{device} wàs rèvökèd. Cömmànds stày ön thîs PC üntîl ýöü chöösè ànöthèr dèvîcè.]",
  notifyTaskUpdates: "[Nötîfý mè àböüt tàsk üpdàtès]",
  notifyTaskUpdatesHelp: "[Shöws àn în-àpp nötîcè whèn à tàsk cömplètès, îs blöckèd, ör nèèds à dècîsîön.]",
  taskUpdateDone: "[Tàsk cömplètèd: {title}]",
  taskUpdateBlocked: "[Tàsk blöckèd: {title}]",
  taskUpdateDecision: "[À dècîsîön îs rèqüîrèd: {title}]",
  taskUpdatePrivate: "[À tàsk üpdàtè îs rèàdý.]",
  taskUpdateDelivery: "[Shöwn în thîs àpp. OS dèlîvèrý îs nöt vèrîfîàblè.]",
  openNotifiedTask: "[Öpèn nötîfîèd tàsk]",
  notifiedTaskHidden: "[Thè nötîfîèd tàsk stàýs hîddèn whîlè prîvàtè prèvîèws àrè hîddèn.]",
  doNotDisturb: "[Dö nöt dîstürb]",
  doNotDisturbHelp: "[Stöps în-àpp tàsk nötîcès üntîl ýöü türn thîs öff.]",
  muteCompletedNotices: "[Mütè cömplètîön nötîcès]",
  muteBlockedNotices: "[Mütè blöckèr nötîcès]",
  muteDecisionNotices: "[Mütè dècîsîön nötîcès]",
  muteFailedNotices: "[Mütè fàîlürè nötîcès]",
  muteNoticeHelp: "[À mütèd càtègörý stàýs sîlènt. Öthèr tàsk nötîcès stîll àppèàr.]",
  osNoticePermission: "[OS nötîfîcàtîön pèrmîssîön]",
  osNoticeHelp: "[Vàýü döès nöt rèqüèst nötîfîcàtîön pèrmîssîön. OS dèlîvèrý îs nöt vèrîfîàblè.]",
  osNoticeUnavailable: "[ünàvàîlàblè]",
  hideFloatingOrb: "[Hîdè flòàtîng örb]",
  displayLanguageHelp: "[Îndèpèndènt öf spèèch làngüàgè. Psèüdö-löcàlès tèst wràppîng ànd RTL.]",
  localeEnglish: "[Ènglîsh (èn)]",
  localeLongStrings: "[Löng strîngs tèst (èn-XA)]",
  localeArabicRtl: "[Àràbîc RTL tèst (àr-XA · pàrtîàl)]",
  localeTelugu: "[Tèlügü (tè · తెలుగు)]",
  rtlHelp: "[Mîrrörs wörkspàcè flöw för RTL làngüàgès.]",
  defaultModeHelp: "[Àsk (rèàd-ònlý), Plàn (pröpösàl), ör Àgènt (gàtèd).]",
  revisitOnboarding: "[Rèvîsît önböàrdîng]",
  resetLocalPreferences: "[Rèsèt löcàl prèfèrèncès]",
  resetLocalConfirm: "[Rèsèt àll dèvîcè-löcàl prèfèrèncès? Sèrvèr mèmörý stàýs üntöüchéd.]",
  localPreferencesReset: "[Löcàl prèfèrèncès rèsèt.]",
  processingLabel: "[Pröcèssîng:]",
  processingEngine: "[Bý ýöür pàîrèd Vàýü èngînè. Thîs pàth döès nöt kèèp thè rècördîng. Bröwsèr spèèch, whèn üsèd, àsks bèförè àüdîö màý gö tö îts spèèch prövîdèr.]",
  processingModelMissing: "[Thè spèèch mödèl för thîs làngüàgè îs nöt înstàllèd. Týpè à cömmànd.]",
  processingVosk: "[Löcàl Vösk WASM whèn mödèl înstàllèd (bröwsèr fàllbàck àsks cönsènt).]",
  processingWasmMissing: "[Löcàl spèèch rècögnîtîön nèèds WèbÀssèmblý. Týpîng stàýs àvàîlàblè.]",
  processingSimdMissing: "[Löcàl spèèch rècögnîtîön nèèds SIMD. Bröwsèr spèèch stàýs àvàîlàblè.]",
  lastUsedSpeechLanguage: "[Làst üsèd spèèch làngüàgè]",
  engineSpeechPacks: "[Èngînè spèèch pàcks]",
  engineSpeechPacksUnknown: "[nöt rèpörtèd]",
  clippingDetected: "[Înpüt îs clîppîng. Trànscrîptîön qüàlîtý îs nöt clàîmèd.]",
  speechRuntime: "[Bröwsèr spèèch rüntîmè]",
  speechRuntimeWasm: "[WèbÀssèmblý àvàîlàblè]",
  speechRuntimeNoWasm: "[WèbÀssèmblý ünàvàîlàblè]",
  speechRuntimeSimd: "[SIMD àvàîlàblè]",
  speechRuntimeNoSimd: "[SIMD ünàvàîlàblè]",
  removeEnglishPack: "[Rèmövè ünüsèd Ènglîsh spèèch pàck]",
  removeEnglishPackConfirm: "[Rèmövè thè ünüsèd löcàl Ènglîsh spèèch pàck fröm thîs bröwsèr? Ît càn bè döwnlöàdèd àgàîn làtèr.]",
  removeEnglishPackDone: "[Ünüsèd Ènglîsh spèèch pàck rèmövèd fröm thîs bröwsèr.]",
  removeEnglishPackBusy: "[Thè Ènglîsh spèèch pàck îs în üsè ànd wàs nöt rèmövèd.]",
  processingBrowser: "[Bröwsèr spèèch rècögnîtîön (èxplîcît cönsènt rèqüîrèd îf clöüd).]",
  offlineSpeechLimit: "[Öfflînè trànscripîön döès nöt mèàn öfflînè rèàsönîng ör öfflînè tèxt-tö-spèèch.]",
  micInputHelp: "[Swîtch înpüt clèànlý wîthöüt stàlè strèàms.]",
  systemDefault: "[Sýstèm dèfàült]",
  outputDetected: "[Dètèctèd oütpüts (röütîng dèpènds ön bröwsèr süppört).]",
  outputUnavailable: "[Bröwsèr döès nöt èxpösè oütpüt dèvîcè swîtchîng.]",
  outputSpeechUsesSystem: "[Spökèn rèplîès üsè thè sýstèm oütpüt. Thîs plàybàck pàth cànnöt chöösè à dîffèrènt dèvîcè.]",
  micTestHelp: "[Rèàl RMS sîgnàl mètèr fröm lîvè înpüt.]",
  sampleCommand: "[Üsè sàmplè cömmànd]",
  speechTimingOnly: "[Spèèch tîmîng îs löcàl ànd döès nöt kèèp thè trànscript.]",
  privateInputHidden: "[Prîvàtè înpüt hîddèn]",
  captureFormat: "[Càptürè förmàt]",
  speechIsolation: "[Löcàl spèèch üsès thè pînnèd vösk-bröwsèr wörkèr ànd döès nöt rèqüîrè cröss-örîgîn îsölàtîön.]",
  speechPackPin: "[Pînnèd spèèch pàck]",
  downloadEnglishPack: "[Döwnlöàd Ènglîsh spèèch pàck]",
  restoreEnglishPack: "[Rèstörè prèvîöüs Ènglîsh spèèch pàck]",
  speechPackReady: "[Vèrîfîèd Ènglîsh spèèch pàck îs rèàdý.]",
  speechPackAbsent: "[Nö vèrîfîèd Ènglîsh spèèch pàck îs înstàllèd.]",
  speechPackFailed: "[Ènglîsh spèèch pàck wàs rèjèctèd.]",
  speechPackCompatibility: "[Cömpàtîbîlîtý: vösk-bröwsèr 0.0.8 wîth vösk-mödèl-smàll-èn-üs-0.15.]",
  speechPackConsent: "[Döwnlöàd thè vèrîfîèd Ènglîsh spèèch pàck? Ît stàys ön thîs dèvîcè.]",
  switchControlsUnavailable: "[Swîtch cöntröls àrè nöt àvàîlàblè în thîs bröwsèr.]",
  speechLangHelp: "[Îndèpèndènt öf dîsplày làngüàgè.]",
  muteHelp: "[Prèvènts lîstènîng ànd spökèn oütpüt îmmèdîàtèlý.]",
  handsFreeHelp: "[Püsh-tö-tàlk îs dèfàült. Hànds-frèè shöws à pèrsîstènt mîc îndîcàtör whèn àctîvè.]",
  handsFreeConfirm: "[Ènàblè öptîönàl hànds-frèè mödè? Vàýü stîll rèqüîrès clîckîng vöîcè tö stàrt ànd shöws àn àctîvè mîc îndîcàtör.]",
  noiseHelp: "[Rèqüèstèd fröm OS/bröwsèr àüdîö drîvèr (nö sýnthètîc fàkè fîltèr).]",
  noLocalTts: "[Nö löcàl TTS vöîcès rèpörtèd bý bröwsèr.]",
  localVoicesAvailable: "[löcàl vöîcè(s) àvàîlàblè]",
  defaultLocalVoice: "[Dèfàült löcàl vöîcè]",
  playbackHelp: "[Àpplîès tö löcàl spèèch sýnthèsîs plàybàck.]",
  testPlayback: "[Tèst plàybàck]",
  playbackSample: "[Vàÿü vöîcè plàybàck chèck.]",
  resetVoiceSettings: "[Rèsèt vöîcè sèttîngs]",
  voicePreferencesReset: "[Vöîcè prèfèrèncès rèsèt.]",
  themeHelp: "[Pèrsîsts pèr dèvîcè. Sýstèm föllöws OS chàngès lîvè.]",
  optionSystem: "[Sýstèm]",
  optionLight: "[Lîght]",
  optionDark: "[Dàrk]",
  densityHelp: "[Swîtch bètwèèn cömförtàblè ànd cömpàct spàcîng.]",
  optionComfortable: "[Cömförtàblè]",
  optionCompact: "[Cömpàct]",
  textScaleHelp: "[Ènlàrgè UI tèxt wîthöüt clîppîng àctîöns.]",
  scale100: "[100%]",
  scale115: "[115%]",
  scale130: "[130%]",
  scale200: "[200%]",
  highContrastHelp: "[Strèngthèns bördèrs ànd förègröünd còntràst ràtîös.]",
  reducedMotionHelp: "[Dîsàblès cöntînüöüs örb rîngs ànd trànsîtîöns.]",
  appearanceResetNotice: "[Àppèàràncè rèsèt. Prîvàcý, vöîcè, ànd pèrmîssîöns ünchàngèd.]",
  resetAppearanceConfirm: "[Rèsèt àppèàràncè önlý? Vöîcè, prîvàcý, ànd pèrmîssîöns stày às thèý àrè.]",
  resetVoiceConfirm: "[Rèsèt vöîcè sèttîngs önlý? Àppèàràncè ànd pèrmîssîöns stày às thèý àrè.]",
  settingsDeviceLocal: "[Thèsè prèfèrèncès stày ön thîs dèvîcè. Àccöünt mèmörý îs sèpàràtè.]",
  settingsAccountMemory: "[Düràblè mèmörý îs àn àccöünt sèttîng. Ît îs nöt störèd önlý ön thîs dèvîcè.]",
  floatingHelp: "[Dràggàblè àssîstànt shörtcüt shàrîng thè àctîvè dràft ànd mödè.]",
  snapHelp: "[Döck thè în-pàgè örb tö thè lèft ör rîght èdgè. Dràggîng nèàr àn èdgè àlsö snàps.]",
  optionLeft: "[Lèft]",
  optionRight: "[Rîght]",
  alwaysOnTopNative: "[Kèèp thè flòàtîng cöntröl àbövè öthèr wîndöws.]",
  alwaysOnTopBrowser: "[Àvàîlàblè în thè Vàýü àpp för Wîndöws. În à bröwsèr ît flòàts însîdè thîs pàgè.]",
  resetOrbPosition: "[Rèsèt örb pösîtîön]",
  orbResetLeft: "[Örb pösîtîön rèsèt tö thè böttöm lèft.]",
  orbResetRight: "[Örb pösîtîön rèsèt tö thè böttöm rîght.]",
  aiHelp: "[Sèrvèr-sîdè crèdèntîàls stày ön thè èngînè ànd àrè nèvèr bündlèd întö thîs clîènt.]",
  cooldown: "[Cööldöwn]",
  ready: "[Rèàdý]",
  samplesLabel: "[Sàmplès:]",
  latencyConditions: "[Thèsè fîgürès àrè prövîdèr-chèck làtèncý rèpörtèd bý thîs èngînè.]",
  sessionMeasurements: "[Sèssîön mèàsürèmènts]",
  latencyUi: "[ÜÎ rèspönsè]",
  latencyFirstPhase: "[Fîrst phàsè]",
  latencySpeech: "[Spèèch rècögnîtîön]",
  latencyTts: "[Tèxt-tö-spèèch stàrt]",
  latencyTool: "[Vèrîfîèd tööl cömplètîön]",
  latencyNotMeasured: "[Nöt mèàsürèd thîs sèssîön]",
  latencyWorkflow: "[Thèsè fîgürès cömè fröm cömmànds în thîs wîndöw, nöt fröm àn èmptý hèàlth chèck.]",
  latencyNotProduction: "[Lööpbàck ör thîs bröwsèr sèssîön îs nöt prödüctîön làtèncý.]",
  latencySmallSample: "[Thîs sàmplè îs töö smàll för à spèèd güàràntèè.]",
  latencyWindow: "[Thîs wîndöw bècàmè rèàdý în]",
  latencyStop: "[Stöp stàýs àvàîlàblè whîlè à cömmànd îs în flîght.]",
  firstPartialLatency: "[Fîrst pàrtîàl]",
  finalTranscriptLatency: "[Fînàl trànscript]",
  recognitionLatencyNote: "[Thèsè rècögnîtîön fîgürès àrè fröm thîs sèssîön ànd àrè nöt à prödüctîön bènchmàrk.]",
  recognitionBudget: "[Rècögnîtîön büdget ms]",
  recognitionBudgetHelp: "[Thîs büdget îs à löcàl tàrget. Rèpörtèd p50 ànd p95 àrè thîs sèssîön önlý.]",
  recognitionOverBudget: "[Thè làtèst rècögnîtîön sàmplè îs övèr thè löcàl büdget.]",
  checkConnection: "[Chèck cönnèctîön]",
  statusPrefix: "[Stàtüs]",
  loadingProvider: "[Löàdîng prövîdèr stàtüs…]",
  configuredModels: "[Cönfîgürèd mödèls]",
  modelAvailable: "[àvàîlàblè]",
  modelUnavailable: "[ünàvàîlàblè]",
  loadingModels: "[Löàdîng mödèl chöîcès…]",
  modelsUnavailable: "[Mödèl chöîcès àrè ünàvàîlàblè.]",
  noConfiguredModels: "[Nö cönfîgürèd mödèl chöîcès wèrè rètürnèd.]",
  usageNotIncluded: "[ÀPI üsàgè îs nöt înclüdèd ünlèss thè èngînè rèpörts à vèrîfîèd plàn.]",
  createPairingChallenge: "[Crèàtè pàîrîng chàllèngè]",
  challengeFailed: "[Cöüld nöt crèàtè à cödè. Chèck thè sèssîön ànd rètrý.]",
  accountId: "[Àccöünt ID]",
  singleUseChallenge: "[Sînglè-üsè chàllèngè cödè]",
  expiresLabel: "[èxpîrès]",
  deviceRevoked: "[Rèvökèd]",
  deviceActive: "[Àctîvè]",
  deviceConnected: "[Cönnèctèd]",
  deviceDisconnected: "[Dîscönnèctèd]",
  deviceLinkHelp: "[Cönnèctèd mèàns thè dèvîcè îs nöt rèvökèd ànd wàs sèèn în thè làst 2 mînütès.]",
  lastSeen: "[Làst sèèn]",
  revokeDevice: "[Rèvökè]",
  deviceRevokeConfirm: "[Rèvökè {device}? Thàt dèvîcè müst pàîr àgàîn bèförè ìt càn üsè thîs àccöünt.]",
  unavailable: "[Ünàvàîlàblè]",
  granted: "[Gràntèd]",
  permissionRequired: "[Pèrmîssîön rèqüîrèd]",
  privacyHelp: "[Önlý sübmîttèd tèxt îs sènt tö ýöür cönfîgürèd èngînè. Ràw àüdîö îs nèvèr sènt tö FàstÀPI. Nötès ànd àüdît lögs stày în ýöür èngînè’s îsölàtèd dàtà dîrèctörý. Dèlètîng löcàl hîstörý döès nöt èràsè nötès, tràsh, ör àüdît rècörds.]",
  recordingUploadHelp: "[Rècördîngs àrè nöt üplöàdèd för tèlèmètrý, cràsh rèpörts, ör mödèl împrövèmènt bý dèfàült.]",
  diagnosticsRedaction: "[Ördînàrý dîàgnöstîcs hîdè fîlè pàths, ràw tèxt, ànd spèàkèr îdèntîfîèrs.]",
  memoryHelp: "[Whèn öff, Vàýü rèfüsès tö sàvè nèw prèfèrèncès, cöntàcts, ör pröjècts.]",
  telemetryHelp: "[Öpt-öüt îs ön bý dèfàült. Önlý löcàl rèdàctèd dîàgnöstîcs rün.]",
  draftsHelp: "[Prèsèrvès tèxt în mèmörý îf öfflînè ör întèrrüptèd.]",
  exportDone: "[Èxpörtèd pèrsönàl dàtà JSON.]",
  exportFailed: "[Èxpört fàîlèd. Chèck èngînè cönnèctîön.]",
  a11yHelp: "[Èvèrý örb ànd tàsk stàtüs èxpösès à tèxt làbèl àlöngsîdè îts îcön. Kèýböàrd shörtcüts:]",
  shortcutFocusComposer: "[Föcüs cömmànd cömpösèr]",
  shortcutSubmit: "[Sübmît / însèrt nèwlînè]",
  shortcutEscape: "[Stöp vöîcè càptürè ör càncèl àctîvè strèàm]",
  shortcutToggleOrb: "[Töggle flòàtîng vöîcè örb]",
  shortcutPalette: "[Öpèn cömmànd pàlèttè]",
  a11yThemeHelp: "[Lîght, dàrk, ör föllöw thè sýstèm.]",
  a11yDensityHelp: "[Cömförtàblè spàcîng ör à tîghtèr cömpàct làýöüt.]",
  a11yScaleHelp: "[Ènlàrgè tèxt ön èvèrý scrèèn, înclüdîng sèttîngs ànd thè örb.]",
  a11yContrastHelp: "[Strèngthèns tèxt, bördèrs, ànd cöntröl còntràst.]",
  a11yMotionHelp: "[Süpprèss dècöràtîvè mötîön àcröss àll sürfàcès.]",
  aboutBody: "[Vàýü v0.4.0 — Prîvàtè, sînglè-öwnèr vöîcè ànd àctîön àssîstànt. Dèvèlöpmènt càndîdàtè; öpèn rèlèàsè gàtès döcümèntèd în döcs/vèrîfîcàtîön.md.]",
  assetProvenance: "[Thè Vàýü màrk îs àn örîgînàl wînd glýph. Întèrfàcè îcöns cömè fröm Lücîdè ündèr thè ISC lîcènsè.]",
  componentStates: "[Cömpönènt stàtès]",
  sampleAction: "[Sàmplè àctîön]",
  sampleDisabled: "[Sàmplè dîsàblèd]",
  sampleField: "[Sàmplè fîèld]",
  sampleError: "[Sàmplè èrrör]",
  sampleLoading: "[Sàmplè löàdîng]",
  sampleRan: "[Sàmplè àctîön ràn.]",
  diagVersion: "[Vèrsîön]",
  diagEnvironment: "[Ènvîrönmènt]",
  diagRequestId: "[Rèqüèst ID]",
  diagCheckpoints: "[Chèckpöînts hèàlthý]",
  diagMemoryEnabled: "[Mèmörý ènàblèd]",
  diagTelemetryOptedOut: "[Öptîönàl tèlèmètrý: öptèd öüt]",
  diagTelemetryLocal: "[Öptîönàl tèlèmètrý: löcàl dîàgnöstîcs önlý]",
  micMutedStatus: "[Mîcröphönè ànd plàybàck àrè mütèd.]",
  handsFreeMicOn: "[Hànds-frèè mîcröphönè îs ön.]",
  diagTasks: "[Tàsks]",
  diagReminders: "[Rèmîndèrs]",
  diagPairedDevices: "[Àctîvè pàîrèd dèvîcès]",
  secretsExposed: "[Sècrèts èxpösèd]",
  loadingDiagnostics: "[Löàdîng dîàgnöstîcs…]",
  paletteAskMode: "[Swîtch tö Àsk mödè (rèàd-önlý)]",
  paletteNewTopic: "[Stàrt nèw töpîc]",
  paletteLightTheme: "[Swîtch tö lîght thèmè]",
  paletteDarkTheme: "[Swîtch tö dàrk thèmè]",
  paletteOpenApp: "[Öpèn àn àpp ön ýöür PC]",
  preferenceName: "[Prèfèrèncè nàme]",
  preferenceValue: "[Prèfèrèncè vàlüè]",
  filterCommands: "[Fîltèr cömmànds]",
  testMicrophone: "[Tèst mîcröphönè]",
  skipOnboarding: "[Skîp önböàrdîng]",
  palettePlanMode: "[Swîtch tö Plàn mödè (pröpösàls)]",
  paletteAgentMode: "[Swîtch tö Àgènt mödè (pölîcý-gàtèd)]",
  paletteResearchMode: "[Swîtch tö Rèsèàrch mödè (lîvè sèàrch)]",
  switchTheme: "[Swîtch thèmè]",
  openCommandPalette: "[Öpèn cömmànd pàlèttè]",
  toggleFloatingOrb: "[Töggle flöàtîng örb]",
  refresh: "[Rèfrèsh]",
  disconnect: "[Dîscönnèct]",
  agentModeGroup: "[Àgènt mödè]",
  liveMicActivity: "[Lîvè mîcröphönè àctîvîtý]",
  micCaptureActive: "[Mîcröphönè càptürè îs àctîvè.]",
  commandLabel: "[Cömmànd]",
  newTopic: "[Nèw töpîc]",
  hidePrivatePreviews: "[Hîdè prîvàtè prèvîèws]",
  filterTasksByStatus: "[Fîltèr tàsks bý stàtüs]",
  searchHistory: "[Sèàrch hîstòrý]",
  clearHistory: "[Clèàr hîstòrý]",
  showPrivatePreviews: "[Shöw prîvàtè prèvîèws]",
  commandPlaceholder: "[Týpè à cömmànd]",
  filterAllTasks: "[Àll tàsks]",
  filterActivePending: "[Àctîvè / pèndîng]",
  filterCompletedTasks: "[Cömplètèd]",
  clearHistoryConfirm:
    "[Clèàr àll sèssîön cönvèrsàtîöns ànd pèndîng plàns? Fîlès ànd àüdît rècörds rèmàîn.]",
  freshTopicNotice: "[Stàrtèd à frèsh töpîc cöntèxt.]",
  privatePreviewsHidden: "[Prîvàtè prèvîèws hîddèn.]",
  presentationHistoryMasked:
    "[Prèsèntàtîön mödè îs ön, sö tàsk hîstòrý stàýs màskèd.]",
  sensitiveHistoryMasked:
    "[Sènsîtîvè tàsk hîstòrý îs màskèd ön shàrèd scrèèns.]",
  noCommandsYet: "[Nö cömmànds ýèt]",
  emptyHistoryHelp:
    "[Chöösè à süggèstîön àbövè. Mànàgè tööl àccèss în Pèrmîssîöns.]",
  noMatchingCommands: "[Nö màtchîng cömmànds]",
  noMatchingHelp:
    "[Clèàr thè sèàrch ör chöösè Àll tàsks tö sèè thè rèst öf thîs hîstòrý.]",
  onboardingWelcome: "[Wèlcömè tö Vàÿü sèütp]",
  onboardingStep: "[WÈLCÖMÈ · STÈP {step} ÖF 5]",
  onboardingSkip: "[Skîp]",
  onboardingTitlePrivate: "[Prîvàtè, pölîcý-gàtèd àctîön àssîstàncè]",
  onboardingBodyPrivate:
    "[Vàÿü hèlps ýöü àsk qüèstîöns, rèvîèw stèp-bý-stèp plàns, ànd rün àpprövèd àctîöns wîthöüt töüchîng bànkîng, pàsswörds, ör 2FÀ àpps. Bàsîc tèxt cömmànds wörk îmmèdîàtèlý.]",
  onboardingTitleSpeech: "[Löcàl vs. clöüd spèèch pröcèssîng]",
  onboardingBodySpeech:
    "[Whèn thè löcàl Ènglîsh mödèl îs înstàllèd, àüdîö stàýs însîdè thîs bröwsèr. Îf ànöthèr làngüàgè fàlls bàck tö bröwsèr spèèch sèrvîcès, Vàÿü àsks ýöür pèrmîssîön bèförè èvèrý rècördîng. Mîcröphönè àccèss îs rèqüèstèd önlý whèn ýöü chöösè vöîcè.]",
  onboardingTitleMic: "[Öptîönàl mîcröphönè chèck]",
  onboardingBodyMic:
    "[Tèst ýöür mîcröphönè sîgnàl lîvè, ör skîp tö cöntînüè wîth kèýböàrd-önlý înpüt.]",
  onboardingListening: "[Lîstènîng…]",
  onboardingMicLevel: "[Önböàrdîng mîcröphönè lèvèl]",
  onboardingTitleSample: "[Trý à sàfè sýnthètîc cömmànd]",
  onboardingBodySample:
    "[Löàd à hàrmlèss prèvîèw cömmànd întö thè cömpösèr. Ýöü càn rèvîsît thîs güîdè ànýtîmè în Sèttîngs → Gènèràl.]",
  onboardingTrySample: "[Trý “Lîst èvènts”]",
  onboardingWorkflow: "[Èxàmplè wörkflöw: týpè à cömmànd, rèvîèw thè plàn, thèn àpprövè önlý îf ýöü wànt thè àctîön.]",
  onboardingTitleProviders: "[Prövîdèr sèütp]",
  onboardingBodyProviders: "[Prövîdèr kèýs stày în thè èngînè. Thîs scrèèn shöws whèthèr èàch prövîdèr îs cönfîgürèd ànd nèvèr àsks för à sècrèt.]",
  onboardingProvidersUnavailable: "[Prövîdèr stàtüs îs ünàvàîlàblè.]",
  onboardingBack: "[Bàck]",
  onboardingNext: "[Nèxt]",
  onboardingFinish: "[Fînîsh]",
  nativeOrbCommand: "[Cömmànd]",
  nativeOrbSpeak: "[Spèàk]",
  nativeOrbFinish: "[Fînîsh]",
  nativeOrbSend: "[Sènd]",
  nativeOrbNotPaired: "[Nöt pàîrèd]",
  nativeOrbStopListening: "[Stöp lîstènîng]",
  nativeOrbStop: "[Stöp]",
  nativeOrbMicOn: "[Mîc ön]",
  nativeOrbPcOn: "[PC cöntröl ön]",
  nativeOrbOpen: "[Öpèn Vàÿü]",
  nativeOrbCollapse: "[Cöllàpsè]",
  nativeOrbDialog: "[Vàÿü flöàtîng cöntröl]",
  nativeOrbCancel: "[Càncèl]",
  nativeOrbSwap: "[Swàp sîdès]",
  nativeOrbApprove: "[Àpprövè]",
  nativeOrbUndo: "[Ündö]",
  nativeOrbPairFirst: "[Öpèn Vàÿü ànd pàîr tö stàrt.]",
  nativeOrbPlaceholder: "[Trý: öpèn Nötèpàd]",
  nativeOrbChangeOrAsk: "[Chàngè ìt ör àsk àböüt ìt]",
  nativeOrbButton:
    "[Vàÿü, {state}{mic}. {action} thè flöàtîng cöntröl. Dràg ör üsè àrröw kèÿs tö mövè.]",
  nativeOrbExpand: "[Öpèn]",
  nativeOrbMicActive: "[, mîcröphönè àctîvè]",
  taskRunInAgent: "[Rün în Àgènt mödè]",
  taskProposedPlan: "[Pröpösèd plàn (v{version}) · Nöt èxècütèd]",
  taskChooseWindow: "[Chöösè à wîndöw]",
  taskReviewBefore: "[Rèvîèw bèförè àpprövàl · v{version}]",
  taskApprovalId: "[Àpprövàl ÎD: {id}]",
  taskExpires: "[ · Èxpîrès {time}]",
  taskRecipient: "[ · Rècîpîènt: {name}]",
  taskPath: "[ · Pàth: {path}]",
  taskUpdatedRecipient: "[Üpdàtèd rècîpîènt]",
  taskExactRecipient: "[Èxàct rècîpîènt nàmè]",
  taskUpdateReverify: "[Üpdàtè & rè-vèrîfý]",
  taskPreviewOnly: "[Prèvîèw önlý · Mèssàgîng ünàvàîlàblè]",
  taskSwapSides: "[Swàp sîdès]",
  taskEditTarget: "[Èdît tàrgèt]",
  taskWhichContact: "[Whîch cöntàct?]",
  taskStopCheckpoint: "[Stöp càncèls àt thè nèxt sàfè chèckpöînt.]",
  replacePendingPlan: "[Rèplàcè thè pèndîng plàn wîth thîs nèw rèqüèst?]",
  taskOutcomeUncertain: "[Öütcömè üncèrtàîn — vèrîfý bèförè rètrýîng]",
  taskVerifyState: "[Vèrîfý cürrènt stàtè]",
  taskReadAloud: "[Rèàd àlöüd]",
  taskCopySummary: "[Cöpý sümmàrý]",
  taskCitations: "[Cîtàtîöns]",
  taskLinkBlocked: "[Lînk blöckèd]",
  taskVoiceTranscript: "[Vöîcè trànscript]",
  taskCopied: "[Cöpîèd]",
  taskEdit: "[Èdît]",
  taskCorrect: "[Cörrèct rèqüèst]",
  taskCorrectNotice: "[Cörrèct thè rèqüèst. Thè èàrlîèr tàsk stàýs în hîstörý.]",
  taskBlockedPlain: "[Thîs àctîön wàs blöckèd ànd dîd nöt rün.]",
  taskBlockedAlternative: "[Ýöü càn àsk för à rèàd-önlý ànswèr înstèàd.]",
  taskAskInstead: "[Àsk înstèàd]",
  taskSteps: "[Stèps ({count})]",
  taskPutWindowsBack: "[Püt wîndöws bàck]",
  taskUndo: "[Ündö]",
  taskUndoN: "[Ündö {n}]",
  taskDeleteNote: "[Dèlètè thàt nötè]",
  taskIdDevice: "[Tàsk {id} · Dèvîcè: {device}]",
  taskRuleRisk: "[Rülè: {rule} · Rîsk: {risk} · ÎD: {id}]",
  taskStatusPlanned: "[plànnèd]",
  taskStatusAwaiting: "[àwàîtîng cönfîrmàtîön]",
  taskStatusExecuting: "[èxècütîng]",
  taskStatusCompleted: "[cömplètèd]",
  taskStatusCancelled: "[càncèllèd]",
  taskStatusFailed: "[fàîlèd]",
  taskStatusBlocked: "[blöckèd]",
  taskStatusUncertain: "[üncèrtàîn]",
  taskElapsed: "[Èlàpsèd {ms} ms]",
  taskSecretHidden: "[hîddèn]",
  taskEvidence: "[Èvîdèncè {id}]",
  taskApprovalExpired: "[Thîs àpprövàl èxpîrèd. Àsk àgàîn bèförè àpprövîng.]",
  taskApprovalUnbound: "[Thîs àpprövàl îs mîssîng îts bîndîng. Àsk àgàîn bèförè àpprövîng.]",
  taskApprovalInvalidated: "[Thè prèvîöüs àpprövàl nö löngèr àpplîès. Rèvîèw thè üpdàtèd rèqüèst.]",
  orbStateIdle: "[Îdlè]",
  orbStateTranscribing: "[Trànscrîbîng]",
  orbStateThinking: "[Thînkîng]",
  orbStatePlanning: "[Plànnîng]",
  orbStateWaiting: "[Wàîtîng för àpprövàl]",
  orbStateApplying: "[Àpplýîng]",
  orbStateStopped: "[Stöppèd]",
  orbStateCompleted: "[Cömplètèd]",
  orbStateFailed: "[Fàîlèd]",
  orbDialog: "[Vàÿü flöàtîng àssîstànt]",
  orbMicOn: "[ · Mîc ÖN]",
  orbMute: "[Mütè mîcröphönè]",
  orbUnmute: "[Ünmütè mîcröphönè]",
  orbCollapse: "[Cöllàpsè flöàtîng pànèl]",
  orbModeSelector: "[Flöàtîng mödè sèlèctör]",
  orbLiveMic: "[Lîvè mîcröphönè sîgnàl lèvèl]",
  orbDraft: "[Flöàtîng cömmànd dràft]",
  orbPlaceholder: "[Týpè à {mode} cömmànd…]",
  orbHint: "[Stàýs însîdè thîs pàgè. Thè Wîndöws ànd Àndröîd àpps flöàt övèr öthèr àpps.]",
  orbButton: "[Vàÿü flöàtîng örb: {state}{mic}. Dràg ör üsè àrröw kèÿs tö mövè, ör près tö {action}.]",
  orbExpandAction: "[èxpànd]",
  orbCollapseAction: "[cöllàpsè]",
  orbMicActiveSuffix: "[, mîcröphönè àctîvè]",
  paletteTitle: "[Cömmànd pàlèttè]",
  palettePlaceholder: "[Jümp tö mödè, tàb, ör sèttîng… (↑↓ Èntèr Èsc)]",
  paletteClose: "[Clösè cömmànd pàlèttè]",
  paletteCommands: "[Pàlèttè cömmànds]",
  paletteNoMatch: "[Nö màtchîng cömmànds.]",
  paletteUnavailable: "[ünàvàîlàblè]",
  paletteCategoryMode: "[Mödè]",
  paletteCategoryTab: "[Tàb]",
  paletteCategoryWorkspace: "[Wörkspàcè]",
  paletteCategoryView: "[Vîèw]",
  paletteCategoryNative: "[Nàtîvè]",
  paletteStopWork: "[Stöp cürrènt wörk]",
  paletteTitleHint: "[Cömmànd pàlèttè (Ctrl+Shîft+P)]",
  sessionExpiredNotice: "[Sèssîön èxpîrèd. Pàîr àgàîn.]",
  engineUnreachableNotice: "[Èngînè ünrèàchàblè. Chèck thè cönnèctîön ànd rèfrèsh hîstòrý.]",
  requestInterruptedNotice: "[Rèqüèst întèrrüptèd. Chèck hîstòrý bèförè rètrýîng.]",
  requestTimedOutNotice: "[Rèqüèst tîmèd öüt. Chèck hîstòrý bèförè rètrýîng.]",
  requestAlreadyRunning: "[À rèqüèst îs àlrèàdý rünnîng. Càncèl ìt ör wàît för ìt tö fînîsh.]",
  settingsLastWrite: "[Sèttîngs üsèd thè làtèst wrîtè. Thîs wîndöw döès nöt mèrgè twö èdîts.]",
  permissionGrantConfirm: "[Grànt {title} ön thîs dèvîcè?]",
  dictateListeningStatus: "[Dîctàtè stàtüs: lîstènîng.]",
  requestFailedNotice: "[Rèqüèst fàîlèd]",
  enableMicNotice: "[Ènàblè Mîcröphönè & Vöîcè în Pèrmîssîöns fîrst.]",
  secretNotSaved: "[Thàt lööks lîkè à pàsswörd, cödè ör öthèr sècrèt, sö Vàýü dîdn’t üsè ör sàvè ìt.]",
  replaceDraftConfirm: "[Rèplàcè thè cürrènt dràft wîth dîctàtîön?]",
  disconnectConfirm: "[Dîscönnèct ànd dîsmîss tàb rèmîndèrs?]",
  signedOutUnconfirmed: "[Sîgnèd öüt hèrè. Thè èngînè dîdn’t cönfîrm, sö îts sèssîön ènds wîthîn thè höür.]",
  modeAskNotice: "[Àsk mödè: strîctlý rèàd-önlý.]",
  modePlanNotice: "[Plàn mödè: pröpösàls önlý, zèrö èxècütîön.]",
  modeResearchNotice: "[Rèsèàrch mödè: gröündèd lîvè sèàrch (rèàd-önlý).]",
  modeAgentNotice: "[Àgènt mödè: pölîcý-gàtèd èxècütîön.]",
  undoStepConfirm: "[Ündö thîs stèp?]",
  deletePreferenceConfirm: "[Dèlètè prèfèrèncè?]",
  deleteProjectConfirm: "[Dèlètè pröjèct?]",
  deleteContactConfirm: "[Dèlètè cöntàct?]",
  wipeMemoryConfirm: "[Dèlètè prèfèrèncès, pröjècts, cöntàcts, pàttèrns ànd röütînès?]",
  checkingPc: "[Chèckîng ýöür PC…]",
  pcControlUnavailable: "[PC cöntröl îsn’t àvàîlàblè.]",
  grantPcControl: "[Grànt PC cöntröl în Pèrmîssîöns fîrst.]",
  couldntCheckPc: "[Cöüldn’t chèck ýöür PC. Trý àgàîn.]",
  chooseReminderTime: "[Chöösè à tîmè bètwèèn önè sècönd ànd 24 höürs.]",
  checkRemindersAfterReconnect: "[Chèck thè sàvèd rèmîndèrs àftèr rècönnèctîng bèförè rètrýîng.]",
  sensitiveSearchDisabled: "[Sènsîtîvè sèàrchès àrè dîsàblèd.]",
  enableBrowserLinks: "[Ènàblè bröwsèr lînks în Pèrmîssîöns fîrst.]",
  dueNow: "[Düè nöw]",
  privateReminderAlert: "[Prîvàtè rèmîndèr àlèrt]",
  dismissReminder: "[Dîsmîss]",
  scheduledReminders: "[Schèdülèd rèmîndèrs]",
  postponeReminder: "[Pöstpönè 10 mîn]",
  cancelReminder: "[Càncèl rèmîndèr]",
  removeReminder: "[Rèmövè]",
  completedReminders: "[Cömplètèd rèmîndèrs]",
  failedReminders: "[Fàîlèd rèmîndèr dèlîvèrý]",
  editReminderTime: "[Nèw rèmîndèr tîmè]",
  saveReminderTime: "[Sàvè rèmîndèr tîmè]",
  reminderSaved: "[Sàvèd bý thè èngînè. Thîs wîndöw döès nöt kèèp à clöüd tîmèr îf thè èngînè stöps.]",
  reminderMuted: "[Rèmîndèr söünd îs mütèd.]",
  reminderDelivery: "[Dèlîvèrý]",
  latestPlan: "[Làtèst plàn]",
  allowedResearchHosts: "[Àllöwèd rèsèàrch hösts:]",
  noTaskActive: "[Nö tàsk àctîvè.]",
  activityLog: "[Àctîvîtý lög]",
  presentationOrbHidden: "[Prîvàtè prèvîèw hîddèn dürîng prèsèntàtîön.]",
  openVayuForLink: "[Öpèn Vàÿü tö rèvîèw thîs lînk.]",
  earlierRequestWaiting: "[Àn èàrlîèr rèqüèst îs wàîtîng. Öpèn Vàÿü tö rèvîèw ìt.]",
  primaryNavigation: "[Prîmàrý nàvîgàtîön]",
  voiceAssistantLabel: "[VÖÎCÈ ÀSSÎSTÀNT]",
  restoringSessionTitle: "[Rèstörîng thîs PC sèssîön]",
  restoringSessionHelp: "[Chèckîng thè sàvèd sèssîön. Thè pàîrîng kèý îs nöt störèd.]",
  encryptedMemoryTitle: "[Èncrýptèd Mèmörý]",
  wipeMemoryAction: "[Wîpè Mèmörý]",
  memoryCounts: "[Prèfèrèncès: {preferences} · Cöntàcts: {contacts} · Pröjècts: {projects}]",
  collectionPaused: "[ · Cöllèctîön pàüsèd]",
  fieldName: "[Nàme]",
  fieldValue: "[Vàlüè]",
  save: "[Sàvè]",
  edit: "[Èdît]",
  delete: "[Dèlètè]",
  routinesTitle: "[Röütînès]",
  noRoutines: "[Nö röütînès cönfîgürèd ýèt.]",
  securityPermissionsTitle: "[Sècürîtý & Grànülàr Pèrmîssîöns]",
  accountPermissionsHelp: "[Thèsè àccöünt pèrmîssîöns àrè störèd bý thè èngînè.]",
  localPermissionsHelp: "[Löcàl PC cöntröl îs à dèvîcè pèrmîssîön. Ît îs sèpàràtè fröm àccöünt pèrmîssîöns.]",
  permissionInventoryHelp: "[Èàch pèrmîssîön îs lîstèd ön îts öwn. Rèvîèw shöws thè scöpè wîthöüt chàngîng thè grànt.]",
  permissionDataSources: "[Dàtà söürcès]",
  permissionIntegrations: "[Întègràtîöns]",
  permissionTools: "[Tööls]",
  permissionDevices: "[Dèvîcè pèrmîssîöns]",
  permissionScope: "[Scöpè: {scope}]",
  permissionWrites: "[Înclüdès wrîtès]",
  permissionNoWrites: "[Döès nöt înclüdè wrîtès]",
  permissionExternal: "[Înclüdès èxtèrnàl cömmünîcàtîön]",
  permissionNoExternal: "[Döès nöt înclüdè èxtèrnàl cömmünîcàtîön]",
  permissionReview: "[Rèvîèw {title}]",
  permissionReviewing: "[Rèvîèwîng {title}. Scöpè: {scope}.]",
  grantOs: "[Gràntèd bý thè öpèràtîng sýstèm ör thîs dèvîcè]",
  grantBackend: "[Gràntèd bý thè bàckènd]",
  grantIntegration: "[Gràntèd bý àn întègràtîön]",
  grantDevice: "[Gràntèd för thîs dèvîcè]",
  grantTaskContext: "[Cürrènt tàsk cöntèxt: {context}]",
  allowMic: "[Càptürès mîcröphönè àüdîö ön thîs dèvîcè.]",
  allowCalendar: "[Rèàds ànd wrîtès Vàýü càlèndàr èvènts ànd rèmîndèrs.]",
  allowResearch: "[Sènds à rèsèàrch qüèrý tö àn èxtèrnàl sèàrch prövîdèr.]",
  allowPc: "[Àllöws àpprövèd àctîöns ön thîs PC.]",
  allowUnknown: "[Thè èngînè dîd nöt lîst whàt thîs scöpè àllöws.]",
  hardBlockedCategories: "[Hàrd-blöckèd càtègörîès:]",
  browserLinks: "Browser links",
  browserLinksHelp: "[Rèvîèw sèàrch, Màps, Càlèndàr ör ÝöüTübè lînks bèförè öpènîng.]",
  calendarEventsHelp: "[Düràblè Vàÿü càlèndàr & rèmîndèrs (èncrýptèd chèckpöînts).]",
  revoked: "[Rèvökèd]",
  controlThisPc: "[Cöntröl thîs PC]",
  pcControlHelp: "[Whîlè thîs îs ön, àpprövèd cömmànds fröm ýöür pàîrèd dèvîcès rün hèrè. Ît türns öff whèn Vàÿü clösès. Prèss {stopKey} tö stöp àt àný tîmè, ör Èscàpè whîlè àn àctîön rüns.]",
  pcOn: "[Ön]",
  pcOff: "[Öff]",
  turnOn: "[Türn ön]",
  turnOff: "[Türn öff]",
  grantPcControlAbove: "[Grànt PC cöntröl àbövè bèförè türnîng thîs ön.]",
  openFloatingControl: "[Öpèn thè flöàtîng cöntröl]",
  stopAndTurnOff: "[Stöp ànd türn öff]",
  allowedApps: "[Àllöwèd àpps]",
  allowedAppsHelp: "[Vàÿü càn önlý öpèn ànd cöntröl thè àpps ýöü àllöw hèrè.]",
  findAnApp: "[Fînd àn àpp]",
  readingInstalledApps: "[Rèàdîng înstàllèd àpps…]",
  installedAppsUnavailable: "[Înstàllèd àpps àrè ünàvàîlàblè.]",
  pcRefusedChange: "[Thîs PC rèfüsèd thè chàngè.]",
  pairingQr: "[Pàîrîng QR cödè för ýöür phönè]",
  phonesCantReach: "[Phönès càn’ṫ rèàch thîs èngînè ýèt. Rèstàrt ît wîth thè --làn öptîön tö pàîr önè.]",
  phoneStatusUnavailable: "[Phönè pàîrîng stàtüs îs ünàvàîlàblè.]",
  pcStatusUnavailable: "[PC cöntröl stàtüs îs ünàvàîlàblè.]",
  noPairedDevices: "[Nö phönè ör öthèr dèvîcè îs pàîrèd.]",
  pairAPhone: "[Pàîr à phönè]",
  phoneStepNetwork: "[Cönnèct thè phönè tö thè sàme nètwörk às thîs PC.]",
  phoneStepScan: "[Scàn thè QR cödè, ör pàstè thè cöpîèd lînk întö Vàÿü ön thè phönè.]",
  phoneStepCode: "[Chèck thàt thè phönè shöws {address}, thèn èntèr thè önè-tîmè cödè.]",
  pairingLinkCopied: "[Pàîrîng lînk cöpîèd.]",
  couldntCopyLink: "[Cöüldn’t cöpý thè lînk.]",
  copyLink: "[Cöpý lînk]",
  vaultTitle: "[Öwnèr ÀÎ Vàült (Öwnèr-Önlý)]",
  reauthFresh: "[Rèàüth frèsh ({seconds}s)]",
  reauthRequired: "[Rèàüth rèqüîrèd]",
  vaultHelp: "[Wrîtè-önlý èncrýptèd crèdèntîàl règîstrý. Ràw ÀPÎ kèýs àrè nèvèr rètürnèd bý thè sèrvèr, störèd în löcàlStöràgè, ör èxpösèd tö thè àssîstànt chàt.]",
  reauthKeyLabel: "Owner re-authentication key",
  reauthPlaceholder: "[Öwnèr pàîrîng kèý tö rè-àüthèntîcàtè]",
  reauthenticate: "[Rè-àüthèntîcàtè]",
  addCredentialHeading: "[Àdd prövîdèr crèdèntîàl (wrîtè-önlý)]",
  vaultProvider: "Vault provider",
  credentialLabel: "Credential label",
  credentialLabelPlaceholder: "[Làbèl (è.g. Pröd Kèý 1)]",
  projectGroup: "Project group",
  apiSecret: "API secret value",
  apiSecretPlaceholder: "[Pàstè ÀPÎ kèý (clèàrèd ön sübmît ör càncèl)]",
  saveCredential: "Save credential",
  clear: "[Clèàr]",
  storedCredentials: "[Störèd crèdèntîàls ({count})]",
  searchVault: "[Sèàrch vàült crèdèntîàls]",
  searchLabelGroup: "[Sèàrch làbèl/gröüp]",
  filterProvider: "[Fîltèr vàült prövîdèr]",
  allProviders: "[Àll prövîdèrs]",
  filterStatus: "[Fîltèr vàült stàtüs]",
  allStatuses: "[Àll stàtüsès]",
  enabled: "[Ènàblèd]",
  disabled: "[Dîsàblèd]",
  noCredentials: "No credentials match the current filter.",
  hintGroup: "[Hînt: {hint} · Gröüp: {group} · v{version}]",
  reentryRequired: "[ · Rè-èntrý rèqüîrèd]",
  test: "Test",
  impact: "Impact",
  rotate: "[Rötàtè]",
  disable: "[Dîsàblè]",
  enable: "[Ènàblè]",
  revoke: "Revoke",
  revokeNamed: "Revoke {label}",
  revokeConfirm: "[Rèvökè ànd rèmövè '{label}' fröm thè öwnèr vàült? Làtèr rèqüèsts cànnöt üsè thîs kèý. Öthèr crèdèntîàls stày ünchàngèd.]",
  revokedDeleted: "[Crèdèntîàl rèvökèd ànd dèlètèd îmmèdîàtèlý.]",
  credentialStatus: "[Crèdèntîàl {status}.]",
  previous: "[Prèvîöüs]",
  next: "[Nèxt]",
  showingRange: "[Shöwîng {from}–{to} öf {total}]",
  rotateHeading: "[Rötàtè crèdèntîàl (v{from} → v{to})]",
  newRotatedSecret: "[Nèw rötàtèd sècrèt]",
  newSecretValue: "[Nèw sècrèt vàlüè]",
  applyRotation: "[Àpplý rötàtîön]",
  impactPreview: "Impact preview ({provider})",
  close: "[Clösè]",
  modelCatalog: "[Mödèl càtàlög]",
  configured: "[cönfîgürèd]",
  notConfigured: "[nöt cönfîgürèd]",
  enableModel: "[Ènàblè mödèl {id}]",
  couldNotToggleModel: "[Cöüld nöt tögglè mödèl.]",
  spendOversight: "[Spènd övèrsîght (èstîmàtèd)]",
  estimate: "[èstîmàtè]",
  usageLine: "[{tokens} tökèns · {pct}% ütîlîzèd · Hàrd stöp: {stop}]",
  hardStopOn: "[ön]",
  hardStopOff: "[öff]",
  monthlyBudget: "[Mönthlý büdget ÜSD]",
  perTaskBudget: "[Pèr tàsk büdget ÜSD]",
  updateCaps: "[Üpdàtè càps]",
  budgetUpdated: "[Büdget càps üpdàtèd.]",
  vaultAudit: "[Sànîtîzèd vàült àüdît]",
  vaultLoadFailed: "[Fàîlèd tö löàd öwnèr vàült.]",
  vaultLoading: "[Löàdîng öwnèr vàült.]",
  vaultLoaded: "[Öwnèr vàült löàdèd.]",
  ownerDashboardHelp: "[Thîs öwnèr dàshböàrd îs sèpàràtè fröm thè àssîstànt. Ördînàrý cömmànds stày ön Àssîstànt.]",
  showAdvancedInspection: "[Shöw àdvàncèd înspèctîön]",
  hideAdvancedInspection: "[Hîdè àdvàncèd înspèctîön]",
  providerInstruction: "[Pàstè thè {provider} kèý fröm thàt prövîdèr. Ît îs störèd wrîtè-önlý ànd îs nöt shöwn àgàîn.]",
  duplicateCredential: "[À crèdèntîàl nàmèd {label} îs àlrèàdý störèd. Sàvîng àdds ànöthèr kèý wîth thè sàmè làbèl.]",
  credentialHealthy: "[Hèàlthý]",
  credentialUntested: "[Üntèstèd]",
  credentialExpired: "[Èxpîrèd]",
  credentialLimited: "[Lîmîtèd]",
  credentialInvalid: "[Învàlîd]",
  credentialDisabledState: "[Dîsàblèd]",
  credentialRevokedState: "[Rèvökèd]",
  lastValidated: "[Làst vàlîdàtèd {time}]",
  lastValidatedMissing: "[Làst vàlîdàtèd tîmè îs nöt àvàîlàblè.]",
  credentialRetryHint: "[Thè crèdèntîàl chàngè dîd nöt fînîsh. Èntèr thè sècrèt àgàîn îf nèèdèd, thèn rètrý.]",
  retryCredentialSave: "[Rètrý crèdèntîàl sàvè]",
  retryCredentialAction: "[Rètrý crèdèntîàl àctîön]",
  couldNotUpdateCredential: "[Cöüld nöt üpdàtè thè crèdèntîàl.]",
  reauthVerified: "[Öwnèr rè-àüthèntîcàtîön vèrîfîèd.]",
  reauthFailed: "[Rè-àüthèntîcàtîön fàîlèd.]",
  credentialSaved: "[Crèdèntîàl sàvèd sècürèlý (wrîtè-önlý; ràw vàlüè clèàrèd fröm bröwsèr).]",
  couldNotAddCredential: "[Cöüld nöt àdd crèdèntîàl.]",
  rotatedOverlap: "[Crèdèntîàl rötàtèd wîth 300s övèrlàp.]",
  rotationFailed: "[Rötàtîön fàîlèd.]",
  onlyInThisTab: "[Önlý în thîs tàb]",
  ideaNote: "[Tàkè à nötè]",
  ideaEvent: "[Plàn àn èvènt]",
  ideaRemind: "[Rèmînd mè]",
  ideaSearch: "[Sèàrch thè wèb]",
  exampleCategoryNotes: "[Nötès]",
  exampleCategoryCalendar: "[Càlèndàr]",
  exampleCategoryReminders: "[Rèmîndèrs]",
  exampleCategorySearch: "[Sèàrch]",
  filterTasksByDate: "[Fîltèr tàsks bý dàtè]",
  filterAllDates: "[Àll dàtès]",
  filterToday: "[Tödàý]",
  filterTasksByDevice: "[Fîltèr tàsks bý dèvîcè]",
  filterAllDevices: "[Àll dèvîcès]",
  taskReuseAnswer: "[Rèüsè ànswèr]",
  taskOpenAnswer: "[Öpèn ànswèr]",
  taskOpenedAnswer: "[Öpènèd ànswèr]",
  feedbackLabel: "[Whàt wènt wröng?]",
  feedbackUnclear: "[Ünclèàr]",
  feedbackWrong: "[Wröng rèsült]",
  feedbackSlow: "[Töà slöw]",
  feedbackOther: "[Sömèthîng èlsè]",
  feedbackSaved: "[Fèèdbàck sàvèd för thîs sèssîön. Nö frèè-tèxt nötè wàs störèd.]",
  paletteFavorite: "[Fàvörîtè]",
  paletteUnfavorite: "[Rèmövè fàvörîtè]",
  paletteHarmless: "[Hàrmlèss èxàmplè]",
  taskRename: "[Rènàmè tàsk]",
  taskSaveTitle: "[Sàvè tîtlè]",
  taskPin: "[Pîn tàsk]",
  taskUnpin: "[Ünpîn tàsk]",
  taskArchive: "[Ärchîvè tàsk]",
  taskRestore: "[Rèstörè tàsk]",
  taskExport: "[Èxpört tàsk]",
  showArchived: "[Shöw ärchîvèd]",
  taskKindConversation: "[Cönvèrsàtîön tàsk]",
  taskKindPlan: "[Sàvèd plàn]",
  taskKindJob: "[Rünnîng jöb]",
  taskCopyCode: "[Cöpý cödè]",
  taskAnswerTable: "[Ànswèr tàblè]",
  taskWeakEvidence: "[Thè söürcès dö nöt füllý süppört thîs ànswèr.]",
  taskAnswerRecovered: "[Thè ànswèr îs shöwn às plàîn tèxt àftèr à dîsplày pröblèm.]",
  modeHelpAsk: "[Rèàd-önlý ànswèrs]",
  modeHelpPlan: "[Pröpösàl önlý · nö mütàtîön]",
  modeHelpAgent: "[Pölîcý-gàtèd àctîöns]",
  modeNotUpgraded: "[Thè rèsült üsèd {returned}. Ýöür sèlèctèd mödè stàyèd {requested}.]",
  modeHelpQuick: "[Lîst èvènts · Shöw mý càlèndàr · Öpèn Màps, Càlèndàr ör ÝöüTübè]",
  modeHelpReview: "[Rèvîèw bèförè sèndîng]",
  noResearchHosts: "[Nönè]",
  composerMode: "[Cömpösèr mödè]",
  modeHeldNotice: "[{mode} àpplîès àftèr thîs tàsk fînîshès.]",
  modeUnavailable: "[{mode} îs ünàvàîlàblè. {reason}]",
  shareLinkPrompt: "[Shàrè thîs àddrèss wîth àn èxtèrnàl sîtè?]",
  openInNewTab: "[Öpèn în nèw tàb]",
  composerShortcuts: "[Èntèr · Shîft+Èntèr nèwlînè · Ctrl/⌘K · Shîft+P]",
  composerStatus: "[Cömpösèr stàtüs]",
  modelStatusUnavailable: "[Mödèl stàtüs ünàvàîlàblè]",
  modelStatus: "[Mödèl {model}]",
  deviceThisSession: "[Thîs sèssîön]",
  browserNativeMissing: "[Thîs bröwsèr pàgè cànnöt üsè thè tràý, àlwàýs-ön-töp cöntröl, ör PC cöntröl. Öpèn thè Wîndöws àpp tö ènàblè thösè.]",
  pcControlOn: "[PC cöntröl ön]",
  pcControlOff: "[PC cöntröl öff]",
  noMatchingSettings: "[Nö màtchîng sèttîngs.]",
  capabilityUnavailable: "[Càpàbîlîtý învèntörý îs ünàvàîlàblè.]",
  taskRetry: "[Rètrý]",
  taskRetryNeedsSend: "[Sènd àgàîn önlý àftèr ýöü rèvîèw thîs àctîön.]",
  taskBranch: "[Brànch]",
  deviceStatusUnavailable: "[Dèvîcè stàtüs ünàvàîlàblè]",
  devicePairedCount: "[{count} pàîrèd dèvîcès]",
  providerStatusUnavailable: "[Prövîdèr stàtüs îs ünàvàîlàblè.]",
  noToolsListed: "[Nö töols àrè lîstèd.]",
  composerNoPairedDevice: "[Nö pàîrèd dèvîcè]",
  taskAction: "[Àctîön {action}]",
  taskTarget: "[Tàrgèt {target}]",
  taskPayload: "[Pàýlöàd {payload}]",
  taskConsequence: "[Cönsèqüèncè: {reason}]",
  taskEditRequest: "[Èdît rèqüèst]",
  taskExternalConsequence: "[Thîs sènds înförmàtîön öütsîdè Vàÿü.]",
  suggestionUnavailable: "[{name} îs ünàvàîlàblè. {reason}]",
  suggestionsNeedInventory: "[Süggèstîöns wàît för thè càpàbîlîtý învèntörý.]",
  taskUserText: "[Ýöür rèqüèst]",
  taskAssistantOutput: "[Àssîstànt rèsült]",
  taskToolResults: "[Tööl rèsülts]",
  taskNoToolResult: "[Nö tööl rèsült ýèt.]",
  taskNotComplete: "[Thîs rèsült îs nöt cömplètè. À stèp îs stîll pèndîng, în prögrèss, ör üncèrtàîn.]",
  taskObjective: "[Öbjèctîvè]",
  taskContext: "[Cöntèxt: {device}]",
  taskExecutesOn: "[Thîs àctîön wîll rün ön {device}.]",
  taskChecklist: "[Chècklîst]",
  taskProgress: "[{done} öf {total} stèps süccèèdèd.]",
  taskStepReason: "[Rèàsön: {reason}]",
  taskNeedsApproval: "[Thîs stèp nèèds àpprövàl bèförè ît rüns.]",
  taskNeedsHardware: "[Thîs stèp nèèds {target}.]",
  taskNoEstimate: "[Nö tîmè èstîmàtè îs shöwn bècàüsè thîs tàsk hàs nö mèàsürèd düràtîön.]",
  stepPending: "[Pèndîng]",
  stepInProgress: "[În prögrèss]",
  stepSucceeded: "[Süccèèdèd]",
  stepFailed: "[Fàîlèd]",
  stepCanceled: "[Càncèlèd]",
  stepSkipped: "[Skîppèd]",
  stepUncertain: "[Üncèrtàîn]",
  stepStopping: "[Stöppîng]",
  deviceListUnavailable: "[Pàîrèd dèvîcè lîst îs ünàvàîlàblè.]",
  diagnosticsUnavailable: "[Dîàgnöstîcs àrè ünàvàîlàblè.]",
  reminderMeta: "[{when} · {status} · {deliveryLabel} {delivery}]",
  reminderAlarm: "[{when} · {title} · {scope}]",
  reminderPreview: "[Prèvîèw önlý · {title} · {when} ({tz}) · {target}. Nöthîng schèdülèd. Üsè Àgènt tö schèdülè.]",
  untestedDisplayLanguages: "[Ènglîsh îs thè chèckèd dîsplày làngüàgè. Tèlügü hàs à cömplètè dîsplày càtàlög thàt hàs nöt hàd à nàtîvè-spèàkèr rèàdàbîlîtý rèvîèw. èn-XA ànd àr-XA àrè làýöüt tèsts, ànd àr-XA îs pàrtîàl. Öthèr làngüàgès àrè nöt dîsplày-tèstèd.]",
  reminderPreviewTab: "[thîs tàb önlý]",
  reminderPreviewAccount: "[ýöür pàîrèd àccöünt]",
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
  attachFile: "إرفاق ملف",
  removeAttachment: "إزالة المرفق",
  attachmentReady: "تم فحص المرفق في البيئة المحلية. لم يُرسل محتوى الملف.",
  attachmentUnsupported: "لا يمكن استخدام هذا المرفق.",
  attachmentTooLarge: "المرفق أكبر من 5 ميغابايت.",
  attachmentInspectFailed: "تعذر فحص المرفق.",
  reviewRecognizedText: "راجع النص المتعرّف عليه قبل الإرسال.",
  deleteTranscript: "حذف النص المكتوب",
  useBrowserSpeech: "استخدام تعرّف المتصفح على الكلام",
  speechFallbackHelp: "فشل الكلام المحلي. بقي المسودة. تعرّف المتصفح يسأل قبل أن يبدأ.",
  textModelConsent: "هل تريد إرسال هذا النص إلى محرك Vayu للاستدلال؟ هذه الموافقة منفصلة عن موافقة صوت الميكروفون.",
  textModelDeclined: "لم يُرسل النص. المسودة ما زالت هنا.",
  recognitionPartial: "تعرّف جزئي.",
  recognitionFinal: "تعرّف نهائي.",
  recognitionConfidence: "ثقة المتعرّف {value}.",
  finishDictation: "إنهاء",
  cancel: "إلغاء",
  approvePlan: "اعتماد الخطة",
  settingsTitle: "الإعدادات",
  settingsPath: "مسار الإعدادات",
  settingsBack: "العودة إلى الإعدادات",
  settingsBackToAssistant: "العودة إلى المساعد",
  conversation: "المحادثة",
  openConversation: "فتح المحادثة",
  conversationSession: "جلسة المحادثة",
  approvalDialog: "الموافقة مطلوبة",
  closeApproval: "إغلاق الموافقة",
  reviewApproval: "مراجعة الموافقة",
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
  captureState: "حالة الالتقاط",
  captureIdle: "خامل",
  captureStarting: "بدء",
  captureListening: "استماع",
  captureDecoding: "فك الترميز",
  captureFinalizing: "إنهاء",
  capturePaused: "متوقف مؤقتاً",
  captureError: "خطأ",
  silencePolicy: "بعد بدء الكلام، ينتهي الاستماع بعد 1.5 ثانية من الصمت.",
  endManual: "أُوقفت الإملاء يدويًا.",
  endFinish: "أُنهيت الإملاء يدويًا.",
  endSilence: "انتهت الإملاء بعد الصمت.",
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
  pairingKey: "مفتاح الربط",
  pairingKeyRequired: "أدخل مفتاح الربط.",
  connecting: "جارٍ الاتصال…",
  unsavedKeyNote: "جلسة لمدة ساعة · لا يحفظ Vayu المفتاح في هذا المتصفح",
  speechLanguage: "لغة الكلام",
  mixedLanguageNote: "يبقى النص متعدد اللغات كما كُتب. يعتمد التعرف والترجمة على اللغة المختارة والنموذج.",
  speechLanguageSelected: "لغة الكلام المحددة",
  recognitionLanguage: "لغة التعرّف",
  engineLanguageSelected: "اللغة التي اختارها المحرك",
  engineLanguageNotReported: "لم يبلّغ المحرك عن لغة مختارة.",
  languageIdUnverified: "تحديد اللغة غير موثّق.",
  recognitionNotPerfect: "لا يُدّعى أن التعرّف كامل.",
  recognitionSessionLabel: "جلسة التعرّف",
  recognitionSequenceLabel: "التسلسل",
  localTranscriptsStay: "تبقى النصوص المحلية على هذا الجهاز ما لم تختر مزامنتها.",
  deviceIdsHidden: "معرّفات الأجهزة غير معروضة.",
  sendNeedsText: "الإرسال غير متاح حتى يحتوي الأمر على نص.",
  sendNeedsDictationEnd: "الإرسال غير متاح أثناء الاستماع للإملاء.",
  browserLocalSpeechUnavailable: "النسخ المحلي في المتصفح غير متاح حتى يُختبر.",
  homeRegion: "الصفحة الرئيسية للمساعد",
  homeRecent: "المهام الأخيرة",
  homeNoRecent: "لا توجد مهام أخيرة.",
  runningWork: "عمل قيد التشغيل",
  pendingApproval: "موافقة معلّقة",
  resetLocalEffects: "يعيد هذا السمة والكثافة وحجم النص والتباين والحركة والصوت والتفضيلات المحلية الأخرى. تبقى ذاكرة الخادم كما هي.",
  appearanceDefaults: "الافتراضيات: سمة النظام، كثافة مريحة، مقياس النص 100%.",
  presentationLocal: "يبقى العرض والكثافة والسمة على هذا الجهاز. إدارة مزوّد المالك منفصلة.",
  loadingDevices: "جارٍ تحميل الأجهزة المقترنة…",
  loadingCapabilities: "جارٍ تحميل جرد القدرات…",
  loadingHistory: "جارٍ تحميل سجل المحادثة…",
  loadingReminders: "جارٍ تحميل التذكيرات…",
  assistantState: "حالة المساعد",
  stateIdle: "خامل",
  stateListening: "يستمع",
  stateTranscribing: "ينسخ",
  stateThinking: "يفكر",
  statePlanning: "يخطط",
  suggestionsFollow: "تتبع الاقتراحات الأذونات الحالية والمفضلة المحفوظة.",
  recognitionPath: "مسار التعرف: كلام المتصفح. لا تدّعي هذه النافذة معالجة محلية أو سحابية ما لم يبلّغ المتصفح بذلك.",
  speechStaysLocal: "معالجة الكلام: هذا المتصفح. لا يُرسل صوت الميكروفون إلى المحرك.",
  transcriptStayLocal: "يبقى النص المتعرّف عليه في هذه الجلسة ما لم ترسله. لا تزامن هذه النافذة النصوص إلى جهاز آخر.",
  requestKeptDraft: "لم يكتمل الطلب. تبقى المسودة في مربع الأمر.",
  duplicateDeviceNote: "تبقى الأجهزة ذات الاسم نفسه منفصلة. لا تُعرض المعرّفات.",
  voiceCloneRefused: "لا تُعرض أصوات مستنسخة أو مقلّدة.",
  voiceUnavailable: "الصوت المحدد غير متاح على هذا الجهاز.",
  exportPreferences: "تصدير التفضيلات المحلية",
  preferencesExported: "تم تصدير التفضيلات المحلية. مفاتيح الاقتران والرموز غير مضمّنة.",
  providerChecked: "آخر فحص للمزوّد:",
  settingsScopeNote: "تستخدم الإعدادات مخططًا بإصدار ومقصورًا على الحساب المسجّل على هذا الجهاز.",
  demoPreview: "معاينة تجريبية. لم يُرسل شيء إلى جهاز.",
  suggestedNext: "الإجراءات التالية المقترحة",
  paletteDeviceScope: "هذا الإجراء خارج الجهاز أو المحادثة المحددة.",
  translateAction: "ترجم",
  translateTarget: "ترجم إلى",
  translateSend: "أرسل طلب الترجمة",
  translationPreserved: "حُفظت الأسماء والأرقام والروابط من الطلب.",
  actionDevice: "جهاز الإجراء",
  actionDeviceDesktop: "هذا الحاسوب",
  runsLocally: "تعمل هذه المهمة على هذا الحاسوب.",
  runsOnDevice: "تعمل هذه المهمة على {device}.",
  runsBackend: "تعمل هذه المهمة في الخدمة الخلفية المصرّح بها.",
  stageProposal: "اقتراح إجراء",
  expectedChange: "التغيير المتوقع: {change}",
  stageAccepted: "مهمة مقبولة",
  stageVerified: "اكتمال تم التحقق منه",
  stageUnverified: "اكتملت دون دليل تحقق",
  uncertainKnown: "المعروف حتى الآن: {summary}",
  uncertainNeedsCheck: "ما زال التحقق مطلوبًا قبل إرسال هذا الإجراء مرة أخرى.",
  approvedParameters: "المعلمات المعتمدة: {parameters}",
  approvedMismatch: "المهمة الجارية لم تعد تطابق المعلمات المعتمدة.",
  deviceRevokedNotice: "أُلغي {device}. تبقى الأوامر على هذا الحاسوب حتى تختار جهازًا آخر.",
  notifyTaskUpdates: "أبلغني بتحديثات المهام",
  notifyTaskUpdatesHelp: "يعرض إشعارًا داخل التطبيق عند اكتمال مهمة أو حظرها أو حاجتها إلى قرار.",
  taskUpdateDone: "اكتملت المهمة: {title}",
  taskUpdateBlocked: "حُظرت المهمة: {title}",
  taskUpdateDecision: "مطلوب قرار: {title}",
  taskUpdatePrivate: "تحديث مهمة جاهز.",
  taskUpdateDelivery: "ظهر داخل هذا التطبيق. لا يمكن التحقق من تسليم نظام التشغيل.",
  openNotifiedTask: "فتح المهمة المُبلَّغ عنها",
  notifiedTaskHidden: "تبقى المهمة المُبلَّغ عنها مخفية أثناء إخفاء المعاينات الخاصة.",
  doNotDisturb: "عدم الإزعاج",
  doNotDisturbHelp: "يوقف إشعارات المهام داخل التطبيق حتى تعيد تشغيلها.",
  muteCompletedNotices: "كتم إشعارات الاكتمال",
  muteBlockedNotices: "كتم إشعارات الحظر",
  muteDecisionNotices: "كتم إشعارات القرار",
  muteFailedNotices: "كتم إشعارات الفشل",
  muteNoticeHelp: "تبقى الفئة المكتومة صامتة. تظهر إشعارات المهام الأخرى.",
  osNoticePermission: "إذن إشعارات نظام التشغيل",
  osNoticeHelp: "لا يطلب Vayu إذن الإشعارات. لا يمكن التحقق من تسليم نظام التشغيل.",
  osNoticeUnavailable: "غير متاح",
  hideFloatingOrb: "إخفاء الكرة العائمة",
  displayLanguageHelp: "مستقلة عن لغة الكلام. اللغات التجريبية تختبر الالتفاف والاتجاه.",
  localeEnglish: "الإنجليزية (en)",
  localeLongStrings: "اختبار النصوص الطويلة (en-XA)",
  localeArabicRtl: "اختبار العربية من اليمين (ar-XA · جزئي)",
  localeTelugu: "తెలుగు (te)",
  rtlHelp: "يعكس تدفق مساحة العمل للغات من اليمين.",
  defaultModeHelp: "سؤال للقراءة فقط، أو خطة، أو وكيل مقيد.",
  revisitOnboarding: "إعادة عرض التعريف",
  resetLocalPreferences: "إعادة ضبط التفضيلات المحلية",
  resetLocalConfirm: "إعادة ضبط كل تفضيلات الجهاز؟ ذاكرة الخادم تبقى كما هي.",
  localPreferencesReset: "أُعيد ضبط التفضيلات المحلية.",
  processingLabel: "المعالجة:",
  processingEngine: "بواسطة محرك Vayu المقترن. هذا المسار لا يحتفظ بالتسجيل. كلام المتصفح، عند استخدامه، يطلب الموافقة قبل أن يذهب الصوت إلى مزود الكلام.",
  processingModelMissing: "نموذج الكلام لهذه اللغة غير مثبت. اكتب أمراً.",
  processingVosk: "Vosk المحلي عند تثبيت النموذج (المتصفح يطلب موافقة).",
  processingWasmMissing: "التعرّف المحلي يحتاج WebAssembly. تبقى الكتابة متاحة.",
  processingSimdMissing: "التعرّف المحلي يحتاج SIMD. يبقى كلام المتصفح متاحاً.",
  lastUsedSpeechLanguage: "آخر لغة كلام مستخدمة",
  engineSpeechPacks: "حزم كلام المحرك",
  engineSpeechPacksUnknown: "غير مبلّغ عنها",
  clippingDetected: "المدخلات مقطوعة. لا يُدّعى أن جودة التفريغ مضمونة.",
  speechRuntime: "بيئة كلام المتصفح",
  speechRuntimeWasm: "WebAssembly متاح",
  speechRuntimeNoWasm: "WebAssembly غير متاح",
  speechRuntimeSimd: "SIMD متاح",
  speechRuntimeNoSimd: "SIMD غير متاح",
  removeEnglishPack: "إزالة حزمة الكلام الإنجليزية غير المستخدمة",
  removeEnglishPackConfirm: "إزالة حزمة الكلام الإنجليزية المحلية غير المستخدمة من هذا المتصفح؟ يمكن تنزيلها مرة أخرى لاحقاً.",
  removeEnglishPackDone: "أُزيلت حزمة الكلام الإنجليزية غير المستخدمة من هذا المتصفح.",
  removeEnglishPackBusy: "حزمة الكلام الإنجليزية قيد الاستخدام ولم تُزل.",
  processingBrowser: "تعرف كلام المتصفح (موافقة صريحة مطلوبة إن كان سحابياً).",
  offlineSpeechLimit: "النسخ دون اتصال لا يعني استدلالًا دون اتصال أو تحويل النص إلى كلام دون اتصال.",
  micInputHelp: "بدّل الدخل دون تدفقات قديمة.",
  systemDefault: "افتراضي النظام",
  outputDetected: "مخارج مكتشفة (التوجيه يعتمد على دعم المتصفح).",
  outputUnavailable: "المتصفح لا يعرض تبديل جهاز الإخراج.",
  outputSpeechUsesSystem: "الردود المنطوقة تستخدم مخرج النظام. مسار التشغيل هذا لا يمكنه اختيار جهاز آخر.",
  micTestHelp: "مقياس إشارة RMS من الدخل الحي.",
  sampleCommand: "استخدم أمراً تجريبياً",
  speechTimingOnly: "توقيت الكلام محلي ولا يحتفظ بالنص.",
  privateInputHidden: "المدخل الخاص مخفي",
  captureFormat: "تنسيق الالتقاط",
  speechIsolation: "الكلام المحلي يستخدم عامل vosk-browser المثبّت ولا يحتاج عزلاً عبر الأصول.",
  speechPackPin: "حزمة الكلام المثبتة",
  downloadEnglishPack: "تنزيل حزمة الكلام الإنجليزية",
  restoreEnglishPack: "استعادة حزمة الكلام الإنجليزية السابقة",
  speechPackReady: "حزمة الكلام الإنجليزية الموثقة جاهزة.",
  speechPackAbsent: "لا توجد حزمة كلام إنجليزية موثقة مثبتة.",
  speechPackFailed: "رُفضت حزمة الكلام الإنجليزية.",
  speechPackCompatibility: "التوافق: vosk-browser 0.0.8 مع vosk-model-small-en-us-0.15.",
  speechPackConsent: "هل تريد تنزيل حزمة الكلام الإنجليزية الموثقة؟ تبقى على هذا الجهاز.",
  switchControlsUnavailable: "عناصر التحكم بالمفاتيح غير متاحة في هذا المتصفح.",
  speechLangHelp: "مستقلة عن لغة العرض.",
  muteHelp: "يمنع الاستماع والإخراج المنطوق فوراً.",
  handsFreeHelp: "الضغط للتحدث هو الافتراضي. اليدان الحرتان تظهران مؤشر ميكروفون مستمر عند التفعيل.",
  handsFreeConfirm: "تفعيل وضع اليدين الحرتين الاختياري؟ ما زال Vayu يتطلب النقر على الصوت للبدء ويعرض مؤشر ميكروفون نشط.",
  noiseHelp: "يُطلب من مشغل صوت النظام أو المتصفح (بدون مرشح اصطناعي).",
  noLocalTts: "المتصفح لم يبلغ عن أصوات نطق محلية.",
  localVoicesAvailable: "صوت محلي متاح",
  defaultLocalVoice: "صوت محلي افتراضي",
  playbackHelp: "ينطبق على تشغيل تركيب الكلام المحلي.",
  testPlayback: "اختبار التشغيل",
  playbackSample: "فحص تشغيل صوت Vayu.",
  resetVoiceSettings: "إعادة ضبط إعدادات الصوت",
  voicePreferencesReset: "أُعيد ضبط تفضيلات الصوت.",
  themeHelp: "يُحفظ لكل جهاز. النظام يتبع تغييرات النظام مباشرة.",
  optionSystem: "النظام",
  optionLight: "فاتح",
  optionDark: "داكن",
  densityHelp: "التبديل بين تباعد مريح ومضغوط.",
  optionComfortable: "مريح",
  optionCompact: "مضغوط",
  textScaleHelp: "تكبير نص الواجهة دون قص الإجراءات.",
  scale100: "100%",
  scale115: "115%",
  scale130: "130%",
  scale200: "200%",
  highContrastHelp: "يقوي الحدود ونسب تباين المقدمة.",
  reducedMotionHelp: "يعطّل حلقات الكرة المستمرة والانتقالات.",
  appearanceResetNotice: "أُعيد ضبط المظهر. الخصوصية والصوت والأذونات دون تغيير.",
  resetAppearanceConfirm: "إعادة ضبط المظهر فقط؟ يبقى الصوت والخصوصية والأذونات كما هي.",
  resetVoiceConfirm: "إعادة ضبط إعدادات الصوت فقط؟ يبقى المظهر والأذونات كما هي.",
  settingsDeviceLocal: "تبقى هذه التفضيلات على هذا الجهاز. ذاكرة الحساب منفصلة.",
  settingsAccountMemory: "الذاكرة الدائمة إعداد للحساب. لا تُحفظ على هذا الجهاز وحده.",
  floatingHelp: "اختصار مساعد قابل للسحب يشارك المسودة والوضع النشطين.",
  snapHelp: "ثبّت الكرة داخل الصفحة إلى الحافة اليسرى أو اليمنى. السحب قرب حافة يثبت أيضاً.",
  optionLeft: "يسار",
  optionRight: "يمين",
  alwaysOnTopNative: "إبقاء عنصر التحكم العائم فوق النوافذ الأخرى.",
  alwaysOnTopBrowser: "متاح في تطبيق Vayu لويندوز. في المتصفح يطفو داخل هذه الصفحة.",
  resetOrbPosition: "إعادة موضع الكرة",
  orbResetLeft: "أُعيد موضع الكرة إلى أسفل اليسار.",
  orbResetRight: "أُعيد موضع الكرة إلى أسفل اليمين.",
  aiHelp: "بيانات الاعتماد تبقى على المحرك ولا تُضمَّن في هذا العميل.",
  cooldown: "تهدئة",
  ready: "جاهز",
  samplesLabel: "عينات:",
  latencyConditions: "هذه الأرقام هي زمن فحص المزود الذي أبلغ عنه هذا المحرك.",
  sessionMeasurements: "قياسات الجلسة",
  latencyUi: "استجابة الواجهة",
  latencyFirstPhase: "المرحلة الأولى",
  latencySpeech: "التعرّف على الكلام",
  latencyTts: "بدء تحويل النص إلى كلام",
  latencyTool: "إكمال أداة موثّقة",
  latencyNotMeasured: "لم يُقس في هذه الجلسة",
  latencyWorkflow: "هذه الأرقام من أوامر في هذه النافذة، وليست من فحص صحة فارغ.",
  latencyNotProduction: "الاسترجاع المحلي أو جلسة هذا المتصفح ليسا زمن استجابة الإنتاج.",
  latencySmallSample: "هذه العينة أصغر من أن تُعد ضمانًا للسرعة.",
  latencyWindow: "أصبحت هذه النافذة جاهزة خلال",
  latencyStop: "يبقى الإيقاف متاحًا أثناء تنفيذ أمر.",
  firstPartialLatency: "أول نتيجة جزئية",
  finalTranscriptLatency: "النص النهائي",
  recognitionLatencyNote: "أرقام التعرّف هذه من هذه الجلسة وليست معيار إنتاج.",
  recognitionBudget: "ميزانية التعرّف بالمللي ثانية",
  recognitionBudgetHelp: "هذه الميزانية هدف محلي. قيمتا p50 وp95 المعروضتان لهذه الجلسة فقط.",
  recognitionOverBudget: "أحدث عينة تعرّف تجاوزت الميزانية المحلية.",
  checkConnection: "فحص الاتصال",
  statusPrefix: "الحالة",
  loadingProvider: "جارٍ تحميل حالة المزود…",
  configuredModels: "النماذج المهيأة",
  modelAvailable: "متاح",
  modelUnavailable: "غير متاح",
  loadingModels: "جارٍ تحميل خيارات النموذج…",
  modelsUnavailable: "خيارات النموذج غير متاحة.",
  noConfiguredModels: "لم تُرجع خيارات نموذج مهيأة.",
  usageNotIncluded: "استخدام واجهة البرمجة غير مشمول ما لم يبلغ المحرك عن خطة موثقة.",
  createPairingChallenge: "إنشاء تحدي الربط",
  challengeFailed: "تعذر إنشاء رمز. تحقق من الجلسة وأعد المحاولة.",
  accountId: "معرف الحساب",
  singleUseChallenge: "رمز تحدٍ للاستخدام مرة واحدة",
  expiresLabel: "ينتهي",
  deviceRevoked: "ملغى",
  deviceActive: "نشط",
  deviceConnected: "متصل",
  deviceDisconnected: "غير متصل",
  deviceLinkHelp: "متصل يعني أن الجهاز غير ملغى وظهر خلال آخر دقيقتين.",
  lastSeen: "آخر ظهور",
  revokeDevice: "إلغاء",
  deviceRevokeConfirm: "إلغاء {device}؟ يجب أن يقترن هذا الجهاز مرة أخرى قبل أن يستخدم هذا الحساب.",
  unavailable: "غير متاح",
  granted: "ممنوح",
  permissionRequired: "إذن مطلوب",
  privacyHelp: "يُرسل النص المقدم فقط إلى محركك. لا يُرسل الصوت الخام إلى FastAPI. الملاحظات وسجلات التدقيق تبقى في مجلد بيانات محركك المعزول. حذف السجل المحلي لا يمحو الملاحظات أو المهملات أو سجلات التدقيق.",
  recordingUploadHelp: "لا تُرفع التسجيلات للقياس أو تقارير الأعطال أو تحسين النموذج افتراضياً.",
  diagnosticsRedaction: "التشخيصات العادية تخفي مسارات الملفات والنص الخام ومعرّفات المتحدث.",
  memoryHelp: "عند الإيقاف، يرفض Vayu حفظ تفضيلات أو جهات اتصال أو مشاريع جديدة.",
  telemetryHelp: "إلغاء الاشتراك مفعّل افتراضياً. تعمل تشخيصات محلية منقحة فقط.",
  draftsHelp: "يحفظ النص في الذاكرة إذا انقطع الاتصال أو توقف العمل.",
  exportDone: "صُدّرت بيانات شخصية بصيغة JSON.",
  exportFailed: "فشل التصدير. تحقق من اتصال المحرك.",
  a11yHelp: "كل حالة للكرة والمهمة تعرض تسمية نصية بجانب أيقونتها. اختصارات لوحة المفاتيح:",
  shortcutFocusComposer: "تركيز مؤلف الأمر",
  shortcutSubmit: "إرسال / إدراج سطر جديد",
  shortcutEscape: "إيقاف التقاط الصوت أو إلغاء التدفق النشط",
  shortcutToggleOrb: "تبديل كرة الصوت العائمة",
  shortcutPalette: "فتح لوحة الأوامر",
  a11yThemeHelp: "فاتح أو داكن أو اتباع النظام.",
  a11yDensityHelp: "تباعد مريح أو تخطيط مضغوط أضيق.",
  a11yScaleHelp: "تكبير النص في كل الشاشات بما فيها الإعدادات والكرة.",
  a11yContrastHelp: "يقوي تباين النص والحدود وعناصر التحكم.",
  a11yMotionHelp: "كتم الحركة الزخرفية في كل الأسطح.",
  aboutBody: "Vayu v0.4.0 — مساعد صوت وإجراء خاص بمالك واحد. مرشح تطوير؛ بوابات الإصدار المفتوحة موثقة في docs/verification.md.",
  assetProvenance: "علامة Vayu رمز رياح أصلي. أيقونات الواجهة من Lucide بموجب رخصة ISC.",
  componentStates: "حالات المكوّنات",
  sampleAction: "إجراء تجريبي",
  sampleDisabled: "معطّل تجريبي",
  sampleField: "حقل تجريبي",
  sampleError: "خطأ تجريبي",
  sampleLoading: "تحميل تجريبي",
  sampleRan: "نُفّذ الإجراء التجريبي.",
  diagVersion: "الإصدار",
  diagEnvironment: "البيئة",
  diagRequestId: "معرف الطلب",
  diagCheckpoints: "نقاط التحقق سليمة",
  diagMemoryEnabled: "الذاكرة مفعّلة",
  diagTelemetryOptedOut: "القياس الاختياري: تم إلغاء الاشتراك",
  diagTelemetryLocal: "القياس الاختياري: تشخيصات محلية فقط",
  micMutedStatus: "الميكروفون والتشغيل مكتومان.",
  handsFreeMicOn: "ميكروفون اليدين الحرتين يعمل.",
  diagTasks: "المهام",
  diagReminders: "التذكيرات",
  diagPairedDevices: "الأجهزة المقترنة النشطة",
  secretsExposed: "الأسرار مكشوفة",
  loadingDiagnostics: "جارٍ تحميل التشخيص…",
  paletteAskMode: "التبديل إلى وضع السؤال (للقراءة فقط)",
  paletteNewTopic: "بدء موضوع جديد",
  paletteLightTheme: "التبديل إلى السمة الفاتحة",
  paletteDarkTheme: "التبديل إلى السمة الداكنة",
  paletteOpenApp: "فتح تطبيق على جهازك",
  preferenceName: "اسم التفضيل",
  preferenceValue: "قيمة التفضيل",
  filterCommands: "تصفية الأوامر",
  testMicrophone: "اختبار الميكروفون",
  skipOnboarding: "تخطي التعريف",
  palettePlanMode: "التبديل إلى وضع الخطة (اقتراحات)",
  paletteAgentMode: "التبديل إلى وضع الوكيل (مقيد بالسياسة)",
  paletteResearchMode: "التبديل إلى وضع البحث (بحث مباشر)",
  switchTheme: "تبديل السمة",
  openCommandPalette: "فتح لوحة الأوامر",
  toggleFloatingOrb: "تبديل الكرة العائمة",
  refresh: "تحديث",
  disconnect: "قطع الاتصال",
  agentModeGroup: "وضع الوكيل",
  liveMicActivity: "نشاط الميكروفون المباشر",
  micCaptureActive: "التقاط الميكروفون نشط.",
  commandLabel: "الأمر",
  newTopic: "موضوع جديد",
  hidePrivatePreviews: "إخفاء المعاينات الخاصة",
  filterTasksByStatus: "تصفية المهام حسب الحالة",
  searchHistory: "البحث في السجل",
  clearHistory: "مسح السجل",
  showPrivatePreviews: "إظهار المعاينات الخاصة",
  commandPlaceholder: "اكتب أمراً",
  filterAllTasks: "كل المهام",
  filterActivePending: "نشطة / معلّقة",
  filterCompletedTasks: "مكتملة",
  clearHistoryConfirm:
    "مسح كل محادثات الجلسة والخطط المعلّقة؟ تبقى الملفات وسجلات التدقيق.",
  freshTopicNotice: "بدأ سياق موضوع جديد.",
  privatePreviewsHidden: "المعاينات الخاصة مخفية.",
  presentationHistoryMasked: "وضع العرض مفعّل، لذلك يبقى سجل المهام مخفياً.",
  sensitiveHistoryMasked: "سجل المهام الحساس مخفي على الشاشات المشتركة.",
  noCommandsYet: "لا توجد أوامر بعد",
  emptyHistoryHelp: "اختر اقتراحاً أعلاه. أدِر وصول الأدوات من الأذونات.",
  noMatchingCommands: "لا توجد أوامر مطابقة",
  noMatchingHelp: "امسح البحث أو اختر كل المهام لرؤية بقية هذا السجل.",
  onboardingWelcome: "مرحباً بإعداد Vayu",
  onboardingStep: "ترحيب · الخطوة {step} من 5",
  onboardingSkip: "تخطٍ",
  onboardingTitlePrivate: "مساعدة إجراءات خاصة ومقيدة بالسياسة",
  onboardingBodyPrivate:
    "يساعدك Vayu على طرح الأسئلة ومراجعة الخطط خطوة بخطوة وتنفيذ الإجراءات المعتمدة دون لمس التطبيقات المصرفية أو كلمات المرور أو تطبيقات التحقق بخطوتين. تعمل الأوامر النصية الأساسية فوراً.",
  onboardingTitleSpeech: "معالجة الكلام محلياً مقابل السحابة",
  onboardingBodySpeech:
    "عند تثبيت نموذج الإنجليزية المحلي يبقى الصوت داخل هذا المتصفح. إذا عادت لغة أخرى إلى خدمات كلام المتصفح، يطلب Vayu إذنك قبل كل تسجيل. يُطلب الوصول إلى الميكروفون فقط عندما تختار الصوت.",
  onboardingTitleMic: "فحص اختياري للميكروفون",
  onboardingBodyMic:
    "اختبر إشارة الميكروفون مباشرة، أو تخطَّ للمتابعة بإدخال لوحة المفاتيح فقط.",
  onboardingListening: "يستمع…",
  onboardingMicLevel: "مستوى ميكروفون التعريف",
  onboardingTitleSample: "جرّب أمراً اصطناعياً آمناً",
  onboardingBodySample:
    "حمّل أمر معاينة غير ضار في حقل الكتابة. يمكنك العودة إلى هذا الدليل في أي وقت من الإعدادات ← عام.",
  onboardingTrySample: "جرّب “List events”",
  onboardingWorkflow: "مثال سير العمل: اكتب أمراً، راجع الخطة، ثم وافق فقط إذا أردت الإجراء.",
  onboardingTitleProviders: "إعداد المزود",
  onboardingBodyProviders: "تبقى مفاتيح المزود في المحرك. تعرض هذه الشاشة ما إذا كان كل مزود مهيأ ولا تطلب أي سر.",
  onboardingProvidersUnavailable: "حالة المزود غير متاحة.",
  onboardingBack: "رجوع",
  onboardingNext: "التالي",
  onboardingFinish: "إنهاء",
  nativeOrbCommand: "أمر",
  nativeOrbSpeak: "تحدّث",
  nativeOrbFinish: "إنهاء",
  nativeOrbSend: "إرسال",
  nativeOrbNotPaired: "غير مقترن",
  nativeOrbStopListening: "إيقاف الاستماع",
  nativeOrbStop: "إيقاف",
  nativeOrbMicOn: "الميكروفون يعمل",
  nativeOrbPcOn: "التحكم بالحاسوب مفعّل",
  nativeOrbOpen: "فتح Vayu",
  nativeOrbCollapse: "طي",
  nativeOrbDialog: "عنصر تحكم Vayu العائم",
  nativeOrbCancel: "إلغاء",
  nativeOrbSwap: "تبديل الجانبين",
  nativeOrbApprove: "اعتماد",
  nativeOrbUndo: "تراجع",
  nativeOrbPairFirst: "افتح Vayu واربط للبدء.",
  nativeOrbPlaceholder: "جرّب: افتح المفكرة",
  nativeOrbChangeOrAsk: "غيّره أو اسأل عنه",
  nativeOrbButton:
    "Vayu، {state}{mic}. {action} عنصر التحكم العائم. اسحب أو استخدم مفاتيح الأسهم للنقل.",
  nativeOrbExpand: "فتح",
  nativeOrbMicActive: "، الميكروفون نشط",
  taskRunInAgent: "تشغيل في وضع الوكيل",
  taskProposedPlan: "خطة مقترحة (الإصدار {version}) · لم تُنفَّذ",
  taskChooseWindow: "اختر نافذة",
  taskReviewBefore: "راجع قبل الاعتماد · الإصدار {version}",
  taskApprovalId: "معرّف الاعتماد: {id}",
  taskExpires: " · ينتهي {time}",
  taskRecipient: " · المستلم: {name}",
  taskPath: " · المسار: {path}",
  taskUpdatedRecipient: "المستلم المحدّث",
  taskExactRecipient: "اسم المستلم كما هو",
  taskUpdateReverify: "تحديث وإعادة التحقق",
  taskPreviewOnly: "معاينة فقط · المراسلة غير متاحة",
  taskSwapSides: "تبديل الجانبين",
  taskEditTarget: "تعديل الهدف",
  taskWhichContact: "أي جهة اتصال؟",
  taskStopCheckpoint: "الإيقاف يلغي عند نقطة التحقق الآمنة التالية.",
  replacePendingPlan: "هل تريد استبدال الخطة المعلقة بهذا الطلب الجديد؟",
  taskOutcomeUncertain: "النتيجة غير مؤكدة — تحقق قبل إعادة المحاولة",
  taskVerifyState: "تحقق من الحالة الحالية",
  taskReadAloud: "اقرأ بصوت عالٍ",
  taskCopySummary: "نسخ الملخص",
  taskCitations: "الاستشهادات",
  taskLinkBlocked: "الرابط محظور",
  taskVoiceTranscript: "نص الصوت",
  taskCopied: "تم النسخ",
  taskEdit: "تعديل",
  taskCorrect: "صحّح الطلب",
  taskCorrectNotice: "صحّح الطلب. تبقى المهمة السابقة في السجل.",
  taskBlockedPlain: "حُظر هذا الإجراء ولم يُنفَّذ.",
  taskBlockedAlternative: "يمكنك طلب إجابة للقراءة فقط بدلًا من ذلك.",
  taskAskInstead: "اسأل بدلًا من ذلك",
  taskSteps: "الخطوات ({count})",
  taskPutWindowsBack: "أعد النوافذ",
  taskUndo: "تراجع",
  taskUndoN: "تراجع {n}",
  taskDeleteNote: "احذف تلك الملاحظة",
  taskIdDevice: "المهمة {id} · الجهاز: {device}",
  taskRuleRisk: "القاعدة: {rule} · المخاطر: {risk} · المعرّف: {id}",
  taskStatusPlanned: "مخطط",
  taskStatusAwaiting: "بانتظار التأكيد",
  taskStatusExecuting: "قيد التنفيذ",
  taskStatusCompleted: "مكتمل",
  taskStatusCancelled: "ملغى",
  taskStatusFailed: "فشل",
  taskStatusBlocked: "محظور",
  taskStatusUncertain: "غير مؤكد",
  taskElapsed: "المدة {ms} مللي ثانية",
  taskSecretHidden: "[مخفي]",
  taskEvidence: "الدليل {id}",
  taskApprovalExpired: "انتهت صلاحية هذا الاعتماد. اسأل مرة أخرى قبل الاعتماد.",
  taskApprovalUnbound: "هذا الاعتماد بلا ربط. اسأل مرة أخرى قبل الاعتماد.",
  taskApprovalInvalidated: "لم يعد الاعتماد السابق ساريًا. راجع الطلب المحدّث.",
  orbStateIdle: "خامل",
  orbStateTranscribing: "جارٍ التفريغ",
  orbStateThinking: "يفكر",
  orbStatePlanning: "يخطط",
  orbStateWaiting: "بانتظار الاعتماد",
  orbStateApplying: "جارٍ التطبيق",
  orbStateStopped: "متوقف",
  orbStateCompleted: "مكتمل",
  orbStateFailed: "فشل",
  orbDialog: "مساعد Vayu العائم",
  orbMicOn: " · الميكروفون يعمل",
  orbMute: "كتم الميكروفون",
  orbUnmute: "إلغاء كتم الميكروفون",
  orbCollapse: "طي اللوحة العائمة",
  orbModeSelector: "محدد الوضع العائم",
  orbLiveMic: "مستوى إشارة الميكروفون المباشر",
  orbDraft: "مسودة الأمر العائم",
  orbPlaceholder: "اكتب أمر {mode}…",
  orbHint: "يبقى داخل هذه الصفحة. تطبيقا ويندوز وأندرويد يظهران فوق التطبيقات الأخرى.",
  orbButton: "كرة Vayu العائمة: {state}{mic}. اسحب أو استخدم مفاتيح الأسهم للنقل، أو اضغط لـ {action}.",
  orbExpandAction: "الفتح",
  orbCollapseAction: "الطي",
  orbMicActiveSuffix: "، الميكروفون نشط",
  paletteTitle: "لوحة الأوامر",
  palettePlaceholder: "انتقل إلى وضع أو تبويب أو إعداد… (↑↓ إدخال Esc)",
  paletteClose: "إغلاق لوحة الأوامر",
  paletteCommands: "أوامر اللوحة",
  paletteNoMatch: "لا توجد أوامر مطابقة.",
  paletteUnavailable: "غير متاح",
  paletteCategoryMode: "الوضع",
  paletteCategoryTab: "التبويب",
  paletteCategoryWorkspace: "مساحة العمل",
  paletteCategoryView: "العرض",
  paletteCategoryNative: "أصلي",
  paletteStopWork: "إيقاف العمل الحالي",
  paletteTitleHint: "لوحة الأوامر (Ctrl+Shift+P)",
  sessionExpiredNotice: "انتهت الجلسة. اربط مرة أخرى.",
  engineUnreachableNotice: "المحرك غير متاح. تحقق من الاتصال وحدّث السجل.",
  requestInterruptedNotice: "انقطع الطلب. راجع السجل قبل إعادة المحاولة.",
  requestTimedOutNotice: "انتهت مهلة الطلب. راجع السجل قبل إعادة المحاولة.",
  requestAlreadyRunning: "هناك طلب قيد التشغيل. ألغه أو انتظر حتى ينتهي.",
  settingsLastWrite: "استخدمت الإعدادات آخر كتابة. لا تدمج هذه النافذة تعديلين.",
  permissionGrantConfirm: "منح {title} على هذا الجهاز؟",
  dictateListeningStatus: "حالة الإملاء: يستمع.",
  requestFailedNotice: "فشل الطلب",
  enableMicNotice: "فعّل الميكروفون والصوت في الأذونات أولاً.",
  secretNotSaved: "يبدو هذا كلمة مرور أو رمزاً أو سراً آخر، لذلك لم يستخدمه Vayu ولم يحفظه.",
  replaceDraftConfirm: "استبدال المسودة الحالية بالإملاء؟",
  disconnectConfirm: "قطع الاتصال وإغلاق تذكيرات التبويب؟",
  signedOutUnconfirmed: "تم تسجيل الخروج هنا. لم يؤكد المحرك ذلك، لذا تنتهي جلسته خلال ساعة.",
  modeAskNotice: "وضع السؤال: للقراءة فقط.",
  modePlanNotice: "وضع الخطة: مقترحات فقط، بلا تنفيذ.",
  modeResearchNotice: "وضع البحث: بحث حي موثّق (للقراءة فقط).",
  modeAgentNotice: "وضع الوكيل: تنفيذ مقيد بالسياسة.",
  undoStepConfirm: "التراجع عن هذه الخطوة؟",
  deletePreferenceConfirm: "حذف التفضيل؟",
  deleteProjectConfirm: "حذف المشروع؟",
  deleteContactConfirm: "حذف جهة الاتصال؟",
  wipeMemoryConfirm: "حذف التفضيلات والمشاريع وجهات الاتصال والأنماط والروتينات؟",
  checkingPc: "جارٍ التحقق من حاسوبك…",
  pcControlUnavailable: "التحكم بالحاسوب غير متاح.",
  grantPcControl: "امنح التحكم بالحاسوب في الأذونات أولاً.",
  couldntCheckPc: "تعذر التحقق من حاسوبك. حاول مرة أخرى.",
  chooseReminderTime: "اختر وقتاً بين ثانية واحدة و24 ساعة.",
  checkRemindersAfterReconnect: "راجع التذكيرات المحفوظة بعد إعادة الاتصال قبل إعادة المحاولة.",
  sensitiveSearchDisabled: "عمليات البحث الحساسة معطلة.",
  enableBrowserLinks: "فعّل روابط المتصفح في الأذونات أولاً.",
  dueNow: "مستحق الآن",
  privateReminderAlert: "تنبيه تذكير خاص",
  dismissReminder: "تجاهل",
  scheduledReminders: "التذكيرات المجدولة",
  postponeReminder: "تأجيل 10 دقائق",
  cancelReminder: "إلغاء التذكير",
  removeReminder: "إزالة",
  completedReminders: "التذكيرات المكتملة",
  failedReminders: "فشل تسليم التذكير",
  editReminderTime: "وقت التذكير الجديد",
  saveReminderTime: "حفظ وقت التذكير",
  reminderSaved: "حفظه المحرك. لا تحتفظ هذه النافذة بمؤقت سحابي إذا توقف المحرك.",
  reminderMuted: "صوت التذكير مكتوم.",
  reminderDelivery: "التسليم",
  latestPlan: "آخر خطة",
  allowedResearchHosts: "مواقع البحث المسموحة:",
  noTaskActive: "لا توجد مهمة نشطة.",
  activityLog: "سجل النشاط",
  presentationOrbHidden: "المعاينة الخاصة مخفية أثناء العرض.",
  openVayuForLink: "افتح Vayu لمراجعة هذا الرابط.",
  earlierRequestWaiting: "طلب سابق بانتظار المراجعة. افتح Vayu لمراجعته.",
  primaryNavigation: "التنقل الرئيسي",
  voiceAssistantLabel: "المساعد الصوتي",
  restoringSessionTitle: "جارٍ استعادة جلسة هذا الحاسوب",
  restoringSessionHelp: "جارٍ التحقق من الجلسة المحفوظة. مفتاح الربط غير مخزّن.",
  encryptedMemoryTitle: "الذاكرة المشفّرة",
  wipeMemoryAction: "مسح الذاكرة",
  memoryCounts: "التفضيلات: {preferences} · جهات الاتصال: {contacts} · المشاريع: {projects}",
  collectionPaused: " · الجمع متوقف",
  fieldName: "الاسم",
  fieldValue: "القيمة",
  save: "حفظ",
  edit: "تعديل",
  delete: "حذف",
  routinesTitle: "الروتينات",
  noRoutines: "لا توجد روتينات بعد.",
  securityPermissionsTitle: "الأمان والأذونات التفصيلية",
  accountPermissionsHelp: "أذونات الحساب هذه يحفظها المحرك.",
  localPermissionsHelp: "التحكم المحلي بالحاسوب إذن للجهاز. وهو منفصل عن أذونات الحساب.",
  permissionInventoryHelp: "يُدرج كل إذن وحده. المراجعة تعرض النطاق دون تغيير المنح.",
  permissionDataSources: "مصادر البيانات",
  permissionIntegrations: "عمليات التكامل",
  permissionTools: "الأدوات",
  permissionDevices: "أذونات الجهاز",
  permissionScope: "النطاق: {scope}",
  permissionWrites: "يتضمن الكتابة",
  permissionNoWrites: "لا يتضمن الكتابة",
  permissionExternal: "يتضمن اتصالًا خارجيًا",
  permissionNoExternal: "لا يتضمن اتصالًا خارجيًا",
  permissionReview: "مراجعة {title}",
  permissionReviewing: "مراجعة {title}. النطاق: {scope}.",
  grantOs: "ممنوح من نظام التشغيل أو هذا الجهاز",
  grantBackend: "ممنوح من المحرك",
  grantIntegration: "ممنوح من تكامل",
  grantDevice: "ممنوح لهذا الجهاز",
  grantTaskContext: "سياق المهمة الحالية: {context}",
  allowMic: "يلتقط صوت الميكروفون على هذا الجهاز.",
  allowCalendar: "يقرأ ويكتب أحداث تقويم Vayu والتذكيرات.",
  allowResearch: "يرسل استعلام بحث إلى مزود بحث خارجي.",
  allowPc: "يسمح بإجراءات معتمدة على هذا الحاسوب.",
  allowUnknown: "لم يذكر المحرك ما يسمح به هذا النطاق.",
  hardBlockedCategories: "الفئات المحظورة قطعاً:",
  browserLinks: "روابط المتصفح",
  browserLinksHelp: "راجع روابط البحث والخرائط والتقويم ويوتيوب قبل فتحها.",
  calendarEventsHelp: "تقويم Vayu والتذكيرات الدائمة (نقاط تحقق مشفّرة).",
  revoked: "ملغى",
  controlThisPc: "التحكم بهذا الحاسوب",
  pcControlHelp: "أثناء التشغيل تعمل هنا الأوامر المعتمدة من أجهزتك المرتبطة. يتوقف عند إغلاق Vayu. اضغط {stopKey} للإيقاف في أي وقت، أو Escape أثناء تنفيذ إجراء.",
  pcOn: "تشغيل",
  pcOff: "إيقاف",
  turnOn: "تشغيل",
  turnOff: "إيقاف التشغيل",
  grantPcControlAbove: "امنح التحكم بالحاسوب أعلاه قبل تشغيل هذا.",
  openFloatingControl: "فتح عنصر التحكم العائم",
  stopAndTurnOff: "إيقاف وإطفاء",
  allowedApps: "التطبيقات المسموحة",
  allowedAppsHelp: "يستطيع Vayu فتح التطبيقات التي تسمح بها هنا والتحكم بها فقط.",
  findAnApp: "ابحث عن تطبيق",
  readingInstalledApps: "جارٍ قراءة التطبيقات المثبتة…",
  installedAppsUnavailable: "التطبيقات المثبتة غير متاحة.",
  pcRefusedChange: "رفض هذا الحاسوب التغيير.",
  pairingQr: "رمز QR لربط هاتفك",
  phonesCantReach: "لا تستطيع الهواتف الوصول إلى هذا المحرك بعد. أعد تشغيله بخيار --lan لربط هاتف.",
  phoneStatusUnavailable: "حالة ربط الهاتف غير متاحة.",
  pcStatusUnavailable: "حالة التحكم بالحاسوب غير متاحة.",
  noPairedDevices: "لا يوجد هاتف أو جهاز آخر مرتبط.",
  pairAPhone: "اربط هاتفاً",
  phoneStepNetwork: "وصّل الهاتف بالشبكة نفسها لهذا الحاسوب.",
  phoneStepScan: "امسح رمز QR أو الصق الرابط المنسوخ في Vayu على الهاتف.",
  phoneStepCode: "تحقق أن الهاتف يعرض {address} ثم أدخل الرمز لمرة واحدة.",
  pairingLinkCopied: "نُسخ رابط الربط.",
  couldntCopyLink: "تعذر نسخ الرابط.",
  copyLink: "نسخ الرابط",
  vaultTitle: "خزنة المالك (للمالك فقط)",
  reauthFresh: "إعادة المصادقة حديثة ({seconds} ث)",
  reauthRequired: "إعادة المصادقة مطلوبة",
  vaultHelp: "سجل بيانات اعتماد مشفّر للكتابة فقط. لا يعيد الخادم مفاتيح API الخام ولا تُحفظ في التخزين المحلي ولا تظهر في محادثة المساعد.",
  reauthKeyLabel: "مفتاح إعادة مصادقة المالك",
  reauthPlaceholder: "مفتاح ربط المالك لإعادة المصادقة",
  reauthenticate: "إعادة المصادقة",
  addCredentialHeading: "إضافة بيانات اعتماد للمزوّد (كتابة فقط)",
  vaultProvider: "مزوّد الخزنة",
  credentialLabel: "تسمية بيانات الاعتماد",
  credentialLabelPlaceholder: "التسمية (مثلاً مفتاح الإنتاج 1)",
  projectGroup: "مجموعة المشروع",
  apiSecret: "قيمة سر API",
  apiSecretPlaceholder: "الصق مفتاح API (يُمسح عند الإرسال أو الإلغاء)",
  saveCredential: "حفظ بيانات الاعتماد",
  clear: "مسح",
  storedCredentials: "بيانات الاعتماد المخزّنة ({count})",
  searchVault: "البحث في بيانات اعتماد الخزنة",
  searchLabelGroup: "البحث بالتسمية أو المجموعة",
  filterProvider: "تصفية مزوّد الخزنة",
  allProviders: "كل المزوّدين",
  filterStatus: "تصفية حالة الخزنة",
  allStatuses: "كل الحالات",
  enabled: "مفعّل",
  disabled: "معطّل",
  noCredentials: "لا توجد بيانات اعتماد تطابق التصفية الحالية.",
  hintGroup: "التلميح: {hint} · المجموعة: {group} · الإصدار {version}",
  reentryRequired: " · إعادة الإدخال مطلوبة",
  test: "اختبار",
  impact: "الأثر",
  rotate: "تدوير",
  disable: "تعطيل",
  enable: "تفعيل",
  revoke: "إلغاء",
  revokeNamed: "إلغاء {label}",
  revokeConfirm: "إلغاء '{label}' وإزالته من خزنة المالك؟ لن تستخدم الطلبات اللاحقة هذا المفتاح. تبقى بيانات الاعتماد الأخرى دون تغيير.",
  revokedDeleted: "أُلغيت بيانات الاعتماد وحُذفت فوراً.",
  credentialStatus: "بيانات الاعتماد {status}.",
  previous: "السابق",
  next: "التالي",
  showingRange: "عرض {from}–{to} من {total}",
  rotateHeading: "تدوير بيانات الاعتماد (الإصدار {from} → {to})",
  newRotatedSecret: "السر الجديد بعد التدوير",
  newSecretValue: "قيمة السر الجديدة",
  applyRotation: "تطبيق التدوير",
  impactPreview: "معاينة الأثر ({provider})",
  close: "إغلاق",
  modelCatalog: "كتالوج النماذج",
  configured: "مهيأ",
  notConfigured: "غير مهيأ",
  enableModel: "تفعيل النموذج {id}",
  couldNotToggleModel: "تعذر تبديل النموذج.",
  spendOversight: "مراقبة الإنفاق (تقديري)",
  estimate: "تقدير",
  usageLine: "{tokens} رمزاً · الاستخدام {pct}% · الإيقاف القطعي: {stop}",
  hardStopOn: "تشغيل",
  hardStopOff: "إيقاف",
  monthlyBudget: "الميزانية الشهرية بالدولار",
  perTaskBudget: "ميزانية كل مهمة بالدولار",
  updateCaps: "تحديث الحدود",
  budgetUpdated: "حُدّثت حدود الميزانية.",
  vaultAudit: "تدقيق الخزنة المنقّح",
  vaultLoadFailed: "تعذر تحميل خزنة المالك.",
  vaultLoading: "جارٍ تحميل خزنة المالك.",
  vaultLoaded: "حُمّلت خزنة المالك.",
  ownerDashboardHelp: "لوحة المالك هذه منفصلة عن المساعد. تبقى الأوامر العادية في المساعد.",
  showAdvancedInspection: "إظهار الفحص المتقدم",
  hideAdvancedInspection: "إخفاء الفحص المتقدم",
  providerInstruction: "الصق مفتاح {provider} من ذلك المزود. يُحفظ للكتابة فقط ولا يُعرض مرة أخرى.",
  duplicateCredential: "بيانات اعتماد باسم {label} محفوظة مسبقاً. الحفظ يضيف مفتاحاً آخر بنفس الاسم.",
  credentialHealthy: "سليمة",
  credentialUntested: "غير مختبرة",
  credentialExpired: "منتهية",
  credentialLimited: "محدودة",
  credentialInvalid: "غير صالحة",
  credentialDisabledState: "معطّلة",
  credentialRevokedState: "ملغاة",
  lastValidated: "آخر تحقق {time}",
  lastValidatedMissing: "وقت آخر تحقق غير متاح.",
  credentialRetryHint: "لم يكتمل تغيير بيانات الاعتماد. أدخل السر مرة أخرى إن لزم ثم أعد المحاولة.",
  retryCredentialSave: "إعادة حفظ بيانات الاعتماد",
  retryCredentialAction: "إعادة إجراء بيانات الاعتماد",
  couldNotUpdateCredential: "تعذر تحديث بيانات الاعتماد.",
  reauthVerified: "تم التحقق من إعادة مصادقة المالك.",
  reauthFailed: "فشلت إعادة المصادقة.",
  credentialSaved: "حُفظت بيانات الاعتماد بأمان (كتابة فقط؛ مُسحت القيمة الخام من المتصفح).",
  couldNotAddCredential: "تعذرت إضافة بيانات الاعتماد.",
  rotatedOverlap: "دُوّرت بيانات الاعتماد مع تداخل 300 ثانية.",
  rotationFailed: "فشل التدوير.",
  onlyInThisTab: "في هذا التبويب فقط",
  ideaNote: "دوّن ملاحظة",
  ideaEvent: "خطّط لحدث",
  ideaRemind: "ذكّرني",
  ideaSearch: "ابحث في الويب",
  exampleCategoryNotes: "ملاحظات",
  exampleCategoryCalendar: "تقويم",
  exampleCategoryReminders: "تذكيرات",
  exampleCategorySearch: "بحث",
  filterTasksByDate: "تصفية المهام حسب التاريخ",
  filterAllDates: "كل التواريخ",
  filterToday: "اليوم",
  filterTasksByDevice: "تصفية المهام حسب الجهاز",
  filterAllDevices: "كل الأجهزة",
  taskReuseAnswer: "أعد استخدام الإجابة",
  taskOpenAnswer: "افتح الإجابة",
  taskOpenedAnswer: "الإجابة المفتوحة",
  feedbackLabel: "ما الذي حدث خطأ؟",
  feedbackUnclear: "غير واضح",
  feedbackWrong: "نتيجة خاطئة",
  feedbackSlow: "بطيء جداً",
  feedbackOther: "شيء آخر",
  feedbackSaved: "حُفظت الملاحظة لهذه الجلسة. لم يُحفظ نص حر.",
  paletteFavorite: "مفضلة",
  paletteUnfavorite: "إزالة المفضلة",
  paletteHarmless: "مثال غير ضار",
  taskRename: "إعادة تسمية المهمة",
  taskSaveTitle: "حفظ العنوان",
  taskPin: "تثبيت المهمة",
  taskUnpin: "إلغاء تثبيت المهمة",
  taskArchive: "أرشفة المهمة",
  taskRestore: "استعادة المهمة",
  taskExport: "تصدير المهمة",
  showArchived: "إظهار المؤرشف",
  taskKindConversation: "مهمة محادثة",
  taskKindPlan: "خطة محفوظة",
  taskKindJob: "مهمة قيد التشغيل",
  taskCopyCode: "انسخ الرمز",
  taskAnswerTable: "جدول الإجابة",
  taskWeakEvidence: "المصادر لا تدعم هذه الإجابة بالكامل.",
  taskAnswerRecovered: "تُعرض الإجابة كنص عادي بعد مشكلة في العرض.",
  modeHelpAsk: "إجابات للقراءة فقط",
  modeHelpPlan: "اقتراح فقط · بلا تغيير",
  modeHelpAgent: "إجراءات مقيدة بالسياسة",
  modeNotUpgraded: "استخدمت النتيجة {returned}. بقي وضعك المحدد {requested}.",
  modeHelpQuick: "اعرض الأحداث · أظهر تقويمي · افتح الخرائط أو التقويم أو يوتيوب",
  modeHelpReview: "راجع قبل الإرسال",
  noResearchHosts: "لا يوجد",
  composerMode: "وضع المحرر",
  modeHeldNotice: "يُطبَّق {mode} بعد انتهاء هذه المهمة.",
  modeUnavailable: "{mode} غير متاح. {reason}",
  shareLinkPrompt: "مشاركة هذا العنوان مع موقع خارجي؟",
  openInNewTab: "فتح في تبويب جديد",
  composerShortcuts: "Enter · Shift+Enter سطر جديد · Ctrl/⌘K · Shift+P",
  composerStatus: "حالة المحرر",
  modelStatusUnavailable: "حالة النموذج غير متاحة",
  modelStatus: "النموذج {model}",
  deviceThisSession: "هذه الجلسة",
  browserNativeMissing: "لا تستطيع صفحة المتصفح استخدام العلبة أو التحكم العائم فوق النوافذ أو التحكم بالحاسوب. افتح تطبيق ويندوز لتفعيلها.",
  pcControlOn: "التحكم بالحاسوب يعمل",
  pcControlOff: "التحكم بالحاسوب متوقف",
  noMatchingSettings: "لا توجد إعدادات مطابقة.",
  capabilityUnavailable: "جرد القدرات غير متاح.",
  taskRetry: "إعادة المحاولة",
  taskRetryNeedsSend: "أعد الإرسال فقط بعد مراجعة هذا الإجراء.",
  taskBranch: "فرع",
  deviceStatusUnavailable: "حالة الجهاز غير متاحة",
  devicePairedCount: "{count} أجهزة مرتبطة",
  providerStatusUnavailable: "حالة المزود غير متاحة.",
  noToolsListed: "لا توجد أدوات مدرجة.",
  composerNoPairedDevice: "لا يوجد جهاز مرتبط",
  taskAction: "الإجراء {action}",
  taskTarget: "الهدف {target}",
  taskPayload: "المحتوى {payload}",
  taskConsequence: "النتيجة: {reason}",
  taskEditRequest: "تعديل الطلب",
  taskExternalConsequence: "هذا يرسل معلومات خارج Vayu.",
  suggestionUnavailable: "{name} غير متاح. {reason}",
  suggestionsNeedInventory: "تنتظر الاقتراحات جرد القدرات.",
  taskUserText: "طلبك",
  taskAssistantOutput: "نتيجة المساعد",
  taskToolResults: "نتائج الأدوات",
  taskNoToolResult: "لا توجد نتيجة أداة بعد.",
  taskNotComplete: "هذه النتيجة غير مكتملة. ما زالت خطوة معلّقة أو قيد التنفيذ أو غير مؤكدة.",
  taskObjective: "الهدف",
  taskContext: "السياق: {device}",
  taskExecutesOn: "سيتم تنفيذ هذا الإجراء على {device}.",
  taskChecklist: "قائمة التحقق",
  taskProgress: "نجحت {done} من {total} خطوات.",
  taskStepReason: "السبب: {reason}",
  taskNeedsApproval: "تحتاج هذه الخطوة إلى موافقة قبل تشغيلها.",
  taskNeedsHardware: "تحتاج هذه الخطوة إلى {target}.",
  taskNoEstimate: "لا يُعرض تقدير زمني لأن هذه المهمة بلا مدة مقاسة.",
  stepPending: "معلّق",
  stepInProgress: "قيد التنفيذ",
  stepSucceeded: "نجح",
  stepFailed: "فشل",
  stepCanceled: "أُلغي",
  stepSkipped: "تُخطّي",
  stepUncertain: "غير مؤكد",
  stepStopping: "يتوقف",
  deviceListUnavailable: "قائمة الأجهزة المرتبطة غير متاحة.",
  diagnosticsUnavailable: "التشخيص غير متاح.",
  reminderMeta: "{when} · {status} · {deliveryLabel} {delivery}",
  reminderAlarm: "{when} · {title} · {scope}",
  reminderPreview: "معاينة فقط · {title} · {when} ({tz}) · {target}. لم يُجدول شيء. استخدم وضع الوكيل للجدولة.",
  untestedDisplayLanguages: "الإنجليزية هي لغة العرض التي فُحصت. للتيلوغوية كتالوج عرض كامل لم تراجعه قراءة متحدث أصلي. en-XA وar-XA اختبارا تخطيط، وar-XA جزئية. اللغات الأخرى غير مفحوصة للعرض.",
  reminderPreviewTab: "هذا التبويب فقط",
  reminderPreviewAccount: "حسابك المقترن",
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


export function displayFormatLocale(locale: DisplayLocale): string {
  if (locale === "ar-XA") return "ar";
  if (locale === "te") return "te-IN";
  return "en";
}

export function formatDisplayDateTime(value: string | number | Date, locale: DisplayLocale, timeZone?: string) {
  return new Date(value).toLocaleString(displayFormatLocale(locale), timeZone ? { timeZone } : undefined);
}

export function formatDisplayTime(value: string | number | Date, locale: DisplayLocale) {
  return new Date(value).toLocaleTimeString(displayFormatLocale(locale));
}

export function formatDisplayNumber(value: number, locale: DisplayLocale, digits = 0) {
  return new Intl.NumberFormat(displayFormatLocale(locale), {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

export function fillCopy(template: string, vars: Record<string, string | number>) {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(vars[key] ?? ""));
}

export function taskStatusLabel(copy: Copy, status: string) {
  switch (status) {
    case "planned":
      return copy.taskStatusPlanned;
    case "awaiting_confirmation":
      return copy.taskStatusAwaiting;
    case "executing":
      return copy.taskStatusExecuting;
    case "completed":
      return copy.taskStatusCompleted;
    case "cancelled":
      return copy.taskStatusCancelled;
    case "failed":
      return copy.taskStatusFailed;
    case "blocked":
      return copy.taskStatusBlocked;
    case "uncertain":
      return copy.taskStatusUncertain;
    default:
      return status.replaceAll("_", " ");
  }
}

export function stepStatusLabel(copy: Copy, status: string) {
  switch (status) {
    case "pending":
      return copy.stepPending;
    case "running":
    case "in_progress":
      return copy.stepInProgress;
    case "completed":
    case "succeeded":
      return copy.stepSucceeded;
    case "failed":
      return copy.stepFailed;
    case "cancelled":
    case "canceled":
      return copy.stepCanceled;
    case "skipped":
      return copy.stepSkipped;
    case "uncertain":
      return copy.stepUncertain;
    case "stopping":
      return copy.stepStopping;
    default:
      return status.replaceAll("_", " ");
  }
}

export function orbStateLabel(copy: Copy, state: string) {
  switch (state) {
    case "idle":
      return copy.orbStateIdle;
    case "listening":
      return copy.phaseListening;
    case "transcribing":
      return copy.orbStateTranscribing;
    case "thinking":
      return copy.orbStateThinking;
    case "planning":
      return copy.orbStatePlanning;
    case "awaiting_approval":
      return copy.orbStateWaiting;
    case "executing":
      return copy.orbStateApplying;
    case "speaking":
      return copy.phaseSpeaking;
    case "paused":
      return copy.phasePaused;
    case "stopped":
      return copy.orbStateStopped;
    case "completed":
      return copy.orbStateCompleted;
    case "offline":
      return copy.statusOffline;
    case "error":
      return copy.orbStateFailed;
    default:
      return state;
  }
}

export const LOCALES: Record<DisplayLocale, Copy> = {
  en,
  "en-XA": enXA,
  "ar-XA": arXA,
  te,
};

export function formatLocalTime(iso: string, locale: DisplayLocale): string {
  const loc = displayFormatLocale(locale);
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
  const loc = displayFormatLocale(locale);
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
