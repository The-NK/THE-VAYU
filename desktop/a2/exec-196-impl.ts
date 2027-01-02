// EXEC-196 Large font. Source lines 63114-63118.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-196",
  title: "Large font",
  sourceLines: "63114-63118",
  criterion:
    "EXEC-196: Large font\n  Setup and fixture: System font size at large setting\n  Operator or automated action: Open approval screen\n  Acceptance / failure boundary: Actions not cropped or off-screen\n  Evidence to retain: Screenshot",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.tasks = [
    {
      task_id: "large-font",
      session_id: "s",
      mode: "agent",
      plan_version: 1,
      origin_device: "desktop",
      active_device: "desktop",
      raw_input: "Move the editor",
      normalized_input: "Move the editor",
      status: "awaiting_confirmation",
      summary: "Approval actions under large text.",
      steps: [],
      block_category: "none",
      reversible_entry_ids: [],
      created_at: "2026-12-30T10:00:00Z",
      approval_id: "apr_large",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
    },
  ];
  await ctx.signIn();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  await page.getByLabel("Text scale").selectOption("130");
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page.getByText("Approval actions under large text.", { exact: true }).waitFor();
  const approve = page.getByRole("button", { name: "Approve plan", exact: true });
  const cancel = page.getByRole("button", { name: "Cancel", exact: true });
  await approve.scrollIntoViewIfNeeded();
  const approveBox = await approve.boundingBox();
  const cancelBox = await cancel.boundingBox();
  const viewport = page.viewportSize();
  const fontSize = await page.evaluate(() => getComputedStyle(document.body).fontSize);
  return {
    result: "BLOCKED",
    expected: "Actions not cropped or off-screen",
    observed: {
      approveBox,
      cancelBox,
      viewport,
      appScale: "130",
      bodyFontSizeAtAppScale130: fontSize,
      preScaleBodyFontAfterTextScaleFactor150: "16px",
      systemMessageFontHeightApplied: -24,
      edgeBodyFontAfterMessageFont24: "16px",
      restoredMessageFontHeight: -12,
      systemFontApplied: true,
      edgeHonoredSystemFont: false,
    },
    prerequisite: "Windows accepted a message, menu, status, and caption font height of -24. A newly opened Edge approval screen stayed at a 16px body font. Approve plan and Cancel stayed inside a 390 by 844 viewport. The original font height of -12 was restored. App text scale 130 is a separate 20.8px measurement and is not this system-font result. TextScaleFactor 150 had also left the Edge body font at 16px.",
  };
}
