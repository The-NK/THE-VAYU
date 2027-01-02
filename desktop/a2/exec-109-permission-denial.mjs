// EXEC-109. Run from desktop. Stand-in engine and browser permission refusal only.
// This does not prove an installed Windows or device result.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};
const EDGE =
  process.env.CHROME ||
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";

const task = (id, status) => ({
  task_id: id,
  session_id: "s",
  mode: "agent",
  plan_version: 1,
  origin_device: "desktop",
  active_device: "desktop",
  raw_input: id,
  normalized_input: id,
  status,
  summary: `summary of ${id}`,
  steps: [],
  block_category: "none",
  reversible_entry_ids: [],
  created_at: "2026-12-30T10:00:00Z",
});

const state = {
  account: "",
  permissions: [
    {
      permission_id: "voice.microphone",
      title: "Microphone & Voice",
      description: "Captures microphone audio on this device.",
      scope: "account",
      granted: true,
    },
  ],
  tasks: [],
};

function fakeEngine() {
  return async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    if (method === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
    let body = {};
    if (path === "/pair") {
      state.account = "a";
      body = { token: "token-a" };
    } else if (path === "/session/me") {
      body = {
        account_id: state.account,
        role: "owner",
        scopes: [],
        principal_id: "p",
        device_id: "d",
        reauth_fresh: true,
        reauth_expires_in: 300,
      };
    } else if (path === "/tasks") body = state.tasks;
    else if (path === "/commands/stream") {
      const sent = request.postDataJSON();
      const done = task("typed-after-denial", "completed");
      done.raw_input = sent.text;
      done.normalized_input = sent.text;
      done.summary = "Typed command accepted after microphone denial.";
      state.tasks = [done];
      body = { task: done, engine: 1 };
    } else if (path === "/capabilities") {
      body = { modes: ["ask", "plan", "agent", "research"], tools: [], speech_languages: [] };
    } else if (path === "/providers/status") body = {};
    else if (path === "/models") body = [];
    else if (path === "/permissions") body = state.permissions;
    else if (path === "/security/status") {
      body = { hard_blocks_enforced: ["payments"], allowed_research_hosts: [] };
    } else if (path === "/devices") body = [];
    else if (path === "/memory") {
      body = { preferences: [], contacts: [], projects: [], routines: [], memory_enabled: true };
    } else if (path === "/reminders") body = [];
    else if (path === "/audit") body = [];
    else if (path === "/desktop/poll") body = { job: null, stop: false, permitted: false };
    else if (path === "/diagnostics") {
      body = {
        version: "test",
        environment: "stand-in",
        request_id: "r1",
        checkpoint_ok: true,
        memory_enabled: true,
        task_count: 0,
        reminder_count: 0,
        calendar_event_count: 0,
        paired_device_count: 0,
        secrets_exposed: false,
        provider: {},
      };
    } else if (method === "GET") body = [];
    await route.fulfill({
      status: 200,
      headers: CORS,
      contentType: path === "/commands/stream" ? "application/x-ndjson" : "application/json",
      body: JSON.stringify(body) + "\n",
    });
  };
}

const server = await createServer({
  server: { host: "127.0.0.1", port: 0 },
  logLevel: "error",
});
await server.listen();
const browser = await chromium.launch({ executablePath: EDGE });
const context = await browser.newContext({ viewport: { width: 1400, height: 940 } });
const page = await context.newPage();
page.setDefaultTimeout(15000);
page.on("dialog", (dialog) => dialog.accept());
page.on("pageerror", (error) => console.error(error));

let failed = false;
try {
  await page.addInitScript(() => {
    class FakeRec {
      start() {
        window.__recStarted = (window.__recStarted || 0) + 1;
      }
      abort() {
        this.onend?.();
      }
      stop() {
        this.onend?.();
      }
    }
    window.SpeechRecognition = FakeRec;
    window.webkitSpeechRecognition = FakeRec;
    window.__gumCalls = 0;
    navigator.mediaDevices.getUserMedia = async () => {
      window.__gumCalls += 1;
      throw new DOMException("denied", "NotAllowedError");
    };
  });
  await page.route(`${ENGINE}/**`, fakeEngine());
  await page.route("**/english.tar.gz", (route) => route.fulfill({ status: 404, body: "missing" }));
  await page.goto(server.resolvedUrls.local[0]);
  await page.getByLabel("Pairing key").fill("key-a");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByText("Conversation", { exact: true }).waitFor();
  const skip = page.getByRole("button", { name: "Skip onboarding" });
  if (await skip.isVisible()) await skip.click();

  await page.getByRole("button", { name: "Dictate", exact: true }).click();
  await page
    .getByRole("alert")
    .filter({ hasText: "Microphone access denied. Check browser permissions." })
    .waitFor();
  const listening = await page.getByRole("heading", { name: "Listening" }).count();
  const capture = await page.getByText("Microphone capture is active.", { exact: true }).count();
  const gum = await page.evaluate(() => window.__gumCalls);
  const started = await page.evaluate(() => window.__recStarted || 0);
  assert.equal(listening, 0, "listening heading stayed hidden");
  assert.equal(capture, 0, "capture indicator stayed hidden");
  assert.ok(gum >= 1, "voice command requested the microphone");
  assert.equal(started, 0, "recognition did not start after denial");

  const command = page.getByRole("textbox", { name: "Command", exact: true });
  await command.fill("type after denial");
  assert.equal(await command.inputValue(), "type after denial");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByRole("heading", { name: "type after denial" }).waitFor();
  await page.getByText("Typed command accepted after microphone denial.", { exact: true }).waitFor();

  console.log(
    JSON.stringify({
      id: "EXEC-109",
      result: "PASS",
      surface: "vite-dev-client + Edge + stand-in engine",
      expected: "Clear explanation and text mode remains available",
      observed: {
        explanation: "Microphone access denied. Check browser permissions.",
        gumCalls: gum,
        recognitionStarts: started,
        typedSend: "type after denial",
      },
      note: "Stand-in browser refusal. Not installed-app or physical-microphone proof.",
    }),
  );
} catch (error) {
  failed = true;
  console.log(
    JSON.stringify({
      id: "EXEC-109",
      result: "FAILED",
      observed: String(error && error.message ? error.message : error),
    }),
  );
} finally {
  await context.close();
  await browser.close();
  await server.close();
}
process.exit(failed ? 1 : 0);
