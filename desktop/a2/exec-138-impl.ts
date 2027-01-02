// EXEC-138 UI responsiveness. Source lines 62774-62778.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-138",
  title: "UI responsiveness",
  sourceLines: "62774-62778",
  criterion: "EXEC-138: UI responsiveness\n  Setup and fixture: Decode a long test segment\n  Operator or automated action: Use settings while active\n  Acceptance / failure boundary: No blocked main event loop beyond measured target\n  Evidence to retain: Latency profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "UI responsiveness",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-138: UI responsiveness Setup and fixture: Decode a long test segment Operator or automated action: Use settings while active Acceptance / failure boundary: No blocked main eve",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
