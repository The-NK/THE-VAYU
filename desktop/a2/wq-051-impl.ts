// WQ-051 WAKE-WORD ACTIVATION / Fault injection and graceful outcome. Source lines 51891-51897.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-051",
  title: "WAKE-WORD ACTIVATION / Fault injection and graceful outcome",
  sourceLines: "51891-51897",
  criterion: "WQ-051 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Local installed wake detector with authorized audio samples, network disabled with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Play similar phrase or background conversation without intended command.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: No unauthorized action; report false activation and allow cancel.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WAKE-WORD ACTIVATION / Fault injection and graceful outcome",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
