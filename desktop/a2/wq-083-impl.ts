// WQ-083 CODE-SWITCHING AND TRANSLITERATION / Fault injection and graceful outcome. Source lines 52155-52161.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-083",
  title: "CODE-SWITCHING AND TRANSLITERATION / Fault injection and graceful outcome",
  sourceLines: "52155-52161",
  criterion: "WQ-083 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Consented synthetic Hinglish and Telugu-English utterances plus reference intents with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Confused app name maps to two candidates.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Ask user to choose actual candidate.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CODE-SWITCHING AND TRANSLITERATION / Fault injection and graceful outcome",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
