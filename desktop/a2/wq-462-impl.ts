// WQ-462 RESPONSIVE LAYOUT AND LOCALIZATION / Resume and durable state validation. Source lines 55278-55284.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-462",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Resume and durable state validation",
  sourceLines: "55278-55284",
  criterion:
    "WQ-462 — Resume and durable state validation\n  Setup: Use authorized saved state from the defined interruption, without overwriting previously valid checkpoints.\n  Operator / test action: Continue after verifying account/device, target, compatible state and any approval requirements: Resize during pending approval.\n  Observable check: Confirm no duplicate operation, stale approval, lost user input or cross-account checkpoint access.\n  Acceptance boundary: Same approval target displayed, no duplicated submit.\n  Evidence: Retain recovery result, relevant state versions/fingerprints and observed post-resume state; avoid raw secrets or private recordings.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.confirms = [];
  state.tasks = [
    {
      task_id: "review-resume",
      session_id: "s",
      mode: "agent",
      plan_version: 1,
      origin_device: "desktop",
      active_device: "desktop",
      raw_input: "Move the editor",
      normalized_input: "Move the editor",
      status: "awaiting_confirmation",
      summary: "Pending approval before resize resume.",
      steps: [],
      block_category: "none",
      reversible_entry_ids: [],
      created_at: "2026-12-30T10:00:00Z",
      approval_id: "apr_resume",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
    },
  ];
  await ctx.signIn();
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("draft kept across resize");
  await page.getByText("Pending approval before resize resume.", { exact: true }).waitFor();
  await page.setViewportSize({ width: 320, height: 720 });
  const summary = await page.getByText("Pending approval before resize resume.", { exact: true }).count();
  const approvalId = await page.getByText("apr_resume").count();
  const approve = await page.getByRole("button", { name: "Approve plan", exact: true }).count();
  const draft = await command.inputValue();
  const confirms = state.confirms || [];
  const observed = { summary, approvalId, approve, draft, confirms, viewport: "320x720" };
  if (summary !== 1 || approvalId === 0 || approve !== 1 || draft !== "draft kept across resize" || confirms.length !== 0) {
    return {
      result: "FAILED",
      expected: "Same approval target displayed, no duplicated submit",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "Same approval target displayed, no duplicated submit",
    observed,
    note: "Stand-in approval fixture on the Edge dev client after a 320px resize. Not a native layout result.",
  };
}
