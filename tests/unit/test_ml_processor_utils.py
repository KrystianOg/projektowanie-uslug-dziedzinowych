from __future__ import annotations

import importlib
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

ml_module = importlib.import_module("services.ml_processor.src.main")


def test_normalize_symbol_handles_crypto_prefix():
    assert ml_module.normalize_symbol("CRYPTO:BTC") == "BTC/USD"


def test_normalize_symbol_defaults_to_configured_pair():
    assert ml_module.normalize_symbol(None) == ml_module.DEFAULT_TRADE_SYMBOL
