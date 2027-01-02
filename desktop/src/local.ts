import { Model } from "vosk-browser";
import { FrameRing, readCaptureFrame } from "./captureFrames";
import { activateBundledPack, noteSpeechModelLoad } from "./speechPack";

let idle: Model | undefined;
let expiry = 0;
export function releaseIdle() {
  if (!idle) return;
  idle.terminate();
  idle = undefined;
  clearTimeout(expiry);
}
async function load(cancel: AbortSignal) {
  if (idle) {
    const model = idle;
    idle = undefined;
    clearTimeout(expiry);
    return model;
  }
  const modelUrl = await activateBundledPack(cancel);
  noteSpeechModelLoad();
  const model = new Model(modelUrl, -1);
  if (cancel.aborted) {
    model.terminate();
    throw new Error("Cancelled");
  }
  const terminate = () => model.terminate();
  cancel.addEventListener("abort", terminate, { once: true });
  await new Promise<void>((resolve, reject) => {
    cancel.addEventListener("abort", () => reject(new Error("Cancelled")), {
      once: true,
    });
    model.on("load", (m) =>
      m.event === "load" && m.result
        ? resolve()
        : reject(new Error("Model load failed")),
    );
    model.on("error", () => reject(new Error("Model unavailable")));
  });
  cancel.removeEventListener("abort", terminate);
  return model;
}

export async function prepare(cancel: AbortSignal, quick: boolean) {
  const model = await load(cancel);
  if (cancel.aborted) {
    model.terminate();
    throw new Error("Cancelled");
  }
  cancel.addEventListener(
    "abort",
    () => {
      idle = model;
      expiry = window.setTimeout(() => {
        model.terminate();
        idle = undefined;
      }, 120000);
    },
    { once: true },
  );
  return async function capture(
    audio: AudioContext,
    source: MediaStreamAudioSourceNode,
    result: (text: string, final: boolean) => void,
    fail: () => void,
    note?: () => void,
  ) {
    await audio.audioWorklet.addModule("/capture.js");
    if (cancel.aborted) throw new Error("Cancelled");
    const ring = new FrameRing();
    let lastAt: number | null = null;
    let seen = 0;
    const phrases = [
      "list events",
      "show my calendar",
      "open calendar",
      "open maps",
      "open youtube",
    ];
    const grammar = quick ? JSON.stringify([...phrases, "[unk]"]) : undefined;
    const recognizer = new model.KaldiRecognizer(audio.sampleRate, grammar);
    cancel.addEventListener("abort", () => recognizer.remove(), { once: true });
    const node = new AudioWorkletNode(audio, "vayu-capture", {
      numberOfOutputs: 0,
      channelCount: 1,
      channelCountMode: "explicit",
      channelInterpretation: "speakers",
    });
    recognizer.on("partialresult", (m) => {
      if (
        m.event === "partialresult" &&
        m.result.partial &&
        (!quick || phrases.includes(m.result.partial))
      )
        result(m.result.partial, false);
    });
    recognizer.on("result", (m) => {
      if (m.event === "result") {
        if (quick && !phrases.includes(m.result.text)) result("", true);
        else result(m.result.text, true);
      }
    });
    recognizer.on("error", fail);
    node.port.onmessage = (e) => {
      if (cancel.aborted) return;
      const frame = readCaptureFrame(e.data, lastAt);
      if ("error" in frame) {
        fail();
        return;
      }
      lastAt = frame.at;
      if (!ring.push(frame.samples)) {
        fail();
        return;
      }
      seen += 1;
      if (seen === 2) note?.();
      recognizer.acceptWaveformFloat(frame.samples, audio.sampleRate);
    };
    source.connect(node);
    return () => {
      source.disconnect(node);
      recognizer.retrieveFinalResult();
    };
  };
}
