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
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
