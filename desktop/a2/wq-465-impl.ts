// WQ-465 REDUCED MOTION AND VISUAL PREFERENCES / Nominal real workflow. Source lines 55309-55315.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-465",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Nominal real workflow",
  sourceLines: "55309-55315",
  criterion: "WQ-465 \u2014 Nominal real workflow\n  Setup: Initialize OS reduced-motion and app preference combinations, dark/light and high contrast. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Toggle preferences during orb and task-state changes.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: No excessive motion; all state still apparent by label/icon.\n  Evidence: Record before/after observations and visual comparison, settings state and accessibility contrast.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  await ctx.signIn();
  const flag = await page.locator("[data-reduced-motion]").first().getAttribute("data-reduced-motion");
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  const visible = await command.isVisible();
  const label = await page.getByRole("button", { name: "Dictate", exact: true }).count();
  if (flag !== "true" || !visible || label === 0) {
    return {
      result: "FAILED",
      expected: "No excessive motion; all state still apparent by label/icon",
      observed: { flag, visible, dictate: label },
    };
  }
  return {
    result: "BLOCKED",
    expected: "No excessive motion; all state still apparent by label/icon",
    observed: { flag, visible, dictate: label },
    prerequisite: "OS high-contrast and dark/light combinations were not fully exercised. Reduced-motion emulation is a client observation only.",
  };
}
