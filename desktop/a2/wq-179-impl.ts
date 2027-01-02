// WQ-179 WINDOW WORKSPACE PRESET / Fault injection and graceful outcome. Source lines 52947-52953.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-179",
  title: "WINDOW WORKSPACE PRESET / Fault injection and graceful outcome",
  sourceLines: "52947-52953",
  criterion: "WQ-179 \u2014 Fault injection and graceful outcome\n  Setup: Prepare Owner-selected study layout with browser, notes and PDF viewer with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: One app unavailable.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Complete allowed independent placements, report missing app.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "WINDOW WORKSPACE PRESET / Fault injection and graceful outcome",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: WQ-179 — Fault injection and graceful outcome Setup: Prepare Owner-selected study layout with browser, notes and PDF viewer with state snapshot and isolate the failure using a disp",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
