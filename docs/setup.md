# Development Setup Guide

This guide will help you set up your local development environment for the Trading System.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Detailed Setup](#detailed-setup)
- [Running Services](#running-services)
- [Common Issues](#common-issues)
- [Development Workflow](#development-workflow)

## Prerequisites

### Required Tools

1. **Docker & Docker Compose**

   ```bash
   # Verify installation
   docker --version         # I was working with 29.1.5
   docker compose version   # I was working with v5.0.2
   ```

### For Local Development (Optional but Recommended)

1. **Python 3.11+**

   ```bash
   python --version  # Should be 3.11+
   ```

2. **uv (Python Package Manager)**

   [uv installation docs](https://docs.astral.sh/uv/getting-started/installation/)

   ```bash
   # Install uv
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Verify
   uv --version
   ```

3. **Node.js 18+ and Yarn**

   ```bash
   # Install Node.js from https://nodejs.org/
   node --version  # Should be 18+

   # Install Yarn
   npm install -g yarn
   yarn --version
   ```

4. **Make**

   ```bash
   # Usually pre-installed on macOS/Linux
   # For Windows: install via chocolatey or use WSL
   make --version
   ```

## Quick Start

### Using Docker (Recommended for First-Time Setup)

```bash
# 1. Clone the repository
git clone git@github.com:KrystianOg/projektowanie-uslug-dziedzinowych.git
cd projektowanie-uslug-dziedzinowych

cd infrastructure/

# 2. Copy environment configuration
cp .env.example .env

# 3. Start all services
make up

# 4. Verify services are running
make ps

# 5. View logs
make logs

# 6. Access the dashboard
# Open http://localhost:3000 in your browser
```

That's it! All services should now be running.

### Stopping Services

```bash
# Stop all services
make down

# Stop and remove all data (fresh start)
make clean
```

## Detailed Setup

### 1. Environment Configuration

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

**Minimum required configuration**:

```bash
# .env
ENVIRONMENT=development
LOG_LEVEL=DEBUG

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# PostgreSQL
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=trading_system
POSTGRES_USER=postgres
POSTGRES_PASSWORD=devpassword

# Trading mode (always use paper for development!)
TRADING_MODE=paper
ENABLE_AUTO_TRADING=false
```

**Optional but recommended** (for full functionality):

```bash
# External API Keys
ALPHA_VANTAGE_API_KEY=your_key_here
TWITTER_BEARER_TOKEN=your_token_here
```

> 💡 **Tip**: You can get free API keys from:
>
> - Alpha Vantage: <https://www.alphavantage.co/support/#api-key>
> - Twitter: <https://developer.twitter.com/>

### 2. Service-Specific Configuration

Each service can have its own `.env` file:

```bash
# API Gateway
cp services/api_gateway/.env.example services/api_gateway/.env

# Finance Worker
cp services/finance_worker/.env.example services/finance_worker/.env

# Social Worker
cp services/social_worker/.env.example services/social_worker/.env

# ML Processor
cp services/ml_processor/.env.example services/ml_processor/.env

# Trade Executor
cp services/trade_executor/.env.example services/trade_executor/.env
```

### 3. Docker Setup

**Start infrastructure only** (useful for running services locally):

```bash
make infra-up
```

This starts:

- PostgreSQL on port 5432
- Redis on port 6379

**Start all services**:

```bash
make up
```

This starts all services including the dashboard.

**Check service status**:

```bash
make ps
```

Expected output:

```sh
NAME                    STATUS              PORTS
postgres                running             5432:5432
redis                   running             6379:6379
api-gateway             running             8000:8000
finance-worker          running             8001:8001
social-worker           running             8002:8002
ml-processor            running             8003:8003
trade-executor          running             8004:8004
dashboard               running             3000:3000
```

### 4. Local Development Setup (Without Docker)

For faster iteration and debugging, run services locally:

#### Backend Services

```bash
# Navigate to a service directory
cd services/finance_worker

# Install dependencies with uv
uv sync

# Run the service
uv run python -m src.main
```

**Service Ports** (when running locally):

- API Gateway: <http://localhost:8000>
- Finance Worker: <http://localhost:8001>
- Social Worker: <http://localhost:8002>
- ML Processor: <http://localhost:8003>
- Trade Executor: <http://localhost:8004>

#### Dashboard

```bash
cd dashboard

# Install dependencies
yarn install

# Run development server
yarn dev

# Open http://localhost:3000
```

### 5. Database Setup

**Initialize the database**:

```bash
# With Docker
make db-init

# Manually
psql -h localhost -U postgres -d trading_system -f infrastructure/init.sql
```

**Connect to the database**:

```bash
# Using Docker
make db-shell

# Or use psql directly
psql postgresql://postgres:devpassword@localhost:5432/trading_system
```

**Useful database commands**:

```sql
-- List all tables
\dt

-- View trades
SELECT * FROM trades ORDER BY executed_at DESC LIMIT 10;

-- View market data
SELECT * FROM market_data WHERE symbol = 'AAPL' ORDER BY timestamp DESC LIMIT 10;

-- Check database size
SELECT pg_size_pretty(pg_database_size('trading_system'));
```

### 6. Redis Setup

**Connect to Redis**:

```bash
# Using Docker
make redis-shell

# Or use redis-cli directly
redis-cli -h localhost -p 6379
```

**Useful Redis commands**:

```bash
# List all keys
KEYS *

# Get cached market data
GET market_data:AAPL

# Monitor real-time commands
MONITOR

# Subscribe to a channel
SUBSCRIBE market_data

# Check memory usage
INFO memory
```

## Running Services

### Development Mode

**Run with hot reload** (services restart on code changes):

```bash
# Backend services already have auto-reload enabled in development

# Dashboard with hot reload
cd dashboard
yarn dev
```

### Running Specific Services

```bash
# Start only infrastructure
make infra-up

# Start only API Gateway
docker-compose up api_gateway

# Start multiple services
docker-compose up finance_worker social_worker
```

### Running Tests

```bash
# Run all tests
make test

# Run unit tests only
pytest tests/unit -v

# Run integration tests
pytest tests/integration -v

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/unit/test_risk_validator.py -v
```

### Checking Logs

```bash
# All services
make logs

# Specific service
docker-compose logs -f finance_worker

# Last 100 lines
docker-compose logs --tail=100 finance_worker

# Follow logs for multiple services
docker-compose logs -f api_gateway finance_worker
```

## Common Issues

### Issue: Port Already in Use

**Error**: `Bind for 0.0.0.0:5432 failed: port is already allocated`

**Solution**:

```bash
# Find what's using the port
lsof -i :5432  # macOS/Linux
netstat -ano | findstr :5432  # Windows

# Kill the process or change the port in docker-compose.yaml
```

### Issue: Database Connection Failed

**Error**: `could not connect to server: Connection refused`

**Solution**:

```bash
# Ensure PostgreSQL is running
docker-compose ps postgres

# Restart PostgreSQL
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

### Issue: Redis Connection Failed

**Error**: `Error connecting to Redis`

**Solution**:

```bash
# Ensure Redis is running
docker-compose ps redis

# Test connection
redis-cli -h localhost ping
# Should return: PONG

# Restart Redis
docker-compose restart redis
```

### Issue: Permission Denied (Docker)

**Error**: `permission denied while trying to connect to the Docker daemon socket`

**Solution**:

```bash
# Add your user to docker group (Linux)
sudo usermod -aG docker $USER
newgrp docker

# Or run with sudo (not recommended for development)
sudo docker-compose up
```

### Issue: Module Not Found (Python)

**Error**: `ModuleNotFoundError: No module named 'src'`

**Solution**:

```bash
# Ensure you're in the service directory
cd services/finance_worker

# Install dependencies
uv sync

# Run with uv
uv run python -m src.main
```

### Issue: Node Modules Not Found

**Error**: `Error: Cannot find module '@vue/...'`

**Solution**:

```bash
cd dashboard

# Remove old node_modules
rm -rf node_modules

# Reinstall
yarn install

# Clear cache if needed
yarn cache clean
```

### Issue: API Returns 404

**Problem**: All API endpoints return 404

**Solution**:

```bash
# Check if API Gateway is running
curl http://localhost:8000/health

# Check docker-compose logs
docker-compose logs api_gateway

# Restart the service
docker-compose restart api_gateway
```

## Development Workflow

### 1. Making Code Changes

**Backend Services**:

```bash
# 1. Navigate to service
cd services/finance_worker

# 2. Make changes to code in src/

# 3. Services auto-reload in development mode
# Or manually restart:
docker-compose restart finance_worker

# 4. Check logs
docker-compose logs -f finance_worker
```

**Dashboard**:

```bash
# Changes auto-reload with yarn dev
cd dashboard
# Edit files in src/
# Browser automatically refreshes
```

### 2. Adding a New Dependency

**Python**:

```bash
cd services/finance_worker

# Add dependency
uv add requests

# Or manually edit pyproject.toml and run:
uv sync

# Rebuild Docker image
docker-compose build finance_worker
```

**JavaScript**:

```bash
cd dashboard

# Add dependency
yarn add axios

# Rebuild Docker image (if needed)
docker-compose build dashboard
```

### 3. Database Migrations

```bash
# Create a new migration file
touch infrastructure/migrations/002_add_user_table.sql

# Apply migration
psql -h localhost -U postgres -d trading_system -f infrastructure/migrations/002_add_user_table.sql

# Or use make command (if configured)
make db-migrate
```

### 4. Debugging

**Python Services**:

```bash
# Add breakpoint in code
import pdb; pdb.set_trace()

# Run service locally (not in Docker)
cd services/finance_worker
uv run python -m src.main

# Or use debugger in VS Code/PyCharm
```

**Dashboard**:

```bash
# Use browser DevTools
# Add debugger statement in code
debugger;

# Or use Vue DevTools extension
```

### 5. Testing Your Changes

```bash
# Run tests
pytest tests/

# Run linters
make lint

# Check types
mypy src/

# Format code
black src/
ruff check src/ --fix
```

## IDE Setup

### VS Code

**Recommended Extensions**:

```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "Vue.volar",
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "ms-azuretools.vscode-docker"
  ]
}
```

**Settings** (`.vscode/settings.json`):

```json
{
  "python.defaultInterpreterPath": ".venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": false,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "[python]": {
    "editor.defaultFormatter": "ms-python.python"
  },
  "[vue]": {
    "editor.defaultFormatter": "Vue.volar"
  }
}
```

### PyCharm

1. **Configure Python Interpreter**:
   - Settings → Project → Python Interpreter
   - Add local interpreter from `.venv`

2. **Configure Docker**:
   - Settings → Build, Execution, Deployment → Docker
   - Add Docker connection

3. **Enable Vue.js support**:
   - Settings → Languages & Frameworks → JavaScript → Vue.js

## Next Steps

Now that your environment is set up:

1. Read the [Architecture Overview](../architecture/overview.md)
2. Check out [Testing Guide](./testing.md)
3. Review [Contributing Guidelines](../../CONTRIBUTING.md)
4. Try making a simple change and running tests
5. Explore the API documentation at <http://localhost:8000/docs>

## Getting Help

- **Documentation**: Check the [docs/](../) folder
- **Issues**: Search existing GitHub issues
- **Discussions**: GitHub Discussions for questions
- **Logs**: Always check service logs when debugging

Happy coding! 🚀
