// EXEC-108 Disconnected inference. Source lines 62599-62603.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-108",
  title: "Disconnected inference",
  sourceLines: "62599-62603",
  criterion: "EXEC-108: Disconnected inference\n  Setup and fixture: Verified pack installed\n  Operator or automated action: Disable network then decode\n  Acceptance / failure boundary: Local recognition works without API key\n  Evidence to retain: Network trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Disconnected inference",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-108: Disconnected inference Setup and fixture: Verified pack installed Operator or automated action: Disable network then decode Acceptance / failure boundary: Local recogniti",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
