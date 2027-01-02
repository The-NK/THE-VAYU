// WQ-127 UI ACCESSIBILITY TARGET RESOLUTION / Regression and fault interaction. Source lines 52513-52519.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-127",
  title: "UI ACCESSIBILITY TARGET RESOLUTION / Regression and fault interaction",
  sourceLines: "52513-52519",
  criterion: "WQ-127 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Control moved or hidden after snapshot.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains correct enabled semantic element selected and expected state change. If fault persists, re-resolve current visible state rather than click stale coordinate. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "UI ACCESSIBILITY TARGET RESOLUTION / Regression and fault interaction",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: WQ-127 — Regression and fault interaction Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Control moved or hidden after snapshot. Operato",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
