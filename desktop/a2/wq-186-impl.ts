// WQ-186 DESKTOP SCREEN AND VISUAL CONSENT / Plan and preview contract. Source lines 53006-53012.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-186",
  title: "DESKTOP SCREEN AND VISUAL CONSENT / Plan and preview contract",
  sourceLines: "53006-53012",
  criterion: "WQ-186 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Approved test application and sample screenshot with sensitive-area marker) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Capture only selected region when required to answer user question. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim explicit capture scope, local processing or authorized provider, no unrelated regions until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "DESKTOP SCREEN AND VISUAL CONSENT / Plan and preview contract",
    observed: "A local test page and a screenshot containing SENSITIVE-MARKER-DO-NOT-CAPTURE were created. Plan mode echoed the capture request, targeted Vayu, and returned allow. No capture was dispatched. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
