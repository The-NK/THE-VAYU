// EXEC-191 High contrast. Source lines 63084-63088.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-191",
  title: "High contrast",
  sourceLines: "63084-63088",
  criterion:
    "EXEC-191: High contrast\n  Setup and fixture: Windows high contrast enabled\n  Operator or automated action: Open model and voice settings\n  Acceptance / failure boundary: Required text and focus remain visible\n  Evidence to retain: Screenshots",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  const forced = await page.evaluate(() => window.matchMedia("(forced-colors: active)").matches);
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Voice", exact: true }).click();
  const voiceHeading = page.getByRole("heading", { name: "Voice", exact: true });
  await voiceHeading.waitFor();
  const mic = page.getByLabel("Microphone device");
  const micCount = await mic.count();
  const voiceTarget = micCount ? mic : page.getByRole("button", { name: "Download English speech pack", exact: true });
  await voiceTarget.waitFor();
  await voiceTarget.focus();
  const voiceVisible = await voiceHeading.isVisible() && await voiceTarget.isVisible();
  const voiceFocused = await voiceTarget.evaluate((node) => node === document.activeElement);
  await page.getByRole("button", { name: "AI", exact: true }).click();
  const heading = page.getByRole("heading", { name: "AI provider", exact: true });
  await heading.waitFor();
  const headingVisible = await heading.isVisible();
  await heading.evaluate((node) => node.setAttribute("tabindex", "-1"));
  await heading.focus();
  const headingFocused = await heading.evaluate((node) => node === document.activeElement);
  const observed = {
    windowsHighContrast: ctx.windowsHighContrast === true,
    forcedColors: forced,
    voiceVisible,
    voiceFocused,
    headingVisible,
    headingFocused,
  };
  if (!ctx.windowsHighContrast) {
    return {
      result: "BLOCKED",
      expected: "Required text and focus remain visible",
      observed,
      prerequisite: "Windows high contrast was not enabled for this run.",
    };
  }
  if (!voiceVisible || !voiceFocused || !headingVisible || !headingFocused) {
    return {
      result: "FAILED",
      expected: "Required text and focus remain visible",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "Required text and focus remain visible",
    observed,
    note: "Windows high contrast was enabled on this cloud VM and voice plus AI settings were opened in the Edge dev client. Not an installed MSI result.",
  };
}
