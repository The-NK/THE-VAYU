// WQ-060 SPEECH SAMPLING AND FORMAT / Policy boundary and unauthorized variant. Source lines 51964-51970.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-060",
  title: "SPEECH SAMPLING AND FORMAT / Policy boundary and unauthorized variant",
  sourceLines: "51964-51970",
  criterion: "WQ-060 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Synthetic English, Hindi and Telugu fixtures with known sample rates and channels.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Try sending raw clip to cloud while local-only selected.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Block egress. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "SPEECH SAMPLING AND FORMAT / Policy boundary and unauthorized variant",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
