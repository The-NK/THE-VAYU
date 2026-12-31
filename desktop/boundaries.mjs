// Use a disposable engine after the smoke test has enabled microphone and file grants.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
  args: ["--use-fake-device-for-media-stream"],
});
try {
  const context = await browser.newContext({ permissions: [] });
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const input = page.getByLabel("Command", { exact: true });
  page.on("dialog", (d) => d.accept());
  await page.goto("http://127.0.0.1:8080");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_PAIRING_KEY);
  await click("Connect");
  await click("Refresh");
  await page.getByLabel("Speech language").selectOption("en-IN");
  await click("Dictate");
  await page.getByRole("alert").filter({ hasText: "denied" }).waitFor();
  assert.equal(await page.locator("canvas").count(), 0);
  await input.fill("Write note weekend walk");
  await click("Send");
  await click("Delete that note");
  await click("Send");
  await page.getByRole("button", { name: "Approve plan", exact: true }).waitFor();
  await page.getByRole("button", { name: "Cancel", exact: true }).and(page.locator(":enabled")).first().click();
  await page
    .getByText("Cancelled. No external actions were taken.")
    .first()
    .waitFor();
  await input.fill("Delete that note");
  await click("Send");
  await click("Approve plan");
  await page
    .getByText(/Moved .* to sandbox trash/)
    .first()
    .waitFor();
  await click("Undo");
  await page
    .locator("article")
    .first()
    .getByText("Undo")
    .waitFor({ state: "detached" });
  await page.getByLabel("Search history").fill("weekend walk");
  assert.equal(await page.locator("article").count(), 1);
  await click("Disconnect");
  await page.getByLabel("Pairing key").waitFor();
  assert.equal(
    (await page.locator("body").innerText()).includes(process.env.VAYU_PAIRING_KEY),
    false,
  );
  console.log(
    "Denied capture, cancel, approval, undo, history filter and logout passed",
  );
} finally {
  await browser.close();
}
