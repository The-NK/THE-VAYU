// WQ-461 RESPONSIVE LAYOUT AND LOCALIZATION / Stop, cancellation and safe pause. Source lines 55271-55277.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-461",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Stop, cancellation and safe pause",
  sourceLines: "55271-55277",
  criterion:
    "Resize during pending approval, then use the cancellation control. No pending unauthorized action executes after stop.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.calls = [];
  state.tasks = [
    {
      task_id: "review-resize",
      session_id: "s",
      mode: "agent",
      plan_version: 1,
      origin_device: "desktop",
      active_device: "desktop",
      raw_input: "Move the editor",
      normalized_input: "Move the editor",
      status: "awaiting_confirmation",
      summary: "Pending approval before resize.",
      steps: [],
      block_category: "none",
      reversible_entry_ids: [],
      created_at: "2026-12-30T10:00:00Z",
      approval_id: "apr_review-resize",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
    },
  ];
  await ctx.signIn();
  await page.getByText("Pending approval before resize.", { exact: true }).waitFor();
  await page.setViewportSize({ width: 320, height: 720 });
  const stillPending = await page.getByText("Pending approval before resize.", { exact: true }).count();
  const cancel = page.getByRole("button", { name: "Cancel", exact: true });
  await cancel.waitFor();
  await cancel.click();
  await page.waitForTimeout(300);
  const calls = state.calls || [];
  const confirms = state.confirms || [];
  const executed = calls.some((call) => String(call).includes("/execute")) || confirms.some((row) => row.approved === true);
  const declined = confirms.some((row) => row.approved === false);
  if (stillPending === 0 || executed || !declined) {
    return {
      result: "FAILED",
      expected: "No pending unauthorized action executes after stop",
      observed: { stillPending, executed, declined, confirms, calls },
    };
  }
  return {
    result: "PASS",
    expected: "No pending unauthorized action executes after stop",
    observed: { stillPending, declined, executed, viewport: "320x720" },
    note: "Stand-in approval fixture on the dev client. Decline posts confirm with approved false. Not a native layout result.",
  };
}
