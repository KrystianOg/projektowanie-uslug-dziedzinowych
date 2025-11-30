from __future__ import annotations

import importlib
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

social_module = importlib.import_module("services.social_worker.src.main")


def reset_recent_ids() -> None:
    social_module._recent_ids.clear()
    social_module._recent_index.clear()


def test_remember_event_prevents_duplicates():
    reset_recent_ids()
    assert social_module.remember_event("evt-1") is False
    assert social_module.remember_event("evt-1") is True


def test_normalize_symbol_crypto_pair():
    assert social_module.normalize_symbol("CRYPTO:ETH") == "ETH/USD"


def test_to_queue_payload_constructs_expected_fields():
    article = {
        "title": "Crypto rally gains steam",
        "summary": "Ethereum leads the gains on strong demand.",
        "time_published": "20240101T101500",
        "url": "https://example.com/eth",
        "topics": [{"topic": "blockchain"}],
        "ticker_sentiment": [{"ticker": "CRYPTO:ETH"}],
    }

    payload = social_module.to_queue_payload(article)
    assert payload is not None
    assert payload["symbols"] == ["ETH/USD"]
    assert payload["source_type"] == "social"
    assert payload["headline"] == article["title"]
    assert "text" in payload and "Ethereum" in payload["text"]
