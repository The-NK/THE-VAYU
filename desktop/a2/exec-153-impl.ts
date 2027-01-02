// EXEC-153 Memory. Source lines 62864-62868.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-153",
  title: "Memory",
  sourceLines: "62864-62868",
  criterion: "EXEC-153: Memory\n  Setup and fixture: Baseline idle plus model active\n  Operator or automated action: Measure RSS or platform equivalent\n  Acceptance / failure boundary: Report peak and post-stop memory\n  Evidence to retain: Profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Memory",
    observed: "Local engine memory was sampled earlier. No speech model was loaded, and a multi-hour client session was not run. Criterion re-read: EXEC-153: Memory Setup and fixture: Baseline idle plus model active Operator or automated action: Measure RSS or platform equivalent Acceptance / failure boundary: Report peak and ",
    prerequisite: "An active speech model, installed clients, and the required workload duration are not available.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
