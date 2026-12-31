"""Platform adapters stay behind typed search, speech and desktop interfaces."""

from __future__ import annotations

import inspect
from pathlib import Path

from vayu_engine.desktop.broker import DesktopBroker, DesktopControlAdapter
from vayu_engine.research.providers import BraveSearchAdapter, SearchProvider, TavilySearchAdapter
from vayu_engine.voice.pipeline import (
    CalmTTSAdapter,
    LocalPrivacySTTAdapter,
    SpeechToTextProvider,
    TextToSpeechProvider,
)

ROOT = Path(__file__).resolve().parents[2]


def _matches(adapter: object, protocol: type) -> None:
    for name, member in protocol.__dict__.items():
        if name.startswith("_") or not callable(member):
            continue
        assert hasattr(adapter, name)
        expected = inspect.signature(member)
        actual = inspect.signature(getattr(adapter, name))
        expected_params = [p for p in expected.parameters if p != "self"]
        actual_params = [p for p in actual.parameters if p != "self"]
        assert expected_params == actual_params[: len(expected_params)]


def test_adapters_match_typed_interfaces_and_adrs_record_rollback():
    _matches(TavilySearchAdapter(), SearchProvider)
    _matches(BraveSearchAdapter(), SearchProvider)
    _matches(LocalPrivacySTTAdapter(), SpeechToTextProvider)
    _matches(CalmTTSAdapter(), TextToSpeechProvider)
    broker = DesktopBroker()
    _matches(broker, DesktopControlAdapter)
    assert broker.online("owner") == []

    adr = (ROOT / "docs/adr.md").read_text(encoding="utf-8")
    for heading in ("ADR-006", "ADR-007", "ADR-008", "ADR-009"):
        assert heading in adr
    assert adr.count("**Reversibility**") >= 4
    assert "Restore the pre-upgrade copy onto a separate file" in adr
    assert "handoff_required" in adr
    assert "drafts.enc" in adr
    assert "backup_held_for_review" in adr
