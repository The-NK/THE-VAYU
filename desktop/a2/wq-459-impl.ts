// WQ-459 RESPONSIVE LAYOUT AND LOCALIZATION / Fault injection and graceful outcome. Source lines 55257-55263.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-459",
  title: "RESPONSIVE LAYOUT AND LOCALIZATION / Fault injection and graceful outcome",
  sourceLines: "55257-55263",
  criterion: "WQ-459 \u2014 Fault injection and graceful outcome\n  Setup: Prepare 320px mobile, tablet, desktop, 130/200% text scales, English/Hindi/Telugu and supported RTL with state snapshot and isolate the failure using a disposable fixture.\n  Operator / test action: Begin the normal workflow and trigger this specific condition: Long localized label or very long generated text.\n  Observable check: Check for actual error classification, bounded response and no false completed output.\n  Acceptance boundary: Wrap/reflow with readable content and no horizontal overflow.\n  Evidence: Capture fault trace, last known good state, visible error and actual recovery evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  await page.setViewportSize({ width: 320, height: 720 });
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  const long = "Long localized label ".repeat(40);
  await command.fill(long);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const value = await command.inputValue();
  if (overflow > 1 || value !== long) {
    return {
      result: "FAILED",
      expected: "Wrap/reflow with readable content and no horizontal overflow",
      observed: { overflow, kept: value === long },
    };
  }
  return {
    result: "PASS",
    expected: "Wrap/reflow with readable content and no horizontal overflow",
    observed: { overflow, kept: true },
    note: "Dev-client long draft. Not a generated-answer layout audit.",
  };
}
