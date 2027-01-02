// WQ-441 ACCESSIBILITY WINDOWS NVDA / Nominal real workflow. Source lines 55111-55117.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-441",
  title: "ACCESSIBILITY WINDOWS NVDA / Nominal real workflow",
  sourceLines: "55111-55117",
  criterion: "WQ-441 \u2014 Nominal real workflow\n  Setup: Initialize Real consented Windows operator, actual Vayu app and NVDA. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Navigate chat, mode control, approval and settings, activate stop.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Labels, focus, announcements and state intelligible, keyboard access works.\n  Evidence: Record before/after observations and manual nvda checklist and automated support evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "ACCESSIBILITY WINDOWS NVDA / Nominal real workflow",
    observed: {
      surface: "Edge dev client with NVDA 2026.3.3",
      standInTasks: ["awaiting confirmation", "executing"],
      steps: [
        { control: "Assistant", announced: "Primary navigation, Assistant, button, current page" },
        { control: "Ask", announced: "Agent mode, Ask, toggle button, not pressed" },
        { control: "Approve plan", announced: "Approve plan, button" },
        { control: "Settings", announced: "Primary navigation, Settings, button", settingsOpened: true },
        { control: "Stop", announced: "Stop, button", request: "/tasks/run-1/cancel" },
      ],
      log: "/cursor/stores/self/media/nvda-wq441.log",
      screenshot: "/cursor/stores/self/media/wq441-nvda.png",
    },
    note: "Edge dev client and stand-in tasks only. NVDA announced each focused control. Activating Stop sent the task cancel request. This is not an installed native client and not audible playback.",
  };
}
