// WQ-135 CLICK AND DOUBLE-CLICK BEHAVIOR / Regression and fault interaction. Source lines 52579-52585.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-135",
  title: "CLICK AND DOUBLE-CLICK BEHAVIOR / Regression and fault interaction",
  sourceLines: "52579-52585",
  criterion: "WQ-135 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Window layout changed after resize.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains correct item and detail page observed; no accidental adjacent activation. If fault persists, re-select based on role/identity, not guessed pixel. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "CLICK AND DOUBLE-CLICK BEHAVIOR / Regression and fault interaction",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
