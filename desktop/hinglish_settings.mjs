// Voice settings must map Hinglish to the Hindi engine pack, the same way dictation does.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";

const CLIENT = process.env.CLIENT || "http://127.0.0.1:8080";
const KEY = process.env.VAYU_PAIRING_KEY;
assert(KEY, "Set VAYU_PAIRING_KEY");

const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/google-chrome",
  args: ["--use-fake-device-for-media-stream"],
});

async function processingLine(page) {
  return (await page.locator("p.vayu-muted").filter({ hasText: "Processing:" }).innerText()).replace(
    /\s+/g,
    " ",
  );
}

try {
  const context = await browser.newContext({
    viewport: { width: 1400, height: 940 },
  });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  page.on("dialog", (dialog) => dialog.accept());

  await page.goto(CLIENT);
  await page.getByLabel("Pairing key").fill(KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();
  const skipBtn = page.getByRole("button", { name: "Skip onboarding" });
  if (await skipBtn.isVisible()) {
    await skipBtn.click();
    await skipBtn.waitFor({ state: "hidden" });
  }

  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Voice", exact: true }).click();
  await page.getByLabel("Voice language setting").selectOption("hi-IN");
  const hindi = await processingLine(page);
  assert.match(
    hindi,
    /By your paired Vayu engine/,
    "Hindi settings line did not show the installed Hindi pack",
  );

  await page.getByLabel("Voice language setting").selectOption("hinglish");
  const hinglish = await processingLine(page);
  assert.doesNotMatch(
    hinglish,
    /speech model for this language is not installed/i,
    "Hinglish settings reported the pack missing while the Hindi pack is installed",
  );
  assert.match(
    hinglish,
    /By your paired Vayu engine/,
    "Hinglish settings did not use the Hindi engine pack",
  );

  await page.getByLabel("Disconnect").click();
  console.log("Hinglish settings pack check PASSED");
} finally {
  await browser.close();
}
