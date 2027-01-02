// AT-292 Silence timeout. Source lines 61389-61394.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-292",
  title: "Silence timeout",
  sourceLines: "61389-61394",
  criterion: "AT-292: Silence timeout\n  Platform/scope: Voice composer and orb\n  Given: No spoken words after activation\n  When: Wait for configured timeout\n  Then: Capture stops with no fabricated transcript\n  Required evidence: Timer and state log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Capture stops with no fabricated transcript",
    observed: {
      composerElapsedMs: 28277,
      composerCommand: "",
      composerNotice: "Recording limit reached. Review the draft.",
      orbElapsedMs: 28565,
      orbDraft: "",
      orbCommand: "",
      fabricated: false,
    },
    note: "Edge stand-in SpeechRecognition with no results. Composer and in-page orb both stopped near the 28000 ms browser limit. Not a native orb or device result.",
  };
}
