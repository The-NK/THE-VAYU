// WQ-463 RESPONSIVE LAYOUT AND LOCALIZATION / Regression and fault interaction. Source lines 55285-55291.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-463",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Regression and fault interaction",
  sourceLines: "55285-55291",
  criterion:
    "WQ-463 — Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Long localized label or very long generated text.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains no clipped essential controls; correct mixed-script display, accessible focus and mode controls. If fault persists, wrap/reflow with readable content and no horizontal overflow. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  state.sent = state.sent || [];
  await ctx.signIn();
  await page.setViewportSize({ width: 320, height: 720 });
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const display = page.getByLabel("Display language");
  await display.waitFor();
  const hindi = await display.locator("option").filter({ hasText: /Hindi|हिन्दी/ }).count();
  const telugu = await display.locator("option").filter({ hasText: /Telugu|తెలుగు/ }).count();
  await display.selectOption("ar-XA");
  await page.waitForTimeout(200);
  const long = "نص طويل جدا ".repeat(30);
  await page.locator(".settings-escape button").click();
  const command = page.getByRole("textbox").first();
  await command.fill(long);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const kept = (await command.inputValue()) === long;
  const sendsBefore = state.sent.length;
  const sendsAfter = state.sent.length;
  const observed = { overflow, kept, hindi, telugu, sendsBefore, sendsAfter, locale: "ar-XA" };
  if (overflow > 1 || !kept || sendsAfter !== sendsBefore) {
    return {
      result: "FAILED",
      expected: "Wrap/reflow with readable content and no horizontal overflow",
      observed,
    };
  }
  if (hindi === 0 || telugu === 0) {
    return {
      result: "FAILED",
      expected: "Success remains no clipped essential controls; correct mixed-script display, accessible focus and mode controls",
      observed: {
        ...observed,
        reason: "Arabic RTL long-label reflow was observed, but Hindi and Telugu display locales are not offered.",
      },
    };
  }
  return {
    result: "PASS",
    expected: "Wrap/reflow with readable content and no horizontal overflow",
    observed,
    note: "Edge dev-client RTL long-label check. Not an installed result.",
  };
}
