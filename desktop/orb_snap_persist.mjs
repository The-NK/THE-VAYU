// Snap the in-page orb, change another setting, reload, and confirm the edge and position survive.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";

const CLIENT = process.env.CLIENT || "http://127.0.0.1:8080";
const KEY = process.env.VAYU_PAIRING_KEY;
assert(KEY, "Set VAYU_PAIRING_KEY");

const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/google-chrome",
  args: ["--use-fake-device-for-media-stream"],
});

async function stored(page) {
  return page.evaluate(() => {
    const settings = JSON.parse(localStorage.getItem("vayu.settings.v1") || "null");
    const orb = document.querySelector(".orb-root")?.getBoundingClientRect();
    return {
      edge: settings?.orbSnapEdge ?? null,
      pos: settings?.orbPosition ?? null,
      theme: settings?.theme ?? null,
      orbX: orb?.x ?? null,
    };
  });
}

async function pair(page) {
  await page.getByLabel("Pairing key").fill(KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();
  const skipBtn = page.getByRole("button", { name: "Skip onboarding" });
  if (await skipBtn.isVisible()) {
    await skipBtn.click();
    await skipBtn.waitFor({ state: "hidden" });
  }
}

try {
  const context = await browser.newContext({
    viewport: { width: 1400, height: 940 },
  });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  page.on("dialog", (dialog) => dialog.accept());

  await page.goto(CLIENT);
  await pair(page);

  const orbBtn = page.locator(".orb-btn");
  await orbBtn.waitFor();
  const box = await orbBtn.boundingBox();
  assert(box, "Orb was not visible");
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(40, box.y + box.height / 2, { steps: 8 });
  await page.mouse.up();

  const afterSnap = await stored(page);
  assert.equal(afterSnap.edge, "left", "Drag snap did not store the left edge");
  assert.equal(afterSnap.pos?.x, 16, "Drag snap did not store the left position");

  await page.getByRole("button", { name: "Switch theme" }).click();
  const afterTheme = await stored(page);
  assert.notEqual(afterTheme.theme, afterSnap.theme, "Theme did not change");
  assert.equal(afterTheme.edge, "left", "Theme save restored the previous snap edge");
  assert.equal(afterTheme.pos?.x, 16, "Theme save moved the snapped orb");

  await page.reload();
  await pair(page);
  const afterReload = await stored(page);
  assert.equal(afterReload.edge, "left", "Reload lost the snapped edge");
  assert.equal(afterReload.pos?.x, 16, "Reload lost the snapped position");
  assert.ok(afterReload.orbX !== null && afterReload.orbX <= 20, "Reloaded orb was not on the left edge");

  await page.getByLabel("Disconnect").click();
  console.log("Orb snap persistence PASSED");
} finally {
  await browser.close();
}
