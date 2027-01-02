// EXEC-327 Voice to reminder. Source lines 63879-63883.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-327",
  title: "Voice to reminder",
  sourceLines: "63879-63883",
  criterion: "EXEC-327: Voice to reminder\n  Setup and fixture: Consented spoken test phrase\n  Operator or automated action: Transcribe, review time and schedule\n  Acceptance / failure boundary: Correct future reminder after appropriate confirmation\n  Evidence to retain: Transcript and schedule",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Voice to reminder",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-327: Voice to reminder Setup and fixture: Consented spoken test phrase Operator or automated action: Transcribe, review time and schedule Acceptance / failure boundary: Correc",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
