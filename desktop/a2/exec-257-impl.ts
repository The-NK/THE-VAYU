// EXEC-257 Quiet hours. Source lines 63469-63473.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-257",
  title: "Quiet hours",
  sourceLines: "63469-63473",
  criterion: "EXEC-257: Quiet hours\n  Setup and fixture: Policy active during ordinary update\n  Operator or automated action: Queue or suppress per rule\n  Acceptance / failure boundary: No unexpected audible interruption\n  Evidence to retain: Timing fixture",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "No unexpected audible interruption",
    observed: { doNotDisturb: true, noticeCountAfterQuietUpdate: 1, noticeText: "A task update is ready." },
    prerequisite: "Do not disturb kept the in-app notice count at 1 for a later completed task. Audible interruption was not measured because this VM has no audio device.",
  };
}
