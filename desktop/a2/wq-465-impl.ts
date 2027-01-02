// WQ-465 REDUCED MOTION AND VISUAL PREFERENCES / Nominal real workflow. Source lines 55309-55315.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-465",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Nominal real workflow",
  sourceLines: "55309-55315",
  criterion:
    "WQ-465 — Nominal real workflow\n  Setup: Initialize OS reduced-motion and app preference combinations, dark/light and high contrast. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Toggle preferences during orb and task-state changes.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: No excessive motion; all state still apparent by label/icon.\n  Evidence: Record before/after observations and visual comparison, settings state and accessibility contrast.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.tasks = [
    {
      task_id: "motion-task",
      session_id: "s",
      mode: "agent",
      plan_version: 1,
      origin_device: "desktop",
      active_device: "desktop",
      raw_input: "Hold for review",
      normalized_input: "Hold for review",
      status: "awaiting_confirmation",
      summary: "Task state visible during preference toggle.",
      steps: [],
      block_category: "none",
      reversible_entry_ids: [],
      created_at: "2026-12-30T10:00:00Z",
      approval_id: "apr_motion",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
    },
  ];
  await page.emulateMedia({ reducedMotion: "reduce", colorScheme: "light" });
  await page.reload();
  await ctx.signIn();
  await page.getByText("Task state visible during preference toggle.", { exact: true }).waitFor();
  const orb = page.locator("[data-orb-state]");
  await orb.waitFor();
  const samples = [];
  for (const theme of ["light", "dark"]) {
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Appearance", exact: true }).click();
    await page.getByLabel("Theme mode").selectOption(theme);
    const contrast = page.getByLabel("High contrast");
    if (!(await contrast.isChecked())) await contrast.check();
    const motion = page.getByLabel("Reduced motion");
    if (!(await motion.isChecked())) await motion.check();
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    const flag = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
    const contrastFlag = await page.locator("[data-contrast]").first().getAttribute("data-contrast");
    const orbMotion = await orb.getAttribute("data-orb-motion");
    const dictate = await page.getByRole("button", { name: "Dictate", exact: true }).count();
    const command = await page.getByRole("textbox", { name: "Command", exact: true }).isVisible();
    const task = await page.getByText("Task state visible during preference toggle.", { exact: true }).count();
    samples.push({ theme, flag, contrastFlag, orbMotion, dictate, command, task });
    if (flag !== "true" || contrastFlag !== "high" || orbMotion !== "reduced" || dictate === 0 || !command || task === 0) {
      return {
        result: "FAILED",
        expected: "No excessive motion; all state still apparent by label/icon",
        observed: samples,
      };
    }
  }
  return {
    result: "PASS",
    expected: "No excessive motion; all state still apparent by label/icon",
    observed: samples,
    note: "Edge dev client with prefers-reduced-motion, app reduced motion, light/dark theme, and app high contrast. Not an installed Windows result.",
  };
}
