// WQ-199 VISUAL GROUNDING FALLBACKS / Regression and fault interaction. Source lines 53107-53113.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-199",
  title: "VISUAL GROUNDING FALLBACKS / Regression and fault interaction",
  sourceLines: "53107-53113",
  criterion: "WQ-199 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Different layout appears after vision output.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains target confidently verified or ask clarification; no arbitrary coordinate guessing. If fault persists, discard old coordinates and inspect current target. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "VISUAL GROUNDING FALLBACKS / Regression and fault interaction",
    observed: "No desktop screenshot fixture was captured through the installed client. Criterion re-read: WQ-199 — Regression and fault interaction Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Different layout appears after vision output. O",
    prerequisite: "An approved desktop capture target and an installed client screen-capture path are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
