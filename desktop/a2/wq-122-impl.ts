// WQ-122 UI ACCESSIBILITY TARGET RESOLUTION / Plan and preview contract. Source lines 52478-52484.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-122",
  title: "UI ACCESSIBILITY TARGET RESOLUTION / Plan and preview contract",
  sourceLines: "52478-52484",
  criterion: "WQ-122 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Test app with two similar buttons plus disabled one) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Find named control by role, visible label and window scope; preview then activate. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim correct enabled semantic element selected and expected state change until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "UI ACCESSIBILITY TARGET RESOLUTION / Plan and preview contract",
    observed: {"id":"WQ-122","http":200,"taskStatus":"planned","summary":"Plan ready (1 step(s)). No actions executed yet: 1. Unsupported step (allow)","stepCount":1,"steps":[{"status":"planned","summary":"Unsupported step","action":"assistant_plan","result":"Planned only — not executed."}],"executed":false},
    note: "Local engine plan mode returned Unsupported step for finding a named control by role, label, and window scope. No action was executed.",
  };
}
