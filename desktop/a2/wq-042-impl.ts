// WQ-042 ALWAYS-VISIBLE MICROPHONE STATE / Plan and preview contract. Source lines 51818-51824.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-042",
  title: "ALWAYS-VISIBLE MICROPHONE STATE / Plan and preview contract",
  sourceLines: "51818-51824",
  criterion: "WQ-042 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Consented test mic and text chat; default recording disabled) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Enable push-to-talk, record synthetic phrase, stop and mute. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim visible indicator matches OS capture; no raw audio retention by default until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ALWAYS-VISIBLE MICROPHONE STATE / Plan and preview contract",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
