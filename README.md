# projektowanie-uslug-dziedzinnowych

## Directory Structure

```bash
.
├── infrastructure/
│   ├── docker-compose.yaml # Main service definitions
│   ├── .env.example        # Example environment configuration
│   └── Makefile            # Helper scripts for setup 
├── dashboard/
├── services/
│   ├── api_gateway/
│   ├── finance_worker/
│   ├── ml_processor/
│   ├── social_worker/
│   └── trade_executor/
└── tests/
    ├── e2e/
    └── integration/
```

## Local Environment Setup

> [!NOTE]
> all below commands are executed from the `infrastructure/` directory.

### 1. Configure Environment Variables

Start by copying the example environment file:

```bash
cp .env.example .env
```

This creates a local `.env` file containing initial development variables.
Review the file and fill in any missing values - some services may fail to start without them.

**Required API Keys**

To use the Alpaca Trading API, create an account at [Alpaca](https://alpaca.markets/) and obtain your credentials.
- **Paper Account:** in the top-left corner of the dashboard, select or create a **Paper** account. This mode is for development and testing strategies - it does **not** involve real money.
- **API Keys:** Available under [Profile Settings &rarr; Manage Accounts](https://app.alpaca.markets/user/profile#manage-accounts)
  Each user can create up to **three** paper accounts.

> [!CAUTION]
> Never share or commit your API keys.

---
### 2. Build and Run Containers

Once all secrets are configured, build and start the local environment:

```bash
docker compose up --build
```

This will pull required images (if not cached) and start all services defined in the Docker Compose configuration.

> [!TIP]
> For more docker compose commands refer to [infrastructure/Makefile](infrastructure/Makefile) or [Docker Compose documentation](https://docs.docker.com/compose/)

## Local Services Development

Python services in this project use `uv` as the package manager.
For installation insttructions, see the official [uv documentation](https://github.com/astral-sh/uv?tab=readme-ov-file#installation).

To compile the dependencies for all services at once, run the following command from the **root project directory**.

```bash
make compile-all
```

This will generate or update `requirements.txt` for every service that contains a `uv.lock` file, ensuring all dependencies are in sync across the project.

## Signal Processing & Caching Pipeline

The system now implements the architecture from the provided diagram:

1. **Social Worker** pulls the latest crypto/news sentiment data from the Alpha Vantage `NEWS_SENTIMENT` feed, normalizes the payload, and pushes it into the shared `RAW_QUEUE_NAME` (RabbitMQ).
2. **Finance Worker** keeps streaming live quotes from Alpaca into the same raw queue.
3. **ML Processor** consumes messages from the raw queue, downloads the Hugging Face model [`mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis`](https://huggingface.co/mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis) locally via `transformers`, and fan-outs high-confidence signals by:
   - Publishing actionable orders to the `SIGNAL_QUEUE_NAME` for the risk manager/trade executor.
   - Caching the most recent signals, signal history, and quote snapshots inside Redis (`REDIS_URL`) while broadcasting live updates through a Redis pub/sub channel.
4. **Risk Manager / Trade Executor** validates every signal against its confidence gate and allowed symbol list before submitting the order to Alpaca.
5. **API Gateway** exposes the cached data via FastAPI and pushes real-time updates to the dashboard/websocket clients.

### FastAPI surface

| Endpoint | Description |
| --- | --- |
| `GET /health` | Verifies connectivity with Redis. |
| `GET /signals/latest` | Returns the last known signal per symbol from the Redis cache. |
| `GET /signals/history?limit=50` | Returns a rolling list of recent signals from the cache. |
| `POST /signals/manual` | Allows manual signal submission which is validated, cached, and published to the signal queue. |
| `WS /ws` | Streams a `bootstrap` payload with the current cache and then every new signal via Redis pub/sub. |

> [!TIP]
> Provide a Hugging Face API token through `HF_API_TOKEN` for higher rate limits, or leave it blank to use the public endpoint.
