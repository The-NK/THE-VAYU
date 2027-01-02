// WQ-071 HINDI RECOGNITION REMEDIATION / Regression and fault interaction. Source lines 52051-52057.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-071",
  title: "HINDI RECOGNITION REMEDIATION / Regression and fault interaction",
  sourceLines: "52051-52057",
  criterion: "WQ-071 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: VAD threshold suppresses speech.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains nonempty intelligible transcript or clearly unresolved issue with measured facts. If fault persists, inspect sample-rate, pack and VAD pipeline; do not fabricate recognition. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "HINDI RECOGNITION REMEDIATION / Regression and fault interaction",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
