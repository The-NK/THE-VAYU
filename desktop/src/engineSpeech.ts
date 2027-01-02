import { ApiError, vayuApi } from "./api/client";

/** 16-bit mono WAV, the only format the engine accepts. */
function wav(blocks: Float32Array[], rate: number) {
  const count = blocks.reduce((total, block) => total + block.length, 0);
  const view = new DataView(new ArrayBuffer(44 + count * 2));
  const tag = (at: number, text: string) =>
    [...text].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  tag(0, "RIFF");
  view.setUint32(4, 36 + count * 2, true);
  tag(8, "WAVEfmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  tag(36, "data");
  view.setUint32(40, count * 2, true);
  let at = 44;
  for (const block of blocks)
    for (const sample of block) {
      view.setInt16(at, Math.max(-1, Math.min(1, sample)) * 32767, true);
      at += 2;
    }
  return new Blob([view], { type: "audio/wav" });
}

/** Record in memory, then have the paired engine recognise it. Same shape as the Vosk capture. */
export function captureForEngine(language: string, cancel: AbortSignal) {
  return async (
    audio: AudioContext,
    source: MediaStreamAudioSourceNode,
    result: (text: string, final: boolean, confidence?: number, language?: string) => void,
    fail: (reason?: string) => void,
  ) => {
    await audio.audioWorklet.addModule("/capture.js");
    if (cancel.aborted) throw new Error("Cancelled");
    const blocks: Float32Array[] = [];
    const node = new AudioWorkletNode(audio, "vayu-capture", { numberOfOutputs: 0 });
    node.port.onmessage = (e) => {
      if (cancel.aborted) return;
      if (e.data?.bad) {
        fail("Malformed audio sample");
        return;
      }
      if (blocks.length >= 240) {
        fail("Audio buffer full");
        return;
      }
      blocks.push(e.data);
    };
    cancel.addEventListener("abort", () => (blocks.length = 0), { once: true });
    source.connect(node);
    return () => {
      source.disconnect(node);
      const recording = wav(blocks.splice(0), audio.sampleRate);
      vayuApi.transcribe(language, recording, cancel).then(
        (answer) => result(answer.text, true, undefined, answer.language || undefined),
        (err) => fail(err instanceof ApiError ? err.message : undefined),
      );
    };
  };
}
