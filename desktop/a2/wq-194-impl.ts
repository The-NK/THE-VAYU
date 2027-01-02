// WQ-194 VISUAL GROUNDING FALLBACKS / Plan and preview contract. Source lines 53072-53078.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-194",
  title: "VISUAL GROUNDING FALLBACKS / Plan and preview contract",
  sourceLines: "53072-53078",
  criterion: "WQ-194 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Authorized image of ordinary test app where semantic labels unavailable) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Locate requested visible control in image and revalidate before permitted action. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim target confidently verified or ask clarification; no arbitrary coordinate guessing until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "VISUAL GROUNDING FALLBACKS / Plan and preview contract",
    observed: "Local engine plan mode returned planned with step Locate the requested visible control in the image and revalidate before action.. Executed: false. The required fixture was not established, and the preview did not list permissions or postconditions.",
    prerequisite: "The named fixture was not established, and the returned preview did not include scope, permissions, and postconditions.",
    note: "The plan response is a local engine observation. It is not the full plan-contract result.",
  };
}
