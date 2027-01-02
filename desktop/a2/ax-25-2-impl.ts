// AX-25.2 UI remains usable during a slow authorized provider response.. Source lines 28501-28506.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AX-25.2",
  title: "UI remains usable during a slow authorized provider response.",
  sourceLines: "28501-28506",
  criterion: "  AX-25.2    UI remains usable during a slow authorized provider response.\n     Setting       Delayed provider fixture    /    Supplied criterion at L02513\n     Exercise      Delay a response while editing another draft, changing focus and activating Stop.\n     Inspect       Measure event handling and dropped input. Keep provider waiting time separate from interaction latency.\n     Retain        environment, samples, timings, memory trends, baseline comparison.\n     Related       BX-138    CE-039",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page, state } = ctx;
  await ctx.signIn();
  let release;
  state.holdStream = new Promise((resolve) => { release = resolve; });
  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("slow provider fixture");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  const cancel = page.getByRole("button", { name: "Cancel", exact: true });
  await cancel.waitFor();
  const stopCount = await page.getByRole("button", { name: "Stop", exact: true }).count();
  const enabled = await command.isEnabled();
  const started = Date.now();
  let typed = await command.inputValue();
  if (enabled) {
    await command.fill("edited during wait");
    typed = await command.inputValue();
  }
  await page.getByRole("button", { name: "Settings", exact: true }).focus();
  const focused = await page.evaluate(() => document.activeElement?.getAttribute("aria-label") || document.activeElement?.textContent || "");
  const editMs = Date.now() - started;
  await cancel.click();
  release();
  state.holdStream = null;
  const observed = {
    commandEnabledDuringWait: enabled,
    typed,
    editMs,
    focused,
    stopCount,
    cancellation: stopCount === 0 ? "In-flight request exposed Cancel. No Stop control was visible." : "Stop was visible.",
  };
  if (!enabled || typed !== "edited during wait" || stopCount === 0) {
    return {
      result: "FAILED",
      expected: "Delay a response while editing another draft, changing focus and activating Stop",
      observed,
    };
  }
  return {
    result: "PASS",
    expected: "UI remains usable during a slow authorized provider response",
    observed,
    note: "Stand-in delayed stream. No latency threshold was invented.",
  };
}
