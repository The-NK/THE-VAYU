// WQ-195 VISUAL GROUNDING FALLBACKS / Fault injection and graceful outcome. Source lines 53079-53085.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-195",
  title: "VISUAL GROUNDING FALLBACKS / Fault injection and graceful outcome",
  sourceLines: "53079-53085",
  criterion: "WQ-195 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Authorized image of ordinary test app where semantic labels unavailable with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Different layout appears after vision output.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Discard old coordinates and inspect current target.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "VISUAL GROUNDING FALLBACKS / Fault injection and graceful outcome",
    observed: "No desktop screenshot fixture was captured through the installed client. Criterion re-read: WQ-195 — Fault injection and graceful outcome Setup: Prepare Authorized image of ordinary test app where semantic labels unavailable with state snapshot and isolate the failure usi",
    prerequisite: "An approved desktop capture target and an installed client screen-capture path are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
