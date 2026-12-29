// Run against a disposable development engine. Changes its grants and test data.
import { chromium } from "playwright-core";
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
if (!process.env.SAMPLE)
  throw new Error(
    "Set SAMPLE to the absolute path of the Vosk test.wav fixture",
  );
page.on("dialog", (d) => d.dismiss());
page.on("console", (m) => {
  if (m.type() === "error") console.log(m.text().slice(0, 125));
});
page.on("request", (r) =>
  console.log(r.method(), new URL(r.url()).pathname.slice(0, 70)),
);
try {
  await page.goto(process.env.CLIENT || "http://127.0.0.1:8080");
  await page.getByLabel("Pairing key").fill(process.env.VAYU_PAIRING_KEY);
  await page.getByText("Connect", { exact: true }).click();
  const mic = page.getByLabel("Dictate", { exact: true });
  await mic.waitFor();
  await page.getByRole("button", { name: "Refresh" }).click();
  if (process.env.QUICK)
    await page.getByLabel("Speech language").selectOption("quick");
  const start = Date.now();
  await mic.click();
  await page.locator("canvas,[role=alert]").first().waitFor({ timeout: 95000 });
  console.log("start to meter", Date.now() - start);
  const active = Date.now();
  await page.locator("canvas").waitFor({ state: "hidden", timeout: 40000 });
  const text = await page.getByLabel("Command", { exact: true }).inputValue();
  console.log(
    "meter to endpoint",
    Date.now() - active,
    text,
    (await page.locator("small").allInnerTexts()).slice(0, 3),
  );
  console.log(await page.locator("[role=alert]").allInnerTexts());
  const expected = process.env.EXPECT || "one zero zero zero one";
  if (process.env.TEST_EDIT === "1" && expected === "list events") {
    assert(text.length > 0);
    console.log("Exact recognition", text === expected);
    await page.getByLabel("Command", { exact: true }).fill(expected);
  } else assert.equal(text, expected);
  if (["list events", "show my calendar"].includes(expected)) {
    await page.getByRole("button", { name: "Send", exact: true }).click();
    await page
      .locator("article")
      .first()
      .filter({ hasText: expected })
      .getByText("completed", { exact: true })
      .waitFor();
    console.log("click to reviewed result", Date.now() - start);
  }
  await page.getByLabel("Command", { exact: true }).fill("");
  const warm = Date.now();
  await mic.click();
  await page.locator("canvas").waitFor({ timeout: 90000 });
  console.log("warm", Date.now() - warm);
  await page.keyboard.press("Escape");
  await page.locator("canvas").waitFor({ state: "hidden" });
  console.log("Interrupted");
} finally {
  await browser.close();
}
