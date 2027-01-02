// EXEC-142 Background service. Source lines 62799-62803.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-142",
  title: "Background service",
  sourceLines: "62799-62803",
  criterion: "EXEC-142: Background service\n  Setup and fixture: Active visible voice mode\n  Operator or automated action: Switch apps and stop via notification\n  Acceptance / failure boundary: Mic released as expected\n  Evidence to retain: Service logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Background service",
    observed: "No device install or device lifecycle check was run on this Windows VM. Criterion re-read: EXEC-142: Background service Setup and fixture: Active visible voice mode Operator or automated action: Switch apps and stop via notification Acceptance / failure boundary: Mic rel",
    prerequisite: "An installed Android or physical device session is required. The Windows emulator and Test Lab were not started, and Ubuntu emulator work was not duplicated.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
