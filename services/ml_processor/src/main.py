import asyncio
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

import aio_pika
from aio_pika import DeliveryMode
import redis.asyncio as redis
from huggingface_hub import login as hf_login
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    TextClassificationPipeline,
    pipeline,
)

from database import save_article, save_signal

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [ml-processor] %(levelname)s %(message)s"
)
logger = logging.getLogger(__name__)


def env_or_default(key: str, default: str) -> str:
    value = os.getenv(key, "").strip()
    return value or default


def env_float(key: str, default: float) -> float:
    raw = env_or_default(key, str(default))
    try:
        return float(raw)
    except ValueError:
        logger.warning("Invalid float for %s=%s. Using %s", key, raw, default)
        return default


def env_int(key: str, default: int) -> int:
    raw = env_or_default(key, str(default))
    try:
        return int(raw)
    except ValueError:
        logger.warning("Invalid int for %s=%s. Using %s", key, raw, default)
        return default


RAW_QUEUE_NAME = env_or_default("RAW_QUEUE_NAME", "raw_data_queue")
SIGNAL_QUEUE_NAME = env_or_default("SIGNAL_QUEUE_NAME", "signal.trade_executor")
RABBITMQ_HOST = env_or_default("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_USER = env_or_default("RABBITMQ_USER", "admin")
RABBITMQ_PASS = env_or_default("RABBITMQ_PASS", "admin")
RABBITMQ_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}/"

SENTIMENT_MODEL_NAME = env_or_default(
    "SENTIMENT_MODEL_NAME",
    "mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis",
)
HF_API_TOKEN = env_or_default("HF_API_TOKEN", "")
MIN_SENTIMENT_CONFIDENCE = env_float("MIN_SENTIMENT_CONFIDENCE", 0.55)
DEFAULT_TRADE_SYMBOL = env_or_default("DEFAULT_TRADE_SYMBOL", "BTC/USD")

REDIS_URL = env_or_default("REDIS_URL", "redis://redis:6379/0")
REDIS_LATEST_HASH = env_or_default("REDIS_LATEST_HASH", "signals:latest")
REDIS_STREAM_KEY = env_or_default("REDIS_STREAM_KEY", "signals:stream")
REDIS_PUBSUB_CHANNEL = env_or_default("REDIS_PUBSUB_CHANNEL", "signals:pubsub")
REDIS_SIGNAL_HISTORY = env_int("REDIS_SIGNAL_HISTORY", 200)

classifier: TextClassificationPipeline | None = None
redis_client: redis.Redis = redis.from_url(REDIS_URL, decode_responses=True)


def get_classifier() -> TextClassificationPipeline:
    global classifier
    if classifier is not None:
        return classifier

    if HF_API_TOKEN:
        hf_login(token=HF_API_TOKEN, add_to_git_credential=False)

    tokenizer = AutoTokenizer.from_pretrained(
        SENTIMENT_MODEL_NAME, use_auth_token=HF_API_TOKEN or None
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        SENTIMENT_MODEL_NAME, use_auth_token=HF_API_TOKEN or None
    )

    classifier = pipeline(
        "text-classification",
        model=model,
        tokenizer=tokenizer,
        return_all_scores=True,
    )
    return classifier


async def classify_sentiment(text: str) -> Dict[str, Any] | None:
    if not text.strip():
        return None

    clf = get_classifier()

    def _predict() -> List[List[Dict[str, Any]]]:
        return clf(text[:512])  # type: ignore[arg-type]

    try:
        predictions = await asyncio.to_thread(_predict)
    except Exception as exc:
        logger.error("Failed to run Hugging Face inference: %s", exc)
        return None

    if not predictions:
        return None

    scores = predictions[0]
    if not scores:
        return None

    best = max(scores, key=lambda item: item.get("score", 0.0))
    return {
        "label": str(best.get("label", "")).lower(),
        "score": float(best.get("score", 0.0)),
    }


def normalize_symbol(raw_symbol: str | None) -> str:
    if not raw_symbol:
        return DEFAULT_TRADE_SYMBOL
    if raw_symbol.startswith("CRYPTO:"):
        return f"{raw_symbol.split(':', maxsplit=1)[1]}/USD"
    return raw_symbol


async def cache_signal(signal: Dict[str, Any]) -> None:
    encoded = json.dumps(signal)
    await redis_client.hset(REDIS_LATEST_HASH, signal["symbol"], encoded)
    await redis_client.lpush(REDIS_STREAM_KEY, encoded)
    await redis_client.ltrim(REDIS_STREAM_KEY, 0, REDIS_SIGNAL_HISTORY - 1)
    await redis_client.publish(REDIS_PUBSUB_CHANNEL, encoded)


async def publish_signal(channel: aio_pika.Channel, signal: Dict[str, Any]) -> None:
    message = aio_pika.Message(
        body=json.dumps(signal).encode("utf-8"),
        delivery_mode=DeliveryMode.PERSISTENT,
        timestamp=datetime.now(tz=timezone.utc),
    )
    await channel.default_exchange.publish(message, routing_key=SIGNAL_QUEUE_NAME)
    logger.info(
        "Published signal %s action=%s confidence=%.2f",
        signal["symbol"],
        signal["action"],
        signal["confidence"],
    )


async def handle_social_event(
    channel: aio_pika.Channel, payload: Dict[str, Any]
) -> None:
    text = payload.get("text", "")
    headline = payload.get("headline", "")
    logger.info("Analyzing sentiment for: %s", headline[:80] if headline else text[:80])

    # Save article to database
    article_id = await save_article(
        headline=headline or text[:200],
        summary=payload.get("summary"),
        text=text,
        url=payload.get("url"),
        source=payload.get("source", "social"),
        symbols=payload.get("symbols"),
        published_at=None,  # Could parse from payload if available
    )

    sentiment = await classify_sentiment(text)
    if not sentiment:
        logger.warning("Sentiment analysis failed or returned no results")
        return

    label = sentiment["label"]
    score = sentiment["score"]
    logger.info(
        "Sentiment result: label=%s, confidence=%.2f (threshold=%.2f)",
        label,
        score,
        MIN_SENTIMENT_CONFIDENCE,
    )

    if score < MIN_SENTIMENT_CONFIDENCE or label == "neutral":
        logger.info(
            "Signal filtered: label=%s, score=%.2f (below threshold or neutral)",
            label,
            score,
        )
        return

    action = "buy" if label.startswith("positive") else "sell"
    target_symbol = normalize_symbol(
        (payload.get("symbols") or [DEFAULT_TRADE_SYMBOL])[0]
    )

    signal_timestamp = datetime.now(timezone.utc)

    signal = {
        "symbol": target_symbol,
        "action": action,
        "confidence": round(score, 4),
        "timestamp": signal_timestamp.isoformat(),
        "sentiment": label,
        "headline": payload.get("headline"),
        "source": payload.get("source", "social"),
        "source_type": payload.get("source_type", "social"),
        "summary": payload.get("summary"),
        "url": payload.get("url"),
    }

    # Save signal to database
    await save_signal(
        symbol=target_symbol,
        action=action,
        confidence=round(score, 4),
        timestamp=signal_timestamp,
        sentiment=label,
        sentiment_score=score,
        headline=payload.get("headline"),
        summary=payload.get("summary"),
        url=payload.get("url"),
        source=payload.get("source", "social"),
        source_type=payload.get("source_type", "social"),
        article_id=article_id,
    )

    await publish_signal(channel, signal)
    await cache_signal(signal)


async def handle_market_event(payload: Dict[str, Any]) -> None:
    symbol = payload.get("symbol")
    if not symbol:
        logger.warning("Market event missing symbol, skipping")
        return
    bid_price = payload.get("bid_price")
    ask_price = payload.get("ask_price")
    logger.info(
        "Caching market quote: symbol=%s, bid=%s, ask=%s", symbol, bid_price, ask_price
    )
    await redis_client.hset("quotes:latest", symbol, json.dumps(payload))


async def handle_payload(channel: aio_pika.Channel, payload: Dict[str, Any]) -> None:
    source_type = payload.get("source_type")
    if source_type == "social":
        await handle_social_event(channel, payload)
    elif source_type == "quote":
        await handle_market_event(payload)
    else:
        logger.warning("Ignoring payload with unknown source_type=%s", source_type)


async def run() -> None:
    connection: aio_pika.RobustConnection | None = None
    channel: aio_pika.Channel | None = None
    try:
        connection = await aio_pika.connect_robust(RABBITMQ_URL)
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)
        raw_queue = await channel.declare_queue(RAW_QUEUE_NAME, durable=True)
        await channel.declare_queue(SIGNAL_QUEUE_NAME, durable=True)

        logger.info(
            "ML processor listening on %s and publishing to %s",
            RAW_QUEUE_NAME,
            SIGNAL_QUEUE_NAME,
        )

        async with raw_queue.iterator() as queue_iter:
            async for message in queue_iter:
                async with message.process():
                    try:
                        payload = json.loads(message.body)
                    except json.JSONDecodeError:
                        logger.warning("Received invalid JSON payload")
                        continue

                    source_type = payload.get("source_type", "unknown")
                    logger.info("Received message: source_type=%s", source_type)
                    await handle_payload(channel, payload)
    finally:
        if channel:
            await channel.close()
        if connection:
            await connection.close()
        await redis_client.close()
        await redis_client.wait_closed()  # type: ignore


if __name__ == "__main__":
    asyncio.run(run())
