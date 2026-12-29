"""Tests for Vayu's low-latency VoicePipeline and spoken correction handling."""

from vayu_engine.voice.pipeline import VoicePipeline


def test_voice_pipeline_normalizes_wake_words_apps_and_corrections() -> None:
    pipeline = VoicePipeline(latency_budget_ms=450)
    raw_audio = (
        b"Hey Vayu, send message to John, wait no, send message to Maya on whats app"
    )
    res = pipeline.process_audio(raw_audio, contact_names=["Maya", "John"])

    assert res.within_budget is True
    assert res.correction_applied is True
    assert res.normalized_text == "send message to Maya on WhatsApp"


def test_voice_pipeline_handles_inline_target_correction() -> None:
    pipeline = VoicePipeline()
    normalized, corrected = pipeline.normalize_utterance(
        "Um, send message to John, actually Maya instead",
        contact_names=["Maya", "John"],
    )
    assert corrected is True
    assert normalized == "send message to Maya"


def test_voice_pipeline_prepares_calm_tts_confirmation() -> None:
    pipeline = VoicePipeline()
    plan = pipeline.prepare_confirmation_speech("Message sent to Maya.")
    assert plan["voice_profile"] == "vayu_calm_neutral"
    assert plan["local_synthesis_preferred"] is True
    assert plan["text"] == "Message sent to Maya."
