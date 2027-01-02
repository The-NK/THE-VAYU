import { invoke, isTauri } from "@tauri-apps/api/core";
import { emitTo, listen } from "@tauri-apps/api/event";
import { useEffect, useRef, useState } from "react";
import {
  ApiError,
  sessionActive,
  sessionEpoch,
  sessionToken,
  vayuApi,
  type PcJob,
  type PcReport,
} from "./api/client";
import type { OrbState } from "./components/FloatingOrb";
import { LOCALES, type DisplayLocale } from "./i18n";

export const native = isTauri();

export interface PcStatus {
  pc_id: string;
  enabled: boolean;
  supported: boolean;
  orb_visible: boolean;
  orb_on_top: boolean;
  open_key: string;
  stop_key: string;
  open_keys: string[];
  stop_keys: string[];
  key_errors: string[];
  presentation_mode?: boolean;
}
export interface PcApp {
  id: string;
  name: string;
  allowed: boolean;
}
export interface OrbView {
  paired: boolean;
  state: OrbState;
  busy: boolean;
  micActive: boolean;
  text: string;
  /** `editable` plans take a correction or a question while they wait. */
  approval: { id: string; prompt: string; note: string; editable: boolean } | null;
  choice: { task: string; prompt: string; options: Array<{ window: string; label: string }> } | null;
  undo: string | null;
  pcEnabled: boolean;
  dark: boolean;
  reducedMotion: boolean;
  textScale?: 100 | 115 | 130 | 200;
  highContrast?: boolean;
  displayLocale?: "en" | "en-XA" | "ar-XA" | "te";
}
export type OrbAction =
  | { type: "ready" | "dictate" | "stop" | "seen" }
  | { type: "send"; text: string }
  | { type: "approve" | "decline"; id: string }
  | { type: "swap" | "undo" | "dismiss"; id: string }
  | { type: "choose"; id: string; window: string };

export const pc = {
  status: () => invoke<PcStatus>("pc_status"),
  enable: (enabled: boolean) => invoke<PcStatus>("pc_enable", { enabled }),
  stop: () => invoke<void>("pc_stop"),
  apps: () => invoke<PcApp[]>("pc_apps"),
  allow: (id: string, allowed: boolean) => invoke<void>("pc_allow", { id, allowed }),
  run: ({ job_id, step_id, action, params }: PcJob, ageMs: number) =>
    invoke<PcReport>("pc_run", {
      jobId: job_id,
      stepId: step_id,
      ageMs,
      job: { action, params },
    }),
  keys: (openKey: string, stopKey: string) =>
    invoke<PcStatus>("pc_keys", { openKey, stopKey }),
  orb: (visible: boolean) => invoke<void>("orb_visible", { visible }),
  orbOnTop: (onTop: boolean) => invoke<void>("orb_on_top", { onTop }),
  orbReset: () => invoke<void>("orb_reset"),
  trayLocale: (locale: string) => invoke<void>("tray_locale", { locale }),
  sessionSave: (token: string) =>
    queueSessionWrite(async () => {
      // A save that lost the race with disconnect must not rewrite the store.
      if (!token || sessionToken() !== token) return;
      const epoch = sessionEpoch();
      await invoke<void>("session_save", { token });
      if (sessionEpoch() !== epoch || sessionToken() !== token)
        await invoke<void>("session_clear");
    }),
  sessionLoad: () => queueSessionWrite(() => invoke<string | null>("session_load")),
  sessionClear: () => queueSessionWrite(() => invoke<void>("session_clear")),
};

let sessionWrites = Promise.resolve();
function queueSessionWrite<T>(work: () => Promise<T>) {
  const next = sessionWrites.then(work, work);
  sessionWrites = next.then(
    () => undefined,
    () => undefined,
  );
  return next;
}

const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** True only while this PC poll still belongs to the sign-in that started it. */
export function pcSessionHolds(live: boolean, paired: boolean, epoch: number) {
  return live && paired && sessionActive() && sessionEpoch() === epoch;
}

async function report(jobId: string, result: PcReport, epoch: number) {
  for (let attempt = 0; attempt < 6; attempt++) {
    if (!sessionActive() || sessionEpoch() !== epoch) return;
    try {
      return await vayuApi.desktopResult(jobId, result);
    } catch (e) {
      // The engine answered, so sending the same result again can't help.
      if (e instanceof ApiError && e.code < 500 && e.code !== 429) return;
      await wait(1000 * (attempt + 1));
    }
  }
}

/** Collects approved jobs for this PC while PC control is on. */
export function usePcControl(
  paired: boolean,
  onChange: () => void,
  onNotice: (text: string) => void,
  onError: (error: unknown) => void,
  displayLocale: DisplayLocale = "en",
) {
  const [status, setStatus] = useState<PcStatus | null>(null);
  const [current, setCurrent] = useState("");
  const latest = useRef({ paired, onChange, onNotice, onError, displayLocale });
  latest.current = { paired, onChange, onNotice, onError, displayLocale };
  const polling = useRef(false);
  const running = useRef(false);
  const enabled = status?.enabled ?? false;
  const pcId = status?.pc_id;

  useEffect(() => {
    if (!native) return;
    void pc.status().then(setStatus);
    const off = listen<PcStatus>("pc-status", (e) => setStatus(e.payload));
    return () => void off.then((stop) => stop());
  }, []);

  useEffect(() => {
    if (native && enabled && !paired) void pc.enable(false).then(setStatus);
  }, [enabled, paired]);

  useEffect(() => {
    if (!native || !enabled || !paired) return;
    let live = true;
    const epoch = sessionEpoch();
    const holds = () => pcSessionHolds(live, latest.current.paired, epoch);
    const tick = async () => {
      if (polling.current || !holds()) return;
      polling.current = true;
      const asked = performance.now();
      try {
        const next = await vayuApi.desktopPoll(true, pcId);
        if (!holds()) {
          if (next.job && sessionActive() && sessionEpoch() === epoch)
            void report(
              next.job.job_id,
              {
                outcome: "stopped",
                detail: "PC control was turned off before this started.",
              },
              epoch,
            );
        } else if (!next.permitted) {
          await pc.stop().catch(() => {});
          setStatus(await pc.enable(false));
          latest.current.onNotice(
            (LOCALES[latest.current.displayLocale] || LOCALES.en).grantPcControl,
          );
        } else if (next.stop) {
          await pc.stop();
        } else if (next.job && !running.current) {
          running.current = true;
          const { job_id, action, age_ms } = next.job;
          setCurrent(action);
          // Counted from before the request, so a slow reply makes the job older, never newer.
          void pc
            .run(next.job, Math.ceil(Math.max(0, age_ms) + performance.now() - asked))
            .catch((): PcReport => ({
              outcome: "unverified",
              detail: "This PC couldn’t confirm the action. Check the PC.",
            }))
            .then((result) => (holds() ? report(job_id, result, epoch) : undefined))
            .finally(() => {
              running.current = false;
              setCurrent("");
              latest.current.onChange();
              // A multi-step command queues its next step as soon as this one is reported.
              if (holds()) void tick();
            });
        }
      } catch (e) {
        // Offline is fine: the engine expires unclaimed jobs by itself.
        if (holds()) latest.current.onError(e);
      } finally {
        polling.current = false;
      }
    };
    void tick();
    const off = listen("pc-tick", () => void tick());
    return () => {
      live = false;
      void off.then((stop) => stop());
      void pc.stop().catch(() => {});
      if (latest.current.paired) void vayuApi.desktopPoll(false).catch(() => {});
    };
  }, [enabled, paired, pcId]);

  return { status, setStatus, current };
}

/** Mirrors state to the floating window and receives its requests. */
export function useNativeOrb(view: OrbView, onAction: (action: OrbAction) => void) {
  const latest = useRef({ view, onAction });
  latest.current = { view, onAction };
  const key = JSON.stringify(view);
  useEffect(() => {
    if (native) void emitTo("orb", "orb-view", latest.current.view);
  }, [key]);
  useEffect(() => {
    if (!native) return;
    const off = listen<OrbAction>("orb-action", (e) => {
      if (e.payload.type === "ready") void emitTo("orb", "orb-view", latest.current.view);
      else if (latest.current.view.paired) latest.current.onAction(e.payload);
    });
    // The orb may have asked before this listener existed.
    void off.then(() => emitTo("orb", "orb-view", latest.current.view));
    return () => void off.then((stop) => stop());
  }, []);
}
