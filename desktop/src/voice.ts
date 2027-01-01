import { useEffect, useRef, useState } from "react";
import { captureForEngine } from "./engineSpeech";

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

export interface AudioDeviceOption {
  deviceId: string;
  label: string;
  kind: MediaDeviceKind;
}

export const SPEECH_LANGUAGES: Array<[string, string]> = [
  ["quick", "Quick commands · EN"],
  ["en-US", "English (US)"],
  ["en-IN", "English (India)"],
  ["hi-IN", "हिन्दी"],
  ["hinglish", "Hinglish"],
  ["te-IN", "తెలుగు"],
  ["ta-IN", "தமிழ்"],
  ["es-ES", "Español"],
  ["fr-FR", "Français"],
  ["de-DE", "Deutsch"],
];

/** Engine packs are two-letter codes. Hinglish uses the Hindi pack. */
export function engineSpeechCode(lang: string) {
  if (lang === "hinglish" || lang.toLowerCase().startsWith("hi")) return "hi";
  if (lang.toLowerCase().startsWith("te")) return "te";
  if (lang === "quick" || lang.toLowerCase().startsWith("en")) return "en";
  return lang.split("-")[0];
}

/** Browser recognition locales. Hinglish is recognised as Hindi. */
export function recognitionLang(lang: string) {
  if (lang === "quick") return "en-US";
  if (lang === "hinglish") return "hi-IN";
  return lang;
}

function usesEnglishModel(lang: string) {
  return lang === "quick" || lang === "en-US" || lang === "en-IN";
}

export interface VoiceOptions {
  engineLanguages?: string[];
  /** Latest paired-engine languages. Null means capabilities are not known yet. */
  readEngineLanguages?: () => string[] | null;
  inputDeviceId?: string;
  rate?: number;
  voiceUri?: string;
  muted?: boolean;
  noiseSuppression?: boolean;
}

export function useVoice(
  draft: (s: string) => void,
  notice: (s: string) => void,
  options: VoiceOptions = {},
) {
  const [lang, setLang] = useState("en-US");
  const quick = lang === "quick";
  const [phase, set] = useState("");
  const [timing, time] = useState("");
  const [level, setLevel] = useState(0);
  const [micActive, setMicActive] = useState(false);
  const [devices, setDevices] = useState<AudioDeviceOption[]>([]);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [speechError, setSpeechError] = useState("");
  const canvas = useRef<HTMLCanvasElement>(null);
  const cleanup = useRef(() => {});
  const end = useRef(() => {});
  const ttsGen = useRef(0);
  const listenSeq = useRef(0);

  async function refreshDevices() {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    try {
      const list = await navigator.mediaDevices.enumerateDevices();
      setDevices(
        list
          .filter((d) => d.kind === "audioinput" || d.kind === "audiooutput")
          .map((d, i) => ({
            deviceId: d.deviceId,
            kind: d.kind,
            label:
              d.label ||
              (d.kind === "audioinput"
                ? `Microphone ${i + 1}`
                : `Speaker ${i + 1}`),
          })),
      );
    } catch {
      // Permission not yet granted or unsupported API
    }
  }

  useEffect(() => {
    void refreshDevices();
    const md = navigator.mediaDevices;
    md?.addEventListener?.("devicechange", refreshDevices);
    const loadVoices = () => {
      if (window.speechSynthesis) {
        setVoices(window.speechSynthesis.getVoices().filter((v) => v.localService));
      }
    };
    loadVoices();
    window.speechSynthesis?.addEventListener?.("voiceschanged", loadVoices);
    return () => {
      md?.removeEventListener?.("devicechange", refreshDevices);
      window.speechSynthesis?.removeEventListener?.("voiceschanged", loadVoices);
    };
  }, []);

  function stop() {
    ttsGen.current += 1;
    listenSeq.current += 1;
    cleanup.current();
    window.speechSynthesis?.cancel();
    setLevel(0);
    setMicActive(false);
    set("");
  }

  useEffect(() => {
    const hide = () => {
      if (document.hidden) stop();
    };
    document.addEventListener("visibilitychange", hide);
    window.addEventListener("pagehide", stop);
    return () => {
      document.removeEventListener("visibilitychange", hide);
      window.removeEventListener("pagehide", stop);
      stop();
    };
  }, []);

  useEffect(() => {
    if (options.muted) stop();
  }, [options.muted]);

  function speak(text: string) {
    stop();
    setSpeechError("");
    if (document.hidden) return;
    if (options.muted) return notice("Audio output is muted.");
    const synth = window.speechSynthesis;
    if (!synth) {
      setSpeechError("Speech synthesis unavailable in this browser.");
      return notice("No local playback voice available. Text remains readable.");
    }
    const localVoices = synth.getVoices().filter((v) => v.localService);
    const locale = recognitionLang(quick ? "en-US" : lang);
    const chosen =
      (options.voiceUri && localVoices.find((v) => v.voiceURI === options.voiceUri)) ||
      localVoices.find((v) => v.lang.split("-")[0] === locale.split("-")[0]);
    if (!chosen) {
      setSpeechError("No local playback voice for this language.");
      return notice("No local playback voice for this language.");
    }
    const gen = ++ttsGen.current;
    const u = new SpeechSynthesisUtterance(text);
    u.lang = locale;
    u.voice = chosen;
    u.rate = Math.min(1.5, Math.max(0.75, options.rate ?? 1));
    u.onstart = () => {
      if (gen === ttsGen.current) set("Speaking");
    };
    u.onend = () => {
      if (gen === ttsGen.current) set("");
    };
    u.onerror = () => {
      if (gen === ttsGen.current) {
        set("");
        setSpeechError("Playback interrupted.");
        notice("Playback interrupted. Text remains available.");
      }
    };
    cleanup.current = () => {
      u.onstart = u.onerror = u.onend = null;
    };
    synth.speak(u);
    // Edge can start playback without firing onstart. The visible Stop control
    // depends on the Speaking phase, so enter that phase as soon as speech starts.
    if (gen === ttsGen.current) set("Speaking");
  }

  async function testMicrophone(durationMs = 3500) {
    stop();
    if (document.hidden || options.muted)
      return notice("Open Vayu and unmute the microphone before testing.");
    if (!navigator.mediaDevices?.getUserMedia) {
      return notice("Microphone API unavailable in this browser.");
    }
    let active = true;
    let frame = 0;
    let stream: MediaStream | undefined;
    let audio: AudioContext | undefined;
    const timeout = window.setTimeout(() => finishTest(), 30000);
    const finishTest = () => {
      if (!active) return;
      active = false;
      clearTimeout(timeout);
      cancelAnimationFrame(frame);
      stream?.getTracks().forEach((t) => t.stop());
      void audio?.close();
      setMicActive(false);
      setLevel(0);
      set("");
    };
    cleanup.current = finishTest;
    set("Testing mic");
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          ...(options.inputDeviceId ? { deviceId: { exact: options.inputDeviceId } } : {}),
          noiseSuppression: options.noiseSuppression ?? true,
          echoCancellation: true,
          autoGainControl: true,
        },
      });
      if (!active) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      const stopIfTrackEnded = () => {
        if (stream?.getTracks().some((track) => track.readyState !== "live"))
          finishTest();
      };
      stream.getTracks().forEach((track) => {
        track.addEventListener("ended", finishTest, { once: true });
        track.addEventListener("mute", stopIfTrackEnded);
      });
      setMicActive(true);
      void refreshDevices();
      audio = new AudioContext();
      await audio.resume();
      if (!active) return;
      const analyser = audio.createAnalyser();
      analyser.fftSize = 512;
      audio.createMediaStreamSource(stream).connect(analyser);
      const buf = new Float32Array(analyser.fftSize);
      const endAt = performance.now() + durationMs;
      const tick = () => {
        if (!active) return;
        analyser.getFloatTimeDomainData(buf);
        const rms = Math.sqrt(buf.reduce((a, x) => a + x * x, 0) / buf.length);
        setLevel(Math.min(1, rms * 5));
        stopIfTrackEnded();
        if (!active) return;
        if (performance.now() >= endAt) finishTest();
        else frame = requestAnimationFrame(tick);
      };
      tick();
    } catch (e) {
      if (!active) return;
      finishTest();
      notice(
        e instanceof DOMException && e.name === "NotAllowedError"
          ? "Microphone access denied. Check browser permissions."
          : "Microphone test failed. Check device availability.",
      );
    }
  }

  async function listen() {
    stop();
    const seq = listenSeq.current;
    const live = () => seq === listenSeq.current;
    if (document.hidden) return;
    if (options.muted) {
      return notice("Microphone is muted in Voice settings.");
    }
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
      if (rec) {
        rec.onresult = () => {};
        rec.onerror = () => {};
        rec.onend = () => {};
        rec.abort();
      }
      setMicActive(false);
      setLevel(0);
      set("");
      if (message && live()) notice(message);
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
        usesEnglishModel(lang) &&
        (await fetch("/english.tar.gz", {
          method: "HEAD",
          signal: cancel.signal,
        })
          .then(
            (r) =>
              r.ok && !r.headers.get("content-type")?.includes("text/html"),
          )
          .catch(() => false));
      if (!active || !live()) return;
      if (quick && !installed)
        return finish(
          "Quick commands require the local English model. Select another language or type.",
        );
      if (installed) set("Loading local speech");
      const language = engineSpeechCode(lang);
      const offered =
        options.readEngineLanguages?.() ?? options.engineLanguages ?? null;
      // A paired engine that already offers at least one language owns the
      // missing-model report. Do not fall back to browser or stand-in recognition.
      if (
        !installed &&
        offered &&
        offered.length > 0 &&
        !offered.includes(language)
      )
        return finish(
          "The speech model for this language is not installed. Type a command.",
        );
      const capture = installed
        ? await (await import("./local")).prepare(cancel.signal, quick)
        : offered?.includes(language)
          ? captureForEngine(language, cancel.signal)
          : null;
      if (!Provider && !capture)
        return finish("Speech unavailable here. Type a command.");
      const local =
        !!capture ||
        (await Provider?.available?.({
          langs: [recognitionLang(lang)],
          processLocally: true,
        }).catch(() => "unavailable")) === "available";
      if (!active || !live()) return;
      if (
        !local &&
        !confirm(
          "Local speech recognition is unavailable. Your browser may send audio to its speech provider. Allow this recording once?",
        )
      )
        return finish();
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          ...(options.inputDeviceId ? { deviceId: { exact: options.inputDeviceId } } : {}),
          noiseSuppression: options.noiseSuppression ?? true,
          echoCancellation: true,
          autoGainControl: true,
        },
      });
      if (!active || !live()) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      // Handle mid-capture disconnect or permission revocation (AT-020).
      // Some hosts mark a track ended without firing the event, so also watch readyState.
      let ending = false;
      const stopIfTrackEnded = () => {
        if (ending) return;
        if (stream?.getTracks().some((track) => track.readyState !== "live"))
          finish("Microphone disconnected or permission revoked. Capture stopped.");
      };
      stream.getTracks().forEach((track) => {
        track.addEventListener("ended", stopIfTrackEnded);
        track.addEventListener("mute", stopIfTrackEnded);
      });
      void refreshDevices();
      setMicActive(true);
      set("Listening");
      clearTimeout(timer);
      timer = window.setTimeout(
        () =>
          installed || !capture
            ? finish("Recording limit reached. Review the draft.")
            : end.current(),
        28000,
      );
      audio = new AudioContext(capture ? { sampleRate: 16000 } : {});
      await audio.resume();
      if (!active || !live()) return;
      const analyser = audio.createAnalyser();
      analyser.fftSize = 1024;
      const source = audio.createMediaStreamSource(stream);
      source.connect(analyser);
      const samples = new Float32Array(analyser.fftSize);
      let last = 0,
        first = 0,
        floor = 0.006;
      let finalize = () => rec?.stop();
      function result(text: string, final: boolean) {
        if (!active || !live()) return;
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
        finalize = await capture(audio, source, result, (reason?: string) =>
          finish(reason || "Local recognition failed."),
        );
      } else if (Provider) {
        rec = new Provider();
        if (local) rec.processLocally = true;
        rec.lang = recognitionLang(lang);
        rec.interimResults = true;
        rec.onresult = (e) => {
          if (!live()) return;
          const results = Array.from(e.results);
          result(
            results
              .map((r) => r[0].transcript)
              .join(" ")
              .trim(),
            !!results.at(-1)?.isFinal,
          );
        };
        rec.onerror = (e) => {
          if (!live()) return;
          finish("Recognition stopped · " + e.error + ". Type or try again.");
        };
        rec.onend = () => {
          if (!live()) return;
          finish();
        };
        rec.start();
      }
      end.current = () => {
        if (!active || ending || !live()) return;
        ending = true;
        set("Understanding");
        finalize();
        if (capture) stream?.getTracks().forEach((t) => t.stop());
        clearTimeout(timer);
        timer = window.setTimeout(
          () => finish("No final transcript. Check the draft."),
          installed ? 20000 : capture ? 50000 : 4000,
        );
      };
      function draw() {
        if (!active || !live()) return;
        stopIfTrackEnded();
        if (!active || !live()) return;
        analyser.getFloatTimeDomainData(samples);
        const rms = Math.sqrt(
          samples.reduce((a, x) => a + x * x, 0) / samples.length,
        );
        setLevel(Math.min(1, rms * 5.2));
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
      if (!live()) return;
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
    level,
    micActive,
    devices,
    voices,
    speechError,
    refreshDevices,
    testMicrophone,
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
