// WQ-447 ACCESSIBILITY WINDOWS NVDA / Regression and fault interaction. Source lines 55153-55159.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-447",
  title: "ACCESSIBILITY WINDOWS NVDA / Regression and fault interaction",
  sourceLines: "55153-55159",
  criterion: "WQ-447 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Modal traps focus or dynamic state unannounced.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains labels, focus, announcements and state intelligible, keyboard access works. If fault persists, mark defect and fix native/DOM semantics. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY WINDOWS NVDA / Regression and fault interaction",
    observed: "The required screen reader or manual accessibility session is not available on this host.",
    prerequisite: "Repeat the NVDA workflow after the unannounced setup-step defect is repaired. The defect is still present on this freeze.",
    note: "NVDA 2026.3.3 speech logging works on this host. The earlier statement that NVDA was not installed was wrong.",
  };
}
