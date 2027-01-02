// WQ-458 RESPONSIVE LAYOUT AND LOCALIZATION / Plan and preview contract. Source lines 55250-55256.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-458",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Plan and preview contract",
  sourceLines: "55250-55256",
  criterion: "WQ-458 \u2014 Plan and preview contract\n  Setup: Use the same fixture (320px mobile, tablet, desktop, 130/200% text scales, English/Hindi/Telugu and supported RTL) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Open chat, settings, provider list and approvals. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim no clipped essential controls; correct mixed-script display, accessible focus and mode controls until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "RESPONSIVE LAYOUT AND LOCALIZATION / Plan and preview contract",
    observed: "The responsive-layout criterion needs 320px, tablet, desktop, 130/200 percent text, English/Hindi/Telugu and RTL. Hindi and Telugu display locales are not offered on this build, and the full matrix was not completed.",
    prerequisite: "The responsive-layout criterion needs 320px, tablet, desktop, 130/200 percent text, English/Hindi/Telugu and RTL. Hindi and Telugu display locales are not offered on this build, and the full matrix was not completed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
