// EXEC-292 Decoder plus UI. Source lines 63674-63678.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-292",
  title: "Decoder plus UI",
  sourceLines: "63674-63678",
  criterion: "EXEC-292: Decoder plus UI\n  Setup and fixture: Active TinyASR and app navigation\n  Operator or automated action: Interact with settings\n  Acceptance / failure boundary: No unacceptable freeze; record latency\n  Evidence to retain: Native profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Decoder plus UI",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
