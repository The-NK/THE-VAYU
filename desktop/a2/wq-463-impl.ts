// WQ-463 RESPONSIVE LAYOUT AND LOCALIZATION / Regression and fault interaction. Source lines 55285-55291.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-463",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Regression and fault interaction",
  sourceLines: "55285-55291",
  criterion: "WQ-463 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Long localized label or very long generated text.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains no clipped essential controls; correct mixed-script display, accessible focus and mode controls. If fault persists, wrap/reflow with readable content and no horizontal overflow. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "RESPONSIVE LAYOUT AND LOCALIZATION / Regression and fault interaction",
    observed: "The responsive-layout criterion needs 320px, tablet, desktop, 130/200 percent text, English/Hindi/Telugu and RTL. Hindi and Telugu display locales are not offered on this build, and the full matrix was not completed.",
    prerequisite: "The responsive-layout criterion needs 320px, tablet, desktop, 130/200 percent text, English/Hindi/Telugu and RTL. Hindi and Telugu display locales are not offered on this build, and the full matrix was not completed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
