// EXEC-112 Device unplug. Source lines 62624-62628.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-112",
  title: "Device unplug",
  sourceLines: "62624-62628",
  criterion: "EXEC-112: Device unplug\n  Setup and fixture: USB microphone disconnected mid-capture\n  Operator or automated action: Observe voice state\n  Acceptance / failure boundary: Old capture closes and device issue shown\n  Evidence to retain: Physical test",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device unplug",
    observed: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    prerequisite: "Physical or licensed audio capture evidence is missing. Capture-specific acceptance stays blocked.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
