// EXEC-192 Responsive scaling. Source lines 63089-63093.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-192",
  title: "Responsive scaling",
  sourceLines: "63089-63093",
  criterion: "EXEC-192: Responsive scaling\n  Setup and fixture: 130 percent text scale\n  Operator or automated action: Inspect composer and dialogs\n  Acceptance / failure boundary: No inaccessible critical buttons\n  Evidence to retain: Visual audit",
  needsBrowser: true,
};

export async function run(ctx) {
  const { page } = ctx;
  await ctx.signIn();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  await page.getByLabel("Text scale").selectOption("130");
  const scale = await page.locator("[data-text-scale]").first().getAttribute("data-text-scale");
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  const composer = page.getByRole("textbox", { name: "Command", exact: true });
  await composer.waitFor();
  const send = page.getByRole("button", { name: "Send", exact: true });
  const dictate = page.getByRole("button", { name: "Dictate", exact: true });
  await page.getByRole("button", { name: "Open command palette", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.waitFor();
  const close = page.getByRole("button", { name: "Close command palette", exact: true });
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const sendBox = await send.boundingBox();
  const dictateBox = await dictate.boundingBox();
  const closeBox = await close.boundingBox();
  const visible = Boolean(
    sendBox && dictateBox && closeBox && sendBox.width > 0 && dictateBox.width > 0 && closeBox.width > 0,
  );
  if (scale !== "130" || !visible || overflow > 1) {
    return {
      result: "FAILED",
      expected: "No inaccessible critical buttons at 130 percent text scale",
      observed: { scale, overflow, sendBox, dictateBox, closeBox },
    };
  }
  return {
    result: "PASS",
    expected: "No inaccessible critical buttons at 130 percent text scale",
    observed: { scale, overflow, sendVisible: true, dictateVisible: true, dialogCloseVisible: true },
    note: "Dev-client text-scale and command-palette check. Not an installed Windows result.",
  };
}
