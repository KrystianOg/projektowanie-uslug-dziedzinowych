from __future__ import annotations

import asyncio
import importlib
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

ml_module = importlib.import_module("services.ml_processor.src.main")


class FakeRedis:
    def __init__(self) -> None:
        self.hashes: dict[str, dict[str, str]] = {}
        self.lists: dict[str, list[str]] = {}
        self.published: list[tuple[str, str]] = []

    async def hset(self, key: str, field: str, value: str):
        self.hashes.setdefault(key, {})[field] = value

    async def lpush(self, key: str, value: str):
        self.lists.setdefault(key, [])
        self.lists[key].insert(0, value)

    async def ltrim(self, key: str, start: int, end: int):
        items = self.lists.get(key, [])
        self.lists[key] = items[start : end + 1]

    async def publish(self, channel: str, message: str):
        self.published.append((channel, message))


def test_cache_signal_writes_hash_list_and_pubsub(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(ml_module, "redis_client", fake)
    signal = {
        "symbol": "BTC/USD",
        "action": "buy",
        "confidence": 0.9,
        "timestamp": "2024-01-01T00:00:00Z",
        "sentiment": "positive",
    }

    asyncio.run(ml_module.cache_signal(signal))
    encoded = json.dumps(signal)

    assert fake.hashes[ml_module.REDIS_LATEST_HASH]["BTC/USD"] == encoded
    assert fake.lists[ml_module.REDIS_STREAM_KEY][0] == encoded
    assert fake.published[-1] == (ml_module.REDIS_PUBSUB_CHANNEL, encoded)
