import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, CheckCircle2, Mic, ShieldCheck, Wind, X } from "lucide-react";
import { LOCALES, type DisplayLocale } from "../i18n";

interface ProviderChoice {
  id: string;
  label: string;
  model: string;
  configured: boolean;
}

interface Props {
  locale: DisplayLocale;
  onFinish: () => void;
  onSkip: () => void;
  onTestMic: () => void;
  micLevel: number;
  micActive: boolean;
  onTrySample: (text: string) => void;
  providers: ProviderChoice[] | null;
}

export function OnboardingCard({
  locale,
  onFinish,
  onSkip,
  onTestMic,
  micLevel,
  micActive,
  onTrySample,
  providers,
}: Props) {
  const copy = LOCALES[locale] || LOCALES.en;
  const [step, setStep] = useState(0);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const titles = [
    copy.onboardingTitlePrivate,
    copy.onboardingTitleSpeech,
    copy.onboardingTitleMic,
    copy.onboardingTitleProviders,
    copy.onboardingTitleSample,
  ];

  useEffect(() => {
    headingRef.current?.focus();
  }, [step]);

  return (
    <section className="vayu-card onboarding-card" aria-label={copy.onboardingWelcome}>
      <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
        {titles[step]}
      </p>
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
          <h2 ref={headingRef} tabIndex={-1}>{copy.onboardingTitlePrivate}</h2>
          <p className="vayu-muted">{copy.onboardingBodyPrivate}</p>
          <p className="vayu-muted">{copy.onboardingWorkflow}</p>
        </div>
      )}

      {step === 1 && (
        <div className="onboarding-body">
          <h2 ref={headingRef} tabIndex={-1}>{copy.onboardingTitleSpeech}</h2>
          <p className="vayu-muted">
            <ShieldCheck aria-hidden="true" /> {copy.onboardingBodySpeech}
          </p>
        </div>
      )}

      {step === 2 && (
        <div className="onboarding-body">
          <h2 ref={headingRef} tabIndex={-1}>{copy.onboardingTitleMic}</h2>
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
          <h2 ref={headingRef} tabIndex={-1}>{copy.onboardingTitleProviders}</h2>
          <p className="vayu-muted">{copy.onboardingBodyProviders}</p>
          {providers === null ? (
            <p className="vayu-muted" role="status">{copy.onboardingProvidersUnavailable}</p>
          ) : (
            providers.map((provider) => (
              <div className="setting-row" key={provider.id}>
                <div>
                  <strong>{provider.label}</strong>
                  <div className="vayu-muted">
                    {provider.model} · {provider.configured ? copy.configured : copy.notConfigured}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {step === 4 && (
        <div className="onboarding-body">
          <h2 ref={headingRef} tabIndex={-1}>{copy.onboardingTitleSample}</h2>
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
          <span className="dir-flip"><ArrowLeft aria-hidden="true" /></span> {copy.onboardingBack}
        </button>
        <span className="grow" />
        {step < 4 ? (
          <button type="button" className="primary" onClick={() => setStep((s) => s + 1)}>
            {copy.onboardingNext} <span className="dir-flip"><ArrowRight aria-hidden="true" /></span>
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
