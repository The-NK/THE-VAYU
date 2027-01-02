// EXEC-124 Code switching. Source lines 62694-62698.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-124",
  title: "Code switching",
  sourceLines: "62694-62698",
  criterion: "EXEC-124: Code switching\n  Setup and fixture: English-Telugu mixed sentence\n  Operator or automated action: Compare explicit and automatic modes\n  Acceptance / failure boundary: Report language changes and accuracy\n  Evidence to retain: Mode comparison",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Code switching",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-124: Code switching Setup and fixture: English-Telugu mixed sentence Operator or automated action: Compare explicit and automatic modes Acceptance / failure boundary: Report l",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
