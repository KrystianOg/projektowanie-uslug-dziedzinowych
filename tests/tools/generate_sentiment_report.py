from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable

from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    pipeline,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / "infrastructure" / ".env"
RESULTS_PATH = PROJECT_ROOT / "tests" / "results" / "sentiment_report.json"


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def build_pipeline():
    load_env(ENV_PATH)
    model_name = os.getenv(
        "SENTIMENT_MODEL_NAME",
        "mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis",
    )
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name)
    return pipeline(
        "text-classification", model=model, tokenizer=tokenizer, top_k=None
    )


def load_sentences() -> Iterable[str]:
    samples_file = PROJECT_ROOT / "tests" / "integration" / "sample_sentences.txt"
    if samples_file.exists():
        yield from (line.strip() for line in samples_file.read_text().splitlines())
        return

    # fallback to default 10 sentences if file missing
    defaults = [
        "Apple shares surge after record iPhone sales in Q4.",
        "Tesla stock drops as production misses analyst targets.",
        "Amazon invests heavily in renewable energy projects.",
        "Netflix struggles with subscriber retention amid competition.",
        "Bitcoin hits new highs as institutional interest grows.",
        "Oil prices fall on weaker global demand forecasts.",
        "Central bank signals dovish stance to spur growth.",
        "Major retailer announces layoffs amid declining sales.",
        "Healthcare startup raises funding to expand telemedicine.",
        "Regulators fine bank for failing anti-money-laundering checks.",
    ]
    for text in defaults:
        yield text


def main() -> None:
    clf = build_pipeline()
    results: list[dict[str, str | float]] = []

    for sentence in load_sentences():
        if not sentence:
            continue
        scores = clf(sentence[:512])[0]  # type: ignore[index]
        best = max(scores, key=lambda item: item["score"])
        results.append(
            {
                "text": sentence,
                "label": str(best["label"]),
                "score": float(best["score"]),
            }
        )

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2))
    print(f"Saved {len(results)} sentiment rows to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
