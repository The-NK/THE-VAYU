import { useEffect, useRef, useState } from "react";

interface Recognition {
  lang: string;
  interimResults: boolean;
  processLocally?: boolean;
  onend: () => void;
  onerror: (e: { error: string }) => void;
  onresult: (e: {
    results: ArrayLike<
      ArrayLike<{ transcript: string }> & { isFinal: boolean }
    >;
  }) => void;
  start: () => void;
  abort: () => void;
  stop: () => void;
}
type Provider = {
  new (): Recognition;
  available?: (o: {
    langs: string[];
    processLocally: boolean;
  }) => Promise<string>;
};
const win = window as Window & {
  SpeechRecognition?: Provider;
  webkitSpeechRecognition?: Provider;
};
const Provider = win.SpeechRecognition || win.webkitSpeechRecognition;

export function useVoice(
  draft: (s: string) => void,
  notice: (s: string) => void,
) {
  const [lang, setLang] = useState("en-US");
  const quick = lang === "quick";
  const [phase, set] = useState("");
  const [timing, time] = useState("");
  const canvas = useRef<HTMLCanvasElement>(null);
  const cleanup = useRef(() => {});
  const end = useRef(() => {});
  function stop() {
    cleanup.current();
    window.speechSynthesis?.cancel();
    set("");
  }
  useEffect(() => {
    const hide = () => {
      if (document.hidden) stop();
    };
    document.addEventListener("visibilitychange", hide);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      stop();
    };
  }, []);
  function speak(text: string) {
    stop();
    const synth = window.speechSynthesis;
    const voice = synth
      ?.getVoices()
      .find(
        (v) =>
          v.localService &&
          v.lang.split("-")[0] === (quick ? "en-US" : lang).split("-")[0],
      );
    if (!voice) return notice("No local playback voice for this language.");
    const u = new SpeechSynthesisUtterance(text);
    u.lang = quick ? "en-US" : lang;
    u.voice = voice;
    u.onstart = () => set("Speaking");
    u.onend = () => set("");
    u.onerror = () => {
      set("");
      notice("Playback interrupted.");
    };
    cleanup.current = () => {
      u.onstart = u.onerror = u.onend = null;
    };
    synth.speak(u);
  }
  async function listen() {
    stop();
    if (!navigator.mediaDevices?.getUserMedia)
      return notice(
        "Speech recognition is unavailable here. Use the keyboard.",
      );
    const cancel = new AbortController();
    let active = true,
      frame = 0,
      timer = 0;
    let audio: AudioContext | undefined,
      stream: MediaStream | undefined,
      rec: Recognition | undefined;
    function finish(message = "") {
      if (!active) return;
      active = false;
      cancel.abort();
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      stream?.getTracks().forEach((track) => track.stop());
      void audio?.close();
      rec?.abort();
      set("");
      if (message) notice(message);
    }
    cleanup.current = () => finish();
    set("Checking microphone");
    time("");
    timer = window.setTimeout(
      () => finish("Microphone timeout. Try again."),
      90000,
    );
    try {
      const installed =
        (quick || lang === "en-US") &&
        (await fetch("/english.tar.gz", {
          method: "HEAD",
          signal: cancel.signal,
        })
          .then(
            (r) =>
              r.ok && !r.headers.get("content-type")?.includes("text/html"),
          )
          .catch(() => false));
      if (!active) return;
      if (quick && !installed)
        return finish(
          "Quick commands require the local English model. Select another language or type.",
        );
      if (installed) set("Loading local speech");
      const capture = installed
        ? await (await import("./local")).prepare(cancel.signal, quick)
        : null;
      if (!Provider && !capture)
        return finish("Speech unavailable here. Type a command.");
      const local =
        !!capture ||
        (await Provider?.available?.({
          langs: [lang],
          processLocally: true,
        }).catch(() => "unavailable")) === "available";
      if (!active) return;
      if (
        !local &&
        !confirm(
          "Local speech recognition is unavailable. Your browser may send audio to its speech provider. Allow this recording once?",
        )
      )
        return finish();
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          noiseSuppression: true,
          echoCancellation: true,
          autoGainControl: true,
        },
      });
      if (!active) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      set("Listening");
      clearTimeout(timer);
      timer = window.setTimeout(
        () => finish("Recording limit reached. Review the draft."),
        30000,
      );
      audio = new AudioContext(capture ? { sampleRate: 16000 } : {});
      await audio.resume();
      if (!active) return;
      const analyser = audio.createAnalyser();
      analyser.fftSize = 1024;
      const source = audio.createMediaStreamSource(stream);
      source.connect(analyser);
      const samples = new Float32Array(analyser.fftSize);
      let last = 0,
        first = 0,
        floor = 0.006,
        ending = false;
      let finalize = () => rec?.stop();
      function result(text: string, final: boolean) {
        if (!active) return;
        if (text) draft(text);
        if (final) {
          if (last)
            time(
              Math.round(performance.now() - last) +
                " ms from last detected sound to final text",
            );
          finish(text ? "" : "No final speech detected. Check the draft.");
        }
      }
      if (capture) {
        finalize = await capture(audio, source, result, () =>
          finish("Local recognition failed."),
        );
      } else if (Provider) {
        rec = new Provider();
        if (local) rec.processLocally = true;
        rec.lang = lang;
        rec.interimResults = true;
        rec.onresult = (e) => {
          const results = Array.from(e.results);
          result(
            results
              .map((r) => r[0].transcript)
              .join(" ")
              .trim(),
            !!results.at(-1)?.isFinal,
          );
        };
        rec.onerror = (e) =>
          finish("Recognition stopped · " + e.error + ". Type or try again.");
        rec.onend = () => finish();
        rec.start();
      }
      end.current = () => {
        if (!active || ending) return;
        ending = true;
        set("Understanding");
        finalize();
        if (capture) stream?.getTracks().forEach((t) => t.stop());
        clearTimeout(timer);
        timer = window.setTimeout(
          () => finish("No final transcript. Check the draft."),
          capture ? 20000 : 4000,
        );
      };
      function draw() {
        if (!active) return;
        analyser.getFloatTimeDomainData(samples);
        const rms = Math.sqrt(
          samples.reduce((a, x) => a + x * x, 0) / samples.length,
        );
        const now = performance.now();
        if (rms > Math.max(0.012, floor * 2.6)) {
          last = now;
          first ||= now;
        } else floor = 0.96 * floor + 0.04 * rms;
        if (first && now - last > 1450) end.current();
        const ctx = canvas.current?.getContext("2d");
        if (ctx) {
          ctx.clearRect(0, 0, 480, 70);
          ctx.fillStyle = "#27bba4";
          for (let i = 0; i < 80; i++) {
            const h = Math.min(68, 2 + Math.abs(samples[i * 12]) * 220);
            ctx.fillRect(i * 6, 35 - h / 2, 3, h);
          }
        }
        frame = requestAnimationFrame(draw);
      }
      draw();
    } catch (e) {
      finish(
        e instanceof DOMException && e.name === "NotAllowedError"
          ? "Microphone access denied. Check browser permissions."
          : "Voice input unavailable. Check your device or type.",
      );
    }
  }
  return {
    lang,
    setLang,
    phase,
    canvas,
    listen,
    stop,
    end,
    speak,
    timing,
    pause: () => {
      speechSynthesis.pause();
      set("Paused");
    },
    resume: () => {
      speechSynthesis.resume();
      set("Speaking");
    },
  };
}
