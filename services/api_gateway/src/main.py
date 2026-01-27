import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal

import aio_pika
from aio_pika import DeliveryMode
from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
import redis.asyncio as redis

from .database import (
    get_signals_from_db,
    get_trades_from_db,
    get_articles_from_db,
    get_signal_stats,
    get_trade_stats,
)

origins = ["http://localhost:3000"]


def env_or_default(key: str, default: str) -> str:
    value = os.getenv(key, "").strip()
    return value or default


def env_int(key: str, default: int) -> int:
    raw = env_or_default(key, str(default))
    try:
        return int(raw)
    except ValueError:
        return default


RABBITMQ_HOST = env_or_default("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_USER = env_or_default("RABBITMQ_USER", "admin")
RABBITMQ_PASS = env_or_default("RABBITMQ_PASS", "admin")
RABBITMQ_URL = f"amqp://{RABBITMQ_USER}:{RABBITMQ_PASS}@{RABBITMQ_HOST}/"

SIGNAL_QUEUE_NAME = env_or_default("SIGNAL_QUEUE_NAME", "signal.trade_executor")
REDIS_URL = env_or_default("REDIS_URL", "redis://redis:6379/0")
REDIS_LATEST_HASH = env_or_default("REDIS_LATEST_HASH", "signals:latest")
REDIS_STREAM_KEY = env_or_default("REDIS_STREAM_KEY", "signals:stream")
REDIS_PUBSUB_CHANNEL = env_or_default("REDIS_PUBSUB_CHANNEL", "signals:pubsub")
REDIS_SIGNAL_HISTORY = env_int("REDIS_SIGNAL_HISTORY", 200)
DEFAULT_SYMBOL = env_or_default("DEFAULT_TRADE_SYMBOL", "BTC/USD")


class ManualSignalRequest(BaseModel):
    symbol: str = Field(default=DEFAULT_SYMBOL, min_length=2)
    action: Literal["buy", "sell"]
    confidence: float = Field(ge=0.0, le=1.0)
    note: str | None = None


class SignalResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    symbol: str
    action: str
    confidence: float
    timestamp: str
    headline: str | None = None
    sentiment: str | None = None
    source: str | None = None
    summary: str | None = None
    url: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    rabbit_connection = await aio_pika.connect_robust(RABBITMQ_URL)
    rabbit_channel = await rabbit_connection.channel()
    await rabbit_channel.declare_queue(SIGNAL_QUEUE_NAME, durable=True)
    app.state.redis = redis_client
    app.state.rabbit_channel = rabbit_channel
    app.state.rabbit_connection = rabbit_connection
    try:
        yield
    finally:
        await rabbit_channel.close()
        await rabbit_connection.close()
        await redis_client.close()
        await redis_client.wait_closed()  # type: ignore


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_redis(request: Request) -> redis.Redis:
    cache = getattr(request.app.state, "redis", None)
    if cache is None:
        raise HTTPException(status_code=503, detail="Cache unavailable")
    return cache


def get_channel(request: Request) -> aio_pika.Channel:
    channel = getattr(request.app.state, "rabbit_channel", None)
    if channel is None:
        raise HTTPException(status_code=503, detail="Signal queue unavailable")
    return channel


async def fetch_latest_signals(cache: redis.Redis) -> list[SignalResponse]:
    raw = await cache.hgetall(REDIS_LATEST_HASH)
    signals: list[SignalResponse] = []
    for value in raw.values():
        try:
            decoded = json.loads(value)
            signals.append(SignalResponse(**decoded))
        except (json.JSONDecodeError, TypeError):
            continue
    signals.sort(key=lambda item: item.timestamp, reverse=True)
    return signals


async def fetch_signal_history(cache: redis.Redis, limit: int) -> list[SignalResponse]:
    rows = await cache.lrange(REDIS_STREAM_KEY, 0, limit - 1)
    history: list[SignalResponse] = []
    for row in rows:
        try:
            history.append(SignalResponse(**json.loads(row)))
        except (json.JSONDecodeError, TypeError):
            continue
    return history


async def cache_signal(cache: redis.Redis, signal: SignalResponse) -> None:
    encoded = signal.model_dump_json()
    await cache.hset(REDIS_LATEST_HASH, signal.symbol, encoded)
    await cache.lpush(REDIS_STREAM_KEY, encoded)
    await cache.ltrim(REDIS_STREAM_KEY, 0, REDIS_SIGNAL_HISTORY - 1)
    await cache.publish(REDIS_PUBSUB_CHANNEL, encoded)


async def publish_signal(channel: aio_pika.Channel, signal: SignalResponse) -> None:
    message = aio_pika.Message(
        body=signal.model_dump_json().encode("utf-8"),
        delivery_mode=DeliveryMode.PERSISTENT,
    )
    await channel.default_exchange.publish(message, routing_key=SIGNAL_QUEUE_NAME)


RedisDep = Annotated[redis.Redis, Depends(get_redis)]
ChannelDep = Annotated[aio_pika.Channel, Depends(get_channel)]


@app.get("/health")
async def health_check(cache: RedisDep):
    try:
        await cache.ping()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "healthy"}


@app.get("/signals/latest", response_model=list[SignalResponse])
async def latest_signals(cache: RedisDep):
    return await fetch_latest_signals(cache)


@app.get("/signals/history", response_model=list[SignalResponse])
async def signal_history(cache: RedisDep, limit: int = 50):
    bounded_limit = max(1, min(limit, REDIS_SIGNAL_HISTORY))
    return await fetch_signal_history(cache, bounded_limit)


@app.post("/signals/manual", response_model=SignalResponse)
async def manual_signal(
    payload: ManualSignalRequest,
    cache: RedisDep,
    channel: ChannelDep,
):
    signal = SignalResponse(
        symbol=payload.symbol.upper(),
        action=payload.action,
        confidence=payload.confidence,
        timestamp=datetime.now(timezone.utc).isoformat(),
        headline=payload.note,
        sentiment="manual",
        source="dashboard",
    )
    await publish_signal(channel, signal)
    await cache_signal(cache, signal)
    return signal


@app.get("/db/signals")
async def get_signals(limit: int = 50, offset: int = 0):
    """Get signals from database with pagination."""
    return await get_signals_from_db(limit=min(limit, 200), offset=offset)


@app.get("/db/trades")
async def get_trades(limit: int = 50, offset: int = 0):
    """Get executed trades from database with pagination."""
    return await get_trades_from_db(limit=min(limit, 200), offset=offset)


@app.get("/db/articles")
async def get_articles(limit: int = 50, offset: int = 0):
    """Get articles from database with pagination."""
    return await get_articles_from_db(limit=min(limit, 200), offset=offset)


@app.get("/db/stats")
async def get_stats():
    """Get statistics about signals and trades."""
    signal_stats = await get_signal_stats()
    trade_stats = await get_trade_stats()
    return {
        "signals": signal_stats,
        "trades": trade_stats,
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, cache: RedisDep):
    await websocket.accept()
    latest = await fetch_latest_signals(cache)
    await websocket.send_json(
        {"type": "bootstrap", "signals": [signal.model_dump() for signal in latest]}
    )

    pubsub = cache.pubsub()
    await pubsub.subscribe(REDIS_PUBSUB_CHANNEL)

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            data = message["data"]
            if isinstance(data, bytes):
                await websocket.send_bytes(data)
            else:
                await websocket.send_text(str(data))
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(REDIS_PUBSUB_CHANNEL)
        await pubsub.close()
