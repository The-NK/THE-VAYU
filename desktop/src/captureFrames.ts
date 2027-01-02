export const FRAME_LIMIT = 240;
export const FRAME_SAMPLES = 2048;

export type CaptureFrame = {
  samples: Float32Array;
  at: number;
};

/** Accept only finite PCM with a strictly increasing timestamp. */
export function readCaptureFrame(data: unknown, lastAt: number | null): CaptureFrame | { error: string } {
  if (!data || typeof data !== "object") return { error: "Malformed audio sample" };
  const row = data as { bad?: unknown; samples?: unknown; at?: unknown };
  if (row.bad) return { error: "Malformed audio sample" };
  if (!(row.samples instanceof Float32Array) || row.samples.length !== FRAME_SAMPLES)
    return { error: "Malformed audio sample" };
  if (typeof row.at !== "number" || !Number.isFinite(row.at) || row.at < 0)
    return { error: "Malformed audio sample" };
  if (lastAt != null && !(row.at > lastAt)) return { error: "Malformed audio sample" };
  for (const sample of row.samples) {
    if (!Number.isFinite(sample)) return { error: "Malformed audio sample" };
  }
  return { samples: row.samples, at: row.at };
}

/** Fixed-capacity ring. A full ring refuses another frame instead of growing. */
export class FrameRing {
  private slots: Array<Float32Array | undefined>;
  private start = 0;
  private count = 0;
  constructor(private limit = FRAME_LIMIT) {
    this.slots = new Array(limit);
  }
  get size() {
    return this.count;
  }
  push(frame: Float32Array) {
    if (this.count >= this.limit) return false;
    this.slots[(this.start + this.count) % this.limit] = frame;
    this.count += 1;
    return true;
  }
  drain() {
    const frames: Float32Array[] = [];
    for (let i = 0; i < this.count; i++) {
      const frame = this.slots[(this.start + i) % this.limit];
      if (frame) frames.push(frame);
    }
    this.count = 0;
    this.start = 0;
    return frames;
  }
}
