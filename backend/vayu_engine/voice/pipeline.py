"""Low-latency Voice Processing Pipeline for Vayu.

Design goals:
- Privacy-respecting: prefers on-device or local Whisper-compatible STT.
- Accurate proper-noun & app-name restoration using user memory vocabulary hints.
- Natural correction handling (e.g. "send to John, wait no, Maya instead").
- Enforces latency budget instrumentation on transcription + normalization.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Protocol


class SpeechToTextProvider(Protocol):
    def transcribe(self, audio_bytes: bytes, *, vocabulary_hints: list[str]) -> str:
        """Convert PCM/WAV audio bytes into raw transcript text."""
        ...


class TextToSpeechProvider(Protocol):
    def synthesize_plan(self, text: str) -> dict[str, object]:
        """Produce calm TTS playback metadata or audio buffer."""
        ...


@dataclass
class VoiceTranscriptResult:
    raw_text: str
    normalized_text: str
    latency_ms: float
    within_budget: bool
    correction_applied: bool = False
    hints_used: list[str] = field(default_factory=list)


class LocalPrivacySTTAdapter:
    """Default privacy-first STT adapter stub.

    In production on desktop/edge servers, bind this to faster-whisper / whisper.cpp.
    When `audio_bytes` carries UTF-8 mock audio tags in tests or simulation mode,
    it extracts the utterance deterministically without network egress.
    """

    def transcribe(self, audio_bytes: bytes, *, vocabulary_hints: list[str]) -> str:
        if not audio_bytes:
            return ""
        decoded = audio_bytes.decode("utf-8", errors="ignore").strip()
        return decoded


class CalmTTSAdapter:
    """Prepares calm, low-latency voice confirmation output."""

    def synthesize_plan(self, text: str) -> dict[str, object]:
        return {
            "voice_profile": "vayu_calm_neutral",
            "speech_rate": 0.96,
            "pitch_shift": -0.05,
            "text": text,
            "local_synthesis_preferred": True,
        }


APP_CANONICAL_ALIASES: dict[str, str] = {
    "whats app": "WhatsApp",
    "what's app": "WhatsApp",
    "whatsapp": "WhatsApp",
    "tele gram": "Telegram",
    "telegram": "Telegram",
    "slack": "Slack",
    "calendar": "Calendar",
    "notion": "Notion",
}


class VoicePipeline:
    """End-to-end voice input normalization and calm TTS response pipeline."""

    def __init__(
        self,
        stt: SpeechToTextProvider | None = None,
        tts: TextToSpeechProvider | None = None,
        latency_budget_ms: int = 450,
    ) -> None:
        self.stt = stt or LocalPrivacySTTAdapter()
        self.tts = tts or CalmTTSAdapter()
        self.latency_budget_ms = latency_budget_ms

    def process_audio(
        self,
        audio_bytes: bytes,
        *,
        contact_names: list[str] | None = None,
    ) -> VoiceTranscriptResult:
        start = time.perf_counter()
        hints = list(APP_CANONICAL_ALIASES.values()) + (contact_names or [])
        raw = self.stt.transcribe(audio_bytes, vocabulary_hints=hints)
        normalized, corrected = self.normalize_utterance(raw, contact_names=contact_names or [])
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return VoiceTranscriptResult(
            raw_text=raw,
            normalized_text=normalized,
            latency_ms=round(elapsed_ms, 2),
            within_budget=elapsed_ms <= self.latency_budget_ms,
            correction_applied=corrected,
            hints_used=hints,
        )

    def normalize_utterance(
        self, text: str, *, contact_names: list[str] | None = None
    ) -> tuple[str, bool]:
        """Clean wake phrases, resolve spoken corrections, and restore app/contact casing."""
        cleaned = " ".join(text.strip().split())
        # Strip wake phrase and polite fillers at start
        cleaned = re.sub(
            r"^(?:hey\s+vayu|vayu|ok\s+vayu|please|um+|uh+)[,\s]+",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()

        correction_applied = False
        # Handle inline spoken corrections such as:
        # "Send message to John, actually no, send message to Maya"
        # "Message John -- wait, make that Maya"
        correction_split = re.split(
            r"(?:,\s*|\s+)(?:actually\s+no|actually|wait[,\s]+no|wait|no\s+wait|sorry|make\s+that|rather)[,\s]+",
            cleaned,
            maxsplit=1,
            flags=re.IGNORECASE,
        )
        if len(correction_split) == 2 and correction_split[1].strip():
            prefix, replacement = correction_split[0].strip(), correction_split[1].strip()
            # If replacement is a full clause (has verb), replace entirely;
            # if it's just a corrected noun/target (e.g. "Maya instead"), splice into prefix.
            if any(
                replacement.lower().startswith(v)
                for v in (
                    "send",
                    "open",
                    "create",
                    "schedule",
                    "organize",
                    "move",
                    "delete",
                    "search",
                    "message",
                )
            ):
                cleaned = replacement
            else:
                # Replace final token/recipient or time phrase in prefix
                rep_clean = re.sub(
                    r"\s+instead$", "", replacement.rstrip(".!?"), flags=re.IGNORECASE
                ).strip()
                cleaned = re.sub(r"\b\S+$", lambda _: rep_clean, prefix.rstrip(".,…"))
            correction_applied = True

        # Canonicalize known app names
        for alias, canonical in APP_CANONICAL_ALIASES.items():
            cleaned = re.sub(rf"\b{re.escape(alias)}\b", canonical, cleaned, flags=re.IGNORECASE)

        # Canonicalize known contact names from user memory
        for contact in contact_names or []:
            if contact.strip():
                cleaned = re.sub(
                    rf"\b{re.escape(contact.strip())}\b",
                    lambda _, name=contact: name.strip(),
                    cleaned,
                    flags=re.IGNORECASE,
                )

        return cleaned, correction_applied

    def prepare_confirmation_speech(self, message: str) -> dict[str, object]:
        return self.tts.synthesize_plan(message)
