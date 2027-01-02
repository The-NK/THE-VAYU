// WQ-159 KEYBOARD SHORTCUTS AND NAVIGATION / Regression and fault interaction. Source lines 52777-52783.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-159",
  title: "KEYBOARD SHORTCUTS AND NAVIGATION / Regression and fault interaction",
  sourceLines: "52777-52783",
  criterion: "WQ-159 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Shortcut conflicts with desktop automation.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains expected current tab/selection without accidental global shortcut. If fault persists, explain conflict and use safe semantic alternative. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "KEYBOARD SHORTCUTS AND NAVIGATION / Regression and fault interaction",
    observed: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    prerequisite: "The original WQ fixture requires a native or device surface that this session cannot exercise without reserved product edits.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
