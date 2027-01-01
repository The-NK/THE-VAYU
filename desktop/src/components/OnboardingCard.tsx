import { useState } from "react";
import { ArrowLeft, ArrowRight, CheckCircle2, Mic, ShieldCheck, Wind, X } from "lucide-react";
import { LOCALES, type DisplayLocale } from "../i18n";

interface Props {
  locale: DisplayLocale;
  onFinish: () => void;
  onSkip: () => void;
  onTestMic: () => void;
  micLevel: number;
  micActive: boolean;
  onTrySample: (text: string) => void;
}

export function OnboardingCard({
  locale,
  onFinish,
  onSkip,
  onTestMic,
  micLevel,
  micActive,
  onTrySample,
}: Props) {
  const copy = LOCALES[locale] || LOCALES.en;
  const [step, setStep] = useState(0);

  return (
    <section className="vayu-card onboarding-card" aria-label="Welcome to Vayu setup">
      <div className="row">
        <span className="label">
          <Wind aria-hidden="true" /> WELCOME · STEP {step + 1} OF 4
        </span>
        <span className="grow" />
        <button type="button" onClick={onSkip} aria-label={copy.skipOnboarding}>
          <X aria-hidden="true" /> Skip
        </button>
      </div>

      {step === 0 && (
        <div className="onboarding-body">
          <h2>Private, policy-gated action assistance</h2>
          <p className="vayu-muted">
            Vayu helps you ask questions, review step-by-step plans, and run approved actions
            without touching banking, passwords, or 2FA apps. Basic text commands work immediately.
          </p>
        </div>
      )}

      {step === 1 && (
        <div className="onboarding-body">
          <h2>Local vs. cloud speech processing</h2>
          <p className="vayu-muted">
            <ShieldCheck aria-hidden="true" /> When the local English model is installed, audio
            stays inside this browser. If another language falls back to browser speech services,
            Vayu asks your permission before every recording. Microphone access is requested only
            when you choose voice.
          </p>
        </div>
      )}

      {step === 2 && (
        <div className="onboarding-body">
          <h2>Optional microphone check</h2>
          <p className="vayu-muted">
            Test your microphone signal live, or skip to continue with keyboard-only input.
          </p>
          <div className="row">
            <button type="button" onClick={onTestMic}>
              <Mic aria-hidden="true" /> {micActive ? "Listening…" : copy.testMicrophone}
            </button>
            <div
              className="meter-bar grow"
              role="meter"
              aria-label="Onboarding microphone level"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(Math.min(1, micLevel) * 100)}
            >
              <div
                className="meter-fill"
                style={{ width: `${Math.round(Math.min(1, micLevel) * 100)}%` }}
              />
            </div>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="onboarding-body">
          <h2>Try a safe synthetic command</h2>
          <p className="vayu-muted">
            Load a harmless preview command into the composer. You can revisit this guide anytime in
            Settings → General.
          </p>
          <div className="row">
            <button
              type="button"
              onClick={() => {
                onTrySample("List events");
                onFinish();
              }}
            >
              <CheckCircle2 aria-hidden="true" /> Try “List events”
            </button>
          </div>
        </div>
      )}

      <div className="row onboarding-foot">
        <button
          type="button"
          disabled={step === 0}
          onClick={() => setStep((s) => Math.max(0, s - 1))}
        >
          <ArrowLeft aria-hidden="true" /> Back
        </button>
        <span className="grow" />
        {step < 3 ? (
          <button type="button" className="primary" onClick={() => setStep((s) => s + 1)}>
            Next <ArrowRight aria-hidden="true" />
          </button>
        ) : (
          <button type="button" className="primary" onClick={onFinish}>
            Finish
          </button>
        )}
      </div>
    </section>
  );
}
