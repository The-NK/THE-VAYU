// WQ-044 ALWAYS-VISIBLE MICROPHONE STATE / Policy boundary and unauthorized variant. Source lines 51832-51838.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-044",
  title: "ALWAYS-VISIBLE MICROPHONE STATE / Policy boundary and unauthorized variant",
  sourceLines: "51832-51838",
  criterion: "WQ-044 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Consented test mic and text chat; default recording disabled.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Try initiating capture from hidden browser or unpaired device.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Deny unless explicitly authorized visible session. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ALWAYS-VISIBLE MICROPHONE STATE / Policy boundary and unauthorized variant",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
