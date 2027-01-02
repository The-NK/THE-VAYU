// EXEC-168 Hidden mic control. Source lines 62949-62953.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-168",
  title: "Hidden mic control",
  sourceLines: "62949-62953",
  criterion: "EXEC-168: Hidden mic control\n  Setup and fixture: Orb active during voice\n  Operator or automated action: Hide full window then press stop\n  Acceptance / failure boundary: Listening ends and indication clears\n  Evidence to retain: Device trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Hidden mic control",
    observed: "The Edge orb was present and dictation reached Listening. The Edge window was minimized. document.hidden stayed false and Listening stayed active. Stop was pressed while the window was minimized. Listening ended and the status became Dictation stopped manually. The window was then restored.",
    prerequisite: "The installed client was not running, so the required device trace was not produced.",
    note: "This is an Edge window observation, not a device trace.",
  };
}
