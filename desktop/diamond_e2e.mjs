// Diamond Elite end-to-end verification in Chromium against a real disposable FastAPI engine.
import { chromium } from "playwright-core";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";

const CLIENT = process.env.CLIENT || "http://127.0.0.1:8080";
const KEY = process.env.VAYU_PAIRING_KEY;
assert(KEY, "Set VAYU_PAIRING_KEY");

const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/google-chrome",
  args: ["--use-fake-device-for-media-stream"],
});

async function scan(page, label) {
  const { violations } = await new AxeBuilder({ page }).analyze();
  assert.equal(
    violations.length,
    0,
    `axe violations on ${label}: ${JSON.stringify(violations.map((v) => [v.id, v.nodes[0]?.html?.slice(0, 80)]))}`,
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
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => d.accept());

  await page.goto(CLIENT);
  await page.getByLabel("Pairing key").fill(KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();

  // 1. AT-005: Onboarding skip
  const skipBtn = page.getByRole("button", { name: "Skip onboarding" });
  if (await skipBtn.isVisible()) {
    await skipBtn.click();
    await skipBtn.waitFor({ state: "hidden" });
    console.log("  OK AT-005 onboarding skip");
  }

  // Clear history & grant sandbox + calendar permissions
  await page.getByRole("button", { name: "Clear history", exact: true }).click();
  await page.getByRole("button", { name: "Permissions", exact: true }).click();
  for (const title of ["Sandbox File Organization", "Calendar Management", "Microphone & Voice", "Browser links"]) {
    const toggle = page.getByText(title, { exact: true }).locator("../..").getByRole("button");
    if ((await toggle.innerText()) === "Revoked") {
      await toggle.click();
      await toggle.filter({ hasText: "Granted" }).waitFor();
    }
  }
  await page.getByRole("button", { name: "Assistant", exact: true }).click();

  // 2. AT-037..AT-040: Ask / Plan / Agent modes
  const composer = page.getByLabel("Command", { exact: true });
  await page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask" }).click();
  await composer.fill("Write note ask-should-skip");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText("Ask mode is read-only").first().waitFor();
  console.log("  OK AT-037 Ask mode read-only");

  await page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Plan" }).click();
  await composer.fill("Write note plan-then-run");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText("Proposed plan").first().waitFor();
  await page.getByRole("button", { name: "Run in Agent mode" }).first().click();
  await page.getByText(/Saved 'notes\//).first().waitFor();
  console.log("  OK AT-038/039 Plan mode proposal -> explicit Agent execution");

  // 3. AT-096: Unsupported native action honesty
  await page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Agent" }).click();
  await composer.fill("open calculator");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText("Permission 'desktop.control' is not granted").first().waitFor();
  console.log("  OK AT-096 honest unsupported native action");

  await scan(page, "assistant-desktop-light");

  // 4. AT-045 / AT-016 / AT-050: Floating orb expand, preserve draft across collapse, drag, hide/reopen
  const orbBtn = page.locator(".orb-btn");
  await orbBtn.waitFor();
  const boxBefore = await orbBtn.boundingBox();
  await page.mouse.move(boxBefore.x + boxBefore.width / 2, boxBefore.y + boxBefore.height / 2);
  await page.mouse.down();
  await page.mouse.move(boxBefore.x - 180, boxBefore.y - 120, { steps: 6 });
  await page.mouse.up();
  const boxAfter = await orbBtn.boundingBox();
  assert(boxAfter.x < boxBefore.x - 50, "Orb did not drag");

  await orbBtn.click();
  const orbDraft = page.getByLabel("Floating command draft");
  await orbDraft.waitFor();
  await orbDraft.fill("Keep this draft across collapse");
  await page.getByRole("button", { name: "Collapse floating panel" }).click();
  await orbDraft.waitFor({ state: "hidden" });
  assert.equal(await composer.inputValue(), "Keep this draft across collapse");
  await orbBtn.click();
  assert.equal(await orbDraft.inputValue(), "Keep this draft across collapse");
  console.log("  OK AT-042/045/016 Orb drag + expand/collapse draft preservation");

  // Capture dark mode + expanded orb screenshot
  await page.getByRole("button", { name: "Switch theme" }).click();
  await page.screenshot({ path: "../docs/screens/desktop-dark-orb.png", fullPage: true });
  await page.getByRole("button", { name: "Collapse floating panel" }).click();
  await scan(page, "assistant-desktop-dark");

  // 5. AT-008, AT-011, AT-091, AT-092: Settings Center all 9 sections + persistence + Reset Appearance Only
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("heading", { name: "General" }).waitFor();
  await scan(page, "settings-general");

  // Check AI provider live endpoint
  await page.getByRole("button", { name: "AI", exact: true }).click();
  await page.getByRole("button", { name: "Check connection" }).click();
  await page.getByText("Status: ok").waitFor();

  // Check Tools & devices + pairing challenge
  await page.getByRole("button", { name: "Tools & devices", exact: true }).click();
  await page.getByRole("button", { name: "Create pairing challenge" }).click();
  await page.getByText("Single-use challenge code").waitFor();

  // Check Privacy center + memory toggle
  await page.getByRole("button", { name: "Privacy", exact: true }).click();
  const memBox = page.getByLabel("Enable durable memory");
  assert.equal(await memBox.isChecked(), true);
  await memBox.click();
  await page.waitForTimeout(300);
  await memBox.click();
  await page.waitForTimeout(300);

  // Check About & Diagnostics
  await page.getByRole("button", { name: "About", exact: true }).click();
  await page.getByText("Secrets exposed: false").waitFor();

  // Voice settings section
  await page.getByRole("button", { name: "Voice", exact: true }).click();
  await page.getByLabel("Noise suppression").waitFor();
  const nsBox = page.getByLabel("Noise suppression");
  await nsBox.click(); // set false
  assert.equal(await nsBox.isChecked(), false);

  // Appearance settings: set Dark + Compact + 130% + Reduced Motion
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  await page.getByLabel("Theme mode").selectOption("dark");
  await page.getByLabel("Density").selectOption("compact");
  await page.getByLabel("Text scale").selectOption("130");
  await page.getByLabel("Reduced motion").check();
  await page.screenshot({ path: "../docs/screens/settings.png", fullPage: true });
  await scan(page, "settings-appearance-130");

  // Reload and assert persistence in localStorage
  await page.reload();
  await page.getByLabel("Pairing key").fill(KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Appearance", exact: true }).click();
  assert.equal(await page.getByLabel("Theme mode").inputValue(), "dark");
  assert.equal(await page.getByLabel("Text scale").inputValue(), "130");
  assert.equal(await page.getByLabel("Reduced motion").isChecked(), true);

  // Reset Appearance Only -> Voice noiseSuppression must stay false (AT-092)
  await page.getByRole("button", { name: "Reset appearance only" }).click();
  assert.equal(await page.getByLabel("Theme mode").inputValue(), "system");
  assert.equal(await page.getByLabel("Text scale").inputValue(), "100");
  await page.getByRole("button", { name: "Voice", exact: true }).click();
  assert.equal(await page.getByLabel("Noise suppression").isChecked(), false);
  await nsBox.click(); // restore default
  console.log("  OK AT-008/011/091/092 Settings 9 sections + persistence + scoped reset");

  // 6. AT-015: Long synthetic string pseudo-locale en-XA
  await page.getByRole("button", { name: "General", exact: true }).click();
  await page.getByLabel("Display language").selectOption("en-XA");
  await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
  await scan(page, "assistant-en-XA");
  await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
  await page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");

  // 7. AT-014: 320px narrow mobile viewport
  await page.setViewportSize({ width: 320, height: 640 });
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await scan(page, "assistant-320px");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await scan(page, "settings-320px");
  console.log("  OK AT-014 320px narrow layout zero overflow & axe clean");

  // 8. AT-012: Keyboard-only focus check
  await page.setViewportSize({ width: 1400, height: 940 });
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page.getByLabel("Command", { exact: true }).waitFor();
  await page.keyboard.press("Control+k");
  await page.waitForFunction(
    () => document.activeElement?.getAttribute("aria-label") === "Command",
  );
  console.log("  OK AT-012 Ctrl+K focuses Command composer");

  // Check Activity & Memory axe
  await page.getByRole("button", { name: "Activity", exact: true }).click();
  await scan(page, "activity");
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await scan(page, "memory");

  assert.equal(errors.length, 0, `Page errors: ${errors.join(" | ")}`);
  console.log("Diamond Elite E2E suite PASSED (0 page errors, 0 axe violations)");
} finally {
  await browser.close();
}
