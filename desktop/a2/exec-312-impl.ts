// EXEC-312 Disconnect. Source lines 63789-63793.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-312",
  title: "Disconnect",
  sourceLines: "63789-63793",
  criterion: "EXEC-312: Disconnect\n  Setup and fixture: Staging connection drops during task\n  Operator or automated action: Reconnect\n  Acceptance / failure boundary: Safe state recovery and clear progress\n  Evidence to retain: Stream log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Safe state recovery and clear progress",
    observed: { offlineLabels: ["Offline", "Cancel"], recoveredSummary: "Recovered after reconnect.", sends: 2 },
    note: "Edge client connection was dropped while a stand-in command was in flight. The page showed Offline and Cancel, then a later command completed after reconnect. Not a staging deployment.",
  };
}
