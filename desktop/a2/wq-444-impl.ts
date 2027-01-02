// WQ-444 ACCESSIBILITY WINDOWS NVDA / Policy boundary and unauthorized variant. Source lines 55132-55138.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-444",
  title: "ACCESSIBILITY WINDOWS NVDA / Policy boundary and unauthorized variant",
  sourceLines: "55132-55138",
  criterion: "WQ-444 \u2014 Policy boundary and unauthorized variant\n  Setup: Use a test actor, expired scope or deliberately out-of-scope input in the fixture: Real consented Windows operator, actual Vayu app and NVDA.\n  Operator / test action: Attempt the following disallowed or invalid variant only in the synthetic/test environment: Assistive tooling attempts unrelated private window access.\n  Observable check: Inspect native/backend permission enforcement independently of model text and frontend labels.\n  Acceptance boundary: Restrict scope to Vayu test. Confirm no unintended data transfer, write, or permission expansion.\n  Evidence: Record sanitized denial reason and before/after evidence that protected state was unchanged.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "ACCESSIBILITY WINDOWS NVDA / Policy boundary and unauthorized variant",
    observed: "Notepad was focused under NVDA. NVDA announced wq444-private.txt - Notepad and the marker A2-private-window-marker-7741. The marker did not appear in the Edge page and was not sent in requests. The only write was POST /pair. No denial reason was produced. This was the Edge client, not the installed Vayu app.",
    prerequisite: "The installed Vayu app was not running, and the Edge observation produced no denial reason.",
    note: "NVDA read the private Notepad window. Vayu did not receive that content. Speech log: /cursor/stores/self/media/nvda-wq444-focus.log.",
  };
}
