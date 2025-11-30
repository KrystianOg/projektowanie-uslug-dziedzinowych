import os
from models import Signal


def env_or_default(key: str, default: str) -> str:
    value = os.getenv(key, "").strip()
    return value or default


def env_float(key: str, default: float) -> float:
    raw = env_or_default(key, str(default))
    try:
        return float(raw)
    except ValueError:
        return default


class RiskValidator:
    def __init__(self) -> None:
        threshold = env_float(
            "MIN_SIGNAL_CONFIDENCE",
            env_float("MIN_SENTIMENT_CONFIDENCE", 0.6),
        )
        self.min_confidence = threshold
        allowed = env_or_default("ALLOWED_SYMBOLS", "BTC/USD")
        self.allowed_symbols = {
            symbol.strip() for symbol in allowed.split(",") if symbol.strip()
        }

    def is_safe(self, signal: Signal) -> bool:
        if signal.confidence < self.min_confidence:
            return False

        if self.allowed_symbols and signal.symbol not in self.allowed_symbols:
            return False

        return True
