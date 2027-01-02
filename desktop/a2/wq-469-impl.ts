// WQ-469 REDUCED MOTION AND VISUAL PREFERENCES / Stop, cancellation and safe pause. Source lines 55337-55343.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-469",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Stop, cancellation and safe pause",
  sourceLines: "55337-55343",
  criterion:
    "WQ-469 — Stop, cancellation and safe pause\n  Setup: Open the workflow (Reduced motion and visual preferences) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Restart after preferences set. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.confirms = [];
  state.tasks = [
    {
      task_id: "motion-stop",
      session_id: "s",
      mode: "agent",
      plan_version: 1,
      origin_device: "desktop",
      active_device: "desktop",
      raw_input: "Move the editor",
      normalized_input: "Move the editor",
      status: "awaiting_confirmation",
      summary: "Pending approval after preference restart.",
      steps: [],
      block_category: "none",
      reversible_entry_ids: [],
      created_at: "2026-12-30T10:00:00Z",
      approval_id: "apr_motion_stop",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
    },
  ];
  await ctx.signIn();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  await page.getByLabel("Reduced motion").check();
  await page.getByLabel("High contrast").check();
  await page.reload();
  const pairing = page.getByLabel("Pairing key");
  if (await pairing.isVisible()) await ctx.signIn();
  else await page.getByText("Conversation", { exact: true }).waitFor();
  const motion = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  const contrast = await page.locator("[data-contrast]").first().getAttribute("data-contrast");
  await page.getByText("Pending approval after preference restart.", { exact: true }).waitFor();
  await page.getByRole("button", { name: "Cancel", exact: true }).click();
  await page.waitForTimeout(300);
  const confirms = state.confirms || [];
  const executed = confirms.some((row) => row.approved === true);
  const declined = confirms.some((row) => row.approved === false);
  const observed = { motion, contrast, confirms, executed, declined };
  if (motion !== "true" || contrast !== "high" || executed || !declined) {
    return {
      result: "FAILED",
      expected: "No pending unauthorized action executes after stop",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "No pending unauthorized action executes after stop",
    observed,
    note: "Preferences survived reload on the Edge dev client, then approval Cancel posted approved false. Not an installed restart result.",
  };
}
