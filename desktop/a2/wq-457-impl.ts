// WQ-457 RESPONSIVE LAYOUT AND LOCALIZATION / Nominal real workflow. Source lines 55243-55249.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-457",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Nominal real workflow",
  sourceLines: "55243-55249",
  criterion: "WQ-457 \u2014 Nominal real workflow\n  Setup: Initialize 320px mobile, tablet, desktop, 130/200% text scales, English/Hindi/Telugu and supported RTL. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Open chat, settings, provider list and approvals.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: No clipped essential controls; correct mixed-script display, accessible focus and mode controls.\n  Evidence: Record before/after observations and screenshots at actual sizes and focus audit.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  const sizes = [
    { width: 320, height: 720 },
    { width: 768, height: 900 },
    { width: 1280, height: 900 },
  ];
  const observed = [];
  for (const size of sizes) {
    await page.setViewportSize(size);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").waitFor();
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    const command = page.getByRole("textbox", { name: "Command", exact: true });
    await command.waitFor();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    observed.push({ size, overflow, commandVisible: await command.isVisible() });
    if (overflow > 1 || !(await command.isVisible())) {
      return {
        result: "FAILED",
        expected: "No clipped essential controls across mobile, tablet and desktop",
        observed,
      };
    }
  }
  return {
    result: "BLOCKED",
    expected: "No clipped essential controls; correct mixed-script display, accessible focus and mode controls",
    observed,
    prerequisite: "Hindi and Telugu display locales and 200 percent text were not fully exercised. English viewport checks are recorded only.",
  };
}
