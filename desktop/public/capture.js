// Aggregate mono PCM into 128 ms blocks at 16 kHz. No monitoring or playback.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.samples = new Float32Array(2048);
    this.index = 0;
  }
  process(inputs) {
    const input = inputs[0]?.[0];
    if (!input) return true;
    for (const sample of input) {
      if (!Number.isFinite(sample)) {
        this.port.postMessage({ bad: true });
        return true;
      }
      this.samples[this.index++] = sample;
      if (this.index === this.samples.length) {
        this.port.postMessage(this.samples.slice());
        this.index = 0;
      }
    }
    return true;
  }
}
registerProcessor("vayu-capture", Capture);
