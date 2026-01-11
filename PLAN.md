# Comprehensive Project Plan: Trading System Integration & Extension

## Current State Summary

### What's Working ✅
- **Data Ingestion Pipeline**: Finance Worker and Social Worker successfully stream data to RabbitMQ
- **ML Processing**: Sentiment analysis generates signals with confidence scores
- **Message Queuing**: RabbitMQ properly configured with durable queues
- **Redis Caching**: Pub/sub and caching working between ML Processor and API Gateway
- **API Gateway**: REST + WebSocket endpoints functional
- **Basic Infrastructure**: Docker Compose orchestrates all services

### Critical Gaps ❌
- **No Database Persistence**: PostgreSQL exists but never used - trades not stored
- **Stub Trade Execution**: Hardcoded position sizing (100.0), no order confirmation
- **Minimal Dashboard**: Only skeleton UI - no real-time displays, no data visualization
- **No Integration Tests**: E2E test directory empty, no service-to-service validation
- **Incomplete Environment Config**: `.env` missing many variables from `.env.example`
- **No Database Schema**: No migrations, tables, or initialization scripts

### Partial Implementations ⚠️
- **Trade Executor**: Consumes signals but doesn't persist or confirm orders
- **Dashboard WebSocket**: Connection exists but no UI to display data
- **Error Handling**: Minimal in most services, no retry logic
- **Risk Management**: Only confidence threshold + symbol whitelist

---

## Phase 1: Database Integration & Persistence

**Goal**: Make trades persistent and queryable

### 1.1 Create Database Schema
**Files to create:**
- `infrastructure/init-scripts/01_init_schema.sql`

**Schema design:**
```sql
-- Trades table
CREATE TABLE trades (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    action VARCHAR(4) NOT NULL CHECK (action IN ('buy', 'sell')),
    quantity NUMERIC(20, 8) NOT NULL,
    price NUMERIC(20, 8),
    confidence NUMERIC(5, 4) NOT NULL,
    sentiment VARCHAR(20),
    source VARCHAR(50),
    order_id VARCHAR(100),
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Signal history table (for analytics)
CREATE TABLE signal_history (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    action VARCHAR(4) NOT NULL,
    confidence NUMERIC(5, 4) NOT NULL,
    sentiment VARCHAR(20),
    headline TEXT,
    summary TEXT,
    url TEXT,
    source VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Positions table (current holdings)
CREATE TABLE positions (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) UNIQUE NOT NULL,
    quantity NUMERIC(20, 8) NOT NULL,
    avg_price NUMERIC(20, 8),
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_trades_symbol ON trades(symbol);
CREATE INDEX idx_trades_created_at ON trades(created_at DESC);
CREATE INDEX idx_signal_history_created_at ON signal_history(created_at DESC);
```

### 1.2 Update Trade Executor with Database Operations
**Files to modify:**
- `services/trade_executor/pyproject.toml` - Add `asyncpg` or `psycopg2`
- `services/trade_executor/src/db.py` - New file for database connection pool
- `services/trade_executor/src/trade_executor.py` - Add persistence after order submission
- `services/trade_executor/src/main.py` - Initialize database connection

**Key changes:**
1. Create async database connection pool on startup
2. After `submit_order()`, persist trade to `trades` table with order ID
3. Update position in `positions` table
4. Add error handling for database failures

### 1.3 Update API Gateway with Database Queries
**Files to modify:**
- `services/api_gateway/pyproject.toml` - Add `asyncpg` or `psycopg2`
- `services/api_gateway/src/main.py` - Add new endpoints:
  - `GET /trades` - Query executed trades
  - `GET /trades/{symbol}` - Trades for specific symbol
  - `GET /positions` - Current positions
  - `GET /signals/archive` - Historical signals from database

**Implementation:**
1. Create database connection pool in lifespan context
2. Add dependency injection for database connection
3. Implement query endpoints with pagination
4. Add Pydantic models for response serialization

### 1.4 Initialize Database in Docker Compose
**Files to modify:**
- `infrastructure/docker-compose.yaml` - Add volume mount for init scripts
- `infrastructure/Makefile` - Uncomment line 7 (create init-scripts directory)

**Changes:**
```yaml
db:
  volumes:
    - timescale_data:/var/lib/postgresql/data
    - ./init-scripts:/docker-entrypoint-initdb.d:ro  # Add this
```

---

## Phase 2: Complete Trade Executor Implementation

**Goal**: Replace stubs with real trading logic

### 2.1 Implement Position Sizing Logic
**File to modify:** `services/trade_executor/src/trade_executor.py`

**Replace `_calculate_quantity()` stub with:**
1. Query current account balance from Alpaca
2. Calculate risk per trade (e.g., 2% of portfolio)
3. Compute position size based on confidence:
   - Higher confidence = larger position (within risk limits)
   - Formula: `position_size = (account_value * risk_percent * confidence) / current_price`
4. Enforce max position size limits
5. Check existing positions to avoid over-concentration

### 2.2 Add Order Confirmation & Status Tracking
**Files to modify:**
- `services/trade_executor/src/trade_executor.py`
- `services/trade_executor/src/main.py`

**Implementation:**
1. After `submit_order()`, poll order status until filled/cancelled
2. Update database with final execution details (price, quantity, status)
3. Log execution metrics
4. Handle partial fills
5. Add timeout for order confirmation (30 seconds)
6. If order fails, update database with failure reason

### 2.3 Enhanced Risk Validation
**File to modify:** `services/trade_executor/src/risk_validator.py`

**Add additional checks:**
1. Maximum position size per symbol
2. Maximum total portfolio exposure
3. Daily trade limit
4. Cooldown period between trades on same symbol
5. Check account buying power before approving signal
6. Validate against current positions (don't over-accumulate)

### 2.4 Error Recovery & Retry Logic
**Files to modify:**
- `services/trade_executor/src/main.py`

**Add:**
1. Try-catch around order submission with exponential backoff
2. Dead-letter queue for failed signals
3. Circuit breaker pattern for Alpaca API failures
4. Graceful degradation when database is unavailable
5. Log all errors to structured logging system

---

## Phase 3: Dashboard Implementation

**Goal**: Build functional real-time trading dashboard

### 3.1 Pinia State Management
**Files to create:**
- `dashboard/src/stores/signals.ts` - Signal state management
- `dashboard/src/stores/positions.ts` - Position tracking
- `dashboard/src/stores/websocket.ts` - WebSocket connection state
- `dashboard/src/stores/trades.ts` - Trade history

**Signal Store Implementation:**
```typescript
export const useSignalStore = defineStore('signals', () => {
  const latest = ref<Record<string, Signal>>({})
  const history = ref<Signal[]>([])

  function updateLatest(signal: Signal) {
    latest.value[signal.symbol] = signal
  }

  function addToHistory(signal: Signal) {
    history.value.unshift(signal)
    if (history.value.length > 200) {
      history.value.pop()
    }
  }

  return { latest, history, updateLatest, addToHistory }
})
```

### 3.2 API Service Layer
**Files to create:**
- `dashboard/src/services/api.ts` - HTTP client with typed responses
- `dashboard/src/services/websocket.ts` - WebSocket manager with reconnection
- `dashboard/src/types/models.ts` - TypeScript interfaces for backend models

**Key features:**
1. Typed fetch wrappers for all API endpoints
2. Error handling and toast notifications
3. Loading state management
4. Automatic retry on network errors
5. WebSocket reconnection logic with exponential backoff

### 3.3 WebSocket Integration
**File to modify:** `dashboard/src/composables/useAPIGateway.ts`

**Enhance with:**
1. Connection status tracking (connecting, connected, disconnected, error)
2. Message type handling (bootstrap, signal_update)
3. Automatic reconnection with backoff
4. Heartbeat/ping to detect stale connections
5. Integration with Pinia stores to dispatch updates

### 3.4 Core UI Components
**Files to create in `dashboard/src/components/ui/`:**
- `SignalCard.vue` - Display individual signal with confidence meter
- `SignalTable.vue` - Sortable table of signals with filters
- `PositionCard.vue` - Current position display
- `TradeHistoryTable.vue` - Historical trades with pagination
- `ConfidenceMeter.vue` - Visual confidence indicator
- `ConnectionStatus.vue` - WebSocket connection indicator
- `Chart.vue` - Price/performance chart wrapper
- `ManualSignalForm.vue` - Form to submit manual signals

### 3.5 Implement Core Views

#### HomeView (Dashboard Overview)
**File to modify:** `dashboard/src/views/HomeView.vue`

**Display:**
- Connection status indicator
- Summary cards (total signals today, active positions, win rate)
- Latest 5 signals with confidence scores
- Quick action: Submit manual signal button

#### LiveView (Real-time Trading)
**File to modify:** `dashboard/src/views/trading/LiveView.vue`

**Display:**
- Real-time signal stream (auto-updating from WebSocket)
- Live chart of BTC/USD price
- Sentiment gauge (positive/negative ratio)
- Signal confidence distribution

#### PositionsView
**File to modify:** `dashboard/src/views/trading/PositionsView.vue`

**Display:**
- Table of current positions from API
- Unrealized P&L
- Close position buttons (connected to API)
- Position size visualization

#### HistoryView
**File to modify:** `dashboard/src/views/trading/HistoryView.vue`

**Display:**
- Paginated trade history from database
- Filters: date range, symbol, action
- Export to CSV button
- Trade details modal

#### SentimentView
**File to modify:** `dashboard/src/views/analytics/SentimentView.vue`

**Display:**
- Sentiment distribution chart
- Recent headlines with sentiment scores
- Confidence vs. outcome correlation
- Symbol-specific sentiment trends

---

## Phase 4: Integration Testing & Validation

**Goal**: Verify end-to-end system functionality

### 4.1 Integration Test Suite
**Files to create:**
- `tests/integration/test_full_pipeline.py` - E2E data flow test
- `tests/integration/test_rabbitmq_flow.py` - Queue message passing
- `tests/integration/test_database_persistence.py` - Trade storage validation
- `tests/integration/conftest.py` - Docker Compose test fixtures

**Test scenarios:**
1. **Full Pipeline Test**:
   - Start all services via docker-compose
   - Inject mock quote data to finance worker
   - Inject mock news to social worker
   - Verify signal generation in ml_processor
   - Verify signal cached in Redis
   - Verify signal consumed by trade_executor
   - Verify trade persisted to database
   - Verify WebSocket receives update

2. **Database Persistence Test**:
   - Submit test signal
   - Query trades table
   - Verify position updated
   - Check signal_history table

3. **WebSocket Flow Test**:
   - Connect dashboard WebSocket client
   - Verify bootstrap message received
   - Inject signal via API
   - Verify dashboard receives update

### 4.2 E2E Tests
**Files to create:**
- `tests/e2e/test_dashboard_flow.py` - Browser automation tests
- `tests/e2e/test_manual_signal.py` - Manual signal submission flow

**Using Playwright/Selenium:**
1. Open dashboard in browser
2. Verify connection status shows "connected"
3. Submit manual signal via form
4. Verify signal appears in live view
5. Verify position updated in positions view

### 4.3 Infrastructure Testing
**Files to modify:**
- `Makefile` - Implement test targets

**Update test commands:**
```makefile
test-integration:
    cd tests/integration && pytest -v

test-e2e:
    cd infrastructure && docker compose up -d
    cd tests/e2e && pytest -v
    cd infrastructure && docker compose down

test-health:
    @echo "Checking service health..."
    curl -f http://localhost:8000/health || exit 1
    curl -f http://localhost:15672/api/healthchecks/node || exit 1
    redis-cli -h localhost ping || exit 1
```

---

## Phase 5: Environment Configuration & Documentation

**Goal**: Ensure proper configuration and reproducibility

### 5.1 Fix Environment Configuration
**File to modify:** `infrastructure/.env`

**Add missing variables from `.env.example`:**
```bash
SIGNAL_QUEUE_NAME=signal.trade_executor
REDIS_PUBSUB_CHANNEL=signals:pubsub
REDIS_STREAM_KEY=signals:stream
REDIS_SIGNAL_HISTORY=200
SENTIMENT_MODEL_NAME=mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis
MIN_SENTIMENT_CONFIDENCE=0.55
DEFAULT_TRADE_SYMBOL=BTC/USD
ALLOWED_SYMBOLS=BTC/USD,ETH/USD,SOL/USD
SOCIAL_NEWS_TICKERS=CRYPTO:BTC,CRYPTO:ETH
SOCIAL_POLL_INTERVAL=60
SOCIAL_NEWS_LIMIT=50
```

### 5.2 Configuration Validation Script
**File to create:** `infrastructure/validate_env.sh`

**Script to check:**
1. All required env vars are set
2. API keys are not placeholder values
3. URLs are properly formatted
4. Numeric values are in valid ranges

### 5.3 Update Documentation
**Files to modify:**
- `README.md` - Add "Getting Started" quickstart section
- `CLAUDE.md` - Update with new database schema and endpoints

**Add to README:**
1. Prerequisites checklist
2. Step-by-step first-run instructions
3. Troubleshooting common issues
4. Testing instructions
5. Dashboard access URL

---

## Phase 6: Enhancements & Production Readiness

**Goal**: Polish and prepare for real-world use

### 6.1 Monitoring & Observability
**Add to services:**
1. Structured logging (JSON format)
2. Metrics endpoints (Prometheus-compatible)
3. Health check improvements (detailed status)
4. Request tracing IDs across services

### 6.2 Security Enhancements
**Implement:**
1. API Gateway authentication (API keys or JWT)
2. CORS configuration from environment variable
3. Rate limiting on endpoints
4. Input sanitization and validation
5. Secret management (consider using Infisical properly)

### 6.3 Performance Optimizations
**Improvements:**
1. ML Processor: Batch sentiment analysis requests
2. ML Processor: Preload model on startup (not first request)
3. API Gateway: Implement response caching
4. Trade Executor: Connection pooling for database
5. Dashboard: Implement virtual scrolling for large signal lists

### 6.4 Error Handling & Resilience
**Add across all services:**
1. Exponential backoff retry logic
2. Circuit breaker pattern for external APIs
3. Dead-letter queues for failed messages
4. Graceful degradation modes
5. Automatic reconnection for all network connections

---

## Implementation Priority & Sequence

### Sprint 1: Foundation (Week 1)
- **Day 1-2**: Phase 1.1-1.4 - Database schema and initialization
- **Day 3-4**: Phase 2.1-2.2 - Trade executor persistence and position sizing
- **Day 5**: Phase 5.1 - Fix environment configuration

### Sprint 2: Core Features (Week 2)
- **Day 1-2**: Phase 3.1-3.2 - Pinia stores and API service layer
- **Day 3-4**: Phase 3.3-3.4 - WebSocket integration and UI components
- **Day 5**: Phase 3.5 - Implement core views (Home, Live, Positions)

### Sprint 3: Integration & Testing (Week 3)
- **Day 1-2**: Phase 4.1 - Integration test suite
- **Day 3**: Phase 4.2 - E2E tests
- **Day 4**: Phase 2.3-2.4 - Enhanced risk validation and error recovery
- **Day 5**: Phase 4.3 - Infrastructure testing and validation

### Sprint 4: Polish & Production (Week 4)
- **Day 1-2**: Phase 3.5 - Complete remaining views (History, Sentiment, Analytics)
- **Day 3**: Phase 6.1-6.2 - Monitoring and security
- **Day 4**: Phase 6.3-6.4 - Performance and resilience
- **Day 5**: Phase 5.2-5.3 - Documentation and final validation

---

## Success Criteria

### Functional Requirements
- ✅ All services run without errors
- ✅ Signals flow from ingestion → processing → execution → storage
- ✅ Trades are persisted to database with order IDs
- ✅ Dashboard displays real-time signal updates
- ✅ Positions are trackable and closable via UI
- ✅ Manual signals can be submitted via dashboard
- ✅ Trade history is queryable and exportable

### Non-Functional Requirements
- ✅ End-to-end latency < 2 seconds (signal → dashboard update)
- ✅ System handles 100+ signals/hour without degradation
- ✅ All integration tests pass
- ✅ Services recover automatically from transient failures
- ✅ Dashboard is responsive and updates within 500ms of signal

### Acceptance Tests
1. Start fresh instance with `make setup && make up`
2. Verify all services healthy with `make health`
3. Open dashboard at http://localhost:3000
4. Verify connection status shows "Connected"
5. Wait for first signal to appear (from social worker)
6. Submit manual signal via dashboard
7. Verify trade appears in history view
8. Verify position updated in positions view
9. Run integration tests with `make test-integration` (all pass)
10. Run e2e tests with `make test-e2e` (all pass)

---

## Critical Files Reference

### Backend Services
- `services/trade_executor/src/trade_executor.py` - Position sizing, order confirmation
- `services/trade_executor/src/db.py` - Database operations (new file)
- `services/api_gateway/src/main.py` - New database endpoints
- `infrastructure/init-scripts/01_init_schema.sql` - Database schema (new file)

### Frontend
- `dashboard/src/stores/` - All Pinia stores (new files)
- `dashboard/src/services/api.ts` - API client (new file)
- `dashboard/src/components/ui/` - UI components (new files)
- `dashboard/src/views/` - All view implementations

### Testing
- `tests/integration/test_full_pipeline.py` - E2E integration test (new file)
- `tests/e2e/` - Browser automation tests (new files)

### Configuration
- `infrastructure/.env` - Complete environment configuration
- `infrastructure/docker-compose.yaml` - Database volume mount
- `Makefile` - Test command implementations
