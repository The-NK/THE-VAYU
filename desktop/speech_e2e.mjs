// Dictation through the paired engine's local recogniser. A WAV is played into a real audio track
// that replaces the microphone, because Edge ignores Chromium's fake-microphone file option.
// Start the engine with VAYU_SPEECH_DIR. The clip should end in at least three seconds of silence.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { chromium } from "playwright-core";

const CLIENT = process.env.CLIENT || "http://127.0.0.1:8080";
const { VAYU_PAIRING_KEY, SPEECH_WAV, SPEECH_LANG = "hi-IN", EXPECT } = process.env;
assert(VAYU_PAIRING_KEY && SPEECH_WAV && EXPECT, "Set VAYU_PAIRING_KEY, SPEECH_WAV and EXPECT");

const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/google-chrome",
  args: ["--autoplay-policy=no-user-gesture-required"],
});
try {
  const context = await browser.newContext({
    permissions: ["microphone"],
    ...(process.env.VIDEO_DIR && {
      viewport: { width: 1280, height: 800 },
      recordVideo: { dir: process.env.VIDEO_DIR, size: { width: 1280, height: 800 } },
    }),
  });
  await context.addInitScript((clip) => {
    navigator.mediaDevices.getUserMedia = async () => {
      const audio = new AudioContext();
      const bytes = Uint8Array.from(atob(clip), (c) => c.charCodeAt(0));
      const player = audio.createBufferSource();
      player.buffer = await audio.decodeAudioData(bytes.buffer);
      const microphone = audio.createMediaStreamDestination();
      player.connect(microphone);
      player.start(audio.currentTime + 0.5);
      return microphone.stream;
    };
  }, (await readFile(SPEECH_WAV)).toString("base64"));
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const dialogs = [];
  page.on("dialog", (dialog) => {
    dialogs.push(dialog.message());
    void dialog.dismiss();
  });
  let uploads = 0;
  page.on("request", (r) => {
    if (r.url().includes("/voice/transcribe") && r.method() === "POST") uploads += 1;
  });

  await page.goto(CLIENT);
  await page.getByLabel("Pairing key").fill(VAYU_PAIRING_KEY);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation").first().waitFor();
  const skip = page.getByRole("button", { name: "Skip onboarding" });
  if (await skip.isVisible()) await skip.click();

  await page.getByRole("button", { name: "Permissions", exact: true }).first().click();
  const microphone = page
    .locator("div")
    .filter({ hasText: /microphone/i })
    .filter({ has: page.getByRole("button", { name: "Revoked" }) })
    .last();
  if (await microphone.count()) await microphone.getByRole("button").click();
  await page.getByRole("button", { name: "Assistant", exact: true }).first().click();
  await page.getByLabel("Speech language").selectOption(SPEECH_LANG);
  await page.getByRole("button", { name: "Dictate", exact: true }).click();
  await page.getByText("Listening", { exact: true }).first().waitFor();
  const command = page.getByLabel("Command", { exact: true });
  await page.waitForFunction(
    () => document.querySelector('[aria-label="Command"]')?.value.trim(),
    null,
    { timeout: 60000 },
  );
  assert.match(await command.inputValue(), new RegExp(EXPECT, "u"));
  assert.equal(uploads, 1, "one recording per dictation");
  assert.deepEqual(dialogs, [], "local speech never asks to use a cloud provider");
  await page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
  console.log(JSON.stringify({ heard: await command.inputValue() }));
} finally {
  await browser.close();
}
