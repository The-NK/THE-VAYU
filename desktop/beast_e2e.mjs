// Beast-Class Universal end-to-end verification in Chromium against a live FastAPI v0.4.0 engine.
// Covers: AT-165 honest provider banner, AT-215 default home, AT-217 privacy preview toggle,
// AT-218 disabled native palette item, AT-219 Escape focus restore, AT-220 no admin key action in palette,
// AT-222 New topic, AT-225 Copy summary button, AT-226/AT-227 Research evidence drawer + pin/exclude/rev2,
// live docs.python.org HTTPS URL reader, 320px narrow check, axe-core 0 violations, screenshots.
import { chromium } from "playwright-core";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
import path from "node:path";

const CLIENT = process.env.CLIENT || "http://127.0.0.1:8080";
const USER_B_KEY = process.env.USER_B_KEY;
const SCREENS_DIR = path.resolve(process.env.SCREENS_DIR || "../docs/screens");
assert(USER_B_KEY, "Set USER_B_KEY");

const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/google-chrome",
  args: ["--use-fake-device-for-media-stream"],
});

async function scan(page, label) {
  const { violations } = await new AxeBuilder({ page }).analyze();
  assert.equal(
    violations.length,
    0,
    `axe violations on ${label}: ${JSON.stringify(violations.map((v) => [v.id, v.nodes[0]?.html?.slice(0, 100)]))}`,
  );
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth + 1,
  );
  assert.equal(overflow, false, `horizontal overflow on ${label}`);
  console.log(`  OK axe+overflow: ${label}`);
}

try {
  const context = await browser.newContext({
    viewport: { width: 1400, height: 940 },
    permissions: [],
  });
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => d.accept());

  // 1. AT-215: Fresh user_b connects with zero optional setup
  await page.goto(CLIENT);
  await page.getByLabel("Pairing key").fill(USER_B_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();
  const skipBtn = page.getByRole("button", { name: "Skip onboarding" });
  if (await skipBtn.isVisible()) await skipBtn.click();

  await scan(page, "beast-home-desktop");

  // Run a deterministic calculation to produce a task card & test AT-225 Copy + AT-217 Privacy toggle
  const composer = page.getByLabel("Command", { exact: true });
  await composer.fill("calculate 25 * 4 + 17");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText("25 * 4 + 17 = 117").first().waitFor();
  await page.getByRole("button", { name: "Copy summary" }).first().click();
  await page.screenshot({ path: path.join(SCREENS_DIR, "beast-home.png"), fullPage: true });
  console.log("  OK AT-215/AT-225 home calculation and Copy summary button");

  // AT-217: Hide private previews toggle hides task cards cleanly
  await page.getByRole("button", { name: "Hide private previews" }).click();
  await page.getByText("Private previews hidden.").waitFor();
  assert.equal(await page.getByText("25 * 4 + 17 = 117").first().isVisible().catch(() => false), false);
  await page.getByRole("button", { name: "Hide private previews" }).click();
  await page.getByText("25 * 4 + 17 = 117").first().waitFor();
  console.log("  OK AT-217 hide/show private previews");

  // AT-222: New topic resets draft cleanly
  await composer.fill("draft to discard");
  await page.getByRole("button", { name: "New topic" }).click();
  assert.equal(await composer.inputValue(), "");
  console.log("  OK AT-222 New topic resets draft");

  // AT-218, AT-219, AT-220: Command Palette keyboard nav, Escape focus restore, disabled native, no admin key
  await composer.focus();
  await page.keyboard.press("Control+Shift+P");
  await page.getByRole("dialog", { name: "Command palette" }).waitFor();
  await page.screenshot({ path: path.join(SCREENS_DIR, "command-palette.png") });
  await page.getByLabel("Filter commands").fill("api key");
  await page.getByText("No matching commands.").waitFor();
  console.log("  OK AT-220 non-owner palette exposes zero API key actions");

  await page.getByLabel("Filter commands").fill("Open an app");
  const nativeBtn = page.getByRole("option", { name: /Open an app on your PC/i });
  await nativeBtn.getByText("Open Vayu on the PC and turn on PC control.").waitFor();
  assert.equal(await nativeBtn.isDisabled(), true);
  console.log("  OK AT-218 unavailable native command disabled with reason");

  await page.keyboard.press("Escape");
  await page.getByRole("dialog", { name: "Command palette" }).waitFor({ state: "hidden" });
  await page.waitForFunction(
    () => document.activeElement?.getAttribute("aria-label") === "Command",
    { timeout: 3000 },
  );
  console.log("  OK AT-219 Escape closes palette & restores focus");

  // Navigate to Research mode via palette ArrowDown/Enter
  await page.keyboard.press("Control+Shift+P");
  await page.getByLabel("Filter commands").fill("Research mode");
  await page.keyboard.press("Enter");
  await page.getByLabel("Research query").waitFor();

  // AT-165: Honest provider scope banner
  await page.getByText("General web search: not configured").waitFor();
  await page.getByText(/Only Wikipedia encyclopedia search and direct public HTTPS URL retrieval/i).waitFor();
  console.log("  OK AT-165 honest general search disabled banner");

  // Live Wikipedia search + AT-226 Evidence drawer toggle + AT-227 Pin/Exclude & Re-synthesize
  await page.getByLabel("Research preset").selectOption("deep");
  await page.getByLabel("Research query").fill("Python programming language");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByText(/Retrieved evidence \(\d+\)/).waitFor();
  await page.getByText(/Outline:/).waitFor();

  // Pin second source and re-synthesize -> rev 2
  const pinButtons = page.getByRole("button", { name: "Pin" });
  if ((await pinButtons.count()) >= 2) {
    await pinButtons.nth(1).click();
  }
  await page.getByRole("button", { name: "Re-synthesize" }).click();
  await page.getByText("rev 2").waitFor();
  console.log("  OK AT-226/AT-227 Deep preset, outline, Pin & Re-synthesize rev 2");

  // Direct live public HTTPS URL read (docs.python.org)
  await page.getByLabel("Public HTTPS URL").fill("https://docs.python.org/3/");
  await page.getByRole("button", { name: "Read URL" }).click();
  await page.getByLabel("Retrieved URL preview").waitFor();
  await scan(page, "research-workbench-desktop");
  await page.screenshot({ path: path.join(SCREENS_DIR, "research-workbench.png"), fullPage: true });
  console.log("  OK AT-166 direct live HTTPS doc URL preview");

  // Hide/show evidence drawer toggle
  await page.getByRole("button", { name: "Hide evidence drawer" }).click();
  await page.getByRole("button", { name: "Show evidence drawer" }).waitFor();

  // Narrow 320px responsive check
  await page.setViewportSize({ width: 320, height: 700 });
  await page.waitForTimeout(250);
  await scan(page, "beast-research-320px");

  // RTL layout accessibility & overflow check (Phase 6)
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.evaluate(() => document.documentElement.setAttribute("dir", "rtl"));
  await page.waitForTimeout(200);
  await scan(page, "beast-rtl-desktop");
  await page.evaluate(() => document.documentElement.setAttribute("dir", "ltr"));
  console.log("  OK RTL (dir=rtl) axe-core & zero horizontal overflow");

  assert.equal(errors.length, 0, `page errors: ${errors.join(" | ")}`);
  console.log("BEAST E2E OK");
} finally {
  await browser.close();
}
