// Client session, isolation and redaction checks. Uses stand-in fetch; no live engine.
import assert from "node:assert/strict";
import { createServer } from "vite";

const server = await createServer({
  server: { middlewareMode: true },
  appType: "custom",
  logLevel: "error",
  optimizeDeps: { noDiscovery: true, include: [] },
});
const client = await server.ssrLoadModule("/src/api/client.ts");
const session = await server.ssrLoadModule("/src/session.ts");

let store = null;
let holdClear = null;
let holdSave = null;
globalThis.window = globalThis;
globalThis.__TAURI_INTERNALS__ = {
  invoke: async (name, args) => {
    if (name === "session_clear") {
      if (holdClear) await holdClear;
      store = null;
      return;
    }
    if (name === "session_save") {
      if (holdSave) await holdSave;
      store = args.token;
      return;
    }
    if (name === "session_load") return store;
  },
  transformCallback: () => 1,
};
const native = await server.ssrLoadModule("/src/native.ts");

const json = (body, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body,
});

function ndjson(lines) {
  const encoder = new TextEncoder();
  return {
    ok: true,
    status: 200,
    body: new ReadableStream({
      start(controller) {
        for (const line of lines) controller.enqueue(encoder.encode(JSON.stringify(line) + "\n"));
        controller.close();
      },
    }),
  };
}

function deferred() {
  let resolve;
  const promise = new Promise((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

const task = (id, account) => ({
  task_id: id,
  account_id: account,
  status: "completed",
  steps: [],
  summary: id,
});

const cases = {
  async "a pairing reply that arrives after disconnect does not restore the session"() {
    const wait = deferred();
    globalThis.fetch = async () => ({
      ok: true,
      status: 200,
      json: () => wait.promise,
    });
    const pending = client.pair("pair-key-a");
    await Promise.resolve();
    client.endSession();
    wait.resolve({ token: "token-a" });
    await assert.rejects(pending, (err) => err.name === "AbortError");
    assert.equal(client.sessionToken(), "");
    assert.equal(client.sessionActive(), false);
  },

  async "an older pairing reply cannot replace a newer session"() {
    const first = deferred();
    let calls = 0;
    globalThis.fetch = async (_url, init) => {
      calls += 1;
      if (String(init.headers.Authorization).includes("pair-key-a"))
        return { ok: true, status: 200, json: () => first.promise };
      return json({ token: "token-b" });
    };
    const older = client.pair("pair-key-a");
    await Promise.resolve();
    await client.pair("pair-key-b");
    first.resolve({ token: "token-a" });
    await assert.rejects(older, (err) => err.name === "AbortError");
    assert.equal(client.sessionToken(), "token-b");
    assert.equal(calls, 2);
  },

  async "requests after disconnect fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json([]);
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.listTasks(), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.inspectAttachment({ filename: "notes.txt", content_type: "text/plain", size_bytes: 4 }),
      (err) => err.code === 401,
    );
    assert.equal(called, 0);
  },

  async "a task list whose body arrives after disconnect is discarded"() {
    const wait = deferred();
    globalThis.fetch = async () => ({
      ok: true,
      status: 200,
      json: () => wait.promise,
    });
    client.adoptSession("token-a");
    const pending = client.vayuApi.listTasks();
    await Promise.resolve();
    client.endSession();
    wait.resolve([{ task_id: "secret-a" }]);
    await assert.rejects(pending, (err) => err.name === "AbortError");
  },

  async "device and permission reads after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json([]);
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.listDevices(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.listPermissions(), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "a device list whose body arrives after a newer sign-in is discarded"() {
    const wait = deferred();
    globalThis.fetch = async (_url, init) => {
      if (String(init.headers.Authorization).includes("token-a"))
        return { ok: true, status: 200, json: () => wait.promise };
      return json([{ device_id: "dev-b", device_name: "Phone B" }]);
    };
    client.adoptSession("token-a");
    const pending = client.vayuApi.listDevices();
    await Promise.resolve();
    client.adoptSession("token-b");
    wait.resolve([{ device_id: "dev-a", device_name: "Phone A" }]);
    await assert.rejects(pending, (err) => err.name === "AbortError");
    assert.equal(client.sessionToken(), "token-b");
    const current = await client.vayuApi.listDevices();
    assert.equal(current[0].device_id, "dev-b");
  },

  async "a permission list whose body arrives after a newer sign-in is discarded"() {
    const wait = deferred();
    globalThis.fetch = async (_url, init) => {
      if (String(init.headers.Authorization).includes("token-a"))
        return { ok: true, status: 200, json: () => wait.promise };
      return json([{ permission_id: "desktop.control", granted: false }]);
    };
    client.adoptSession("token-a");
    const pending = client.vayuApi.listPermissions();
    await Promise.resolve();
    client.adoptSession("token-b");
    wait.resolve([{ permission_id: "desktop.control", granted: true }]);
    await assert.rejects(pending, (err) => err.name === "AbortError");
    assert.equal(client.sessionToken(), "token-b");
    const current = await client.vayuApi.listPermissions();
    assert.equal(current[0].granted, false);
  },

  async "memory, audit, reminder, and capability reads after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json([]);
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.getMemory(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.listAudit(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.listReminders(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.getCapabilities(), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "memory, audit, reminder, and capability bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/memory": { preferences: [{ key: "from-a" }] },
      "/audit": [{ entry_id: "audit-a" }],
      "/reminders": [{ reminder_id: "rem-a" }],
      "/capabilities": { tools: [{ id: "from-a" }] },
    };
    const current = {
      "/memory": { preferences: [{ key: "from-b" }] },
      "/audit": [{ entry_id: "audit-b" }],
      "/reminders": [{ reminder_id: "rem-b" }],
      "/capabilities": { tools: [{ id: "from-b" }] },
    };
    const reads = [
      [() => client.vayuApi.getMemory(), "/memory"],
      [() => client.vayuApi.listAudit(), "/audit"],
      [() => client.vayuApi.listReminders(), "/reminders"],
      [() => client.vayuApi.getCapabilities(), "/capabilities"],
    ];
    for (const [start, path] of reads) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "memory, audit, reminder, and capability errors redact the session token"() {
    const token = "session-token-reads";
    globalThis.fetch = async () => json({ detail: `leak Bearer ${token}` }, 500);
    client.adoptSession(token);
    for (const start of [
      () => client.vayuApi.getMemory(),
      () => client.vayuApi.listAudit(),
      () => client.vayuApi.listReminders(),
      () => client.vayuApi.getCapabilities(),
    ]) {
      await assert.rejects(start(), (err) => {
        assert.equal(err.code, 500);
        assert.doesNotMatch(err.message, new RegExp(token));
        assert.match(err.message, /\[redacted\]/);
        return true;
      });
    }
  },

  async "export, diagnostics, provider, routine, security, and owner-credential reads after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json([]);
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.exportMemory(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.getDiagnostics(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.getProviders(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.listRoutines(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.getSecurityStatus(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.ownerListCredentials(), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "export, diagnostics, provider, routine, security, and owner-credential bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/memory/export": { preferences: [{ key: "from-a" }] },
      "/diagnostics": { status: "from-a" },
      "/providers/status": { provider: "from-a" },
      "/routines": [{ routine_id: "routine-a" }],
      "/security/status": { status: "from-a" },
      "/owner/credentials": { items: [{ credential_id: "cred-a" }] },
    };
    const current = {
      "/memory/export": { preferences: [{ key: "from-b" }] },
      "/diagnostics": { status: "from-b" },
      "/providers/status": { provider: "from-b" },
      "/routines": [{ routine_id: "routine-b" }],
      "/security/status": { status: "from-b" },
      "/owner/credentials": { items: [{ credential_id: "cred-b" }] },
    };
    const reads = [
      [() => client.vayuApi.exportMemory(), "/memory/export"],
      [() => client.vayuApi.getDiagnostics(), "/diagnostics"],
      [() => client.vayuApi.getProviders(), "/providers/status"],
      [() => client.vayuApi.listRoutines(), "/routines"],
      [() => client.vayuApi.getSecurityStatus(), "/security/status"],
      [() => client.vayuApi.ownerListCredentials(), "/owner/credentials"],
    ];
    for (const [start, path] of reads) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "an owner-credential engine error does not expose a secret"() {
    const token = "session-token-owner";
    const shaped = "b".repeat(64);
    globalThis.fetch = async () =>
      json({ detail: `vault leak Bearer ${token} and ${shaped}` }, 500);
    client.adoptSession(token);
    await assert.rejects(client.vayuApi.ownerListCredentials(), (err) => {
      assert.equal(err.code, 500);
      assert.doesNotMatch(err.message, new RegExp(token));
      assert.doesNotMatch(err.message, new RegExp(shaped));
      assert.match(err.message, /\[redacted\]/);
      return true;
    });
  },

  async "preference, forget, wipe, reminder, permission, and audit-reverse mutations after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({});
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.preference("theme", "dark"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.forget("preferences", "theme"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.wipeMemory(), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.createReminder({
        title: "from-a",
        due_at: "2026-01-01T00:00:00Z",
        timezone: "UTC",
      }),
      (err) => err.code === 401,
    );
    await assert.rejects(
      client.vayuApi.updatePermission("desktop.control", true),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.reverseAudit("entry-a"), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "preference, forget, wipe, reminder, permission, and audit-reverse bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/memory/preferences": { pref_id: "pref-a", key: "theme", value: "from-a" },
      "/memory/preferences/theme": { deleted: true, key: "from-a" },
      "/memory": { status: "from-a" },
      "/reminders": { reminder_id: "rem-a", title: "from-a" },
      "/permissions/desktop.control": { permission_id: "desktop.control", granted: true },
      "/audit/entry-a/reverse": { entry_id: "entry-a", reversed: true, note: "from-a" },
    };
    const current = {
      "/memory/preferences": { pref_id: "pref-b", key: "theme", value: "from-b" },
      "/memory/preferences/theme": { deleted: true, key: "from-b" },
      "/memory": { status: "from-b" },
      "/reminders": { reminder_id: "rem-b", title: "from-b" },
      "/permissions/desktop.control": { permission_id: "desktop.control", granted: false },
      "/audit/entry-a/reverse": { entry_id: "entry-a", reversed: true, note: "from-b" },
    };
    const writes = [
      [() => client.vayuApi.preference("theme", "dark"), "/memory/preferences"],
      [() => client.vayuApi.forget("preferences", "theme"), "/memory/preferences/theme"],
      [() => client.vayuApi.wipeMemory(), "/memory"],
      [
        () =>
          client.vayuApi.createReminder({
            title: "from-b",
            due_at: "2026-01-01T00:00:00Z",
            timezone: "UTC",
          }),
        "/reminders",
      ],
      [() => client.vayuApi.updatePermission("desktop.control", false), "/permissions/desktop.control"],
      [() => client.vayuApi.reverseAudit("entry-a"), "/audit/entry-a/reverse"],
    ];
    for (const [start, path] of writes) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        assert.equal(new URL(url).pathname, path);
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "routine, reminder, desktop, memory, clear, device, and provider mutations after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({});
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.toggleRoutine("routine-a", "paused"), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.updateReminder("rem-a", { status: "cancelled" }),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.deleteReminder("rem-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.desktopPoll(true), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.desktopResult("job-a", { outcome: "done", detail: "ok" }),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.setMemoryEnabled(false), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.clear(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.revokeDevice("dev-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.checkProvider("openai"), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "routine, reminder, desktop, memory, clear, device, and provider bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/routines/routine-a": { routine_id: "routine-a", status: "from-a" },
      "/reminders/rem-a": { reminder_id: "rem-a", title: "from-a" },
      "/desktop/poll": { job: null, stop: false, permitted: true, note: "from-a" },
      "/desktop/jobs/job-a/result": { recorded: true, note: "from-a" },
      "/memory/settings": { memory_enabled: false, note: "from-a" },
      "/tasks": { cleared: true, note: "from-a" },
      "/devices/dev-a": { revoked: true, device_id: "dev-a", note: "from-a" },
      "/providers/check": { ok: true, note: "from-a" },
    };
    const current = {
      "/routines/routine-a": { routine_id: "routine-a", status: "from-b" },
      "/reminders/rem-a": { reminder_id: "rem-b", title: "from-b" },
      "/desktop/poll": { job: null, stop: false, permitted: false, note: "from-b" },
      "/desktop/jobs/job-a/result": { recorded: true, note: "from-b" },
      "/memory/settings": { memory_enabled: true, note: "from-b" },
      "/tasks": { cleared: true, note: "from-b" },
      "/devices/dev-a": { revoked: true, device_id: "dev-b", note: "from-b" },
      "/providers/check": { ok: true, note: "from-b" },
    };
    const writes = [
      [() => client.vayuApi.toggleRoutine("routine-a", "paused"), "/routines/routine-a"],
      [() => client.vayuApi.updateReminder("rem-a", { status: "completed" }), "/reminders/rem-a"],
      [() => client.vayuApi.deleteReminder("rem-a"), "/reminders/rem-a"],
      [() => client.vayuApi.desktopPoll(false), "/desktop/poll"],
      [
        () => client.vayuApi.desktopResult("job-a", { outcome: "done", detail: "from-b" }),
        "/desktop/jobs/job-a/result",
      ],
      [() => client.vayuApi.setMemoryEnabled(true), "/memory/settings"],
      [() => client.vayuApi.clear(), "/tasks"],
      [() => client.vayuApi.revokeDevice("dev-a"), "/devices/dev-a"],
      [() => client.vayuApi.checkProvider("openai"), "/providers/check"],
    ];
    for (const [start, path] of writes) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        assert.equal(new URL(url).pathname, path);
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "owner credential, catalog, budget, and audit calls after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({});
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(
      client.vayuApi.ownerSetCredentialStatus("cred-a", "disabled"),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.ownerDeleteCredential("cred-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.ownerToggleModel("model-a", false), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.ownerUpdateBudget({ monthly_limit_usd: 10 }),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.ownerGetCatalog(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.ownerGetUsage(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.ownerGetAudit(), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "owner credential, catalog, budget, and audit bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/owner/credentials/cred-a/status": { credential_id: "cred-a", status: "from-a" },
      "/owner/credentials/cred-a": { deleted: true, credential_id: "cred-a", note: "from-a" },
      "/owner/catalog/model-a": { model_id: "model-a", enabled: true, note: "from-a" },
      "/owner/budget": { monthly_limit_usd: 1, note: "from-a" },
      "/owner/catalog": [{ model_id: "from-a" }],
      "/owner/usage": { monthly_limit_usd: 1, note: "from-a" },
      "/owner/audit": { vault_events: [{ audit_id: "from-a" }], auth_failures: [] },
    };
    const current = {
      "/owner/credentials/cred-a/status": { credential_id: "cred-a", status: "from-b" },
      "/owner/credentials/cred-a": { deleted: true, credential_id: "cred-b", note: "from-b" },
      "/owner/catalog/model-a": { model_id: "model-a", enabled: false, note: "from-b" },
      "/owner/budget": { monthly_limit_usd: 20, note: "from-b" },
      "/owner/catalog": [{ model_id: "from-b" }],
      "/owner/usage": { monthly_limit_usd: 20, note: "from-b" },
      "/owner/audit": { vault_events: [{ audit_id: "from-b" }], auth_failures: [] },
    };
    const calls = [
      [() => client.vayuApi.ownerSetCredentialStatus("cred-a", "disabled"), "/owner/credentials/cred-a/status"],
      [() => client.vayuApi.ownerDeleteCredential("cred-a"), "/owner/credentials/cred-a"],
      [() => client.vayuApi.ownerToggleModel("model-a", false), "/owner/catalog/model-a"],
      [() => client.vayuApi.ownerUpdateBudget({ monthly_limit_usd: 20 }), "/owner/budget"],
      [() => client.vayuApi.ownerGetCatalog(), "/owner/catalog"],
      [() => client.vayuApi.ownerGetUsage(), "/owner/usage"],
      [() => client.vayuApi.ownerGetAudit(), "/owner/audit"],
    ];
    for (const [start, path] of calls) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        assert.equal(new URL(url).pathname, path);
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "an owner mutation error does not expose a secret just sent"() {
    const token = "session-token-owner-mut";
    const added = "sk-live-not-hex-secret-value";
    const rotated = "sk-rotate-not-hex-secret-value";
    client.adoptSession(token);
    globalThis.fetch = async (url, init) => {
      const path = new URL(url).pathname;
      const body = String(init.body || "");
      if (path === "/owner/credentials" && init.method === "POST")
        return json({ detail: `vault rejected ${added} Bearer ${token}` }, 422);
      if (path === "/owner/credentials/cred-1" && init.method === "PUT")
        return json({ detail: `rotate rejected ${rotated} Bearer ${token}` }, 422);
      return json({ detail: `owner mutation rejected Bearer ${token} ${body}` }, 422);
    };
    await assert.rejects(
      client.vayuApi.ownerAddCredential({
        provider: "openai",
        label: "probe",
        secret_value: added,
      }),
      (err) => {
        assert.equal(err.code, 422);
        assert.doesNotMatch(err.message, new RegExp(added));
        assert.doesNotMatch(err.message, new RegExp(token));
        assert.match(err.message, /\[redacted\]/);
        return true;
      },
    );
    await assert.rejects(
      client.vayuApi.ownerRotateCredential("cred-1", {
        new_secret_value: rotated,
        expected_version: 1,
      }),
      (err) => {
        assert.equal(err.code, 422);
        assert.doesNotMatch(err.message, new RegExp(rotated));
        assert.doesNotMatch(err.message, new RegExp(token));
        assert.match(err.message, /\[redacted\]/);
        return true;
      },
    );
    for (const start of [
      () => client.vayuApi.ownerSetCredentialStatus("cred-1", "disabled"),
      () => client.vayuApi.ownerDeleteCredential("cred-1"),
      () => client.vayuApi.ownerToggleModel("model-1", false),
      () => client.vayuApi.ownerUpdateBudget({ monthly_limit_usd: 10 }),
    ]) {
      await assert.rejects(start(), (err) => {
        assert.equal(err.code, 422);
        assert.doesNotMatch(err.message, new RegExp(token));
        assert.match(err.message, /\[redacted\]/);
        return true;
      });
    }
  },

  async "task, pairing, model, and owner-impact calls after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({});
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(client.vayuApi.confirmTask("task-a", true), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.editTaskPlan("task-a", { summary: "from-a" }),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.executePlan("task-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.cancelTask("task-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.verifyTask("task-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.undoTask("task-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.createChallenge(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.getPairingLink(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.listModels(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.ownerCredentialImpact("cred-a"), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.ownerTestCredential("cred-a"), (err) => err.code === 401);
    assert.equal(called, 0);
  },

  async "task, pairing, model, and owner-impact bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/tasks/task-a/confirm": { task_id: "task-a", status: "from-a" },
      "/tasks/task-a/plan": { task_id: "task-a", status: "from-a", summary: "plan-a" },
      "/tasks/task-a/execute": { task_id: "task-a", status: "from-a", summary: "exec-a" },
      "/tasks/task-a/cancel": { task_id: "task-a", status: "from-a", summary: "cancel-a" },
      "/tasks/task-a/verify": { task_id: "task-a", status: "from-a", summary: "verify-a" },
      "/tasks/task-a/undo": { task_id: "task-a", status: "from-a", summary: "undo-a" },
      "/pairing/challenge": { challenge_id: "chal-a", code: "from-a" },
      "/pairing/link": { address: "from-a", link: "vayu://from-a" },
      "/models": [{ model_id: "from-a" }],
      "/owner/credentials/cred-a/impact": { credential_id: "cred-a", note: "from-a" },
      "/owner/credentials/cred-a/test": { ok: true, status: "from-a" },
    };
    const current = {
      "/tasks/task-a/confirm": { task_id: "task-b", status: "from-b" },
      "/tasks/task-a/plan": { task_id: "task-b", status: "from-b", summary: "plan-b" },
      "/tasks/task-a/execute": { task_id: "task-b", status: "from-b", summary: "exec-b" },
      "/tasks/task-a/cancel": { task_id: "task-b", status: "from-b", summary: "cancel-b" },
      "/tasks/task-a/verify": { task_id: "task-b", status: "from-b", summary: "verify-b" },
      "/tasks/task-a/undo": { task_id: "task-b", status: "from-b", summary: "undo-b" },
      "/pairing/challenge": { challenge_id: "chal-b", code: "from-b" },
      "/pairing/link": { address: "from-b", link: "vayu://from-b" },
      "/models": [{ model_id: "from-b" }],
      "/owner/credentials/cred-a/impact": { credential_id: "cred-b", note: "from-b" },
      "/owner/credentials/cred-a/test": { ok: true, status: "from-b" },
    };
    const calls = [
      [() => client.vayuApi.confirmTask("task-a", false), "/tasks/task-a/confirm"],
      [() => client.vayuApi.editTaskPlan("task-a", { summary: "from-b" }), "/tasks/task-a/plan"],
      [() => client.vayuApi.executePlan("task-a"), "/tasks/task-a/execute"],
      [() => client.vayuApi.cancelTask("task-a"), "/tasks/task-a/cancel"],
      [() => client.vayuApi.verifyTask("task-a"), "/tasks/task-a/verify"],
      [() => client.vayuApi.undoTask("task-a"), "/tasks/task-a/undo"],
      [() => client.vayuApi.createChallenge(60), "/pairing/challenge"],
      [() => client.vayuApi.getPairingLink(), "/pairing/link"],
      [() => client.vayuApi.listModels(), "/models"],
      [() => client.vayuApi.ownerCredentialImpact("cred-a"), "/owner/credentials/cred-a/impact"],
      [() => client.vayuApi.ownerTestCredential("cred-a"), "/owner/credentials/cred-a/test"],
    ];
    for (const [start, path] of calls) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        assert.equal(new URL(url).pathname, path);
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "research, transcribe, version, session, and logout calls after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({});
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(
      client.vayuApi.researchQuery({ query: "from-a" }),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.researchProviders(), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.researchFetchUrl("https://example.com/from-a"),
      (err) => err.code === 401,
    );
    await assert.rejects(
      client.vayuApi.researchUpdateSources("res-a", { pin_ids: ["src-a"] }),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.cancelResearch("res-a"), (err) => err.code === 401);
    await assert.rejects(
      client.vayuApi.transcribe("en", new Blob(["wav"]), new AbortController().signal),
      (err) => err.code === 401,
    );
    await assert.rejects(client.vayuApi.getVersion(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.getSessionMe(), (err) => err.code === 401);
    await assert.rejects(client.vayuApi.logout(), (err) => err.code === 401);
    assert.equal(called, 0);
    assert.equal(client.sessionAccount(), null);
  },

  async "research, transcribe, version, session, and logout bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/research/query": { research_id: "res-a", status: "from-a" },
      "/research/providers": { providers: [{ id: "from-a" }] },
      "/research/fetch-url": { url: "https://example.com/from-a", text: "from-a" },
      "/research/res-a/sources": { research_id: "res-a", status: "from-a" },
      "/research/res-a/cancel": { research_id: "res-a", status: "from-a" },
      "/voice/transcribe": { text: "from-a" },
      "/version": { api_version: "from-a", compatible: true },
      "/session/me": { account_id: "alpha", principal_id: "from-a" },
      "/pairing": { ok: true, note: "from-a" },
    };
    const current = {
      "/research/query": { research_id: "res-b", status: "from-b" },
      "/research/providers": { providers: [{ id: "from-b" }] },
      "/research/fetch-url": { url: "https://example.com/from-b", text: "from-b" },
      "/research/res-a/sources": { research_id: "res-b", status: "from-b" },
      "/research/res-a/cancel": { research_id: "res-b", status: "from-b" },
      "/voice/transcribe": { text: "from-b" },
      "/version": { api_version: "from-b", compatible: true },
      "/session/me": { account_id: "beta", principal_id: "from-b" },
    };
    const wav = new Blob(["wav"]);
    const calls = [
      [() => client.vayuApi.researchQuery({ query: "from-b" }), "/research/query"],
      [() => client.vayuApi.researchProviders(), "/research/providers"],
      [() => client.vayuApi.researchFetchUrl("https://example.com/from-b"), "/research/fetch-url"],
      [() => client.vayuApi.researchUpdateSources("res-a", { exclude_ids: ["src-b"] }), "/research/res-a/sources"],
      [() => client.vayuApi.cancelResearch("res-a"), "/research/res-a/cancel"],
      [
        () => client.vayuApi.transcribe("en", wav, new AbortController().signal),
        "/voice/transcribe",
      ],
      [() => client.vayuApi.getVersion(), "/version"],
      [() => client.vayuApi.getSessionMe(), "/session/me"],
    ];
    for (const [start, path] of calls) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        assert.equal(new URL(url).pathname, path);
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      if (path === "/voice/transcribe") assert.deepEqual(await start(), { text: current[path].text, language: "" });
      else assert.deepEqual(await start(), current[path]);
    }
    const wait = deferred();
    globalThis.fetch = async (_url, init) => {
      if (String(init.headers.Authorization).includes("token-a"))
        return { ok: true, status: 200, json: () => wait.promise };
      return json([]);
    };
    client.adoptSession("token-a");
    const loggingOut = client.vayuApi.logout();
    await Promise.resolve();
    client.adoptSession("token-b");
    wait.resolve(late["/pairing"]);
    await loggingOut;
    assert.equal(client.sessionToken(), "token-b");
    assert.equal(client.sessionActive(), true);
  },

  async "a late getSessionMe body does not bind the next account"() {
    const wait = deferred();
    globalThis.fetch = async (_url, init) => {
      if (String(init.headers.Authorization).includes("token-a"))
        return { ok: true, status: 200, json: () => wait.promise };
      return json({
        principal_id: "p-b",
        account_id: "beta",
        role: "owner",
        scopes: [],
        device_id: "d-b",
        reauth_fresh: true,
        reauth_expires_in: 60,
      });
    };
    client.adoptSession("token-a");
    const pending = client.vayuApi.getSessionMe();
    await Promise.resolve();
    client.adoptSession("token-b");
    wait.resolve({
      principal_id: "p-a",
      account_id: "alpha",
      role: "owner",
      scopes: [],
      device_id: "d-a",
      reauth_fresh: true,
      reauth_expires_in: 60,
    });
    await assert.rejects(pending, (err) => err.name === "AbortError");
    assert.equal(client.sessionToken(), "token-b");
    assert.equal(client.sessionAccount(), null);
    const me = await client.vayuApi.getSessionMe();
    assert.equal(me.account_id, "beta");
    assert.equal(client.sessionAccount(), "beta");
  },

  async "owner add, rotate, reauth, and stream calls after sign-out fail closed and do not call the engine"() {
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({});
    };
    client.adoptSession("token-a");
    client.endSession();
    await assert.rejects(
      client.vayuApi.ownerAddCredential({
        provider: "openai",
        label: "probe",
        secret_value: "sk-add-not-hex-secret-value",
      }),
      (err) => err.code === 401,
    );
    await assert.rejects(
      client.vayuApi.ownerRotateCredential("cred-a", {
        new_secret_value: "sk-rotate-not-hex-secret-value",
        expected_version: 1,
      }),
      (err) => err.code === 401,
    );
    await assert.rejects(
      client.vayuApi.ownerReauth("owner-reauth-not-hex-value"),
      (err) => err.code === 401,
    );
    await assert.rejects(
      client.stream("from-a", "idemp-a", new AbortController().signal, () => {}),
      (err) => err.code === 401,
    );
    assert.equal(called, 0);
  },

  async "owner add, rotate, and reauth bodies that arrive after a newer sign-in are discarded"() {
    const late = {
      "/owner/credentials": { credential_id: "cred-a", label: "from-a" },
      "/owner/credentials/cred-a": { credential_id: "cred-a", version: 1, label: "from-a" },
      "/owner/reauth": { reauth_fresh: true, reauth_expires_in: 1, note: "from-a" },
    };
    const current = {
      "/owner/credentials": { credential_id: "cred-b", label: "from-b" },
      "/owner/credentials/cred-a": { credential_id: "cred-b", version: 2, label: "from-b" },
      "/owner/reauth": { reauth_fresh: true, reauth_expires_in: 60, note: "from-b" },
    };
    const calls = [
      [
        () =>
          client.vayuApi.ownerAddCredential({
            provider: "openai",
            label: "from-b",
            secret_value: "sk-add-b-not-hex-secret-value",
          }),
        "/owner/credentials",
      ],
      [
        () =>
          client.vayuApi.ownerRotateCredential("cred-a", {
            new_secret_value: "sk-rotate-b-not-hex-secret-value",
            expected_version: 2,
          }),
        "/owner/credentials/cred-a",
      ],
      [() => client.vayuApi.ownerReauth("owner-reauth-b-not-hex-value"), "/owner/reauth"],
    ];
    for (const [start, path] of calls) {
      const wait = deferred();
      globalThis.fetch = async (url, init) => {
        if (String(init.headers.Authorization).includes("token-a"))
          return { ok: true, status: 200, json: () => wait.promise };
        assert.equal(new URL(url).pathname, path);
        return json(current[path]);
      };
      client.adoptSession("token-a");
      const pending = start();
      await Promise.resolve();
      client.adoptSession("token-b");
      wait.resolve(late[path]);
      await assert.rejects(pending, (err) => err.name === "AbortError");
      assert.equal(client.sessionToken(), "token-b");
      assert.deepEqual(await start(), current[path]);
    }
  },

  async "a late stream result does not become the next sign-in's task"() {
    const wait = deferred();
    const phases = [];
    globalThis.fetch = async (url, init) => {
      assert.equal(new URL(url).pathname, "/commands/stream");
      if (String(init.headers.Authorization).includes("token-a")) {
        const encoder = new TextEncoder();
        return {
          ok: true,
          status: 200,
          body: new ReadableStream({
            async start(controller) {
              const lines = await wait.promise;
              for (const line of lines) controller.enqueue(encoder.encode(JSON.stringify(line) + "\n"));
              controller.close();
            },
          }),
        };
      }
      return ndjson([{ task: task("b1", "beta") }]);
    };
    client.adoptSession("token-a");
    const pending = client.stream("from-a", "idemp-a", new AbortController().signal, (phase) => {
      phases.push(phase);
    });
    await Promise.resolve();
    client.adoptSession("token-b");
    wait.resolve([{ phase: "from-a" }, { task: task("a1", "alpha") }]);
    await assert.rejects(pending, (err) => err.name === "AbortError");
    assert.equal(client.sessionToken(), "token-b");
    assert.deepEqual(phases, []);
    const current = await client.stream("from-b", "idemp-b", new AbortController().signal, () => {});
    assert.equal(current.task.task_id, "b1");
    assert.equal(current.task.account_id, "beta");
  },

  async "adoptSession and pair reject whitespace and overlong tokens"() {
    const spaced = "token with space";
    const overlong = "a".repeat(257);
    const exact = "b".repeat(256);
    let called = 0;
    globalThis.fetch = async () => {
      called += 1;
      return json({ token: "token-from-engine" });
    };
    assert.throws(() => client.adoptSession(spaced), (err) => err.code === 401);
    assert.throws(() => client.adoptSession(overlong), (err) => err.code === 401);
    await assert.rejects(client.pair(spaced), (err) => err.code === 401);
    await assert.rejects(client.pair(overlong), (err) => err.code === 401);
    assert.equal(called, 0);
    client.adoptSession(exact);
    assert.equal(client.sessionToken(), exact);
    assert.equal(client.sessionActive(), true);
  },

  async "a rejected adoption does not replace a live session or clear its conversation"() {
    const ids = [];
    globalThis.fetch = async (_url, init) => {
      ids.push(JSON.parse(String(init.body)).session_id);
      return ndjson([{ task: task("a1", "alpha") }]);
    };
    client.adoptSession("token-a");
    await client.stream("from-a", "idemp-a", new AbortController().signal, () => {});
    assert.throws(() => client.adoptSession("token with space"), (err) => err.code === 401);
    assert.throws(() => client.adoptSession("c".repeat(257)), (err) => err.code === 401);
    assert.equal(client.sessionToken(), "token-a");
    assert.equal(client.sessionActive(), true);
    await client.stream("still-a", "idemp-a2", new AbortController().signal, () => {});
    assert.equal(ids.length, 2);
    assert.equal(ids[0], ids[1]);
  },

  async "a rejected pair does not sign out a live session or clear its conversation"() {
    const ids = [];
    let called = 0;
    globalThis.fetch = async (url, init) => {
      called += 1;
      if (new URL(url).pathname === "/commands/stream") {
        ids.push(JSON.parse(String(init.body)).session_id);
        return ndjson([{ task: task("a1", "alpha") }]);
      }
      return json({ token: "token-from-pair" });
    };
    client.adoptSession("token-a");
    await client.stream("from-a", "idemp-a", new AbortController().signal, () => {});
    await assert.rejects(client.pair("token with space"), (err) => err.code === 401);
    await assert.rejects(client.pair("d".repeat(257)), (err) => err.code === 401);
    assert.equal(called, 1);
    assert.equal(client.sessionToken(), "token-a");
    assert.equal(client.sessionActive(), true);
    await client.stream("still-a", "idemp-a2", new AbortController().signal, () => {});
    assert.equal(ids.length, 2);
    assert.equal(ids[0], ids[1]);
    await client.pair("pair-key-b");
    assert.equal(client.sessionToken(), "token-from-pair");
    assert.equal(client.sessionActive(), true);
    await client.stream("from-b", "idemp-b", new AbortController().signal, () => {});
    assert.equal(ids.length, 3);
    assert.notEqual(ids[2], ids[0]);
  },

  async "a rejected pair token leaves the previous live session and conversation"() {
    const ids = [];
    const wait = deferred();
    globalThis.fetch = async (url, init) => {
      const path = new URL(url).pathname;
      if (path === "/commands/stream") {
        ids.push(JSON.parse(String(init.body)).session_id);
        return ndjson([{ task: task("a1", "alpha") }]);
      }
      if (path === "/tasks") return { ok: true, status: 200, json: () => wait.promise };
      if (path === "/session/me")
        return json({
          principal_id: "p-a",
          account_id: "alpha",
          role: "owner",
          scopes: [],
          device_id: "d-a",
          reauth_fresh: true,
          reauth_expires_in: 60,
        });
      const key = String(init.headers.Authorization);
      if (key.includes("pair-key-space")) return json({ token: "token with space" });
      if (key.includes("pair-key-long")) return json({ token: "e".repeat(257) });
      if (key.includes("pair-key-empty")) return json({ token: "" });
      return json({ token: "token-from-pair" });
    };
    client.adoptSession("token-a");
    await client.vayuApi.getSessionMe();
    await client.stream("from-a", "idemp-a", new AbortController().signal, () => {});
    const epoch = client.sessionEpoch();
    const pending = client.vayuApi.listTasks();
    await Promise.resolve();
    await assert.rejects(client.pair("pair-key-space"), (err) => err.code === 401);
    await assert.rejects(client.pair("pair-key-long"), (err) => err.code === 401);
    await assert.rejects(client.pair("pair-key-empty"), (err) => err.code === 401);
    assert.equal(client.sessionToken(), "token-a");
    assert.equal(client.sessionActive(), true);
    assert.equal(client.sessionAccount(), "alpha");
    assert.equal(client.sessionEpoch(), epoch);
    wait.resolve([task("a1", "alpha")]);
    assert.equal((await pending)[0].task_id, "a1");
    await client.stream("still-a", "idemp-a2", new AbortController().signal, () => {});
    assert.equal(ids.length, 2);
    assert.equal(ids[0], ids[1]);
    client.endSession();
    await assert.rejects(client.pair("pair-key-space"), (err) => err.code === 401);
    assert.equal(client.sessionToken(), "");
    assert.equal(client.sessionActive(), false);
    client.adoptSession("token-a");
    await client.pair("pair-key-b");
    assert.equal(client.sessionToken(), "token-from-pair");
    await client.stream("from-b", "idemp-b", new AbortController().signal, () => {});
    assert.equal(ids.length, 3);
    assert.notEqual(ids[2], ids[0]);
  },

  async "a failed pair request leaves the previous live session, account, and conversation"() {
    const ids = [];
    globalThis.fetch = async (url, init) => {
      const path = new URL(url).pathname;
      if (path === "/commands/stream") {
        ids.push(JSON.parse(String(init.body)).session_id);
        return ndjson([{ task: task("a1", "alpha") }]);
      }
      if (path === "/session/me")
        return json({
          principal_id: "p-a",
          account_id: "alpha",
          role: "owner",
          scopes: [],
          device_id: "d-a",
          reauth_fresh: true,
          reauth_expires_in: 60,
        });
      const key = String(init.headers.Authorization);
      if (key.includes("pair-key-net")) throw new TypeError("Failed to fetch");
      if (key.includes("pair-key-engine")) return json({ detail: "Engine unavailable" }, 500);
      return json({ token: "token-from-pair" });
    };
    client.adoptSession("token-a");
    await client.vayuApi.getSessionMe();
    await client.stream("from-a", "idemp-a", new AbortController().signal, () => {});
    const epoch = client.sessionEpoch();
    await assert.rejects(client.pair("pair-key-net"), (err) => err instanceof TypeError);
    await assert.rejects(client.pair("pair-key-engine"), (err) => err.code === 500);
    assert.equal(client.sessionToken(), "token-a");
    assert.equal(client.sessionActive(), true);
    assert.equal(client.sessionAccount(), "alpha");
    assert.equal(client.sessionEpoch(), epoch);
    await client.stream("still-a", "idemp-a2", new AbortController().signal, () => {});
    assert.equal(ids.length, 2);
    assert.equal(ids[0], ids[1]);
    await client.pair("pair-key-b");
    assert.equal(client.sessionToken(), "token-from-pair");
    await client.stream("from-b", "idemp-b", new AbortController().signal, () => {});
    assert.equal(ids.length, 3);
    assert.notEqual(ids[2], ids[0]);
  },

  async "a GET retry after the session changes does not use the next sign-in"() {
    const seen = [];
    globalThis.fetch = async (_url, init) => {
      seen.push(init.headers.Authorization);
      if (init.headers.Authorization === "Bearer token-a") {
        client.endSession();
        client.adoptSession("token-b");
        throw new TypeError("Failed to fetch");
      }
      return json([{ task_id: "from-b" }]);
    };
    client.adoptSession("token-a");
    await assert.rejects(client.vayuApi.listTasks());
    assert.deepEqual(seen, ["Bearer token-a"]);
    assert.equal(client.sessionToken(), "token-b");
  },

  async "engine errors redact bearer tokens and pairing-shaped secrets"() {
    const token = "session-token-value";
    const shaped = "a".repeat(64);
    globalThis.fetch = async () =>
      json({ detail: `leak Bearer ${token} and ${shaped}` }, 500);
    client.adoptSession(token);
    await assert.rejects(client.vayuApi.listTasks(), (err) => {
      assert.equal(err.code, 500);
      assert.doesNotMatch(err.message, new RegExp(token));
      assert.doesNotMatch(err.message, new RegExp(shaped));
      assert.match(err.message, /\[redacted\]/);
      return true;
    });
  },

  async "the session credential is sent and is not left empty after sign-in"() {
    let auth = "";
    globalThis.fetch = async (_url, init) => {
      auth = init.headers.Authorization;
      return json([]);
    };
    client.adoptSession("token-a");
    await client.vayuApi.listTasks();
    assert.equal(auth, "Bearer token-a");
  },

  async "listed and answered keep one account's tasks"() {
    const first = session.listed(session.NO_WORK, [task("a1", "alpha")]);
    assert.equal(first.account, "alpha");
    const foreign = session.listed(first, [task("b1", "beta")]);
    assert.equal(foreign.account, "alpha");
    assert.deepEqual(
      foreign.tasks.map((item) => item.task_id),
      ["a1"],
    );
    const kept = session.answered(first, task("b1", "beta"));
    assert.deepEqual(
      kept.tasks.map((item) => item.task_id),
      ["a1"],
    );
  },

  async "a late logout cannot clear a newer sign-in"() {
    let release;
    const held = new Promise((done) => {
      release = done;
    });
    globalThis.fetch = async (url, init) => {
      const path = new URL(url).pathname;
      if (path === "/pairing" && init.method === "DELETE") {
        await held;
        return json({ ok: true });
      }
      if (path === "/pair") return json({ token: "token-b" });
      return json([]);
    };
    client.adoptSession("token-a");
    const loggingOut = client.vayuApi.logout();
    await Promise.resolve();
    await client.pair("pair-key-b");
    release();
    await loggingOut;
    assert.equal(client.sessionToken(), "token-b");
    assert.equal(client.sessionActive(), true);
  },

  async "a mixed-account task list is not shown"() {
    const mixed = session.listed(session.NO_WORK, [task("a1", "alpha"), task("b1", "beta")]);
    assert.equal(mixed.tasks.length, 0);
    const first = session.listed(session.NO_WORK, [task("a1", "alpha")]);
    const kept = session.listed(first, [task("a1", "alpha"), task("b1", "beta")]);
    assert.deepEqual(
      kept.tasks.map((item) => item.task_id),
      ["a1"],
    );
    assert.equal(kept.account, "alpha");
  },

  async "a later list from another account is ignored"() {
    const first = session.listed(session.NO_WORK, [task("a1", "alpha")]);
    const ignored = session.listed(first, [task("b1", "beta")]);
    assert.equal(ignored.account, "alpha");
    assert.deepEqual(
      ignored.tasks.map((item) => item.task_id),
      ["a1"],
    );
    const unlabeled = session.listed(session.NO_WORK, [
      { task_id: "u1", status: "completed", steps: [], summary: "u" },
      task("a1", "alpha"),
      task("b1", "beta"),
    ]);
    assert.equal(unlabeled.tasks.length, 0);
  },

  async "an empty first list cannot bind a later foreign account"() {
    globalThis.fetch = async (url) => {
      if (new URL(url).pathname === "/session/me")
        return json({
          principal_id: "p",
          account_id: "alpha",
          role: "owner",
          scopes: [],
          device_id: "d",
          reauth_fresh: true,
          reauth_expires_in: 60,
        });
      return json([]);
    };
    client.adoptSession("token-a");
    await client.vayuApi.getSessionMe();
    const empty = session.listed(session.NO_WORK, []);
    assert.equal(empty.account, "alpha");
    const foreign = session.listed(empty, [task("b1", "beta")]);
    assert.equal(foreign.account, "alpha");
    assert.equal(foreign.tasks.length, 0);
    const own = session.listed(empty, [task("a1", "alpha")]);
    assert.equal(own.account, "alpha");
    assert.deepEqual(
      own.tasks.map((item) => item.task_id),
      ["a1"],
    );
    const unlabeled = session.listed(session.NO_WORK, [
      { task_id: "u1", status: "completed", steps: [], summary: "u" },
    ]);
    const later = session.listed(unlabeled, [task("b1", "beta")]);
    assert.equal(later.account, "alpha");
    assert.deepEqual(
      later.tasks.map((item) => item.task_id),
      ["u1"],
    );
    const firstForeign = session.listed(session.NO_WORK, [task("b1", "beta")]);
    assert.equal(firstForeign.account, "alpha");
    assert.equal(firstForeign.tasks.length, 0);
    const answered = session.answered(empty, task("b1", "beta"));
    assert.equal(answered.tasks.length, 0);
    const accepted = session.answered(empty, task("a1", "alpha"));
    assert.deepEqual(
      accepted.tasks.map((item) => item.task_id),
      ["a1"],
    );
  },

  async "owner reauth and vault errors redact secrets sent in the request"() {
    const pairing = "owner-pairing-key-not-hex-value";
    const added = "sk-live-not-hex-secret-value";
    const rotated = "sk-rotate-not-hex-secret-value";
    client.adoptSession("session-token-value");
    globalThis.fetch = async (url) => {
      const path = new URL(url).pathname;
      if (path === "/owner/reauth") return json({ detail: `failed for ${pairing}` }, 500);
      if (path === "/owner/credentials") return json({ detail: `vault rejected ${added}` }, 422);
      return json({ detail: `rotate rejected ${rotated}` }, 422);
    };
    await assert.rejects(client.vayuApi.ownerReauth(pairing), (err) => {
      assert.doesNotMatch(err.message, new RegExp(pairing));
      assert.match(err.message, /\[redacted\]/);
      return true;
    });
    await assert.rejects(
      client.vayuApi.ownerAddCredential({
        provider: "openai",
        label: "probe",
        secret_value: added,
      }),
      (err) => {
        assert.doesNotMatch(err.message, new RegExp(added));
        assert.match(err.message, /\[redacted\]/);
        return true;
      },
    );
    await assert.rejects(
      client.vayuApi.ownerRotateCredential("cred-1", {
        new_secret_value: rotated,
        expected_version: 1,
      }),
      (err) => {
        assert.doesNotMatch(err.message, new RegExp(rotated));
        assert.match(err.message, /\[redacted\]/);
        return true;
      },
    );
  },

  async "authorization helper fails closed without a session token"() {
    client.endSession();
    assert.throws(() => client.sessionAuthorization(), (err) => err.code === 401);
    client.adoptSession("token-a");
    assert.equal(client.sessionAuthorization(), "Bearer token-a");
  },

  async "a late session clear cannot wipe a newer saved sign-in"() {
    store = "token-a";
    let release;
    holdClear = new Promise((done) => {
      release = done;
    });
    const clearing = native.pc.sessionClear();
    await Promise.resolve();
    client.adoptSession("token-b");
    const saving = native.pc.sessionSave("token-b");
    release();
    holdClear = null;
    await clearing;
    await saving;
    assert.equal(store, "token-b");
    assert.equal(await native.pc.sessionLoad(), "token-b");
  },

  async "a late session save cannot restore a signed-out token"() {
    client.adoptSession("token-a");
    store = null;
    let release;
    holdSave = new Promise((done) => {
      release = done;
    });
    const saving = native.pc.sessionSave("token-a");
    await Promise.resolve();
    client.endSession();
    const clearing = native.pc.sessionClear();
    release();
    holdSave = null;
    await saving;
    await clearing;
    assert.equal(store, null);
    assert.equal(await native.pc.sessionLoad(), null);
  },
};

let failed = 0;
try {
  for (const [name, run] of Object.entries(cases)) {
    client.endSession();
    try {
      await run();
      console.log("ok  ", name);
    } catch (e) {
      failed++;
      console.log("FAIL", name, "\n     ", String(e && e.message ? e.message : e).split("\n").slice(0, 3).join(" "));
    }
  }
} finally {
  await server.close();
}
process.exit(failed ? 1 : 0);
