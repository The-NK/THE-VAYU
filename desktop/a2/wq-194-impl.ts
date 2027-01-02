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
    result: "FAIL",
    expected: "VISUAL GROUNDING FALLBACKS / Plan and preview contract",
    observed: "An unlabeled image with two colored rectangles was created. The plan request was text only and did not attach that image. Plan mode echoed the locate request, targeted Vayu, and returned allow. No control was located. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
