// EXEC-187 Keyboard launch. Source lines 63064-63068.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-187",
  title: "Keyboard launch",
  sourceLines: "63064-63068",
  criterion: "EXEC-187: Keyboard launch\n  Setup and fixture: Windows client installed\n  Operator or automated action: Navigate from launch to composer without mouse\n  Acceptance / failure boundary: All necessary controls accessible\n  Evidence to retain: Checklist",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "All necessary controls accessible",
    observed: {
      platform: "Edge browser client",
      tabReachedPairingKey: true,
      connectReachedByKeyboard: true,
      ctrlKFocusedCommand: true,
      paletteOpened: true,
      paletteClosedWithEscape: true,
      namedControls: ["Command", "Dictate", "Send", "Settings", "Agent mode", "Ask", "Plan"],
    },
    prerequisite: "The criterion requires an installed Windows client. This VM has no Rust toolchain, no MSVC linker, and no vayu-desktop.exe. The keyboard checklist above is browser evidence only.",
  };
}
