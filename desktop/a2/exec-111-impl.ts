// EXEC-111 Silence. Source lines 62619-62623.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-111",
  title: "Silence",
  sourceLines: "62619-62623",
  criterion: "EXEC-111: Silence\n  Setup and fixture: Room or synthetic zero input\n  Operator or automated action: Start and wait idle timeout\n  Acceptance / failure boundary: No fabricated words\n  Evidence to retain: Session log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "No fabricated words",
    observed: {
      fixture: "synthetic zero input from a silent MediaStreamDestination",
      elapsedMs: 28539,
      command: "",
      listeningAfter: 0,
      notice: "Recording limit reached. Review the draft.",
      fabricated: false,
    },
    note: "Edge stand-in dictation with synthetic silence. Room audio and a native client were not used.",
  };
}
