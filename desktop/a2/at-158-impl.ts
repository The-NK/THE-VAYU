// AT-158 Manual NVDA audit. Source lines 59669-59674.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-158",
  title: "Manual NVDA audit",
  sourceLines: "59669-59674",
  criterion: "AT-158: Manual NVDA audit\n  Platform/scope: Windows\n  Given: Actual app running with NVDA\n  When: Use keyboard to complete setup, select mode and review confirmation\n  Then: Core workflow usable with meaningful announcements and focus order\n  Required evidence: Manual audit checklist and issues",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "Manual NVDA audit",
    observed: {
      surface: "Edge dev client with NVDA 2026.3.3",
      setupHeadingsShown: [
        "Private, policy-gated action assistance",
        "Local vs. cloud speech processing",
        "Optional microphone check",
        "Provider setup",
        "Try a safe synthetic command",
      ],
      headingsAnnounced: ["Private, policy-gated action assistance"],
      laterSetupHeadingsAnnounced: false,
      askPressed: "false",
      askAnnouncement: "Ask applies after this task finishes.",
      approvePlanAnnounced: true,
      log: "/cursor/stores/self/media/nvda-at158.log",
      screenshot: "/cursor/stores/self/media/at158-nvda.png",
    },
    note: "Keyboard completed setup, but NVDA announced only the first setup heading. Later Next activations kept focus on Next and the new headings were not announced. Ask stayed unpressed because a confirmation task was open, and NVDA announced that. Approve plan was announced. Edge client only.",
  };
}
