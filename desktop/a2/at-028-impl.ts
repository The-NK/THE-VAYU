// AT-028 Noisy audio. Source lines 58590-58595.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-028",
  title: "Noisy audio",
  sourceLines: "58590-58595",
  criterion: "AT-028: Noisy audio\n  Platform/scope: STT\n  Given: Synthetic background noise fixture\n  When: Submit recognized phrase\n  Then: Meaningful output or honest low-quality retry; no guessed recipient execution\n  Required evidence: Recognition output and confidence if supported",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Noisy audio",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
