// EXEC-144 Device no model. Source lines 62809-62813.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-144",
  title: "Device no model",
  sourceLines: "62809-62813",
  criterion: "EXEC-144: Device no model\n  Setup and fixture: Clean install offline\n  Operator or automated action: Open voice mode\n  Acceptance / failure boundary: Text fallback and clear install requirement\n  Evidence to retain: Device screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Device no model",
    observed: "No device install or device lifecycle check was run on this Windows VM. Criterion re-read: EXEC-144: Device no model Setup and fixture: Clean install offline Operator or automated action: Open voice mode Acceptance / failure boundary: Text fallback and clear install requ",
    prerequisite: "An installed Android or physical device session is required. The Windows emulator and Test Lab were not started, and Ubuntu emulator work was not duplicated.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
