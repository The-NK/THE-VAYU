// EXEC-180 Lock screen. Source lines 63019-63023.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-180",
  title: "Lock screen",
  sourceLines: "63019-63023",
  criterion: "EXEC-180: Lock screen\n  Setup and fixture: Private preview enabled and device locked\n  Operator or automated action: Inspect notification visibility\n  Acceptance / failure boundary: Private content not exposed\n  Evidence to retain: Physical screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Lock screen",
    observed: "The interactive session was left unlocked. Criterion re-read: EXEC-180: Lock screen Setup and fixture: Private preview enabled and device locked Operator or automated action: Inspect notification visibility Acceptance / failure boundary: Priv",
    prerequisite: "A locked session and an installed client notification preview are required. This session was not locked.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
