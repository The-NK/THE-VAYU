// EXEC-156 Offline quality. Source lines 62879-62883.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-156",
  title: "Offline quality",
  sourceLines: "62879-62883",
  criterion: "EXEC-156: Offline quality\n  Setup and fixture: Network disabled with packs installed\n  Operator or automated action: Repeat subset\n  Acceptance / failure boundary: Local accuracy measured without API dependency\n  Evidence to retain: Offline logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline quality",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-156: Offline quality Setup and fixture: Network disabled with packs installed Operator or automated action: Repeat subset Acceptance / failure boundary: Local accuracy measure",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
