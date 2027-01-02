// EXEC-150 Offline browser. Source lines 62844-62848.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-150",
  title: "Offline browser",
  sourceLines: "62844-62848",
  criterion: "EXEC-150: Offline browser\n  Setup and fixture: Cache and model ready\n  Operator or automated action: Disconnect network and decode\n  Acceptance / failure boundary: No external inference request\n  Evidence to retain: Network log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline browser",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-150: Offline browser Setup and fixture: Cache and model ready Operator or automated action: Disconnect network and decode Acceptance / failure boundary: No external inference ",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
