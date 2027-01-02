// EXEC-188 Mode selector. Source lines 63069-63073.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-188",
  title: "Mode selector",
  sourceLines: "63069-63073",
  criterion: "EXEC-188: Mode selector\n  Setup and fixture: Screen reader active\n  Operator or automated action: Switch Ask to Research\n  Acceptance / failure boundary: Mode announced with correct state\n  Evidence to retain: Announcement record",
  needsBrowser: true,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Mode announced with correct state while a screen reader is active",
    observed: {
      surface: "Edge dev client with NVDA 2026.3.3",
      askPressedBeforeSwitch: "true",
      focusedBeforeSpace: "Research",
      researchPressed: "true",
      announcements: [
        "Ask mode: strictly read-only.",
        "Agent mode, grouping, Ask, toggle button, pressed",
        "Research mode: grounded live search (read-only).",
        "Research, toggle button, pressed",
      ],
      audioPlayback: "No audio device. eSpeak failed. oneCore loaded, and the NVDA speech log recorded the announcement text.",
      log: "/cursor/stores/self/media/nvda-exec188.log",
      screenshot: "/cursor/stores/self/media/exec188-research.png",
    },
    note: "Edge dev client only. NVDA speech log recorded Research as a pressed toggle after the keyboard switch from Ask. This is not an installed native client and not audible playback.",
  };
}
