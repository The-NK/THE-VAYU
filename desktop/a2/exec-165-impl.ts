// EXEC-165 DPI change. Source lines 62934-62938.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-165",
  title: "DPI change",
  sourceLines: "62934-62938",
  criterion: "EXEC-165: DPI change\n  Setup and fixture: 100 and 150 percent monitors\n  Operator or automated action: Move between displays\n  Acceptance / failure boundary: No clipping or incorrect hit targets\n  Evidence to retain: Screenshots",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "DPI change",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
