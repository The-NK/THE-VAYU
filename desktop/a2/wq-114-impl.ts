// WQ-114 APP DISCOVERY AND DISAMBIGUATION / Plan and preview contract. Source lines 52412-52418.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-114",
  title: "APP DISCOVERY AND DISAMBIGUATION / Plan and preview contract",
  sourceLines: "52412-52418",
  criterion: "WQ-114 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Two harmless installed apps with similar display names) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Ask to open the specified app from trusted installed catalog. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim list true candidates, select exact app then launch until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "APP DISCOVERY AND DISAMBIGUATION / Plan and preview contract",
    observed: "Local engine plan mode returned planned with step Open Specified app from the trusted installed catalog on your PC. Executed: false. The required fixture was not established, and the preview did not list permissions or postconditions.",
    prerequisite: "The named fixture was not established, and the returned preview did not include scope, permissions, and postconditions.",
    note: "The plan response is a local engine observation. It is not the full plan-contract result.",
  };
}
