from __future__ import annotations

import os
from typing import List, Dict, Any
from pathlib import Path

import pytest
from huggingface_hub import login as hf_login
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    pipeline,
)

def load_env_from_project() -> None:
    env_path = Path(__file__).resolve().parents[2] / "infrastructure" / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.getenv(key):
            os.environ[key] = value


load_env_from_project()

MODEL_NAME = os.getenv(
    "SENTIMENT_MODEL_NAME",
    "mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis",
)
HF_API_TOKEN = os.getenv("HF_API_TOKEN")

if HF_API_TOKEN:
    hf_login(token=HF_API_TOKEN, add_to_git_credential=False)

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
classifier = pipeline(
    "text-classification",
    model=model,
    tokenizer=tokenizer,
    return_all_scores=True,
)

SAMPLES: List[str] = [
    "Apple shares surge after record iPhone sales in Q4.",
    "Tesla stock drops as production misses analyst targets.",
    "Amazon announces major investment in renewable energy projects.",
    "Netflix faces subscriber slowdown amid intensified competition.",
    "Google unveils AI-powered tools to boost advertising revenue.",
    "Microsoft reports double-digit cloud growth for Azure.",
    "Meta Platforms struggles as users complain about latest interface changes.",
    "Nvidia posts blockbuster earnings led by strong GPU demand.",
    "JP Morgan warns of recession risks impacting lending margins.",
    "Goldman Sachs upgrades Intel on turnaround expectations.",
    "Disney parks remain resilient despite macroeconomic uncertainty.",
    "Airbnb bookings jump as travel demand rebounds globally.",
    "Boeing delays deliveries due to quality concerns in supply chain.",
    "Coca-Cola expands zero-sugar lineup in response to consumer trends.",
    "PepsiCo issues cautious guidance because of rising commodity costs.",
    "Zoom Video sees enterprise churn as workers return to offices.",
    "Spotify announces profitability milestone driven by podcast ads.",
    "Uber reaches positive free cash flow on higher trip volumes.",
    "Lyft stock sinks after guidance fails to impress investors.",
    "PayPal launches new rewards card to attract premium users.",
    "Square rebrands as Block to emphasize crypto strategy expansion.",
    "Rivian faces production setbacks due to battery component shortages.",
    "Ford boosts dividend following strong demand for electric trucks.",
    "General Motors lowers outlook amid semiconductor supply kinks.",
    "ADP data suggests payroll growth beating expectations.",
    "Costco membership renewals hit all-time high, supporting margins.",
    "Target warns about inventory glut affecting upcoming quarters.",
    "Shopify merchants benefit from upgraded fulfillment network.",
    "Etsy sellers protest fee hikes, raising platform tensions.",
    "Visa volume growth accelerates as cross-border travel recovers.",
    "Mastercard highlights resilient consumer spending trends abroad.",
    "Robinhood trims staff again following trading slowdown.",
    "Coinbase gains after regulators approve Bitcoin ETF listing.",
    "Binance faces heavy fines tied to anti-money-laundering failures.",
    "Starbucks reports strong same-store sales in North America.",
    "McDonald's experiments with dynamic pricing to counter inflation.",
    "Nike sees weaker China demand impacting quarterly revenue.",
    "Adidas rebounds after high-profile collaborations boost sales.",
    "AMD beats expectations as data center chips gain traction.",
    "Qualcomm forecasts headwinds from softer smartphone shipments.",
    "Salesforce raises guidance after enterprise demand picks up.",
    "ServiceNow signs multi-year deals, strengthening backlog visibility.",
    "Twilio shares slide amid customer rationalization efforts.",
    "Snowflake reiterates long-term growth targets despite macro noise.",
    "Palantir receives new government contract boosting backlog.",
    "DocuSign struggles with seat expansion in post-pandemic environment.",
    "Intuit benefits from small-business digitization tailwinds.",
    "SoFi achieves profitability milestone thanks to lending strength.",
    "BlockFi creditors brace for lower recoveries after bankruptcy.",
    "BlackRock launches new ESG ETF aimed at European investors.",
]  # 50 entries


@pytest.mark.parametrize("text", SAMPLES)
def test_model_returns_valid_label(text: str) -> None:
    result = classifier(text, return_all_scores=True)[0]  # type: ignore[index]
    assert isinstance(result, list), "Pipeline response should be a list of scores"
    assert result, "Pipeline returned empty scores"

    best = max(result, key=lambda item: item.get("score", 0.0))
    label = str(best.get("label", "")).lower()
    score = float(best.get("score", 0.0))

    assert label in {"positive", "negative", "neutral"}
    assert 0.0 <= score <= 1.0
