// WQ-138 SCROLL, ZOOM AND DIRECTION / Plan and preview contract. Source lines 52610-52616.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-138",
  title: "SCROLL, ZOOM AND DIRECTION / Plan and preview contract",
  sourceLines: "52610-52616",
  criterion: "WQ-138 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Long text test app with known content positions) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Scroll down one viewport, then return to original section. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim only selected viewport moves; direction and amount expected until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "SCROLL, ZOOM AND DIRECTION / Plan and preview contract",
    observed: {"id":"WQ-138","http":200,"taskStatus":"planned","summary":"Plan ready (1 step(s)). No actions executed yet: 1. Unsupported step (allow)","stepCount":1,"steps":[{"status":"planned","summary":"Unsupported step","action":"assistant_plan","result":"Planned only — not executed."}],"executed":false},
    note: "Local engine plan mode returned Unsupported step for scrolling down one viewport and returning. No action was executed.",
  };
}
