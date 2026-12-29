// Run against a disposable development engine. Changes its grants and test data.
import { chromium } from "playwright-core";
import AxeBuilder from "@axe-core/playwright";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
  args: [
    "--use-fake-device-for-media-stream",
    "--use-fake-ui-for-media-stream",
    ...(process.env.SAMPLE
      ? ["--use-file-for-fake-audio-capture=" + process.env.SAMPLE]
      : []),
  ],
});
const context = await browser.newContext({
  viewport: { width: 1400, height: 940 },
  reducedMotion: "reduce",
});
const page = await context.newPage();
page.setDefaultTimeout(15000);
page.on("pageerror", (e) => console.error(e));
page.on("dialog", (d) => d.accept());
const click = (name) =>
  page.getByRole("button", { name, exact: true }).first().click();
const show = (text) => page.getByText(text, { exact: false }).first().waitFor();
const shot = (name) =>
  page.screenshot({ path: "../docs/screens/" + name + ".png", fullPage: true });
async function scan() {
  const { violations } = await new AxeBuilder({ page }).analyze();
  assert.equal(violations.length, 0, "axe violations");
  console.log(
    "axe",
    violations.map((v) => [v.id, v.nodes[0].html.slice(0, 90)]),
  );
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
}
try {
  await page.goto(process.env.CLIENT || "http://127.0.0.1:1420/");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_PAIRING_KEY);
  await click("Connect");
  await show("Conversation");
  await click("Clear history");
  await click("Permissions");
  for (const title of [
    "Sandbox File Organization",
    "Calendar Management",
    "Microphone & Voice",
    "Browser links",
  ]) {
    const toggle = page
      .getByText(title, { exact: true })
      .locator("../..")
      .getByRole("button");
    if ((await toggle.innerText()) === "Revoked") {
      await toggle.click();
      await toggle
        .getByText("Granted")
        .or(toggle.filter({ hasText: "Granted" }))
        .first()
        .waitFor();
    }
  }
  await click("Assistant");
  const input = page.getByLabel("Command", { exact: true });
  async function submit(text) {
    await input.fill(text);
    await click("Send");
    await page.waitForFunction(
      () => document.querySelector('[aria-label="Command"]').value === "",
    );
  }
  await submit("Write note Check the garden after lunch");
  await show("Saved");
  await submit("Schedule Design review at 14:00");
  if (!process.env.SAMPLE) await shot("desktop");
  await scan();
  await click("Switch theme");
  await page.setViewportSize({ width: 390, height: 844 });
  if (!process.env.SAMPLE) await shot("mobile");
  await scan();
  await submit("Remind me in 1 second to stretch");
  await show("Due now");
  await click("Dismiss");
  await input.fill("Search for urban gardens");
  await click("Send");
  await show("duckduckgo");
  await click("Cancel");
  await submit("Open Coinbase");
  await show("blocked");
  await click("Memory");
  await page.getByLabel("Preference name").fill("language");
  await page.getByLabel("Preference value").fill("English");
  await click("Save");
  await show("language · English");
  await click("Delete");
  await page.getByText("language · English").waitFor({ state: "hidden" });
  await click("Assistant");
  if (process.env.SAMPLE) await click("Dictate");
  if (process.env.SAMPLE) {
    await page.locator("canvas").waitFor({ timeout: 90000 });
    await page.waitForFunction(
      () => document.querySelector('[aria-label="Command"]').value.length > 0,
      null,
      { timeout: 20000 },
    );
    await page.locator("canvas").waitFor({ state: "hidden", timeout: 35000 });
    console.log(
      await page
        .locator("small")
        .allInnerTexts()
        .then((a) => a.slice(0, 3)),
    );
    console.log("Fixture recognition", await input.inputValue());
  }
  await page.keyboard.press("Escape");
  await context.setOffline(true);
  await input.fill("List events");
  await click("Send");
  await show("unreachable");
  assert.equal(await input.inputValue(), "List events");
  await context.setOffline(false);
  await click("Refresh");
  await click("Send");
  await show("Design review —");
  console.log("Browser smoke passed");
} catch (e) {
  throw e;
} finally {
  await browser.close();
}
