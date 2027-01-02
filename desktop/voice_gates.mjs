// Run from desktop. Stand-in Edge checks for desktop voice gates. No real microphone.
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { createServer } from "vite";

const EDGE =
  process.env.CHROME ||
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const ENGINE = "http://127.0.0.1:8420";
const CORS = {
  "access-control-allow-origin": "*",
  "access-control-allow-headers": "*",
  "access-control-allow-methods": "*",
};

const server = await createServer({
  server: { host: "127.0.0.1", port: 5196, strictPort: true },
  logLevel: "error",
});
await server.listen();
const origin = server.resolvedUrls.local[0];
const browser = await chromium.launch({
  executablePath: EDGE,
  headless: true,
  args: ["--autoplay-policy=no-user-gesture-required"],
});

async function stubEngine(page, extra = {}) {
  await page.route(ENGINE + "/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    if (req.method() === "OPTIONS")
      return route.fulfill({ status: 204, headers: CORS });
    let body = {};
    if (path === "/pair") body = { token: "token-a" };
    else if (path === "/capabilities")
      body = { modes: [], tools: [], speech_languages: extra.speech || [] };
    else if (path === "/permissions")
      body = extra.permissions ?? [
        {
          permission_id: "voice.microphone",
          title: "Microphone",
          description: "",
          scope: "",
          granted: true,
        },
      ];
    else if (path === "/session/me")
      body = { account_id: "a", role: "owner", scopes: [] };
    else if (path === "/tasks") body = extra.tasks || [];
    else if (["/reminders", "/audit", "/devices"].includes(path)) body = [];
    else if (path === "/memory")
      body = {
        preferences: [],
        contacts: [],
        projects: [],
        routines: [],
        memory_enabled: true,
      };
    else if (path === "/voice/transcribe") {
      extra.uploads = (extra.uploads || 0) + 1;
      extra.language = new URL(req.url()).searchParams.get("language");
      if (extra.holdTranscribe) await extra.holdTranscribe;
      if (extra.failTranscribe) {
        return route.fulfill({
          status: extra.failTranscribe,
          headers: CORS,
          contentType: "application/json",
          body: JSON.stringify({ detail: extra.failDetail || "recognizer crashed" }),
        });
      }
      body = { text: extra.transcript || "engine speech" };
    } else if (path === "/pairing" && req.method() === "DELETE") body = { ok: true };
    else if (path === "/research/providers")
      body = extra.researchCaps || {
        general_web_search_enabled: false,
        active_scope: "encyclopedia_only",
        limitation_notice: null,
        presets: {},
        providers: [],
      };
    else if (path === "/research/query") {
      extra.researchQueries = (extra.researchQueries || 0) + 1;
      extra.researchAuth = req.headers()["authorization"] || "";
      extra.researchAuths = extra.researchAuths || [];
      extra.researchAuths.push(extra.researchAuth);
      extra.researchAborted = false;
      req.signal?.addEventListener?.("abort", () => {
        extra.researchAborted = true;
      });
      if (extra.failResearch) {
        return route.fulfill({
          status: extra.failResearch,
          headers: CORS,
          contentType: "application/json",
          body: JSON.stringify({
            detail: extra.failResearchDetail ?? "research failed",
          }),
        });
      }
      if (extra.holdResearch) await extra.holdResearch;
      body = extra.researchResult || {
        research_id: "res_" + extra.researchQueries,
        query: "stub",
        source_mode: "live_wikipedia",
        status: "completed",
        filters: { domain: "", freshness_days: null },
        answer: {
          text: extra.researchAnswer || "stub research answer",
          grounded: true,
          claim_verification: { verified_numbers: [], unverified_numbers: [] },
        },
        evidence: [],
        conflict_detected: false,
        injection_quarantined_count: 0,
        retrieved_at: "2026-12-31T00:00:00Z",
        cached: false,
      };
    } else if (path === "/research/fetch-url") {
      extra.fetchStarted = (extra.fetchStarted || 0) + 1;
      if (extra.holdFetch) await extra.holdFetch;
      body = extra.fetchResult || {
        url: "https://docs.python.org/3/",
        title: extra.fetchTitle || "stub url title",
        retrieval_status: "opened",
        main_text: "stub url body",
      };
    } else if (path.startsWith("/research/") && path.endsWith("/sources")) {
      extra.sourcesStarted = (extra.sourcesStarted || 0) + 1;
      if (extra.holdSources) await extra.holdSources;
      body = extra.sourcesResult || {
        research_id: path.split("/")[2],
        query: "stub",
        source_mode: "live_wikipedia",
        status: "completed",
        filters: { domain: "", freshness_days: null },
        answer: {
          text: extra.lateSynthAnswer || "late resynthesize answer",
          grounded: true,
          claim_verification: { verified_numbers: [], unverified_numbers: [] },
        },
        evidence: [],
        conflict_detected: false,
        injection_quarantined_count: 0,
        retrieved_at: "2026-12-31T00:00:00Z",
        cached: false,
        revision_id: 2,
      };
    } else if (path.startsWith("/research/") && path.endsWith("/cancel")) {
      extra.cancelPosts = (extra.cancelPosts || 0) + 1;
      body = { research_id: path.split("/")[2], status: "cancelled" };
    }
    await route.fulfill({
      status: 200,
      headers: CORS,
      contentType: "application/json",
      body: JSON.stringify(body) + "\n",
    });
  });
}

async function installSpeech(
  page,
  { muted = false, noGum = false, deny = false, handsFree = false, devices = null } = {},
) {
  await page.addInitScript(
    ({ muted, noGum, deny, handsFree, devices }) => {
      class FakeRec {
        lang = "en-US";
        interimResults = true;
        onend = () => {};
        onerror = () => {};
        onresult = () => {};
        start() {
          window.__rec = this;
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
      const audio = new AudioContext();
      const dest = audio.createMediaStreamDestination();
      window.__tracks = [];
      window.__gum = [];
      window.__deviceId = devices?.[0]?.deviceId || "";
      window.__tone = () => {
        const osc = audio.createOscillator();
        const gain = audio.createGain();
        gain.gain.value = 0.4;
        osc.frequency.value = 440;
        osc.connect(gain);
        gain.connect(dest);
        osc.start();
        window.__osc = osc;
      };
      window.__silence = () => {
        window.__osc?.stop();
        window.__osc = null;
      };
      if (devices) {
        navigator.mediaDevices.enumerateDevices = async () =>
          devices.map((d) => ({ ...d, groupId: "g", toJSON() { return this; } }));
      }
      if (noGum) {
        Object.defineProperty(navigator, "mediaDevices", {
          configurable: true,
          value: undefined,
        });
      } else if (deny) {
        navigator.mediaDevices.getUserMedia = async () => {
          throw new DOMException("denied", "NotAllowedError");
        };
      } else {
        navigator.mediaDevices.getUserMedia = async (constraints) => {
          const wanted = constraints?.audio?.deviceId?.exact || "";
          window.__gum.push(wanted || "default");
          if (wanted && window.__deviceId && wanted !== window.__deviceId) {
            throw new DOMException("missing", "NotFoundError");
          }
          const stream = dest.stream.clone();
          stream.getAudioTracks().forEach((t) => window.__tracks.push(t));
          return stream;
        };
      }
      localStorage.setItem(
        "vayu.settings.v1",
        JSON.stringify({
          version: 1,
          onboardingCompleted: true,
          micMuted: muted,
          voiceMode: handsFree ? "hands_free" : "push_to_talk",
          handsFreeConsented: !!handsFree,
        }),
      );
    },
    { muted, noGum, deny, handsFree, devices },
  );
}

async function pair(page) {
  await page.goto(origin);
  await page.getByLabel("Pairing key").fill("key-a");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  await page.getByLabel("Command", { exact: true }).waitFor();
}

const context = await browser.newContext({ permissions: ["microphone"] });
// These cases drive the stand-in SpeechRecognition object. A restored
// english.tar.gz makes the product load local speech instead, and the
// stand-in never starts. Hide that optional file from this suite only.
await context.route("**/english.tar.gz", (route) =>
  route.fulfill({ status: 404, body: "missing" }),
);
const passed = [];

try {
  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { muted: true });
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep this typed draft");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), "keep this typed draft");
    assert.match(await page.getByRole("alert").innerText(), /muted/i);
    passed.push("muted dictate keeps typed draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { noGum: true });
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("typed because no mic api");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed because no mic api",
    );
    assert.match(await page.getByRole("alert").innerText(), /keyboard|type/i);
    passed.push("missing microphone API keeps typed draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { deny: true });
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("typed before denial");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /denied/i);
    assert.equal(await page.locator("canvas").count(), 0);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed before denial",
    );
    await page.getByLabel("Command", { exact: true }).fill("Write note typed fallback");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "Write note typed fallback",
    );
    passed.push("denial keeps typed fallback");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => {
      if (/Replace the current draft/i.test(d.message())) void d.accept();
      else void d.dismiss();
    });
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep after decline");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.waitForTimeout(400);
    assert.equal(await page.evaluate(() => window.__tracks.length), 0);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "keep after decline",
    );
    passed.push("declined cloud recording keeps typed draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, {
      permissions: [
        {
          permission_id: "voice.microphone",
          title: "Microphone",
          description: "",
          scope: "",
          granted: false,
        },
      ],
    });
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /Microphone/i);
    await page.getByLabel("Command", { exact: true }).fill("typed without grant");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed without grant",
    );
    passed.push("ungranted microphone keeps typed fallback");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    assert.equal(await page.locator("h1").first().innerText(), "Listening");
    assert.equal(
      await page.locator('canvas[aria-label="Live microphone activity"]').count(),
      1,
    );
    await page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "partial speech" }], { isFinal: false })],
      });
    });
    await page.waitForTimeout(80);
    await page.getByLabel("Command", { exact: true }).fill("typed during capture");
    await page.evaluate(() => {
      window.__rec?.onresult({
        results: [Object.assign([{ transcript: "late after typing" }], { isFinal: true })],
      });
    });
    await page.waitForTimeout(80);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed during capture",
    );
    passed.push("typed edit during capture stays");

    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => window.__tracks.forEach((t) => t.stop()));
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /disconnected|revoked|stopped/i);
    assert.notEqual(await page.locator("h1").first().innerText(), "Listening");
    passed.push("ended tracks stop capture");

    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.waitForTimeout(120);
    assert.notEqual(await page.locator("h1").first().innerText(), "Listening");
    assert.equal(
      await page.locator('canvas[aria-label="Live microphone activity"]').count(),
      0,
    );
    passed.push("stop clears listening status");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "old session speech" }], { isFinal: false })],
      });
    });
    await page.waitForTimeout(80);
    await page.getByRole("button", { name: "Disconnect", exact: true }).click();
    await page.getByLabel("Pairing key").waitFor();
    await page.evaluate(() => {
      window.__rec?.onresult({
        results: [
          Object.assign([{ transcript: "late after disconnect" }], { isFinal: true }),
        ],
      });
    });
    await pair(page);
    assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), "");
    passed.push("late transcript after disconnect does not refill next session");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      speech: ["en"],
      holdTranscribe: hold,
      transcript: "late paired transcript",
      uploads: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Finish dictation" }).click();
    await page.getByText("Understanding", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.getByLabel("Command", { exact: true }).fill("typed after engine cancel");
    release();
    await page.waitForTimeout(400);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed after engine cancel",
    );
    passed.push("late engine transcript after cancel ignored");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { handsFree: true });
    await pair(page);
    await page.waitForTimeout(600);
    assert.equal(await page.evaluate(() => window.__gum.length), 0);
    assert.equal(await page.getByText("Listening", { exact: true }).count(), 0);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    assert.equal(await page.getByLabel("Hands-free opt-in").isChecked(), true);
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.waitForTimeout(300);
    assert.equal(await page.evaluate(() => window.__gum.length), 0);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    assert.equal(await page.evaluate(() => window.__gum.length), 1);
    passed.push("push-to-talk starts only after Dictate while wake stays off");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(40000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep silence draft");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => window.__tone());
    await page.waitForTimeout(400);
    await page.evaluate(() => window.__silence());
    await page.getByText("Listening", { exact: true }).first().waitFor({
      state: "hidden",
      timeout: 8000,
    });
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "keep silence draft",
    );
    assert.equal(
      await page.evaluate(() => window.__tracks.some((t) => t.readyState === "live")),
      false,
    );
    passed.push("silence after a stand-in tone ends capture and keeps the draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(40000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep limit draft");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("alert").waitFor({ timeout: 35000 });
    assert.match(await page.getByRole("alert").innerText(), /limit|draft/i);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "keep limit draft",
    );
    assert.equal(
      await page.evaluate(() => window.__tracks.some((t) => t.readyState === "live")),
      false,
    );
    passed.push("no-speech recording limit ends capture and keeps the draft");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    await page.getByLabel("Mute voice").check();
    await page.waitForTimeout(250);
    assert.equal(
      await page.evaluate(() => window.__tracks.some((t) => t.readyState === "live")),
      false,
    );
    passed.push("mute while listening stops capture");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await context.clearPermissions();
    await page.evaluate(() => window.__tracks.forEach((t) => t.stop()));
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /disconnected|revoked|stopped/i);
    await page.getByLabel("Command", { exact: true }).fill("typed after permission loss");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed after permission loss",
    );
    passed.push("permission loss stops capture and keeps typing");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, {
      devices: [
        { deviceId: "mic-a", kind: "audioinput", label: "Stand-in mic A" },
        { deviceId: "mic-b", kind: "audioinput", label: "Stand-in mic B" },
      ],
    });
    await pair(page);
    await page.evaluate(() => {
      window.__deviceId = "mic-a";
    });
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    await page.getByLabel("Refresh audio devices").click();
    await page.getByLabel("Microphone device").selectOption("mic-a");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    await page.evaluate(() => {
      window.__deviceId = "mic-b";
    });
    await page.getByLabel("Microphone device").selectOption("mic-b");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    const gum = await page.evaluate(() => window.__gum.slice());
    assert.equal(gum[0], "mic-a");
    assert.equal(gum.at(-1), "mic-b");
    passed.push("device replacement uses the newly selected input");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    await page.getByRole("button", { name: "Test playback" }).click();
    let sawSpeaking = false;
    for (let i = 0; i < 15; i++) {
      if (await page.evaluate(() => window.speechSynthesis?.speaking ?? false)) {
        sawSpeaking = true;
        break;
      }
      await page.waitForTimeout(50);
    }
    await page.waitForTimeout(400);
    const stillSpeaking = await page.evaluate(
      () => window.speechSynthesis?.speaking ?? false,
    );
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    assert.equal(await page.evaluate(() => window.speechSynthesis?.speaking ?? false), false);
    assert.equal(stillSpeaking, false);
    passed.push(
      sawSpeaking
        ? "playback started then interrupted; later Dictate still started capture"
        : "playback never stayed speaking; later Dictate still started capture",
    );
    await page.close();
  }

  {
    const extra = {
      speech: ["en"],
      failTranscribe: 503,
      failDetail: "recognizer crashed",
      uploads: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Command", { exact: true }).fill("keep after crash");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Finish dictation" }).click();
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /fail|crash|speech/i);
    await page.getByLabel("Command", { exact: true }).fill("typed after crash");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed after crash",
    );
    passed.push("engine crash keeps the draft editable");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      speech: ["en"],
      holdTranscribe: hold,
      transcript: "late first session",
      uploads: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Finish dictation" }).click();
    await page.getByText("Understanding", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    assert.equal(
      await page.evaluate(() => window.__tracks.filter((t) => t.readyState === "live").length),
      0,
    );
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    release();
    await page.waitForTimeout(500);
    assert.notEqual(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "late first session",
    );
    assert.equal(await page.locator("h1").first().innerText(), "Listening");
    passed.push("cancelled session transcript does not fill a later session");
    await page.close();
  }

  {
    const extra = { speech: ["en"], uploads: 0 };
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Speech language").selectOption("fr-FR");
    await page.getByLabel("Command", { exact: true }).fill("keep french draft");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.match(
      await page.getByRole("alert").innerText(),
      /speech model for this language is not installed/i,
    );
    assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), "keep french draft");
    assert.notEqual(await page.locator("h1").first().innerText(), "Listening");
    assert.equal(await page.evaluate(() => window.__tracks.length), 0);
    assert.equal(extra.uploads, 0);
    await page.getByLabel("Command", { exact: true }).fill("typed after french");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed after french",
    );
    passed.push("unavailable language keeps typed draft");
    await page.close();
  }

  {
    const extra = { speech: ["en"], uploads: 0 };
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.waitForTimeout(400);
    assert.equal(extra.uploads, 0);
    assert.equal(
      await page.evaluate(() => window.__tracks.some((t) => t.readyState === "live")),
      false,
    );
    passed.push("cancelled listen does not upload audio");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "uncertain partial" }], { isFinal: false })],
      });
    });
    await page.waitForTimeout(80);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "uncertain partial",
    );
    await page.getByLabel("Command", { exact: true }).fill("uncertain partial edited");
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "uncertain partial edited",
    );
    passed.push("uncertain partial text stays editable");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.keyboard.press("Escape");
    await page.waitForTimeout(150);
    assert.equal(await page.getByText("Listening", { exact: true }).count(), 0);
    assert.equal(
      await page.evaluate(() => window.__tracks.some((t) => t.readyState === "live")),
      false,
    );
    passed.push("Escape stops listening and releases stand-in tracks");

    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.evaluate(() => {
      window.__rec.onresult({
        results: [Object.assign([{ transcript: "partial before stop" }], { isFinal: false })],
      });
    });
    await page.waitForTimeout(80);
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.waitForTimeout(80);
    await page.evaluate(() => {
      window.__rec?.onresult({
        results: [Object.assign([{ transcript: "late after stop" }], { isFinal: true })],
      });
    });
    await page.waitForTimeout(80);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "partial before stop",
    );
    passed.push("late stand-in result after Stop does not replace the draft");
    await page.close();
  }

  {
    const cases = [
      ["en-US", "en-US", "open calendar"],
      ["en-IN", "en-IN", "open the calendar"],
      ["hi-IN", "hi-IN", "कैलेंडर खोलो"],
      ["hinglish", "hi-IN", "mera calendar open karo"],
      ["te-IN", "te-IN", "క్యాలెండర్ తెరువు"],
    ];
    for (const [value, locale, spoken] of cases) {
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      page.on("dialog", (d) => d.accept());
      await stubEngine(page);
      await installSpeech(page);
      await pair(page);
      await page.getByLabel("Speech language").selectOption(value);
      await page.getByLabel("Command", { exact: true }).fill("keep " + value + " draft");
      await page.getByRole("button", { name: "Dictate", exact: true }).click();
      await page.getByText("Listening", { exact: true }).first().waitFor();
      assert.equal(await page.evaluate(() => window.__rec.lang), locale);
      await page.evaluate((text) => {
        window.__rec.onresult({
          results: [Object.assign([{ transcript: text }], { isFinal: true })],
        });
      }, spoken);
      await page.waitForTimeout(80);
      assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), spoken);
      await page.getByLabel("Command", { exact: true }).fill(spoken + " edited");
      assert.equal(
        await page.getByLabel("Command", { exact: true }).inputValue(),
        spoken + " edited",
      );
      passed.push("stand-in " + value + " dictation stays an editable draft");
      await page.close();
    }
  }

  {
    const engineCases = [
      ["en-US", "en", "open calendar"],
      ["en-IN", "en", "open the calendar"],
      ["hi-IN", "hi", "कैलेंडर खोलो"],
      ["hinglish", "hi", "मेरा calendar open करो"],
      ["te-IN", "te", "క్యాలెండర్ తెరువు"],
    ];
    for (const [value, code, spoken] of engineCases) {
      const extra = { speech: ["en", "hi", "te"], uploads: 0, transcript: spoken };
      const page = await context.newPage();
      page.setDefaultTimeout(20000);
      page.on("dialog", (d) => d.accept());
      await stubEngine(page, extra);
      await installSpeech(page);
      await pair(page);
      await page.getByLabel("Speech language").selectOption(value);
      await page.getByRole("button", { name: "Dictate", exact: true }).click();
      await page.getByText("Listening", { exact: true }).first().waitFor();
      await page.getByRole("button", { name: "Finish dictation" }).click();
      await page.waitForFunction(
        (expected) =>
          document.querySelector('[aria-label="Command"]')?.value === expected,
        spoken,
      );
      assert.equal(extra.language, code);
      assert.equal(extra.uploads, 1);
      assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), spoken);
      passed.push("engine " + value + " dictation sends " + code + " and keeps a draft");
      await page.close();
    }
  }

  {
    const missing = [
      ["hi-IN", "keep hindi draft"],
      ["hinglish", "keep hinglish draft"],
      ["te-IN", "keep telugu draft"],
    ];
    for (const [value, draft] of missing) {
      const extra = { speech: ["en"], uploads: 0 };
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      page.on("dialog", (d) => d.accept());
      await stubEngine(page, extra);
      await installSpeech(page);
      await pair(page);
      await page.getByLabel("Speech language").selectOption(value);
      await page.getByLabel("Command", { exact: true }).fill(draft);
      await page.getByRole("button", { name: "Dictate", exact: true }).click();
      await page.getByRole("alert").waitFor();
      assert.match(
        await page.getByRole("alert").innerText(),
        /speech model for this language is not installed/i,
      );
      assert.equal(await page.getByLabel("Command", { exact: true }).inputValue(), draft);
      assert.equal(await page.evaluate(() => window.__tracks.length), 0);
      assert.equal(extra.uploads, 0);
      passed.push("missing " + value + " model keeps the typed draft");
      await page.close();
    }
  }

  {
    const extra = { speech: ["en", "hi", "te"], uploads: 0, transcript: "late hindi" };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Speech language").selectOption("hi-IN");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.waitForTimeout(400);
    assert.equal(extra.uploads, 0);
    assert.equal(
      await page.evaluate(() => window.__tracks.some((t) => t.readyState === "live")),
      false,
    );
    passed.push("cancelled Hindi listen does not upload audio");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      speech: ["en", "hi", "te"],
      holdTranscribe: hold,
      transcript: "late telugu transcript",
      uploads: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByLabel("Speech language").selectOption("te-IN");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Finish dictation" }).click();
    await page.getByText("Understanding", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.getByLabel("Command", { exact: true }).fill("typed after telugu cancel");
    release();
    await page.waitForTimeout(400);
    assert.equal(
      await page.getByLabel("Command", { exact: true }).inputValue(),
      "typed after telugu cancel",
    );
    passed.push("late Telugu engine transcript after cancel ignored");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      holdResearch: hold,
      researchAnswer: "late research answer",
      cancelPosts: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("python language");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await page.getByRole("button", { name: "Cancel", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor({
      state: "hidden",
    });
    release();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("late research answer").count(), 0);
    assert.equal(extra.cancelPosts, 0);
    assert.match(
      await page.getByRole("alert").innerText(),
      /Stopped waiting|late result/i,
    );
    passed.push("client research cancel ignores a late result and does not claim server cancel");
    await page.close();
  }

  {
    const extra = { researchAnswer: "first research answer", cancelPosts: 0 };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("first query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByText("first research answer").waitFor();
    let release;
    extra.holdResearch = new Promise((r) => {
      release = r;
    });
    extra.researchAnswer = "second late research answer";
    await page.getByLabel("Research query").fill("second query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await page.getByRole("button", { name: "Cancel", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor({
      state: "hidden",
    });
    release();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("first research answer").count(), 1);
    assert.equal(await page.getByText("second late research answer").count(), 0);
    assert.equal(extra.cancelPosts, 0);
    passed.push("cancelled second research wait keeps the earlier result");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      holdResearch: hold,
      researchAnswer: "escape late research answer",
      cancelPosts: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("escape query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor({
      state: "hidden",
    });
    release();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("escape late research answer").count(), 0);
    assert.equal(extra.cancelPosts, 0);
    passed.push("Escape stops the desktop research wait and ignores a late result");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      holdFetch: hold,
      fetchTitle: "escape late url title",
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Public HTTPS URL").fill("https://docs.python.org/3/");
    await page.getByRole("button", { name: "Read URL", exact: true }).click();
    await page.getByRole("button", { name: "Reading…", exact: true }).waitFor();
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: "Read URL", exact: true }).waitFor();
    release();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("escape late url title").count(), 0);
    passed.push("Escape stops the desktop URL read and ignores a late preview");
    await page.close();
  }

  {
    const extra = { researchAnswer: "kept research answer" };
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("kept query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByText("kept research answer").waitFor();
    await page.keyboard.press("Escape");
    await page.waitForTimeout(200);
    assert.equal(await page.getByText("kept research answer").count(), 1);
    assert.equal(
      await page.getByRole("alert").filter({ hasText: /Stopped waiting/i }).count(),
      0,
    );
    passed.push("Escape after a finished search keeps the earlier result");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      researchAnswer: "first research answer",
      holdSources: hold,
      lateSynthAnswer: "late resynthesize answer",
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("synth query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByText("first research answer").waitFor();
    await page.getByRole("button", { name: "Re-synthesize" }).click();
    for (let i = 0; i < 40 && !extra.sourcesStarted; i++) await page.waitForTimeout(50);
    assert.equal(extra.sourcesStarted, 1);
    await page.keyboard.press("Escape");
    release();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("first research answer").count(), 1);
    assert.equal(await page.getByText("late resynthesize answer").count(), 0);
    assert.match(
      await page.getByRole("alert").innerText(),
      /Stopped waiting|late result/i,
    );
    passed.push("Escape stops re-synthesize and ignores a late revision");
    await page.close();
  }

  {
    let releaseSources;
    const holdSources = new Promise((r) => {
      releaseSources = r;
    });
    let releaseResearch;
    const extra = {
      researchAnswer: "first research answer",
      holdSources,
      lateSynthAnswer: "late resynthesize answer",
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("first synth query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByText("first research answer").waitFor();
    await page.getByRole("button", { name: "Re-synthesize" }).click();
    for (let i = 0; i < 40 && !extra.sourcesStarted; i++) await page.waitForTimeout(50);
    assert.equal(extra.sourcesStarted, 1);
    extra.holdResearch = new Promise((r) => {
      releaseResearch = r;
    });
    extra.researchAnswer = "second research answer";
    await page.getByLabel("Research query").fill("second query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    releaseSources();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("late resynthesize answer").count(), 0);
    releaseResearch();
    await page.getByText("second research answer").waitFor();
    assert.equal(await page.getByText("late resynthesize answer").count(), 0);
    passed.push("a new search ignores a late re-synthesize revision");
    await page.close();
  }

  {
    const extra = { researchQueries: 0, researchAuths: [] };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.evaluate(async () => {
      const client = await import("/src/api/client.ts");
      client.endSession();
    });
    await page.getByLabel("Research query").fill("signed out query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: /Pair again/i }).waitFor();
    assert.match(
      await page.getByRole("alert").filter({ hasText: /Pair again/i }).innerText(),
      /Pair again/i,
    );
    assert.equal(extra.researchQueries, 0);
    assert.equal(
      extra.researchAuths.some((auth) => !auth || auth === "Bearer" || auth === "Bearer "),
      false,
    );
    passed.push("signed-out research search does not send an empty bearer");
    await page.close();
  }

  {
    const shaped = "a".repeat(64);
    const extra = {
      failResearch: 500,
      failResearchDetail: `leak Bearer token-a and ${shaped}`,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("redact query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: /leak|redacted|fail/i }).waitFor();
    const notice = await page
      .getByRole("alert")
      .filter({ hasText: /leak|redacted|fail/i })
      .innerText();
    assert.doesNotMatch(notice, /token-a/);
    assert.doesNotMatch(notice, new RegExp(shaped));
    assert.match(notice, /\[redacted\]/);
    passed.push("research engine errors redact bearer tokens and pairing-shaped secrets");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      holdResearch: hold,
      researchAnswer: "late signed-out research answer",
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("late session query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("button", { name: "Cancel", exact: true }).waitFor();
    await page.evaluate(async () => {
      const client = await import("/src/api/client.ts");
      client.endSession();
    });
    release();
    await page.waitForTimeout(400);
    assert.equal(await page.getByText("late signed-out research answer").count(), 0);
    passed.push("a research result after sign-out is discarded");
    await page.close();
  }

  {
    const extra = {
      tasks: [
        {
          task_id: "task_speak",
          session_id: "s",
          account_id: "a",
          mode: "ask",
          origin_device: "desktop",
          active_device: "desktop",
          raw_input: "hello",
          normalized_input: "hello",
          status: "completed",
          summary: "A spoken task summary for playback stop.",
          steps: [],
          block_category: "",
          reversible_entry_ids: [],
          created_at: "2026-12-31T00:00:00Z",
        },
      ],
    };
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await page.addInitScript(() => {
      const synth = window.speechSynthesis;
      const cancel = synth.cancel.bind(synth);
      window.__playback = { speaking: false, calls: [] };
      // Keep the real local voices so utterance.voice can be assigned.
      // Do not start audio: Edge can play without firing onstart.
      synth.speak = () => {
        window.__playback.calls.push("speak");
        window.__playback.speaking = true;
      };
      synth.cancel = () => {
        window.__playback.calls.push("cancel");
        window.__playback.speaking = false;
        cancel();
      };
    });
    await pair(page);
    await page.waitForFunction(() =>
      window.speechSynthesis
        .getVoices()
        .some((voice) => voice.localService && voice.lang.toLowerCase().startsWith("en")),
    );
    const beforeSpeak = await page.evaluate(() => window.__playback?.calls.length ?? 0);
    await page.getByRole("button", { name: "Read aloud" }).click();
    assert.equal(
      await page.evaluate(() => window.__playback?.speaking ?? false),
      true,
    );
    await page.getByRole("heading", { name: "Speaking", exact: true }).waitFor();
    await page.getByRole("button", { name: "Stop", exact: true }).click();
    await page.waitForTimeout(200);
    assert.deepEqual(
      await page.evaluate(
        (start) => (window.__playback?.calls ?? []).slice(start),
        beforeSpeak,
      ),
      ["cancel", "speak", "cancel"],
    );
    assert.equal(
      await page.evaluate(() => window.__playback?.speaking ?? false),
      false,
    );
    assert.equal(await page.getByText("Speaking", { exact: true }).count(), 0);
    passed.push("playback Stop appears while speaking and ends playback");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { muted: true });
    await pair(page);
    const english = await page.getByLabel("Speech language").locator("option").allTextContents();
    assert.ok(english.includes("English (US)"));
    assert.ok(english.includes("Quick commands · EN"));
    assert.ok(english.includes("Hinglish"));
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    const pseudo = await page.getByLabel("[Spèèch làngüàgè]").locator("option").allTextContents();
    assert.ok(pseudo.includes("[Ènglîsh (ÜS)]"));
    assert.equal(pseudo.includes("English (US)"), false);
    await page.getByRole("button", { name: "[Dîctàtè nòw]" }).click();
    await page.getByRole("alert").waitFor();
    assert.equal(
      await page.getByRole("alert").innerText(),
      "[Mîcröphönè îs mütèd în Vöîcè sèttîngs.]",
    );
    await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("ar-XA");
    await page.getByRole("button", { name: "المساعد", exact: true }).click();
    const arabic = await page.getByLabel("لغة الكلام").locator("option").allTextContents();
    assert.ok(arabic.includes("الإنجليزية (أمريكا)"));
    assert.equal(arabic.includes("English (US)"), false);
    await page.locator("button.mic").click();
    await page.getByRole("alert").waitFor();
    assert.equal(
      await page.getByRole("alert").innerText(),
      "الميكروفون مكتوم في إعدادات الصوت.",
    );
    await page.getByRole("button", { name: "الإعدادات", exact: true }).click();
    await page.getByLabel("لغة العرض").selectOption("en");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    const restored = await page.getByLabel("Speech language").locator("option").allTextContents();
    assert.ok(restored.includes("English (US)"));
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").waitFor();
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByLabel("Speech language").selectOption("hi-IN");
    assert.equal(await page.getByLabel("Speech language").inputValue(), "hi-IN");
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.match(await page.getByRole("alert").innerText(), /muted/i);
    passed.push("display locale changes speech labels and voice announcements");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, {
      devices: [
        { deviceId: "mic-a", kind: "audioinput", label: "" },
        { deviceId: "spk-a", kind: "audiooutput", label: "" },
      ],
    });
    await pair(page);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    const englishMic = await page.getByLabel("Microphone device").locator("option").allTextContents();
    assert.ok(englishMic.includes("Microphone 1"));
    await page.getByRole("button", { name: "General", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Vöîcè sèttîngs]", exact: true }).click();
    const pseudoMic = await page.getByLabel("[Mîcröphönè dèvîcè chöîcè]").locator("option").allTextContents();
    assert.ok(pseudoMic.includes("[Mîcröphönè 1]"));
    assert.equal(pseudoMic.includes("Microphone 1"), false);
    await page.getByRole("button", { name: "[Gènèràl sèttîngs]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await page.getByRole("button", { name: "Voice", exact: true }).click();
    const restoredMic = await page.getByLabel("Microphone device").locator("option").allTextContents();
    assert.ok(restoredMic.includes("Microphone 1"));
    passed.push("display locale refreshes unnamed microphone labels");
    await page.close();
  }

  {
    let release;
    const hold = new Promise((r) => {
      release = r;
    });
    const extra = {
      holdResearch: hold,
      researchResult: {
        research_id: "res_locale",
        query: "stub",
        source_mode: "live_wikipedia",
        status: "unavailable",
        filters: { domain: "", freshness_days: null },
        answer: {
          text: "unavailable research answer",
          grounded: false,
          claim_verification: { verified_numbers: [], unverified_numbers: [] },
        },
        evidence: [],
        conflict_detected: false,
        injection_quarantined_count: 0,
        retrieved_at: "2026-12-31T00:00:00Z",
        cached: false,
      },
      cancelPosts: 0,
    };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").waitFor();
    await page.getByRole("button", { name: "Read URL", exact: true }).waitFor();
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await page.getByRole("button", { name: "[Rèsèàrch (wèb)]", exact: true }).click();
    await page.getByLabel("[Rèsèàrch qüèrý]").waitFor();
    assert.equal(await page.getByLabel("Research query").count(), 0);
    await page.getByLabel("[Rèsèàrch qüèrý]").fill("locale query");
    await page.getByRole("button", { name: "[Sèàrch nöw]", exact: true }).click();
    await page.getByRole("button", { name: "[Càncèl wàît]", exact: true }).click();
    await page.getByRole("alert").waitFor();
    assert.equal(
      await page.getByRole("alert").innerText(),
      "[Stöppèd wàîtîng. À làtè rèsült wîll bè îgnörèd.]",
    );
    release();
    extra.holdResearch = null;
    await page.getByLabel("[Rèsèàrch qüèrý]").fill("unavailable query");
    await page.getByRole("button", { name: "[Sèàrch nöw]", exact: true }).click();
    await page.getByRole("alert").filter({
      hasText: "[Sèàrch prövîdèr ünàvàîlàblè. Nö fàbrîcàtèd ànswèr gènèràtèd.]",
    }).waitFor();
    await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("ar-XA");
    await page.getByRole("button", { name: "المساعد", exact: true }).click();
    await page.getByRole("group", { name: "وضع الوكيل" }).getByRole("button", { name: "بحث", exact: true }).click();
    await page.getByLabel("استعلام البحث").waitFor();
    assert.equal(await page.getByLabel("Research query").count(), 0);
    await page.getByRole("button", { name: "الإعدادات", exact: true }).click();
    await page.getByLabel("لغة العرض").selectOption("en");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").waitFor();
    await page.getByRole("button", { name: "Read URL", exact: true }).waitFor();
    assert.equal(extra.cancelPosts, 0);
    passed.push("display locale changes research labels and stop notices");
    await page.close();
  }

  {
    const extra = { researchAnswer: "locale research answer", cancelPosts: 0 };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("revision query");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByText("locale research answer").waitFor();
    await page.getByRole("button", { name: "Re-synthesize" }).click();
    await page.getByRole("alert").filter({
      hasText: "Re-synthesized answer (revision 2).",
    }).waitFor();
    assert.equal(
      await page.getByRole("alert").filter({
        hasText: "Re-synthesized answer (revision 2).",
      }).innerText(),
      "Re-synthesized answer (revision 2).",
    );
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await page.getByRole("button", { name: "[Rèsèàrch (wèb)]", exact: true }).click();
    await page.getByLabel("[Rèsèàrch qüèrý]").fill("locale revision query");
    await page.getByRole("button", { name: "[Sèàrch nöw]", exact: true }).click();
    await page.getByText("locale research answer").waitFor();
    await page.getByRole("button", { name: "[Rè-sýnthèsîzè]", exact: true }).click();
    await page.getByRole("alert").filter({
      hasText: "[Rè-sýnthèsîzèd ànswèr (rèvîsîön 2).]",
    }).waitFor();
    await page.evaluate(() => {
      const original = window.fetch.bind(window);
      window.__restoreFetch = () => {
        window.fetch = original;
      };
      window.fetch = async (input, init) => {
        const url = String(input);
        if (
          url.includes("/research/query") ||
          url.includes("/research/fetch-url") ||
          url.includes("/sources")
        )
          throw "research notice fallback";
        return original(input, init);
      };
    });
    await page.getByLabel("[Rèsèàrch qüèrý]").fill("failed locale query");
    await page.getByRole("button", { name: "[Sèàrch nöw]", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "[Rèsèàrch qüèrý fàîlèd.]" }).waitFor();
    await page.getByLabel("[Püblîc HTTPS URL]").fill("https://docs.python.org/3/");
    await page.getByRole("button", { name: "[Rèàd URL nöw]", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "[URL fètch blöckèd ör fàîlèd.]" }).waitFor();
    await page.getByRole("button", { name: "[Rè-sýnthèsîzè]", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "[Cöüld nöt rè-sýnthèsîzè.]" }).waitFor();
    await page.evaluate(() => window.__restoreFetch());
    await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").waitFor();
    assert.equal(extra.cancelPosts, 0);
    passed.push("display locale changes remaining research error notices");
    await page.close();
  }

  {
    const extra = { failResearch: 401, failResearchDetail: "unauthorized", cancelPosts: 0 };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await page.getByRole("button", { name: "[Rèsèàrch (wèb)]", exact: true }).click();
    const notices = [
      [401, "unauthorized", "[Pàîr àgàîn wîth ýöür èngînè kèý.]"],
      [426, "upgrade", "[Üpdàtè Vàÿü tö màtch thîs èngînè, thèn pàîr àgàîn.]"],
      [400, "sensitive_input", "[Thàt lööks lîkè à pàsswörd, cödè ör öthèr sècrèt, sö Vàÿü dîdn’t üsè ör sàvè ìt.]"],
      [403, "origin_denied", "[Thîs Vàÿü wîndöw îs nöt àn àllöwèd èngînè örîgîn.]"],
      [409, "session_limit", "[Thîs èngînè àlrèàdý hàs thè màxîmüm nümbèr öf sîgnèd-în sèssîöns. Dîscönnèct ànöthèr sèssîön, thèn pàîr àgàîn.]"],
    ];
    for (const [status, detail, text] of notices) {
      extra.failResearch = status;
      extra.failResearchDetail = detail;
      await page.getByLabel("[Rèsèàrch qüèrý]").fill("helper " + detail);
      await page.getByRole("button", { name: "[Sèàrch nöw]", exact: true }).click();
      await page.getByRole("alert").filter({ hasText: text }).waitFor();
      assert.equal(
        await page.getByRole("alert").filter({ hasText: text }).innerText(),
        text,
      );
    }
    await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Research", exact: true }).click();
    extra.failResearch = 401;
    extra.failResearchDetail = "unauthorized";
    await page.getByLabel("Research query").fill("english pair again");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "Pair again with your engine key." }).waitFor();
    assert.equal(extra.cancelPosts, 0);
    passed.push("display locale changes research helper errors");
    await page.close();
  }

  {
    const extra = { failResearch: 503, failResearchDetail: "", cancelPosts: 0 };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await page.getByRole("button", { name: "[Rèsèàrch (wèb)]", exact: true }).click();
    await page.getByLabel("[Rèsèàrch qüèrý]").fill("empty detail query");
    await page.getByRole("button", { name: "[Sèàrch nöw]", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "[Èngînè ünàvàîlàblè]" }).waitFor();
    assert.equal(
      await page.getByRole("alert").filter({ hasText: "[Èngînè ünàvàîlàblè]" }).innerText(),
      "[Èngînè ünàvàîlàblè]",
    );
    await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Research", exact: true }).click();
    await page.getByLabel("Research query").fill("english empty detail");
    await page.getByRole("button", { name: "Search", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "Engine unavailable" }).waitFor();
    assert.equal(
      await page.getByRole("alert").filter({ hasText: "Engine unavailable" }).innerText(),
      "Engine unavailable",
    );
    assert.equal(extra.cancelPosts, 0);
    passed.push("display locale changes the empty engine-error fallback");
    await page.close();
  }

  {
    const extra = { speech: ["en"], failTranscribe: 401, failDetail: "unauthorized" };
    const page = await context.newPage();
    page.setDefaultTimeout(20000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page, extra);
    await installSpeech(page);
    await pair(page);
    await page.getByRole("button", { name: "Settings", exact: true }).click();
    await page.getByLabel("Display language").selectOption("en-XA");
    await page.getByRole("button", { name: "[Àssîstànt wörkspàcè]", exact: true }).click();
    await page.getByRole("button", { name: "[Dîctàtè nòw]", exact: true }).click();
    await page.getByText("[Lîstènîng nöw]", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "[Fînîsh dîctàtîòn]", exact: true }).click();
    await page.getByRole("alert").filter({ hasText: "[Pàîr àgàîn wîth ýöür èngînè kèý" }).waitFor();
    assert.equal(
      await page.getByRole("alert").filter({ hasText: "[Pàîr àgàîn wîth ýöür èngînè kèý" }).innerText(),
      "[Spèèch fàîlèd: [Pàîr àgàîn wîth ýöür èngînè kèý].]",
    );
    await page.getByRole("button", { name: "[Sèttîngs & prèfèrèncès]", exact: true }).click();
    await page.getByLabel("[Dîsplày làngüàgè]").selectOption("en");
    await page.getByRole("button", { name: "Assistant", exact: true }).click();
    await page.getByRole("button", { name: "Dictate", exact: true }).click();
    await page.getByText("Listening", { exact: true }).first().waitFor();
    await page.getByRole("button", { name: "Finish dictation" }).click();
    await page.getByRole("alert").filter({ hasText: "Pair again with your engine key" }).waitFor();
    assert.equal(
      await page.getByRole("alert").filter({ hasText: "Pair again with your engine key" }).innerText(),
      "Speech failed: Pair again with your engine key.",
    );
    passed.push("display locale changes client speech-failed sentences");
    await page.close();
  }

  {
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on("dialog", (d) => d.accept());
    await stubEngine(page);
    await installSpeech(page, { handsFree: true });
    await pair(page);
    await page.waitForTimeout(400);
    assert.equal(await page.evaluate(() => window.__gum.length), 0);
    passed.push("wake stays off after language and cancel repairs");
    await page.close();
  }

  console.log(JSON.stringify({ passed: passed.length, cases: passed }));
} finally {
  await browser.close();
  await server.close();
}
