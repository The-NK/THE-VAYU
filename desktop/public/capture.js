// Aggregate mono PCM into 128 ms blocks at 16 kHz. No monitoring or playback.
class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.samples = new Float32Array(2048);
    this.index = 0;
  }
  process(inputs) {
    const channels = inputs[0];
    const first = channels?.[0];
    if (!first) return true;
    for (let i = 0; i < first.length; i++) {
      let sum = 0;
      let heard = 0;
      for (const channel of channels) {
        if (!channel) continue;
        const sample = channel[i];
        if (!Number.isFinite(sample)) {
          this.port.postMessage({ bad: true });
          return true;
        }
        sum += sample;
        heard += 1;
      }
      this.samples[this.index++] = heard ? sum / heard : 0;
      if (this.index === this.samples.length) {
        this.port.postMessage({ samples: this.samples.slice(), at: currentTime });
        this.index = 0;
      }
    }
    return true;
  }
}
registerProcessor("vayu-capture", Capture);
