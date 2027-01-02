// EXEC-258 Tap action. Source lines 63474-63478.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-258",
  title: "Tap action",
  sourceLines: "63474-63478",
  criterion: "EXEC-258: Tap action\n  Setup and fixture: Task notification selected on device\n  Operator or automated action: Open related status\n  Acceptance / failure boundary: Correct task and account opened\n  Evidence to retain: Navigation record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Tap action",
    observed: "No device install or device lifecycle check was run on this Windows VM. Criterion re-read: EXEC-258: Tap action Setup and fixture: Task notification selected on device Operator or automated action: Open related status Acceptance / failure boundary: Correct task and accou",
    prerequisite: "An installed Android or physical device session is required. The Windows emulator and Test Lab were not started, and Ubuntu emulator work was not duplicated.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
