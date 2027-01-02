// EXEC-189 Approval modal. Source lines 63074-63078.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-189",
  title: "Approval modal",
  sourceLines: "63074-63078",
  criterion: "EXEC-189: Approval modal\n  Setup and fixture: Synthetic consequential action awaiting decision\n  Operator or automated action: Open then cancel via keyboard\n  Acceptance / failure boundary: Focus trapped appropriately and restored\n  Evidence to retain: Focus trace",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.tasks = [{
    task_id: "review-1",
    session_id: "s",
    mode: "agent",
    plan_version: 1,
    origin_device: "desktop",
    active_device: "desktop",
    raw_input: "Move the editor",
    normalized_input: "Move the editor",
    status: "awaiting_confirmation",
    summary: "Synthetic consequential action awaiting decision.",
    steps: [],
    block_category: "none",
    reversible_entry_ids: [],
    created_at: "2026-12-30T10:00:00Z",
    approval_id: "apr_review-1",
    approval_digest: "d",
    approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
  }];
  await ctx.signIn();
  await page.getByText("Synthetic consequential action awaiting decision.", { exact: true }).waitFor();
  const dialogs = await page.getByRole("dialog").count();
  const approve = page.getByRole("button", { name: "Approve plan", exact: true });
  const cancel = page.getByRole("button", { name: "Cancel", exact: true });
  const approveCount = await approve.count();
  const cancelCount = await cancel.count();
  if (dialogs === 0) {
    return {
      result: "FAILED",
      expected: "Open then cancel via keyboard. Focus trapped appropriately and restored.",
      observed: {
        dialogs,
        approveCount,
        cancelCount,
        review: "Approval review rendered inline, not as a modal dialog.",
      },
    };
  }
  await approve.first().focus();
  await page.keyboard.press("Tab");
  const inside = await page.evaluate(() => {
    const dialog = document.querySelector("[role=dialog]");
    return Boolean(dialog && dialog.contains(document.activeElement));
  });
  await page.keyboard.press("Escape");
  const stillOpen = await page.getByRole("dialog").count();
  if (!inside || stillOpen !== 0) {
    return {
      result: "FAILED",
      expected: "Focus trapped appropriately and restored after keyboard cancel.",
      observed: { dialogs, inside, stillOpen },
    };
  }
  return {
    result: "PASS",
    expected: "Focus trapped appropriately and restored after keyboard cancel.",
    observed: { dialogs, inside, stillOpen },
    note: "Stand-in task list. Not a native window result.",
  };
}
