// EXEC-164 Monitor disconnect. Source lines 62929-62933.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-164",
  title: "Monitor disconnect",
  sourceLines: "62929-62933",
  criterion: "EXEC-164: Monitor disconnect\n  Setup and fixture: Orb on secondary monitor\n  Operator or automated action: Disconnect secondary display\n  Acceptance / failure boundary: Relocates to valid primary work area\n  Evidence to retain: Before/after coordinates",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Monitor disconnect",
    observed: "No secondary monitor was present to disconnect. Criterion re-read: EXEC-164: Monitor disconnect Setup and fixture: Orb on secondary monitor Operator or automated action: Disconnect secondary display Acceptance / failure boundary: Relocates to vali",
    prerequisite: "A second display that can be disconnected is not available, and the native orb was not running.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
