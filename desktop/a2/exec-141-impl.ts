// EXEC-141 Rotation. Source lines 62794-62798.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-141",
  title: "Rotation",
  sourceLines: "62794-62798",
  criterion: "EXEC-141: Rotation\n  Setup and fixture: Recording on physical device\n  Operator or automated action: Rotate activity\n  Acceptance / failure boundary: No duplicate capture session\n  Evidence to retain: Lifecycle record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Rotation",
    observed: "No device install or device lifecycle check was run on this Windows VM. Criterion re-read: EXEC-141: Rotation Setup and fixture: Recording on physical device Operator or automated action: Rotate activity Acceptance / failure boundary: No duplicate capture session Evidenc",
    prerequisite: "An installed Android or physical device session is required. The Windows emulator and Test Lab were not started, and Ubuntu emulator work was not duplicated.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
