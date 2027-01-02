// EXEC-155 Vosk comparison. Source lines 62874-62878.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-155",
  title: "Vosk comparison",
  sourceLines: "62874-62878",
  criterion: "EXEC-155: Vosk comparison\n  Setup and fixture: Identical corpus and hardware\n  Operator or automated action: Run both available engines\n  Acceptance / failure boundary: Separate WER/CER and latency comparison\n  Evidence to retain: Results table",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Vosk comparison",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
