// Run from desktop. Checks what the floating control is told after sign-in, sign-out and late replies.
// The engine and the Windows bridge are stand-ins, so this proves client logic only.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";
import { createServer as createHttpServer } from "node:http";
import { readFile } from "node:fs/promises";
import { gzipSync } from "node:zlib";

const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};

function scopedTask(item, request) {
  const sent = request.postData() ? request.postDataJSON() : {};
  if (!item || !sent.session_id || (item.session_id && item.session_id !== "s")) return item;
  return { ...item, session_id: sent.session_id };
}
const task = (id, status, extra = {}) => ({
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
  ...extra,
});
const review = (id, minutes = 5) =>
  task(id, "awaiting_confirmation", {
    approval_id: `apr_${id}`,
    approval_digest: "d",
    approval_expires_at: new Date(Date.now() + minutes * 60000).toISOString(),
  });

/** Answers requests from `state`. A path in `state.hold` waits until it is released. */
function fakeEngine(state) {
  return async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    if (method === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
    state.calls.push(`${method} ${path}`);
    let body = {};
    if (path === "/pair") {
      state.account = request.headers().authorization.replace("Bearer key-", "");
      body = { token: `token-${state.account}` };
    } else if (path === "/tasks" && method === "DELETE") {
      state.sent.push(["clear", true]);
      state.tasks[state.account] = [];
      body = { cleared: true };
    } else if (path === "/tasks") body = state.tasks[state.account] ?? [];
    else if (path === "/commands/stream") {
      (state.streams ??= []).push(request.postData() ? request.postDataJSON() : {});
      if (state.streamFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      if (state.dropStream) return route.abort("connectionfailed");
      if (state.streamHuge) return route.fulfill({ status: 200, headers: CORS, contentType: "application/x-ndjson", body: "x".repeat(1_100_000) });
      if (state.streamPartial) {
        partial.phase = state.streamPhase || "Executing";
        partial.task = scopedTask(state.next(), request);
        partial.gate = gate();
        return route.continue({ url: `http://127.0.0.1:${partialPort}${path}` });
      }
      body = { task: scopedTask(state.next(), request), engine: 1 };
      if (state.streamPhase) {
        const held = state.hold[path];
        if (held) {
          delete state.hold[path];
          await held;
        }
        return route.fulfill({
          status: 200,
          headers: CORS,
          contentType: "application/x-ndjson",
          body: `${JSON.stringify({ phase: state.streamPhase })}\n${JSON.stringify(body)}\n`,
        });
      }
    }
    else if (path === "/capabilities") {
      if (state.capabilitiesFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.capabilities ?? { modes: [], tools: [], speech_languages: [] };
    }
    else if (path === "/providers/status") {
      if (state.providersFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.providers ?? {};
    }
    else if (path === "/providers/check") {
      state.providerCheck = request.postData() ? request.postDataJSON() : {};
      if (state.providerCheckFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "token=super-secret-value" }) });
      body = state.providerCheckResult ?? { provider: "local", model: "vayu-local-rules-v1", ok: true, status: "ready", error_kind: "", message: "Connection checked.", latency_ms: 12, attempts: 1 };
    }
    else if (path === "/models") {
      if (state.modelsFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.models ?? [];
    }
    else if (path === "/research/providers") {
      if (!state.researchProviders) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.researchProviders;
    }
    else if (path === "/research/query" && method === "POST") {
      state.sent.push(["research", request.postData() ? request.postDataJSON() : {}]);
      if (!state.researchResult) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.researchResult;
    }
    else if (path === "/research/fetch-url" && method === "POST") {
      state.sent.push(["research-url", request.postData() ? request.postDataJSON() : {}]);
      body = state.fetchedUrl ?? { url: "", retrieval_status: "blocked", error: "blocked", retrieved_at: "2027-01-01T00:00:00Z" };
    }
    else if (path === "/desktop/poll") {
      const sent = request.postDataJSON();
      if (sent.enabled) assert.equal(sent.pc_id, "a".repeat(32));
      body = { job: state.job ?? null, stop: false, permitted: true };
      state.job = null;
    }
    else if (path === "/permissions")
      body = state.permissions ?? [];
    else if (path === "/security/status")
      body = state.security ?? { hard_blocks_enforced: ["payments"], allowed_research_hosts: [] };
    else if (path === "/memory/export")
      body = state.memoryExport ?? { preferences: [{ key: "theme", value: "dark" }], contacts: [], projects: [], routines: [], memory_enabled: true };
    else if (path === "/memory" && method === "DELETE") {
      state.sent.push(["wipe", true]);
      state.memoryEnabled = false;
      body = { status: "wiped" };
    }
    else if (path === "/memory")
      body = state.memory ?? { preferences: [], contacts: [], projects: [], routines: [], memory_enabled: state.memoryEnabled ?? true };
    else if (method === "PATCH" && path === "/memory/settings") {
      const sent = request.postData() ? request.postDataJSON() : {};
      state.memoryEnabled = sent.enabled;
      state.sent.push(["memory", sent]);
      body = { memory_enabled: state.memoryEnabled };
    }
    else if (path === "/devices") {
      if (state.devicesFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.devices ?? [];
    }
    else if (method === "DELETE" && path.startsWith("/devices/")) {
      const id = path.split("/")[2];
      state.devices = (state.devices ?? []).map((device) => device.device_id === id ? { ...device, revoked: true } : device);
      state.sent.push(["revoke", id]);
      body = { revoked: true, device_id: id };
    }
    else if (method === "POST" && path === "/pairing/challenge") {
      body = {
        challenge_id: "ch1",
        code: "246810",
        account_id: state.account,
        expires_at: new Date(Date.now() + 120000).toISOString(),
      };
      state.sent.push(["challenge", true]);
    }
    else if (method === "PATCH" && path.startsWith("/permissions/")) {
      const id = decodeURIComponent(path.split("/")[2]);
      const sent = request.postData() ? request.postDataJSON() : {};
      state.permissions = (state.permissions ?? []).map((permission) => permission.permission_id === id ? { ...permission, granted: sent.granted } : permission);
      state.sent.push(["permission", id, sent.granted]);
      body = (state.permissions ?? []).find((permission) => permission.permission_id === id) ?? {};
    }
    else if (path.startsWith("/voice/transcribe")) {
      state.sent.push(["transcribe", request.url(), request.headers()["content-type"] || ""]);
      const wav = request.postDataBuffer();
      if (wav) state.transcribeWav = wav;
      body = { text: state.transcribeText || "engine transcript", ...(state.transcribeLanguage ? { language: state.transcribeLanguage } : {}) };
    }
    else if (path === "/attachments/inspect") {
      const sent = request.postDataJSON();
      state.attachment = sent;
      if (sent.size_bytes > 5 * 1024 * 1024) return route.fulfill({ status: 413, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "attachment_too_large" }) });
      body = { supported: true, filename: sent.filename, content_type: sent.content_type, size_bytes: sent.size_bytes, processing_destination: "local_sandbox" };
    }
    else if (path === "/diagnostics") {
      if (state.diagnosticsFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      body = state.diagnostics ?? { version: "test", environment: "stand-in", request_id: "r1", checkpoint_ok: true, memory_enabled: true, task_count: 0, reminder_count: 0, calendar_event_count: 0, paired_device_count: 0, secrets_exposed: false, provider: {} };
    }
    else if (path === "/reminders" && method === "GET") body = state.reminders ?? [];
    else if (path === "/reminders" && method === "POST") {
      const sent = request.postData() ? request.postDataJSON() : {};
      state.sent.push(["reminder", sent]);
      if (state.reminderFail) {
        state.reminderFail = false;
        return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      }
      const existing = (state.reminders ?? []).find((item) => item.idempotency_key && item.idempotency_key === sent.idempotency_key);
      if (existing) body = existing;
      else {
        const item = {
          reminder_id: `rem_${(state.reminders ?? []).length + 1}`,
          title: sent.title,
          due_at_input: sent.due_at,
          due_at_utc: sent.due_at,
          timezone: sent.timezone || "UTC",
          private: sent.private === true,
          status: "scheduled",
          delivery: "pending",
          idempotency_key: sent.idempotency_key,
        };
        state.reminders = [...(state.reminders ?? []), item];
        body = item;
      }
    }
    else if (method === "PATCH" && path.startsWith("/reminders/")) {
      const id = decodeURIComponent(path.split("/")[2]);
      const sent = request.postData() ? request.postDataJSON() : {};
      state.sent.push(["reminder-patch", id, sent]);
      state.reminders = (state.reminders ?? []).map((item) => item.reminder_id === id ? { ...item, ...sent, due_at_utc: sent.due_at || item.due_at_utc } : item);
      body = (state.reminders ?? []).find((item) => item.reminder_id === id) ?? {};
    }
    else if (method === "DELETE" && path.startsWith("/reminders/")) {
      const id = decodeURIComponent(path.split("/")[2]);
      state.reminders = (state.reminders ?? []).filter((item) => item.reminder_id !== id);
      body = { deleted: true };
    }
    else if (path === "/audit") body = state.audit ?? [];
    else if (path === "/session/me") body = { account_id: state.account, role: state.role || "owner", scopes: [], principal_id: "p", device_id: "d", reauth_fresh: state.reauthFresh !== false, reauth_expires_in: 300 };
    else if (path === "/owner/credentials" && method === "GET") {
      if (state.vaultFail) return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      if (!state.credentials) state.credentials = [{ credential_id: "cred_1", provider: "openai", label: "Desk key", project_group: "default", quota_identity: "q", status: "enabled", health: "healthy", source: "vault", masked_hint: "sk-abcd", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" }];
      const query = new URL(request.url()).searchParams;
      const q = (query.get("q") || "").toLowerCase();
      const provider = query.get("provider") || "";
      const status = query.get("status") || "";
      const offset = Number(query.get("offset") || 0);
      const limit = Number(query.get("limit") || 20);
      const matched = state.credentials.filter((item) => (!q || `${item.label} ${item.project_group}`.toLowerCase().includes(q)) && (!provider || item.provider === provider) && (!status || item.status === status));
      const items = matched.slice(offset, offset + limit);
      body = { items, total: matched.length, offset, limit, has_more: offset + limit < matched.length };
    }
    else if (path === "/owner/credentials" && method === "POST") {
      if (state.credentialAddFail) {
        state.credentialAddFail = false;
        return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      }
      const sent = request.postDataJSON();
      state.sent.push(["credential-add", sent.label, sent.provider]);
      const secret = String(sent.secret_value || "");
      const item = { credential_id: `cred_${(state.credentials ?? []).length + 1}`, provider: sent.provider, label: sent.label, project_group: sent.project_group || "default", quota_identity: "q", status: "enabled", health: "untested", source: "vault", masked_hint: `sk-${secret.slice(-4)}`, version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" };
      state.credentials = [...(state.credentials ?? []), item];
      body = item;
    }
    else if (method === "PATCH" && /^\/owner\/credentials\/.+\/status$/.test(path)) {
      if (state.credentialStatusFail) {
        state.credentialStatusFail = false;
        return route.fulfill({ status: 503, headers: CORS, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) });
      }
      const id = path.split("/")[3];
      const sent = request.postDataJSON();
      state.credentials = (state.credentials ?? []).map((item) => item.credential_id === id ? { ...item, status: sent.status } : item);
      body = (state.credentials ?? []).find((item) => item.credential_id === id) ?? {};
    }
    else if (method === "DELETE" && /^\/owner\/credentials\/.+$/.test(path)) {
      const id = path.split("/")[3];
      state.credentials = (state.credentials ?? []).filter((item) => item.credential_id !== id);
      body = { deleted: true, credential_id: id };
    }
    else if (method === "POST" && /^\/owner\/credentials\/.+\/test$/.test(path)) {
      body = { ok: true, status: "healthy", message: "Credential checked.", latency_ms: 9 };
    }
    else if (method === "GET" && /^\/owner\/credentials\/.+\/impact$/.test(path)) {
      body = { credential_id: path.split("/")[3], provider: "openai", affected_models: [], warning: "Later requests cannot use this key." };
    }
    else if (path === "/owner/catalog") body = state.catalog ?? [{ model_id: "vayu-local-rules-v1", label: "Local rules", capabilities: ["chat"], cost_tier: "local", egress: "none", supports_vision: false, supports_tools: false, max_context_tokens: 1000, available: true, enabled: true, configured: true, validated_at: "2026-12-30T10:00:00Z" }];
    else if (path === "/owner/usage") body = state.usage ?? { is_estimate: true, estimated_spend_usd: 0, estimated_tokens: 0, event_count: 0, budget: { monthly_limit_usd: 25, per_task_limit_usd: 0.5, alert_threshold_pct: 80, hard_stop: false }, utilization_pct: 0, alert_triggered: false, error_counts: {} };
    else if (path === "/owner/audit") body = { vault_events: state.vaultEvents ?? [{ audit_id: "aud_1", timestamp: "2026-12-30T10:00:00Z", action: "credential.add", detail: "Desk key" }], auth_failures: [] };
    else if (path.endsWith("/cancel")) body = task(path.split("/")[2], "cancelled");
    else if (method === "PATCH" && /^\/tasks\/.+\/plan$/.test(path)) {
      state.sent.push(["plan", request.postData() ? request.postDataJSON() : {}]);
      body = state.next();
      const others = (state.tasks[state.account] ?? []).filter((t) => t.task_id !== body.task_id);
      state.tasks[state.account] = [body, ...others];
    }
    else if (/^\/tasks\/.+\/(plan|undo|confirm|execute|verify)$/.test(path)) {
      state.sent.push([path.split("/")[3], request.postData() ? request.postDataJSON() : {}]);
      body = state.next();
      // The engine lists what it just changed.
      const others = (state.tasks[state.account] ?? []).filter((t) => t.task_id !== body.task_id);
      state.tasks[state.account] = [body, ...others];
    } else if (/^\/desktop\/jobs\/.+\/result$/.test(path)) {
      state.sent.push(["result", request.postDataJSON()]);
      body = { recorded: true };
    }
    let status = 200;
    if (path === "/tasks" && state.reply) ({ status, body } = state.reply);
    if (state.revoked) [status, body] = [401, { detail: "Unauthorized" }];
    const text = JSON.stringify(body) + "\n";
    const held = state.hold[`${method} ${path}`] ?? state.hold[path];
    if (held) {
      delete state.hold[`${method} ${path}`];
      delete state.hold[path];
      await held;
    }
    await route.fulfill({ status, headers: CORS, contentType: "application/json", body: text }).catch(() => {});
  };
}

function gate() {
  let open;
  const wait = new Promise((done) => (open = done));
  return { wait, open };
}

const server = await createServer({ server: { host: "127.0.0.1", port: 0 }, logLevel: "error" });
await server.listen();
const partial = { phase: "Executing", task: null, gate: null };
const partialServer = createHttpServer((req, res) => {
  if (req.method === "OPTIONS") {
    res.writeHead(204, CORS);
    res.end();
    return;
  }
  res.writeHead(200, { ...CORS, "content-type": "application/x-ndjson", "cache-control": "no-cache" });
  res.write(`${JSON.stringify({ phase: partial.phase })}\n`);
  const held = partial.gate;
  Promise.resolve(held?.wait).then(() => {
    res.write(`${JSON.stringify({ task: partial.task, engine: 1 })}\n`);
    res.end();
  });
});
await new Promise((resolve) => partialServer.listen(0, "127.0.0.1", resolve));
const partialPort = partialServer.address().port;
const browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/chromium" });

async function open(tasks, options = {}) {
  const browserPage = options.browser === true;
  const contextOptions = { ...options };
  delete contextOptions.browser;
  const context = await browser.newContext(contextOptions);
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  const state = { tasks, account: "", calls: [], sent: [], hold: {}, next: () => task("new", "completed") };
  page.on("dialog", (d) => d.accept());
  await page.clock.install();
  if (browserPage) await page.addInitScript(() => {
    class FakeRec {
      start() {}
      abort() { this.onend?.(); }
      stop() { this.onend?.(); }
    }
    window.SpeechRecognition = FakeRec;
    window.webkitSpeechRecognition = FakeRec;
  });
  else await page.addInitScript(() => {
    const callbacks = new Map();
    const listeners = new Map();
    let next = 1;
    window.isTauri = true;
    window.views = [];
    window.pcStatus = {
      pc_id: "a".repeat(32), enabled: true, supported: true, orb_visible: true, orb_on_top: true, open_key: "", stop_key: "",
      open_keys: [], stop_keys: [], key_errors: [],
    };
    window.invoked = [];
    window.listenerCount = () => listeners.size;
    window.fire = (event, payload) =>
      [...listeners].forEach(([id, l]) => l.event === event && callbacks.get(l.handler)?.({ event, id, payload }));
    window.__TAURI_EVENT_PLUGIN_INTERNALS__ = { unregisterListener: (_, id) => listeners.delete(id) };
    window.__TAURI_INTERNALS__ = {
      transformCallback: (fn) => (callbacks.set(next, fn), next++),
      unregisterCallback: (id) => callbacks.delete(id),
      invoke: async (name, args) => {
        if (name === "plugin:event|listen") return listeners.set(next, args), next++;
        if (name === "plugin:event|emit_to" && args.event === "orb-action")
          return void (window.actions ??= []).push(args.payload);
        if (name === "plugin:event|emit_to" && args.event === "orb-view") return void window.views.push(args.payload);
        if (name.startsWith("plugin:event|")) return;
        window.invoked.push(name);
        (window.args ??= []).push([name, args]);
        if (name === "plugin:window|show") return;
        if (name === "pc_apps") return [];
        if (name === "pc_run") return window.report;
        if (name === "orb_expand") return { left: true, up: true };
        if (name === "session_load") return null;
        if (name === "session_save" || name === "session_clear" || name === "tray_locale") return;
        return {
          ...window.pcStatus, enabled: false,
        };
      },
    };
    class FakeRec {
      start() {
        window.__rec = this;
        window.__recCalls = [];
      }
      abort() {
        (window.__recCalls ??= []).push("abort");
        this.onend?.();
      }
      stop() {
        (window.__recCalls ??= []).push("stop");
        this.onend?.();
      }
    }
    window.SpeechRecognition = FakeRec;
    window.webkitSpeechRecognition = FakeRec;
    const audio = new AudioContext();
    const dest = audio.createMediaStreamDestination();
    navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
  });
  await page.route(`${ENGINE}/**`, fakeEngine(state));
  // A restored english.tar.gz makes the product load local speech, and the
  // stand-in recognition never starts. Hide that optional file from this suite.
  await page.route("**/english.tar.gz", (route) =>
    route.fulfill({ status: 404, body: "missing" }),
  );
  await page.goto(server.resolvedUrls.local[0]);
  const view = () => page.evaluate(() => window.views.at(-1));
  const until = async (what, test) => {
    for (let i = 0; i < 100; i++) {
      const now = await view();
      if (now && test(now)) return now;
      await page.waitForTimeout(30);
    }
    assert.fail(`${what}: ${JSON.stringify(await view())}`);
  };
  const signIn = async (account) => {
    await page.getByLabel("Pairing key").fill(`key-${account}`);
    await page.getByRole("button", { name: "Connect" }).click();
    await page.getByText("Conversation", { exact: true }).waitFor();
    await page.waitForTimeout(150);
  };
  const signOut = () => page.getByLabel("Disconnect").click();
  const enablePc = async () => {
    await page.evaluate(() => window.fire("pc-status", window.pcStatus));
    await page.waitForTimeout(150);
  };
  const act = (action) =>
    page.evaluate((a) => window.fire("orb-action", { session: window.views.at(-1).session, ...a }), action);
  return { context, page, state, view, until, signIn, signOut, enablePc, act };
}

const cases = {
  async "an old failure or success is history, not the current state"() {
    for (const status of ["failed", "blocked", "completed", "uncertain"]) {
      const t = await open({ a: [task("old", status)] });
      await t.signIn("a");
      const view = await t.until(`${status} settled`, (v) => v.state === "idle");
      assert.equal(view.state, "idle", `${status} came back as ${view.state}`);
      assert.doesNotMatch(view.text, /old/);
      await t.page.getByRole("heading", { name: "old" }).waitFor();
      await t.context.close();
    }
  },

  async "a new failure shows once and stays dismissed"() {
    const t = await open({ a: [task("old", "completed")] });
    await t.signIn("a");
    t.state.next = () => task("new", "failed");
    await t.act({ type: "send", text: "open notepad" });
    await t.until("new failure", (v) => v.state === "error" && /new/.test(v.text));
    t.state.tasks.a = [task("new", "failed"), task("old", "completed")];
    await t.act({ type: "seen" });
    await t.until("dismissed", (v) => v.state === "idle" && !/new/.test(v.text));
    await t.page.getByLabel("Refresh").click();
    await t.page.waitForTimeout(200);
    assert.equal((await t.view()).state, "idle");
    await t.context.close();
  },

  async "history that arrives late does not hide a live result"() {
    const t = await open({ a: [] });
    const slow = gate();
    t.state.hold["/tasks"] = slow.wait;
    await t.page.getByLabel("Pairing key").fill("key-a");
    await t.page.getByRole("button", { name: "Connect" }).click();
    await t.page.waitForTimeout(150);
    slow.open();
    await t.page.waitForTimeout(150);
    t.state.next = () => task("running", "executing");
    await t.act({ type: "send", text: "open notepad" });
    await t.until("running", (v) => v.state === "executing");
    t.state.tasks.a = [task("running", "failed"), task("old", "failed")];
    await t.until("its own failure", (v) => v.state === "error" && /running/.test(v.text));
    await t.context.close();
  },

  async "Stop reaches the running task when a newer row is on top"() {
    const t = await open({ a: [task("newer", "completed"), task("running", "executing")] });
    await t.signIn("a");
    await t.until("running", (v) => v.state === "executing");
    await t.act({ type: "stop" });
    await t.page.waitForTimeout(200);
    assert(t.state.calls.includes("POST /tasks/running/cancel"), t.state.calls.join());
    await t.context.close();
  },

  async "native orb Stop cancels listening instead of finishing capture"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.waitForFunction(() => Array.isArray(window.__recCalls));
    await t.act({ type: "stop" });
    await t.page.waitForTimeout(200);
    assert.deepEqual(
      await t.page.evaluate(() => window.__recCalls || []),
      ["abort"],
      "Native orb Stop finished capture instead of cancelling it",
    );
    const heading = await t.page.locator("h1").first().innerText();
    assert.notEqual(heading, "Listening");
    assert.notEqual(heading, "Understanding");
    await t.context.close();
  },

  async "listening Stop does not cancel a running task"() {
    const t = await open({ a: [task("running", "executing")] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.until("running", (v) => v.state === "executing" || v.state === "listening");
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.waitForFunction(() => Array.isArray(window.__recCalls));
    await t.act({ type: "stop" });
    await t.page.waitForTimeout(200);
    assert.deepEqual(await t.page.evaluate(() => window.__recCalls || []), ["abort"]);
    assert.equal(t.state.calls.includes("POST /tasks/running/cancel"), false, t.state.calls.join());
    await t.context.close();
  },

  async "Inspector hides the latest task dump when private previews are hidden"() {
    const t = await open({ a: [task("secret", "completed")] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Inspector", exact: true }).click();
    await t.page.getByText("summary of secret").waitFor();
    await t.page.getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Hide private previews" }).click();
    await t.page.getByRole("button", { name: "Inspector", exact: true }).click();
    await t.page.getByText("Private previews hidden.").waitFor();
    assert.equal(await t.page.getByText("summary of secret").count(), 0);
    await t.context.close();
  },

  async "current assistant states stay distinct after a live result"() {
    const cases = [
      ["awaiting_confirmation", "awaiting_approval"],
      ["executing", "executing"],
      ["cancelled", "stopped"],
      ["failed", "error"],
      ["uncertain", "paused"],
    ];
    for (const [status, state] of cases) {
      const t = await open({ a: [task("old", "completed")] });
      await t.signIn("a");
      t.state.next = () =>
        status === "awaiting_confirmation" ? review("live") : task("live", status);
      await t.act({ type: "send", text: "open notepad" });
      const view = await t.until(status, (v) => v.state === state);
      assert.equal(view.state, state, `${status} came back as ${view.state}`);
      await t.context.close();
    }
  },

  async "a waiting request stays reachable under a newer row"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.tasks.a = [task("newer", "completed"), review("waiting")];
    await t.page.getByLabel("Refresh").click();
    const view = await t.until("review", (v) => v.approval && !v.busy);
    assert.equal(view.approval.id, "apr_waiting");
    assert.equal(view.state, "awaiting_approval");
    await t.context.close();
  },

  async "a request left from an earlier sign-in is not read out"() {
    const t = await open({ a: [review("private")] });
    await t.signIn("a");
    const view = await t.view();
    assert.equal(view.state, "awaiting_approval");
    assert.equal(view.approval, null);
    assert.doesNotMatch(view.text, /private/);
    await t.context.close();

    const late = await open({ a: [review("expired", -1)] });
    await late.signIn("a");
    assert.equal((await late.view()).state, "idle");
    await late.context.close();
  },

  async "work left over from an ended session changes nothing in the next one"() {
    const t = await open({ a: [task("alpha-secret", "failed")], b: [task("beta", "completed")] });
    await t.signIn("a");
    for (const [status, body] of [[200, null], [401, { detail: "Unauthorized" }]]) {
      const slow = gate();
      t.state.hold["/tasks"] = slow.wait;
      t.state.reply = status === 200 ? null : { status, body };
      await t.page.getByLabel("Refresh").click();
      await t.page.waitForTimeout(100);
      // The hour runs out while that refresh is still unanswered.
      await t.page.clock.fastForward(3600001);
      await t.page.getByText("Session expired. Pair again.").waitFor();
      t.state.reply = null;
      await t.signIn("b");
      slow.open();
      await t.page.waitForTimeout(200);
      await t.page.getByRole("heading", { name: "beta" }).waitFor();
      assert.doesNotMatch(await t.page.locator("body").innerText(), /alpha-secret|Pair again/);
      assert.doesNotMatch(JSON.stringify(await t.view()), /alpha-secret/);
    }
    await t.context.close();
  },

  async "a job that arrives after sign-out is not run"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const slow = gate();
    t.state.hold["/desktop/poll"] = slow.wait;
    t.state.job = { job_id: "late", action: "desktop_open", params: {} };
    await t.enablePc();
    assert(t.state.calls.includes("POST /desktop/poll"));
    await t.signOut();
    await t.page.getByLabel("Pairing key").waitFor();
    slow.open();
    await t.page.waitForTimeout(300);
    assert(!(await t.page.evaluate(() => window.invoked)).includes("pc_run"));
    await t.context.close();
  },

  async "a revoked PC signs itself out"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.enablePc();
    t.state.revoked = true;
    await t.page.evaluate(() => window.fire("pc-tick"));
    await t.page.getByLabel("Pairing key").waitFor();
    await t.context.close();
  },

  async "Enter that accepts typed text from an input method does not send"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const box = t.page.getByLabel("Command", { exact: true });
    await box.fill("నోట్‌ప్యాడ్ తెరువు");
    const press = (init) =>
      box.evaluate(
        (el, i) => el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true, ...i })),
        init,
      );
    const sent = () => t.state.calls.filter((c) => c === "POST /commands/stream").length;
    for (const init of [{ isComposing: true }, { keyCode: 229 }, { repeat: true }, { shiftKey: true }]) {
      await press(init);
      await t.page.waitForTimeout(60);
      assert.equal(sent(), 0, JSON.stringify(init));
    }
    await press({});
    await t.page.waitForTimeout(150);
    assert.equal(sent(), 1);
    await t.context.close();
  },

  async "a layout can be chosen, swapped, asked about, approved and undone"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const target = (side, chosen, choices = []) => ({ name: "notes", side, chosen, choices });
    const edge = { window: "e", app: "Edge", label: "Edge" };
    const twins = ["n1", "n2"].map((window) => ({ window, app: "Notepad", label: window }));
    const at = (extra) => ({ ...review("study"), ...extra });
    t.state.next = () =>
      at({ approval_id: null, layout: { targets: [target("right", edge), target("left", null, twins)] } });
    await t.act({ type: "send", text: "చదువుకోవడానికి విండోస్ సర్దు" });
    const asked = await t.until("choice", (v) => v.choice && !v.busy);
    assert.equal(asked.approval, null);
    assert.deepEqual(asked.choice.options.map((o) => o.window), ["n1", "n2"]);
    assert.equal(await t.page.getByRole("button", { name: "Approve plan" }).count(), 0);

    const ready = { layout: { targets: [target("right", edge), target("left", twins[1])] } };
    t.state.next = () => at({ ...ready, note: "Only those two move." });
    await t.act({ type: "choose", id: "study", window: "n2" });
    const first = await t.until("review", (v) => v.approval && !v.busy);
    assert.equal(first.approval.editable, true);
    assert.equal(first.approval.note, "Only those two move.");

    t.state.next = () => at({ ...ready, approval_id: "apr_2", plan_version: 2 });
    await t.act({ type: "swap", id: first.approval.id });
    await t.until("fresh approval", (v) => v.approval?.id === "apr_2" && !v.busy);
    // The button that belonged to the first version does nothing now.
    await t.act({ type: "approve", id: first.approval.id });
    await t.page.waitForTimeout(150);
    assert.deepEqual(t.state.sent, [
      ["plan", { parameters: { window: "n2" }, device: "desktop" }],
      ["plan", { parameters: { side: "left" }, device: "desktop" }],
    ]);
    t.state.next = () => task("study", "completed", { undoable: true });
    await t.act({ type: "approve", id: "apr_2" });
    await t.until("undo offer", (v) => v.undo === "study" && !v.busy);
    assert.equal(t.state.sent.at(-1)[1].plan_version, 2);
    t.state.next = () => task("back", "completed");
    await t.act({ type: "undo", id: "study" });
    await t.until("undone", (v) => v.undo === null && /back/.test(v.text));
    assert.equal(t.state.sent.at(-1)[0], "undo");
    await t.context.close();
  },

  async "the floating control keeps up while another page is open"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Activity", exact: true }).click();
    await t.page.waitForTimeout(150);
    const side = { name: "notes", side: "left" };
    const windows = ["n1", "n2"].map((window) => ({ window, app: "Notepad", label: window }));
    t.state.next = () => ({
      ...review("study"), approval_id: null, layout: { targets: [{ ...side, chosen: null, choices: windows }] },
    });
    await t.act({ type: "send", text: "set up my study space" });
    await t.until("choice", (v) => v.choice && !v.busy);
    t.state.next = () => ({ ...review("study"), layout: { targets: [{ ...side, chosen: windows[0], choices: [] }] } });
    await t.act({ type: "choose", id: "study", window: "n1" });
    await t.until("review", (v) => v.approval && !v.choice && !v.busy);

    // The phone answers the same request.
    t.state.tasks.a = [task("study", "cancelled")];
    await t.page.clock.runFor(2000);
    await t.until("answered elsewhere", (v) => !v.approval && v.state !== "awaiting_approval");
    await t.context.close();
  },

  async "an answer to a check appears without a refresh"() {
    const t = await open({ a: [{ ...task("lost", "uncertain"), checking: true }] });
    await t.signIn("a");
    t.state.tasks.a = [{ ...task("lost", "completed"), summary: "Moved after all." }];
    await t.page.clock.runFor(2000);
    await t.page.getByText("Moved after all.").first().waitFor({ timeout: 5000 });
    await t.context.close();
  },
  async "the floating panel sends typed words instead of approving"() {
    const t = await open({ a: [] });
    await t.page.goto(new URL("orb.html", server.resolvedUrls.local[0]).href);
    const p = t.page;
    await p.waitForFunction(() => window.actions?.some((a) => a.type === "ready"));
    const show = (extra) =>
      p.evaluate((e) => window.fire("orb-view", {
        paired: true, state: "awaiting_approval", busy: false, micActive: false, text: "", approval: null,
        choice: null, undo: null, pcEnabled: true, dark: true, reducedMotion: false, ...e,
      }), extra);
    const actions = () => p.evaluate(() => window.actions.filter((a) => a.type !== "ready"));
    await show({ approval: { id: "one", prompt: "Move both?", note: "", editable: true } });
    const box = p.getByLabel("Command", { exact: true });
    await box.fill("notes on the right");
    assert.equal(await p.getByRole("button", { name: "Approve" }).count(), 0);
    await box.press("Enter");
    assert.deepEqual(await actions(), [{ type: "send", text: "notes on the right" }]);
    await p.getByRole("button", { name: "Approve" }).click();
    assert.deepEqual((await actions()).at(-1), { type: "approve", id: "one" });
    await show({ approval: { id: "two", prompt: "Close Notepad?", note: "", editable: false } });
    await p.getByText("Close Notepad?").waitFor();
    assert.equal(await box.count(), 0);
    await show({ choice: { task: "t", prompt: "Which one?", options: [{ window: "w2", label: "Notepad" }] } });
    await p.getByRole("button", { name: "Notepad" }).click();
    assert.deepEqual((await actions()).at(-1), { type: "choose", id: "t", window: "w2" });
    await t.context.close();
  },

  async "the native orb moves with arrow keys and keeps Stop while listening collapsed"() {
    const t = await open({ a: [] });
    await t.page.goto(new URL("orb.html", server.resolvedUrls.local[0]).href);
    const p = t.page;
    await p.waitForFunction(() => window.actions?.some((a) => a.type === "ready"));
    const show = (extra) =>
      p.evaluate((e) => window.fire("orb-view", {
        paired: true, state: "listening", busy: false, micActive: false, text: "", approval: null,
        choice: null, undo: null, pcEnabled: false, dark: true, reducedMotion: false, ...e,
      }), extra);
    await show({});
    const orb = p.getByRole("button", { name: /Vayu,/ });
    await orb.focus();
    await orb.press("ArrowRight");
    await orb.press("Shift+ArrowDown");
    const nudges = await p.evaluate(() => (window.args || []).filter(([name]) => name === "orb_nudge"));
    assert.deepEqual(nudges, [
      ["orb_nudge", { dx: 16, dy: 0 }],
      ["orb_nudge", { dx: 0, dy: 32 }],
    ]);
    await show({ micActive: true, state: "listening" });
    const stop = p.getByRole("button", { name: "Stop listening" });
    await stop.waitFor();
    assert.equal(await p.getByRole("button", { name: "Finish" }).count(), 0);
    const focused = await p.evaluate(() => document.activeElement?.getAttribute("aria-label") || document.activeElement?.className);
    assert.match(String(focused), /Vayu,/);
    await show({ micActive: true, state: "listening", text: "still listening" });
    assert.equal(
      await p.evaluate(() => document.activeElement?.getAttribute("aria-label") || ""),
      await orb.getAttribute("aria-label"),
    );
    await stop.click();
    const actions = await p.evaluate(() => window.actions.filter((a) => a.type !== "ready"));
    assert.deepEqual(actions.at(-1), { type: "stop" });
    await orb.click();
    await p.getByRole("button", { name: "Finish" }).waitFor();
    await p.getByRole("button", { name: "Collapse", exact: true }).click();
    await stop.waitFor();
    const box = await orb.boundingBox();
    assert(box, "native orb has no box");
    await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await p.mouse.down();
    await p.mouse.move(box.x + box.width / 2 + 24, box.y + box.height / 2 + 12);
    await p.keyboard.press("Escape");
    await p.mouse.up();
    const dragCalls = await p.evaluate(() => (window.args || []).filter(([name]) => name === "orb_drag" || name === "orb_drag_cancel"));
    assert(dragCalls.some(([name, args]) => name === "orb_drag" && args?.done === false), "drag never started");
    assert(dragCalls.some(([name]) => name === "orb_drag_cancel"), "Escape did not cancel the drag");
    assert.equal(
      dragCalls.some(([name, args]) => name === "orb_drag" && args?.done === true),
      false,
      "a cancelled drag was finished as a snap",
    );
    await t.context.close();
  },

  async "a slow delivery makes a job older, and what the PC saw is passed on"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const seen = { screen: 1, screens: 1, windows: [] };
    await t.page.evaluate((s) => (window.report = { outcome: "done", detail: "Looked.", seen: s }), seen);
    const slow = gate();
    t.state.hold["/desktop/poll"] = slow.wait;
    t.state.job = { job_id: "j", step_id: "s", action: "desktop_look", params: { targets: ["notes"] }, age_ms: 400 };
    await t.enablePc();
    await t.page.clock.runFor(900);
    slow.open();
    await t.page.waitForFunction(() => window.args?.some(([name]) => name === "pc_run"));
    const [, args] = await t.page.evaluate(() => window.args.find(([name]) => name === "pc_run"));
    assert.equal(args.stepId, "s");
    assert.deepEqual(args.job, { action: "desktop_look", params: { targets: ["notes"] } });
    assert(Number.isInteger(args.ageMs) && args.ageMs >= 1300 && args.ageMs < 4000, String(args.ageMs));
    await t.page.waitForTimeout(200);
    assert.deepEqual(t.state.sent, [["result", { outcome: "done", detail: "Looked.", seen }]]);
    await t.context.close();
  },

  async "task card Stop still cancels while a command is in flight"() {
    const t = await open({ a: [task("running", "executing")] });
    await t.signIn("a");
    const stop = t.page.getByRole("button", { name: "Stop", exact: true });
    await stop.waitFor();
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    await t.page.getByLabel("Command", { exact: true }).fill("open notepad");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(80);
    await t.page.locator("#task-running").getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert(t.state.calls.includes("POST /tasks/running/cancel"), t.state.calls.join());
    slow.open();
    await t.context.close();
  },

  async "native Stop cancels a running task while a command is in flight"() {
    const t = await open({ a: [task("running", "executing")] });
    await t.signIn("a");
    await t.until("running", (v) => v.state === "executing");
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    await t.page.getByLabel("Command", { exact: true }).fill("open notepad");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(80);
    await t.act({ type: "stop" });
    await t.page.waitForTimeout(200);
    assert(t.state.calls.includes("POST /tasks/running/cancel"), t.state.calls.join());
    slow.open();
    await t.context.close();
  },

  async "task card can run, cancel, approve, verify and undo"() {
    const t = await open({
      a: [task("plan-1", "planned", { plan_version: 1, steps: [] })],
    });
    await t.signIn("a");
    t.state.next = () => task("plan-1", "completed");
    await t.page.getByRole("button", { name: "Run in Agent mode" }).click();
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.at(-1)[0], "execute");

    t.state.tasks.a = [task("plan-1", "planned", { plan_version: 1 })];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    t.state.next = () => task("plan-1", "cancelled");
    await t.page.getByRole("button", { name: "Cancel", exact: true }).click();
    await t.page.waitForTimeout(150);
    assert(t.state.calls.includes("POST /tasks/plan-1/cancel"));

    t.state.tasks.a = [review("ask-1")];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Approve plan" }).waitFor();
    t.state.next = () => task("ask-1", "completed");
    await t.page.getByRole("button", { name: "Approve plan" }).click();
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.at(-1)[0], "confirm");

    t.state.tasks.a = [task("maybe", "uncertain")];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Verify current state" }).waitFor();
    t.state.next = () => task("maybe", "completed");
    await t.page.getByRole("button", { name: "Verify current state" }).click();
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.at(-1)[0], "verify");

    t.state.tasks.a = [task("moved", "completed", { undoable: true })];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Put windows back" }).waitFor();
    t.state.next = () => task("back", "completed");
    await t.page.getByRole("button", { name: "Put windows back" }).click();
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.at(-1)[0], "undo");
    await t.context.close();
  },

  async "display locale changes task, orb and palette labels"() {
    const t = await open({ a: [task("plan-1", "planned")] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Run in Agent mode" }).waitFor();
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language").selectOption("en-XA");
    await t.page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await t.page.getByRole("button", { name: "[Rün în Àgènt mödè]" }).waitFor();
    await t.page.getByRole("button", { name: "[Öpèn cömmànd pàlèttè]", exact: true }).click();
    await t.page.getByRole("dialog", { name: "[Cömmànd pàlèttè]" }).waitFor();
    await t.page.keyboard.press("Escape");
    await t.until("locale on native orb", (v) => v.displayLocale === "en-XA");
    await t.context.close();
  },

  async "display locale changes memory labels and restores English"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Memory", exact: true }).click();
    await t.page.getByRole("heading", { name: "Encrypted Memory", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Wipe Memory", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language").selectOption("en-XA");
    await t.page.getByRole("button", { name: "[Mèmörý stöàrè]", exact: true }).click();
    await t.page.getByRole("heading", { name: "[Èncrýptèd Mèmörý]", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "[Wîpè Mèmörý]", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await t.page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await t.page.getByRole("button", { name: "Memory", exact: true }).click();
    await t.page.getByRole("heading", { name: "Encrypted Memory", exact: true }).waitFor();
    await t.context.close();
  },

  async "display locale changes the idle prompt and restores English"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("heading", { name: "What’s on your mind?", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language").selectOption("en-XA");
    await t.page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await t.page.getByRole("heading", { name: "[Whàt'ś ön ýöür mînd rîght nöw?]", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await t.page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await t.page.getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("heading", { name: "What’s on your mind?", exact: true }).waitFor();
    await t.context.close();
  },

  async "a draft survives going offline and coming back"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByLabel("Command", { exact: true }).fill("keep this draft");
    await t.context.setOffline(true);
    await t.page.getByText("Offline", { exact: true }).waitFor();
    await t.until("offline orb", (v) => v.state === "offline");
    assert.equal(await t.page.getByLabel("Command", { exact: true }).inputValue(), "keep this draft");
    await t.context.setOffline(false);
    await t.page.getByText("Paired", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Command", { exact: true }).inputValue(), "keep this draft");
    await t.context.close();
  },

  async "mode change waits while a command is in flight"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByLabel("Composer mode", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Agent");
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    t.state.next = () => task("flight", "completed", { mode: "agent" });
    await t.page.getByLabel("Command", { exact: true }).fill("open notepad");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(80);
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    assert.equal(await t.page.getByRole("button", { name: "Agent", exact: true }).getAttribute("aria-pressed"), "true");
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Agent");
    await t.page.getByRole("status").filter({ hasText: "Ask applies after this task finishes." }).waitFor();
    assert.equal(t.state.streams.at(-1).mode, "agent");
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    slow.open();
    await t.page.getByRole("button", { name: "Ask", exact: true }).waitFor();
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Composer mode"]')?.textContent === "Ask");
    assert.equal(await t.page.getByRole("button", { name: "Ask", exact: true }).getAttribute("aria-pressed"), "true");
    await t.context.close();
  },

  async "mode change while waiting for approval does not elevate authority"() {
    const t = await open({ a: [review("hold-1")] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Approve plan" }).waitFor();
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    assert.equal(await t.page.getByRole("button", { name: "Agent", exact: true }).getAttribute("aria-pressed"), "true");
    await t.page.getByRole("status").filter({ hasText: "Ask applies after this task finishes." }).waitFor();
    assert.equal(t.state.sent.length, 0);
    t.state.tasks.a = [task("hold-1", "cancelled")];
    t.state.next = () => task("hold-1", "cancelled");
    await t.page.getByRole("button", { name: "Cancel", exact: true }).click();
    await t.page.getByLabel("Refresh").click();
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Composer mode"]')?.textContent === "Ask");
    assert.equal(t.state.sent.some((item) => item[0] === "execute"), false);
    assert.equal(t.state.sent.some((item) => item[0] === "confirm" && item[1].approved !== false), false);
    await t.context.close();
  },

  async "an unavailable mode stays visible with its reason"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [
        { id: "ask", label: "Ask", status: "available", side_effects: "read_only" },
        { id: "plan", label: "Plan", status: "available", side_effects: "proposal_only" },
        { id: "agent", label: "Agent", status: "available", side_effects: "policy_gated" },
        { id: "research", label: "Research", status: "unavailable", side_effects: "read_only_grounded", reason: "Search provider is not configured." },
      ],
      tools: [],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.getByText("Research is unavailable. Search provider is not configured.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Research", exact: true }).isDisabled(), true);
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Ask");
    await t.context.close();
  },

  async "missing provider, device, and search states stay visible"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByText("Search provider status is unavailable.", { exact: true }).waitFor();
    t.state.researchProviders = { general_web_search_enabled: false, active_scope: "allowlisted_sources", limitation_notice: "General web search is not configured." };
    await t.page.getByRole("button", { name: "Agent", exact: true }).click();
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByText("General web search: not configured", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Phones can’t reach this engine yet. Restart it with the --lan option to pair one.", { exact: true }).waitFor();
    await t.page.getByText("No phone or other device is paired.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "composer status shows mode, model, and device near the composer"() {
    const t = await open({ a: [] });
    t.state.providers = { active_provider: "local", active_model: "vayu-local" };
    t.state.devices = [];
    await t.signIn("a");
    const status = t.page.getByLabel("Composer status", { exact: true });
    await status.getByText("Model vayu-local", { exact: false }).waitFor();
    const text = await status.innerText();
    assert.match(text, /Ask|Agent|Plan|Research/);
    assert.match(text, /Model vayu-local/);
    assert.match(text, /PC control off|PC control on|PC control status is unavailable/);
    assert.match(text, /No paired device/);
    t.state.providersFail = true;
    await t.page.getByLabel("Refresh").click();
    await t.page.getByLabel("Composer status", { exact: true }).getByText("Model status unavailable").waitFor();
    await t.context.close();
  },

  async "settings path keeps the current section name on one line"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const current = t.page.locator(".settings-path [aria-current=page]");
    await current.waitFor();
    const box = await current.evaluate((node) => {
      const rect = node.getBoundingClientRect();
      const line = Number.parseFloat(getComputedStyle(node).lineHeight) || rect.height;
      return { text: node.textContent, width: rect.width, height: rect.height, line, clipped: node.scrollWidth > node.clientWidth + 1 };
    });
    assert.equal(box.text, "General");
    assert.equal(box.clipped, false);
    assert.ok(box.height <= box.line + 2, JSON.stringify(box));
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Owner AI Vault", exact: true }).click();
    await t.page.locator(".settings-path [aria-current=page]").filter({ hasText: "Owner AI Vault" }).waitFor();
    const vault = await t.page.locator(".settings-path [aria-current=page]").evaluate((node) => {
      const rect = node.getBoundingClientRect();
      const line = Number.parseFloat(getComputedStyle(node).lineHeight) || rect.height;
      return { text: node.textContent, height: rect.height, line, clipped: node.scrollWidth > node.clientWidth + 1 };
    });
    assert.equal(vault.clipped, false);
    assert.ok(vault.height <= vault.line + 2, JSON.stringify(vault));
    await t.context.close();
  },

  async "settings search finds a field label and hides a secret-looking query"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    const search = t.page.getByLabel("Search settings", { exact: true });
    await search.fill("Display language");
    await t.page.getByRole("button", { name: "General", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Voice", exact: true }).count(), 0);
    await search.fill("no-such-setting");
    await t.page.getByText("No matching settings.", { exact: true }).waitFor();
    const secret = "sk-test-secret-value-123456";
    await search.fill(secret);
    await t.page.getByText("No matching settings.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("navigation").getByText(secret).count(), 0);
    await t.context.close();
  },

  async "a failed read-only task can retry, and a failed action cannot"() {
    const t = await open({
      a: [task("ask-fail", "failed", { mode: "ask", raw_input: "what time is it", normalized_input: "what time is it" })],
    });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Retry", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Branch", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "what time is it");
    t.state.next = () => task("ask-retry", "completed", { mode: "ask", raw_input: "what time is it", normalized_input: "what time is it", summary: "retry finished" });
    await t.page.getByRole("button", { name: "Retry", exact: true }).click();
    await t.page.getByText("retry finished", { exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).mode, "ask");
    await t.context.close();

    const action = await open({
      a: [task("act-fail", "failed", { mode: "agent", raw_input: "open notes", normalized_input: "open notes" })],
    });
    await action.signIn("a");
    await action.page.getByText("Send again only after you review this action.", { exact: true }).waitFor();
    assert.equal(await action.page.getByRole("button", { name: "Retry", exact: true }).count(), 0);
    await action.context.close();
  },

  async "a missing tool grant is named in plain language"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [],
      tools: [
        { id: "files.sandbox", label: "Sandbox notes & files", status: "permission_required", granted: false },
        { id: "calendar.events", label: "Calendar & reminders", status: "permission_required", granted: false },
        { id: "browser.research", label: "Allowlisted browser links", status: "permission_required", granted: false },
      ],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.getByText("Take a note is unavailable. Permission required", { exact: false }).waitFor();
    assert.equal(await t.page.getByText("permission_required", { exact: false }).count(), 0);
    await t.context.close();
  },

  async "a failed capability read stays visible"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "shell", label: "Shell", status: "unavailable", reason: "Not offered." },
        { id: "desktop", label: "Desktop", status: "available", granted: false },
      ],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Notes", { exact: true }).waitFor();
    await t.page.getByText("Granted", { exact: true }).waitFor();
    await t.page.getByText("Unavailable", { exact: true }).waitFor();
    await t.page.getByText("Permission required", { exact: true }).waitFor();
    t.state.capabilitiesFail = true;
    await t.page.getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Capability inventory is unavailable.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "confirmation shows action, target, payload, consequence, and edit"() {
    const t = await open({
      a: [review("confirm-1", 5)],
    });
    t.state.tasks.a[0].normalized_input = "send the note";
    t.state.tasks.a[0].steps = [{
      step_id: "s1",
      proposal: {
        action_type: "send_message",
        target_app: "Mail",
        summary: "Send the note",
        recipient: "Sam",
        parameters: { body: "Meet at 3", api_key: "hidden-secret" },
      },
      decision: { verdict: "require_confirmation", risk_level: "high", reason: "This leaves the device.", rule_id: "r1" },
      status: "pending",
    }];
    await t.signIn("a");
    await t.page.getByText("Action send_message", { exact: true }).waitFor();
    await t.page.getByText("Target Mail", { exact: true }).waitFor();
    await t.page.getByText("Payload body=Meet at 3", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("hidden-secret").count(), 0);
    await t.page.getByText("Consequence: This leaves the device.", { exact: true }).waitFor();
    await t.page.getByText("This sends information outside Vayu.", { exact: true }).waitFor();
    await t.page.getByText("This action will run on desktop.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Edit request", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "send the note");
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await t.context.close();
  },

  async "unavailable suggestions explain the missing capability or permission"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [],
      tools: [
        { id: "notes", label: "Notes", status: "unavailable", reason: "Notes are not configured." },
        { id: "calendar", label: "Calendar", status: "available", granted: true },
        { id: "reminders", label: "Reminders", status: "available", granted: true },
        { id: "search", label: "Search", status: "available", granted: true },
      ],
      speech_languages: [],
    };
    t.state.permissions = [{ permission_id: "calendar.events", title: "Calendar", description: "", scope: "", granted: true }];
    await t.signIn("a");
    await t.page.getByText("Take a note is unavailable. Notes are not configured.", { exact: false }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Take a note", exact: true }).isDisabled(), true);
    await t.page.getByText("Search the web is unavailable.", { exact: false }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Search the web", exact: true }).isDisabled(), true);
    assert.equal(await t.page.getByRole("button", { name: "Plan an event", exact: true }).isDisabled(), false);
    await t.context.close();
  },

  async "user text, assistant output, and tool results stay distinct"() {
    const t = await open({
      a: [task("trace-1", "completed", {
        raw_input: "list notes",
        normalized_input: "list notes",
        summary: "Two notes are saved.",
        steps: [{
          step_id: "s1",
          proposal: { action_type: "list_notes", summary: "List notes" },
          decision: { verdict: "allow", risk_level: "low", reason: "Read only.", rule_id: "r1" },
          status: "succeeded",
          result_summary: "Found 2 notes.",
        }],
      })],
    });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").first();
    await card.getByLabel("Your request", { exact: true }).getByRole("heading", { name: "list notes" }).waitFor();
    await card.getByLabel("Assistant result", { exact: true }).getByText("Two notes are saved.", { exact: true }).waitFor();
    await card.getByLabel("Tool results", { exact: true }).getByText("Found 2 notes.", { exact: false }).waitFor();
    await t.context.close();
  },

  async "model and tool selection keep accessible labels and capability tags"() {
    const t = await open({ a: [] });
    t.state.providers = {
      active_provider: "local",
      active_model: "vayu-local",
      in_cooldown: false,
      cooldown_remaining_seconds: 0,
      latency: { samples: 0, p50_ms: null, p95_ms: null, calls: 0 },
    };
    t.state.capabilities = {
      modes: [{ id: "agent", label: "Agent", status: "available", side_effects: "policy_gated" }],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "shell", label: "Shell", status: "unavailable", reason: "Not offered." },
        { id: "desktop", label: "Desktop", status: "available", granted: false },
      ],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.getByRole("group", { name: "Agent mode", exact: true }).waitFor();
    await t.page.getByLabel("Composer status", { exact: true }).getByText("Model vayu-local", { exact: false }).waitFor();
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "AI", exact: true }).click();
    await t.page.getByText("vayu-local", { exact: false }).waitFor();
    await t.page.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Granted", { exact: true }).waitFor();
    await t.page.getByText("Unavailable", { exact: true }).waitFor();
    await t.page.getByText("Permission required", { exact: true }).waitFor();
    await t.context.close();
  },

  async "planned, confirmed, and executed steps stay in one task sequence"() {
    const t = await open({
      a: [task("seq-1", "planned", {
        normalized_input: "open notes",
        summary: "Open Notes.",
        steps: [{
          step_id: "s1",
          proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
          decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
          status: "pending",
        }],
      })],
    });
    await t.signIn("a");
    await t.page.getByText("require confirmation", { exact: false }).waitFor();
    t.state.tasks.a = [review("seq-1")];
    t.state.tasks.a[0].normalized_input = "open notes";
    t.state.tasks.a[0].steps = [{
      step_id: "s1",
      proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
      decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
      status: "pending",
    }];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByText("Consequence: Needs a look.", { exact: true }).waitFor();
    t.state.tasks.a = [task("seq-1", "completed", {
      normalized_input: "open notes",
      summary: "Notes is open.",
      steps: [{
        step_id: "s1",
        proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
        decision: { verdict: "allow", risk_level: "low", reason: "Opened.", rule_id: "r1" },
        status: "succeeded",
        result_summary: "Notes opened.",
      }],
    })];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByLabel("Tool results", { exact: true }).getByText("Notes opened.", { exact: false }).waitFor();
    await t.context.close();
  },

  async "stop stays available and edit returns the running request"() {
    const t = await open({
      a: [task("run-1", "executing", { normalized_input: "open notes", summary: "Opening Notes." })],
    });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Stop", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Edit", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "open notes");
    await t.context.close();
  },

  async "a failed request keeps the drafted command"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.streamFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keep this failed draft");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keep this failed draft");
    await t.context.close();
  },

  async "failed device and diagnostics reads stay visible"() {
    const t = await open({ a: [] });
    t.state.devicesFail = true;
    t.state.diagnosticsFail = true;
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Paired device list is unavailable.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("No phone or other device is paired.", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "About", exact: true }).click();
    await t.page.getByText("Diagnostics are unavailable.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "keyboard shortcuts submit, insert a newline, and stay discoverable"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByText("Enter · Shift+Enter newline · Ctrl/⌘K · Shift+P", { exact: true }).waitFor();
    const box = t.page.getByRole("textbox", { name: "Command", exact: true });
    await box.click();
    await box.pressSequentially("line one");
    await box.press("Shift+Enter");
    await box.pressSequentially("line two");
    assert.equal(await box.inputValue(), "line one\nline two");
    assert.equal(t.state.calls.filter((c) => c === "POST /commands/stream").length, 0);
    t.state.next = () => task("sent-enter", "completed", { normalized_input: "line one\nline two", summary: "Saved both lines." });
    await box.press("Enter");
    await t.page.getByRole("heading", { name: "line one\nline two" }).waitFor();
    assert.equal(t.state.calls.filter((c) => c === "POST /commands/stream").length, 1);
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Accessibility", exact: true }).click();
    await t.page.getByText("Ctrl / ⌘ K", { exact: false }).waitFor();
    await t.page.getByText("Shift + Enter", { exact: false }).waitFor();
    await t.page.keyboard.press("Control+K");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.waitForTimeout(80);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Command");
    await t.page.keyboard.press("Control+Shift+P");
    await t.page.getByRole("dialog", { name: "Command palette" }).waitFor();
    await t.page.getByRole("searchbox", { name: "Filter commands", exact: true }).waitFor();
    await t.context.close();
  },

  async "a finished task keeps a completed status"() {
    const t = await open({
      a: [
        task("live-1", "executing", { normalized_input: "open notepad", summary: "Opening Notepad." }),
        task("done-1", "completed", { normalized_input: "list notes", summary: "Two notes are saved." }),
      ],
    });
    await t.signIn("a");
    const done = t.page.locator("article.task-card").filter({ hasText: "list notes" });
    const live = t.page.locator("article.task-card").filter({ hasText: "open notepad" });
    await done.getByText("completed", { exact: true }).waitFor();
    await live.getByText("executing", { exact: true }).waitFor();
    assert.equal(await done.getByRole("button", { name: "Stop", exact: true }).count(), 0);
    assert.equal(await live.getByRole("button", { name: "Stop", exact: true }).count(), 1);
    await t.page.getByLabel("Filter tasks by status").selectOption("completed");
    await done.getByText("completed", { exact: true }).waitFor();
    assert.equal(await live.count(), 0);
    await t.page.getByLabel("Filter tasks by status").selectOption("active");
    await live.getByRole("button", { name: "Stop", exact: true }).waitFor();
    assert.equal(await done.count(), 0);
    await t.context.close();
  },

  async "page and scroll stay put while a live task updates"() {
    const rows = Array.from({ length: 12 }, (_, i) =>
      task(`hist-${i}`, "completed", { normalized_input: `saved note ${i}`, summary: `Note ${i} is saved.` }),
    );
    const t = await open({
      a: [task("live-scroll", "executing", { normalized_input: "open notepad", summary: "Opening Notepad." }), ...rows],
    });
    await t.page.setViewportSize({ width: 900, height: 560 });
    await t.signIn("a");
    const scroll = () =>
      t.page.evaluate(() => {
        const root = document.scrollingElement || document.documentElement;
        return { y: root.scrollTop || window.scrollY, height: root.scrollHeight, view: root.clientHeight };
      });
    await t.page.evaluate(() => {
      const root = document.scrollingElement || document.documentElement;
      root.scrollTop = 480;
      window.scrollTo(0, 480);
    });
    const before = await scroll();
    assert.ok(before.y > 200, `conversation did not scroll: ${JSON.stringify(before)}`);
    t.state.tasks.a = [task("live-scroll", "completed", { normalized_input: "open notepad", summary: "Notepad is open." }), ...rows];
    const card = t.page.locator("article.task-card").filter({ hasText: "open notepad" });
    await t.page.clock.runFor(2000);
    await card.getByText("completed", { exact: true }).waitFor({ timeout: 4000 });
    assert.equal(await t.page.getByRole("button", { name: "Assistant", exact: true }).getAttribute("aria-current"), "page");
    const after = await scroll();
    assert.ok(Math.abs(after.y - before.y) < 48, `scroll moved from ${before.y} to ${after.y}`);
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Accessibility", exact: true }).waitFor();
    t.state.tasks.a = [
      task("live-scroll", "completed", { normalized_input: "open notepad", summary: "Notepad is still open." }),
      ...rows,
    ];
    await t.page.clock.runFor(2000);
    await t.page.getByRole("button", { name: "Accessibility", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).getAttribute("aria-current"), "page");
    await t.page.getByRole("button", { name: "Assistant", exact: true }).click();
    await card.getByText("Notepad is still open.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "the workspace keeps history, settings, devices, and permissions reachable"() {
    const t = await open({ a: [task("hist-1", "completed", { normalized_input: "list notes", summary: "Two notes are saved." })] });
    t.state.capabilities = {
      modes: [],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "calendar", label: "Calendar", status: "available", granted: true },
        { id: "reminders", label: "Reminders", status: "available", granted: true },
        { id: "search", label: "Search", status: "available", granted: true },
        { id: "browser.research", label: "Research", status: "available", granted: true },
      ],
      speech_languages: [],
    };
    t.state.permissions = [
      { permission_id: "calendar.events", title: "Calendar", description: "", scope: "", granted: true },
      { permission_id: "browser.research", title: "Research", description: "", scope: "", granted: true },
    ];
    await t.signIn("a");
    await t.page.getByRole("heading", { name: "Conversation", exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "list notes" }).waitFor();
    await t.page.getByRole("button", { name: "Take a note", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Write note ");
    assert.equal(await t.page.getByText("VOICE ASSISTANT", { exact: true }).count(), 1);
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("heading", { name: "Settings", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "Conversation", exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByRole("heading", { name: "Tools & paired devices", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Permissions", exact: true }).click();
    await t.page.getByRole("heading", { name: "Security & Granular Permissions", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("heading", { name: "Conversation", exact: true }).waitFor();
    await t.context.close();
  },

  async "nested settings offer a predictable way back"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Accessibility", exact: true }).click();
    const path = t.page.getByRole("navigation", { name: "Settings path" });
    await path.getByText("Accessibility", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Back to settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Back to Assistant", exact: true }).waitFor();
    await path.getByText("General", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Owner AI Vault", exact: true }).click();
    await t.page.getByRole("heading", { name: "Owner AI Vault", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Back to settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Back to Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.context.close();
  },

  async "narrow composer keeps the command field and attach control usable"() {
    const t = await open({ a: [] });
    await t.page.setViewportSize({ width: 390, height: 844 });
    await t.signIn("a");
    const command = t.page.getByRole("textbox", { name: "Command", exact: true });
    await command.waitFor();
    const field = await command.evaluate((node) => {
      const rect = node.getBoundingClientRect();
      return {
        width: rect.width,
        placeholder: node.getAttribute("placeholder"),
        clipped: node.scrollWidth > node.clientWidth + 1,
      };
    });
    assert.equal(field.placeholder, "Type a command");
    assert.equal(field.clipped, false);
    assert.ok(field.width >= 140, JSON.stringify(field));
    const attach = await t.page.locator("label.attach input[type=file]").evaluate((node) => {
      const rect = node.getBoundingClientRect();
      return { width: rect.width, clipped: node.scrollWidth > node.clientWidth + 1 };
    });
    assert.ok(attach.width >= 96, JSON.stringify(attach));
    const send = await t.page.getByRole("button", { name: "Send", exact: true }).boundingBox();
    const commandBox = await command.boundingBox();
    assert.ok(send && commandBox && Math.abs(send.y - commandBox.y) < 12, JSON.stringify({ send, commandBox }));
    if (await t.page.locator(".orb-root").count()) {
      const orb = await t.page.locator(".orb-root").boundingBox();
      const covered = Boolean(orb && send && !(send.x + send.width <= orb.x || send.x >= orb.x + orb.width || send.y + send.height <= orb.y || send.y >= orb.y + orb.height));
      assert.equal(covered, false, JSON.stringify({ send, orb }));
    }
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Agent");
    const modeLine = await t.page.locator(".hero").innerText();
    assert.equal(modeLine.includes("AgentAgent"), false);
    const overflow = await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert.ok(overflow <= 1, `overflow ${overflow}`);
    await t.context.close();
  },

  async "narrow navigation keeps all six destinations reachable"() {
    const t = await open({ a: [] });
    await t.page.setViewportSize({ width: 390, height: 844 });
    await t.signIn("a");
    for (const name of ["Assistant", "Inspector", "Activity", "Memory", "Permissions", "Settings"]) {
      const button = t.page.getByRole("button", { name, exact: true });
      await button.waitFor();
      const box = await button.boundingBox();
      assert.ok(box && box.height >= 44 && box.width >= 44, `${name} target ${JSON.stringify(box)}`);
    }
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Back to Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.context.close();
  },

  async "header actions keep visible labels and drafts follow the storage preference"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    for (const name of ["Open command palette", "Toggle floating orb", "Refresh", "Switch theme", "Disconnect"]) {
      const button = t.page.getByRole("button", { name, exact: true });
      await button.waitFor();
      assert.match(await button.innerText(), new RegExp(name));
    }
    await t.page.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByLabel("Keep drafts on error").uncheck();
    await t.page.getByRole("button", { name: "Assistant", exact: true }).click();
    t.state.streamFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("secret draft must not stay");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");
    const stored = await t.page.evaluate(() => JSON.stringify({ local: { ...localStorage }, session: { ...sessionStorage } }));
    assert.doesNotMatch(stored, /secret draft must not stay/);
    await t.context.close();
  },

  async "an attached file is inspected without sending its contents"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    const chooser = t.page.getByLabel("Attach file", { exact: true });
    await chooser.setInputFiles({
      name: "notes.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("private attachment body"),
    });
    await t.page.getByText("notes.txt · Attachment checked in the local sandbox. File contents were not sent.", { exact: true }).waitFor();
    assert.equal(t.state.attachment.filename, "notes.txt");
    assert.equal(t.state.attachment.size_bytes, 23);
    assert.equal(JSON.stringify(t.state.attachment).includes("private attachment body"), false);
    const stored = await t.page.evaluate(() => JSON.stringify({ local: { ...localStorage }, session: { ...sessionStorage } }));
    assert.doesNotMatch(stored, /private attachment body/);
    await t.page.getByRole("button", { name: "Remove attachment", exact: true }).click();
    assert.equal(await t.page.getByText("notes.txt", { exact: false }).count(), 0);
    await chooser.setInputFiles({
      name: "huge.txt",
      mimeType: "text/plain",
      buffer: Buffer.alloc(5 * 1024 * 1024 + 1),
    });
    await t.page.getByText("Attachment is larger than 5 MB.", { exact: true }).waitFor();
    assert.equal(t.state.attachment.filename, "notes.txt");
    await t.context.close();
  },

  async "editing a recognized correction does not send the old text"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Listening", { exact: true }).first().waitFor();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list calender notes" }], { isFinal: true })],
      });
    });
    const box = t.page.getByRole("textbox", { name: "Command", exact: true });
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Command"]')?.value === "list calender notes");
    await t.page.getByText("Final recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(t.state.calls.filter((c) => c === "POST /commands/stream").length, 0);
    const finish = t.page.getByRole("button", { name: "Finish dictation", exact: true });
    if (await finish.isVisible()) await finish.click();
    await box.fill("list calendar notes");
    await t.page.evaluate(() => {
      window.__rec.onresult?.({
        results: [Object.assign([{ transcript: "list calender notes" }], { isFinal: true })],
      });
    });
    assert.equal(await box.inputValue(), "list calendar notes");
    t.state.next = () => task("corrected", "completed", { normalized_input: "list calendar notes", summary: "Two notes are saved." });
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "list calendar notes" }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.text, "list calendar notes");
    await t.context.close();
  },

  async "streamed progress stays visible without jumping a scrolled conversation"() {
    const rows = Array.from({ length: 12 }, (_, i) =>
      task(`stream-hist-${i}`, "completed", { normalized_input: `saved note ${i}`, summary: `Note ${i} is saved.` }),
    );
    const t = await open({ a: rows });
    await t.page.setViewportSize({ width: 900, height: 560 });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    await t.page.evaluate(() => window.scrollTo(0, 420));
    const before = await t.page.evaluate(() => window.scrollY);
    assert.ok(before > 200, `conversation did not scroll: ${before}`);
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    t.state.streamPhase = "Thinking";
    t.state.next = () => task("stream-done", "completed", { normalized_input: "list notes", summary: "Two notes are saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "Thinking", exact: true }).waitFor();
    const during = await t.page.evaluate(() => window.scrollY);
    assert.ok(Math.abs(during - before) < 48, `scroll moved during stream from ${before} to ${during}`);
    slow.open();
    await t.page.getByRole("heading", { name: "list notes" }).waitFor();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    const after = await t.page.evaluate(() => window.scrollY);
    assert.ok(Math.abs(after - before) < 80, `scroll moved after stream from ${before} to ${after}`);
    await t.context.close();
  },

  async "a streamed phase arrives before the final task and scroll stays put"() {
    const rows = Array.from({ length: 12 }, (_, i) =>
      task(`phase-hist-${i}`, "completed", { normalized_input: `saved note ${i}`, summary: `Note ${i} is saved.` }),
    );
    const t = await open({ a: rows });
    await t.page.setViewportSize({ width: 900, height: 560 });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    await t.page.evaluate(() => window.scrollTo(0, 420));
    const before = await t.page.evaluate(() => window.scrollY);
    assert.ok(before > 200, `conversation did not scroll: ${before}`);
    t.state.streamPartial = true;
    t.state.streamPhase = "Executing";
    t.state.next = () => task("phase-done", "completed", { mode: "ask", normalized_input: "list notes", summary: "Two notes are saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "Executing", exact: true }).waitFor();
    assert.equal(await t.page.getByText("Two notes are saved.", { exact: true }).count(), 0);
    const during = await t.page.evaluate(() => window.scrollY);
    assert.ok(Math.abs(during - before) < 48, `scroll moved during the streamed phase from ${before} to ${during}`);
    partial.gate.open();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    const after = await t.page.evaluate(() => window.scrollY);
    assert.ok(Math.abs(after - before) < 80, `scroll moved after the streamed task from ${before} to ${after}`);
    await t.context.close();
  },

  async "task output text can be selected"() {
    const t = await open({
      a: [task("select-1", "completed", { normalized_input: "list notes", summary: "Two notes are saved." })],
    });
    await t.signIn("a");
    const selected = await t.page.evaluate(() => {
      const node = [...document.querySelectorAll("article.task-card p")].find((item) => item.textContent === "Two notes are saved.");
      if (!node) return "";
      const range = document.createRange();
      range.selectNodeContents(node);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      return selection.toString();
    });
    assert.equal(selected, "Two notes are saved.");
    await t.context.close();
  },

  async "Ask and Plan stay distinct in the composer and on the task"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    await t.page.getByText("Read-only answers", { exact: true }).waitFor();
    t.state.next = () => task("ask-1", "completed", { mode: "ask", normalized_input: "what is saved", summary: "Two notes are saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("what is saved");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const askCard = t.page.locator("article.task-card").filter({ hasText: "what is saved" });
    await askCard.getByText("Ask", { exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.mode, "ask");
    assert.equal(await askCard.getByRole("button", { name: "Approve plan", exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Plan", exact: true }).click();
    await t.page.getByText("Proposal only · no mutation", { exact: true }).waitFor();
    t.state.next = () => task("plan-1", "planned", {
      mode: "plan",
      normalized_input: "draft a visit",
      summary: "A visit is proposed.",
      steps: [{
        step_id: "s1",
        status: "pending",
        proposal: { action_type: "calendar", summary: "Propose a visit" },
        decision: { verdict: "allow", risk_level: "low", reason: "Proposal only", rule_id: "plan" },
      }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("draft a visit");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const planCard = t.page.locator("article.task-card").filter({ hasText: "draft a visit" });
    await planCard.getByText("Plan", { exact: true }).waitFor();
    await planCard.getByRole("button", { name: "Run in Agent mode", exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.mode, "plan");
    assert.equal(t.state.sent.some((item) => item[0] === "execute"), false);
    await t.context.close();
  },

  async "Agent stays behind confirmation and does not raise a lower mode"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByText("Policy-gated actions", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Agent");
    t.state.next = () => task("agent-1", "awaiting_confirmation", {
      mode: "agent",
      normalized_input: "open notes",
      summary: "Open Notes needs a look.",
      approval_id: "apr_agent-1",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
      steps: [{
        step_id: "s1",
        status: "pending",
        proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
        decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
      }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const agentCard = t.page.locator("article.task-card").filter({ hasText: "open notes" });
    await agentCard.getByText("Agent", { exact: true }).waitFor();
    await agentCard.getByText("Consequence: Needs a look.", { exact: true }).waitFor();
    await t.page.getByRole("dialog", { name: "Approval required" }).getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.mode, "agent");
    assert.equal(t.state.sent.some((item) => item[0] === "confirm" || item[0] === "execute"), false);
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    await t.page.getByRole("status").filter({ hasText: "Ask applies after this task finishes." }).waitFor();
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Agent");
    t.state.tasks.a = [task("agent-1", "cancelled", { mode: "agent", normalized_input: "open notes" })];
    t.state.next = () => task("agent-1", "cancelled", { mode: "agent" });
    await t.page.getByRole("dialog", { name: "Approval required" }).getByRole("button", { name: "Cancel", exact: true }).click();
    await t.page.getByLabel("Refresh").click();
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Composer mode"]')?.textContent === "Ask");
    t.state.next = () => task("raised-1", "awaiting_confirmation", {
      mode: "agent",
      normalized_input: "what is saved",
      summary: "A raised result.",
      approval_id: "apr_raised-1",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
      steps: [{ step_id: "s1", status: "pending" }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("what is saved");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("The result used Agent. Your selected mode stayed Ask.", { exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.mode, "ask");
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Ask");
    assert.equal(t.state.sent.some((item) => item[0] === "confirm" && item[1]?.approved !== false), false);
    const raised = t.page.locator("article.task-card").filter({ hasText: "what is saved" });
    await t.page.getByRole("dialog", { name: "Approval required" }).getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    await raised.getByText("No tool result yet.", { exact: false }).first().waitFor();
    await t.context.close();
  },

  async "task steps keep backend ids, states, and an unfinished result"() {
    const t = await open({
      a: [
        task("tsk_live", "executing", {
          normalized_input: "open notes",
          summary: "Opening Notes.",
          created_at: "2026-12-30T10:00:00Z",
          updated_at: "2026-12-30T10:00:04Z",
          steps: [
            { step_id: "stp_wait", status: "pending", proposal: { action_type: "open_app", summary: "Open Notes" }, decision: { verdict: "allow", risk_level: "low", reason: "Queued.", rule_id: "r1" } },
            { step_id: "stp_run", status: "running", proposal: { action_type: "open_app", summary: "Open Notes" }, decision: { verdict: "allow", risk_level: "low", reason: "Running.", rule_id: "r1" } },
          ],
        }),
        task("tsk_states", "failed", {
          normalized_input: "save the note",
          summary: "The note did not finish.",
          steps: [
            { step_id: "stp_ok", status: "completed", proposal: { action_type: "create_note", summary: "Save" }, decision: { verdict: "allow", risk_level: "low", reason: "Saved.", rule_id: "r1" }, result_summary: "Saved." },
            { step_id: "stp_fail", status: "failed", proposal: { action_type: "create_note", summary: "Save" }, decision: { verdict: "allow", risk_level: "low", reason: "Failed.", rule_id: "r1" } },
            { step_id: "stp_cancel", status: "cancelled", proposal: { action_type: "create_note", summary: "Save" }, decision: { verdict: "allow", risk_level: "low", reason: "Stopped.", rule_id: "r1" } },
            { step_id: "stp_skip", status: "skipped", proposal: { action_type: "create_note", summary: "Save" }, decision: { verdict: "allow", risk_level: "low", reason: "Skipped.", rule_id: "r1" } },
            { step_id: "stp_unsure", status: "uncertain", proposal: { action_type: "create_note", summary: "Save" }, decision: { verdict: "allow", risk_level: "low", reason: "Unknown.", rule_id: "r1" } },
          ],
        }),
        task("tsk_early", "completed", {
          normalized_input: "queue the visit",
          summary: "The visit looks done.",
          steps: [
            { step_id: "stp_queued", status: "pending", proposal: { action_type: "calendar", summary: "Queue visit" }, decision: { verdict: "allow", risk_level: "low", reason: "Queued.", rule_id: "r1" } },
          ],
        }),
      ],
    });
    await t.signIn("a");
    const live = t.page.locator("article.task-card").filter({ hasText: "open notes" });
    await live.getByText("tsk_live", { exact: true }).waitFor();
    await live.locator('time[datetime="2026-12-30T10:00:00Z"]').waitFor();
    await live.locator('time[datetime="2026-12-30T10:00:04Z"]').waitFor();
    await live.getByText("stp_wait", { exact: true }).waitFor();
    await live.getByText("stp_run", { exact: true }).waitFor();
    await live.getByText("Pending", { exact: true }).waitFor();
    await live.getByText("In progress", { exact: true }).waitFor();
    assert.equal(await live.locator(".status-label").innerText(), "executing");
    assert.equal(await live.getByText("completed", { exact: true }).count(), 0);
    const states = t.page.locator("article.task-card").filter({ hasText: "save the note" });
    for (const label of ["Succeeded", "Failed", "Canceled", "Skipped", "Uncertain"]) {
      await states.getByText(label, { exact: true }).first().waitFor();
    }
    const early = t.page.locator("article.task-card").filter({ hasText: "queue the visit" });
    await early.getByText("This result is not complete. A step is still pending, in progress, or uncertain.", { exact: true }).waitFor();
    assert.equal(await early.locator(".status-label").innerText(), "uncertain");
    assert.equal(await early.getByText("completed", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "elapsed time, hidden secrets, and step details stay distinct"() {
    const t = await open({
      a: [task("tsk_elapsed", "completed", {
        normalized_input: "save the note",
        summary: "Saved the note. token=super-secret-value",
        elapsed_ms: 42.5,
        steps: [{
          step_id: "stp_save",
          status: "completed",
          proposal: { action_type: "create_note", summary: "Save the note", parameters: { title: "Visit", token: "super-secret-value" } },
          decision: { verdict: "allow", risk_level: "low", reason: "Saved.", rule_id: "rule-save" },
          result_summary: "Saved. password=hunter2",
        }],
      })],
    });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").filter({ hasText: "save the note" });
    await card.getByText("Elapsed 42.5 ms", { exact: true }).waitFor();
    assert.equal(await card.getByText("estimate", { exact: false }).count(), 0);
    await card.getByText("Saved the note. token=[hidden]", { exact: true }).waitFor();
    await card.getByText("Saved. password=[hidden]", { exact: false }).waitFor();
    assert.equal(await card.getByText("super-secret-value", { exact: false }).count(), 0);
    assert.equal(await card.getByText("hunter2", { exact: false }).count(), 0);
    const details = card.getByRole("button", { name: "Steps (1)", exact: true });
    if (await details.getAttribute("aria-expanded") === "true") await details.click();
    assert.equal(await card.getByText("Rule: rule-save", { exact: false }).count(), 0);
    await details.click();
    await card.getByText("Rule: rule-save", { exact: false }).waitFor();
    await card.getByText("Saved. password=[hidden]", { exact: false }).first().waitFor();
    await t.context.close();
  },

  async "task history stays visible across a transient disconnect"() {
    const t = await open({
      a: [task("tsk_keep", "completed", { normalized_input: "list notes", summary: "Two notes are saved." })],
    });
    await t.signIn("a");
    await t.page.getByRole("heading", { name: "list notes" }).waitFor();
    await t.context.setOffline(true);
    await t.page.getByText("Offline", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "list notes" }).waitFor();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    await t.context.setOffline(false);
    await t.page.getByText("Paired", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "list notes" }).waitFor();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "a finished result shows its verification evidence"() {
    const t = await open({
      a: [task("tsk_checked", "uncertain", {
        normalized_input: "place the window",
        summary: "The move is uncertain.",
        steps: [{
          step_id: "stp_place",
          status: "uncertain",
          proposal: { action_type: "place_window", summary: "Place the window" },
          decision: { verdict: "allow", risk_level: "low", reason: "Unknown.", rule_id: "r1" },
        }],
      })],
    });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Verify current state", exact: true }).waitFor();
    t.state.next = () => task("tsk_checked", "completed", {
      normalized_input: "place the window",
      summary: "The window is in place.",
      steps: [{
        step_id: "stp_place",
        status: "completed",
        proposal: { action_type: "place_window", summary: "Place the window" },
        decision: { verdict: "allow", risk_level: "low", reason: "Seen.", rule_id: "r1" },
        result_summary: "The window is in place.",
        audit_entry_id: "aud_place_1",
      }],
    });
    await t.page.getByRole("button", { name: "Verify current state", exact: true }).click();
    const card = t.page.locator("article.task-card").filter({ hasText: "place the window" });
    await card.getByText("The window is in place.", { exact: true }).first().waitFor();
    await card.getByText("Evidence aud_place_1", { exact: true }).waitFor();
    assert.equal(t.state.sent.at(-1)[0], "verify");
    await t.context.close();
  },

  async "approval stays deliberate, bound, and unavailable after expiry"() {
    const live = review("bind-1", 5);
    live.normalized_input = "open notes";
    live.steps = [{
      step_id: "s1",
      proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
      decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
      status: "pending",
    }];
    const t = await open({ a: [live] });
    await t.signIn("a");
    const approve = t.page.getByRole("button", { name: "Approve plan", exact: true });
    await approve.waitFor();
    assert.equal(await approve.evaluate((node) => node === document.activeElement), false);
    await t.page.keyboard.press("Enter");
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.some((item) => item[0] === "confirm"), false);
    t.state.next = () => task("bind-1", "completed", { normalized_input: "open notes" });
    await approve.click();
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.at(-1)[0], "confirm");
    assert.equal(t.state.sent.at(-1)[1].approved, true);
    assert.equal(t.state.sent.at(-1)[1].approval_id, "apr_bind-1");
    assert.equal(t.state.sent.at(-1)[1].approval_digest, "d");
    assert.equal(t.state.sent.at(-1)[1].plan_version, 1);
    await t.context.close();

    const expired = review("old-1", 5);
    expired.normalized_input = "open notes";
    expired.approval_expires_at = "2020-01-01T00:00:00Z";
    expired.steps = live.steps;
    const stale = await open({ a: [expired] });
    await stale.signIn("a");
    await stale.page.getByText("This approval expired. Ask again before approving.", { exact: true }).waitFor();
    assert.equal(await stale.page.getByRole("button", { name: "Approve plan", exact: true }).isDisabled(), true);
    assert.equal(stale.state.sent.some((item) => item[0] === "confirm"), false);
    await stale.context.close();

    const unbound = review("loose-1", 5);
    unbound.normalized_input = "open notes";
    unbound.approval_digest = null;
    unbound.steps = live.steps;
    const loose = await open({ a: [unbound] });
    await loose.signIn("a");
    await loose.page.getByText("This approval is missing its binding. Ask again before approving.", { exact: true }).waitFor();
    assert.equal(await loose.page.getByRole("button", { name: "Approve plan", exact: true }).isDisabled(), true);
    assert.equal(loose.state.sent.some((item) => item[0] === "confirm"), false);
    await loose.context.close();
  },

  async "a recipient edit invalidates the previous approval"() {
    const waiting = review("edit-1", 5);
    waiting.normalized_input = "send the note";
    waiting.plan_version = 1;
    waiting.steps = [{
      step_id: "s1",
      proposal: {
        action_type: "send_message",
        target_app: "Mail",
        summary: "Send the note",
        recipient: "Sam",
        parameters: { body: "Meet at 3" },
      },
      decision: { verdict: "require_confirmation", risk_level: "high", reason: "This leaves the device.", rule_id: "r1" },
      status: "pending",
    }];
    const t = await open({ a: [waiting] });
    await t.signIn("a");
    await t.page.getByText("Recipient: Sam", { exact: false }).waitFor();
    await t.page.getByRole("button", { name: "Edit target", exact: true }).click();
    await t.page.getByLabel("Updated recipient", { exact: true }).fill("Alex");
    const updated = review("edit-1", 5);
    updated.normalized_input = "send the note";
    updated.plan_version = 1;
    updated.approval_digest = "d";
    updated.steps = [{
      ...waiting.steps[0],
      proposal: { ...waiting.steps[0].proposal, recipient: "Alex" },
    }];
    t.state.next = () => updated;
    t.state.tasks.a = [updated];
    await t.page.getByRole("button", { name: "Update & re-verify", exact: true }).click();
    await t.page.getByText("The previous approval no longer applies. Review the updated request.", { exact: true }).waitFor();
    await t.page.getByText("Recipient: Alex", { exact: false }).waitFor();
    assert.equal(t.state.sent.at(-1)[0], "plan");
    assert.equal(t.state.sent.at(-1)[1].recipient, "Alex");
    assert.equal(t.state.sent.some((item) => item[0] === "confirm"), false);
    await t.context.close();
  },

  async "activity records the decision and hides a secret"() {
    const t = await open({ a: [] });
    t.state.audit = [{
      entry_id: "aud_1",
      timestamp: "2026-12-30T10:00:00Z",
      device: "desktop",
      action_type: "open_app",
      summary: "Opened Notes. token=super-secret-value",
      verdict: "allow",
      risk_level: "low",
      outcome: "approved",
      reason: "User approved. password=hunter2",
      reversible: false,
    }];
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Activity", exact: true }).click();
    await t.page.getByText("approved", { exact: true }).waitFor();
    await t.page.getByText("Opened Notes. token=[hidden]", { exact: true }).waitFor();
    await t.page.getByText("open_app · allow · User approved. password=[hidden] · desktop", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("super-secret-value", { exact: false }).count(), 0);
    assert.equal(await t.page.getByText("hunter2", { exact: false }).count(), 0);
    await t.context.close();
  },

  async "settings stay grouped, persist, and reset only appearance"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const sections = t.page.getByRole("navigation", { name: "Settings sections" });
    await sections.getByRole("button", { name: "AI", exact: true }).click();
    await t.page.getByText("Provider status is unavailable.", { exact: true }).waitFor();
    for (const name of ["General", "Voice", "Appearance", "Floating assistant", "AI", "Tools & devices", "Privacy", "Accessibility", "About"]) {
      const section = sections.getByRole("button", { name, exact: true });
      await section.click();
      assert.equal(await section.getAttribute("aria-current"), "true");
    }
    await sections.getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("Default mode", { exact: true }).selectOption("ask");
    await sections.getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("dark");
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const again = t.page.getByRole("navigation", { name: "Settings sections" });
    await again.getByRole("button", { name: "General", exact: true }).click();
    assert.equal(await t.page.getByLabel("Default mode", { exact: true }).inputValue(), "ask");
    await again.getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "dark");
    await t.page.getByRole("button", { name: "Reset appearance only", exact: true }).click();
    await t.page.getByText("Appearance reset. Privacy, voice, and permissions unchanged.", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "system");
    await again.getByRole("button", { name: "General", exact: true }).click();
    assert.equal(await t.page.getByLabel("Default mode", { exact: true }).inputValue(), "ask");
    await t.context.close();
  },

  async "settings explain scope, apply immediately, and keep older values"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [],
      tools: [{ id: "calendar", label: "Calendar", status: "unavailable", reason: "Calendar is not connected on this engine.", granted: false }],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const sections = t.page.getByRole("navigation", { name: "Settings sections" });
    await t.page.getByText("These preferences stay on this device. Account memory is separate.", { exact: true }).waitFor();
    for (const name of ["General", "Voice", "Appearance", "Floating assistant", "Privacy", "Accessibility"]) {
      await sections.getByRole("button", { name, exact: true }).click();
      const rows = t.page.locator(".settings-panel .setting-row");
      const count = await rows.count();
      assert.ok(count > 0, name);
      for (let i = 0; i < count; i++) {
        const row = rows.nth(i);
        assert.ok((await row.locator("strong").innerText()).trim(), name);
        assert.ok((await row.locator(".vayu-muted").first().innerText()).trim(), name);
        assert.ok(await row.locator("input, select, button").count(), name);
      }
    }
    await sections.getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "system");
    await t.page.getByText("Persists per device. System follows OS changes live.", { exact: true }).waitFor();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("dark");
    assert.equal(await t.page.locator(".shell").getAttribute("data-dark"), "true");
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("light");
    assert.equal(await t.page.locator(".shell").getAttribute("data-dark"), "false");
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    assert.equal(await t.page.locator(".shell").getAttribute("data-text-scale"), "130");
    await t.page.getByLabel("Density", { exact: true }).selectOption("compact");
    assert.equal(await t.page.locator(".shell").getAttribute("data-density"), "compact");
    await sections.getByRole("button", { name: "Voice", exact: true }).click();
    const output = t.page.getByLabel("Output device", { exact: true });
    await output.waitFor();
    if (await output.isDisabled()) {
      await t.page.getByText("Browser does not expose output device switching.", { exact: true }).waitFor();
    }
    await sections.getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Calendar is not connected on this engine.", { exact: true }).waitFor();
    await t.page.getByText("Unavailable", { exact: true }).waitFor();
    await sections.getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByText("Durable memory is an account setting. It is not stored only on this device.", { exact: true }).waitFor();
    await t.page.getByText("Opt out of optional telemetry", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Telemetry opt-out", { exact: true }).isChecked(), true);
    await t.page.getByText("Opt-out is on by default. Only local redacted diagnostics run.", { exact: true }).waitFor();
    await t.page.getByLabel("Enable durable memory", { exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "memory"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "memory"), ["memory", { enabled: false }]);
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Enable durable memory"]')?.checked === false);
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.equal(stored.includes("memory"), false);
    assert.match(stored, /"theme":"light"/);
    await t.page.evaluate(() => {
      localStorage.setItem("vayu.settings.v1", JSON.stringify({ theme: "dark", defaultMode: "plan", textScale: 999, legacyFlag: true }));
    });
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    assert.equal(await t.page.getByLabel("Default mode", { exact: true }).inputValue(), "plan");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "dark");
    assert.equal(await t.page.getByLabel("Text scale", { exact: true }).inputValue(), "100");
    assert.equal(await t.page.locator(".shell").getAttribute("data-text-scale"), "100");
    await t.context.close();
  },

  async "each displayed settings toggle changes actual behavior"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const sections = t.page.getByRole("navigation", { name: "Settings sections" });
    const shown = [];
    for (const name of ["General", "Voice", "Appearance", "Floating assistant", "Privacy", "Accessibility"]) {
      await sections.getByRole("button", { name, exact: true }).click();
      shown.push(...await t.page.locator(".settings-panel input[type=checkbox]").evaluateAll((nodes) => nodes.map((node) => node.getAttribute("aria-label"))));
    }
    assert.deepEqual(shown, [
      "RTL layout",
      "Mute voice",
      "Hands-free opt-in",
      "Noise suppression",
      "High contrast",
      "Reduced motion",
      "Show floating orb",
      "Always on top",
      "Enable durable memory",
      "Telemetry opt-out",
      "Notify me about task updates",
      "Keep drafts on error",
      "Do not disturb",
      "Mute completion notices",
      "Mute blocker notices",
      "Mute decision notices",
      "Mute failure notices",
      "Accessibility high contrast",
      "Accessibility reduced motion",
    ]);

    await sections.getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("RTL layout", { exact: true }).click();
    assert.equal(await t.page.evaluate(() => document.documentElement.dir), "rtl");
    await t.page.getByLabel("RTL layout", { exact: true }).click();
    assert.equal(await t.page.evaluate(() => document.documentElement.dir), "ltr");

    await sections.getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Mute voice", { exact: true }).click();
    await t.page.getByRole("button", { name: "Test mic", exact: true }).click();
    await t.page.getByText("Open Vayu and unmute the microphone before testing.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByText("Microphone and playback are muted.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await sections.getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Mute voice", { exact: true }).click();

    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor({ state: "hidden" }).catch(() => {});
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Listening", { exact: true }).first().waitFor();
    assert.equal(await t.page.getByText("Hands-free microphone is on.", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await sections.getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Hands-free opt-in", { exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Hands-free microphone is on.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await sections.getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.evaluate(() => {
      const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      navigator.mediaDevices.getUserMedia = async (constraints) => {
        window.__gum = constraints;
        return original(constraints);
      };
    });
    await t.page.getByLabel("Noise suppression", { exact: true }).click();
    await t.page.getByRole("button", { name: "Test mic", exact: true }).click();
    await t.page.waitForFunction(() => window.__gum);
    assert.equal(await t.page.evaluate(() => window.__gum.audio.noiseSuppression), false);
    await t.page.getByLabel("Noise suppression", { exact: true }).click();
    await t.page.evaluate(() => { delete window.__gum; });
    await t.page.getByRole("button", { name: "Test mic", exact: true }).click();
    await t.page.waitForFunction(() => window.__gum);
    assert.equal(await t.page.evaluate(() => window.__gum.audio.noiseSuppression), true);

    await sections.getByRole("button", { name: "Appearance", exact: true }).click();
    const contrastBefore = await t.page.locator(".shell").getAttribute("data-contrast");
    await t.page.getByLabel("High contrast", { exact: true }).click();
    assert.notEqual(await t.page.locator(".shell").getAttribute("data-contrast"), contrastBefore);
    const motionBefore = await t.page.locator(".shell").getAttribute("data-reduced-motion");
    await t.page.getByLabel("Reduced motion", { exact: true }).click();
    assert.notEqual(await t.page.locator(".shell").getAttribute("data-reduced-motion"), motionBefore);

    await sections.getByRole("button", { name: "Floating assistant", exact: true }).click();
    await t.page.getByLabel("Always on top", { exact: true }).waitFor();
    await t.page.waitForFunction(() => !document.querySelector('[aria-label="Always on top"]').disabled);
    await t.page.getByLabel("Show floating orb", { exact: true }).click();
    await t.page.getByLabel("Always on top", { exact: true }).click();
    const orbCalls = await t.page.evaluate(() => window.args.filter(([name]) => name === "orb_visible" || name === "orb_on_top"));
    assert.deepEqual(orbCalls.at(-2), ["orb_visible", { visible: false }]);
    assert.deepEqual(orbCalls.at(-1), ["orb_on_top", { onTop: false }]);

    await sections.getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByLabel("Enable durable memory", { exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "memory"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "memory"), ["memory", { enabled: false }]);
    await t.page.getByLabel("Telemetry opt-out", { exact: true }).click();
    await sections.getByRole("button", { name: "About", exact: true }).click();
    await t.page.getByText("Optional telemetry: local diagnostics only", { exact: true }).waitFor();
    await sections.getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByLabel("Keep drafts on error", { exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    t.state.streamFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("toggle draft must not stay");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await sections.getByRole("button", { name: "Accessibility", exact: true }).click();
    const contrastNow = await t.page.locator(".shell").getAttribute("data-contrast");
    await t.page.getByLabel("Accessibility high contrast", { exact: true }).click();
    assert.notEqual(await t.page.locator(".shell").getAttribute("data-contrast"), contrastNow);
    const motionNow = await t.page.locator(".shell").getAttribute("data-reduced-motion");
    await t.page.getByLabel("Accessibility reduced motion", { exact: true }).click();
    assert.notEqual(await t.page.locator(".shell").getAttribute("data-reduced-motion"), motionNow);
    await t.context.close();
  },

  async "appearance modes follow theme, scale, motion, and contrast"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const sections = t.page.getByRole("navigation", { name: "Settings sections" });
    await sections.getByRole("button", { name: "Appearance", exact: true }).click();
    const theme = t.page.getByLabel("Theme mode", { exact: true });
    assert.deepEqual(await theme.locator("option").evaluateAll((nodes) => nodes.map((node) => node.value)), ["system", "light", "dark"]);
    await theme.selectOption("light");
    assert.equal(await t.page.locator(".shell").getAttribute("data-dark"), "false");
    await theme.selectOption("dark");
    assert.equal(await t.page.locator(".shell").getAttribute("data-dark"), "true");
    await theme.selectOption("system");
    await t.page.emulateMedia({ colorScheme: "dark" });
    await t.page.waitForFunction(() => document.querySelector(".shell")?.getAttribute("data-dark") === "true");
    await t.page.emulateMedia({ colorScheme: "light" });
    await t.page.waitForFunction(() => document.querySelector(".shell")?.getAttribute("data-dark") === "false");
    await theme.selectOption("dark");
    await t.page.emulateMedia({ colorScheme: "light" });
    await t.page.waitForTimeout(100);
    assert.equal(await t.page.locator(".shell").getAttribute("data-dark"), "true");
    await theme.selectOption("light");
    await t.page.emulateMedia({ colorScheme: "dark" });
    await t.page.waitForTimeout(100);
    assert.equal(await t.page.locator(".shell").getAttribute("data-dark"), "false");

    const baseSize = await t.page.locator("button", { hasText: "Reset appearance only" }).evaluate((node) => parseFloat(getComputedStyle(node).fontSize));
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("115");
    const midSize = await t.page.locator("button", { hasText: "Reset appearance only" }).evaluate((node) => parseFloat(getComputedStyle(node).fontSize));
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    const largeSize = await t.page.locator("button", { hasText: "Reset appearance only" }).evaluate((node) => parseFloat(getComputedStyle(node).fontSize));
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("200");
    const hugeSize = await t.page.locator("button", { hasText: "Reset appearance only" }).evaluate((node) => parseFloat(getComputedStyle(node).fontSize));
    assert.ok(midSize > baseSize && largeSize > midSize && hugeSize > largeSize, `${baseSize} ${midSize} ${largeSize} ${hugeSize}`);
    assert.equal(await t.page.locator("html").getAttribute("data-text-scale"), "200");
    await t.page.getByLabel("Density", { exact: true }).selectOption("comfortable");
    const comfy = await t.page.locator(".settings-panel").evaluate((node) => getComputedStyle(node).paddingTop);
    await t.page.getByLabel("Density", { exact: true }).selectOption("compact");
    const compact = await t.page.locator(".settings-panel").evaluate((node) => getComputedStyle(node).paddingTop);
    assert.ok(parseFloat(compact) < parseFloat(comfy), `${comfy} ${compact}`);
    await t.page.getByLabel("High contrast", { exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-contrast"), "high");

    const motion = t.page.getByLabel("Reduced motion", { exact: true });
    if (await motion.isChecked()) await motion.click();
    const moving = await t.page.getByRole("button", { name: "Reset appearance only", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration);
    await motion.click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    const still = await t.page.getByRole("button", { name: "Reset appearance only", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration);
    assert.notEqual(moving, "0s");
    assert.equal(still, "0s");

    const contrast = async () => t.page.locator(".shell").evaluate((node) => {
      const parse = (value) => value.match(/\d+/g).slice(0, 3).map(Number);
      const lum = (rgb) => {
        const channel = rgb.map((part) => {
          const scaled = part / 255;
          return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
      };
      const style = getComputedStyle(node);
      const lighter = Math.max(lum(parse(style.color)), lum(parse(style.backgroundColor)));
      const darker = Math.min(lum(parse(style.color)), lum(parse(style.backgroundColor)));
      return (lighter + 0.05) / (darker + 0.05);
    });
    await t.page.getByLabel("High contrast", { exact: true }).click();
    await theme.selectOption("light");
    assert.ok(await contrast() >= 4.5, `light ${await contrast()}`);
    await theme.selectOption("dark");
    assert.ok(await contrast() >= 4.5, `dark ${await contrast()}`);
    await t.page.getByLabel("High contrast", { exact: true }).click();
    assert.ok(await contrast() >= 4.5, `high ${await contrast()}`);
    assert.equal(await t.page.locator(".settings-panel input[type=color]").count(), 0);

    const focusRing = async () => {
      await t.page.getByLabel("Theme mode", { exact: true }).focus();
      for (let i = 0; i < 12; i++) {
        await t.page.keyboard.press("Tab");
        const ring = await t.page.evaluate(() => {
          const node = document.activeElement;
          if (!(node instanceof HTMLElement) || node.textContent?.trim() !== "Reset appearance only") return "";
          const style = getComputedStyle(node);
          return `${style.outlineStyle} ${style.outlineWidth}`;
        });
        if (ring) return ring;
      }
      return "";
    };
    await theme.selectOption("dark");
    assert.match(await focusRing(), /solid 3px/);
    const darkSelected = await sections.getByRole("button", { name: "Appearance", exact: true }).evaluate((node) => getComputedStyle(node).backgroundColor);
    const darkIdle = await sections.getByRole("button", { name: "General", exact: true }).evaluate((node) => getComputedStyle(node).backgroundColor);
    assert.notEqual(darkSelected, darkIdle);
    await theme.selectOption("light");
    assert.match(await focusRing(), /solid 3px/);
    const lightSelected = await sections.getByRole("button", { name: "Appearance", exact: true }).evaluate((node) => getComputedStyle(node).backgroundColor);
    const lightIdle = await sections.getByRole("button", { name: "General", exact: true }).evaluate((node) => getComputedStyle(node).backgroundColor);
    assert.notEqual(lightSelected, lightIdle);

    await theme.selectOption("dark");
    await t.page.getByLabel("Density", { exact: true }).selectOption("compact");
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "dark");
    assert.equal(await t.page.getByLabel("Density", { exact: true }).inputValue(), "compact");
    assert.equal(await t.page.getByLabel("Text scale", { exact: true }).inputValue(), "130");
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.match(stored, /"theme":"dark"/);
    assert.match(stored, /"textScale":130/);

    for (const name of ["Assistant", "Inspector", "Activity", "Memory", "Permissions", "Settings"]) {
      await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name, exact: true }).click();
      const overflow = await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      assert.ok(overflow <= 1, `${name} overflow ${overflow}`);
      const clipped = await t.page.locator("main button, main h1, main h2").evaluateAll((nodes) => nodes.filter((node) => node.scrollWidth > node.clientWidth + 1 && getComputedStyle(node).overflow !== "visible").map((node) => node.textContent.trim()).slice(0, 5));
      assert.deepEqual(clipped, [], `${name} ${clipped.join(" | ")}`);
    }
    for (const name of ["General", "Voice", "Appearance", "Floating assistant", "AI", "Tools & devices", "Privacy", "Accessibility", "About"]) {
      await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name, exact: true }).click();
      const overflow = await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      assert.ok(overflow <= 1, `${name} overflow ${overflow}`);
    }
    await t.context.close();
  },

  async "appearance colors stay within contrast limits"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.locator("input[type=color]").count(), 0);
    const measure = async () => t.page.evaluate(() => {
      const parse = (value) => (value.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
      const lum = (rgb) => {
        const channel = rgb.map((part) => {
          const scaled = part / 255;
          return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
      };
      const ratio = (fg, bg) => {
        const lighter = Math.max(lum(parse(fg)), lum(parse(bg)));
        const darker = Math.min(lum(parse(fg)), lum(parse(bg)));
        return (lighter + 0.05) / (darker + 0.05);
      };
      const shell = document.querySelector(".shell");
      const muted = document.querySelector(".settings-panel .vayu-muted");
      const selected = document.querySelector('.settings-nav button[aria-current="true"]');
      const shellStyle = getComputedStyle(shell);
      const mutedStyle = getComputedStyle(muted);
      const selectedStyle = getComputedStyle(selected);
      return {
        ink: ratio(shellStyle.color, shellStyle.backgroundColor),
        muted: ratio(mutedStyle.color, getComputedStyle(muted.parentElement).backgroundColor === "rgba(0, 0, 0, 0)" ? shellStyle.backgroundColor : getComputedStyle(muted.parentElement).backgroundColor),
        selected: ratio(selectedStyle.color, selectedStyle.backgroundColor),
      };
    });
    for (const theme of ["light", "dark"]) {
      await t.page.getByLabel("Theme mode", { exact: true }).selectOption(theme);
      for (const contrast of [false, true]) {
        const box = t.page.getByLabel("High contrast", { exact: true });
        if ((await box.isChecked()) !== contrast) await box.click();
        const got = await measure();
        assert.ok(got.ink >= 4.5, `${theme} contrast ${contrast} ink ${got.ink}`);
        assert.ok(got.muted >= 4.5, `${theme} contrast ${contrast} muted ${got.muted}`);
        assert.ok(got.selected >= 4.5, `${theme} contrast ${contrast} selected ${got.selected}`);
      }
    }
    await t.context.close();
  },

  async "provider settings show configured models, latency, and redacted checks"() {
    const t = await open({ a: [] });
    t.state.providers = {
      active_provider: "local",
      active_model: "vayu-local-rules-v1",
      credentials_configured: false,
      in_cooldown: false,
      cooldown_remaining_seconds: 0,
      latency: { samples: 4, p50_ms: 18, p95_ms: 40, calls: 4 },
      error_counts: {},
      providers: [
        { id: "local", label: "Local rules", model: "vayu-local-rules-v1", status: "ready", egress: "none", configured: true },
        { id: "cloud", label: "Cloud model", model: "cloud-1", status: "unavailable", egress: "remote", configured: false },
      ],
    };
    t.state.models = [
      { model_id: "vayu-local-rules-v1", label: "Local rules", capabilities: ["ask", "plan"], cost_tier: "local", egress: "none", supports_vision: false, supports_tools: false, max_context_tokens: 2048, available: true, configured: true },
      { model_id: "cloud-1", label: "Cloud model", capabilities: ["ask"], cost_tier: "paid", egress: "remote", supports_vision: false, supports_tools: false, max_context_tokens: 2048, available: false, configured: false },
    ];
    t.state.providerCheckResult = {
      provider: "local",
      model: "vayu-local-rules-v1",
      ok: false,
      status: "invalid_credentials",
      error_kind: "invalid_credentials",
      message: "token=super-secret-value",
      latency_ms: 12,
      attempts: 1,
    };
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "AI", exact: true }).click();
    await t.page.getByText("local · vayu-local-rules-v1", { exact: true }).waitFor();
    await t.page.getByText("vayu-local-rules-v1 · configured · ready", { exact: true }).waitFor();
    await t.page.getByText("cloud-1 · not configured · unavailable", { exact: true }).waitFor();
    await t.page.getByText("Local rules · ask, plan · available · Last validated time is not available.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Cloud model · ask", { exact: true }).count(), 0);
    await t.page.getByText("Samples: 4 · p50: 18 ms · p95: 40 ms", { exact: true }).waitFor();
    await t.page.getByText("These figures are provider-check latency reported by this engine.", { exact: true }).waitFor();
    await t.page.getByText("API usage is not included unless the engine reports a verified plan.", { exact: true }).waitFor();
    await t.page.getByText("Server-side credentials stay on the engine and are never bundled into this client.", { exact: true }).waitFor();
    assert.equal(await t.page.locator(".settings-panel input[type=password]").count(), 0);
    await t.page.getByRole("button", { name: "Check connection", exact: true }).click();
    await t.page.getByText("Status: invalid_credentials", { exact: false }).waitFor();
    await t.page.getByText("token [hidden]", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("super-secret-value", { exact: false }).count(), 0);
    assert.equal(await t.page.getByText("Last validated", { exact: false }).count() > 0, true);
    const bundle = await t.page.evaluate(async () => {
      const urls = [...document.scripts].map((script) => script.src).filter(Boolean);
      const texts = await Promise.all(urls.map((url) => fetch(url).then((response) => response.text())));
      return texts.join("\n");
    });
    assert.equal(/sk-[A-Za-z0-9]{8,}|api[_-]?key\s*[:=]\s*['\"][^'\"]+['\"]/i.test(bundle), false);
    await t.context.close();
  },

  async "model availability shows the last validated time from a check"() {
    const t = await open({ a: [] });
    const checked = "2026-12-30T10:15:00Z";
    t.state.providers = {
      active_provider: "local",
      active_model: "vayu-local-rules-v1",
      credentials_configured: false,
      in_cooldown: false,
      cooldown_remaining_seconds: 0,
      latency: { samples: 1, p50_ms: 8, p95_ms: 8, calls: 1 },
      error_counts: {},
      checked_at: checked,
      providers: [
        { id: "local", label: "Local rules", model: "vayu-local-rules-v1", status: "ready", egress: "none", configured: true },
      ],
    };
    t.state.models = [
      { model_id: "vayu-local-rules-v1", label: "Local rules", capabilities: ["ask", "plan"], cost_tier: "local", egress: "none", supports_vision: false, supports_tools: false, max_context_tokens: 2048, available: true, configured: true, validated_at: checked },
      { model_id: "cloud-1", label: "Cloud model", capabilities: ["ask"], cost_tier: "paid", egress: "remote", supports_vision: false, supports_tools: false, max_context_tokens: 2048, available: false, configured: true, validated_at: null },
    ];
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "AI", exact: true }).click();
    await t.page.locator("time[datetime='2026-12-30T10:15:00Z']").first().waitFor();
    await t.page.getByText(/Local rules · ask, plan · available · Last validated /).waitFor();
    assert.equal(await t.page.getByText("Cloud model · ask", { exact: false }).count(), 0);
    await t.context.close();
  },

  async "session measurements stay separate and are not production latency"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "AI", exact: true }).click();
    await t.page.getByText("Session measurements", { exact: true }).waitFor();
    await t.page.getByText("UI response: Not measured this session", { exact: true }).waitFor();
    await t.page.getByText("First phase: Not measured this session", { exact: true }).waitFor();
    await t.page.getByText("Speech recognition: Not measured this session", { exact: true }).waitFor();
    await t.page.getByText("Text-to-speech start: Not measured this session", { exact: true }).waitFor();
    await t.page.getByText("Verified tool completion: Not measured this session", { exact: true }).waitFor();
    await t.page.getByText("These figures come from commands in this window, not from an empty health check.", { exact: true }).waitFor();
    await t.page.getByText("Loopback or this browser session is not production latency.", { exact: true }).waitFor();
    await t.page.getByText("This sample is too small for a speed guarantee.", { exact: true }).waitFor();
    await t.page.getByText("Stop stays available while a command is in flight.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    t.state.streamPhase = "Thinking";
    t.state.next = () => task("latency-ask", "completed", {
      mode: "ask",
      normalized_input: "list notes",
      summary: "Two notes are saved.",
      steps: [{ step_id: "s1", status: "completed", proposal: { action_type: "create_note", summary: "Save" }, result_summary: "Note id n1", audit_entry_id: "aud_latency" }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "AI", exact: true }).click();
    await t.page.getByText("UI response:", { exact: false }).waitFor();
    assert.equal(await t.page.getByText("UI response: Not measured this session", { exact: true }).count(), 0);
    assert.equal(await t.page.getByText("First phase: Not measured this session", { exact: true }).count(), 0);
    assert.equal(await t.page.getByText("Verified tool completion: Not measured this session", { exact: true }).count(), 0);
    await t.page.getByText("UI response:", { exact: false }).locator("xpath=..").getByText("Samples: 1", { exact: false }).first().waitFor();
    await t.page.getByText("Loopback or this browser session is not production latency.", { exact: true }).waitFor();
    await t.page.getByText("This sample is too small for a speed guarantee.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("production speed", { exact: false }).count(), 0);
    await t.context.close();
  },

  async "speech privacy stays local, redacted, and off until asked"() {
    const t = await open({ a: [] });
    const uploads = [];
    const dialogs = [];
    t.page.on("request", (request) => {
      const url = request.url();
      if (/telemetry|crash|upload|recording|\.wav|audio\/|speech-to-text/i.test(url)) uploads.push(url);
      const body = request.postData() || "";
      if (/RIFF|audio\/|speaker_id|raw audio/i.test(body)) uploads.push(url);
    });
    t.page.on("dialog", (dialog) => dialogs.push(dialog.message()));
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    await t.page.reload();
    if (await t.page.getByLabel("Pairing key").isVisible()) await t.signIn("a");
    else await t.page.getByText("Conversation", { exact: true }).waitFor();
    if (await skip.isVisible()) await skip.click();
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);

    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    assert.deepEqual(uploads, []);
    assert.equal(await t.page.evaluate(() => Boolean(window.__rec)), true);
    assert.equal(uploads.some((url) => /\.wav/i.test(url)), false);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByText("Recordings are not uploaded for telemetry, crash reports, or model improvement by default.", { exact: true }).waitFor();
    t.state.diagnostics = {
      version: "test",
      environment: "C:\\Users\\owner\\clip.wav",
      request_id: "speaker_id=spk-9 transcript=secret phrase",
      checkpoint_ok: true,
      memory_enabled: true,
      task_count: 0,
      reminder_count: 0,
      calendar_event_count: 0,
      paired_device_count: 0,
      secrets_exposed: false,
      provider: {},
    };
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "About", exact: true }).click();
    await t.page.getByText("Ordinary diagnostics hide file paths, raw text, and speaker identifiers.", { exact: true }).waitFor();
    await t.page.getByText("Environment: [hidden path]", { exact: true }).waitFor();
    await t.page.getByText("Request ID: speaker [hidden] transcript [hidden]", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("secret phrase", { exact: false }).count(), 0);
    assert.equal(await t.page.getByText("spk-9", { exact: false }).count(), 0);
    assert.equal(await t.page.getByText("clip.wav", { exact: false }).count(), 0);

    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.fulfill({ status: 200, contentType: "application/gzip", body: "stand-in" }));
    const localDialogs = dialogs.length;
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Loading local speech", { exact: true }).waitFor();
    await t.page.getByText("Speech failed: Unsupported speech model format.", { exact: true }).waitFor();
    assert.equal(dialogs.slice(localDialogs).some((message) => /speech provider/i.test(message)), false);
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "recognition reports first partial and final transcript latency separately"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.clock.runFor(40);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list cal" }], { isFinal: false })],
      });
    });
    await t.page.getByText("First partial:", { exact: false }).waitFor();
    assert.equal(await t.page.getByText("Final transcript:", { exact: false }).count(), 0);
    await t.page.clock.runFor(80);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list calendar" }], { isFinal: true })],
      });
    });
    await t.page.getByText("Final transcript:", { exact: false }).waitFor();
    await t.page.getByText("These recognition figures are from this session and are not a production benchmark.", { exact: true }).waitFor();
    const partial = await t.page.getByText("First partial:", { exact: false }).innerText();
    const finalText = await t.page.getByText("Final transcript:", { exact: false }).innerText();
    const partialMs = Number((partial.match(/First partial: (\d+) ms/) || [])[1]);
    const finalMs = Number((finalText.match(/Final transcript: (\d+) ms/) || [])[1]);
    assert.ok(Number.isFinite(partialMs) && Number.isFinite(finalMs), `${partial} | ${finalText}`);
    assert.ok(finalMs >= partialMs, `${partialMs} then ${finalMs}`);
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 0);
    await t.context.close();
  },

  async "failed local speech keeps the draft and offers browser recognition"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keep this draft");
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.fulfill({ status: 200, contentType: "application/gzip", body: "stand-in" }));
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Speech failed: Unsupported speech model format.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keep this draft");
    await t.page.getByText("Local speech failed. The draft was kept. Browser speech asks before it starts.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Use browser speech recognition", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keep this draft");
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 0);
    await t.context.close();
  },

  async "recognition budget reports session p50 and p95"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("This budget is a local target. Reported p50 and p95 are this session only.", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Recognition budget ms", { exact: true }).inputValue(), "2000");
    await t.page.getByLabel("Recognition budget ms", { exact: true }).fill("100");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.clock.runFor(150);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list cal" }], { isFinal: false })],
      });
    });
    await t.page.getByText("First partial:", { exact: false }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list calendar" }], { isFinal: true })],
      });
    });
    await t.page.getByText("Final transcript:", { exact: false }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("First partial · Samples: 1 · p50:", { exact: false }).waitFor();
    await t.page.getByText("Final transcript · Samples: 1 · p50:", { exact: false }).waitFor();
    await t.page.getByText("The latest recognition sample is over the local budget.", { exact: true }).waitFor();
    await t.page.getByText("These recognition figures are from this session and are not a production benchmark.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "capture states stay distinct from idle through error"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("Capture state: Idle", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Capture state: Starting", { exact: true }).waitFor();
    await t.page.getByText("Capture state: Decoding", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list cal" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Capture state: Listening", { exact: true }).waitFor();
    await t.page.evaluate(() => window.__rec.onerror?.({ error: "network" }));
    await t.page.getByText("Capture state: Error", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Capture state: Decoding", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Pause", exact: true }).click();
    await t.page.getByText("Capture state: Paused", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Capture state: Decoding", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.stop = () => {};
    });
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByText("Capture state: Finalizing", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Understanding", exact: true }).waitFor();
    await t.context.close();
  },

  async "manual dictation stop stays distinct from a finished dictation"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("After speech starts, listening ends after 1.5 seconds of silence.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByText("Dictation stopped manually.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Dictation ended after silence.", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByText("Dictation finished manually.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Dictation stopped manually.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "recognition sessions replace partials and ignore late results"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("Speech language selected: English (US)", { exact: false }).waitFor();
    await t.page.getByText("Recognition language: en-US", { exact: false }).waitFor();
    await t.page.getByText("The engine has not reported a selected language.", { exact: false }).waitFor();
    await t.page.getByText("Language identification is not verified.", { exact: false }).waitFor();
    await t.page.getByText("Recognition is not claimed to be perfect.", { exact: false }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list cal" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Recognition session: 1 · sequence: 1", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list calendar" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Recognition session: 1 · sequence: 2", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list calendar");
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "Café, 12?" }], { isFinal: true })],
      });
    });
    await t.page.getByText("Final recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Café, 12?");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("Call Maya 13");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Call Maya 13");
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 0);
    await t.page.evaluate(() => { window.__rec = null; });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    const late = await t.page.evaluateHandle(() => window.__rec.onresult);
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("newer draft");
    await t.page.evaluate((handler) => {
      handler?.({
        results: [Object.assign([{ transcript: "stale overwrite" }], { isFinal: true })],
      });
    }, late);
    await t.page.waitForTimeout(100);
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "newer draft");
    await t.context.close();
  },

  async "capture stays closed without permission and releases on stop"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: false,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Enable Microphone & Voice in Permissions first.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.page.getByLabel("Refresh").click();
    await t.page.evaluate(() => {
      window.__tracks = [];
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => {
        const stream = dest.stream.clone();
        const track = stream.getTracks()[0];
        const stop = track.stop.bind(track);
        const row = { stopped: false };
        track.stop = () => { row.stopped = true; stop(); };
        window.__tracks.push(row);
        return stream;
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.until("listening", (view) => view.state === "listening");
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.waitForFunction(() => window.__tracks.length > 0 && window.__tracks.every((row) => row.stopped));
    await t.context.close();
  },

  async "speech errors hide driver paths and typing stays available"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => window.__rec.onerror?.({ error: "C:\\Users\\owner\\mic-driver" }));
    await t.page.getByText("Recognition stopped · [hidden path]. Type or try again.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("mic-driver", { exact: false }).count(), 0);
    await t.page.evaluate(() => {
      window.SpeechRecognition = undefined;
      window.webkitSpeechRecognition = undefined;
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed after speech failed");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed after speech failed");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("Display language").selectOption("en-XA");
    await t.page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    assert.equal(await t.page.getByLabel("[Spèèch làngüàgè]", { exact: true }).inputValue(), "en-US");
    await t.page.getByText("[Spèèch làngüàgè sèlèctèd]", { exact: false }).waitFor();
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.match(stored, /"version":1/);
    assert.doesNotMatch(stored, /key-a/);
    await t.context.close();
  },

  async "paired devices hide identifiers and keep transcripts local"() {
    const t = await open({ a: [] });
    const now = new Date().toISOString();
    t.state.devices = [
      { device_id: "dev_one", device_name: "Phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
      { device_id: "dev_two", device_name: "Phone", platform: "windows", account_id: "a", paired_at: now, last_seen: now, revoked: false },
    ];
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Device identifiers are not shown.", { exact: true }).waitFor();
    await t.page.getByText("Phone (android)", { exact: true }).waitFor();
    await t.page.getByText("Phone (windows)", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("dev_one", { exact: false }).count(), 0);
    assert.equal(await t.page.getByText("dev_two", { exact: false }).count(), 0);
    const android = await t.page.getByText("Phone (android)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    assert.match(android, /Last seen/);
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByText("Local transcripts stay on this device unless you choose to synchronize them.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "composer settings and approvals stay reviewable without extra capture"() {
    const t = await open({ a: [task("kept", "completed", { summary: "Kept history" })], b: [] });
    await t.page.getByRole("button", { name: "Connect", exact: true }).click();
    await t.page.getByText("Enter a pairing key.", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Pairing key").inputValue(), "");
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("Send is unavailable until the command has text.", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.__gum = 0;
      const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      navigator.mediaDevices.getUserMedia = async (constraints) => {
        window.__gum += 1;
        return original(constraints);
      };
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    assert.equal(await t.page.evaluate(() => window.__gum), 0);
    const search = t.page.getByLabel("Search settings", { exact: true });
    await search.fill("Display language");
    await search.press("Enter");
    await t.page.getByLabel("Display language", { exact: true }).waitFor();
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Display language");
    await search.fill("");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Offline transcription does not mean offline reasoning or offline text-to-speech.", { exact: true }).waitFor();
    await t.page.getByText("Local-only browser transcription is unavailable until it is tested.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    await t.page.getByLabel("Filter commands", { exact: true }).fill("Settings");
    await t.page.getByRole("option", { name: /Settings/ }).first().waitFor();
    await t.page.keyboard.press("Escape");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    const literal = "https://example.test/report?q=Café";
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill(literal);
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), literal);
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.page.getByLabel("Refresh").click();
    await t.page.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Listening did not start because this window is in the background.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    await t.page.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.getByText("Send is unavailable while dictation is listening.", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "visible transcript" }], { isFinal: true })],
      });
    });
    await t.page.getByText("Final recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Delete transcript", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");
    await t.page.getByRole("heading", { name: "kept" }).waitFor();
    t.state.next = () => task("approve-1", "awaiting_confirmation", {
      mode: "agent",
      normalized_input: "open notes",
      approval_id: "apr_approve-1",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
      steps: [{
        step_id: "s1",
        status: "pending",
        proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
        decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
      }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const card = t.page.locator("article.task-card").filter({ hasText: "open notes" });
    await card.getByText("Consequence: Needs a look.", { exact: true }).waitFor();
    await t.page.getByRole("dialog", { name: "Approval required" }).getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    assert.equal(t.state.sent.some((item) => item[0] === "confirm" || item[0] === "execute"), false);
    await t.context.close();

    const other = await open({ a: [], b: [] });
    const now = new Date().toISOString();
    other.state.devices = [
      { device_id: "dev_a", device_name: "Phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
      { device_id: "dev_b", device_name: "Laptop", platform: "windows", account_id: "b", paired_at: now, last_seen: now, revoked: false },
    ];
    await other.signIn("b");
    await other.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await other.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await other.page.getByText("Laptop (windows)", { exact: true }).waitFor();
    assert.equal(await other.page.getByText("Phone (android)", { exact: true }).count(), 0);
    assert.equal(await other.page.getByText("dev_a", { exact: false }).count(), 0);
    await other.context.close();
  },

  async "home settings and approvals stay distinct at larger text"() {
    const t = await open({
      a: [task("recent-1", "completed", { normalized_input: "list notes", raw_input: "list notes", summary: "Notes listed." })],
    });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const home = t.page.getByRole("region", { name: "Assistant home" });
    await home.getByText("Recent tasks", { exact: true }).waitFor();
    await home.getByText("list notes", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Plan an event", exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByText("Display, density, and theme stay on this device. Owner provider administration is separate.", { exact: true }).waitFor();
    await t.page.getByText("This resets theme, density, text size, contrast, motion, voice, and other device-local preferences. Server memory stays untouched.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByText("Defaults: theme system, density comfortable, text scale 100%.", { exact: true }).waitFor();
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    await t.page.getByLabel("Density", { exact: true }).selectOption("compact");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-text-scale"), "130");
    assert.equal(await t.page.locator(".shell").getAttribute("data-density"), "compact");
    const id = t.page.locator("article.task-card bdi").first();
    assert.equal(await id.getAttribute("dir"), "ltr");
    assert.equal(await id.innerText(), "recent-1");
    t.state.next = () => task("approve-2", "awaiting_confirmation", {
      mode: "agent",
      normalized_input: "open notes",
      approval_id: "apr_approve-2",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
      steps: [{
        step_id: "s1",
        status: "pending",
        proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
        decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
      }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Pending approval", { exact: true }).waitFor();
    const card = t.page.locator("article.task-card").filter({ hasText: "open notes" });
    await card.getByText("Consequence: Needs a look.", { exact: true }).waitFor();
    await t.page.getByRole("dialog", { name: "Approval required" }).getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.__spoken = [];
      window.speechSynthesis.speak = (utterance) => { window.__spoken.push(utterance.text); };
    });
    await t.page.getByRole("button", { name: "Hide private previews", exact: true }).click();
    await t.page.getByRole("region", { name: "Assistant home" }).getByText("No recent tasks.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("list notes", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Show private previews", exact: true }).click();
    await t.page.getByRole("region", { name: "Assistant home" }).getByText("list notes", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      const raw = JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}");
      localStorage.setItem("vayu.settings.v1", JSON.stringify({ ...raw, version: 1, autoSpeak: true, micMuted: false }));
    });
    await t.page.reload();
    await t.signIn("a");
    const skipAgain = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipAgain.isVisible()) await skipAgain.click();
    await t.page.evaluate(() => {
      window.__spoken = [];
      window.speechSynthesis.speak = (utterance) => { window.__spoken.push(utterance.text); };
    });
    await t.page.getByRole("button", { name: "Hide private previews", exact: true }).click();
    t.state.next = () => task("spoken-private", "completed", { normalized_input: "read private", summary: "Private summary must not be spoken." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("read private");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForFunction(() => window.__spoken.length > 0);
    assert.equal(await t.page.evaluate(() => window.__spoken.at(-1)), "Private previews hidden.");
    assert.equal(await t.page.evaluate(() => window.__spoken.some((text) => text.includes("Private summary"))), false);
    await t.page.getByRole("button", { name: "Show private previews", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("RTL layout", { exact: true }).click();
    assert.equal(await t.page.evaluate(() => document.documentElement.dir), "rtl");
    await t.page.getByLabel("Display language").selectOption("ar-XA");
    await t.page.getByRole("button", { name: "المساعد", exact: true }).click();
    const when = await t.page.locator("article.task-card time").first().innerText();
    assert.match(when, /[٠-٩0-9]/);
    const member = await open({ a: [] });
    member.state.role = "user";
    await member.signIn("a");
    await member.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    assert.equal(await member.page.getByRole("button", { name: "Owner AI Vault", exact: true }).count(), 0);
    await member.context.close();
    await t.context.close();
  },

  async "loading status keyboard labels and locale ids stay distinct"() {
    const t = await open({
      a: [task("locale-id", "completed", { normalized_input: "list notes", summary: "Notes listed." })],
    });
    t.state.devices = [{
      device_id: "dev_live", device_name: "Desk phone", platform: "android", account_id: "a",
      paired_at: "2027-01-01T00:00:00Z", last_seen: "2027-01-01T00:00:00Z", revoked: false,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByLabel("Composer mode", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Toggle floating orb", exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).focus();
    for (let i = 0; i < 40 && (await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label"))) !== "Command"; i++) {
      await t.page.waitForTimeout(50);
    }
    await t.page.keyboard.press("Control+K");
    await t.page.waitForTimeout(80);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Command");
    await t.page.keyboard.press("Control+Shift+P");
    await t.page.getByRole("dialog", { name: "Command palette" }).waitFor();
    await t.page.keyboard.press("Escape");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Settings", exact: true }).waitFor();
    let deviceCalls = -1;
    for (let i = 0; i < 40; i++) {
      const next = t.state.calls.filter((call) => call === "GET /devices").length;
      if (next > 0 && next === deviceCalls) break;
      deviceCalls = next;
      await t.page.waitForTimeout(50);
    }
    const hold = gate();
    t.state.hold["/devices"] = hold.wait;
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByRole("heading", { name: "Tools & paired devices", exact: true }).waitFor();
    await t.page.getByText("Loading paired devices…", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("No phone or other device is paired.", { exact: true }).count(), 0);
    hold.open();
    await t.page.getByText("Desk phone (android)", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Loading paired devices…", { exact: true }).count(), 0);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    const reminderHold = gate();
    t.state.hold["POST /reminders"] = reminderHold.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("remind me in 2 minutes to stretch");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Saved by the engine. This window does not keep a cloud timer if the engine stops.", { exact: true }).count(), 0);
    reminderHold.open();
    await t.page.getByText("Saved by the engine. This window does not keep a cloud timer if the engine stops.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Density", { exact: true }).selectOption("compact");
    await t.page.reload();
    await t.signIn("a");
    const skipAgain = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipAgain.isVisible()) await skipAgain.click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-density"), "compact");
    await t.page.getByRole("button", { name: "Hide private previews", exact: true }).click();
    assert.equal(await t.page.getByRole("heading", { name: "list notes" }).count(), 0);
    await t.page.getByRole("button", { name: "Show private previews", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language").selectOption("ar-XA");
    await t.page.getByRole("button", { name: "المساعد", exact: true }).click();
    await t.page.locator("article.task-card bdi").getByText("locale-id", { exact: true }).waitFor();
    await t.context.close();
  },

  async "device and permission settings show link state, pairing, and scope"() {
    const t = await open({ a: [] });
    const now = new Date().toISOString();
    t.state.devices = [
      { device_id: "dev_live", device_name: "Desk phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
      { device_id: "dev_stale", device_name: "Old laptop", platform: "windows", account_id: "a", paired_at: "2026-12-01T10:00:00Z", last_seen: "2026-12-01T10:00:00Z", revoked: false },
      { device_id: "dev_gone", device_name: "Lost phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: true },
    ];
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "Voice capture", scope: "account", granted: true },
      { permission_id: "calendar.events", title: "Calendar", description: "Calendar events", scope: "account", granted: true },
    ];
    t.state.capabilities = {
      modes: [],
      tools: [{ id: "pc", label: "PC control", status: "unavailable", reason: "Open Vayu on the PC and turn on PC control.", granted: false }],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Connected means the device is not revoked and was seen in the last 2 minutes.", { exact: true }).waitFor();
    await t.page.getByText("Desk phone (android)", { exact: true }).waitFor();
    const live = await t.page.getByText("Desk phone (android)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    const stale = await t.page.getByText("Old laptop (windows)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    const gone = await t.page.getByText("Lost phone (android)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    assert.match(live, /Connected/);
    assert.match(live, /Active/);
    assert.match(live, /Last seen/);
    assert.match(stale, /Disconnected/);
    assert.match(stale, /Active/);
    assert.match(gone, /Disconnected/);
    assert.match(gone, /Revoked/);
    await t.page.getByText("Phones can’t reach this engine yet. Restart it with the --lan option to pair one.", { exact: true }).waitFor();
    await t.page.getByText("Open Vayu on the PC and turn on PC control.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Create pairing challenge", exact: true }).click();
    await t.page.getByText("Single-use challenge code", { exact: false }).waitFor();
    await t.page.getByRole("button", { name: "Hide code", exact: true }).click();
    assert.equal(await t.page.getByText("Single-use challenge code", { exact: false }).count(), 0);
    let revokeAsk = "";
    t.page.once("dialog", (dialog) => { revokeAsk = dialog.message(); });
    await t.page.getByText("Desk phone (android)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").getByRole("button", { name: "Revoke", exact: true }).click();
    assert.match(revokeAsk, /Revoke Desk phone/);
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "revoke"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "revoke"), ["revoke", "dev_live"]);
    await t.page.getByText("Desk phone (android)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").getByText("Revoked", { exact: false }).waitFor();

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Permissions", exact: true }).click();
    await t.page.getByText("These account permissions are stored by the engine.", { exact: true }).waitFor();
    await t.page.getByText("Local PC control is a device permission. It is separate from account permissions.", { exact: true }).waitFor();
    await t.page.getByText("Calendar", { exact: true }).locator("xpath=ancestor::div[./button]").getByRole("button", { name: "Granted", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "permission"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "permission"), ["permission", "calendar.events", false]);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Listening", { exact: true }).first().waitFor();
    await t.context.close();
  },

  async "privacy controls explain retention and honor consent withdrawal"() {
    const t = await open({ a: [task("keep-me", "completed")] });
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "Voice capture", scope: "account", granted: true },
    ];
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Test mic", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    const stored = await t.page.evaluate(() => JSON.stringify({ ...localStorage }));
    assert.doesNotMatch(stored, /audio|recording/i);

    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("password=hunter2");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("That looks like a password, code or other secret, so Vayu didn’t use or save it.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");
    assert.equal((t.state.streams ?? []).length, 0);
    const afterSecret = await t.page.evaluate(() => JSON.stringify({ local: { ...localStorage }, session: { ...sessionStorage } }));
    assert.doesNotMatch(afterSecret, /hunter2/);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByText("Only submitted text is sent to your configured engine.", { exact: false }).waitFor();
    await t.page.getByText("Raw audio is never sent to FastAPI.", { exact: false }).waitFor();
    await t.page.getByText("Deleting local history does not erase notes, trash, or audit records.", { exact: false }).waitFor();
    await t.page.getByText("Durable memory is an account setting. It is not stored only on this device.", { exact: true }).waitFor();
    await t.page.getByRole("checkbox", { name: "Enable durable memory", exact: true }).waitFor();
    const downloadPending = t.page.waitForEvent("download");
    await t.page.getByRole("button", { name: "Export personal data", exact: true }).click();
    const download = await downloadPending;
    assert.equal(download.suggestedFilename(), "vayu-personal-export.json");
    const exported = await readFile(await download.path(), "utf8");
    assert.match(exported, /"theme"/);
    assert.doesNotMatch(exported, /hunter2/);
    await t.page.getByText("Exported personal data JSON.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Clear session history", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "clear"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "clear"), ["clear", true]);
    const afterClear = t.state.calls.length;
    for (let i = 0; i < 40 && !t.state.calls.slice(afterClear).includes("GET /devices"); i++) await t.page.waitForTimeout(50);
    await t.page.getByRole("button", { name: "Wipe memory", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "wipe"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "wipe"), ["wipe", true], t.state.calls.join("|"));
    const afterWipe = t.state.calls.length;
    for (let i = 0; i < 40 && !t.state.calls.slice(afterWipe).includes("GET /devices"); i++) await t.page.waitForTimeout(50);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    assert.equal(await t.page.getByRole("heading", { name: "keep-me", exact: true }).count(), 0);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Permissions", exact: true }).click();
    await t.page.getByText("Microphone", { exact: true }).locator("xpath=ancestor::div[./button]").getByRole("button", { name: "Granted", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "permission" && row[1] === "voice.microphone"); i++) await t.page.waitForTimeout(50);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Enable Microphone & Voice in Permissions first.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "onboarding explains the workflow and stays skippable"() {
    const t = await open({ a: [task("keep-me", "completed")] });
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "Voice capture", scope: "account", granted: true },
    ];
    t.state.providers = {
      active_provider: "local",
      active_model: "vayu-local-rules-v1",
      credentials_configured: false,
      in_cooldown: false,
      cooldown_remaining_seconds: 0,
      latency: { samples: 0, p50_ms: null, p95_ms: null, calls: 0 },
      error_counts: {},
      providers: [
        { id: "local", label: "Local rules", model: "vayu-local-rules-v1", status: "ready", egress: "none", configured: true },
        { id: "cloud", label: "Cloud model", model: "cloud-1", status: "unavailable", egress: "remote", configured: false },
      ],
    };
    await t.page.evaluate(() => {
      window.__micCalls = 0;
      const devices = navigator.mediaDevices;
      const original = devices.getUserMedia.bind(devices);
      devices.getUserMedia = async (constraints) => {
        window.__micCalls += 1;
        return original(constraints);
      };
    });
    await t.signIn("a");
    assert.equal(await t.page.evaluate(() => window.__micCalls), 0);
    const welcome = t.page.getByRole("region", { name: "Welcome to Vayu setup" });
    await welcome.getByText("Basic text commands work immediately.", { exact: false }).waitFor();
    await welcome.getByText("Example workflow: type a command, review the plan, then approve only if you want the action.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    for (let i = 0; i < 40 && !(t.state.streams ?? []).length; i++) await t.page.waitForTimeout(50);
    assert.equal((t.state.streams ?? []).length, 1);
    await welcome.getByRole("button", { name: "Next", exact: true }).click();
    await welcome.getByText("Microphone access is requested only when you choose voice.", { exact: false }).waitFor();
    assert.equal(await t.page.evaluate(() => window.__micCalls), 0);
    await welcome.getByRole("button", { name: "Back", exact: true }).click();
    await welcome.getByText("Example workflow: type a command, review the plan, then approve only if you want the action.", { exact: true }).waitFor();
    await welcome.getByRole("button", { name: "Next", exact: true }).click();
    await welcome.getByRole("button", { name: "Next", exact: true }).click();
    await welcome.getByRole("button", { name: "Test microphone", exact: true }).click();
    for (let i = 0; i < 40 && (await t.page.evaluate(() => window.__micCalls)) === 0; i++) await t.page.waitForTimeout(50);
    assert.ok((await t.page.evaluate(() => window.__micCalls)) > 0);
    await welcome.getByRole("button", { name: "Next", exact: true }).click();
    await welcome.getByText("Provider keys stay in the engine.", { exact: false }).waitFor();
    await welcome.getByText("Local rules", { exact: true }).waitFor();
    await welcome.getByText("vayu-local-rules-v1 · configured", { exact: true }).waitFor();
    await welcome.getByText("cloud-1 · not configured", { exact: true }).waitFor();
    assert.equal(await welcome.locator('input[type="password"]').count(), 0);
    await welcome.getByRole("button", { name: "Next", exact: true }).click();
    await welcome.getByRole("button", { name: "Try “List events”", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "List events");
    assert.equal((t.state.streams ?? []).length, 1);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("dark");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByRole("button", { name: "Reset local preferences", exact: true }).click();
    await t.page.getByText("Local preferences reset.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "system");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("heading", { name: "keep-me", exact: true }).waitFor();
    await t.page.getByRole("region", { name: "Welcome to Vayu setup" }).waitFor();
    await t.page.getByRole("button", { name: "Skip onboarding", exact: true }).click();
    await t.page.getByRole("region", { name: "Welcome to Vayu setup" }).waitFor({ state: "hidden" });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByRole("button", { name: "Revisit onboarding", exact: true }).click();
    const revisited = t.page.getByRole("region", { name: "Welcome to Vayu setup" });
    await revisited.waitFor();
    await t.page.getByRole("heading", { name: "keep-me", exact: true }).waitFor();
    for (let i = 0; i < 4; i++) await revisited.getByRole("button", { name: "Next", exact: true }).click();
    await revisited.getByRole("button", { name: "Finish", exact: true }).click();
    await revisited.waitFor({ state: "hidden" });
    await t.context.close();
  },

  async "reminders show schedule, edit, mute, and delivery state"() {
    const t = await open({ a: [] });
    const due = new Date(Date.now() - 60000).toISOString();
    t.state.reminders = [
      { reminder_id: "rem_done", title: "Filed taxes", due_at_input: due, due_at_utc: due, timezone: "UTC", private: true, status: "completed", delivery: "delivered" },
      { reminder_id: "rem_fail", title: "Call bank", due_at_input: due, due_at_utc: due, timezone: "UTC", private: true, status: "scheduled", delivery: "failed" },
    ];
    await t.signIn("a");
    await t.page.getByRole("heading", { name: "Completed reminders", exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Failed reminder delivery", exact: true }).waitFor();
    await t.page.getByText("Filed taxes", { exact: true }).waitFor();
    await t.page.getByText("Call bank", { exact: true }).waitFor();
    await t.page.getByText("Delivery failed", { exact: false }).waitFor();

    t.state.reminderFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("remind me in 2 minutes to stretch");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    for (let i = 0; i < 40 && t.state.sent.filter((row) => row[0] === "reminder").length < 1; i++) await t.page.waitForTimeout(50);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("remind me in 2 minutes to stretch");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    for (let i = 0; i < 40 && t.state.sent.filter((row) => row[0] === "reminder").length < 2; i++) await t.page.waitForTimeout(50);
    const creates = t.state.sent.filter((row) => row[0] === "reminder");
    assert.equal(creates.length, 2);
    assert.equal(creates[0][1].idempotency_key, creates[1][1].idempotency_key);
    assert.equal((t.state.reminders ?? []).filter((item) => item.title === "stretch").length, 1);
    await t.page.getByText("Saved by the engine. This window does not keep a cloud timer if the engine stops.", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Scheduled reminders", exact: true }).waitFor();
    const scheduled = t.page.locator("section.reminders-card").filter({ hasText: "Scheduled reminders" });
    await scheduled.getByText("stretch", { exact: true }).waitFor();
    const when = await scheduled.getByText("stretch", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    assert.match(when, /\(.+\)/);
    assert.match(when, /scheduled/);

    const nextLocal = new Date(Date.now() + 3600000);
    const localValue = `${nextLocal.getFullYear()}-${String(nextLocal.getMonth() + 1).padStart(2, "0")}-${String(nextLocal.getDate()).padStart(2, "0")}T${String(nextLocal.getHours()).padStart(2, "0")}:${String(nextLocal.getMinutes()).padStart(2, "0")}`;
    await scheduled.getByLabel("New reminder time stretch", { exact: true }).fill(localValue);
    await scheduled.getByRole("button", { name: "Save reminder time", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "reminder-patch"); i++) await t.page.waitForTimeout(50);
    assert.equal(t.state.sent.find((row) => row[0] === "reminder-patch")[2].due_at != null, true);
    await scheduled.getByRole("button", { name: "Cancel reminder", exact: true }).click();
    for (let i = 0; i < 40 && !(t.state.reminders ?? []).some((item) => item.title === "stretch" && item.status === "cancelled"); i++) await t.page.waitForTimeout(50);
    assert.equal((t.state.reminders ?? []).find((item) => item.title === "stretch").status, "cancelled");

    t.state.reminders = [
      { reminder_id: "rem_due", title: "Secret title", due_at_input: due, due_at_utc: due, timezone: "UTC", private: false, status: "scheduled", delivery: "pending" },
    ];
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByText("Private reminder alert", { exact: false }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Mute voice", { exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByText("Reminder sound is muted.", { exact: false }).waitFor();
    await t.page.getByRole("status").filter({ hasText: "Private reminder alert" }).waitFor();
    await t.context.close();
  },

  async "corrections clarify, replace, and stop without repeating uncertainty"() {
    const waiting = review("corr-1", 5);
    waiting.normalized_input = "send the note";
    waiting.steps = [{
      step_id: "s1",
      proposal: {
        action_type: "send_message",
        target_app: "Mail",
        summary: "Send the note",
        recipient: "Sam",
        parameters: { body: "Meet at 3", ambiguous_contacts: ["Sam", "Alex"] },
      },
      decision: { verdict: "require_confirmation", risk_level: "high", reason: "This leaves the device.", rule_id: "r1" },
      status: "pending",
    }];
    const t = await open({ a: [waiting] });
    t.state.permissions = [{ permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true }];
    await t.signIn("a");
    await t.page.getByText("Which contact?", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Approve plan", exact: true }).count(), 0);
    const clarified = review("corr-1", 5);
    clarified.normalized_input = "send the note";
    clarified.approval_digest = "d2";
    clarified.steps = [{
      ...waiting.steps[0],
      proposal: { ...waiting.steps[0].proposal, recipient: "Alex", parameters: { body: "Meet at 3" } },
    }];
    t.state.next = () => clarified;
    t.state.tasks.a = [clarified];
    await t.page.getByRole("button", { name: "Alex", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "plan"); i++) await t.page.waitForTimeout(50);
    assert.equal(t.state.sent.find((row) => row[0] === "plan")[1].recipient, "Alex");
    await t.page.getByText("Recipient: Alex", { exact: false }).waitFor();
    assert.equal(t.state.sent.some((row) => row[0] === "confirm"), false);

    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.calls.includes("POST /tasks/corr-1/cancel"); i++) await t.page.waitForTimeout(50);
    assert.ok(t.state.calls.includes("POST /tasks/corr-1/cancel"), t.state.calls.join("|"));
    for (let i = 0; i < 40 && !(t.state.streams ?? []).length; i++) await t.page.waitForTimeout(50);
    assert.equal((t.state.streams ?? []).length, 1);

    t.state.tasks.a = [task("run-1", "executing", { normalized_input: "open notepad" })];
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByText("Stop cancels at the next safe checkpoint.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.calls.includes("POST /tasks/run-1/cancel"); i++) await t.page.waitForTimeout(50);
    assert.ok(t.state.calls.includes("POST /tasks/run-1/cancel"));

    t.state.tasks.a = [task("maybe-1", "uncertain", { normalized_input: "send the note", mode: "agent" })];
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByText("Outcome uncertain — verify before retrying", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Retry", exact: true }).count(), 0);
    assert.equal((t.state.streams ?? []).length, 1);

    t.state.tasks.a = [task("done-1", "completed", { normalized_input: "send the note" })];
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByRole("heading", { name: "send the note", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Edit target", exact: true }).count(), 0);

    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor({ state: "hidden" });
    assert.equal(t.state.calls.filter((call) => call === "POST /tasks/done-1/cancel").length, 0);
    await t.context.close();
  },

  async "accessibility keeps roles, focus, scale, and text alternatives"() {
    const t = await open({ a: [] });
    t.state.permissions = [{ permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true }];
    await t.signIn("a");
    const nav = t.page.getByRole("navigation", { name: "Primary navigation" });
    await nav.waitFor();
    assert.equal(await nav.getByRole("button", { name: "Assistant", exact: true }).getAttribute("aria-current"), "page");
    const command = t.page.getByRole("textbox", { name: "Command", exact: true });
    await command.waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Attach file", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("heading", { level: 1 }).getAttribute("aria-live"), "polite");
    const unlabeled = await t.page.evaluate(() => {
      const visible = (node) => {
        const style = getComputedStyle(node);
        return style.display !== "none" && style.visibility !== "hidden" && node.getClientRects().length > 0;
      };
      return [...document.querySelectorAll("button, input, select, textarea")].filter((node) => {
        if (!(node instanceof HTMLElement) || !visible(node) || node.getAttribute("aria-hidden") === "true") return false;
        const labelled = node.getAttribute("aria-label") || node.getAttribute("aria-labelledby") || node.closest("label")?.textContent?.trim() || node.textContent?.trim() || node.getAttribute("placeholder");
        return !labelled;
      }).map((node) => node.outerHTML.slice(0, 120));
    });
    assert.deepEqual(unlabeled, []);

    await command.focus();
    const order = [];
    for (let i = 0; i < 4; i++) {
      await t.page.keyboard.press("Tab");
      order.push(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label") || document.activeElement?.textContent?.trim() || ""));
    }
    assert.ok(order.every((name) => name), JSON.stringify(order));
    for (let i = 0; i < 4; i++) await t.page.keyboard.press("Shift+Tab");
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Command");
    const again = [];
    for (let i = 0; i < 4; i++) {
      await t.page.keyboard.press("Tab");
      again.push(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label") || document.activeElement?.textContent?.trim() || ""));
    }
    assert.deepEqual(again, order);
    let ring = "";
    for (let i = 0; i < 8 && !ring; i++) {
      ring = await t.page.evaluate(() => {
        const node = document.activeElement;
        if (!(node instanceof HTMLElement)) return "";
        const style = getComputedStyle(node);
        return style.outlineStyle === "solid" && style.outlineWidth === "3px" ? "solid 3px" : "";
      });
      if (!ring) await t.page.keyboard.press("Tab");
    }
    assert.equal(ring, "solid 3px");

    const opener = t.page.getByRole("button", { name: "Open command palette", exact: true });
    await opener.click();
    const dialog = t.page.getByRole("dialog", { name: "Command palette" });
    await dialog.waitFor();
    assert.equal(await dialog.getAttribute("aria-modal"), "true");
    await t.page.getByRole("searchbox", { name: "Filter commands", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Close command palette", exact: true }).waitFor();
    for (let i = 0; i < 8; i++) await t.page.keyboard.press("Tab");
    assert.equal(await t.page.evaluate(() => Boolean(document.activeElement?.closest('[role="dialog"]'))), true);
    for (let i = 0; i < 8; i++) await t.page.keyboard.press("Shift+Tab");
    assert.equal(await t.page.evaluate(() => Boolean(document.activeElement?.closest('[role="dialog"]'))), true);
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Open command palette");

    await nav.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    const settingsUnlabeled = await t.page.evaluate(() => {
      const visible = (node) => {
        const style = getComputedStyle(node);
        return style.display !== "none" && style.visibility !== "hidden" && node.getClientRects().length > 0;
      };
      return [...document.querySelectorAll("button, input, select, textarea")].filter((node) => {
        if (!(node instanceof HTMLElement) || !visible(node) || node.getAttribute("aria-hidden") === "true") return false;
        const labelled = node.getAttribute("aria-label") || node.getAttribute("aria-labelledby") || node.closest("label")?.textContent?.trim() || node.textContent?.trim() || node.getAttribute("placeholder");
        return !labelled;
      }).map((node) => node.outerHTML.slice(0, 120));
    });
    assert.deepEqual(settingsUnlabeled, []);
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    assert.equal(await t.page.getByLabel("Text scale", { exact: true }).inputValue(), "130");
    await nav.getByRole("button", { name: "Assistant", exact: true }).click();
    const paletteLabel = await t.page.getByRole("button", { name: "Open command palette", exact: true }).evaluate((node) => ({ scroll: node.scrollWidth, client: node.clientWidth, text: node.textContent?.trim() }));
    assert.equal(paletteLabel.text, "Open command palette");
    assert.ok(paletteLabel.scroll <= paletteLabel.client + 1, JSON.stringify(paletteLabel));
    await command.fill("password=hunter2");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const notice = t.page.getByText("That looks like a password, code or other secret, so Vayu didn’t use or save it.", { exact: true });
    await notice.waitFor();
    const noticeBox = await notice.evaluate((node) => ({ scroll: node.scrollWidth, client: node.clientWidth, text: node.textContent }));
    assert.equal(noticeBox.text, "That looks like a password, code or other secret, so Vayu didn’t use or save it.");
    assert.ok(noticeBox.scroll <= noticeBox.client + 1, JSON.stringify(noticeBox));

    const focusContrast = async () => {
      await t.page.keyboard.press("Tab");
      return t.page.evaluate(() => {
        const node = document.activeElement;
        if (!(node instanceof HTMLElement)) return 0;
        const style = getComputedStyle(node);
        const parse = (value) => (value.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
        const lum = (rgb) => {
          const channel = rgb.map((part) => {
            const scaled = part / 255;
            return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
          });
          return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
        };
        const shell = getComputedStyle(document.querySelector(".shell"));
        const lighter = Math.max(lum(parse(style.outlineColor)), lum(parse(shell.backgroundColor)));
        const darker = Math.min(lum(parse(style.outlineColor)), lum(parse(shell.backgroundColor)));
        return (lighter + 0.05) / (darker + 0.05);
      });
    };
    await nav.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("light");
    assert.ok(await focusContrast() >= 3, "light focus");
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("dark");
    assert.ok(await focusContrast() >= 3, "dark focus");
    const ink = await t.page.locator(".shell").evaluate((node) => {
      const parse = (value) => (value.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
      const lum = (rgb) => {
        const channel = rgb.map((part) => {
          const scaled = part / 255;
          return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
      };
      const style = getComputedStyle(node);
      const lighter = Math.max(lum(parse(style.color)), lum(parse(style.backgroundColor)));
      const darker = Math.min(lum(parse(style.color)), lum(parse(style.backgroundColor)));
      return (lighter + 0.05) / (darker + 0.05);
    });
    assert.ok(ink >= 4.5, `ink ${ink}`);

    await nav.getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening", exact: true }).waitFor();
    assert.equal(await t.page.locator("canvas").getAttribute("aria-label"), "Live microphone activity");
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening", exact: true }).waitFor({ state: "hidden" });
    await nav.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Mute voice", { exact: true }).click();
    await nav.getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("status").filter({ hasText: "Microphone and playback are muted." }).waitFor();

    await nav.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Accessibility", exact: true }).click();
    const motionBox = t.page.getByLabel("Accessibility reduced motion", { exact: true });
    if (await motionBox.isChecked()) await motionBox.click();
    await nav.getByRole("button", { name: "Assistant", exact: true }).click();
    const moving = await t.page.getByRole("button", { name: "Send", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration);
    await nav.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Accessibility", exact: true }).click();
    await motionBox.click();
    await nav.getByRole("button", { name: "Assistant", exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    assert.equal(await t.page.getByRole("button", { name: "Send", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration), "0s");
    await nav.getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Accessibility", exact: true }).click();
    await motionBox.click();
    await t.page.emulateMedia({ reducedMotion: "reduce" });
    await t.page.waitForFunction(() => document.querySelector(".shell")?.getAttribute("data-reduced-motion") === "true");
    await nav.getByRole("button", { name: "Assistant", exact: true }).click();
    assert.equal(await t.page.getByRole("button", { name: "Send", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration), "0s");
    assert.notEqual(moving, "0s");
    assert.equal(await t.page.locator("input[aria-label*='aptic' i], button[aria-label*='aptic' i]").count(), 0);

    await t.page.emulateMedia({ reducedMotion: "no-preference" });
    t.state.next = () => task("typed-alt", "completed", { normalized_input: "list notes", summary: "Two notes are saved." });
    await command.fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "list notes", exact: true }).waitFor();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    assert.equal(await t.page.getByRole("button", { name: "Dictate", exact: true }).count(), 1);
    await t.context.close();
  },

  async "responsive layout keeps controls reachable across sizes and locales"() {
    const due = "2026-12-30T15:04:00Z";
    const t = await open({
      a: [],
    });
    t.state.reminders = [
      { reminder_id: "rem_locale", title: "Locale check", due_at_input: due, due_at_utc: due, timezone: "UTC", private: true, status: "scheduled", delivery: "pending" },
    ];
    await t.signIn("a");
    const pageOverflow = async () => t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    const destinations = ["Assistant", "Inspector", "Activity", "Memory", "Permissions", "Settings"];
    for (const size of [
      { width: 390, height: 844 },
      { width: 844, height: 390 },
      { width: 768, height: 1024 },
      { width: 1280, height: 800 },
    ]) {
      await t.page.setViewportSize(size);
      for (const name of destinations) {
        await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name, exact: true }).waitFor();
      }
      await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
      await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
      await t.page.getByRole("button", { name: "Send", exact: true }).waitFor();
      assert.ok(await pageOverflow() <= 1, `${size.width}x${size.height} overflow ${await pageOverflow()}`);
    }

    await t.page.setViewportSize({ width: 390, height: 844 });
    const navSize = await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).evaluate((node) => parseFloat(getComputedStyle(node.querySelector("span") || node).fontSize));
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("Display language", { exact: true }).selectOption("en-XA");
    await t.page.getByRole("navigation", { name: "[Prîmàrý nàvîgàtîön]" }).getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await t.page.getByRole("textbox", { name: "[Cömmànd]", exact: true }).waitFor();
    const largeNav = await t.page.getByRole("navigation", { name: "[Prîmàrý nàvîgàtîön]" }).locator("button span").first().evaluate((node) => parseFloat(getComputedStyle(node).fontSize));
    assert.ok(largeNav >= navSize, `${largeNav} ${navSize}`);
    assert.ok(await pageOverflow() <= 1, `long overflow ${await pageOverflow()}`);
    await t.page.getByRole("button", { name: "[Sènd còmmànd]", exact: true }).waitFor();

    assert.match(await t.page.locator('meta[name="viewport"]').getAttribute("content"), /viewport-fit=cover/);
    assert.match(await t.page.evaluate(() => [...document.styleSheets].flatMap((sheet) => {
      try { return [...sheet.cssRules].map((rule) => rule.cssText); } catch { return []; }
    }).join("\n")), /safe-area-inset-top/);

    await t.page.setViewportSize({ width: 1280, height: 800 });
    await t.page.getByRole("navigation", { name: "[Prîmàrý nàvîgàtîön]" }).getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await t.page.getByRole("navigation", { name: "[Sèttîngs sèctîöns]" }).getByRole("button", { name: "[Gènèràl sèttîngs]", exact: true }).click();
    await t.page.getByText("nöt dîsplày-tèstèd", { exact: false }).waitFor();
    await t.page.getByLabel("[Dîsplày làngüàgè]", { exact: true }).selectOption("ar-XA");
    await t.page.waitForFunction(() => document.documentElement.dir === "rtl");
    await t.page.getByText("جزئية", { exact: false }).waitFor();
    const rtl = await t.page.evaluate(() => {
      const aside = document.querySelector("aside");
      const main = document.querySelector("main");
      if (!(aside instanceof HTMLElement) || !(main instanceof HTMLElement)) return false;
      return aside.getBoundingClientRect().left > main.getBoundingClientRect().left;
    });
    assert.equal(rtl, true);

    const speech = t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "المساعد", exact: true });
    await speech.click();
    const speechBox = t.page.getByLabel("لغة الكلام", { exact: true });
    await speechBox.selectOption("hi-IN");
    await t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "الإعدادات", exact: true }).click();
    await t.page.getByRole("navigation", { name: "أقسام الإعدادات" }).getByRole("button", { name: "عام", exact: true }).click();
    await t.page.getByLabel("لغة العرض", { exact: true }).selectOption("en");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    assert.equal(await t.page.getByLabel("Speech language", { exact: true }).inputValue(), "hi-IN");

    const englishWhen = await t.page.evaluate((value) => new Date(value).toLocaleString("en", { timeZone: "UTC" }), due);
    const arabicWhen = await t.page.evaluate((value) => new Date(value).toLocaleString("ar", { timeZone: "UTC" }), due);
    assert.notEqual(englishWhen, arabicWhen);
    await t.page.getByText("Locale check", { exact: true }).waitFor();
    await t.page.getByText(englishWhen, { exact: false }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("Display language", { exact: true }).selectOption("ar-XA");
    await t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "المساعد", exact: true }).click();
    await t.page.getByText(arabicWhen, { exact: false }).waitFor();
    await t.page.getByText("التسليم", { exact: false }).waitFor();
    await t.context.close();

    const hi = await open({ a: [] }, { deviceScaleFactor: 2, viewport: { width: 1280, height: 800 } });
    await hi.signIn("a");
    assert.equal(await hi.page.evaluate(() => window.devicePixelRatio), 2);
    assert.equal(await hi.page.evaluate(() => parseFloat(getComputedStyle(document.body).fontSize)), 16);
    await hi.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await hi.page.getByRole("button", { name: "Send", exact: true }).waitFor();
    assert.ok(await hi.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth) <= 1);
    await hi.context.close();
  },

  async "owner dashboard stays separate, disclosed, and responsive"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("status").filter({ hasText: "Paired" }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Owner AI Vault", exact: true }).count(), 0);
    assert.equal(await t.page.getByLabel("API secret value", { exact: true }).count(), 0);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Owner AI Vault", exact: true }).click();
    await t.page.getByText("This owner dashboard is separate from the assistant. Ordinary commands stay on Assistant.", { exact: true }).waitFor();
    await t.page.getByRole("status").filter({ hasText: "Owner vault loaded." }).waitFor();
    await t.page.getByText("Desk key", { exact: false }).waitFor();
    await t.page.getByText("sk-abcd", { exact: false }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "Model catalog", exact: true }).count(), 0);
    assert.equal(await t.page.getByRole("heading", { name: "Sanitized vault audit", exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Show advanced inspection", exact: true }).click();
    await t.page.getByRole("heading", { name: "Model catalog", exact: true }).waitFor();
    await t.page.getByText("Local rules", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Spend oversight (estimated)", exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Sanitized vault audit", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Hide advanced inspection", exact: true }).click();
    await t.page.getByRole("heading", { name: "Model catalog", exact: true }).waitFor({ state: "hidden" });

    t.state.vaultFail = true;
    await t.page.locator(".owner-vault").getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByRole("status").filter({ hasText: "Failed to load owner vault." }).waitFor();
    t.state.vaultFail = false;

    await t.page.setViewportSize({ width: 390, height: 844 });
    await t.page.getByRole("heading", { name: "Owner AI Vault", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Show advanced inspection", exact: true }).click();
    await t.page.getByRole("heading", { name: "Model catalog", exact: true }).waitFor();
    assert.ok(await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth) <= 1);
    await t.page.getByRole("button", { name: "Back to settings", exact: true }).click();
    await t.page.getByRole("button", { name: "Back to Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    assert.equal(await t.page.getByText("Desk key", { exact: false }).count(), 0);
    await t.context.close();

    const member = await open({ a: [] });
    member.state.role = "user";
    await member.signIn("a");
    await member.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await member.page.getByRole("navigation", { name: "Settings sections" }).waitFor();
    assert.equal(await member.page.getByRole("button", { name: "Owner AI Vault", exact: true }).count(), 0);
    await member.context.close();
  },

  async "owner credentials show status, confirmation, and retry"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.credentials = [
      { credential_id: "cred_1", provider: "openai", label: "Desk key", project_group: "default", quota_identity: "q", status: "enabled", health: "healthy", source: "vault", masked_hint: "sk-abcd", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" },
      { credential_id: "cred_2", provider: "gemini", label: "Lab key", project_group: "lab", quota_identity: "q", status: "enabled", health: "untested", source: "vault", masked_hint: "sk-efgh", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" },
      { credential_id: "cred_3", provider: "anthropic", label: "Old key", project_group: "default", quota_identity: "q", status: "disabled", health: "healthy", source: "vault", masked_hint: "sk-ijkl", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" },
      { credential_id: "cred_4", provider: "openrouter", label: "Expired key", project_group: "default", quota_identity: "q", status: "enabled", health: "expired", source: "vault", masked_hint: "sk-mnop", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" },
      { credential_id: "cred_5", provider: "nvidia", label: "Capped key", project_group: "default", quota_identity: "q", status: "enabled", health: "limited", source: "vault", masked_hint: "sk-qrst", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" },
      { credential_id: "cred_6", provider: "custom", label: "Broken key", project_group: "default", quota_identity: "q", status: "enabled", health: "invalid", source: "vault", masked_hint: "sk-uvwx", version: 1, has_secret: true, reentry_required: true, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" },
    ];
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Owner AI Vault", exact: true }).click();
    await t.page.getByText("Healthy", { exact: true }).waitFor();
    await t.page.getByText("Untested", { exact: true }).waitFor();
    await t.page.locator("span.badge").filter({ hasText: /^Disabled$/ }).waitFor();
    await t.page.getByText("Expired", { exact: true }).waitFor();
    await t.page.getByText("Limited", { exact: true }).waitFor();
    await t.page.getByText("Invalid", { exact: true }).waitFor();
    await t.page.getByLabel("Vault provider", { exact: true }).selectOption("gemini");
    await t.page.getByText("Paste the gemini key from that provider. It is stored write-only and is not shown again.", { exact: true }).waitFor();
    await t.page.getByLabel("Credential label", { exact: true }).fill("Desk key");
    await t.page.getByRole("status").filter({ hasText: "A credential named Desk key is already stored. Saving adds another key with the same label." }).waitFor();
    assert.equal(await t.page.getByLabel("API secret value", { exact: true }).getAttribute("type"), "password");
    await t.page.getByRole("button", { name: "Show advanced inspection", exact: true }).click();
    const validated = await t.page.evaluate(() => new Date("2026-12-30T10:00:00Z").toLocaleTimeString("en"));
    await t.page.getByText(`Last validated ${validated}`, { exact: false }).waitFor();
    await t.page.getByLabel("Credential label", { exact: true }).fill("");
    await t.page.getByLabel("Search vault credentials", { exact: true }).fill("Lab");
    await t.page.locator(".owner-vault").getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByRole("heading", { name: "Stored credentials (1)", exact: true }).waitFor();
    await t.page.getByText("Lab key", { exact: false }).waitFor();
    assert.equal(await t.page.locator(".vault-list").first().getByText("Desk key", { exact: false }).count(), 0);
    await t.page.getByLabel("Search vault credentials", { exact: true }).fill("");
    t.state.credentials = Array.from({ length: 11 }, (_, index) => ({ credential_id: `page_${index}`, provider: "openai", label: `Page key ${index}`, project_group: "default", quota_identity: "q", status: "enabled", health: "healthy", source: "vault", masked_hint: "sk-page", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" }));
    await t.page.locator(".owner-vault").getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByText("Page key 0", { exact: false }).waitFor();
    assert.equal(await t.page.getByText("Page key 10", { exact: false }).count(), 0);
    await t.page.getByRole("button", { name: "Next", exact: true }).click();
    await t.page.getByText("Page key 10", { exact: false }).waitFor();
    t.state.credentials = [{ credential_id: "cred_1", provider: "openai", label: "Desk key", project_group: "default", quota_identity: "q", status: "enabled", health: "healthy", source: "vault", masked_hint: "sk-abcd", version: 1, has_secret: true, reentry_required: false, models: [], created_at: "2026-12-30T10:00:00Z", updated_at: "2026-12-30T10:00:00Z" }];
    await t.page.locator(".owner-vault").getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.locator(".vault-list").first().getByText("Desk key", { exact: false }).waitFor();
    await t.page.getByLabel("Credential label", { exact: true }).fill("Retry key");
    t.state.credentialAddFail = true;
    await t.page.getByLabel("API secret value", { exact: true }).fill("stand-in-secret");
    await t.page.getByRole("button", { name: "Save credential", exact: true }).click();
    await t.page.getByRole("button", { name: "Retry credential save", exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("API secret value", { exact: true }).inputValue(), "");
    await t.page.getByLabel("API secret value", { exact: true }).fill("stand-in-secret");
    await t.page.getByRole("button", { name: "Retry credential save", exact: true }).click();
    await t.page.locator(".vault-list").first().getByText("Retry key", { exact: false }).waitFor();
    assert.ok(!(await t.page.locator("body").innerText()).includes("stand-in-secret"));
    t.state.credentialStatusFail = true;
    await t.page.getByRole("button", { name: "Disable", exact: true }).first().click();
    await t.page.getByRole("button", { name: "Retry credential action", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Retry credential action", exact: true }).click();
    await t.page.getByText("Credential disabled.", { exact: true }).waitFor();
    let revokeText = "";
    t.page.on("dialog", (dialog) => { revokeText = dialog.message(); });
    await t.page.getByRole("button", { name: "Revoke Retry key", exact: true }).click();
    await t.page.getByText("Credential revoked and deleted immediately.", { exact: true }).waitFor();
    assert.equal(revokeText, "Revoke and remove 'Retry key' from the owner vault? Later requests cannot use this key. Other credentials stay unchanged.");
    assert.equal(await t.page.locator(".vault-list").first().getByText("Retry key", { exact: false }).count(), 0);
    await t.context.close();

    const member = await open({ a: [] });
    member.state.role = "user";
    await member.signIn("a");
    await member.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await member.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "AI", exact: true }).click();
    await member.page.getByRole("heading", { name: "AI provider", exact: true }).waitFor();
    assert.equal(await member.page.getByLabel("API secret value", { exact: true }).count(), 0);
    assert.equal(await member.page.getByRole("button", { name: "Save credential", exact: true }).count(), 0);
    assert.equal(await member.page.getByRole("button", { name: "Owner AI Vault", exact: true }).count(), 0);
    await member.context.close();
  },

  async "task progress shows objective, checklist, and reasons"() {
    const t = await open({
      a: [task("visit-plan", "planned", {
        mode: "plan",
        normalized_input: "draft a visit",
        summary: "A visit is proposed.",
        steps: [
          { step_id: "s1", status: "completed", proposal: { action_type: "calendar", summary: "Find the visit", target_app: "Calendar" }, decision: { verdict: "allow", risk_level: "low", reason: "Read only", rule_id: "r1" } },
          { step_id: "s2", status: "skipped", proposal: { action_type: "message", summary: "Send the visit" }, decision: { verdict: "require_confirmation", risk_level: "high", reason: "The recipient was not confirmed", rule_id: "r2" }, result_summary: "Skipped" },
        ],
      })],
    });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").filter({ hasText: "draft a visit" });
    await card.getByText("Objective", { exact: true }).waitFor();
    await card.getByText("Context: desktop", { exact: true }).waitFor();
    await card.getByText("Checklist", { exact: true }).waitFor();
    await card.getByText("1 of 2 steps succeeded.", { exact: true }).waitFor();
    await card.getByText("This step needs Calendar.", { exact: true }).waitFor();
    await card.getByText("This step needs approval before it runs.", { exact: true }).waitFor();
    await card.getByText("Reason: The recipient was not confirmed", { exact: true }).waitFor();
    await card.getByText("No time estimate is shown because this task has no measured duration.", { exact: true }).waitFor();
    assert.equal(await card.getByText("%", { exact: false }).count(), 0);
    await card.getByRole("button", { name: "Run in Agent mode", exact: true }).waitFor();
    await t.context.close();
  },

  async "visual system keeps tokens, mark, density, and contrast"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.locator(".brand .vayu-mark").first().waitFor();
    assert.equal(await t.page.locator(".brand").first().innerText(), "VAYU");
    const tokens = await t.page.evaluate(() => {
      const style = getComputedStyle(document.querySelector(".shell"));
      return {
        bg: style.getPropertyValue("--bg").trim(),
        accent: style.getPropertyValue("--accent").trim(),
        radius: style.getPropertyValue("--radius-md").trim(),
        pad: style.getPropertyValue("--density-pad").trim(),
        font: style.getPropertyValue("--font-sans").trim(),
      };
    });
    assert.equal(tokens.radius, "14px");
    assert.match(tokens.font, /Segoe UI|Inter|system-ui/);
    assert.ok(tokens.bg && tokens.accent);
    const send = t.page.getByRole("button", { name: "Send", exact: true });
    const box = await send.boundingBox();
    assert.ok(box && box.height >= 44 && box.width >= 44, JSON.stringify(box));
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("light");
    await t.page.getByLabel("Density", { exact: true }).selectOption("comfortable");
    const comfy = await t.page.evaluate(() => getComputedStyle(document.querySelector(".shell")).getPropertyValue("--density-pad").trim());
    await t.page.getByLabel("Density", { exact: true }).selectOption("compact");
    const compact = await t.page.evaluate(() => getComputedStyle(document.querySelector(".shell")).getPropertyValue("--density-pad").trim());
    assert.equal(comfy, "22px");
    assert.equal(compact, "14px");
    await t.page.getByRole("button", { name: "Sample action", exact: true }).click();
    await t.page.getByRole("status").filter({ hasText: "Sample action ran." }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Sample disabled", exact: true }).isDisabled(), true);
    assert.equal(await t.page.getByRole("button", { name: "Sample loading", exact: true }).getAttribute("aria-busy"), "true");
    assert.equal(await t.page.getByLabel("Sample field", { exact: true }).getAttribute("aria-invalid"), "true");
    await t.page.getByRole("alert").filter({ hasText: "Sample error" }).waitFor();
    const motion = t.page.getByLabel("Reduced motion", { exact: true });
    if (!(await motion.isChecked())) await motion.click();
    assert.equal(await t.page.getByRole("button", { name: "Sample action", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration), "0s");
    const measure = async () => t.page.evaluate(() => {
      const parse = (value) => (value.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
      const lum = (rgb) => {
        const channel = rgb.map((part) => {
          const scaled = part / 255;
          return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
      };
      const ratio = (fg, bg) => {
        const lighter = Math.max(lum(parse(fg)), lum(parse(bg)));
        const darker = Math.min(lum(parse(fg)), lum(parse(bg)));
        return (lighter + 0.05) / (darker + 0.05);
      };
      const shell = getComputedStyle(document.querySelector(".shell"));
      const probe = document.createElement("span");
      probe.style.color = shell.getPropertyValue("--accent");
      probe.style.background = shell.getPropertyValue("--wash");
      document.body.append(probe);
      const accent = getComputedStyle(probe);
      const accentRatio = ratio(accent.color, accent.backgroundColor);
      probe.style.color = shell.getPropertyValue("--warn");
      probe.style.background = shell.getPropertyValue("--card");
      const warn = getComputedStyle(probe);
      const warnRatio = ratio(warn.color, warn.backgroundColor);
      probe.remove();
      return { ink: ratio(shell.color, shell.backgroundColor), accent: accentRatio, warn: warnRatio };
    });
    for (const theme of ["light", "dark"]) {
      await t.page.getByLabel("Theme mode", { exact: true }).selectOption(theme);
      const got = await measure();
      assert.ok(got.ink >= 4.5, `${theme} ink ${got.ink}`);
      assert.ok(got.accent >= 4.5, `${theme} accent ${got.accent}`);
      assert.ok(got.warn >= 4.5, `${theme} warn ${got.warn}`);
    }
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "About", exact: true }).click();
    await t.page.getByText("The Vayu mark is an original wind glyph. Interface icons come from Lucide under the ISC license.", { exact: true }).waitFor();
    await t.page.setViewportSize({ width: 390, height: 844 });
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.ok(await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth) <= 1);
    await t.context.close();
  },

  async "browser page keeps chat and labels missing native control"() {
    const t = await open({ a: [] }, { browser: true });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("This browser page cannot use the tray, always-on-top control, or PC control. Open the Windows app to enable those.", { exact: true }).waitFor();
    assert.equal(await t.page.evaluate(() => Boolean(window.isTauri || window.__TAURI_INTERNALS__)), false);
    t.state.next = () => task("browser-chat", "completed", { normalized_input: "what time is it", raw_input: "what time is it", summary: "Browser chat finished." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("what time is it");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "what time is it" }).waitFor();
    await t.page.getByText("Browser chat finished.", { exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.text, "what time is it");
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    await t.page.evaluate(() => {
      navigator.mediaDevices.getUserMedia = async () => {
        throw new DOMException("denied", "NotAllowedError");
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Microphone access denied. Check browser permissions." }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("type after denial");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "type after denial");
    await t.page.reload();
    await t.page.getByLabel("Pairing key").waitFor();
    await t.signIn("a");
    await t.page.getByText("This browser page cannot use the tray, always-on-top control, or PC control. Open the Windows app to enable those.", { exact: true }).waitFor();
    await t.page.clock.fastForward(3600001);
    await t.page.getByText("Session expired. Pair again.").waitFor();
    await t.signIn("a");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.context.close();
  },

  async "speech output stops, stays muted, and keeps the text readable"() {
    const t = await open({ a: [task("spoken", "completed", { normalized_input: "read this", raw_input: "read this", summary: "First sentence. Second sentence." })] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.waitForFunction(() => speechSynthesis.getVoices().some((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")));
    const voiceUri = await t.page.evaluate(() => speechSynthesis.getVoices().find((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")).voiceURI);
    await t.page.evaluate(() => {
      window.__spoken = [];
      window.__utterances = [];
      const cancel = window.speechSynthesis.cancel.bind(window.speechSynthesis);
      window.speechSynthesis.speak = (utterance) => {
        window.__spoken.push({ text: utterance.text, rate: utterance.rate, voice: utterance.voice?.voiceURI || "" });
        window.__utterances.push(utterance);
      };
      window.speechSynthesis.cancel = () => {
        window.__cancelled = (window.__cancelled || 0) + 1;
        return cancel();
      };
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("TTS voice", { exact: true }).selectOption(voiceUri);
    await t.page.getByLabel("Playback speed", { exact: true }).fill("1.25");
    await t.page.getByText("Playback speed (1.25×)", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.getByRole("heading", { name: "Speaking" }).waitFor();
    assert.deepEqual(await t.page.evaluate(() => window.__spoken.at(-1)), { text: "First sentence.", rate: 1.25, voice: voiceUri });
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("heading", { name: "Speaking" }).waitFor({ state: "hidden" });
    assert.ok((await t.page.evaluate(() => window.__cancelled || 0)) >= 1);
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.waitForFunction(() => window.__spoken.some((row) => row.text === "First sentence." && row.rate === 1.25));
    await t.page.evaluate(() => window.__utterances.at(-1).onend?.());
    await t.page.waitForFunction(() => window.__spoken.some((row) => row.text === "Second sentence."));
    const older = await t.page.evaluateHandle(() => window.__utterances.at(-1));
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await older.evaluate((utterance) => utterance.onend?.());
    await t.page.getByRole("heading", { name: "Speaking" }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Mute voice", { exact: true }).click();
    const beforeMute = await t.page.evaluate(() => window.__spoken.length);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Audio output is muted." }).waitFor();
    assert.equal(await t.page.evaluate(() => window.__spoken.length), beforeMute);
    await t.page.locator("section[aria-label='Assistant result'] .answer-body p").getByText("First sentence. Second sentence.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Mute voice", { exact: true }).click();
    await t.page.evaluate(() => {
      window.speechSynthesis.getVoices = () => [];
      window.speechSynthesis.dispatchEvent(new Event("voiceschanged"));
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "No local playback voice for this language." }).waitFor();
    await t.page.locator("section[aria-label='Assistant result'] .answer-body p").getByText("First sentence. Second sentence.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "floating orb states stay labeled and motion stays bounded"() {
    const t = await open({ a: [] }, { browser: true });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const orb = t.page.locator(".orb-root");
    await orb.waitFor();
    assert.equal(await orb.getAttribute("data-orb-state"), "idle");
    assert.equal(await t.page.getByRole("meter", { name: "Live microphone signal level" }).count(), 0);
    assert.equal(await orb.locator(".orb-ring").evaluate((node) => getComputedStyle(node).animationName), "vayu-orb-idle");
    await t.page.emulateMedia({ reducedMotion: "reduce" });
    assert.equal(await orb.locator(".orb-ring").evaluate((node) => getComputedStyle(node).animationName), "none");
    await t.page.emulateMedia({ reducedMotion: "no-preference" });
    await t.page.addInitScript(() => {
      navigator.getBattery = async () => ({
        level: 0.1,
        charging: false,
        addEventListener() {},
        removeEventListener() {},
      });
    });
    await t.page.reload();
    await t.signIn("a");
    if (await skip.isVisible()) await skip.click();
    await t.page.locator(".orb-root").waitFor();
    assert.equal(await t.page.locator(".orb-root").getAttribute("data-orb-motion"), "reduced");
    await t.page.getByRole("button", { name: /Vayu floating orb: Idle/ }).click();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Idle", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.locator('.orb-root[data-orb-state="listening"]').waitFor();
    const meter = t.page.getByRole("meter", { name: "Live microphone signal level" });
    await meter.waitFor();
    const level = Number(await meter.getAttribute("aria-valuenow"));
    assert.ok(level >= 0 && level <= 100, String(level));
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    const slow = gate();
    t.state.next = () => review("orb-review");
    t.state.hold["/commands/stream"] = slow.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("what time is it");
    await t.page.locator('button[aria-label="Send"]').click();
    await t.page.locator('.orb-root[data-orb-state="thinking"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Thinking", { exact: true }).waitFor();
    slow.open();
    await t.page.locator('.orb-root[data-orb-state="awaiting_approval"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Waiting for approval", { exact: true }).waitFor();
    await t.page.evaluate(() => window.dispatchEvent(new Event("offline")));
    await t.page.locator('.orb-root[data-orb-state="offline"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Offline", { exact: true }).waitFor();
    t.state.tasks.a = [review("orb-review")];
    await t.page.evaluate(() => window.dispatchEvent(new Event("online")));
    await t.page.locator('.orb-root[data-orb-state="awaiting_approval"]').waitFor();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).click();
    t.state.tasks.a = [task("orb-review", "cancelled")];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Approve plan", exact: true }).waitFor({ state: "hidden" });
    const planButton = t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Plan", exact: true });
    assert.equal(await planButton.count(), 1);
    await planButton.click();
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Agent mode"] button[aria-pressed="true"]')?.textContent === "Plan");
    const planHold = gate();
    t.state.next = () => task("orb-plan", "planned", { mode: "plan", normalized_input: "draft a visit", summary: "A visit is proposed." });
    t.state.hold["/commands/stream"] = planHold.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("draft a visit");
    await t.page.locator('button[aria-label="Send"]').click();
    await t.page.locator('.orb-root[data-orb-state="planning"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Planning", { exact: true }).waitFor();
    planHold.open();
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Agent", exact: true }).click();
    const runHold = gate();
    t.state.next = () => task("orb-run", "executing", { normalized_input: "open notes" });
    t.state.hold["/commands/stream"] = runHold.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.locator('button[aria-label="Send"]').click();
    runHold.open();
    await t.page.locator('.orb-root[data-orb-state="executing"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Applying", { exact: true }).waitFor();
    t.state.tasks.a = [task("orb-run", "completed", { normalized_input: "open notes", summary: "Notes opened." })];
    await t.page.getByLabel("Refresh").click();
    await t.page.locator('.orb-root[data-orb-state="completed"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Completed", { exact: true }).waitFor();
    t.state.next = () => task("orb-fail", "failed", { normalized_input: "open missing", summary: "The action failed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open missing");
    await t.page.locator('button[aria-label="Send"]').click();
    await t.page.locator('.orb-root[data-orb-state="error"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Failed", { exact: true }).waitFor();
    t.state.tasks.a = [task("orb-speak", "completed", { normalized_input: "read this", summary: "Spoken result." })];
    await t.page.getByLabel("Refresh").click();
    await t.page.waitForFunction(() => speechSynthesis.getVoices().some((voice) => voice.localService));
    await t.page.evaluate(() => {
      window.speechSynthesis.speak = () => {};
      window.speechSynthesis.pause = () => {};
      window.speechSynthesis.resume = () => {};
      window.speechSynthesis.cancel = () => {};
    });
    await t.page.locator("article.task-card").filter({ hasText: "read this" }).getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.locator('.orb-root[data-orb-state="speaking"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Speaking", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Pause", exact: true }).click();
    await t.page.locator('.orb-root[data-orb-state="paused"]').waitFor();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByText("Paused", { exact: true }).waitFor();
    await t.context.close();
  },

  async "voice settings list devices and stop a stale input stream"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      navigator.mediaDevices.enumerateDevices = async () => [
        { deviceId: "mic-a", kind: "audioinput", label: "Desk mic", groupId: "a" },
        { deviceId: "mic-b", kind: "audioinput", label: "Headset mic", groupId: "b" },
        { deviceId: "spk-a", kind: "audiooutput", label: "Desk speaker", groupId: "a" },
      ];
      window.__tracks = [];
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async (constraints) => {
        const stream = dest.stream.clone();
        const track = stream.getTracks()[0];
        const stop = track.stop.bind(track);
        const row = { deviceId: constraints.audio.deviceId?.exact || "", stopped: false };
        track.stop = () => { row.stopped = true; stop(); };
        window.__tracks.push(row);
        return stream;
      };
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Processing:", { exact: false }).waitFor();
    await t.page.getByText("Local Vosk WASM when model installed (browser fallback asks consent).", { exact: true }).waitFor();
    await t.page.getByText("Requested from OS/browser audio driver (no synthetic fake filter).", { exact: true }).waitFor();
    await t.page.getByText("Push-to-talk is default. Hands-free shows a persistent mic indicator when active.", { exact: true }).waitFor();
    await t.page.getByText("Spoken replies use the system output. This playback path cannot choose a different device.", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Output device", { exact: true }).isDisabled(), true);
    await t.page.getByRole("button", { name: "Refresh audio devices", exact: true }).click();
    await t.page.getByLabel("Microphone device", { exact: true }).selectOption("mic-b");
    assert.equal(await t.page.getByLabel("Microphone device", { exact: true }).locator("option", { hasText: "Headset mic" }).count(), 1);
    assert.equal(await t.page.getByLabel("Output device", { exact: true }).locator("option", { hasText: "Desk speaker" }).count(), 1);
    await t.page.getByRole("button", { name: "Test mic", exact: true }).click();
    await t.page.getByRole("button", { name: "Testing…", exact: true }).waitFor();
    assert.equal(await t.page.evaluate(() => window.__tracks.at(-1).deviceId), "mic-b");
    await t.page.getByLabel("Microphone device", { exact: true }).selectOption("mic-a");
    await t.page.getByRole("button", { name: "Test mic", exact: true }).waitFor();
    assert.equal(await t.page.evaluate(() => window.__tracks[0].stopped), true);
    await t.page.getByLabel("Voice language setting", { exact: true }).waitFor();
    await t.page.getByLabel("TTS voice", { exact: true }).waitFor();
    await t.page.getByLabel("Playback speed", { exact: true }).waitFor();
    await t.context.close();
  },

  async "audio capture pauses, resumes, and releases on stop"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      const original = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
      window.__tracks = [];
      navigator.mediaDevices.getUserMedia = async (constraints) => {
        const stream = await original(constraints);
        stream.getTracks().forEach((track) => {
          const stop = track.stop.bind(track);
          const row = { stopped: false };
          track.stop = () => { row.stopped = true; stop(); };
          window.__tracks.push(row);
        });
        return stream;
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Pause", exact: true }).click();
    await t.page.getByRole("heading", { name: "Paused", exact: true }).waitFor();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => window.__tracks.every((row) => row.stopped)), true);
    await t.page.getByRole("button", { name: "Resume", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => window.__tracks.every((row) => row.stopped)), true);
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.evaluate(() => window.dispatchEvent(new Event("pagehide")));
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => window.__tracks.every((row) => row.stopped)), true);
    const stored = await t.page.evaluate(() => JSON.stringify({ ...localStorage }));
    assert.doesNotMatch(stored, /audio|recording/i);
    await t.context.close();
  },

  async "recognition stays partial until the final transcript"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list cal" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Partial recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list cal");
    assert.equal(await t.page.getByText("Recognizer confidence", { exact: false }).count(), 0);
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 0);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list calendar", confidence: 0.4 }], { isFinal: true })],
      });
    });
    await t.page.getByText("Final recognition. Review the recognized text before sending. Recognizer confidence 0.40.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list calendar");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list calendar notes");
    await t.page.evaluate(() => {
      window.__rec.onerror?.({ error: "network" });
    });
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list calendar notes");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed after recognition error");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed after recognition error");
    assert.equal(t.state.calls.filter((call) => call.includes("/voice/transcribe")).length, 0);
    await t.context.close();
  },

  async "browser speech asks before a non-local recognition path"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      window.__confirm = [];
      window.confirm = (message) => {
        window.__confirm.push(message);
        return window.__allowCloud === true;
      };
      window.__allowCloud = false;
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__confirm.length === 1);
    assert.match(await t.page.evaluate(() => window.__confirm[0]), /may send audio to its speech provider/);
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    assert.equal(await t.page.getByRole("heading", { name: "Listening", exact: true }).count(), 0);
    await t.page.evaluate(() => { window.__allowCloud = true; });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call.includes("/voice/transcribe")).length, 0);
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.context.close();
  },

  async "stale tokens, another account, an offline device, and a revoked session stay closed"() {
    const t = await open({
      a: [task("alpha-only", "completed", { account_id: "a", summary: "Alpha task" })],
      b: [task("beta-only", "completed", { account_id: "b", summary: "Beta task" })],
    });
    const now = new Date().toISOString();
    t.state.devices = [
      { device_id: "dev_stale", device_name: "Old laptop", platform: "windows", account_id: "a", paired_at: "2026-12-01T10:00:00Z", last_seen: "2026-12-01T10:00:00Z", revoked: false },
    ];
    await t.signIn("a");
    await t.page.getByText("Alpha task", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Beta task", { exact: true }).count(), 0);
    t.state.reply = { status: 200, body: [task("beta-only", "completed", { account_id: "b", summary: "Beta task" })] };
    await t.page.getByLabel("Refresh").click();
    await t.page.getByText("Alpha task", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Beta task", { exact: true }).count(), 0);
    t.state.reply = null;
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    const stale = await t.page.getByText("Old laptop (windows)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    assert.match(stale, /Disconnected/);
    t.state.revoked = true;
    await t.page.getByLabel("Refresh").click();
    await t.page.getByLabel("Pairing key").waitFor();
    await t.context.close();

    const expired = await open({ a: [] });
    await expired.signIn("a");
    await expired.page.clock.fastForward(3600001);
    await expired.page.getByText("Session expired. Pair again.").waitFor();
    await expired.context.close();
  },

  async "a planned step without a decision stays visible"() {
    const t = await open({
      a: [task("plan-gap", "planned", {
        mode: "plan",
        normalized_input: "draft a visit",
        summary: "A visit is proposed.",
        steps: [{ step_id: "s1", status: "pending", proposal: { action_type: "calendar", summary: "Propose a visit" } }],
      })],
    });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").filter({ hasText: "draft a visit" });
    await card.getByText("Propose a visit", { exact: false }).first().waitFor();
    await card.getByRole("button", { name: "Run in Agent mode", exact: true }).waitFor();
    await t.context.close();
  },

  async "muting releases an active microphone stream"() {
    const t = await open({ a: [] }, { browser: true });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      window.__tracks = [];
      navigator.mediaDevices.getUserMedia = async () => {
        const stream = dest.stream.clone();
        stream.getTracks().forEach((track) => {
          const stop = track.stop.bind(track);
          const row = { stopped: false };
          track.stop = () => { row.stopped = true; stop(); };
          window.__tracks.push(row);
        });
        return stream;
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: /Vayu floating orb/ }).click();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).getByRole("button", { name: "Mute microphone", exact: true }).click();
    await t.page.getByText("Microphone and playback are muted.", { exact: true }).waitFor();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => window.__tracks.length > 0 && window.__tracks.every((row) => row.stopped)), true);
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Microphone is muted in Voice settings." }).waitFor();
    assert.equal(await t.page.evaluate(() => window.__tracks.every((row) => row.stopped)), true);
    await t.context.close();
  },

  async "browser page cannot call the native bridge"() {
    const t = await open({ a: [] }, { browser: true });
    assert.equal(await t.page.evaluate(() => Boolean(window.isTauri || window.__TAURI__ || window.__TAURI_INTERNALS__)), false);
    const called = await t.page.evaluate(async () => {
      try {
        await window.__TAURI_INTERNALS__.invoke("pc_status");
        return "called";
      } catch {
        return "blocked";
      }
    });
    assert.equal(called, "blocked");
    await t.context.close();
  },

  async "pairing refuses a remote plain HTTP engine"() {
    const previous = process.env.VITE_VAYU_ENGINE_URL;
    process.env.VITE_VAYU_ENGINE_URL = "http://example.invalid";
    const remote = await createServer({ server: { host: "127.0.0.1", port: 0, strictPort: false }, logLevel: "error" });
    await remote.listen();
    const context = await browser.newContext();
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    const leaked = [];
    page.on("request", (request) => {
      if (request.url().includes("example.invalid")) leaked.push(request.url());
    });
    try {
      await page.goto(remote.resolvedUrls.local[0]);
      await page.getByLabel("Pairing key").fill("key-a");
      await page.getByRole("button", { name: "Connect" }).click();
      await page.getByRole("alert").filter({ hasText: "HTTPS required for remote pairing." }).waitFor();
      assert.deepEqual(leaked, []);
      assert.equal(await page.getByLabel("Pairing key").isVisible(), true);
    } finally {
      await context.close();
      await remote.close();
      if (previous === undefined) delete process.env.VITE_VAYU_ENGINE_URL;
      else process.env.VITE_VAYU_ENGINE_URL = previous;
    }
  },

  async "translucent and dark surfaces keep readable contrast"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByText("Paired", { exact: true }).waitFor();
    const measure = async () => t.page.evaluate(() => {
      const parse = (value) => {
        const parts = (value.match(/[\d.]+/g) || []).map(Number);
        return { r: parts[0] || 0, g: parts[1] || 0, b: parts[2] || 0, a: parts.length > 3 ? parts[3] : 1 };
      };
      const over = (fg, bg) => {
        const a = fg.a + bg.a * (1 - fg.a);
        if (a <= 0) return { r: 0, g: 0, b: 0, a: 0 };
        return {
          r: (fg.r * fg.a + bg.r * bg.a * (1 - fg.a)) / a,
          g: (fg.g * fg.a + bg.g * bg.a * (1 - fg.a)) / a,
          b: (fg.b * fg.a + bg.b * bg.a * (1 - fg.a)) / a,
          a,
        };
      };
      const lum = (rgb) => {
        const channel = [rgb.r, rgb.g, rgb.b].map((part) => {
          const scaled = part / 255;
          return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
      };
      const ratio = (fg, bg) => {
        const lighter = Math.max(lum(fg), lum(bg));
        const darker = Math.min(lum(fg), lum(bg));
        return (lighter + 0.05) / (darker + 0.05);
      };
      const backdrop = (node) => {
        const layers = [];
        let current = node;
        while (current) {
          layers.push(parse(getComputedStyle(current).backgroundColor));
          current = current.parentElement;
        }
        let painted = { r: 255, g: 255, b: 255, a: 1 };
        for (const layer of layers.reverse()) painted = over(layer, painted);
        return painted;
      };
      let worst = { ratio: 99, text: "" };
      for (const node of document.querySelectorAll("button, a, p, small, label, h1, h2, .vayu-muted, .palette-item")) {
        const style = getComputedStyle(node);
        const text = (node.innerText || "").trim();
        const box = node.getBoundingClientRect();
        if (!text || style.visibility === "hidden" || style.display === "none" || box.width < 2 || box.height < 2) continue;
        let opacity = 1;
        let current = node;
        while (current) {
          opacity *= Number(getComputedStyle(current).opacity);
          current = current.parentElement;
        }
        const bg = backdrop(node);
        const fg = parse(style.color);
        const painted = over({ ...fg, a: fg.a * opacity }, bg);
        const got = ratio(painted, bg);
        if (got < worst.ratio) worst = { ratio: got, text: text.slice(0, 40) };
      }
      return worst;
    });
    for (const theme of ["light", "dark"]) {
      await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
      await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
      await t.page.getByLabel("Theme mode", { exact: true }).selectOption(theme);
      await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
      await t.page.getByText("Paired", { exact: true }).waitFor();
      assert.equal(await t.page.locator("[data-dark]").first().getAttribute("data-dark"), theme === "dark" ? "true" : "false");
      const assistant = await measure();
      assert.ok(assistant.ratio >= 4.5, `${theme} assistant ${assistant.ratio} ${assistant.text}`);
      await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
      await t.page.locator(".palette-backdrop").waitFor();
      const backdropAlpha = await t.page.locator(".palette-backdrop").evaluate((node) => {
        const parts = (getComputedStyle(node).backgroundColor.match(/[\d.]+/g) || []).map(Number);
        return parts.length > 3 ? parts[3] : 1;
      });
      assert.ok(backdropAlpha > 0 && backdropAlpha < 1, `${theme} backdrop ${backdropAlpha}`);
      const palette = await measure();
      assert.ok(palette.ratio >= 4.5, `${theme} palette ${palette.ratio} ${palette.text}`);
      await t.page.keyboard.press("Escape");
    }
    await t.context.close();
  },

  async "visible controls stay hittable on the workspace and palette"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByText("Paired", { exact: true }).waitFor();
    const hidden = await t.page.evaluate(() => {
      const missed = [];
      for (const node of document.querySelectorAll("button, a, input, select, textarea")) {
        const style = getComputedStyle(node);
        const box = node.getBoundingClientRect();
        if (style.visibility === "hidden" || style.display === "none" || box.width < 1 || box.height < 1) continue;
        const x = box.left + box.width / 2;
        const y = box.top + box.height / 2;
        if (y < 0 || y > innerHeight || x < 0 || x > innerWidth) continue;
        let clip = node.parentElement;
        let clipped = false;
        while (clip) {
          const clipStyle = getComputedStyle(clip);
          if (/(auto|scroll|hidden)/.test(clipStyle.overflowY) || /(auto|scroll|hidden)/.test(clipStyle.overflowX)) {
            const clipBox = clip.getBoundingClientRect();
            if (x < clipBox.left || x > clipBox.right || y < clipBox.top || y > clipBox.bottom) clipped = true;
          }
          clip = clip.parentElement;
        }
        if (clipped) continue;
        const hit = document.elementFromPoint(x, y);
        if (!hit || (hit !== node && !node.contains(hit))) missed.push((node.innerText || node.getAttribute("aria-label") || node.tagName).trim().slice(0, 40));
      }
      return missed;
    });
    if (hidden.length) assert.fail(hidden.join(", "));
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const paletteMissed = await t.page.evaluate(() => {
      const missed = [];
      for (const node of document.querySelectorAll(".palette-card button, .palette-card input")) {
        const box = node.getBoundingClientRect();
        const x = box.left + box.width / 2;
        const y = box.top + box.height / 2;
        const card = node.closest(".palette-card").getBoundingClientRect();
        if (y < card.top || y > card.bottom || x < card.left || x > card.right) continue;
        const hit = document.elementFromPoint(x, y);
        if (!hit || (hit !== node && !node.contains(hit))) missed.push((node.innerText || node.getAttribute("aria-label") || node.tagName).trim().slice(0, 40));
      }
      return missed;
    });
    if (paletteMissed.length) assert.fail(paletteMissed.join(", "));
    const duplicates = await t.page.evaluate(() => {
      const items = [...document.querySelectorAll(".palette-item")];
      const notButtons = items.filter((node) => node.tagName !== "BUTTON").length;
      const pointerHosts = [...document.querySelectorAll("body *")].filter((node) => {
        const style = getComputedStyle(node);
        const box = node.getBoundingClientRect();
        if (style.cursor !== "pointer" || style.visibility === "hidden" || style.display === "none" || box.width < 2 || box.height < 2) return false;
        return !node.closest("button, a, select, input, textarea, label");
      }).map((node) => `${node.tagName}.${node.className}`.slice(0, 40));
      return { items: items.length, notButtons, pointerHosts };
    });
    assert.ok(duplicates.items > 0, "palette has no command buttons");
    assert.equal(duplicates.notButtons, 0);
    assert.deepEqual(duplicates.pointerHosts, []);
    await t.context.close();
  },

  async "assistant frame timing and browser memory stay measurable"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByText("Paired", { exact: true }).waitFor();
    const frames = await t.page.evaluate(async () => {
      const gaps = [];
      let last = performance.now();
      await new Promise((resolve) => {
        const tick = (now) => {
          gaps.push(now - last);
          last = now;
          if (gaps.length < 24) requestAnimationFrame(tick);
          else resolve();
        };
        requestAnimationFrame(tick);
      });
      const memory = performance.memory ? performance.memory.usedJSHeapSize : null;
      return { gaps, memory };
    });
    assert.equal(frames.gaps.length, 24);
    assert.ok(frames.gaps.every((gap) => gap >= 0));
    const session = await t.page.context().newCDPSession(t.page);
    await session.send("Performance.enable");
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    await t.page.getByRole("searchbox").fill("settings");
    await t.page.keyboard.press("Escape");
    const metrics = await session.send("Performance.getMetrics");
    const heap = metrics.metrics.find((row) => row.name === "JSHeapUsedSize");
    const task = metrics.metrics.find((row) => row.name === "TaskDuration");
    const script = metrics.metrics.find((row) => row.name === "ScriptDuration");
    assert.ok(heap && heap.value > 0, JSON.stringify(metrics.metrics.slice(0, 4)));
    assert.ok(task && task.value > 0 && script, JSON.stringify({ task, script }));
    const ordered = [...frames.gaps].sort((a, b) => a - b);
    console.log("profile", JSON.stringify({
      frames: frames.gaps.length,
      frame_p50_ms: ordered[Math.floor(ordered.length * 0.5)],
      frame_p95_ms: ordered[Math.floor(ordered.length * 0.95)],
      heap_bytes: heap.value,
      task_s: task.value,
      script_s: script.value,
    }));
    await t.context.close();
  },

  async "research shows filters, claims, and only https sources"() {
    const t = await open({ a: [] });
    t.state.researchProviders = { general_web_search_enabled: true, active_scope: "allowlisted_sources", limitation_notice: "Allowlisted sources only.", providers: [], presets: {} };
    t.state.researchResult = {
      research_id: "res-1",
      query: "python release",
      source_mode: "allowlisted",
      status: "completed",
      filters: { domain: "docs.python.org", freshness_days: 30 },
      answer: {
        text: "Python 3 is the current series.",
        grounded: true,
        claim_verification: { verified_numbers: ["3"], unverified_numbers: ["4"] },
      },
      evidence: [
        { title: "Python docs", url: "https://docs.python.org/3/", domain: "docs.python.org", snippet: "The current series is documented here.", published_at: "2026-12-01T00:00:00Z", retrieved_at: "2027-01-01T00:00:00Z", retrieval_status: "opened", source_id: "src-1", trust_tier: "allowlisted", quarantined: false, injection_flags: [] },
        { title: "Unsafe note", url: "javascript:alert(1)", domain: "example.invalid", snippet: "This source must not become a link.", published_at: "2026-11-01T00:00:00Z", source_id: "src-2", trust_tier: "unknown", quarantined: true, injection_flags: ["javascript"] },
      ],
      conflict_detected: false,
      injection_quarantined_count: 1,
      uncertainty_note: "One source could not be opened.",
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: false,
      revision_id: 1,
    };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByText("General web search enabled", { exact: true }).waitFor();
    await t.page.getByLabel("Research query", { exact: true }).fill("python release");
    await t.page.getByLabel("Domain filter", { exact: true }).fill("docs.python.org");
    await t.page.getByLabel("Freshness filter", { exact: true }).selectOption("30");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByText("Python 3 is the current series.", { exact: true }).waitFor();
    const sent = t.state.sent.find((item) => item[0] === "research");
    assert.equal(sent[1].query, "python release");
    assert.equal(sent[1].domain_filter, "docs.python.org");
    assert.equal(sent[1].freshness_days, 30);
    await t.page.getByText("Answer", { exact: true }).waitFor();
    await t.page.getByLabel("Checked claims").getByText("Verified numbers 3", { exact: true }).waitFor();
    await t.page.getByLabel("Checked claims").getByText("Unverified numbers 4", { exact: true }).waitFor();
    await t.page.getByText("One source could not be opened.", { exact: false }).waitFor();
    const evidence = t.page.getByLabel("Evidence drawer", { exact: true });
    await evidence.getByText("Python docs", { exact: true }).waitFor();
    await evidence.getByText("Host: docs.python.org", { exact: true }).waitFor();
    await evidence.getByText("Published:", { exact: false }).first().waitFor();
    assert.equal(await evidence.getByRole("link", { name: "Source" }).getAttribute("href"), "https://docs.python.org/3/");
    assert.equal(await evidence.locator('a[href^="javascript:"]').count(), 0);
    await evidence.getByText("Link blocked", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Hide evidence drawer", exact: true }).click();
    assert.equal(await t.page.getByText("Python docs", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Show evidence drawer", exact: true }).click();
    await evidence.getByText("Python docs", { exact: true }).waitFor();
    await t.context.close();
  },

  async "research filters stay with this sign-in and leave on disconnect"() {
    const t = await open({ a: [], b: [] });
    t.state.researchProviders = { general_web_search_enabled: false, active_scope: "allowlisted_sources", providers: [], presets: {} };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByLabel("Domain filter", { exact: true }).fill("wikipedia.org");
    await t.page.getByLabel("Freshness filter", { exact: true }).selectOption("365");
    await t.page.getByRole("button", { name: "Agent", exact: true }).click();
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    assert.equal(await t.page.getByLabel("Domain filter", { exact: true }).inputValue(), "wikipedia.org");
    assert.equal(await t.page.getByLabel("Freshness filter", { exact: true }).inputValue(), "365");
    await t.signOut();
    await t.signIn("b");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    assert.equal(await t.page.getByLabel("Domain filter", { exact: true }).inputValue(), "");
    assert.equal(await t.page.getByLabel("Freshness filter", { exact: true }).inputValue(), "");
    await t.context.close();
  },

  async "unavailable research does not invent an answer"() {
    const t = await open({ a: [] });
    t.state.researchProviders = { general_web_search_enabled: false, active_scope: "allowlisted_sources", limitation_notice: "General web search is not configured.", providers: [], presets: {} };
    t.state.researchResult = {
      research_id: "res-off",
      query: "python release",
      source_mode: "allowlisted",
      status: "unavailable",
      filters: { domain: "", freshness_days: null },
      answer: { text: "", grounded: false, claim_verification: { verified_numbers: [], unverified_numbers: [] } },
      evidence: [],
      conflict_detected: false,
      injection_quarantined_count: 0,
      uncertainty_note: "Search provider unavailable.",
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: false,
    };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByLabel("Research query", { exact: true }).fill("python release");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByRole("alert").getByText("Search provider unavailable. No fabricated answer generated.", { exact: true }).waitFor();
    await t.page.getByText("unavailable", { exact: true }).waitFor();
    await t.page.getByLabel("Citations", { exact: true }).getByText("No verified citations returned.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Python 3 is the current series.", { exact: true }).count(), 0);
    await t.page.getByLabel("Public HTTPS URL", { exact: true }).fill("javascript:alert(1)");
    await t.page.getByRole("button", { name: "Read URL", exact: true }).click();
    await t.page.getByRole("alert").getByText("Link blocked", { exact: true }).waitFor();
    assert.equal(t.state.sent.some((item) => item[0] === "research-url"), false);
    await t.context.close();
  },

  async "research shows the query, providers, cancel, and refine"() {
    const t = await open({ a: [] });
    t.state.researchProviders = {
      general_web_search_enabled: true,
      active_scope: "allowlisted_sources",
      providers: [
        { id: "web", label: "General web search", scope: "general_web", configured: true, general_web_search: true, notes: "" },
        { id: "wiki", label: "Encyclopedia search", scope: "encyclopedia", configured: true, general_web_search: false, notes: "" },
        { id: "private", label: "Private connected data", scope: "private_connected", configured: false, general_web_search: false, notes: "" },
      ],
      presets: {},
    };
    t.state.researchResult = {
      research_id: "res-2",
      query: "python release",
      source_mode: "allowlisted",
      status: "completed",
      filters: { domain: "", freshness_days: null },
      answer: { text: "Python 3 is the current series.", grounded: true, claim_verification: { verified_numbers: [], unverified_numbers: [] } },
      evidence: [{ title: "Python docs", url: "https://docs.python.org/3/", domain: "docs.python.org", snippet: "Current series.", published_at: "2026-12-01T00:00:00Z", source_id: "src-1", trust_tier: "allowlisted", quarantined: false, injection_flags: [] }],
      conflict_detected: false,
      injection_quarantined_count: 0,
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: false,
    };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    const providers = t.page.getByLabel("Search providers", { exact: true });
    await providers.getByText("General web search: configured · general web", { exact: true }).waitFor();
    await providers.getByText("Encyclopedia search: configured · encyclopedia", { exact: true }).waitFor();
    await providers.getByText("Private connected data: not configured · private connected", { exact: true }).waitFor();
    const slow = gate();
    t.state.hold["/research/query"] = slow.wait;
    await t.page.getByLabel("Research query", { exact: true }).fill("python release");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByText("Searching python release", { exact: true }).waitFor();
    const progress = t.page.getByRole("list", { name: "Research progress" });
    await progress.getByText("Search started", { exact: true }).waitFor();
    await progress.getByText("Waiting for the research response", { exact: true }).waitFor();
    await progress.getByText("Cancel is available", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).click();
    slow.open();
    await t.page.getByText("Stopped waiting. A late result will be ignored.", { exact: true }).waitFor();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Python 3 is the current series.", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByText("Searched python release. Sources found: 1", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Refine search", exact: true }).click();
    assert.equal(await t.page.getByLabel("Research query", { exact: true }).evaluate((node) => node === document.activeElement), true);
    assert.equal(await t.page.getByLabel("Freshness filter", { exact: true }).count(), 1);
    assert.equal(await t.page.getByLabel("Domain filter", { exact: true }).count(), 1);
    await t.context.close();
  },

  async "research keeps long titles and many sources reachable on a narrow screen"() {
    const t = await open({ a: [] }, { viewport: { width: 390, height: 844 } });
    const longTitle = "Python documentation for the current stable series and the migration notes that explain incompatible changes";
    t.state.researchProviders = { general_web_search_enabled: true, active_scope: "allowlisted_sources", providers: [], presets: {} };
    t.state.researchResult = {
      research_id: "res-3",
      query: "python release",
      source_mode: "allowlisted",
      status: "completed",
      filters: { domain: "", freshness_days: null },
      answer: { text: "Python 3 is the current series.", grounded: true, claim_verification: { verified_numbers: [], unverified_numbers: [] } },
      evidence: Array.from({ length: 12 }, (_, index) => ({
        title: `${longTitle} ${index + 1}`,
        url: `https://docs.python.org/3/note-${index + 1}`,
        domain: "docs.python.org",
        snippet: "A short citation.",
        published_at: "2026-12-01T00:00:00Z",
        source_id: `src-${index + 1}`,
        trust_tier: "allowlisted",
        quarantined: false,
        injection_flags: [],
      })),
      conflict_detected: false,
      injection_quarantined_count: 0,
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: false,
    };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByLabel("Research query", { exact: true }).fill("python release");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByText("Sources found: 12", { exact: false }).waitFor();
    await t.page.getByText(`${longTitle} 12`, { exact: true }).waitFor();
    const overflow = await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert.ok(overflow <= 1, `overflow ${overflow}`);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).waitFor();
    await t.context.close();
  },

  async "first phase, stop, polling, and a slow narrow command stay responsive"() {
    const t = await open({ a: [] }, { viewport: { width: 390, height: 844 } });
    const localSpeech = [];
    t.page.on("request", (request) => {
      if (/\/local|english\.tar/.test(request.url())) localSpeech.push(request.url());
    });
    await t.signIn("a");
    const idleBefore = t.state.calls.filter((call) => call === "GET /tasks").length;
    await t.page.clock.runFor(3200);
    const idleAfter = t.state.calls.filter((call) => call === "GET /tasks").length;
    assert.equal(idleAfter, idleBefore);
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    t.state.streamPartial = true;
    t.state.streamPhase = "Thinking";
    t.state.next = () => task("perf-done", "completed", { mode: "ask", normalized_input: "list notes", summary: "Two notes are saved." });
    const started = Date.now();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "Thinking", exact: true }).waitFor();
    const firstPhaseMs = Date.now() - started;
    assert.equal(await t.page.getByText("Two notes are saved.", { exact: true }).count(), 0);
    await t.page.getByText("Working…", { exact: true }).waitFor();
    partial.gate.open();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();

    t.state.tasks.a = [task("perf-run", "executing", { normalized_input: "open notes", summary: "Opening Notes." })];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Stop", exact: true }).waitFor();
    const pollBefore = t.state.calls.filter((call) => call === "GET /tasks").length;
    let pollAfter = pollBefore;
    for (let i = 0; i < 8 && pollAfter === pollBefore; i++) {
      await t.page.clock.runFor(1600);
      await t.page.waitForTimeout(50);
      pollAfter = t.state.calls.filter((call) => call === "GET /tasks").length;
    }
    assert.ok(pollAfter > pollBefore, `running poll ${pollBefore} -> ${pollAfter}`);

    const slow = gate();
    t.state.streamPartial = false;
    t.state.hold["/commands/stream"] = slow.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Working…", { exact: true }).waitFor();
    const stopStarted = Date.now();
    await t.page.locator("#task-perf-run").getByRole("button", { name: "Stop", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.calls.includes("POST /tasks/perf-run/cancel"); i++) await t.page.waitForTimeout(25);
    const stopMs = Date.now() - stopStarted;
    assert.ok(t.state.calls.includes("POST /tasks/perf-run/cancel"), t.state.calls.join("|"));
    slow.open();
    assert.deepEqual(localSpeech, []);
    console.log("perf", JSON.stringify({ first_phase_ms: firstPhaseMs, stop_ms: stopMs, idle_task_reads: idleAfter - idleBefore, running_task_reads: pollAfter - pollBefore }));
    await t.context.close();
  },

  async "activity keeps at most the latest hundred entries"() {
    const t = await open({ a: [] });
    t.state.audit = Array.from({ length: 120 }, (_, index) => ({
      entry_id: `aud-${index}`,
      timestamp: "2027-01-01T00:00:00Z",
      device: "desktop",
      action_type: "note",
      summary: `Audit row ${index}`,
      verdict: "allow",
      risk_level: "low",
      outcome: "succeeded",
      reason: "Recorded.",
      reversible: false,
    }));
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Activity", exact: true }).click();
    await t.page.getByText("Audit row 0", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Audit row 99", { exact: true }).count(), 1);
    assert.equal(await t.page.getByText("Audit row 100", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "the same prompt stays read-only in Ask and waits in Agent"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    t.state.next = () => task("same-ask", "completed", { mode: "ask", normalized_input: "open notes", summary: "Notes are listed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const askCard = t.page.locator("article.task-card").filter({ hasText: "open notes" });
    await askCard.getByText("Notes are listed.", { exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).mode, "ask");
    assert.equal(t.state.streams.at(-1).text, "open notes");
    assert.equal(await askCard.getByRole("button", { name: "Approve plan", exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Agent", exact: true }).click();
    t.state.next = () => review("same-agent");
    t.state.tasks.a = [review("same-agent")];
    t.state.tasks.a[0].normalized_input = "open notes";
    t.state.tasks.a[0].mode = "agent";
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).mode, "agent");
    assert.equal(t.state.streams.at(-1).text, "open notes");
    assert.equal(t.state.sent.some((item) => item[0] === "execute" || item[0] === "confirm"), false);
    await t.context.close();
  },

  async "missing capability, permission, and connectivity fail without executing"() {
    const t = await open({ a: [] });
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "Voice capture", scope: "account", granted: false },
    ];
    t.state.devices = [{ device_id: "phone-1", name: "Pocket", last_seen: "2020-01-01T00:00:00Z", revoked: false }];
    await t.signIn("a");
    t.state.capabilitiesFail = true;
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Capability inventory is unavailable.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Enable Microphone & Voice in Permissions first.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Microphone capture is active.", { exact: true }).count(), 0);
    await t.context.setOffline(true);
    await t.page.getByText("Offline", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Engine unreachable. Check the connection and refresh history.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "open notes");
    assert.equal((t.state.streams ?? []).length, 0);
    assert.equal(t.state.sent.some((item) => item[0] === "execute"), false);
    await t.context.setOffline(false);
    await t.context.close();
  },

  async "research citations stay readable in the answer, voice transcript, chat, and brief"() {
    const t = await open({ a: [] });
    t.state.researchProviders = { general_web_search_enabled: true, active_scope: "allowlisted_sources", limitation_notice: "Allowlisted sources only.", providers: [], presets: {} };
    t.state.researchResult = {
      research_id: "res-cite",
      query: "python release",
      source_mode: "allowlisted",
      status: "completed",
      filters: { domain: "", freshness_days: null },
      answer: { text: "Python 3 is the current series.", grounded: true, claim_verification: { verified_numbers: ["3"], unverified_numbers: [] } },
      evidence: [
        { title: "Python docs", url: "https://docs.python.org/3/", domain: "docs.python.org", snippet: "The current series is documented here.", published_at: "2026-12-01T00:00:00Z", source_id: "src-1", trust_tier: "allowlisted", quarantined: false, injection_flags: [] },
        { title: "Unsafe note", url: "javascript:alert(1)", domain: "example.invalid", snippet: "This source must not become a link.", published_at: "2026-11-01T00:00:00Z", source_id: "src-2", trust_tier: "unknown", quarantined: true, injection_flags: ["javascript"] },
      ],
      conflict_detected: false,
      injection_quarantined_count: 1,
      uncertainty_note: null,
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: false,
      revision_id: 1,
    };
    await t.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByLabel("Research query", { exact: true }).fill("python release");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByText("Python 3 is the current series.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Hide evidence drawer", exact: true }).click();
    const citations = t.page.getByLabel("Citations", { exact: true });
    await citations.getByText("Python docs · Host: docs.python.org · https://docs.python.org/3/", { exact: true }).waitFor();
    await citations.getByText("Unsafe note · Host: example.invalid · Link blocked", { exact: true }).waitFor();
    assert.equal(await citations.locator('a[href^="javascript:"]').count(), 0);
    await t.page.getByRole("button", { name: "Read answer", exact: true }).click();
    const spoken = await t.page.getByLabel("Voice transcript", { exact: true }).innerText();
    assert.match(spoken, /Python 3 is the current series/);
    assert.match(spoken, /Python docs · Host: docs.python.org · https:\/\/docs.python.org\/3\//);
    assert.match(spoken, /Link blocked/);
    assert.equal(spoken.includes("javascript:"), false);
    await t.page.getByRole("button", { name: "Copy answer", exact: true }).click();
    const copied = await t.page.evaluate(() => navigator.clipboard.readText());
    assert.match(copied, /Python docs · Host: docs.python.org · https:\/\/docs.python.org\/3\//);
    assert.equal(copied.includes("javascript:"), false);
    const downloadPromise = t.page.waitForEvent("download");
    await t.page.getByRole("button", { name: "Save research brief", exact: true }).click();
    const download = await downloadPromise;
    assert.equal(download.suggestedFilename(), "vayu-research-brief.txt");
    const brief = await download.createReadStream();
    const chunks = [];
    for await (const chunk of brief) chunks.push(chunk);
    const saved = Buffer.concat(chunks).toString("utf8");
    assert.match(saved, /Python docs · Host: docs.python.org · https:\/\/docs.python.org\/3\//);
    assert.equal(saved.includes("javascript:"), false);
    t.state.next = () => task("chat-cite", "completed", {
      mode: "research",
      normalized_input: "what is the current python series",
      summary: "Python 3 is the current series.",
      citations: [
        { title: "Python docs", url: "https://docs.python.org/3/", domain: "docs.python.org" },
        { title: "Unsafe note", url: "javascript:alert(1)", domain: "example.invalid" },
      ],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("what is the current python series");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const card = t.page.locator("article.task-card").filter({ hasText: "what is the current python series" });
    await card.getByLabel("Citations", { exact: true }).getByText("Python docs · docs.python.org · https://docs.python.org/3/", { exact: true }).waitFor();
    await card.getByText("Unsafe note · example.invalid · Link blocked", { exact: true }).waitFor();
    await card.getByRole("button", { name: "Read aloud", exact: true }).click();
    const chatSpoken = await card.getByLabel("Voice transcript", { exact: true }).innerText();
    assert.match(chatSpoken, /Python docs · docs.python.org · https:\/\/docs.python.org\/3\//);
    assert.equal(chatSpoken.includes("javascript:"), false);
    await t.context.close();
  },

  async "assistant examples, filters, feedback, and privacy language stay usable"() {
    const today = new Date().toISOString();
    const t = await open({
      a: [
        task("today-desk", "completed", { normalized_input: "today desk", summary: "Desk answer", created_at: today, active_device: "desktop" }),
        task("old-phone", "failed", { normalized_input: "old phone", summary: "Phone failed", created_at: "2026-01-02T10:00:00Z", active_device: "phone" }),
      ],
    });
    t.state.capabilities = {
      modes: [{ id: "ask", status: "available" }, { id: "plan", status: "available" }, { id: "agent", status: "available" }, { id: "research", status: "available" }],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "calendar", label: "Calendar", status: "available", granted: true },
        { id: "reminders", label: "Reminders", status: "available", granted: true },
        { id: "research", label: "Research", status: "available", granted: true },
      ],
      speech_languages: ["en"],
    };
    t.state.permissions = [
      { permission_id: "calendar.events", title: "Calendar", description: "", scope: "", granted: true },
      { permission_id: "browser.research", title: "Research", description: "", scope: "", granted: true },
    ];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Take a note", exact: true }).getByText("Notes", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Plan an event", exact: true }).getByText("Calendar", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Remind me", exact: true }).getByText("Reminders", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Search the web", exact: true }).getByText("Search", { exact: true }).waitFor();
    await t.page.getByLabel("Filter tasks by date", { exact: true }).selectOption("today");
    await t.page.getByRole("heading", { name: "today desk", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "old phone", exact: true }).count(), 0);
    await t.page.getByLabel("Filter tasks by date", { exact: true }).selectOption("all");
    await t.page.getByLabel("Filter tasks by device", { exact: true }).selectOption("phone");
    await t.page.getByRole("heading", { name: "old phone", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "today desk", exact: true }).count(), 0);
    await t.page.getByLabel("Filter tasks by device", { exact: true }).selectOption("all");
    const failed = t.page.locator("article.task-card").filter({ hasText: "old phone" });
    await failed.getByRole("button", { name: "Wrong result", exact: true }).click();
    await failed.getByText("Feedback saved for this session. No free-text note was stored.", { exact: true }).waitFor();
    assert.equal(await failed.locator("textarea").count(), 0);
    const stored = await t.page.evaluate(() => JSON.stringify(localStorage));
    assert.equal(stored.includes("Wrong result"), false);
    const done = t.page.locator("article.task-card").filter({ hasText: "today desk" });
    await done.getByRole("button", { name: "Reuse answer", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Desk answer");
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const palette = t.page.getByRole("dialog", { name: "Command palette" });
    await palette.getByRole("option", { name: /Go to Assistant/ }).getByText("Ctrl+K", { exact: true }).waitFor();
    await palette.getByRole("searchbox").fill("Favorite Take a note");
    await palette.getByRole("option").filter({ hasText: "Favorite Take a note" }).click();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    await t.page.getByRole("dialog", { name: "Command palette" }).getByRole("option").filter({ hasText: "Take a note" }).getByText("Favorite", { exact: true }).waitFor();
    await t.page.keyboard.press("Escape");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("This path does not keep the recording. Browser speech, when used, asks before audio may go to its speech provider.", { exact: false }).waitFor();
    await t.page.getByText("Offline transcription does not mean offline reasoning or offline text-to-speech.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "palette search, highlight, and result open stay safe"() {
    const t = await open({ a: [task("open-me", "completed", { normalized_input: "open me", summary: "Opened result text" })] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const card = t.page.locator("article.task-card").filter({ hasText: "open me" });
    await card.getByRole("button", { name: "Open answer", exact: true }).click();
    await card.getByLabel("Opened answer", { exact: true }).getByText("Opened result text", { exact: true }).waitFor();
    await card.getByRole("button", { name: "Copy summary", exact: true }).waitFor();
    await card.getByRole("button", { name: "Reuse answer", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Opened result text");
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const palette = t.page.getByRole("dialog", { name: "Command palette" });
    await palette.getByRole("searchbox").fill("Settings");
    await palette.getByRole("option").filter({ hasText: "Go to Settings" }).waitFor();
    assert.equal(await palette.getByText("Owner AI Vault", { exact: false }).count(), 0);
    assert.equal(await palette.getByText("API secret", { exact: false }).count(), 0);
    await palette.getByRole("searchbox").fill("Open an app");
    const launch = palette.getByRole("option").filter({ hasText: "Open an app on your PC" });
    await launch.waitFor();
    assert.equal(await launch.isDisabled(), true);
    assert.match(await launch.innerText(), /unavailable|Windows|PC control|permission/i);
    await palette.getByRole("searchbox").fill("Go to Memory");
    await t.page.keyboard.press("ArrowDown");
    await t.page.keyboard.press("Escape");
    await palette.waitFor({ state: "hidden" });
    await t.page.getByRole("heading", { name: "What’s on your mind?", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const memoryPalette = t.page.getByRole("dialog", { name: "Command palette" });
    await memoryPalette.getByRole("searchbox").fill("Go to Memory");
    await memoryPalette.getByRole("option").filter({ hasText: "Go to Memory" }).waitFor();
    assert.equal(await memoryPalette.getByRole("searchbox").inputValue(), "Go to Memory");
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Encrypted Memory", exact: true }).waitFor();
    await t.context.close();
  },

  async "task titles, pins, archives, and exports stay with one account"() {
    const t = await open({
      a: [
        task("keep-me", "completed", { account_id: "a", normalized_input: "keep me", summary: "Kept summary", mode: "ask" }),
        task("archive-me", "planned", { account_id: "a", normalized_input: "archive me", summary: "Plan summary", mode: "plan" }),
        task("run-me", "executing", { account_id: "a", normalized_input: "run me", summary: "Job summary", mode: "agent" }),
      ],
      b: [task("other-account", "completed", { account_id: "b", normalized_input: "other account", summary: "Other summary" })],
    });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const kept = t.page.locator("article.task-card").filter({ hasText: "keep me" });
    await kept.getByText("Conversation task", { exact: true }).waitFor();
    await t.page.locator("article.task-card").filter({ hasText: "archive me" }).getByText("Saved plan", { exact: true }).waitFor();
    await t.page.locator("article.task-card").filter({ hasText: "run me" }).getByText("Running job", { exact: true }).waitFor();
    await kept.getByLabel("Rename task keep-me", { exact: true }).fill("Morning notes");
    await kept.getByRole("button", { name: "Save title", exact: true }).click();
    await kept.getByRole("heading", { name: "Morning notes", exact: true }).waitFor();
    await kept.getByRole("button", { name: "Pin task", exact: true }).click();
    await kept.getByRole("button", { name: "Unpin task", exact: true }).waitFor();
    assert.equal(t.state.sent.some((item) => item[0] === "execute"), false);
    const downloadPromise = t.page.waitForEvent("download");
    await kept.getByRole("button", { name: "Export task", exact: true }).click();
    const download = await downloadPromise;
    assert.equal(download.suggestedFilename(), "keep-me.txt");
    const plan = t.page.locator("article.task-card").filter({ hasText: "archive me" });
    await plan.getByRole("button", { name: "Archive task", exact: true }).click();
    await t.page.getByRole("heading", { name: "archive me", exact: true }).waitFor({ state: "hidden" });
    await t.page.getByRole("heading", { name: "Morning notes", exact: true }).waitFor();
    await t.page.getByLabel("Show archived", { exact: true }).click();
    await t.page.getByRole("heading", { name: "archive me", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "Morning notes", exact: true }).count(), 0);
    await t.page.getByLabel("Show archived", { exact: true }).click();
    await t.signOut();
    await t.signIn("b");
    await t.page.getByRole("heading", { name: "other account", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "Morning notes", exact: true }).count(), 0);
    await t.context.close();
  },

  async "local storage keeps settings and not audio, transcripts, or contacts"() {
    const t = await open({ a: [] });
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "Voice capture", scope: "account", granted: true },
    ];
    t.state.memory = {
      preferences: [],
      contacts: [{ contact_id: "c1", name: "Retention Contact", preferred_channel: "sms" }],
      projects: [],
      routines: [],
      memory_enabled: true,
    };
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Microphone capture is active.", { exact: true }).waitFor();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "retained phrase" }], { isFinal: true })],
      });
    });
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Command"]')?.value === "retained phrase");
    const finish = t.page.getByRole("button", { name: "Finish dictation", exact: true });
    if (await finish.isVisible()) await finish.click();
    t.state.next = () => task("tool-1", "completed", {
      normalized_input: "list notes",
      summary: "Notes listed.",
      steps: [{
        step_id: "s1",
        status: "completed",
        proposal: { action_type: "list_notes", summary: "List notes" },
        decision: { verdict: "allow", risk_level: "low", reason: "Listed.", rule_id: "r1" },
        result_summary: "Tool result kept only in this session.",
      }],
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Notes listed.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Memory", exact: true }).click();
    await t.page.getByText("Retention Contact (sms)").waitFor();
    const stored = await t.page.evaluate(async () => {
      const local = Object.fromEntries(Object.keys(localStorage).map((key) => [key, localStorage.getItem(key)]));
      const session = Object.fromEntries(Object.keys(sessionStorage).map((key) => [key, sessionStorage.getItem(key)]));
      const databases = indexedDB.databases ? (await indexedDB.databases()).map((item) => item.name || "") : [];
      const cacheNames = await globalThis.caches.keys();
      return {
        localKeys: Object.keys(localStorage),
        sessionKeys: Object.keys(sessionStorage),
        databases,
        caches: cacheNames,
        blob: JSON.stringify({ local, session, databases, caches: cacheNames }),
      };
    });
    assert.deepEqual(stored.localKeys, ["vayu.settings.v1"]);
    assert.equal(stored.sessionKeys.some((key) => key.startsWith("vayu.research.filters.")), false);
    assert.deepEqual(stored.databases, []);
    assert.deepEqual(stored.caches, []);
    assert.doesNotMatch(stored.blob, /retained phrase|Retention Contact|Tool result kept only in this session|audio|recording/i);
    await t.page.reload();
    await t.signIn("a");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");
    assert.equal(await t.page.getByText("retained phrase", { exact: false }).count(), 0);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Memory", exact: true }).click();
    await t.page.getByText("Retention Contact (sms)").waitFor();
    await t.signOut();
    await t.page.getByLabel("Pairing key").waitFor();
    assert.equal(await t.page.getByText("Retention Contact (sms)").count(), 0);
    assert.equal(await t.page.getByText("Tool result kept only in this session.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "answers keep structure, exact code, and the draft"() {
    const structured = [
      "# Notes",
      "- first item",
      "- second item",
      "",
      "| Name | Value |",
      "| --- | --- |",
      "| alpha | 1 |",
      "",
      "```",
      "const ready = true;",
      "```",
      "",
      "$$E = mc^2$$",
      "",
      "supercalifragilisticexpialidocioussupercalifragilisticexpialidocious",
      "See https://docs.python.org/3/ and javascript:alert(1)",
    ].join("\n");
    const t = await open({
      a: [
        task("plain-answer", "completed", { normalized_input: "plain answer", summary: "The note is saved.", mode: "ask" }),
        task("structured-answer", "completed", { normalized_input: "structured answer", summary: structured, mode: "ask" }),
        task("partial-answer", "executing", { normalized_input: "partial answer", summary: "Partial answer so far.", mode: "agent" }),
        task("weak-answer", "completed", { normalized_input: "weak answer", summary: "A possible reading.", mode: "research" }),
      ],
    });
    t.state.researchResult = {
      research_id: "res-weak",
      query: "weak reading",
      source_mode: "allowlisted",
      status: "partial",
      filters: { domain: "", freshness_days: null },
      answer: { text: "A possible reading.", grounded: false, claim_verification: { verified_numbers: [], unverified_numbers: [] } },
      evidence: [],
      conflict_detected: false,
      injection_quarantined_count: 0,
      uncertainty_note: "Sources are incomplete.",
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: false,
    };
    await t.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("Keep this draft");
    await t.page.locator("article.task-card").filter({ hasText: "plain answer" }).getByText("The note is saved.", { exact: true }).waitFor();
    const card = t.page.locator("article.task-card").filter({ hasText: "structured answer" });
    await card.getByRole("heading", { name: "Notes", exact: true }).waitFor();
    await card.getByText("first item", { exact: true }).waitFor();
    await card.getByRole("table", { name: "Answer table", exact: true }).getByText("alpha", { exact: true }).waitFor();
    await card.getByText("const ready = true;", { exact: true }).waitFor();
    await card.getByText("$$E = mc^2$$", { exact: true }).waitFor();
    await card.getByRole("link", { name: "https://docs.python.org/3/", exact: true }).waitFor();
    const selected = await card.locator(".answer-body").evaluate((node) => {
      const range = document.createRange();
      range.selectNodeContents(node);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      return selection.toString();
    });
    assert.match(selected, /Notes/);
    assert.match(selected, /first item/);
    assert.match(selected, /alpha/);
    assert.match(selected, /const ready = true;/);
    await card.getByText("Link blocked", { exact: true }).waitFor();
    assert.equal(await card.locator('a[href^="javascript:"]').count(), 0);
    const before = t.state.sent.length;
    await card.getByRole("button", { name: "Copy code", exact: true }).click();
    assert.equal(await t.page.evaluate(() => navigator.clipboard.readText()), "const ready = true;");
    await card.getByRole("button", { name: "Copy summary", exact: true }).click();
    const copied = await t.page.evaluate(() => navigator.clipboard.readText());
    assert.match(copied, /const ready = true;/);
    assert.match(copied, /\$\$E = mc\^2\$\$/);
    assert.equal(t.state.sent.length, before);
    await t.page.locator("article.task-card").filter({ hasText: "partial answer" }).getByText("Partial answer so far.", { exact: true }).waitFor();
    await t.page.locator("#task-weak-answer").getByText("The sources do not fully support this answer.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Keep this draft");
    await t.page.setViewportSize({ width: 390, height: 720 });
    await card.getByRole("table", { name: "Answer table", exact: true }).waitFor();
    const overflow = await card.locator(".answer-body").evaluate((node) => node.scrollWidth - node.clientWidth);
    assert.ok(overflow <= 8, `answer overflowed by ${overflow}`);
    t.state.tasks.a = t.state.tasks.a.map((item) => item.task_id === "partial-answer" ? { ...item, status: "completed", summary: "Partial answer so far." } : item);
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByLabel("Research query", { exact: true }).fill("weak reading");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByRole("region", { name: "Grounded Research" }).getByText("A possible reading.", { exact: true }).waitFor();
    await t.page.getByRole("region", { name: "Grounded Research" }).getByText("The sources do not fully support this answer.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "research session keeps source states, filters, and a traceable brief"() {
    const t = await open({ a: [], b: [] });
    t.state.researchProviders = { general_web_search_enabled: true, active_scope: "allowlisted_sources", providers: [], presets: {} };
    t.state.researchResult = {
      research_id: "res-session",
      query: "python release",
      source_mode: "allowlisted",
      status: "completed",
      filters: { domain: "", freshness_days: null },
      answer: { text: "Python 3 is the current series.", grounded: true, claim_verification: { verified_numbers: [], unverified_numbers: [] } },
      evidence: [
        { title: "Python docs", url: "https://docs.python.org/3/", domain: "docs.python.org", snippet: "Current series.", published_at: "2026-12-01T00:00:00Z", retrieved_at: "2027-01-01T00:00:00Z", retrieval_status: "opened", locator: "docs.python.org/3/#notes", section: "Release notes", source_id: "src-read", trust_tier: "allowlisted", quarantined: false, injection_flags: [] },
        { title: "Seen only", url: "https://example.com/seen", domain: "example.com", snippet: "Listed but not opened.", published_at: "2026-11-01T00:00:00Z", retrieval_status: "discovered", source_id: "src-seen", trust_tier: "unknown", quarantined: false, injection_flags: [] },
        { title: "Missing page", url: "https://example.com/missing", domain: "example.com", snippet: "The page did not open.", published_at: "2026-10-01T00:00:00Z", retrieval_status: "unavailable", source_id: "src-missing", trust_tier: "unknown", quarantined: false, injection_flags: [] },
      ],
      conflict_detected: false,
      injection_quarantined_count: 0,
      uncertainty_note: null,
      retrieved_at: "2027-01-01T00:00:00Z",
      cached: true,
      revision_id: 1,
    };
    await t.signIn("a");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    await t.page.getByLabel("Research query", { exact: true }).fill("python release");
    await t.page.getByRole("button", { name: "Search", exact: true }).click();
    await t.page.getByLabel("Research session", { exact: true }).getByText("Research session res-session · completed", { exact: false }).waitFor();
    await t.page.getByText("Saved sources. They were not requested again.", { exact: true }).waitFor();
    assert.equal(t.state.sent.filter((item) => item[0] === "research").length, 1);
    const evidence = t.page.getByLabel("Evidence drawer", { exact: true });
    await evidence.getByText("Read", { exact: true }).waitFor();
    await evidence.getByText("Discovered only", { exact: true }).waitFor();
    await evidence.getByText("Unavailable", { exact: true }).waitFor();
    await evidence.getByText("Reference docs.python.org/3/#notes · Release notes", { exact: true }).waitFor();
    const citations = t.page.getByLabel("Citations", { exact: true });
    await citations.getByText("Missing page · Host: example.com · https://example.com/missing · Needs confirmation", { exact: true }).waitFor();
    await citations.getByText("Seen only · Host: example.com · https://example.com/seen · Needs confirmation", { exact: true }).waitFor();
    const seen = evidence.locator("article").filter({ hasText: "Seen only" });
    await seen.getByRole("button", { name: "Exclude", exact: true }).click();
    await citations.getByText("Seen only", { exact: false }).waitFor({ state: "hidden" });
    await seen.getByRole("button", { name: "Include", exact: true }).click();
    await citations.getByText("Seen only", { exact: false }).waitFor();
    await seen.getByRole("button", { name: "Pin", exact: true }).click();
    await seen.getByText("pinned", { exact: true }).waitFor();
    await seen.getByRole("button", { name: "Unpin", exact: true }).click();
    await seen.getByRole("button", { name: "Pin", exact: true }).waitFor();
    const downloadPromise = t.page.waitForEvent("download");
    await t.page.getByRole("button", { name: "Export sources", exact: true }).click();
    const download = await downloadPromise;
    assert.equal(download.suggestedFilename(), "vayu-research-sources.txt");
    const stream = await download.createReadStream();
    const chunks = [];
    for await (const chunk of stream) chunks.push(chunk);
    const exported = Buffer.concat(chunks).toString("utf8");
    assert.match(exported, /res-session/);
    assert.match(exported, /src-read/);
    assert.match(exported, /src-missing/);
    assert.match(exported, /Release notes/);
    await t.signOut();
    await t.signIn("b");
    await t.page.getByRole("button", { name: "Research", exact: true }).click();
    assert.equal(await t.page.getByLabel("Research session", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "speech and display languages stay offered and mixed text stays typed"() {
    const mixed = "Save note नमस्ते Vayu";
    const t = await open({ a: [] });
    t.state.next = () => task("mixed", "completed", { normalized_input: mixed, summary: "The mixed note was kept." });
    await t.signIn("a");
    const speech = t.page.getByLabel("Speech language", { exact: true });
    const offered = await speech.locator("option").allTextContents();
    for (const label of ["हिन्दी", "Hinglish", "తెలుగు", "தமிழ்", "Español", "Français", "Deutsch", "English (India)"]) {
      assert.ok(offered.includes(label), `missing speech language ${label}`);
    }
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const display = await t.page.getByLabel("Display language", { exact: true }).locator("option").evaluateAll((nodes) => nodes.map((node) => node.value));
    assert.deepEqual(display, ["en", "en-XA", "ar-XA", "te"]);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill(mixed);
    await t.page.getByText("Mixed-language text stays as typed. Recognition and translation depend on the selected language and the model.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), mixed);
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: mixed, exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).text, mixed);
    await t.context.close();
  },

  async "Telugu display language switches the catalog and stays left to right"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    const display = t.page.getByLabel("Display language", { exact: true });
    const labels = await display.locator("option").allTextContents();
    assert.ok(labels.some((label) => /Telugu|తెలుగు/.test(label)), labels.join(","));
    await display.selectOption("te");
    assert.equal(await t.page.evaluate(() => document.documentElement.lang), "te");
    assert.equal(await t.page.evaluate(() => document.documentElement.dir), "ltr");
    await t.page.getByRole("heading", { name: "సెట్టింగ్‌లు", exact: true }).waitFor();
    await t.page.getByLabel("ప్రదర్శన భాష", { exact: true }).waitFor();
    await t.context.close();
  },

  async "a task can be corrected without dropping the earlier request"() {
    const t = await open({
      a: [task("correct-me", "completed", { normalized_input: "save the morning note", summary: "The morning note is saved." })],
    });
    t.state.next = () => task("corrected", "completed", { normalized_input: "save the evening note", summary: "The evening note is saved." });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").filter({ hasText: "save the morning note" });
    await card.getByRole("button", { name: "Correct request", exact: true }).click();
    await t.page.getByText("Correct the request. The earlier task stays in history.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "save the morning note");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the evening note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "save the evening note", exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "save the morning note", exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).text, "save the evening note");
    await t.context.close();
  },

  async "a blocked action explains itself and offers a read-only ask"() {
    const t = await open({
      a: [task("blocked-pay", "blocked", {
        normalized_input: "pay the invoice",
        summary: "Payment was blocked.",
        block_category: "payments",
        steps: [{
          step_id: "s1",
          proposal: { action_type: "pay", summary: "Pay the invoice" },
          decision: { verdict: "hard_block", risk_level: "high", reason: "Payments stay blocked.", rule_id: "pay-block" },
          status: "skipped",
        }],
      })],
    });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").filter({ hasText: "pay the invoice" });
    await card.getByText("This action was blocked and did not run.", { exact: true }).waitFor();
    await card.getByText("Payments stay blocked.", { exact: true }).waitFor();
    await card.getByText("You can ask for a read-only answer instead.", { exact: true }).waitFor();
    await card.getByRole("button", { name: "Ask instead", exact: true }).click();
    await t.page.getByText("Ask mode: strictly read-only.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "pay the invoice");
    assert.equal(t.state.sent.some((item) => item[0] === "execute"), false);
    await t.context.close();
  },

  async "ask plan and agent stay one composer, and enabled suggestions are offered"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "calendar", label: "Calendar", status: "available", granted: true },
        { id: "reminders", label: "Reminders", status: "unavailable", reason: "Reminders are off." },
        { id: "search", label: "Search", status: "available", granted: true },
      ],
      speech_languages: [],
    };
    t.state.permissions = [{ permission_id: "calendar.events", title: "Calendar", description: "", scope: "", granted: true }];
    t.state.providers = { active_provider: "local", active_model: "vayu-local" };
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const modes = t.page.getByRole("group", { name: "Agent mode" });
    await modes.getByRole("button", { name: "Ask", exact: true }).waitFor();
    await modes.getByRole("button", { name: "Plan", exact: true }).waitFor();
    await modes.getByRole("button", { name: "Agent", exact: true }).waitFor();
    await modes.getByRole("button", { name: "Research", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("combobox", { name: /engine|model/i }).count(), 0);
    await t.page.getByLabel("Composer status", { exact: true }).getByText("Model vayu-local", { exact: false }).waitFor();
    const next = t.page.getByRole("region", { name: "Suggested next actions" });
    await next.getByRole("button", { name: "Suggested next actions: Take a note", exact: true }).waitFor();
    await next.getByRole("button", { name: "Suggested next actions: Plan an event", exact: true }).waitFor();
    assert.equal(await next.getByRole("button", { name: "Suggested next actions: Remind me", exact: true }).count(), 0);
    assert.equal(await next.getByRole("button", { name: "Suggested next actions: Search the web", exact: true }).count(), 0);
    await next.getByRole("button", { name: "Suggested next actions: Take a note", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "Write note ");
    await t.context.close();
  },

  async "a link preview and a message plan are labeled as demos"() {
    const waiting = review("demo-1", 5);
    waiting.normalized_input = "send the note";
    waiting.steps = [{
      step_id: "s1",
      proposal: {
        action_type: "send_message",
        target_app: "Mail",
        summary: "Send the note",
        recipient: "Sam",
        parameters: { body: "Meet at 3" },
      },
      decision: { verdict: "require_confirmation", risk_level: "high", reason: "This leaves the device.", rule_id: "r1" },
      status: "pending",
    }];
    const planned = await open({ a: [waiting] });
    await planned.signIn("a");
    await planned.page.getByText("Preview only · Messaging unavailable", { exact: true }).waitFor();
    await planned.page.locator("article.task-card").getByText("Demo preview. Nothing was sent to a device.", { exact: true }).waitFor();
    await planned.context.close();
    const t = await open({ a: [] });
    t.state.permissions = [{ permission_id: "browser.research", title: "Research", description: "", scope: "", granted: true }];
    await t.signIn("a");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open calendar");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Share this address with an external site?", { exact: false }).waitFor();
    await t.page.locator("article").filter({ hasText: "Share this address" }).getByText("Demo preview. Nothing was sent to a device.", { exact: true }).waitFor();
    assert.equal(t.state.streams?.length ?? 0, 0);
    await t.context.close();
  },

  async "palette PC actions stay on the selected device and active conversation"() {
    const t = await open({
      a: [
        task("phone-now", "completed", { active_device: "phone", origin_device: "phone", normalized_input: "phone note", summary: "Phone note saved." }),
        task("desk-old", "completed", { normalized_input: "desk note", summary: "Desk note saved." }),
      ],
    });
    t.state.capabilities = {
      modes: [],
      tools: [{ id: "desktop.control", label: "PC control", status: "available", granted: true }],
      speech_languages: [],
    };
    await t.signIn("a");
    await t.page.keyboard.press("Control+Shift+P");
    const palette = t.page.getByRole("dialog", { name: "Command palette" });
    await palette.getByRole("searchbox", { name: "Filter commands", exact: true }).fill("Open an app");
    const action = palette.getByRole("option").filter({ hasText: "Open an app on your PC" });
    await action.getByText("This action is outside the selected device or conversation.", { exact: true }).waitFor();
    assert.equal(await action.isDisabled(), true);
    await t.page.keyboard.press("Escape");
    await t.page.getByLabel("Filter tasks by device", { exact: true }).selectOption("desktop");
    await t.page.keyboard.press("Control+Shift+P");
    await t.page.getByRole("dialog", { name: "Command palette" }).getByRole("searchbox", { name: "Filter commands", exact: true }).fill("Open an app");
    const desk = t.page.getByRole("dialog", { name: "Command palette" }).getByRole("option").filter({ hasText: "Open an app on your PC" });
    await desk.waitFor();
    for (let i = 0; i < 40 && await desk.isDisabled(); i++) await t.page.waitForTimeout(50);
    assert.equal(await desk.isDisabled(), false);
    await t.page.keyboard.press("Escape");
    await t.page.getByLabel("Filter tasks by device", { exact: true }).selectOption("phone");
    await t.page.keyboard.press("Control+Shift+P");
    await t.page.getByRole("dialog", { name: "Command palette" }).getByRole("searchbox", { name: "Filter commands", exact: true }).fill("Open an app");
    const phone = t.page.getByRole("dialog", { name: "Command palette" }).getByRole("option").filter({ hasText: "Open an app on your PC" });
    await phone.getByText("This action is outside the selected device or conversation.", { exact: true }).waitFor();
    assert.equal(await phone.isDisabled(), true);
    await t.context.close();
  },

  async "a display failure keeps the draft and the partial answer"() {
    const t = await open({
      a: [
        task("broken", "completed", { normalized_input: "show the broken answer", summary: "Partial list:\u0001 still here" }),
        task("partial", "completed", { normalized_input: "collect notes", summary: "Two notes so far." }),
      ],
    });
    await t.signIn("a");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keep this draft");
    await t.page.getByText("The answer is shown as plain text after a display problem.", { exact: true }).waitFor();
    await t.page.locator("article.task-card").filter({ hasText: "show the broken answer" }).locator("pre").waitFor();
    await t.page.getByText("Two notes so far.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keep this draft");
    await t.context.close();
  },

  async "translation keeps names, numbers, and links from the request"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.next = () => task("tr-1", "completed", {
      mode: "ask",
      raw_input: "Translate",
      normalized_input: "Translate",
      summary: "Nota traducida.",
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("Maya counted 12 files at https://example.com/notes");
    await t.page.getByRole("button", { name: "Translate", exact: true }).click();
    await t.page.getByLabel("Translate to", { exact: true }).selectOption("Spanish");
    await t.page.getByRole("button", { name: "Translate request", exact: true }).click();
    await t.page.getByText("Names, numbers, and links from the request were kept.", { exact: true }).waitFor();
    const answer = await t.page.locator("article.task-card").filter({ hasText: "Translate" }).innerText();
    assert.match(answer, /Nota traducida/);
    assert.match(answer, /Maya/);
    assert.match(answer, /12/);
    assert.match(answer, /https:\/\/example.com\/notes/);
    const sent = t.state.streams?.at(-1);
    assert.equal(sent.mode, "ask");
    assert.match(sent.text, /Translate to Spanish/);
    assert.match(sent.text, /Maya counted 12 files/);
    await t.context.close();
  },

  async "translation keeps quoted spellings and technical terms"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.next = () => task("tr-2", "completed", {
      mode: "ask",
      raw_input: "Translate",
      normalized_input: "Translate",
      summary: "\"Priya\" uses oauth.",
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("Keep \"Priya Shah\" and OAuth");
    await t.page.getByRole("button", { name: "Translate", exact: true }).click();
    await t.page.getByRole("button", { name: "Translate request", exact: true }).click();
    const answer = await t.page.locator("article.task-card").filter({ hasText: "Translate" }).innerText();
    assert.match(answer, /Priya Shah/);
    assert.match(answer, /OAuth/);
    assert.equal(answer.includes("\"Priya\""), false);
    await t.context.close();
  },

  async "approval stages, device choice, and uncertain writes stay distinct"() {
    const waiting = review("stage-1", 5);
    waiting.normalized_input = "move the note";
    waiting.active_device = "phone";
    waiting.steps = [{
      step_id: "s1",
      proposal: {
        action_type: "move_file",
        target_app: "Files",
        target_path: "Notes/today.txt",
        summary: "Move today.txt into Archive",
      },
      decision: { verdict: "require_confirmation", risk_level: "medium", reason: "This changes a file.", rule_id: "r1" },
      status: "pending",
    }];
    const t = await open({
      a: [
        waiting,
        task("job-1", "executing", { normalized_input: "copy the note", summary: "Copy is running." }),
        task("done-1", "completed", {
          normalized_input: "save the note",
          summary: "Note saved.",
          steps: [{ step_id: "s2", status: "completed", proposal: { action_type: "create_note", summary: "Save" }, result_summary: "Note id n1", audit_entry_id: "aud_1" }],
        }),
        task("maybe-2", "uncertain", { mode: "agent", normalized_input: "send the file", summary: "The send may have started." }),
      ],
    });
    const now = new Date().toISOString();
    t.state.devices = [
      { device_id: "dev_live", device_name: "Desk phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
      { device_id: "dev_gone", device_name: "Lost phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: true },
    ];
    await t.signIn("a");
    const proposal = t.page.locator("article.task-card").filter({ hasText: "move the note" });
    await proposal.getByText("Action proposal", { exact: true }).waitFor();
    await proposal.getByText("Action move_file", { exact: true }).waitFor();
    await proposal.getByText("Target Files", { exact: true }).waitFor();
    await proposal.getByText("Path: Notes/today.txt", { exact: false }).waitFor();
    await proposal.getByText("Expected change: Move today.txt into Archive", { exact: true }).waitFor();
    await proposal.getByText("Consequence: This changes a file.", { exact: true }).waitFor();
    await proposal.getByText("This task runs on phone.", { exact: true }).waitFor();
    await t.page.locator("article.task-card").filter({ hasText: "copy the note" }).getByText("Accepted job", { exact: true }).waitFor();
    const done = t.page.locator("article.task-card").filter({ hasText: "save the note" });
    await done.getByText("Verified completion", { exact: true }).waitFor();
    await done.getByText("Note id n1", { exact: true }).waitFor();
    const unsure = t.page.locator("article.task-card").filter({ hasText: "send the file" });
    await unsure.getByText("Known so far: The send may have started.", { exact: true }).waitFor();
    await unsure.getByText("Still needs verification before this action is sent again.", { exact: true }).waitFor();
    assert.equal(await unsure.getByRole("button", { name: "Retry", exact: true }).count(), 0);
    const device = t.page.getByLabel("Action device", { exact: true });
    await device.waitFor();
    assert.equal(await device.locator("option", { hasText: "Lost phone" }).count(), 0);
    await device.selectOption("dev_live");
    t.state.next = () => task("sent-1", "completed", { normalized_input: "list notes", summary: "Listed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Listed.", { exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.device, "dev_live");
    await t.context.close();
  },

  async "approved parameters and a revoked device stay explicit"() {
    const waiting = review("keep-1", 5);
    waiting.normalized_input = "move the note";
    waiting.steps = [{
      step_id: "s1",
      proposal: {
        action_type: "move_file",
        target_app: "Files",
        summary: "Move today.txt",
        parameters: { path: "Notes/today.txt" },
      },
      decision: { verdict: "require_confirmation", risk_level: "medium", reason: "This changes a file.", rule_id: "r1" },
      status: "pending",
    }];
    const t = await open({ a: [waiting] });
    const now = new Date().toISOString();
    t.state.devices = [
      { device_id: "dev_live", device_name: "Desk phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
    ];
    await t.signIn("a");
    await t.page.getByText("Payload path=Notes/today.txt", { exact: true }).waitFor();
    t.state.next = () => task("keep-1", "executing", {
      normalized_input: "move the note",
      summary: "Moving the note.",
      steps: waiting.steps,
    });
    await t.page.getByRole("button", { name: "Approve plan", exact: true }).click();
    await t.page.getByText("Approved parameters: path=Notes/today.txt", { exact: true }).waitFor();
    assert.equal(t.state.sent.at(-1)[0], "confirm");
    assert.equal(t.state.sent.at(-1)[1].approval_digest, "d");
    assert.equal(t.state.sent.at(-1)[1].plan_version, 1);
    await t.page.getByLabel("Action device", { exact: true }).selectOption("dev_live");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Desk phone (android)", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").getByRole("button", { name: "Revoke", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "revoke"); i++) await t.page.waitForTimeout(50);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByText("Desk phone was revoked. Commands stay on this PC until you choose another device.", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Action device", { exact: true }).inputValue(), "desktop");
    t.state.next = () => task("after-revoke", "completed", { normalized_input: "list notes", summary: "Listed after revoke." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Listed after revoke.", { exact: true }).waitFor();
    assert.equal(t.state.streams?.at(-1)?.device, "desktop");
    await t.context.close();
  },

  async "task updates notify completion, blockers, and decisions"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    t.state.next = () => task("note-done", "completed", { normalized_input: "save the note", summary: "Note saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByLabel("Notify me about task updates", { exact: true }).getByText("A task update is ready.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("save the note", { exact: true }).count() > 0, true);
    t.state.next = () => task("pay-block", "blocked", { normalized_input: "pay the invoice", summary: "Blocked.", block_category: "payment" });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("pay the invoice");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("status", { name: "Notify me about task updates" }).getByText("A task update is ready.", { exact: true }).waitFor();
    t.state.next = () => review("need-ok", 5);
    t.state.next = () => ({ ...review("need-ok", 5), normalized_input: "open notes", raw_input: "open notes" });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("status", { name: "Notify me about task updates" }).getByText("A task update is ready.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByRole("checkbox", { name: "Notify me about task updates", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    t.state.next = () => task("later-done", "completed", { normalized_input: "list notes", summary: "Listed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Listed.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Task completed: list notes", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "an unchanged failure does not raise another task notice"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const failed = () => task("same-fail", "failed", { mode: "ask", normalized_input: "read the note", summary: "The read failed." });
    t.state.next = failed;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("read the note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const notice = t.page.getByRole("status", { name: "Notify me about task updates" });
    await notice.waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "1");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("read the note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("The read failed.", { exact: true }).waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "1");
    t.state.next = () => task("other-fail", "failed", { mode: "ask", normalized_input: "read the other note", summary: "The other read failed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("read the other note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("The other read failed.", { exact: true }).waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "2");
    await t.context.close();
  },

  async "task notices stay private, quiet, and reopenable"() {
    const t = await open({ a: [] });
    await t.page.addInitScript(() => {
      window.__noticePermissionAsks = 0;
      if (window.Notification?.requestPermission) {
        const original = window.Notification.requestPermission.bind(window.Notification);
        window.Notification.requestPermission = (...args) => {
          window.__noticePermissionAsks += 1;
          return original(...args);
        };
      }
    });
    await t.page.reload();
    await t.signIn("a");
    t.state.next = () => task("note-done", "completed", { normalized_input: "save the note", summary: "token sk-secret-note" });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const notice = t.page.getByRole("status", { name: "Notify me about task updates" });
    await notice.getByText("A task update is ready.", { exact: true }).waitFor();
    assert.equal(await notice.getByText("save the note", { exact: true }).count(), 0);
    assert.equal(await notice.getByText("token sk-secret-note", { exact: true }).count(), 0);
    await t.page.getByText("Shown in this app. OS delivery is not verifiable.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Open notified task", exact: true }).click();
    await t.page.locator("#task-note-done").waitFor();
    assert.equal(await t.page.evaluate(() => document.activeElement?.id), "task-note-done");
    t.state.next = () => task("note-done", "completed", { normalized_input: "save the note", summary: "token sk-secret-note" });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.locator("#task-note-done").waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "1");
    await t.page.getByRole("button", { name: "Hide private previews", exact: true }).click();
    t.state.next = () => task("note-two", "completed", { normalized_input: "save the second note", summary: "Second note saved." });
    const streamsBefore = t.state.calls.filter((call) => call === "POST /commands/stream").length;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the second note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    for (let i = 0; i < 40 && t.state.calls.filter((call) => call === "POST /commands/stream").length === streamsBefore; i++) await t.page.waitForTimeout(50);
    await t.page.getByRole("button", { name: "Send", exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, streamsBefore + 1);
    assert.equal(await notice.getAttribute("data-notice-count"), "2");
    assert.equal(await notice.getByText("save the second note", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Open notified task", exact: true }).click();
    await t.page.getByText("The notified task stays hidden while private previews are hidden.", { exact: true }).waitFor();
    assert.equal(await t.page.locator("#task-note-two").count(), 0);
    await t.page.getByRole("button", { name: "Show private previews", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByText("Vayu does not request notification permission.", { exact: false }).waitFor();
    await t.page.getByRole("checkbox", { name: "Do not disturb", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    t.state.next = () => task("note-three", "completed", { normalized_input: "save the third note", summary: "Third note saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the third note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Third note saved.", { exact: true }).waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "2");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByRole("checkbox", { name: "Do not disturb", exact: true }).click();
    await t.page.getByRole("checkbox", { name: "Mute completion notices", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    t.state.next = () => task("note-four", "completed", { normalized_input: "save the fourth note", summary: "Fourth note saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the fourth note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Fourth note saved.", { exact: true }).waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "2");
    t.state.next = () => task("note-block", "blocked", { normalized_input: "pay the invoice", summary: "Blocked.", block_category: "payment" });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("pay the invoice");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Blocked.", { exact: true }).waitFor();
    assert.equal(await notice.getAttribute("data-notice-count"), "3");
    assert.equal(await t.page.evaluate(() => window.__noticePermissionAsks || 0), 0);
    await t.page.evaluate(() => {
      const raw = JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}");
      raw.privateNotifications = false;
      raw.muteCompletedNotices = false;
      localStorage.setItem("vayu.settings.v1", JSON.stringify(raw));
    });
    await t.page.reload();
    await t.signIn("a");
    await t.page.evaluate(() => {
      window.pcStatus = { ...window.pcStatus, presentation_mode: true };
      window.fire("pc-status", window.pcStatus);
    });
    t.state.next = () => task("note-share", "completed", { normalized_input: "save the shared note", summary: "Shared note saved." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("save the shared note");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const shared = t.page.getByRole("status", { name: "Notify me about task updates" });
    await shared.getByText("A task update is ready.", { exact: true }).waitFor();
    assert.equal(await shared.getByText("save the shared note", { exact: true }).count(), 0);
    assert.equal(await t.page.evaluate(() => window.__noticePermissionAsks || 0), 0);
    await t.context.close();
  },

  async "permission inventory separates scope, source, and review"() {
    const t = await open({ a: [task("note-done", "completed", { normalized_input: "save the note" })] });
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "Voice capture", scope: "device", granted: true },
      { permission_id: "calendar.events", title: "Calendar", description: "Calendar events", scope: "account", granted: true },
      { permission_id: "browser.research", title: "Research", description: "Research", scope: "account", granted: false },
    ];
    t.state.capabilities = {
      modes: [],
      tools: [{ id: "notes", label: "Notes", status: "available", granted: true }],
      speech_languages: [],
    };
    t.state.devices = [
      { device_id: "dev_live", device_name: "Desk phone", platform: "android", account_id: "a", paired_at: "2027-01-01T00:00:00Z", last_seen: "2027-01-01T00:00:00Z", revoked: false },
    ];
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Permissions", exact: true }).click();
    await t.page.getByRole("heading", { name: "Data sources", exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Integrations", exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Tools", exact: true }).waitFor();
    await t.page.getByText("Notes · available", { exact: true }).waitFor();
    await t.page.getByRole("heading", { name: "Device permissions", exact: true }).waitFor();
    await t.page.getByText("Desk phone (android) · Active", { exact: true }).waitFor();
    await t.page.getByText("Current task context: save the note · completed", { exact: true }).waitFor();
    const calendar = t.page.getByText("Calendar", { exact: true }).locator("xpath=ancestor::div[./button]");
    await calendar.getByText("Granted by an integration", { exact: true }).waitFor();
    await calendar.getByText("Scope: account", { exact: true }).waitFor();
    await calendar.getByText("Includes writes · Does not include external communication", { exact: true }).waitFor();
    const research = t.page.getByText("Browser links", { exact: true }).locator("xpath=ancestor::div[./button]");
    await research.getByText("Does not include writes · Includes external communication", { exact: true }).waitFor();
    const mic = t.page.getByText("Microphone", { exact: true }).locator("xpath=ancestor::div[./button]");
    await mic.getByText("Granted by the operating system or this device", { exact: true }).waitFor();
    await mic.getByText("Scope: device", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Allow all", exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Review Calendar", exact: true }).click();
    await t.page.getByText("Reviewing Calendar. Scope: account.", { exact: true }).waitFor();
    assert.equal(t.state.sent.some((row) => row[0] === "permission"), false);
    await calendar.getByRole("button", { name: "Granted", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "permission"); i++) await t.page.waitForTimeout(50);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "permission"), ["permission", "calendar.events", false]);
    await t.page.getByRole("button", { name: "Disconnect", exact: true }).click();
    await t.page.getByLabel("Pairing key").waitFor();
    assert.equal(await t.page.getByText("Calendar", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "deleting a transcript leaves conversation history"() {
    const t = await open({ a: [task("keep-note", "completed", { normalized_input: "save the note", summary: "Note saved." })] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Listening", { exact: true }).first().waitFor();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list calendar notes" }], { isFinal: true })],
      });
    });
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Command"]')?.value === "list calendar notes");
    await t.page.getByRole("button", { name: "Delete transcript", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");
    await t.page.getByText("Note saved.", { exact: true }).waitFor();
    assert.equal(t.state.calls.includes("DELETE /tasks"), false);
    await t.context.close();
  },

  async "text reasoning consent stays separate from microphone consent"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.evaluate(() => {
      window.__confirm = [];
      window.confirm = (message) => {
        window.__confirm.push(message);
        return window.__allowText === true;
      };
      window.__allowText = false;
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("The text was not sent. The draft is still here.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list notes");
    assert.equal(t.state.calls.includes("POST /commands/stream"), false);
    const asked = await t.page.evaluate(() => window.__confirm[0] || "");
    assert.match(asked, /separate from microphone audio consent/);
    assert.doesNotMatch(asked, /speech provider/);
    await t.page.evaluate(() => { window.__allowText = true; });
    t.state.next = () => task("note-list", "completed", { mode: "ask", normalized_input: "list notes", summary: "Two notes are saved." });
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Two notes are saved.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "repeated sign-ins leave no listeners behind"() {
    const t = await open({ a: [], b: [] });
    await t.signIn("a");
    const before = await t.page.evaluate(() => window.listenerCount());
    for (let i = 0; i < 50; i++) {
      await t.signOut();
      await t.page.getByLabel("Pairing key").fill(`key-${i % 2 ? "a" : "b"}`);
      await t.page.getByRole("button", { name: "Connect" }).click();
      await t.page.getByLabel("Disconnect").waitFor();
      await t.page.waitForFunction(() => !document.querySelector('[aria-label="Disconnect"]').disabled);
    }
    assert.equal(await t.page.evaluate(() => window.listenerCount()), before);
    await t.context.close();
  },

  async "status locale settings and keyboard stay scoped and honest"() {
    const running = await open({
      a: [
        task("scope-run", "executing", { normalized_input: "scope run", summary: "Still running." }),
        task("scope-wait", "awaiting_confirmation", {
          normalized_input: "scope wait",
          summary: "Needs a decision.",
          approval_id: "apr_scope",
          created_at: "2026-12-30T10:00:00Z",
        }),
      ],
    });
    running.state.capabilities = {
      modes: [],
      speech_languages: [],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "calendar", label: "Calendar", status: "available", granted: true },
        { id: "reminders", label: "Reminders", status: "available", granted: true },
        { id: "search", label: "Search", status: "available", granted: true },
      ],
    };
    running.state.permissions = [
      { permission_id: "calendar.events", title: "Calendar", description: "", scope: "", granted: true },
      { permission_id: "browser.research", title: "Browser", description: "", scope: "", granted: true },
    ];
    await running.signIn("a");
    const skipRun = running.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipRun.isVisible()) await skipRun.click();
    await running.page.getByText("Running work", { exact: true }).waitFor();
    await running.page.getByText("Pending approval", { exact: true }).waitFor();
    await running.page.getByRole("region", { name: "Suggested next actions" }).waitFor();
    assert.equal(await running.page.locator("article.task-card").filter({ hasText: "scope wait" }).locator("time").first().getAttribute("datetime"), "2026-12-30T10:00:00Z");
    assert.equal(await running.page.locator("[data-canonical-id='scope-wait']").count(), 1);
    await running.context.close();

    const loading = await open({ a: [] });
    const historyHold = gate();
    const reminderHold = gate();
    loading.state.hold["GET /tasks"] = historyHold.wait;
    loading.state.hold["GET /reminders"] = reminderHold.wait;
    await loading.page.getByLabel("Pairing key").fill("key-a");
    await loading.page.getByRole("button", { name: "Connect" }).click();
    await loading.page.getByText("Loading conversation history…", { exact: true }).waitFor();
    assert.equal(await loading.page.getByText("No commands yet", { exact: true }).count(), 0);
    historyHold.open();
    await loading.page.getByText("Loading reminders…", { exact: true }).waitFor();
    reminderHold.open();
    await loading.page.getByText("Conversation", { exact: true }).waitFor();
    const skipLoad = loading.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipLoad.isVisible()) await skipLoad.click();
    await loading.page.getByText("Assistant state: Idle", { exact: true }).waitFor();
    await loading.page.getByText("Suggestions follow current permissions and saved favorites.", { exact: true }).waitFor();
    await loading.context.close();

    const t = await open({
      a: [
        task("scope-long", "completed", {
          normalized_input: "scope long",
          summary: "supercalifragilisticexpialidocious".repeat(8),
        }),
      ],
    });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    t.state.capabilities = {
      modes: [],
      speech_languages: [],
      tools: [{ id: "notes", label: "Notes", status: "available", granted: true }],
    };
    t.state.providers = {
      active_provider: "local",
      active_model: "vayu-local-rules-v1",
      credentials_configured: false,
      in_cooldown: false,
      cooldown_remaining_seconds: 0,
      latency: { samples: 1, p50_ms: 12, p95_ms: 12, calls: 1 },
      error_counts: {},
      checked_at: "2026-12-30T10:00:00Z",
      providers: [{ id: "local", label: "Local", model: "vayu-local-rules-v1", status: "ready", egress: "none", configured: true }],
    };
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const longCard = t.page.locator("article.task-card").filter({ hasText: "scope long" });
    await longCard.waitFor();
    assert.equal(await longCard.evaluate((node) => node.scrollWidth <= node.clientWidth + 1), true);

    await t.page.getByRole("textbox", { name: "Command", exact: true }).focus();
    await t.page.keyboard.press("Tab");
    const outline = await t.page.evaluate(() => {
      const active = document.activeElement;
      if (!(active instanceof HTMLElement)) return "";
      active.focus();
      return getComputedStyle(active).outlineStyle;
    });
    assert.notEqual(outline, "");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Settings", exact: true }).waitFor();

    const capabilityHold = gate();
    t.state.hold["GET /capabilities"] = capabilityHold.wait;
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Loading capability inventory…", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("No tools are listed.", { exact: true }).count(), 0);
    capabilityHold.open();
    await t.page.getByText("Notes", { exact: true }).waitFor();

    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Recognition path: browser speech. This window does not claim local or cloud processing unless the browser reports it.", { exact: true }).waitFor();
    await t.page.getByText("Cloned or imitated voices are not offered.", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      const raw = JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}");
      raw.voiceUri = "missing-voice";
      if (raw.accounts?.a) raw.accounts.a.voiceUri = "missing-voice";
      localStorage.setItem("vayu.settings.v1", JSON.stringify(raw));
    });
    await t.page.reload();
    await t.signIn("a");
    const skipVoice = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipVoice.isVisible()) await skipVoice.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("The selected voice is not available on this device.", { exact: true }).waitFor();

    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "AI", exact: true }).click();
    await t.page.getByText("Last provider check:", { exact: false }).waitFor();
    assert.equal(await t.page.locator("time[datetime='2026-12-30T10:00:00Z']").count() > 0, true);

    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByText("Settings use a versioned schema scoped to the signed-in account on this device.", { exact: true }).waitFor();
    const downloadPromise = t.page.waitForEvent("download");
    await t.page.getByRole("button", { name: "Export local preferences", exact: true }).click();
    const download = await downloadPromise;
    const exported = await download.path();
    const exportedText = exported ? await (await import("node:fs/promises")).readFile(exported, "utf8") : "";
    assert.match(exportedText, /"version": 1/);
    assert.doesNotMatch(exportedText, /pairing|token|key-a/i);
    await t.page.getByText("Exported local preferences. Pairing keys and tokens are not included.", { exact: true }).waitFor();
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.match(stored, /"version":1/);
    assert.match(stored, /"deviceId":/);
    assert.doesNotMatch(stored, /key-a|pairing/);
    assert.deepEqual(await t.page.evaluate(() => Object.keys(localStorage)), ["vayu.settings.v1"]);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Assistant state: Listening", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list notes" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Assistant state: Transcribing", { exact: true }).waitFor();
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: false,
    }];
    await t.page.evaluate(() => window.dispatchEvent(new Event("focus")));
    await t.page.getByText("Assistant state: Idle", { exact: true }).waitFor();
    assert.equal(t.state.calls.some((call) => /audio|recording/i.test(call)), false);

    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    const thinkHold = gate();
    t.state.hold["/commands/stream"] = thinkHold.wait;
    t.state.next = () => task("list-notes", "completed", { normalized_input: "list notes", summary: "Notes listed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Assistant state: Thinking", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    thinkHold.open();
    await t.page.getByRole("heading", { name: "list notes" }).waitFor();

    await t.page.getByRole("button", { name: "Plan", exact: true }).click();
    const planHold = gate();
    t.state.hold["/commands/stream"] = planHold.wait;
    t.state.next = () => task("planned-scope", "planned", { normalized_input: "plan notes", summary: "Plan ready." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("plan notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Assistant state: Planning", { exact: true }).waitFor();
    planHold.open();
    await t.page.getByText("Plan ready.", { exact: true }).waitFor();

    t.state.reminderFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("remind me in 2 minutes to stretch");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Saved by the engine. This window does not keep a cloud timer if the engine stops.", { exact: true }).count(), 0);

    await t.page.getByRole("button", { name: "Toggle floating orb", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).focus();
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Command");
    assert.equal(await t.page.locator("[data-canonical-id='scope-long'] bdi").innerText(), "scope-long");

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByLabel("Default mode", { exact: true }).selectOption("ask");
    await t.page.getByLabel("Disconnect").click();
    await t.signIn("b");
    const skipB = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipB.isVisible()) await skipB.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    assert.equal(await t.page.getByLabel("Default mode", { exact: true }).inputValue(), "agent");
    await t.page.getByLabel("Display language").selectOption("ar-XA");
    await t.page.setViewportSize({ width: 390, height: 720 });
    assert.equal(await t.page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1), true);
    await t.context.close();

    const rtl = await open({ a: [] });
    await rtl.signIn("a");
    const skipRtl = rtl.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipRtl.isVisible()) await skipRtl.click();
    await rtl.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await rtl.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    if (!(await rtl.page.getByLabel("Reduced motion", { exact: true }).isChecked())) {
      await rtl.page.getByLabel("Reduced motion", { exact: true }).click();
    }
    await rtl.page.evaluate(() => {
      const raw = JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}");
      raw.privateNotifications = false;
      if (raw.accounts?.a) raw.accounts.a.privateNotifications = false;
      localStorage.setItem("vayu.settings.v1", JSON.stringify(raw));
    });
    await rtl.page.reload();
    await rtl.signIn("a");
    const skipRtlAgain = rtl.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipRtlAgain.isVisible()) await skipRtlAgain.click();
    const kept = await rtl.page.evaluate(() => JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}"));
    assert.equal(kept.reducedMotion, true);
    assert.equal(kept.privateNotifications, false);
    await rtl.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await rtl.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await rtl.page.getByLabel("RTL layout", { exact: true }).click();
    await rtl.page.getByLabel("Display language").selectOption("ar-XA");
    await rtl.page.getByRole("button", { name: "إعادة عرض التعريف", exact: true }).click();
    await rtl.page.getByRole("button", { name: "التالي", exact: true }).click();
    await rtl.page.getByRole("button", { name: "تخطي التعريف" }).click();
    await rtl.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "الإعدادات", exact: true }).click();
    await rtl.page.getByRole("navigation", { name: "أقسام الإعدادات" }).getByRole("button", { name: "المظهر", exact: true }).click();
    if (await rtl.page.getByLabel("تقليل الحركة", { exact: true }).isChecked()) {
      await rtl.page.getByLabel("تقليل الحركة", { exact: true }).click();
    }
    await rtl.page.getByRole("navigation", { name: "أقسام الإعدادات" }).getByRole("button", { name: "عام", exact: true }).click();
    await rtl.page.getByRole("button", { name: "إعادة عرض التعريف", exact: true }).click();
    await rtl.page.getByRole("button", { name: "التالي", exact: true }).click();
    const flipped = await rtl.page.locator(".dir-flip").first().evaluate((node) => getComputedStyle(node).transform);
    assert.notEqual(flipped, "none");
    await rtl.context.close();

    const fav = await open({ a: [] });
    fav.state.capabilities = {
      modes: [],
      speech_languages: [],
      tools: [
        { id: "notes", label: "Notes", status: "available", granted: true },
        { id: "calendar", label: "Calendar", status: "available", granted: true },
        { id: "reminders", label: "Reminders", status: "available", granted: true },
        { id: "search", label: "Search", status: "available", granted: true },
      ],
    };
    fav.state.permissions = [
      { permission_id: "calendar.events", title: "Calendar", description: "", scope: "", granted: true },
      { permission_id: "browser.research", title: "Browser", description: "", scope: "", granted: true },
    ];
    await fav.signIn("a");
    const skipFav = fav.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipFav.isVisible()) await skipFav.click();
    await fav.page.evaluate(() => {
      const raw = JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}");
      raw.favoriteExamples = ["ideaNote"];
      if (raw.accounts?.a) raw.accounts.a.favoriteExamples = ["ideaNote"];
      localStorage.setItem("vayu.settings.v1", JSON.stringify(raw));
    });
    await fav.page.reload();
    await fav.signIn("a");
    const skipFavAgain = fav.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipFavAgain.isVisible()) await skipFavAgain.click();
    const suggested = fav.page.getByRole("region", { name: "Suggested next actions" });
    await suggested.getByRole("button", { name: "Suggested next actions: Take a note", exact: true }).waitFor();
    assert.equal(await suggested.getByRole("button", { name: "Suggested next actions: Plan an event", exact: true }).count(), 0);
    await fav.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await fav.page.getByLabel("Display language").selectOption("en-XA");
    await fav.page.setViewportSize({ width: 390, height: 720 });
    assert.equal(await fav.page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1), true);
    await fav.context.close();
  },

  async "hidden capture code isolation and reminder times stay explicit"() {
    const t = await open({
      a: [task("iso-1", "completed", {
        normalized_input: "show code",
        summary: "Use `list_notes` and keep 42.",
        created_at: "2026-12-30T10:00:00Z",
      })],
    });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    t.state.reminders = [{
      reminder_id: "rem_iso",
      title: "Stretch",
      due_at_input: "2026-12-30T10:00:00Z",
      due_at_utc: "2026-12-30T10:00:00Z",
      timezone: "UTC",
      private: false,
      status: "scheduled",
      delivery: "pending",
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const answer = t.page.locator("article.task-card").filter({ hasText: "show code" });
    await answer.locator("bdi code").getByText("list_notes", { exact: true }).waitFor();
    await answer.locator("bdi").getByText("42", { exact: true }).waitFor();
    assert.equal(await t.page.locator("time[datetime='2026-12-30T10:00:00Z']").count() > 0, true);
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.evaluate(() => {
      Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
      document.dispatchEvent(new Event("visibilitychange"));
    });
    await t.page.getByText("Assistant state: Idle", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    t.state.next = () => task("iso-send", "completed", { normalized_input: "list notes", summary: "Notes listed." });
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Notes listed.", { exact: true }).waitFor();
    const sent = t.state.streams.at(-1);
    assert.deepEqual(Object.keys(sent).sort(), ["device", "mode", "session_id", "text"]);
    assert.equal(JSON.stringify(sent).includes("audio"), false);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    if (!(await t.page.getByLabel("Reduced motion", { exact: true }).isChecked())) {
      await t.page.getByLabel("Reduced motion", { exact: true }).click();
    }
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("1.00×", { exact: false }).waitFor();
    await t.context.close();
  },

  async "locale answers failed requests and device names stay recoverable"() {
    const telugu = "తెలుగు పాఠం చాలా పొడవైన పదం ".repeat(6).trim();
    const hindi = "हिन्दी वाक्य बहुत लंबा शब्द ".repeat(6).trim();
    const longWord = "supercalifragilistic" + "x".repeat(48);
    const combining = "Cafe\u0301, 12?";
    const t = await open({
      a: [
        task("mix-te", "completed", {
          normalized_input: "show telugu",
          summary: `${telugu} ${longWord} \`list_notes\` $E=mc^2$ https://example.test/notes`,
          created_at: "2026-12-30T10:00:00Z",
          updated_at: "2026-12-30T10:05:00Z",
          elapsed_ms: 42.5,
        }),
        task("mix-hi", "completed", {
          normalized_input: "show hindi",
          summary: hindi,
          created_at: "2026-12-30T11:00:00Z",
        }),
        task("bad-answer", "completed", {
          normalized_input: "broken answer",
          summary: "Visible draft\u0001kept",
          created_at: "2026-12-30T12:00:00Z",
        }),
      ],
    });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    const now = new Date().toISOString();
    t.state.devices = [
      { device_id: "dev_same_a", device_name: "Desk phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
      { device_id: "dev_same_w", device_name: "Desk phone", platform: "windows", account_id: "a", paired_at: now, last_seen: "2026-12-30T10:00:00Z", revoked: false },
      { device_id: "dev_other", device_name: "Other account phone", platform: "android", account_id: "b", paired_at: now, last_seen: now, revoked: false },
    ];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("Recognized text stays in this session unless you send it. This window does not synchronize transcripts to another device.", { exact: true }).waitFor();

    const teluguCard = t.page.locator("article.task-card").filter({ hasText: "show telugu" });
    await teluguCard.locator(".answer-body").waitFor();
    assert.equal(await teluguCard.locator(".answer-body").getAttribute("lang"), "te");
    await teluguCard.getByText("list_notes", { exact: true }).waitFor();
    await teluguCard.getByText("$E=mc^2$", { exact: true }).waitFor();
    await teluguCard.getByRole("link", { name: "https://example.test/notes" }).waitFor();
    await teluguCard.getByText("Elapsed 42.5 ms", { exact: true }).waitFor();
    assert.equal(await teluguCard.locator("time[datetime='2026-12-30T10:00:00Z']").count(), 1);
    const hindiCard = t.page.locator("article.task-card").filter({ hasText: "show hindi" });
    assert.equal(await hindiCard.locator(".answer-body").getAttribute("lang"), "hi");
    const recovered = t.page.locator("article.task-card").filter({ hasText: "broken answer" });
    await recovered.getByText("The answer is shown as plain text after a display problem.", { exact: true }).waitFor();
    await recovered.getByText("Visible draft", { exact: false }).waitFor();
    const selectable = await teluguCard.locator(".answer-body").evaluate((node) => getComputedStyle(node).userSelect);
    assert.equal(selectable, "text");

    await t.page.setViewportSize({ width: 390, height: 720 });
    assert.equal(await t.page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1), true);
    await t.page.setViewportSize({ width: 1280, height: 720 });

    await t.page.getByRole("button", { name: "Dictate", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.evaluate((text) => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: text }], { isFinal: false })],
      });
    }, combining);
    await t.page.getByText("Partial recognition.", { exact: false }).waitFor();
    assert.equal(await t.page.locator("[aria-live='off']").filter({ hasText: "Partial recognition" }).count(), 1);
    await t.page.evaluate((text) => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: text }], { isFinal: true })],
      });
    }, combining);
    await t.page.getByText("Final recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), combining);
    t.state.next = () => task("combining", "completed", { normalized_input: combining, summary: combining });
    await t.page.getByRole("button", { name: "Send", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: combining }).waitFor();
    assert.equal(t.state.streams.at(-1).text, combining);
    assert.deepEqual(Object.keys(t.state.streams.at(-1)).sort(), ["device", "mode", "session_id", "text"]);

    await t.page.getByRole("button", { name: "Ask", exact: true }).click();
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    t.state.next = () => task("held-send", "completed", { normalized_input: "hold this", summary: "Held answer." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("hold this");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await t.page.getByText("Assistant state: Thinking", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Send", exact: true }).count(), 0);
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 2);
    assert.equal(t.state.streams.at(-1).mode, "ask");
    slow.open();
    await t.page.getByText("Held answer.", { exact: true }).waitFor();

    t.state.streamFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keep the failed draft");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("unavailable", { exact: true }).waitFor();
    await t.page.getByText("The request did not finish. The draft stays in the command box.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keep the failed draft");
    assert.equal(await t.page.getByRole("button", { name: "Cancel", exact: true }).count(), 0);
    t.state.streamFail = false;

    await t.context.setOffline(true);
    await t.page.getByText("Offline", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Engine unreachable. Check the connection and refresh history.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keep the failed draft");
    await t.context.setOffline(false);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Speech stays in this browser. Microphone audio is not sent to the engine.", { exact: true }).waitFor();
    await t.page.getByText("Cloned or imitated voices are not offered.", { exact: true }).waitFor();
    await t.page.getByText("1.00×", { exact: false }).waitFor();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await t.page.getByText("Devices with the same name stay separate. Identifiers are not shown.", { exact: true }).waitFor();
    await t.page.getByText("Desk phone (android)", { exact: true }).waitFor();
    await t.page.getByText("Desk phone (windows)", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Other account phone", { exact: false }).count(), 0);
    const deviceText = await t.page.locator("body").innerText();
    assert.equal(deviceText.includes("dev_same_a"), false);
    assert.equal(deviceText.includes("dev_same_w"), false);
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Owner AI Vault", exact: true }).click();
    await t.page.getByLabel("API secret value", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("API secret value", { exact: true }).getAttribute("type"), "password");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    if (!(await t.page.getByLabel("High contrast", { exact: true }).isChecked())) {
      await t.page.getByLabel("High contrast", { exact: true }).click();
    }
    if (!(await t.page.getByLabel("Reduced motion", { exact: true }).isChecked())) {
      await t.page.getByLabel("Reduced motion", { exact: true }).click();
    }
    assert.equal(await t.page.locator(".shell").getAttribute("data-text-scale"), "130");
    assert.equal(await t.page.locator(".shell").getAttribute("data-contrast"), "high");
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    const sendLook = await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).evaluate((node) => {
      const style = getComputedStyle(node);
      return { cursor: style.cursor };
    });
    assert.equal(sendLook.cursor, "pointer");
    await t.context.close();

    const other = await open({ a: [] });
    other.state.devices = [
      { device_id: "dev_same_a", device_name: "Desk phone", platform: "android", account_id: "a", paired_at: now, last_seen: now, revoked: false },
      { device_id: "dev_b", device_name: "Account b phone", platform: "android", account_id: "b", paired_at: now, last_seen: now, revoked: false },
    ];
    await other.signIn("b");
    const skipB = other.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipB.isVisible()) await skipB.click();
    await other.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await other.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Tools & devices", exact: true }).click();
    await other.page.getByText("Account b phone (android)", { exact: true }).waitFor();
    assert.equal(await other.page.getByText("Desk phone", { exact: false }).count(), 0);
    await other.context.close();
  },

  async "cancel stops a held command and keeps the draft"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    t.state.next = () => task("cancel-probe", "completed", { normalized_input: "cancel probe", summary: "Probe landed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("cancel probe");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    await t.page.getByRole("button", { name: "Cancel", exact: true }).click();
    await t.page.getByText("Request interrupted. Check history before retrying.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "cancel probe");
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    slow.open();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Probe landed.", { exact: true }).count(), 0);
    assert.equal(await t.page.getByRole("button", { name: "Cancel", exact: true }).count(), 0);
    await t.context.close();
  },

  async "control states keyboard and locale numbers stay distinct"() {
    const t = await open({
      a: [task("num-1", "completed", {
        normalized_input: "show elapsed",
        summary: "Elapsed sample.",
        created_at: "2026-12-30T10:00:00Z",
        elapsed_ms: 42.5,
      })],
    });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const send = t.page.getByRole("button", { name: "Send", exact: true });
    await send.waitFor();
    assert.equal(await send.isDisabled(), true, "empty command should disable Send");
    const disabled = await send.evaluate((node) => {
      const style = getComputedStyle(node);
      return { cursor: style.cursor, color: style.color };
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    assert.equal(await send.isDisabled(), false);
    const enabled = await send.evaluate((node) => {
      const style = getComputedStyle(node);
      return { cursor: style.cursor, color: style.color };
    });
    assert.notEqual(disabled.color, enabled.color);
    assert.equal(disabled.cursor, "default");
    assert.equal(enabled.cursor, "pointer");
    await send.hover();
    const hovered = await send.evaluate((node) => getComputedStyle(node).backgroundColor);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).focus();
    await t.page.keyboard.press("Tab");
    const focused = await send.evaluate((node) => {
      const style = getComputedStyle(node);
      return document.activeElement === node && style.outlineStyle === "solid" && style.outlineWidth === "3px";
    });
    assert.equal(focused, true, "keyboard focus should show the Send outline");
    const box = await send.boundingBox();
    assert.ok(box);
    await t.page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await t.page.mouse.down();
    const pressed = await send.evaluate((node) => getComputedStyle(node).transform);
    await t.page.mouse.up();
    assert.notEqual(pressed, "none");
    const card = t.page.locator("article.task-card").filter({ hasText: "show elapsed" });
    await card.getByText("Elapsed 42.5 ms", { exact: true }).waitFor();
    const nav = t.page.getByRole("navigation", { name: "Primary navigation" });
    await nav.getByRole("button", { name: "Settings", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("navigation", { name: "Settings sections" }).waitFor();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByLabel("Display language").selectOption("ar-XA");
    await t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "المساعد", exact: true }).click();
    const arabicElapsed = await t.page.evaluate(() => new Intl.NumberFormat("ar", { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(42.5));
    await t.page.locator("article.task-card").filter({ hasText: "show elapsed" }).getByText(arabicElapsed, { exact: false }).waitFor();
    assert.ok(hovered);
    await t.context.close();
  },

  async "keyboard reaches navigation dictation and the command palette"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const dictate = t.page.getByRole("button", { name: "Dictate", exact: true });
    await dictate.focus();
    await t.page.waitForTimeout(120);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Dictate");
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await dictate.waitFor();
    const nav = t.page.getByRole("navigation", { name: "Primary navigation" });
    for (const name of ["Inspector", "Activity", "Memory", "Permissions", "Settings", "Assistant"]) {
      const button = nav.getByRole("button", { name, exact: true });
      for (let i = 0; i < 100 && await button.isDisabled(); i++) await t.page.waitForTimeout(50);
      await button.focus();
      await t.page.keyboard.press("Enter");
      for (let i = 0; i < 100 && await button.getAttribute("aria-current") !== "page"; i++) await t.page.waitForTimeout(50);
      assert.equal(await button.getAttribute("aria-current"), "page", name);
    }
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    const dialog = t.page.getByRole("dialog", { name: "Command palette" });
    await dialog.waitFor();
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Open command palette");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    t.state.next = () => task("keyboard-send", "completed", { normalized_input: "list notes", summary: "Notes listed." });
    await t.page.getByRole("button", { name: "Send", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByText("Notes listed.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "timeout connection loss and a large stream keep the draft"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    t.state.next = () => task("slow-1", "completed", { normalized_input: "slow command", summary: "Slow command finished." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("slow command");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await t.page.getByText("Working…", { exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    assert.equal(await t.page.getByRole("button", { name: "Send", exact: true }).count(), 0);
    slow.open();
    await t.page.getByText("Slow command finished.", { exact: true }).waitFor();

    t.state.dropStream = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("lost command");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Engine unreachable. Check the connection and refresh history.", { exact: true }).waitFor();
    await t.page.getByText("Offline", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "lost command");
    t.state.dropStream = false;
    await t.page.getByLabel("Refresh").click();
    await t.page.getByText("Paired", { exact: true }).waitFor();
    t.state.next = () => task("back-1", "completed", { normalized_input: "lost command", summary: "Connection returned." });
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Connection returned.", { exact: true }).waitFor();

    const held = gate();
    t.state.hold["/commands/stream"] = held.wait;
    t.state.next = () => task("late-timeout", "completed", { normalized_input: "timeout command", summary: "Timeout landed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("timeout command");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await t.page.clock.fastForward(15001);
    await t.page.getByText("Request timed out. Check history before retrying.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "timeout command");
    held.open();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Timeout landed.", { exact: true }).count(), 0);

    t.state.streamHuge = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("large stream");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("The response was too large to keep reading.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "large stream");
    t.state.streamHuge = false;
    await t.context.close();
  },

  async "capture audio transcripts and permission grants stay local and confirmed"() {
    const t = await open({ a: [] });
    t.state.permissions = [
      { permission_id: "voice.microphone", title: "Microphone", description: "", scope: "device", granted: true },
      { permission_id: "calendar.events", title: "Calendar", description: "", scope: "account", granted: false },
    ];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      window.__tracks = [];
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => {
        const stream = dest.stream.clone();
        const track = stream.getTracks()[0];
        const stop = track.stop.bind(track);
        const row = { stopped: false };
        track.stop = () => { row.stopped = true; stop(); };
        window.__tracks.push(row);
        return stream;
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Dictate status: listening.", { exact: true }).waitFor();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "private transcript" }], { isFinal: true })],
      });
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.waitForFunction(() => document.querySelector("textarea")?.value === "private transcript");
    assert.equal(t.state.calls.some((call) => call.includes("/voice/transcribe")), false);
    assert.equal((t.state.streams ?? []).some((body) => JSON.stringify(body).includes("private transcript")), false);
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.equal(stored.includes("private transcript"), false);
    t.state.permissions = t.state.permissions.map((row) => row.permission_id === "voice.microphone" ? { ...row, granted: false } : row);
    await t.page.getByLabel("Refresh").click();
    await t.page.waitForFunction(() => window.__tracks.length > 0 && window.__tracks.every((row) => row.stopped));
    await t.page.getByRole("heading", { name: "Listening" }).waitFor({ state: "hidden" });

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Permissions", exact: true }).click();
    let grantAsk = "";
    t.page.once("dialog", (dialog) => { grantAsk = dialog.message(); });
    await t.page.getByText("Calendar", { exact: true }).locator("xpath=ancestor::div[./button]").getByRole("button", { name: "Revoked", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "permission" && row[2] === true); i++) await t.page.waitForTimeout(50);
    assert.match(grantAsk, /Grant Calendar on this device/);
    assert.deepEqual(t.state.sent.find((row) => row[0] === "permission" && row[1] === "calendar.events"), ["permission", "calendar.events", true]);

    t.state.capabilities = { modes: [], tools: [], speech_languages: ["en"] };
    t.state.permissions = t.state.permissions.map((row) => row.permission_id === "voice.microphone" ? { ...row, granted: true } : row);
    t.state.transcribeText = "engine words";
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.waitForFunction(() => (window.__tracks || []).length > 0);
    for (let i = 0; i < 80 && !t.state.sent.some((row) => row[0] === "transcribe"); i++) await t.page.waitForTimeout(50);
    const transcribed = t.state.sent.find((row) => row[0] === "transcribe");
    assert.ok(transcribed, t.state.calls.join("|"));
    assert.match(transcribed[1], /language=en/);
    assert.match(transcribed[2], /audio\/wav/);
    await t.page.getByText("The engine has not reported a selected language.", { exact: false }).waitFor();
    await t.page.evaluate(() => window.dispatchEvent(new Event("pagehide")));
    await t.page.waitForFunction(() => window.__tracks.every((row) => row.stopped));
    await t.context.close();
  },

  async "keyboard focus touch targets secrets and the latest settings write stay distinct"() {
    const t = await open({ a: [] });
    await t.page.setViewportSize({ width: 390, height: 800 });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const dictate = t.page.getByRole("button", { name: "Dictate", exact: true });
    await dictate.focus();
    await t.page.clock.runFor(2000);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Dictate");
    const dictateBox = await dictate.boundingBox();
    assert.ok(dictateBox && dictateBox.width >= 44 && dictateBox.height >= 44);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("touch target");
    const send = t.page.getByRole("button", { name: "Send", exact: true });
    const sendBox = await send.boundingBox();
    assert.ok(sendBox && sendBox.width >= 44 && sendBox.height >= 44);
    assert.ok(dictateBox.x + dictateBox.width <= sendBox.x + 1 || dictateBox.y + dictateBox.height <= sendBox.y + 1 || sendBox.x + sendBox.width <= dictateBox.x + 1);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Reduced motion", { exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    const motion = await t.page.getByRole("button", { name: "Reset appearance only", exact: true }).evaluate((node) => getComputedStyle(node).transitionDuration);
    assert.equal(motion, "0s");
    await t.page.getByRole("button", { name: "Disconnect", exact: true }).click();
    const pairing = t.page.getByLabel("Pairing key");
    await pairing.waitFor();
    assert.equal(await pairing.getAttribute("type"), "password");
    await pairing.fill("secret-pairing-value");
    assert.equal(await t.page.getByText("secret-pairing-value", { exact: false }).count(), 0);

    await t.signIn("a");
    const other = await t.context.newPage();
    await other.goto(t.page.url());
    const current = await t.page.evaluate(() => JSON.parse(localStorage.getItem("vayu.settings.v1") || "{}"));
    await other.evaluate((blob) => {
      localStorage.setItem("vayu.settings.v1", JSON.stringify({
        ...blob,
        theme: "dark",
        updatedAt: Date.now() + 5000,
      }));
    }, current);
    await t.page.getByText("Settings used the latest write. This window does not merge two edits.", { exact: true }).waitFor();
    await t.page.waitForFunction(() => document.querySelector(".shell")?.getAttribute("data-dark") === "true");
    await other.close();
    await t.context.close();
  },

  async "clipping packs barge-in and keyboard cancel stay distinct"() {
    const t = await open({ a: [task("spoken", "completed", { normalized_input: "read this", raw_input: "read this", summary: "First sentence. Second sentence." })] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    t.state.capabilities = { modes: [], tools: [], speech_languages: ["en"] };
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Engine speech packs: en", { exact: true }).waitFor();
    await t.page.getByText("Last used speech language: en-US", { exact: true }).waitFor();
    await t.page.getByLabel("Voice language setting", { exact: true }).selectOption("te-IN");
    await t.page.getByText("Last used speech language: te-IN", { exact: true }).waitFor();
    await t.page.getByText("The speech model for this language is not installed. Type a command.", { exact: true }).waitFor();
    t.state.capabilities = { modes: [], tools: [], speech_languages: [] };
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByLabel("Voice language setting", { exact: true }).selectOption("en-US");
    await t.page.evaluate(() => { window.WebAssembly = undefined; });
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "General", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Local speech recognition needs WebAssembly. Typing stays available.", { exact: true }).waitFor();

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.waitForFunction(() => speechSynthesis.getVoices().some((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")));
    await t.page.evaluate(() => {
      window.__cancelled = 0;
      const cancel = window.speechSynthesis.cancel.bind(window.speechSynthesis);
      window.speechSynthesis.speak = () => {};
      window.speechSynthesis.cancel = () => {
        window.__cancelled += 1;
        return cancel();
      };
    });
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.getByRole("heading", { name: "Speaking" }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    assert.ok((await t.page.evaluate(() => window.__cancelled || 0)) >= 1);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "  list   notes  " }], { isFinal: true })],
      });
    });
    await t.page.waitForFunction(() => document.querySelector("textarea")?.value === "list notes");
    const finish = t.page.getByRole("button", { name: "Finish dictation", exact: true });
    if (await finish.count()) await finish.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();

    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      gain.gain.value = 8;
      osc.connect(gain).connect(dest);
      osc.start();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Input is clipping. Transcription quality is not claimed.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();

    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keyboard cancel");
    await t.page.getByRole("button", { name: "Send", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByText("Request interrupted. Check history before retrying.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keyboard cancel");
    slow.open();
    await t.page.getByRole("button", { name: "Switch theme", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByLabel("Refresh").focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByText("Paired", { exact: true }).waitFor();
    await t.context.close();
  },

  async "speech pack consent runtime and unused removal stay explicit"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Browser speech runtime:", { exact: false }).waitFor();
    const runtime = await t.page.getByText("Browser speech runtime:", { exact: false }).innerText();
    assert.match(runtime, /WebAssembly available|WebAssembly unavailable/);
    assert.match(runtime, /SIMD available|SIMD unavailable/);
    let removeAsk = "";
    t.page.once("dialog", (dialog) => { removeAsk = dialog.message(); });
    await t.page.getByRole("button", { name: "Remove unused English speech pack", exact: true }).click();
    await t.page.getByText("Unused English speech pack removed from this browser.", { exact: true }).waitFor();
    assert.match(removeAsk, /Remove the unused local English speech pack/);
    const packHold = gate();
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", async (route) => {
      if (route.request().method() === "GET") await packHold.wait;
      await route.fulfill({ status: 200, headers: { "content-type": "application/gzip" }, body: "pack" });
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    let packAsk = "";
    t.page.once("dialog", (dialog) => { packAsk = dialog.message(); });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    for (let i = 0; i < 40 && !packAsk; i++) await t.page.waitForTimeout(50);
    assert.match(packAsk, /Local English speech uses browser storage/);
    assert.match(packAsk, /about (\d+|unknown) bytes are free/);
    assert.match(packAsk, /pack is about (\d+|unknown) bytes/);
    await t.page.getByText("Loading local speech", { exact: true }).waitFor();
    const removal = await t.page.evaluate(async () => {
      const voice = await import("/src/voice.ts");
      try {
        await voice.removeEnglishPack();
        return "removed";
      } catch (error) {
        return String(error?.message || error);
      }
    });
    assert.match(removal, /in use/);
    packHold.open();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed while pack loads");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed while pack loads");
    await t.context.close();
  },

  async "silence clipping and an unsupported speech runtime stay usable"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.setViewportSize({ width: 390, height: 800 });
    const mode = t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask", exact: true });
    const modeBox = await mode.boundingBox();
    assert.ok(modeBox && modeBox.width >= 44 && modeBox.height >= 44);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).click();
    assert.equal(await t.page.getByRole("heading", { name: "Listening" }).count(), 0);
    assert.equal((t.state.streams ?? []).length, 0);

    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      gain.gain.value = 0.2;
      osc.connect(gain).connect(dest);
      osc.start();
      window.__silence = () => osc.stop();
      navigator.mediaDevices.getUserMedia = async (constraints) => {
        window.__capture = constraints;
        return dest.stream.clone();
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Dictate status: listening.", { exact: true }).waitFor();
    const dictate = await t.page.getByRole("button", { name: "Finish dictation", exact: true }).boundingBox();
    const status = await t.page.getByText("Dictate status: listening.", { exact: true }).boundingBox();
    assert.ok(dictate && status);
    assert.ok(Math.abs(status.y - dictate.y) < 48 || Math.abs(status.x - dictate.x) < 220);
    assert.equal((await t.page.evaluate(() => window.__capture?.audio?.channelCount)) ?? 0, 1);
    await t.page.evaluate(() => window.__silence());
    await t.page.getByText("Dictation ended after silence.", { exact: true }).waitFor({ timeout: 8000 });
    assert.equal(await t.page.getByText("Dictation stopped manually.", { exact: true }).count(), 0);
    assert.equal(await t.page.getByText("Input is clipping. Transcription quality is not claimed.", { exact: true }).count(), 0);

    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.fulfill({ status: 200, headers: { "content-type": "application/gzip" }, body: "pack" }));
    await t.page.evaluate(() => { window.WebAssembly = undefined; });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Browser speech runtime:", { exact: false }).waitFor();
    await t.page.getByText("Local speech recognition needs WebAssembly. Typing stays available.", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByText("Dictation stopped manually.", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed after unsupported runtime");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed after unsupported runtime");
    await t.context.close();
  },

  async "microphone signal privacy timing and one in-flight command stay bounded"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.setViewportSize({ width: 390, height: 800 });
    const dictate = await t.page.getByRole("button", { name: "Dictate", exact: true }).boundingBox();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("adjacent");
    const send = await t.page.getByRole("button", { name: "Send", exact: true }).boundingBox();
    assert.ok(dictate && send);
    const gapX = dictate.x + dictate.width < send.x ? (dictate.x + dictate.width + send.x) / 2 : dictate.x + dictate.width / 2;
    const gapY = dictate.y + dictate.height < send.y ? (dictate.y + dictate.height + send.y) / 2 : dictate.y + dictate.height / 2;
    if (dictate.x + dictate.width + 2 < send.x || dictate.y + dictate.height + 2 < send.y)
      await t.page.mouse.click(gapX, gapY);
    assert.equal(await t.page.getByRole("heading", { name: "Listening" }).count(), 0);
    assert.equal((t.state.streams ?? []).length, 0);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Use sample command", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "List events");
    assert.equal((t.state.streams ?? []).length, 0);

    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      gain.gain.value = 0.25;
      osc.connect(gain).connect(dest);
      osc.start();
      window.__tone = dest;
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Test mic", exact: true }).click();
    await t.page.waitForFunction(() => Number(document.querySelector('[aria-label="Settings mic meter"]')?.getAttribute("aria-valuenow") || 0) > 0);
    const meter = Number(await t.page.getByLabel("Settings mic meter", { exact: true }).getAttribute("aria-valuenow"));
    assert.ok(meter > 0 && meter <= 100);
    await t.page.getByRole("button", { name: "Test mic", exact: true }).waitFor({ timeout: 8000 });

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      gain.gain.value = 8;
      osc.connect(gain).connect(dest);
      osc.start();
      navigator.mediaDevices.getUserMedia = async () => {
        const stream = dest.stream.clone();
        window.__live = stream.getTracks()[0];
        return stream;
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Input is clipping. Transcription quality is not claimed.", { exact: true }).waitFor();
    const liveMeter = Number(await t.page.getByLabel("Settings mic meter", { exact: true }).getAttribute("aria-valuenow"));
    assert.ok(liveMeter >= 0 && liveMeter <= 100);
    await t.page.evaluate(() => window.__live.stop());
    await t.page.getByText("Microphone disconnected or permission revoked. Capture stopped.", { exact: true }).waitFor();

    await t.page.evaluate(() => {
      navigator.mediaDevices.getUserMedia = async () => { throw new DOMException("missing", "NotFoundError"); };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("No microphone is available. Type a command or connect a device.", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed without a microphone");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed without a microphone");

    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: false,
    }];
    await t.page.getByLabel("Refresh").click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Enable Microphone & Voice in Permissions first.", { exact: true }).waitFor();

    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.page.getByLabel("Refresh").click();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.evaluate(() => { window.__rec = undefined; });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "partial words" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Partial recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Partial recognition. Review the recognized text before sending.", { exact: true }).locator("xpath=ancestor-or-self::*[@aria-live]").getAttribute("aria-live"), "off");
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "partial words done" }], { isFinal: true })],
      });
    });
    await t.page.getByText("Final recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Final recognition. Review the recognized text before sending.", { exact: true }).locator("xpath=ancestor-or-self::*[@aria-live]").getAttribute("aria-live"), "polite");
    const finish = t.page.getByRole("button", { name: "Finish dictation", exact: true });
    if (await finish.count()) await finish.click();

    await t.page.getByRole("button", { name: "Hide private previews", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("pairing phrase for a demo");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).evaluate((node) => getComputedStyle(node).webkitTextSecurity), "disc");
    await t.page.getByRole("button", { name: "Show private previews", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "pairing phrase for a demo");

    const held = gate();
    t.state.hold["/commands/stream"] = held.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("bounded command");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    assert.equal((t.state.streams ?? []).length, 1);
    assert.equal(await t.page.getByRole("button", { name: "Send", exact: true }).count(), 0);
    held.open();
    await t.page.getByRole("button", { name: "Send", exact: true }).waitFor();
    assert.equal((t.state.streams ?? []).length, 1);

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Speech timing is local and does not keep the transcript.", { exact: false }).waitFor();
    assert.equal(await t.page.getByText("partial words done", { exact: false }).count(), 0);
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.equal(stored.includes("partial words"), false);

    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Reduced motion", { exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    const motion = await t.page.locator(".shell").evaluate((node) => getComputedStyle(node).animationName);
    assert.ok(motion === "none" || motion === "");
    await t.context.close();
  },

  async "device route capture format and accessibility controls stay usable"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const real = await t.page.evaluate(async () => (await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === "audioinput" || device.kind === "audiooutput").map((device) => device.label || device.kind));
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Refresh audio devices", exact: true }).click();
    if (real.length) {
      const shown = await t.page.getByLabel("Microphone device", { exact: true }).locator("option").allTextContents();
      assert.ok(shown.length >= 1);
    }
    await t.page.evaluate(() => {
      navigator.mediaDevices.enumerateDevices = async () => [
        { deviceId: "mic-route", kind: "audioinput", label: "Route mic", groupId: "r" },
        { deviceId: "spk-route", kind: "audiooutput", label: "Route speaker", groupId: "r" },
      ];
      navigator.mediaDevices.dispatchEvent(new Event("devicechange"));
    });
    await t.page.getByRole("button", { name: "Refresh audio devices", exact: true }).click();
    await t.page.waitForFunction(() => [...document.querySelector('[aria-label="Microphone device"]')?.options || []].some((option) => option.textContent.includes("Route mic")));
    await t.page.waitForFunction(() => [...document.querySelector('[aria-label="Output device"]')?.options || []].some((option) => option.textContent.includes("Route speaker")));

    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Accessibility", exact: true }).click();
    await t.page.getByText("Switch controls are not available in this browser.", { exact: true }).waitFor();
    await t.page.getByLabel("Accessibility high contrast", { exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-contrast"), "high");
    await t.page.getByLabel("Accessibility reduced motion", { exact: true }).click();
    assert.equal(await t.page.locator(".shell").getAttribute("data-reduced-motion"), "true");
    await t.page.getByLabel("Accessibility text scale", { exact: true }).selectOption("130");
    assert.equal(await t.page.locator("html").getAttribute("data-text-scale"), "130");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).focus();
    await t.page.keyboard.press("Tab");
    assert.notEqual(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Dictate");

    await t.page.evaluate(() => {
      window.__tracks = [];
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => {
        const stream = dest.stream.clone();
        const track = stream.getTracks()[0];
        const stop = track.stop.bind(track);
        const row = { stopped: false, live: true };
        track.stop = () => { row.stopped = true; row.live = false; stop(); };
        window.__tracks.push(row);
        return stream;
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Capture format:", { exact: false }).waitFor();
    const format = await t.page.getByText("Capture format:", { exact: false }).innerText();
    assert.match(format, /Hz|sample rate not reported/);
    assert.match(format, /channel/);
    await t.page.evaluate(() => navigator.mediaDevices.dispatchEvent(new Event("devicechange")));
    await t.page.waitForFunction(() => window.__tracks.length >= 2 && window.__tracks[0].stopped && window.__tracks.filter((row) => row.live).length === 1);
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.waitForFunction(() => window.__tracks.every((row) => row.stopped));
    await t.context.close();

    const orb = await open({ a: [] });
    await orb.page.goto(new URL("orb.html", server.resolvedUrls.local[0]).href);
    await orb.page.waitForFunction(() => window.actions?.some((a) => a.type === "ready"));
    await orb.page.evaluate(() => window.fire("orb-view", {
      paired: true, state: "idle", busy: false, micActive: false, text: "", approval: null,
      choice: null, undo: null, pcEnabled: false, dark: true, reducedMotion: false,
    }));
    const button = orb.page.getByRole("button", { name: /Vayu,/ });
    const box = await button.boundingBox();
    assert.ok(box);
    await orb.page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await orb.page.mouse.down();
    await orb.page.mouse.move(box.x + box.width / 2 + 20, box.y + box.height / 2 + 8);
    await orb.page.keyboard.press("Escape");
    await orb.page.mouse.up();
    const collapse = orb.page.getByRole("button", { name: "Collapse", exact: true });
    if (await collapse.count()) await collapse.click();
    await button.focus();
    await button.press("ArrowLeft");
    const nudges = await orb.page.evaluate(() => (window.args || []).filter(([name]) => name === "orb_nudge"));
    assert.ok(nudges.length >= 1);
    await orb.context.close();
  },

  async "mobile targets touch reduced effects and pack size stay explicit"() {
    const t = await open({ a: [] }, { hasTouch: true });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.page.setViewportSize({ width: 390, height: 800 });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const sized = [
      ["Ask", t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask", exact: true })],
      ["Plan", t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Plan", exact: true })],
      ["Agent", t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Agent", exact: true })],
      ["Research", t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Research", exact: true })],
      ["Dictate", t.page.getByRole("button", { name: "Dictate", exact: true })],
      ["Send", t.page.getByRole("button", { name: "Send", exact: true })],
      ["Attach file", t.page.locator("label.attach")],
      ["Assistant", t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true })],
      ["Inspector", t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Inspector", exact: true })],
      ["Open command palette", t.page.getByRole("button", { name: "Open command palette", exact: true })],
      ["Refresh", t.page.getByRole("button", { name: "Refresh", exact: true })],
      ["Switch theme", t.page.getByRole("button", { name: "Switch theme", exact: true })],
    ];
    for (const [name, control] of sized) {
      const box = await control.boundingBox();
      assert.ok(box && box.width >= 44 && box.height >= 44, name);
    }
    const mode = t.page.getByRole("group", { name: "Agent mode" });
    const pressedBefore = await mode.locator("[aria-pressed='true']").innerText();
    for (const [leftName, rightName] of [["Ask", "Plan"], ["Plan", "Agent"], ["Agent", "Research"]]) {
      const left = await mode.getByRole("button", { name: leftName, exact: true }).boundingBox();
      const right = await mode.getByRole("button", { name: rightName, exact: true }).boundingBox();
      assert.ok(left && right);
      assert.ok(left.x + left.width + 1 < right.x, `${leftName}/${rightName} gap`);
      await t.page.touchscreen.tap((left.x + left.width + right.x) / 2, left.y + left.height / 2);
      assert.equal(await mode.locator("[aria-pressed='true']").innerText(), pressedBefore, `${leftName}/${rightName}`);
    }
    const dictateBox = await t.page.getByRole("button", { name: "Dictate", exact: true }).boundingBox();
    const sendBox = await t.page.getByRole("button", { name: "Send", exact: true }).boundingBox();
    assert.ok(dictateBox && sendBox);
    if (dictateBox.x + dictateBox.width + 1 < sendBox.x) {
      await t.page.touchscreen.tap((dictateBox.x + dictateBox.width + sendBox.x) / 2, dictateBox.y + dictateBox.height / 2);
      assert.equal(await t.page.getByRole("heading", { name: "Listening" }).count(), 0);
      assert.equal((t.state.streams ?? []).length, 0);
    }
    const nav = t.page.getByRole("navigation", { name: "Primary navigation" });
    const navButtons = nav.getByRole("button");
    const navCount = await navButtons.count();
    assert.ok(navCount >= 6);
    for (let i = 0; i < navCount; i++) {
      const box = await navButtons.nth(i).boundingBox();
      assert.ok(box && box.width >= 44 && box.height >= 44, `nav ${i}`);
    }
    for (let i = 0; i < navCount - 1; i++) {
      const left = await navButtons.nth(i).boundingBox();
      const right = await navButtons.nth(i + 1).boundingBox();
      assert.ok(left && right);
      if (left.x + left.width + 1 < right.x && Math.abs(left.y - right.y) < 8) {
        const current = await nav.locator("[aria-current='page']").innerText();
        await t.page.touchscreen.tap((left.x + left.width + right.x) / 2, left.y + left.height / 2);
        assert.equal(await nav.locator("[aria-current='page']").innerText(), current);
      }
    }
    const ideaButtons = t.page.locator(".ideas button");
    const ideaCount = await ideaButtons.count();
    assert.equal(ideaCount, 4);
    const draftBefore = await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue();
    for (let i = 0; i < ideaCount; i++) {
      const box = await ideaButtons.nth(i).boundingBox();
      assert.ok(box && box.width >= 44 && box.height >= 44, `idea ${i}`);
    }
    for (let i = 0; i < ideaCount - 1; i++) {
      const left = await ideaButtons.nth(i).boundingBox();
      const right = await ideaButtons.nth(i + 1).boundingBox();
      assert.ok(left && right);
      const sameRow = Math.abs(left.y - right.y) < 8 && left.x + left.width + 1 < right.x;
      const stacked = left.y + left.height + 1 < right.y && Math.abs(left.x - right.x) < 40;
      if (!sameRow && !stacked) continue;
      const x = sameRow ? (left.x + left.width + right.x) / 2 : left.x + Math.min(20, left.width / 2);
      const y = sameRow ? left.y + left.height / 2 : (left.y + left.height + right.y) / 2;
      await t.page.touchscreen.tap(x, y);
      assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), draftBefore);
      assert.equal(await nav.locator("[aria-current='page']").innerText(), "Assistant");
    }
    await t.page.getByRole("button", { name: "Dictate", exact: true }).tap();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.keyboard.press("Control+K");
    await t.page.waitForTimeout(80);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Command");

    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    const contrast = t.page.getByLabel("High contrast", { exact: true });
    const motionToggle = t.page.getByLabel("Reduced motion", { exact: true });
    const contrastBox = await contrast.boundingBox();
    const motionBox = await motionToggle.boundingBox();
    assert.ok(contrastBox && motionBox && contrastBox.width >= 44 && contrastBox.height >= 44 && motionBox.width >= 44 && motionBox.height >= 44);
    const contrastBefore = await contrast.isChecked();
    if (contrastBox.y + contrastBox.height + 1 < motionBox.y) {
      await t.page.touchscreen.tap(contrastBox.x + 8, (contrastBox.y + contrastBox.height + motionBox.y) / 2);
      assert.equal(await contrast.isChecked(), contrastBefore);
      assert.equal(await motionToggle.isChecked(), false);
    }
    await t.page.getByLabel("Reduced motion", { exact: true }).click();
    const filter = await t.page.locator("button.primary").first().evaluate((node) => getComputedStyle(node).filter);
    assert.equal(filter, "none");
    const animation = await t.page.locator(".shell").evaluate((node) => getComputedStyle(node).animationName);
    assert.ok(animation === "none" || animation === "");
    const settingsNav = t.page.getByRole("navigation", { name: "Settings sections" });
    const sectionButtons = settingsNav.getByRole("button");
    const sectionCount = await sectionButtons.count();
    for (let i = 0; i < sectionCount - 1; i++) {
      const left = await sectionButtons.nth(i).boundingBox();
      const right = await sectionButtons.nth(i + 1).boundingBox();
      assert.ok(left && right && left.height >= 44 && right.height >= 44);
      if (left.x + left.width + 1 < right.x && Math.abs(left.y - right.y) < 8) {
        const current = await settingsNav.locator("[aria-current='true']").innerText();
        await t.page.touchscreen.tap((left.x + left.width + right.x) / 2, left.y + left.height / 2);
        assert.equal(await settingsNav.locator("[aria-current='true']").innerText(), current);
      }
    }
    for (const [section, heading] of [
      ["General", "General"],
      ["Voice", "Voice"],
      ["Appearance", "Appearance"],
      ["Floating assistant", "Floating assistant"],
      ["AI", "AI provider"],
      ["Owner AI Vault", "Owner AI Vault"],
      ["Tools & devices", "Tools & paired devices"],
      ["Privacy", "Privacy center"],
      ["Accessibility", "Accessibility"],
      ["About", "About & Diagnostics"],
    ]) {
      const sectionButton = settingsNav.getByRole("button", { name: section, exact: true });
      if (!(await sectionButton.count())) continue;
      await sectionButton.click();
      await t.page.getByRole("heading", { name: heading, exact: true }).waitFor();
      const controls = t.page.locator(".settings-panel button, .settings-panel input, .settings-panel select, .settings-panel textarea");
      const count = await controls.count();
      assert.ok(count > 0, section);
      for (let i = 0; i < count; i++) {
        const control = controls.nth(i);
        if (!(await control.isVisible())) continue;
        const box = await control.boundingBox();
        const tag = await control.evaluate((node) => node.tagName);
        if (tag === "INPUT" && (await control.getAttribute("type")) === "checkbox") {
          assert.ok(box && box.width >= 44 && box.height >= 44, `${section} checkbox ${i}`);
        } else {
          assert.ok(box && box.height >= 44, `${section} ${tag} ${i}`);
        }
      }
      for (let i = 0; i < count - 1; i++) {
        const leftControl = controls.nth(i);
        const rightControl = controls.nth(i + 1);
        if (!(await leftControl.isVisible()) || !(await rightControl.isVisible())) continue;
        await leftControl.scrollIntoViewIfNeeded();
        const leftBox = await leftControl.boundingBox();
        const rightBox = await rightControl.boundingBox();
        if (!leftBox || !rightBox) continue;
        const sameRow = Math.abs(leftBox.y - rightBox.y) < 8 && leftBox.x + leftBox.width + 1 < rightBox.x;
        const stacked = leftBox.y + leftBox.height + 1 < rightBox.y && Math.abs(leftBox.x - rightBox.x) < 40;
        if (!sameRow && !stacked) continue;
        const leftType = await leftControl.getAttribute("type");
        const rightType = await rightControl.getAttribute("type");
        const before = leftType === "checkbox" ? await leftControl.isChecked() : null;
        const rightBefore = rightType === "checkbox" ? await rightControl.isChecked() : null;
        const x = sameRow ? (leftBox.x + leftBox.width + rightBox.x) / 2 : leftBox.x + Math.min(20, leftBox.width / 2);
        const y = sameRow ? leftBox.y + leftBox.height / 2 : (leftBox.y + leftBox.height + rightBox.y) / 2;
        await t.page.touchscreen.tap(x, y);
        assert.equal(await t.page.locator(".settings-panel h2").innerText(), heading, `${section} gap ${i}`);
        if (leftType === "checkbox") assert.equal(await leftControl.isChecked(), before, section);
        if (rightType === "checkbox") assert.equal(await rightControl.isChecked(), rightBefore, section);
      }
    }
    for (const destination of ["Inspector", "Activity", "Memory", "Permissions"]) {
      await nav.getByRole("button", { name: destination, exact: true }).click();
      assert.equal(await nav.getByRole("button", { name: destination, exact: true }).getAttribute("aria-current"), "page");
      const controls = t.page.locator("main button, main input, main select, main textarea");
      const count = await controls.count();
      for (let i = 0; i < count; i++) {
        const control = controls.nth(i);
        if (!(await control.isVisible())) continue;
        const box = await control.boundingBox();
        const tag = await control.evaluate((node) => node.tagName);
        if (tag === "INPUT" && (await control.getAttribute("type")) === "checkbox") {
          assert.ok(box && box.width >= 44 && box.height >= 44, `${destination} checkbox ${i}`);
        } else {
          assert.ok(box && box.height >= 44, `${destination} ${tag} ${i}`);
        }
      }
      for (let i = 0; i < count - 1; i++) {
        const leftControl = controls.nth(i);
        const rightControl = controls.nth(i + 1);
        if (!(await leftControl.isVisible()) || !(await rightControl.isVisible())) continue;
        await leftControl.scrollIntoViewIfNeeded();
        const leftBox = await leftControl.boundingBox();
        const rightBox = await rightControl.boundingBox();
        if (!leftBox || !rightBox) continue;
        const sameRow = Math.abs(leftBox.y - rightBox.y) < 8 && leftBox.x + leftBox.width + 1 < rightBox.x;
        const stacked = leftBox.y + leftBox.height + 1 < rightBox.y && Math.abs(leftBox.x - rightBox.x) < 40;
        if (!sameRow && !stacked) continue;
        const x = sameRow ? (leftBox.x + leftBox.width + rightBox.x) / 2 : leftBox.x + Math.min(20, leftBox.width / 2);
        const y = sameRow ? leftBox.y + leftBox.height / 2 : (leftBox.y + leftBox.height + rightBox.y) / 2;
        await t.page.touchscreen.tap(x, y);
        assert.equal(await nav.getByRole("button", { name: destination, exact: true }).getAttribute("aria-current"), "page", `${destination} gap ${i}`);
      }
    }
    const packHold = gate();
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", async (route) => {
      if (route.request().method() === "GET") await packHold.wait;
      await route.fulfill({ status: 200, headers: { "content-type": "application/gzip", "content-length": "12" }, body: "pack-bytes!!" });
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    let packAsk = "";
    t.page.once("dialog", (dialog) => { packAsk = dialog.message(); });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    for (let i = 0; i < 40 && !packAsk; i++) await t.page.waitForTimeout(50);
    assert.match(packAsk, /pack is about 12 bytes/);
    packHold.open();
    await t.context.close();
  },

  async "engine capture stops when the audio buffer is full"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    t.state.capabilities = { modes: [], tools: [], speech_languages: ["en"] };
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      gain.gain.value = 0.2;
      osc.connect(gain).connect(dest);
      osc.start();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Microphone frames use a bounded buffer. Timestamps are increasing.", { exact: true }).waitFor();
    await t.page.getByText("Speech failed: Audio buffer full.", { exact: true }).waitFor({ timeout: 45000 });
    assert.equal(t.state.calls.some((call) => call.includes("/voice/transcribe")), false);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed after buffer limit");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed after buffer limit");
    await t.context.close();
  },

  async "orb and assistant capture states stay aligned"() {
    const t = await open({ a: [] }, { browser: true });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: /Vayu floating orb: Idle/ }).click();
    const dialog = t.page.getByRole("dialog", { name: "Vayu floating assistant" });
    await dialog.getByText("Idle", { exact: true }).waitFor();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
      const Recognition = window.SpeechRecognition;
      Recognition.prototype.start = function () { window.__rec = this; };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.getByText("Assistant state: Listening", { exact: true }).waitFor();
    await t.page.locator('.orb-root[data-orb-state="listening"]').waitFor();
    await dialog.getByText("Listening · Mic ON", { exact: true }).waitFor();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "list notes" }], { isFinal: false })],
      });
    });
    await t.page.getByText("Assistant state: Transcribing", { exact: true }).waitFor();
    await t.page.locator('.orb-root[data-orb-state="transcribing"]').waitFor();
    await dialog.getByText("Transcribing · Mic ON", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Pause", exact: true }).click();
    await t.page.getByRole("heading", { name: "Paused" }).waitFor();
    await t.page.getByText("Assistant state: Paused", { exact: true }).waitFor();
    await t.page.locator('.orb-root[data-orb-state="paused"]').waitFor();
    await dialog.getByText("Paused", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    await t.page.evaluate(() => { window.__rec = undefined; });
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    await t.page.evaluate(() => {
      window.speechSynthesis.speak = (utterance) => {
        window.__utterance = utterance;
      };
      window.speechSynthesis.cancel = () => {};
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("list notes");
    t.state.next = () => task("orb-speak", "completed", { normalized_input: "list notes", summary: "Notes listed." });
    await t.page.locator('button[aria-label="Send"]').click();
    await t.page.getByText("Notes listed.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.getByRole("heading", { name: "Speaking" }).waitFor();
    await t.page.getByText("Assistant state: Speaking", { exact: true }).waitFor();
    await t.page.locator('.orb-root[data-orb-state="speaking"]').waitFor();
    await dialog.getByText("Speaking", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Local speech uses the pinned vosk-browser worker and does not require cross-origin isolation.", { exact: true }).waitFor();
    assert.equal(await t.page.evaluate(() => globalThis.crossOriginIsolated === true), false);

    const native = await open({ a: [task("spoken", "completed", { normalized_input: "read this", raw_input: "read this", summary: "Read this aloud." })] });
    native.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await native.signIn("a");
    const nativeSkip = native.page.getByRole("button", { name: "Skip onboarding" });
    if (await nativeSkip.isVisible()) await nativeSkip.click();
    await native.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await native.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await native.page.getByRole("heading", { name: "Listening" }).waitFor();
    await native.page.waitForFunction(() => window.views.at(-1)?.state === "listening");
    await native.page.getByRole("button", { name: "Stop", exact: true }).click();
    await native.page.getByRole("heading", { name: "Listening" }).waitFor({ state: "hidden" });
    await native.page.waitForFunction(() => window.views.at(-1)?.state !== "listening");
    await native.context.close();
    await t.context.close();
  },

  async "engine capture resamples frames and rejects a malformed sample"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    t.state.capabilities = { modes: [], tools: [], speech_languages: ["en"] };
    t.state.transcribeText = "resampled words";
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      gain.gain.value = 0.2;
      osc.connect(gain).connect(dest);
      osc.start();
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    const track = await t.page.getByText("Capture format:", { exact: false }).innerText();
    assert.match(track, /44100 Hz|48000 Hz|sample rate not reported/);
    await t.page.getByText("Recognition input: 16000 Hz, 1 channel", { exact: true }).waitFor();
    await t.page.getByText("Microphone frames use a bounded buffer. Timestamps are increasing.", { exact: true }).waitFor();
    const slow = gate();
    t.state.hold["POST /voice/transcribe"] = slow.wait;
    await t.page.getByRole("button", { name: "Finish dictation", exact: true }).click();
    await t.page.getByRole("heading", { name: "Understanding", exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call.includes("/voice/transcribe")).length, 1);
    await t.page.getByRole("button", { name: "Switch theme", exact: true }).click();
    slow.open();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.waitForFunction(() => document.querySelector("textarea")?.value === "resampled words");
    const wav = t.state.transcribeWav;
    assert.ok(wav && wav.length > 44);
    assert.equal(wav.subarray(0, 4).toString(), "RIFF");
    assert.equal(wav.readUInt16LE(22), 1);
    assert.equal(wav.readUInt32LE(24), 16000);
    assert.ok(wav.length <= 44 + 240 * 2048 * 2);
    assert.match(track, /2 channel|1 channel/);
    await t.context.close();

    const bad = await open({ a: [] });
    bad.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    bad.state.capabilities = { modes: [], tools: [], speech_languages: ["en"] };
    await bad.signIn("a");
    const badSkip = bad.page.getByRole("button", { name: "Skip onboarding" });
    if (await badSkip.isVisible()) await badSkip.click();
    await bad.page.evaluate(async () => {
      const audio = new AudioContext();
      const code = "class NanOut extends AudioWorkletProcessor { process(_inputs, outputs) { const out = outputs[0] && outputs[0][0]; if (out) out.fill(NaN); return true; } } registerProcessor('nan-out', NanOut);";
      const url = URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
      await audio.audioWorklet.addModule(url);
      const dest = audio.createMediaStreamDestination();
      const node = new AudioWorkletNode(audio, "nan-out", { channelCount: 1 });
      node.connect(dest);
      navigator.mediaDevices.getUserMedia = async () => dest.stream.clone();
    });
    await bad.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await bad.page.getByText("Speech failed: Malformed audio sample.", { exact: true }).waitFor({ timeout: 8000 });
    assert.equal(bad.state.calls.some((call) => call.includes("/voice/transcribe")), false);
    await bad.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed after malformed sample");
    assert.equal(await bad.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed after malformed sample");
    await bad.context.close();
  },

  async "speech pack download verifies the official archive and rejects a bad digest"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Pinned speech pack: vosk-model-small-en-us-0.15 · Apache-2.0 · vosk-browser 0.0.8", { exact: true }).waitFor();
    await t.page.getByText("No verified English speech pack is installed.", { exact: true }).waitFor();
    const seen = [];
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", async (route) => {
      seen.push(route.request().headers().range || "");
      await route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: "not-the-model" });
    });
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("English speech pack was rejected.", { exact: true }).waitFor();
    assert.equal(seen.length, 1);
    assert.equal(await t.page.getByText("Verified English speech pack is ready.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "local speech reuses the verified model and sends bounded worker frames"() {
    const zipPath = "C:/tmp/vayu-speech/model.zip";
    const zip = await readFile(zipPath);
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const requested = [];
    const ranges = [];
    await t.page.route("https://alphacephei.com/vosk/models/**", async (route) => {
      requested.push(route.request().url());
      ranges.push(route.request().headers().range || "");
      const range = route.request().headers().range;
      if (range) {
        const start = Number((range.match(/bytes=(\d+)-/) || [])[1] || 0);
        await route.fulfill({
          status: 206,
          headers: {
            "content-type": "application/zip",
            "content-range": `bytes ${start}-${zip.length - 1}/${zip.length}`,
            "accept-ranges": "bytes",
          },
          body: zip.subarray(start),
        });
        return;
      }
      await route.fulfill({ status: 200, headers: { "content-type": "application/zip", "accept-ranges": "bytes" }, body: zip });
    });
    await t.page.evaluate(async (bytes) => {
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open("vayu-speech", 1);
        request.onupgradeneeded = () => request.result.createObjectStore("packs");
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const partial = new Uint8Array(bytes).buffer;
      await new Promise((resolve, reject) => {
        const tx = db.transaction("packs", "readwrite");
        tx.objectStore("packs").put({ bytes: partial, received: partial.byteLength, total: null }, "partial");
        tx.oncomplete = () => resolve();
        tx.onerror = () => reject(tx.error);
      });
      db.close();
    }, Array.from(zip.subarray(0, 1024)));
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    assert.deepEqual(requested, ["https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"]);
    assert.deepEqual(ranges, ["bytes=1024-"]);
    await t.page.evaluate(() => {
      window.__chunks = [];
      window.__wasm = [];
      const Original = window.Worker;
      window.Worker = class extends Original {
        constructor(...args) {
          super(...args);
          const post = this.postMessage.bind(this);
          this.postMessage = (message, transfer) => {
            if (message && message.action === "audioChunk") window.__chunks.push(message.data.length);
            return post(message, transfer);
          };
        }
      };
      const fetched = window.fetch.bind(window);
      window.fetch = (...args) => {
        window.__wasm.push(String(args[0]));
        return fetched(...args);
      };
    });
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.abort());
    await t.page.route("https://alphacephei.com/**", (route) => route.abort());
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor({ timeout: 60000 });
    await t.page.waitForFunction(() => window.__chunks.length >= 2, null, { timeout: 20000 });
    const firstLoads = await t.page.evaluate(async () => (await import("/src/speechPack.ts")).speechModelLoads());
    assert.equal(firstLoads, 1);
    assert.ok((await t.page.evaluate(() => window.__chunks)).every((size) => size === 2048));
    assert.equal((await t.page.evaluate(() => window.__wasm)).some((url) => /wasm|cdn|unpkg|jsdelivr/i.test(url)), false);
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor({ timeout: 60000 });
    const secondLoads = await t.page.evaluate(async () => (await import("/src/speechPack.ts")).speechModelLoads());
    assert.equal(secondLoads, 1);
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.context.close();
  },

  async "failed speech pack update keeps the previous verified pack"() {
    const zip = await readFile("C:/tmp/vayu-speech/model.zip");
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", (route) =>
      route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: zip }),
    );
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    await t.page.getByText("Compatibility: vosk-browser 0.0.8 with vosk-model-small-en-us-0.15.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Restore previous English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    await t.page.unroute("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip");
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", (route) =>
      route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: "replacement" }),
    );
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("English speech pack was rejected.", { exact: true }).waitFor();
    const stillReady = await t.page.evaluate(async () => (await import("/src/speechPack.ts")).hasVerifiedPack());
    assert.equal(stillReady, true);
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.abort());
    await t.page.route("https://alphacephei.com/**", (route) => route.abort());
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor({ timeout: 60000 });
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    const traversal = await t.page.evaluate(async () => {
      const packs = await import("/src/speechPack.ts");
      const name = new TextEncoder().encode("../escape");
      const bytes = new Uint8Array(22 + 46 + name.length);
      const view = new DataView(bytes.buffer);
      view.setUint32(0, 0x02014b50, true);
      view.setUint16(28, name.length, true);
      bytes.set(name, 46);
      view.setUint32(bytes.length - 22, 0x06054b50, true);
      view.setUint16(bytes.length - 12, 1, true);
      view.setUint32(bytes.length - 6, 0, true);
      try {
        await packs.inspectSpeechArchive(bytes.buffer);
        return "accepted";
      } catch (error) {
        return String(error && error.message || error);
      }
    });
    assert.equal(traversal, "Speech pack path rejected");
    await t.context.close();
  },

  async "core desktop actions stay keyboard operable"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.keyboard.press("Control+K");
    await t.page.waitForTimeout(80);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Command");
    const plan = t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Plan", exact: true });
    await plan.focus();
    await t.page.keyboard.press("Enter");
    assert.equal(await plan.getAttribute("aria-pressed"), "true");
    const dictate = t.page.getByRole("button", { name: "Dictate", exact: true });
    await dictate.focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Listening" }).waitFor();
    const finish = t.page.getByRole("button", { name: "Finish dictation", exact: true });
    await finish.focus();
    await t.page.keyboard.press("Enter");
    await dictate.waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keyboard send");
    t.state.next = () => task("keyboard-core", "completed", { normalized_input: "keyboard send", summary: "Keyboard send finished." });
    const send = t.page.getByRole("button", { name: "Send", exact: true });
    await send.focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByText("Keyboard send finished.", { exact: true }).waitFor();
    const hold = gate();
    t.state.hold["/commands/stream"] = hold.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keyboard cancel");
    await t.page.getByRole("button", { name: "Send", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    const cancel = t.page.getByRole("button", { name: "Cancel", exact: true });
    await cancel.waitFor();
    await cancel.focus();
    await t.page.keyboard.press("Enter");
    hold.open();
    await t.page.getByRole("button", { name: "Send", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "keyboard cancel");
    const nav = t.page.getByRole("navigation", { name: "Primary navigation" });
    for (const name of ["Inspector", "Activity", "Memory", "Permissions", "Settings", "Assistant"]) {
      const button = nav.getByRole("button", { name, exact: true });
      for (let i = 0; i < 100 && await button.isDisabled(); i++) await t.page.waitForTimeout(50);
      await button.focus();
      await t.page.keyboard.press("Enter");
      for (let i = 0; i < 100 && await button.getAttribute("aria-current") !== "page"; i++) await t.page.waitForTimeout(50);
      assert.equal(await button.getAttribute("aria-current"), "page", name);
    }
    const refresh = t.page.getByRole("button", { name: "Refresh", exact: true });
    for (let i = 0; i < 100 && await refresh.isDisabled(); i++) await t.page.waitForTimeout(50);
    await refresh.focus();
    await t.page.keyboard.press("Enter");
    for (let i = 0; i < 100 && await refresh.isDisabled(); i++) await t.page.waitForTimeout(50);
    const themeBefore = await t.page.locator(".shell").getAttribute("data-dark");
    await t.page.getByRole("button", { name: "Switch theme", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    assert.notEqual(await t.page.locator(".shell").getAttribute("data-dark"), themeBefore);
    await nav.getByRole("button", { name: "Settings", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    const voice = t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true });
    await voice.focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "Voice", exact: true }).waitFor();
    const mute = t.page.getByLabel("Mute voice", { exact: true });
    const muted = await mute.isChecked();
    await mute.focus();
    await t.page.keyboard.press("Space");
    assert.equal(await mute.isChecked(), !muted);
    await t.page.getByRole("button", { name: "Back to settings", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByRole("heading", { name: "General", exact: true }).waitFor();
    await t.page.keyboard.press("Control+Shift+P");
    const dialog = t.page.getByRole("dialog", { name: "Command palette" });
    await dialog.waitFor();
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    await nav.getByRole("button", { name: "Assistant", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    const modes = t.page.getByRole("group", { name: "Agent mode" });
    for (const name of ["Ask", "Agent", "Research", "Plan"]) {
      const button = modes.getByRole("button", { name, exact: true });
      await button.focus();
      await t.page.keyboard.press("Enter");
      for (let i = 0; i < 100 && await button.getAttribute("aria-pressed") !== "true"; i++) await t.page.waitForTimeout(50);
      assert.equal(await button.getAttribute("aria-pressed"), "true", name);
    }
    const command = t.page.getByRole("textbox", { name: "Command", exact: true });
    await command.focus();
    await command.fill("line one");
    await t.page.keyboard.press("Shift+Enter");
    await t.page.keyboard.type("line two");
    assert.equal(await command.inputValue(), "line one\nline two");
    await command.fill("");
    const note = t.page.getByRole("button", { name: "Take a note", exact: true });
    if (await note.isEnabled()) {
      await note.focus();
      await t.page.keyboard.press("Enter");
      assert.equal(await command.inputValue(), "Write note ");
      await command.fill("");
    }
    const attach = t.page.getByLabel("Attach file", { exact: true });
    await attach.focus();
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Attach file");
    const invokedBefore = await t.page.evaluate(() => window.invoked.length);
    await t.page.keyboard.press("Control+Shift+V");
    await t.page.waitForFunction((before) => window.invoked.length > before, invokedBefore);
    await nav.getByRole("button", { name: "Settings", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    const search = t.page.getByLabel("Search settings", { exact: true });
    await search.focus();
    await t.page.keyboard.type("theme");
    assert.equal(await search.inputValue(), "theme");
    const assistant = nav.getByRole("button", { name: "Assistant", exact: true });
    for (let i = 0; i < 100 && await assistant.isDisabled(); i++) await t.page.waitForTimeout(50);
    await assistant.focus();
    await t.page.keyboard.press("Enter");
    for (let i = 0; i < 100 && await assistant.getAttribute("aria-current") !== "page"; i++) await t.page.waitForTimeout(50);
    await command.waitFor();
    const history = t.page.getByLabel("Search history", { exact: true });
    await history.focus();
    await t.page.keyboard.type("keyboard");
    assert.equal(await history.inputValue(), "keyboard");
    await t.page.getByRole("button", { name: "New topic", exact: true }).focus();
    await t.page.keyboard.press("Enter");
    await t.page.getByText("Started a fresh topic context.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance system theme follows the OS without losing the draft"() {
    const t = await open({ a: [task("kept-theme", "completed", { normalized_input: "kept theme", summary: "Theme task stayed." })] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("system");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("draft stays with theme");
    await t.page.emulateMedia({ colorScheme: "dark" });
    await t.page.waitForFunction(() => document.querySelector(".shell")?.getAttribute("data-dark") === "true");
    await t.page.emulateMedia({ colorScheme: "light" });
    await t.page.waitForFunction(() => document.querySelector(".shell")?.getAttribute("data-dark") === "false");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "draft stays with theme");
    await t.page.getByText("Theme task stayed.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance largest text keeps composer confirmation and settings usable"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("130");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Send", exact: true }).waitFor();
    t.state.next = () => task("large-confirm", "awaiting_confirmation", {
      mode: "agent",
      normalized_input: "open notes",
      summary: "Open Notes needs a look.",
      approval_id: "apr_large-confirm",
      approval_digest: "d",
      approval_expires_at: new Date(Date.now() + 5 * 60000).toISOString(),
      steps: [{
        step_id: "s1",
        status: "pending",
        proposal: { action_type: "open_app", summary: "Open Notes", target_app: "Notes" },
        decision: { verdict: "require_confirmation", risk_level: "medium", reason: "Needs a look.", rule_id: "r1" },
      }],
    });
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Agent", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("open notes");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    const overflow = async () => t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert.ok(await overflow() <= 1, `composer overflow ${await overflow()}`);
    for (const name of ["Dictate", "Approve plan"]) {
      const box = await t.page.getByRole("button", { name, exact: true }).boundingBox();
      assert.ok(box && box.width >= 24 && box.height >= 24, name);
    }
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Search settings", { exact: true }).waitFor();
    assert.ok(await overflow() <= 1, `settings overflow ${await overflow()}`);
    await t.context.close();
  },

  async "acceptance microphone denial explains and leaves typing available"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      window.__micCalls = 0;
      navigator.mediaDevices.getUserMedia = async () => {
        window.__micCalls += 1;
        throw new DOMException("denied", "NotAllowedError");
      };
    });
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Microphone access denied. Check browser permissions." }).waitFor();
    assert.equal(await t.page.getByRole("heading", { name: "Listening" }).count(), 0);
    assert.equal(await t.page.evaluate(() => window.__micCalls), 1);
    assert.equal(t.state.calls.filter((call) => call.includes("/voice/transcribe")).length, 0);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("type after denial");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "type after denial");
    await t.context.close();
  },

  async "acceptance partial recognition replaces text and keeps word order"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({ results: [Object.assign([{ transcript: "list cal" }], { isFinal: false })] });
    });
    await t.page.getByText("Partial recognition. Review the recognized text before sending.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list cal");
    await t.page.evaluate(() => {
      window.__rec.onresult({ results: [Object.assign([{ transcript: "list calendar" }], { isFinal: false })] });
    });
    await t.page.waitForFunction(() => document.querySelector('[aria-label="Command"]')?.value === "list calendar");
    assert.equal(await t.page.getByText("list cal list calendar", { exact: true }).count(), 0);
    await t.page.evaluate(() => {
      window.__rec.onresult({ results: [Object.assign([{ transcript: "list calendar notes", confidence: 0.8 }], { isFinal: true })] });
    });
    await t.page.getByText("Final recognition. Review the recognized text before sending. Recognizer confidence 0.80.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list calendar notes");
    await t.context.close();
  },

  async "acceptance edited recognition sends only the corrected text"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({ results: [Object.assign([{ transcript: "call Rohan", confidence: 0.5 }], { isFinal: true })] });
    });
    const finish = t.page.getByRole("button", { name: "Finish dictation", exact: true });
    if (await finish.isVisible()) await finish.click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("call Rowan");
    t.state.next = () => task("edited-name", "completed", { normalized_input: "call Rowan", summary: "Called Rowan." });
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Called Rowan.", { exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).text, "call Rowan");
    assert.equal(JSON.stringify(t.state.streams.at(-1)).includes("Rohan"), false);
    await t.context.close();
  },

  async "acceptance speech failure keeps the answer text"() {
    const t = await open({ a: [task("spoken-fail", "completed", { normalized_input: "read this", summary: "Answer stays readable." })] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.waitForFunction(() => speechSynthesis.getVoices().some((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")));
    await t.page.evaluate(() => {
      window.speechSynthesis.speak = (utterance) => {
        window.setTimeout(() => utterance.onerror?.({ error: "synthesis-failed" }), 0);
      };
    });
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Playback interrupted. Text remains available." }).waitFor();
    await t.page.locator("article.task-card .answer-body").getByText("Answer stays readable.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance playback rate changes and the saved rate persists"() {
    const t = await open({ a: [task("rate-task", "completed", { normalized_input: "read this", summary: "Rate sentence." })] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.waitForFunction(() => speechSynthesis.getVoices().some((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")));
    await t.page.evaluate(() => {
      window.__spoken = [];
      window.speechSynthesis.speak = (utterance) => {
        window.__spoken.push(utterance.rate);
      };
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Playback speed", { exact: true }).fill("0.75");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.waitForFunction(() => window.__spoken.at(-1) === 0.75);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Playback speed", { exact: true }).fill("1.25");
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    assert.equal(await t.page.getByLabel("Playback speed", { exact: true }).inputValue(), "1.25");
    await t.context.close();
  },

  async "acceptance failed read-only task shows the reason and retries once"() {
    const t = await open({
      a: [task("ask-fail-reason", "failed", { mode: "ask", normalized_input: "what time is it", summary: "The engine returned a typed failure." })],
    });
    await t.signIn("a");
    await t.page.getByText("The engine returned a typed failure.", { exact: true }).waitFor();
    await t.page.getByText("failed", { exact: true }).waitFor();
    t.state.next = () => task("ask-fail-retry", "completed", { mode: "ask", normalized_input: "what time is it", summary: "Retry finished once." });
    await t.page.getByRole("button", { name: "Retry", exact: true }).click();
    await t.page.getByText("Retry finished once.", { exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    await t.context.close();
  },

  async "acceptance offline reminder does not claim it was scheduled"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Agent", exact: true }).click();
    await t.context.setOffline(true);
    await t.page.getByText("Offline", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("remind me in 10 minutes to stretch");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Engine unreachable. Check the connection and refresh history." }).waitFor();
    assert.equal(await t.page.getByText("Saved by the engine. This window does not keep a cloud timer if the engine stops.", { exact: true }).count(), 0);
    assert.equal(t.state.calls.filter((call) => call === "POST /reminders").length, 0);
    await t.context.close();
  },

  async "acceptance owner secret stays out of client storage"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const secret = "sk-acceptance-secret-7788";
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Owner AI Vault", exact: true }).click();
    await t.page.getByLabel("Credential label", { exact: true }).fill("Acceptance key");
    await t.page.getByLabel("API secret value", { exact: true }).fill(secret);
    await t.page.getByRole("button", { name: "Save credential", exact: true }).click();
    await t.page.getByText("Acceptance key", { exact: false }).waitFor();
    const stored = await t.page.evaluate(() => JSON.stringify({ local: { ...localStorage }, session: { ...sessionStorage } }));
    assert.equal(stored.includes(secret), false);
    assert.equal((await t.page.locator("body").innerText()).includes(secret), false);
    await t.context.close();
  },

  async "acceptance fresh home explains optional prerequisites"() {
    const t = await open({ a: [] });
    t.state.permissions = [];
    t.state.capabilities = { modes: [], tools: [], speech_languages: [] };
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("region", { name: "Assistant home" }).getByText("No recent tasks.", { exact: true }).waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    await t.page.getByText("Take a note is unavailable.", { exact: false }).waitFor();
    await t.page.getByText("No tools are listed.", { exact: false }).waitFor();
    t.state.next = () => task("home-ask", "completed", { mode: "ask", normalized_input: "what time is it", summary: "Home text workflow finished." });
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("what time is it");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Home text workflow finished.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance pinned task stays first after another task updates"() {
    const t = await open({
      a: [
        task("pin-done", "completed", { normalized_input: "pinned note", summary: "Pinned summary" }),
        task("pin-run", "executing", { normalized_input: "running note", summary: "Still running" }),
      ],
    });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.locator("article.task-card").filter({ hasText: "pinned note" }).getByRole("button", { name: "Pin task", exact: true }).click();
    await t.page.locator("article.task-card").filter({ hasText: "pinned note" }).getByRole("button", { name: "Unpin task", exact: true }).waitFor();
    t.state.tasks.a = [
      task("pin-done", "completed", { normalized_input: "pinned note", summary: "Pinned summary" }),
      task("pin-run", "completed", { normalized_input: "running note", summary: "Running note finished." }),
    ];
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByText("Running note finished.", { exact: true }).waitFor();
    const order = await t.page.locator("article.task-card h3").allInnerTexts();
    assert.equal(order[0], "pinned note");
    assert.equal(await t.page.locator("article.task-card").filter({ hasText: "running note" }).getByText("Running job", { exact: true }).count(), 0);
    const stored = await t.page.evaluate(() => localStorage.getItem("vayu.settings.v1") || "");
    assert.match(stored, /pin-done/);
    await t.context.close();
  },

  async "acceptance private home hides sensitive history and keeps it"() {
    const t = await open({
      a: [task("private-home", "completed", { normalized_input: "private home note", summary: "Private home summary" })],
    });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("region", { name: "Assistant home" }).getByText("private home note", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Hide private previews", exact: true }).click();
    assert.equal(await t.page.getByRole("region", { name: "Assistant home" }).getByText("private home note", { exact: true }).count(), 0);
    assert.equal(await t.page.getByText("Private home summary", { exact: true }).count(), 0);
    await t.page.getByRole("button", { name: "Show private previews", exact: true }).click();
    await t.page.getByRole("region", { name: "Assistant home" }).getByText("private home note", { exact: true }).waitFor();
    await t.page.getByText("Private home summary", { exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance palette shows the disconnected PC action as unavailable"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const dialog = t.page.getByRole("dialog", { name: "Command palette" });
    await dialog.getByRole("searchbox").fill("Open an app");
    const option = dialog.getByRole("option", { name: /Open an app on your PC/ });
    await option.waitFor();
    assert.equal(await option.isDisabled(), true);
    await t.page.getByText("PC control isn’t available.", { exact: false }).waitFor();
    await t.page.keyboard.press("Enter");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "");
    assert.equal(await t.page.evaluate(() => (window.invoked || []).includes("pc_run")), false);
    await t.page.keyboard.press("Escape");
    await t.context.close();
  },

  async "acceptance palette escape keeps the highlighted command unexecuted"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const before = await t.page.getByLabel("Composer mode", { exact: true }).innerText();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const dialog = t.page.getByRole("dialog", { name: "Command palette" });
    await dialog.getByRole("searchbox").fill("Switch to Ask");
    await dialog.getByRole("option", { name: /Switch to Ask mode/ }).waitFor();
    await t.page.keyboard.press("ArrowDown");
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), before);
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Open command palette");
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    await dialog.getByRole("searchbox").fill("Go to Settings");
    await t.page.waitForFunction(() => [...document.querySelectorAll('[role="option"]')].some((node) => (node.textContent || "").includes("Go to Settings")));
    await t.page.keyboard.press("Enter");
    await dialog.waitFor({ state: "hidden" });
    await t.page.getByRole("heading", { name: "General", exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance long answer stays readable at standard and narrow widths"() {
    const summary = [
      "# Long notes",
      "",
      "See https://docs.python.org/3/",
      "",
      "| Name | Value |",
      "| --- | --- |",
      "| alpha | 1 |",
      "",
      "```",
      "  if (ready) {",
      "    return a < b && c;",
      "  }",
      "```",
    ].join("\n");
    const t = await open({ a: [task("long-answer", "completed", { normalized_input: "long answer", summary, mode: "ask" })] });
    await t.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const card = t.page.locator("article.task-card").filter({ hasText: "long answer" });
    for (const width of [1280, 390]) {
      await t.page.setViewportSize({ width, height: 800 });
      await card.getByRole("heading", { name: "Long notes", exact: true }).waitFor();
      await card.getByRole("table", { name: "Answer table", exact: true }).getByText("alpha", { exact: true }).waitFor();
      await card.getByRole("link", { name: "https://docs.python.org/3/", exact: true }).waitFor();
      const overflow = await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      assert.ok(overflow <= 1, `${width} overflow ${overflow}`);
    }
    await card.getByRole("button", { name: "Copy code", exact: true }).click();
    const copiedCode = await t.page.evaluate(() => navigator.clipboard.readText());
    assert.equal(copiedCode.replace(/\r\n/g, "\n"), "  if (ready) {\n    return a < b && c;\n  }");
    assert.equal(copiedCode.includes("Copy code"), false);
    await t.context.close();
  },

  async "acceptance cleared speech storage offers the pack download again"() {
    const zip = await readFile("C:/tmp/vayu-speech/model.zip");
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", (route) =>
      route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: zip }),
    );
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    await t.page.evaluate(async () => {
      await new Promise((resolve, reject) => {
        const request = indexedDB.deleteDatabase("vayu-speech");
        request.onsuccess = () => resolve();
        request.onerror = () => reject(request.error);
        request.onblocked = () => resolve();
      });
    });
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("No verified English speech pack is installed.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).waitFor();
    await t.context.close();
  },

  async "acceptance previous settings keep theme and default mode"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    await t.page.evaluate(() => {
      localStorage.setItem("vayu.settings.v1", JSON.stringify({ theme: "dark", defaultMode: "plan", textScale: 130, legacyFlag: true }));
    });
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    assert.equal(await t.page.getByLabel("Default mode", { exact: true }).inputValue(), "plan");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "dark");
    assert.equal(await t.page.getByLabel("Text scale", { exact: true }).inputValue(), "130");
    await t.context.close();
  },

  async "acceptance voice reset leaves theme and notifications unchanged"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Theme mode", { exact: true }).selectOption("dark");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    await t.page.getByLabel("Notify me about task updates", { exact: true }).uncheck();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByLabel("Playback speed", { exact: true }).fill("1.25");
    await t.page.getByRole("button", { name: "Reset voice settings", exact: true }).click();
    await t.page.getByText("Voice preferences reset.", { exact: true }).waitFor();
    assert.equal(await t.page.getByLabel("Playback speed", { exact: true }).inputValue(), "1");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    assert.equal(await t.page.getByLabel("Theme mode", { exact: true }).inputValue(), "dark");
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Privacy", exact: true }).click();
    assert.equal(await t.page.getByLabel("Notify me about task updates", { exact: true }).isChecked(), false);
    await t.context.close();
  },

  async "acceptance Arabic answer keeps the literal URL when copied"() {
    const t = await open({
      a: [task("rtl-url", "completed", { normalized_input: "show url", summary: "المصدر https://docs.python.org/3/ والرقم 42", mode: "ask" })],
    });
    await t.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language", { exact: true }).selectOption("ar-XA");
    await t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "المساعد", exact: true }).click();
    const card = t.page.locator("article.task-card").filter({ hasText: "show url" });
    await card.getByRole("link", { name: "https://docs.python.org/3/", exact: true }).waitFor();
    assert.equal(await t.page.evaluate(() => document.documentElement.dir), "rtl");
    await card.getByRole("button", { name: "نسخ الملخص", exact: true }).click();
    const copied = await t.page.evaluate(() => navigator.clipboard.readText());
    assert.match(copied, /https:\/\/docs\.python\.org\/3\//);
    assert.match(copied, /42/);
    await t.context.close();
  },

  async "acceptance pseudo locale keeps core actions usable"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language", { exact: true }).selectOption("en-XA");
    const nav = t.page.getByRole("navigation", { name: "[Prîmàrý nàvîgàtîön]" });
    await nav.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await t.page.getByRole("textbox", { name: "[Cömmànd]", exact: true }).fill("pseudo locale command");
    await t.page.getByRole("button", { name: "[Sènd còmmànd]", exact: true }).waitFor();
    await nav.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await t.page.getByRole("button", { name: "[Bàck tö Àssîstànt]", exact: true }).click();
    await t.page.getByRole("textbox", { name: "[Cömmànd]", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "[Cömmànd]", exact: true }).inputValue(), "pseudo locale command");
    const overflow = await t.page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert.ok(overflow <= 1, `pseudo overflow ${overflow}`);
    await t.context.close();
  },

  async "followup failed task details open before a single safe retry"() {
    const t = await open({
      a: [task("detail-fail", "failed", {
        mode: "ask",
        normalized_input: "what time is it",
        summary: "The engine returned a typed failure.",
        steps: [{
          step_id: "s1",
          status: "failed",
          proposal: { action_type: "answer", summary: "Answer the time" },
          decision: { verdict: "allow", risk_level: "low", reason: "The provider timed out.", rule_id: "r-timeout" },
          result_summary: "No answer was returned.",
        }],
      })],
    });
    await t.signIn("a");
    const card = t.page.locator("article.task-card").filter({ hasText: "what time is it" });
    await card.locator("[data-canonical-id='detail-fail']").waitFor();
    await card.getByRole("button", { name: "Steps (1)", exact: true }).click();
    await card.getByText("Reason: The provider timed out.", { exact: true }).waitFor();
    await card.getByText("No answer was returned.", { exact: true }).waitFor();
    t.state.next = () => task("detail-retry", "completed", { mode: "ask", normalized_input: "what time is it", summary: "Retry after details." });
    await card.getByRole("button", { name: "Retry", exact: true }).click();
    await t.page.getByText("Retry after details.", { exact: true }).waitFor();
    assert.equal(t.state.calls.filter((call) => call === "POST /commands/stream").length, 1);
    await t.context.close();
  },

  async "followup palette keyboard result opens and focus returns"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Open command palette", exact: true }).click();
    const dialog = t.page.getByRole("dialog", { name: "Command palette" });
    await dialog.getByRole("searchbox").fill("Go to");
    await t.page.waitForFunction(() => document.querySelectorAll('[role="option"]').length >= 2);
    await t.page.keyboard.press("ArrowDown");
    const chosen = await t.page.locator('[role="option"][aria-selected="true"]').innerText();
    assert.match(chosen, /Go to /);
    await t.page.keyboard.press("Enter");
    await dialog.waitFor({ state: "hidden" });
    const current = await t.page.getByRole("navigation", { name: "Primary navigation" }).locator("[aria-current='page']").innerText();
    assert.match(chosen, new RegExp(`Go to ${current.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`));
    assert.equal(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label")), "Open command palette");
    await t.context.close();
  },

  async "followup speech language switch uses the selection and explains a missing model"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByLabel("Speech language", { exact: true }).selectOption("en-IN");
    await t.page.getByText("Speech language selected: English (India)", { exact: false }).waitFor();
    await t.page.getByText("Recognition language: en-IN", { exact: false }).waitFor();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    assert.equal(await t.page.evaluate(() => window.__rec.lang), "en-IN");
    await t.page.evaluate(() => {
      window.__rec.onresult({ results: [Object.assign([{ transcript: "list notes", confidence: 0.7 }], { isFinal: true })] });
    });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "list notes");
    await t.page.evaluate(() => { window.__rec = null; });
    t.state.capabilities = { modes: [], tools: [], speech_languages: ["en"] };
    await t.page.getByRole("button", { name: "Refresh", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Engine speech packs: en", { exact: true }).waitFor();
    await t.page.getByLabel("Voice language setting", { exact: true }).selectOption("te-IN");
    await t.page.getByText("The speech model for this language is not installed. Type a command.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "followup cancelled speech does not continue the old fragments"() {
    const t = await open({ a: [task("stale-speech", "completed", { normalized_input: "read this", summary: "First sentence. Second sentence." })] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.waitForFunction(() => speechSynthesis.getVoices().some((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")));
    await t.page.evaluate(() => {
      window.__spoken = [];
      window.__utterances = [];
      window.speechSynthesis.speak = (utterance) => {
        window.__spoken.push(utterance.text);
        window.__utterances.push(utterance);
      };
    });
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await t.page.waitForFunction(() => window.__spoken.includes("First sentence."));
    const older = await t.page.evaluateHandle(() => window.__utterances.at(-1));
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("button", { name: "Read aloud", exact: true }).click();
    await older.evaluate((utterance) => utterance.onend?.());
    await t.page.waitForTimeout(100);
    assert.equal(await t.page.evaluate(() => window.__spoken.filter((text) => text === "Second sentence.").length), 0);
    await t.context.close();
  },

  async "followup reminder date keeps the stored time and visible timezone"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Agent", exact: true }).click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("remind me in 10 minutes to stretch");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const scheduled = t.page.locator("section.reminders-card").filter({ hasText: "Scheduled reminders" });
    await scheduled.getByText("stretch", { exact: true }).waitFor();
    const created = t.state.reminders.at(-1);
    const shown = await scheduled.locator("time").getAttribute("datetime");
    assert.equal(shown, created.due_at_utc);
    const visible = await scheduled.getByText("stretch", { exact: true }).locator("xpath=ancestor::div[contains(@class,'setting-row')]").innerText();
    assert.match(visible, new RegExp(created.timezone.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
    const nextLocal = new Date(Date.now() + 2 * 3600000);
    const localValue = `${nextLocal.getFullYear()}-${String(nextLocal.getMonth() + 1).padStart(2, "0")}-${String(nextLocal.getDate()).padStart(2, "0")}T${String(nextLocal.getHours()).padStart(2, "0")}:${String(nextLocal.getMinutes()).padStart(2, "0")}`;
    await scheduled.getByLabel("New reminder time stretch", { exact: true }).fill(localValue);
    await scheduled.getByRole("button", { name: "Save reminder time", exact: true }).click();
    for (let i = 0; i < 40 && !t.state.sent.some((row) => row[0] === "reminder-patch"); i++) await t.page.waitForTimeout(50);
    const patched = t.state.sent.find((row) => row[0] === "reminder-patch")[2];
    const stored = new Date(patched.due_at);
    assert.equal(stored.getFullYear(), nextLocal.getFullYear());
    assert.equal(stored.getMonth(), nextLocal.getMonth());
    assert.equal(stored.getDate(), nextLocal.getDate());
    assert.equal(stored.getHours(), nextLocal.getHours());
    assert.equal(stored.getMinutes(), nextLocal.getMinutes());
    await t.page.waitForFunction((iso) => document.querySelector("section.reminders-card time")?.getAttribute("datetime") === iso, patched.due_at);
    const shownAfter = await scheduled.locator("time").innerText();
    const expected = await t.page.evaluate((iso) => new Date(iso).toLocaleString("en", { timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone }), patched.due_at);
    assert.match(shownAfter, new RegExp(expected.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
    await t.context.close();
  },

  async "followup unavailable capability stays labeled with its prerequisite"() {
    const t = await open({ a: [] });
    t.state.capabilities = {
      modes: [],
      tools: [{ id: "notes", label: "Notes", status: "unavailable", reason: "Notes are not configured." }],
      speech_languages: ["en"],
    };
    await t.signIn("a");
    await t.page.getByText("Take a note is unavailable. Notes are not configured.", { exact: false }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Take a note", exact: true }).isDisabled(), true);
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("Engine speech packs: en", { exact: true }).waitFor();
    await t.context.close();
  },

  async "followup final recognition stays intact when the next partial arrives"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.evaluate(() => {
      window.__rec.onresult({ results: [Object.assign([{ transcript: "list calendar", confidence: 0.9 }], { isFinal: true })] });
    });
    await t.page.getByText("Final recognition.", { exact: false }).waitFor();
    await t.page.evaluate(() => {
      window.__rec.onresult({
        results: [
          Object.assign([{ transcript: "list calendar", confidence: 0.9 }], { isFinal: true }),
          Object.assign([{ transcript: "notes" }], { isFinal: false }),
        ],
      });
    });
    await t.page.waitForTimeout(100);
    const value = await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue();
    assert.match(value, /^list calendar/);
    assert.equal(value.includes("list calendar list calendar"), false);
    await t.context.close();
  },

  async "followup late recognition callback is ignored after stop"() {
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    const late = await t.page.evaluateHandle(() => window.__rec.onresult);
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.waitForFunction(() => window.__rec);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("newer draft");
    await t.page.evaluate((handler) => {
      handler?.({ results: [Object.assign([{ transcript: "stale overwrite" }], { isFinal: true })] });
    }, late);
    await t.page.waitForTimeout(100);
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "newer draft");
    await t.context.close();
  },

  async "followup locale number keeps the canonical elapsed value"() {
    const t = await open({
      a: [task("elapsed-locale", "completed", { normalized_input: "show elapsed", summary: "Elapsed stayed canonical.", elapsed_ms: 1234.5 })],
    });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("Elapsed 1,234.5 ms", { exact: true }).waitFor();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language", { exact: true }).selectOption("ar-XA");
    await t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "المساعد", exact: true }).click();
    const card = t.page.locator("article.task-card").filter({ hasText: "show elapsed" });
    const text = await card.innerText();
    assert.match(text, /[0-9٠-٩]/);
    assert.equal(await card.locator("bdi").filter({ hasText: /1,?234|١٬٢٣٤|1234/ }).count() > 0, true);
    await t.context.close();
  },

  async "followup changed speech weight fails before the pack is treated as ready"() {
    const zip = await readFile("C:/tmp/vayu-speech/model.zip");
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", (route) =>
      route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: zip }),
    );
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    const flipped = await t.page.evaluate(async () => {
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open("vayu-speech");
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const current = await new Promise((resolve, reject) => {
        const request = db.transaction("packs", "readonly").objectStore("packs").get("current");
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const unpacked = new Uint8Array(await new Response(new Blob([current.tar]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
      const marker = new TextEncoder().encode("am/final.mdl");
      let nameAt = -1;
      for (let i = 0; i <= unpacked.length - marker.length; i++) {
        if (marker.every((value, index) => unpacked[i + index] === value)) {
          nameAt = i;
          break;
        }
      }
      if (nameAt < 0) throw new Error("weight file missing");
      const headerAt = nameAt - (nameAt % 512);
      unpacked[headerAt + 512] ^= 1;
      const packed = new Uint8Array(await new Response(new Blob([unpacked]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer());
      current.tar = packed.buffer;
      await new Promise((resolve, reject) => {
        const request = db.transaction("packs", "readwrite").objectStore("packs").put(current, "current");
        request.onsuccess = () => resolve();
        request.onerror = () => reject(request.error);
      });
      db.close();
      return true;
    });
    assert.equal(flipped, true);
    await t.page.reload();
    await t.signIn("a");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByText("No verified English speech pack is installed.", { exact: true }).waitFor();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).waitFor();
    await t.context.close();
  },

  async "followup reminder detail converts the stored instant and keeps the schedule timezone"() {
    const due = "2027-06-01T18:30:00.000Z";
    const t = await open({ a: [] });
    t.state.reminders = [{
      reminder_id: "rem_zone",
      title: "Zone check",
      due_at_input: due,
      due_at_utc: due,
      timezone: "UTC",
      private: true,
      status: "scheduled",
      delivery: "pending",
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const row = t.page.locator("section.reminders-card").filter({ hasText: "Zone check" });
    await row.locator("time").waitFor();
    const shown = await row.locator("time").innerText();
    const utc = await t.page.evaluate((iso) => new Date(iso).toLocaleString("en", { timeZone: "UTC" }), due);
    const local = await t.page.evaluate((iso) => new Date(iso).toLocaleString("en", { timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone }), due);
    assert.notEqual(utc, local);
    assert.match(shown, new RegExp(utc.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
    assert.match(shown, /UTC/);
    assert.equal(await row.locator("time").getAttribute("datetime"), due);
    await t.context.close();
  },

  async "followup speech pack download waits for consent and refuses low storage"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    let downloads = 0;
    await t.page.route("https://alphacephei.com/vosk/models/**", (route) => {
      downloads += 1;
      return route.abort();
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.evaluate(() => { window.confirm = () => false; });
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.waitForTimeout(200);
    assert.equal(downloads, 0);
    await t.page.evaluate(() => {
      window.confirm = () => true;
      navigator.storage.estimate = async () => ({ quota: 1000, usage: 900 });
    });
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByRole("alert").filter({ hasText: "Speech pack needs 90000000 free bytes" }).waitFor();
    assert.equal(downloads, 0);
    await t.page.getByText("English speech pack was rejected.", { exact: true }).waitFor();
    assert.equal(await t.page.evaluate(async () => (await import("/src/speechPack.ts")).hasVerifiedPack()), false);
    await t.context.close();
  },

  async "followup duplicate speech pack download starts one transfer"() {
    const zip = await readFile("C:/tmp/vayu-speech/model.zip");
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    let downloads = 0;
    let release;
    const held = new Promise((resolve) => { release = resolve; });
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", async (route) => {
      downloads += 1;
      await held;
      await route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: zip });
    });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    const download = t.page.getByRole("button", { name: "Download English speech pack", exact: true });
    await download.click();
    await download.click();
    for (let i = 0; i < 40 && downloads === 0; i++) await t.page.waitForTimeout(50);
    assert.equal(downloads, 1);
    release();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    assert.equal(downloads, 1);
    await t.context.close();
  },

  async "followup active speech pack cannot be removed while listening"() {
    const zip = await readFile("C:/tmp/vayu-speech/model.zip");
    const t = await open({ a: [] });
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.route("https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", (route) =>
      route.fulfill({ status: 200, headers: { "content-type": "application/zip" }, body: zip }),
    );
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Download English speech pack", exact: true }).click();
    await t.page.getByText("Verified English speech pack is ready.", { exact: true }).waitFor({ timeout: 60000 });
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.abort());
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByRole("heading", { name: "Listening" }).waitFor({ timeout: 60000 });
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Voice", exact: true }).click();
    await t.page.getByRole("button", { name: "Remove unused English speech pack", exact: true }).click();
    await t.page.getByText("The English speech pack is in use and was not removed.", { exact: true }).waitFor();
    assert.equal(await t.page.evaluate(async () => (await import("/src/speechPack.ts")).hasVerifiedPack()), true);
    await t.context.close();
  },

  async "followup unavailable engine shows a next action instead of a spinner"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    t.state.streamFail = true;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("ask the provider");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("The request did not finish. The draft stays in the command box.", { exact: true }).waitFor();
    assert.equal(await t.page.getByRole("button", { name: "Cancel", exact: true }).count(), 0);
    assert.equal(await t.page.getByRole("button", { name: "Send", exact: true }).isEnabled(), true);
    await t.context.close();
  },

  async "followup mode switch keeps the composer draft"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const draft = "keep this long draft across the mode switch ".repeat(8).trim();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill(draft);
    await t.page.getByLabel("Attach file", { exact: true }).setInputFiles({
      name: "notes.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("private attachment body"),
    });
    await t.page.getByText("notes.txt · Attachment checked in the local sandbox. File contents were not sent.", { exact: true }).waitFor();
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Plan", exact: true }).click();
    await t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Ask", exact: true }).click();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), draft);
    await t.page.getByText("notes.txt · Attachment checked in the local sandbox. File contents were not sent.", { exact: true }).waitFor();
    await t.context.close();
  },

  async "followup a finished stream stays in the conversation that started it"() {
    const t = await open({
      a: [task("topic-a-seed", "completed", { normalized_input: "first topic note", summary: "First topic stays here." })],
    });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByText("First topic stays here.", { exact: true }).waitFor();
    const sessionA = (await t.page.getByText("Conversation session", { exact: false }).innerText()).replace("Conversation session ", "");
    t.state.streamPartial = true;
    t.state.streamPhase = "Executing";
    t.state.next = () => task("topic-a-stream", "completed", { mode: "ask", normalized_input: "topic a question", summary: "Answer for topic A." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("topic a question");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("heading", { name: "Executing", exact: true }).waitFor();
    await t.page.getByRole("button", { name: "New topic", exact: true }).click();
    const sessionB = (await t.page.getByText("Conversation session", { exact: false }).innerText()).replace("Conversation session ", "");
    assert.notEqual(sessionA, sessionB);
    assert.equal(await t.page.getByText("First topic stays here.", { exact: true }).count(), 0);
    assert.equal(await t.page.getByText("Answer for topic A.", { exact: true }).count(), 0);
    partial.gate.open();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Answer for topic A.", { exact: true }).count(), 0);
    assert.equal(t.state.streams.at(-1).session_id, sessionA);
    await t.page.getByLabel("Open conversation", { exact: true }).selectOption(sessionA);
    await t.page.getByText("Answer for topic A.", { exact: true }).waitFor();
    await t.page.getByText("First topic stays here.", { exact: true }).waitFor();
    await t.page.getByLabel("Open conversation", { exact: true }).selectOption(sessionB);
    t.state.streamPartial = false;
    t.state.next = () => task("topic-b-stream", "completed", { mode: "ask", normalized_input: "topic b question", summary: "Answer for topic B." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("topic b question");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByText("Answer for topic B.", { exact: true }).waitFor();
    assert.equal(t.state.streams.at(-1).session_id, sessionB);
    assert.equal(await t.page.getByText("Answer for topic A.", { exact: true }).count(), 0);
    await t.page.getByLabel("Open conversation", { exact: true }).selectOption(sessionA);
    await t.page.getByText("Answer for topic A.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Answer for topic B.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "followup mixed Hindi and code copy keeps the original text"() {
    const code = "const नाम = \"Maya\";";
    const t = await open({
      a: [task("hindi-code", "completed", {
        mode: "ask",
        normalized_input: "show code",
        summary: "नमस्ते Maya\n\n```\n" + code + "\n```",
      })],
    });
    await t.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const card = t.page.locator("article.task-card").filter({ hasText: "show code" });
    await card.getByText("नमस्ते Maya", { exact: true }).waitFor();
    await card.getByRole("button", { name: "Copy code", exact: true }).click();
    assert.equal((await t.page.evaluate(() => navigator.clipboard.readText())).replace(/\r\n/g, "\n"), code);
    await t.context.close();
  },

  async "followup Arabic answer keeps a copied https URL intact"() {
    const url = "https://example.com/notes?q=1";
    const t = await open({
      a: [task("rtl-url", "completed", {
        mode: "ask",
        normalized_input: "رابط",
        summary: "راجع " + url + " الآن",
      })],
    });
    await t.context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByLabel("Display language", { exact: true }).selectOption("ar-XA");
    await t.page.getByRole("navigation", { name: "التنقل الرئيسي" }).getByRole("button", { name: "المساعد", exact: true }).click();
    const card = t.page.locator("article.task-card").filter({ hasText: "رابط" });
    const link = card.getByRole("link", { name: url, exact: true });
    await link.waitFor();
    assert.equal(await link.getAttribute("href"), url);
    await link.evaluate((node) => {
      const range = document.createRange();
      range.selectNodeContents(node);
      const selection = window.getSelection();
      selection?.removeAllRanges();
      selection?.addRange(range);
    });
    await t.page.keyboard.press("Control+C");
    assert.equal(await t.page.evaluate(() => navigator.clipboard.readText()), url);
    await t.context.close();
  },

  async "followup reduced motion opens and closes the orb without animation"() {
    const t = await open({ a: [] }, { browser: true });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Accessibility", exact: true }).click();
    await t.page.getByLabel("Accessibility reduced motion", { exact: true }).click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    const orb = t.page.getByRole("button", { name: /Vayu floating orb: Idle/ });
    await orb.click();
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).waitFor();
    assert.equal(await t.page.locator(".orb-root .orb-ring").evaluate((node) => getComputedStyle(node).animationName), "none");
    await t.page.keyboard.press("Escape");
    await t.page.getByRole("dialog", { name: "Vayu floating assistant" }).waitFor({ state: "hidden" });
    assert.equal(await t.page.locator(".orb-root").getAttribute("data-orb-motion"), "reduced");
    await t.context.close();
  },

  async "followup bad speech archive header is rejected before decode"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const rejected = await t.page.evaluate(async () => {
      const packs = await import("/src/speechPack.ts");
      try {
        await packs.inspectSpeechArchive(new Uint8Array([1, 2, 3, 4]).buffer);
        return "accepted";
      } catch (error) {
        return error instanceof Error ? error.message : "rejected";
      }
    });
    assert.match(rejected, /Speech pack archive rejected/);
    await t.context.close();
  },

  async "stop while waiting ignores the late provider result"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const first = gate();
    t.state.hold["/commands/stream"] = first.wait;
    t.state.next = () => task("late-1", "completed", { normalized_input: "first held", summary: "Old job landed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("first held");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Stop", exact: true }).waitFor();
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).isDisabled(), false);
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("first held edited");
    await t.page.getByRole("button", { name: "Stop", exact: true }).click();
    await t.page.getByText("Request interrupted. Check history before retrying.", { exact: true }).waitFor();
    first.open();
    await t.page.waitForTimeout(200);
    assert.equal(await t.page.getByText("Old job landed.", { exact: true }).count(), 0);
    const second = gate();
    t.state.hold["/commands/stream"] = second.wait;
    t.state.next = () => task("late-2", "completed", { normalized_input: "second job", summary: "New job landed." });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("second job");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    await t.page.getByRole("button", { name: "Stop", exact: true }).waitFor();
    second.open();
    await t.page.getByText("New job landed.", { exact: true }).waitFor();
    assert.equal(await t.page.getByText("Old job landed.", { exact: true }).count(), 0);
    await t.context.close();
  },

  async "legacy settings migrate into the current store"() {
    const t = await open({ a: [] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.evaluate(() => {
      localStorage.removeItem("vayu.settings.v1");
      localStorage.setItem("vayu.settings.v0", JSON.stringify({ theme: "dark", defaultMode: "plan", textScale: 115 }));
    });
    await t.page.reload();
    await t.signIn("a");
    const skipAgain = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skipAgain.isVisible()) await skipAgain.click();
    const stored = await t.page.evaluate(() => ({
      legacy: localStorage.getItem("vayu.settings.v0"),
      current: JSON.parse(localStorage.getItem("vayu.settings.v1") || "null"),
    }));
    assert.equal(stored.legacy, null);
    assert.equal(stored.current.theme, "dark");
    assert.equal(stored.current.defaultMode, "plan");
    assert.equal(stored.current.textScale, 115);
    assert.equal(await t.page.getByLabel("Composer mode", { exact: true }).innerText(), "Plan");
    await t.context.close();
  },

  async "approval dialog restores focus and does not approve on close"() {
    const t = await open({ a: [review("modal-1")] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    const dialog = t.page.getByRole("dialog", { name: "Approval required" });
    await dialog.waitFor();
    const reviewButton = t.page.getByRole("button", { name: "Review approval", exact: true });
    assert.equal(await t.page.getByRole("button", { name: "Approve plan", exact: true }).evaluate((node) => node === document.activeElement), false);
    await t.page.keyboard.press("Enter");
    await t.page.waitForTimeout(150);
    assert.equal(t.state.sent.some((item) => item[0] === "confirm"), false);
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    await reviewButton.waitFor();
    await reviewButton.focus();
    await t.page.keyboard.press("Enter");
    await dialog.waitFor();
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    assert.equal(await t.page.evaluate(() => document.activeElement?.textContent), "Review approval");
    assert.equal(t.state.sent.some((item) => item[0] === "confirm"), false);
    await t.page.getByRole("button", { name: "Approve plan", exact: true }).waitFor();
    await t.context.close();
  },

  async "text scale 200 keeps approval dismissal and stop controls reachable"() {
    const t = await open({ a: [review("scale-1")] });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await t.page.getByLabel("Text scale", { exact: true }).selectOption("200");
    assert.equal(await t.page.locator("html").getAttribute("data-text-scale"), "200");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    const speech = await t.page.getByLabel("Speech language", { exact: true }).locator("option").allTextContents();
    assert.ok(speech.includes("हिन्दी") && speech.includes("తెలుగు"), speech.join(","));
    const dialog = t.page.getByRole("dialog", { name: "Approval required" });
    await dialog.waitFor();
    const clipped = async () =>
      t.page.evaluate(() => {
        const names = ["Approve plan", "Cancel", "Close approval"];
        const buttons = [...document.querySelectorAll("button")].filter((node) =>
          names.includes(node.textContent?.trim() || ""),
        );
        const viewport = { width: window.innerWidth, height: window.innerHeight };
        return buttons
          .map((node) => {
            const box = node.getBoundingClientRect();
            return {
              name: node.textContent?.trim(),
              scroll: node.scrollWidth,
              client: node.clientWidth,
              top: box.top,
              bottom: box.bottom,
              left: box.left,
              right: box.right,
              viewport,
            };
          })
          .filter(
            (row) =>
              row.scroll > row.client + 1 ||
              row.left < -1 ||
              row.right > row.viewport.width + 1 ||
              row.bottom < 0 ||
              row.top > row.viewport.height,
          );
      });
    for (const name of ["Approve plan", "Cancel", "Close approval"]) {
      await dialog.getByRole("button", { name, exact: true }).scrollIntoViewIfNeeded();
    }
    assert.deepEqual(await clipped(), []);
    await t.page.setViewportSize({ width: 320, height: 720 });
    await dialog.waitFor();
    for (const name of ["Approve plan", "Cancel", "Close approval"]) {
      const control = dialog.getByRole("button", { name, exact: true });
      await control.scrollIntoViewIfNeeded();
      assert.equal(await control.isVisible(), true);
    }
    const narrow = await clipped();
    assert.deepEqual(narrow, [], JSON.stringify(narrow));
    await t.page.keyboard.press("Escape");
    await dialog.waitFor({ state: "hidden" });
    await t.page.setViewportSize({ width: 390, height: 844 });
    const research = t.page.getByRole("group", { name: "Agent mode" }).getByRole("button", { name: "Research", exact: true });
    await research.scrollIntoViewIfNeeded();
    const researchBox = await research.evaluate((node) => ({
      text: node.textContent?.trim(),
      clipped: node.scrollWidth > node.clientWidth + 1,
      width: node.getBoundingClientRect().width,
    }));
    assert.equal(researchBox.text, "Research");
    assert.equal(researchBox.clipped, false, JSON.stringify(researchBox));
    await t.context.close();

    const held = await open({ a: [] });
    const slow = gate();
    held.state.hold["/commands/stream"] = slow.wait;
    await held.signIn("a");
    const heldSkip = held.page.getByRole("button", { name: "Skip onboarding" });
    if (await heldSkip.isVisible()) await heldSkip.click();
    await held.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await held.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
    await held.page.getByLabel("Text scale", { exact: true }).selectOption("200");
    await held.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
    await held.page.getByRole("textbox", { name: "Command", exact: true }).fill("held scale fixture");
    await held.page.getByRole("button", { name: "Send", exact: true }).click();
    const stop = held.page.getByRole("button", { name: "Stop", exact: true });
    await stop.waitFor();
    await held.page.setViewportSize({ width: 320, height: 720 });
    await stop.scrollIntoViewIfNeeded();
    const stopBox = await stop.evaluate((node) => {
      const box = node.getBoundingClientRect();
      return {
        scroll: node.scrollWidth,
        client: node.clientWidth,
        left: box.left,
        right: box.right,
        top: box.top,
        bottom: box.bottom,
        width: window.innerWidth,
        height: window.innerHeight,
      };
    });
    assert.ok(stopBox.scroll <= stopBox.client + 1, JSON.stringify(stopBox));
    assert.ok(stopBox.left >= -1 && stopBox.right <= stopBox.width + 1, JSON.stringify(stopBox));
    assert.ok(stopBox.top >= -1 && stopBox.bottom <= stopBox.height + 1, JSON.stringify(stopBox));
    await stop.click();
    slow.open();
    await held.context.close();
  },

  async "an incompatible speech model header fails without crashing"() {
    const payload = Buffer.from("NOT-A-TRANSITION-MODEL");
    const header = Buffer.alloc(512);
    header.write("model/am/final.mdl", 0);
    header.write("0000644\0", 100);
    header.write(payload.length.toString(8).padStart(11, "0") + "\0", 124);
    header.fill(32, 148, 156);
    header[156] = 48;
    header.write("ustar\0", 257);
    let sum = 0;
    for (const value of header) sum += value;
    header.write(sum.toString(8).padStart(6, "0") + "\0 ", 148);
    const tar = Buffer.concat([header, payload, Buffer.alloc((512 - (payload.length % 512)) % 512), Buffer.alloc(1024)]);
    const packed = gzipSync(tar);
    const t = await open({ a: [] });
    const errors = [];
    t.page.on("pageerror", (error) => errors.push(String(error)));
    t.state.permissions = [{
      permission_id: "voice.microphone", title: "Microphone", description: "", scope: "", granted: true,
    }];
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.unroute("**/english.tar.gz");
    await t.page.route("**/english.tar.gz", (route) => route.fulfill({
      status: 200,
      headers: { "content-type": "application/gzip", "content-length": String(packed.length) },
      body: packed,
    }));
    await t.page.getByRole("button", { name: "Dictate", exact: true }).click();
    await t.page.getByText("Speech failed: Unsupported speech model format.", { exact: true }).waitFor({ timeout: 20000 });
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("typed after unsupported format");
    assert.equal(await t.page.getByRole("textbox", { name: "Command", exact: true }).inputValue(), "typed after unsupported format");
    assert.deepEqual(errors, []);
    await t.context.close();
  },

  async "contrast stays readable across stable controls and spin frames"() {
    const measure = async (page) => page.evaluate(() => {
      const parse = (value) => {
        const parts = (value.match(/[\d.]+/g) || []).map(Number);
        return { r: parts[0] || 0, g: parts[1] || 0, b: parts[2] || 0, a: parts.length > 3 ? parts[3] : 1 };
      };
      const over = (fg, bg) => {
        const a = fg.a + bg.a * (1 - fg.a);
        if (a <= 0) return { r: 0, g: 0, b: 0, a: 0 };
        return {
          r: (fg.r * fg.a + bg.r * bg.a * (1 - fg.a)) / a,
          g: (fg.g * fg.a + bg.g * bg.a * (1 - fg.a)) / a,
          b: (fg.b * fg.a + bg.b * bg.a * (1 - fg.a)) / a,
          a,
        };
      };
      const lum = (rgb) => {
        const channel = [rgb.r, rgb.g, rgb.b].map((part) => {
          const scaled = part / 255;
          return scaled <= 0.03928 ? scaled / 12.92 : ((scaled + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2];
      };
      const ratio = (fg, bg) => (Math.max(lum(fg), lum(bg)) + 0.05) / (Math.min(lum(fg), lum(bg)) + 0.05);
      const backdrop = (node) => {
        const layers = [];
        let current = node;
        while (current) {
          layers.push(parse(getComputedStyle(current).backgroundColor));
          current = current.parentElement;
        }
        let painted = { r: 255, g: 255, b: 255, a: 1 };
        for (const layer of layers.reverse()) painted = over(layer, painted);
        return painted;
      };
      const contrastOf = (node) => {
        let opacity = 1;
        let current = node;
        while (current) {
          opacity *= Number(getComputedStyle(current).opacity);
          current = current.parentElement;
        }
        const bg = backdrop(node);
        const fg = parse(getComputedStyle(node).color);
        return ratio(over({ ...fg, a: fg.a * opacity }, bg), bg);
      };
      let min = 99;
      for (const node of document.querySelectorAll("button, a, p, small, label, h1, h2, .vayu-muted")) {
        const style = getComputedStyle(node);
        const text = (node.innerText || "").trim();
        const box = node.getBoundingClientRect();
        if (!text || style.visibility === "hidden" || style.display === "none" || box.width < 2 || box.height < 2) continue;
        min = Math.min(min, contrastOf(node));
      }
      const spin = document.querySelector(".spin");
      return {
        min,
        spin: spin ? contrastOf(spin) : 0,
        animation: spin ? getComputedStyle(spin).animationName : "",
      };
    });
    for (const pass of [1, 2]) {
      const t = await open({ a: [] }, { browser: true });
      await t.signIn("a");
      const skip = t.page.getByRole("button", { name: "Skip onboarding" });
      if (await skip.isVisible()) await skip.click();
      for (const theme of ["light", "dark"]) {
        await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
        await t.page.getByRole("navigation", { name: "Settings sections" }).getByRole("button", { name: "Appearance", exact: true }).click();
        await t.page.getByLabel("Theme mode", { exact: true }).selectOption(theme);
        await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Assistant", exact: true }).click();
        const rest = await measure(t.page);
        assert.ok(rest.min >= 4.5, `pass ${pass} ${theme} rest ${rest.min}`);
      }
      const slow = gate();
      t.state.hold["/commands/stream"] = slow.wait;
      await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("spin contrast");
      await t.page.getByRole("button", { name: "Send", exact: true }).click();
      await t.page.locator(".spin").waitFor();
      for (let frame = 0; frame < 3; frame++) {
        const animated = await measure(t.page);
        assert.equal(animated.animation, "vayu-spin");
        assert.ok(animated.spin >= 4.5, `pass ${pass} spin ${animated.spin}`);
        assert.ok(animated.min >= 4.5, `pass ${pass} animated ${animated.min}`);
        await t.page.waitForTimeout(200);
      }
      slow.open();
      await t.context.close();
    }
  },

  async "keyboard Stop returns focus and the expanded orb does not trap Tab"() {
    const t = await open({ a: [] }, { browser: true });
    await t.signIn("a");
    const skip = t.page.getByRole("button", { name: "Skip onboarding" });
    if (await skip.isVisible()) await skip.click();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keyboard reach");
    await t.page.getByRole("textbox", { name: "Command", exact: true }).focus();
    const seen = new Set();
    for (let i = 0; i < 40; i++) {
      await t.page.keyboard.press("Tab");
      seen.add(await t.page.evaluate(() => document.activeElement?.getAttribute("aria-label") || document.activeElement?.textContent?.trim() || ""));
    }
    for (const name of ["Assistant", "Settings", "Ask", "Research", "Dictate", "Send"]) {
      assert.ok([...seen].some((label) => label === name || label.startsWith(name)), `${name} missing from ${[...seen].join(" | ")}`);
    }
    const slow = gate();
    t.state.hold["/commands/stream"] = slow.wait;
    await t.page.getByRole("textbox", { name: "Command", exact: true }).fill("keyboard stop");
    await t.page.getByRole("button", { name: "Send", exact: true }).click();
    const stop = t.page.getByRole("button", { name: "Stop", exact: true });
    await stop.waitFor();
    await t.page.getByRole("textbox", { name: "Command", exact: true }).focus();
    await t.page.keyboard.press("Tab");
    assert.equal(await t.page.evaluate(() => document.activeElement?.textContent?.trim()), "Stop");
    await t.page.keyboard.press("Enter");
    await t.page.clock.runFor(120);
    const focused = await t.page.evaluate(() => ({
      label: document.activeElement?.getAttribute("aria-label"),
      text: document.activeElement?.textContent?.trim()?.slice(0, 40),
      tag: document.activeElement?.tagName,
      stop: [...document.querySelectorAll("button")].some((node) => node.textContent?.trim() === "Stop"),
    }));
    assert.equal(focused.label, "Command", JSON.stringify(focused));
    slow.open();
    await t.page.waitForTimeout(200);
    const orb = t.page.getByRole("button", { name: /Vayu floating orb: Idle/ });
    assert.equal(await orb.count(), 1, await t.page.locator(".orb-root").getAttribute("data-orb-state"));
    await orb.waitFor();
    await orb.focus();
    await t.page.keyboard.press("Enter");
    const panel = t.page.getByRole("dialog", { name: "Vayu floating assistant" });
    await panel.waitFor();
    assert.equal(await panel.getAttribute("aria-modal"), "false");
    assert.equal(await orb.isVisible(), true);
    let left = false;
    for (let i = 0; i < 24; i++) {
      await t.page.keyboard.press("Tab");
      const outside = await t.page.evaluate(() => {
        const active = document.activeElement;
        const dialog = document.querySelector('[role="dialog"][aria-label="Vayu floating assistant"]');
        return Boolean(active && dialog && !dialog.contains(active) && active.getAttribute("aria-label") !== document.querySelector(".orb-root button")?.getAttribute("aria-label"));
      });
      if (outside) {
        left = true;
        break;
      }
    }
    assert.equal(left, true, "Tab stayed inside the expanded orb");
    await t.page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Settings", exact: true }).click();
    await t.page.getByRole("navigation", { name: "Settings sections" }).waitFor();
    assert.equal(await t.page.locator(".orb-root").isVisible(), true);
    await t.page.keyboard.press("Escape");
    await panel.waitFor({ state: "hidden" });
    await t.context.close();
  },
};

let failed = 0;
try {
    for (const [name, run] of Object.entries(cases)) {
    if (process.env.ONLY && !name.includes(process.env.ONLY)) continue;
    try {
      await run();
      console.log("ok  ", name);
    } catch (e) {
      failed++;
      console.log("FAIL", name, "\n     ", String(e.message).split("\n").slice(0, 3).join(" "));
    }
  }
} finally {
  await browser.close();
  await server.close();
  await new Promise((resolve) => partialServer.close(resolve));
}
process.exit(failed ? 1 : 0);
