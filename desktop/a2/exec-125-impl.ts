// EXEC-125 Noisy speech. Source lines 62699-62703.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-125",
  title: "Noisy speech",
  sourceLines: "62699-62703",
  criterion: "EXEC-125: Noisy speech\n  Setup and fixture: Licensed sample with background noise\n  Operator or automated action: Decode and evaluate\n  Acceptance / failure boundary: Record degradation honestly\n  Evidence to retain: Noise score",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Noisy speech",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
