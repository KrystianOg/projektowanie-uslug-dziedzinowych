# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an **algorithmic trading system** that ingests financial market data and social media sentiment to generate trading signals. The system uses machine learning-based sentiment analysis to make automated trading decisions through the Alpaca API.

**Key Technologies:**
- Python 3.13+ with `uv` package manager for backend services
- Vue 3 + TypeScript + Vite for dashboard frontend
- Docker Compose for local development
- RabbitMQ for message queuing
- Redis for caching and pub/sub
- PostgreSQL for persistence
- Alpaca API for trading (paper trading mode)
- Hugging Face Transformers for sentiment analysis

## Common Commands

### Infrastructure (run from `infrastructure/` directory)

```bash
# Initial setup - creates .env file from template
make setup

# Start all services in detached mode
make up

# Start with live logs (development mode)
make dev

# View logs from running services
make logs

# Check service health status
make health

# Stop all services
make down

# Restart all services
make restart

# Run tests inside containers
make test

# Clean up containers and volumes (destructive)
make clean
```

Alternatively, use Docker Compose directly:
```bash
docker compose up --build    # Build and start
docker compose down          # Stop services
docker compose ps            # List running services
```

### Python Services (run from project root)

```bash
# Compile requirements.txt for all services at once
make compile-all

# This finds all services with uv.lock and generates requirements.txt
# Equivalent to: find services -type f -name "uv.lock" -execdir uv pip compile pyproject.toml -o requirements.txt \;
```

**Individual service development:**
```bash
cd services/<service_name>
uv sync                      # Install dependencies from uv.lock
uv pip compile pyproject.toml -o requirements.txt  # Update requirements.txt
```

### Dashboard (Vue frontend)

```bash
cd dashboard

# Install dependencies (uses Yarn 4.10.3)
yarn install

# Development server with hot reload
yarn dev

# Type checking
yarn type-check

# Build for production
yarn build

# Run unit tests
yarn test:unit

# Lint and fix code
yarn lint

# Format code
yarn format
```

### Testing (run from project root)

```bash
# Placeholders for integration/e2e tests
make test-integration
make test-e2e
make test-health
```

## Architecture Overview

### System Flow

```
Data Sources (Alpaca, Social Media APIs)
    ↓
Ingestion Layer (Finance Worker, Social Worker)
    ↓
RabbitMQ (raw_data_queue)
    ↓
ML Processor (Sentiment Analysis)
    ↓
RabbitMQ (signal.trade_executor) + Redis Cache
    ↓
Trade Executor (Risk Validation) → Alpaca API
    ↓
API Gateway (FastAPI) ← Redis Pub/Sub
    ↓
Dashboard (Real-time WebSocket)
```

### Five Core Services

**1. Finance Worker** (`services/finance_worker/`)
- Streams live crypto quotes from Alpaca WebSocket API
- Publishes normalized quote data to `raw_data_queue`
- Uses blocking Pika for RabbitMQ

**2. Social Worker** (`services/social_worker/`)
- Polls Alpha Vantage NEWS_SENTIMENT API for crypto news
- Deduplicates events using bounded cache (256 event IDs)
- Publishes news data to `raw_data_queue`
- Configurable via `SOCIAL_POLL_INTERVAL`, `SOCIAL_NEWS_LIMIT`, `SOCIAL_NEWS_TICKERS`

**3. ML Processor** (`services/ml_processor/`)
- Consumes raw data from `raw_data_queue`
- Runs sentiment analysis using Hugging Face model: `mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis`
- Filters signals by confidence threshold (`MIN_SENTIMENT_CONFIDENCE`, default 0.55) and sentiment (must not be "neutral")
- Publishes trading signals to `signal.trade_executor` queue
- Caches signals in Redis and broadcasts via Redis pub/sub
- Uses async aio-pika

**4. Trade Executor** (`services/trade_executor/`)
- Consumes signals from `signal.trade_executor` queue
- Validates signals through `RiskValidator`: checks confidence threshold and symbol whitelist (`ALLOWED_SYMBOLS`)
- Submits market orders to Alpaca API (paper trading mode)
- Logs trade execution to PostgreSQL
- Uses strict `Signal` dataclass for validation

**5. API Gateway** (`services/api_gateway/`)
- FastAPI REST API and WebSocket server
- Exposes endpoints:
  - `GET /health` - Redis connectivity check
  - `GET /signals/latest` - Latest signal per symbol from Redis hash
  - `GET /signals/history?limit=50` - Signal history from Redis list
  - `POST /signals/manual` - Manual signal submission (validates, caches, publishes)
  - `WS /ws` - Real-time signal streaming via Redis pub/sub
- Bootstrap WebSocket: sends current cache snapshot, then streams live updates

### Message Queue Design

**Two RabbitMQ Queues:**

1. **raw_data_queue** (configurable via `RAW_QUEUE_NAME`)
   - Producers: Finance Worker, Social Worker
   - Consumer: ML Processor
   - Message types: `source_type: "quote"` or `source_type: "social"`

2. **signal.trade_executor** (configurable via `SIGNAL_QUEUE_NAME`)
   - Producers: ML Processor, API Gateway (manual signals)
   - Consumer: Trade Executor
   - Contains validated trading signals with confidence scores

**All queues are durable** (`durable=True`) with persistent messages (`delivery_mode=2`).

### Redis Caching Strategy

**Four Redis data structures:**

1. **signals:latest** (Hash) - Latest signal per symbol, accessed via `HGETALL`
2. **signals:stream** (List) - Rolling signal history (FIFO), limited to `REDIS_SIGNAL_HISTORY` entries (default 200)
3. **signals:pubsub** (Pub/Sub Channel) - Real-time signal broadcast to dashboard
4. **quotes:latest** (Hash) - Latest market quotes per symbol

**Cache update pattern (in ML Processor):**
```python
await redis_client.hset(REDIS_LATEST_HASH, signal["symbol"], json.dumps(signal))
await redis_client.lpush(REDIS_STREAM_KEY, json.dumps(signal))
await redis_client.ltrim(REDIS_STREAM_KEY, 0, REDIS_SIGNAL_HISTORY - 1)
await redis_client.publish(REDIS_PUBSUB_CHANNEL, json.dumps(signal))
```

### Environment Configuration

All services use environment variables with defaults. Key variables:

**RabbitMQ:**
- `RABBITMQ_HOST`, `RABBITMQ_USER`, `RABBITMQ_PASS`
- `RAW_QUEUE_NAME` (default: "raw_data_queue")
- `SIGNAL_QUEUE_NAME` (default: "signal.trade_executor")

**Redis:**
- `REDIS_URL` (default: "redis://redis:6379")
- `REDIS_LATEST_HASH` (default: "signals:latest")
- `REDIS_STREAM_KEY` (default: "signals:stream")
- `REDIS_PUBSUB_CHANNEL` (default: "signals:pubsub")
- `REDIS_SIGNAL_HISTORY` (default: 200)

**Trading:**
- `ALPACA_API_KEY`, `ALPACA_SECRET` (required for Alpaca paper trading)
- `MIN_SENTIMENT_CONFIDENCE` (default: 0.55)
- `ALLOWED_SYMBOLS` (comma-separated, e.g., "BTC/USD,ETH/USD")
- `DEFAULT_TRADE_SYMBOL` (default: "BTC/USD")

**ML Model:**
- `SENTIMENT_MODEL_NAME` (default: "mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis")
- `HF_API_TOKEN` (optional, for higher Hugging Face rate limits)

**Social Worker:**
- `ALPHAVANTAGE_API_KEY` (required)
- `SOCIAL_NEWS_TICKERS` (comma-separated symbols)
- `SOCIAL_POLL_INTERVAL` (seconds, default: 60)
- `SOCIAL_NEWS_LIMIT` (articles per poll, default: 50)

See `infrastructure/.env.example` for full list.

## Service Development Patterns

### No Shared Library
There is **no shared codebase** between services. Common patterns are replicated across services:

- **Environment helpers:** `env_or_default()`, `env_int()`, `env_float()` functions
- **RabbitMQ connection:** Async services use `aio_pika.connect_robust()`, blocking services use `pika.BlockingConnection()`
- **Signal models:** ML Processor/API Gateway use dicts, Trade Executor uses strict dataclass

### Adding a New Service

1. Create service directory: `services/new_service/`
2. Add `pyproject.toml` with dependencies
3. Create `src/main.py` as entry point
4. Add `Dockerfile` (copy from existing service)
5. Register in `infrastructure/docker-compose.yaml`:
   ```yaml
   new_service:
     build:
       context: ../services/new_service
     environment:
       - RABBITMQ_HOST=${RABBITMQ_HOST}
       # ... other env vars
     depends_on:
       rabbitmq:
         condition: service_healthy
     networks:
       - trading_net
   ```
6. Run `make compile-all` from root to generate `requirements.txt`

### Testing

Test structure mirrors service structure:
- `tests/unit/` - Unit tests for individual services
- `tests/integration/` - Integration tests (Redis, sentiment model)
- `tests/conftest.py` - Shared pytest fixtures
- `tests/tools/` - Helper scripts (e.g., `generate_sentiment_report.py`)

Run tests inside containers:
```bash
cd infrastructure
make test  # Runs pytest in api_gateway, ml_processor, trade_executor containers
```

## Important Alpaca Setup Notes

**Always use paper trading account:**
1. Create account at https://alpaca.markets/
2. Switch to "Paper" account in top-left dropdown (not Live!)
3. Get API keys from Profile Settings → Manage Accounts
4. Each user can create up to **three** paper accounts
5. Never commit API keys to version control

## Dashboard WebSocket Protocol

The dashboard connects to `ws://localhost:8000/ws` and receives:

1. **Bootstrap message** (on connection):
   ```json
   {
     "latest": {"BTC/USD": {...}, "ETH/USD": {...}},
     "history": [{...}, {...}, ...]
   }
   ```

2. **Live signal updates** (via Redis pub/sub):
   ```json
   {
     "symbol": "BTC/USD",
     "action": "buy",
     "confidence": 0.87,
     "sentiment": "positive",
     "headline": "...",
     "timestamp": "2024-01-01T00:00:00Z"
   }
   ```

## Directory Structure Reference

```
.
├── infrastructure/
│   ├── docker-compose.yaml       # Service orchestration
│   ├── .env.example              # Environment template
│   └── Makefile                  # Infrastructure commands
├── services/
│   ├── api_gateway/              # FastAPI REST/WebSocket server
│   ├── finance_worker/           # Alpaca quote stream ingestion
│   ├── ml_processor/             # Sentiment analysis & signal generation
│   ├── social_worker/            # News sentiment data collection
│   └── trade_executor/           # Risk validation & order execution
├── dashboard/                    # Vue 3 frontend
│   ├── src/
│   └── package.json              # Uses Yarn 4.10.3
├── tests/
│   ├── unit/                     # Service-specific unit tests
│   ├── integration/              # Cross-service integration tests
│   └── conftest.py               # Shared fixtures
└── Makefile                      # Root-level commands
```
