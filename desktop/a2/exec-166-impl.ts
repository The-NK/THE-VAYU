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
    observed: "cargo, the MSVC linker, and vayu-desktop.exe are absent, so the native orb and global shortcut were not started. Criterion re-read: EXEC-166: Always on top Setup and fixture: User enables optional topmost Operator or automated action: Open another ordinary application Acceptance / failure boundary: Orb behaves ",
    prerequisite: "The installed Windows client and a second ordinary application using the same accelerator are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
