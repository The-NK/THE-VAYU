// EXEC-167 Shortcut conflict. Source lines 62944-62948.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-167",
  title: "Shortcut conflict",
  sourceLines: "62944-62948",
  criterion: "EXEC-167: Shortcut conflict\n  Setup and fixture: Another app uses same accelerator\n  Operator or automated action: Trigger configured shortcut\n  Acceptance / failure boundary: Detect conflict or honor explicit binding\n  Evidence to retain: Shortcut log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Shortcut conflict",
    observed: "cargo, the MSVC linker, and vayu-desktop.exe are absent, so the native orb and global shortcut were not started. Criterion re-read: EXEC-167: Shortcut conflict Setup and fixture: Another app uses same accelerator Operator or automated action: Trigger configured shortcut Acceptance / failure boundary: Detect con",
    prerequisite: "The installed Windows client and a second ordinary application using the same accelerator are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
