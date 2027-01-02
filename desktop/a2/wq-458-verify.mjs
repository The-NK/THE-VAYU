// WQ-458 verify. Uses the local engine when a pairing key is supplied. Not a native result.
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
import { createServer } from "vite";
import { meta, run } from "./wq-458-impl.ts";

function pairingKey() {
  if (process.env.VAYU_PAIRING_KEY) return process.env.VAYU_PAIRING_KEY;
  try {
    return readFileSync(`${process.env.TEMP}\\vayu-a2-pair.txt`, "utf8").trim();
  } catch {
    return "";
  }
}

const key = pairingKey();
const server = await createServer({ server: { host: "127.0.0.1", port: 1420, strictPort: true }, logLevel: "error" });
await server.listen();
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
});
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
page.on("dialog", (dialog) => dialog.accept());
let streamText = "";
page.on("response", async (response) => {
  if (response.url().endsWith("/commands/stream")) {
    try {
      streamText = await response.text();
    } catch {
      streamText = "";
    }
  }
});
await page.goto(server.resolvedUrls.local[0]);
const signIn = async () => {
  await page.getByLabel("Pairing key").fill(key);
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: true }).waitFor();
  const skip = page.getByRole("button", { name: "Skip onboarding" });
  if (await skip.isVisible()) await skip.click();
};
let outcome;
try {
  outcome = await run({ page, signIn, realEngine: Boolean(key), get streamText() { return streamText; } });
} catch (error) {
  outcome = { result: "FAILED", observed: String(error && error.message ? error.message : error) };
} finally {
  await browser.close();
  await server.close();
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
