// WQ-187 DESKTOP SCREEN AND VISUAL CONSENT / Fault injection and graceful outcome. Source lines 53013-53019.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-187",
  title: "DESKTOP SCREEN AND VISUAL CONSENT / Fault injection and graceful outcome",
  sourceLines: "53013-53019",
  criterion: "WQ-187 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Approved test application and sample screenshot with sensitive-area marker with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Screenshot unavailable or stale.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Explain limitation or request renewed scope.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DESKTOP SCREEN AND VISUAL CONSENT / Fault injection and graceful outcome",
    observed: "No desktop screenshot fixture was captured through the installed client. Criterion re-read: WQ-187 — Fault injection and graceful outcome Setup: Prepare Approved test application and sample screenshot with sensitive-area marker with state snapshot and isolate the failure ",
    prerequisite: "An approved desktop capture target and an installed client screen-capture path are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
