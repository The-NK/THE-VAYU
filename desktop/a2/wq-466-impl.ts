// WQ-466 REDUCED MOTION AND VISUAL PREFERENCES / Plan and preview contract. Source lines 55316-55322.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-466",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Plan and preview contract",
  sourceLines: "55316-55322",
  criterion: "WQ-466 \u2014 Plan and preview contract\n  Setup: Use the same fixture (OS reduced-motion and app preference combinations, dark/light and high contrast) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Toggle preferences during orb and task-state changes. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim no excessive motion; all state still apparent by label/icon until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "REDUCED MOTION AND VISUAL PREFERENCES / Plan and preview contract",
    observed: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    prerequisite: "The reduced-motion criterion needs OS reduced-motion, app preference, dark/light and high-contrast combinations. The full combination matrix was not completed on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
