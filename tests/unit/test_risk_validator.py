from __future__ import annotations

import importlib
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SERVICE_SRC = PROJECT_ROOT / "services" / "trade_executor" / "src"
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(SERVICE_SRC))


class DummySignal:
    def __init__(self, symbol: str, confidence: float):
        self.symbol = symbol
        self.confidence = confidence


def build_validator(min_conf: str = "0.6", allowed: str = "BTC/USD,ETH/USD"):
    os.environ["MIN_SIGNAL_CONFIDENCE"] = min_conf
    os.environ["ALLOWED_SYMBOLS"] = allowed
    module = importlib.import_module("services.trade_executor.src.risk_validator")
    importlib.reload(module)
    return module.RiskValidator()


def test_risk_validator_rejects_low_confidence():
    validator = build_validator(min_conf="0.8")
    assert validator.is_safe(DummySignal("BTC/USD", 0.9)) is True
    assert validator.is_safe(DummySignal("BTC/USD", 0.5)) is False


def test_risk_validator_respects_symbol_whitelist():
    validator = build_validator(allowed="BTC/USD")
    assert validator.is_safe(DummySignal("BTC/USD", 0.9)) is True
    assert validator.is_safe(DummySignal("ETH/USD", 0.9)) is False
