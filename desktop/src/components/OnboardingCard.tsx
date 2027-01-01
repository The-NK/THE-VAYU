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
    <section className="vayu-card onboarding-card" aria-label={copy.onboardingWelcome}>
      <div className="row">
        <span className="label">
          <Wind aria-hidden="true" /> {copy.onboardingStep.replace("{step}", String(step + 1))}
        </span>
        <span className="grow" />
        <button type="button" onClick={onSkip} aria-label={copy.skipOnboarding}>
          <X aria-hidden="true" /> {copy.onboardingSkip}
        </button>
      </div>

      {step === 0 && (
        <div className="onboarding-body">
          <h2>{copy.onboardingTitlePrivate}</h2>
          <p className="vayu-muted">{copy.onboardingBodyPrivate}</p>
        </div>
      )}

      {step === 1 && (
        <div className="onboarding-body">
          <h2>{copy.onboardingTitleSpeech}</h2>
          <p className="vayu-muted">
            <ShieldCheck aria-hidden="true" /> {copy.onboardingBodySpeech}
          </p>
        </div>
      )}

      {step === 2 && (
        <div className="onboarding-body">
          <h2>{copy.onboardingTitleMic}</h2>
          <p className="vayu-muted">{copy.onboardingBodyMic}</p>
          <div className="row">
            <button type="button" onClick={onTestMic}>
              <Mic aria-hidden="true" /> {micActive ? copy.onboardingListening : copy.testMicrophone}
            </button>
            <div
              className="meter-bar grow"
              role="meter"
              aria-label={copy.onboardingMicLevel}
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
          <h2>{copy.onboardingTitleSample}</h2>
          <p className="vayu-muted">{copy.onboardingBodySample}</p>
          <div className="row">
            <button
              type="button"
              onClick={() => {
                onTrySample("List events");
                onFinish();
              }}
            >
              <CheckCircle2 aria-hidden="true" /> {copy.onboardingTrySample}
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
          <ArrowLeft aria-hidden="true" /> {copy.onboardingBack}
        </button>
        <span className="grow" />
        {step < 3 ? (
          <button type="button" className="primary" onClick={() => setStep((s) => s + 1)}>
            {copy.onboardingNext} <ArrowRight aria-hidden="true" />
          </button>
        ) : (
          <button type="button" className="primary" onClick={onFinish}>
            {copy.onboardingFinish}
          </button>
        )}
      </div>
    </section>
  );
}
