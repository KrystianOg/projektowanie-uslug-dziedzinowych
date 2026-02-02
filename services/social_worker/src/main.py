import json
import logging
import os
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List

import httpx
import pika
from pika.adapters.blocking_connection import BlockingChannel

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [social-worker] %(levelname)s %(message)s"
)
logger = logging.getLogger(__name__)


def env_or_default(key: str, default: str) -> str:
    value = os.getenv(key, "").strip()
    return value or default


def env_int(key: str, default: int) -> int:
    raw = env_or_default(key, str(default))
    try:
        return int(raw)
    except ValueError:
        logger.warning("Invalid int for %s=%s. Falling back to %s", key, raw, default)
        return default


ALPHAVANTAGE_URL = env_or_default("SOCIAL_API_URL", "https://www.alphavantage.co/query")
ALPHAVANTAGE_API_KEY = env_or_default("ALPHAVANTAGE_API_KEY", "demo")
SOCIAL_NEWS_TICKERS = env_or_default("SOCIAL_NEWS_TICKERS", "CRYPTO:BTC")
SOCIAL_POLL_INTERVAL = env_int("SOCIAL_POLL_INTERVAL", 180)
SOCIAL_NEWS_LIMIT = env_int("SOCIAL_NEWS_LIMIT", 20)
DEFAULT_SYMBOL = env_or_default("DEFAULT_SOCIAL_SYMBOL", "BTC/USD")

RABBITMQ_HOST = env_or_default("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_USER = env_or_default("RABBITMQ_USER", "admin")
RABBITMQ_PASS = env_or_default("RABBITMQ_PASS", "admin")
RAW_QUEUE_NAME = env_or_default("RAW_QUEUE_NAME", "raw_data_queue")

_recent_ids: deque[str] = deque()
_recent_index: set[str] = set()
MAX_TRACKED_IDS = 256


def remember_event(event_id: str) -> bool:
    """Return True if event was already processed while keeping a bounded cache."""
    if not event_id:
        return False

    if event_id in _recent_index:
        return True

    _recent_ids.append(event_id)
    _recent_index.add(event_id)

    while len(_recent_ids) > MAX_TRACKED_IDS:
        removed = _recent_ids.popleft()
        _recent_index.discard(removed)

    return False


def connect_to_rabbitmq() -> BlockingChannel:
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host=RABBITMQ_HOST, credentials=credentials)
    )
    channel = connection.channel()
    channel.queue_declare(queue=RAW_QUEUE_NAME, durable=True)
    logger.info("Connected to RabbitMQ at %s", RABBITMQ_HOST)
    return channel


def fetch_latest_news() -> List[Dict[str, Any]]:
    params = {
        "function": "NEWS_SENTIMENT",
        "tickers": SOCIAL_NEWS_TICKERS,
        "sort": "LATEST",
        "limit": str(SOCIAL_NEWS_LIMIT),
        "apikey": ALPHAVANTAGE_API_KEY,
    }

    response = httpx.get(ALPHAVANTAGE_URL, params=params, timeout=30.0)
    response.raise_for_status()
    data = response.json()

    feed = data.get("feed", [])
    if not feed:
        logger.warning("Alpha Vantage returned no articles: %s", data.get("Note", ""))
    return feed


def parse_iso_timestamp(value: str) -> str:
    if not value:
        return datetime.now(timezone.utc).isoformat()
    try:
        parsed = datetime.strptime(value, "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
        return parsed.isoformat()
    except ValueError:
        logger.debug("Failed to parse timestamp '%s'", value)
        return datetime.now(timezone.utc).isoformat()


def normalize_symbol(raw_symbol: str | None) -> str:
    if not raw_symbol:
        return DEFAULT_SYMBOL

    if raw_symbol.startswith("CRYPTO:"):
        ticker = raw_symbol.split(":", maxsplit=1)[1]
        return f"{ticker}/USD"

    return raw_symbol


def to_queue_payload(article: Dict[str, Any]) -> Dict[str, Any] | None:
    text_parts: List[str] = [
        str(article.get("title") or "").strip(),
        str(article.get("summary") or "").strip(),
    ]
    composed_text = ". ".join([part for part in text_parts if part])
    if not composed_text:
        return None

    ticker_sentiment = article.get("ticker_sentiment") or []
    symbols: List[str] = []
    for ticker in ticker_sentiment:
        candidate = ticker.get("ticker")
        if candidate:
            symbols.append(normalize_symbol(candidate))

    event_id = article.get("time_published") or article.get("url", "")
    timestamp = parse_iso_timestamp(article.get("time_published", ""))

    payload: Dict[str, Any] = {
        "id": event_id,
        "source": "alpha_vantage_news",
        "source_type": "social",
        "headline": article.get("title"),
        "summary": article.get("summary"),
        "url": article.get("url"),
        "symbols": symbols or [DEFAULT_SYMBOL],
        "text": composed_text,
        "timestamp": timestamp,
        "topics": [topic.get("topic") for topic in article.get("topics", [])],
    }

    return payload


def publish_event(channel: BlockingChannel, payload: Dict[str, Any]) -> None:
    message_body = json.dumps(payload).encode("utf-8")
    channel.basic_publish(
        exchange="",
        routing_key=RAW_QUEUE_NAME,
        body=message_body,
        properties=pika.BasicProperties(delivery_mode=2),
    )
    logger.info(
        "Published social signal seed for %s (%s)",
        payload["symbols"][0],
        payload.get("headline"),
    )


def run_worker() -> None:
    try:
        channel = connect_to_rabbitmq()
    except Exception as exc:
        logger.error("Failed to connect to RabbitMQ: %s", exc)
        raise

    logger.info(
        "Starting social worker polling %s every %ss",
        SOCIAL_NEWS_TICKERS,
        SOCIAL_POLL_INTERVAL,
    )

    while True:
        try:
            articles = fetch_latest_news()
            for article in articles:
                payload = to_queue_payload(article)
                if not payload:
                    continue

                event_id = payload.get("id", "")
                if remember_event(event_id):
                    continue

                publish_event(channel, payload)

            time.sleep(SOCIAL_POLL_INTERVAL)
        except KeyboardInterrupt:
            logger.info("Social worker interrupted, shutting down.")
            break
        except Exception as exc:
            logger.exception("Error while collecting social data: %s", exc)
            time.sleep(min(SOCIAL_POLL_INTERVAL, 60))


if __name__ == "__main__":
    run_worker()
