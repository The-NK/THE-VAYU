// EXEC-166 Always on top. Source lines 62939-62943.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-166",
  title: "Always on top",
  sourceLines: "62939-62943",
  criterion: "EXEC-166: Always on top\n  Setup and fixture: User enables optional topmost\n  Operator or automated action: Open another ordinary application\n  Acceptance / failure boundary: Orb behaves as requested without unexpected keyboard capture\n  Evidence to retain: Physical video",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Always on top",
    observed: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    prerequisite: "Installed native Windows control, tray, multi-monitor, or disposable Notepad fixtures are not available. cargo/rustc are absent.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
