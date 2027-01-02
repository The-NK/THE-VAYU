// WQ-442 ACCESSIBILITY WINDOWS NVDA / Plan and preview contract. Source lines 55118-55124.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-442",
  title: "ACCESSIBILITY WINDOWS NVDA / Plan and preview contract",
  sourceLines: "55118-55124",
  criterion: "WQ-442 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Real consented Windows operator, actual Vayu app and NVDA) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Navigate chat, mode control, approval and settings, activate stop. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim labels, focus, announcements and state intelligible, keyboard access works until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY WINDOWS NVDA / Plan and preview contract",
    observed: {"http":200,"taskStatus":"planned","summary":"Plan ready (1 step(s)). No actions executed yet: 1. Navigate chat, mode control, approval and settings, activate stop. (allow)","steps":[{"status":"planned","summary":"Navigate chat, mode control, approval and settings, activate stop.","action":"assistant_plan","result":"Planned only — not executed."}],"executed":false},
    prerequisite: "The preview did not list permissions or postconditions.",
    note: "Local engine plan mode returned the requested navigation text and executed nothing.",
  };
}
