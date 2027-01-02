// WQ-471 REDUCED MOTION AND VISUAL PREFERENCES / Regression and fault interaction. Source lines 55351-55357.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-471",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Regression and fault interaction",
  sourceLines: "55351-55357",
  criterion: "WQ-471 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: System setting changes while app active.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains no excessive motion; all state still apparent by label/icon. If fault persists, preference updates without losing user context. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "REDUCED MOTION AND VISUAL PREFERENCES / Regression and fault interaction",
    observed: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    prerequisite: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
