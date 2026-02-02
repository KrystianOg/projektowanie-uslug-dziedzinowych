<script setup lang="ts">
import { computed, onMounted } from "vue";
import { storeToRefs } from "pinia";
import { useTradingStore } from "@/stores/trading";
import { useAPIGateway } from "@/composables/useAPIGateway";

const store = useTradingStore();
const { reconnect } = useAPIGateway();

const { signals, quotes, connectionStatus, lastError, lastMessageTime } =
  storeToRefs(store);

const formatTime = (dateStr: string) => {
  return new Date(dateStr).toLocaleTimeString();
};

const formatPrice = (price: number) => {
  if (price === undefined || price === null) return "-";
  return price.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
};

const formatTimestamp = (dateStr: string) => {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const seconds = Math.floor(diff / 1000);

  if (seconds < 5) return "Just now";
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  return date.toLocaleTimeString();
};

const connectionStatusClass = computed(() => ({
  "status-connected": connectionStatus.value === "connected",
  "status-connecting": connectionStatus.value === "connecting",
  "status-disconnected": connectionStatus.value === "disconnected",
  "status-error": connectionStatus.value === "error",
}));

const quotesList = computed(() => {
  return Object.entries(quotes.value).map(([, quote]) => quote);
});

const lastUpdateFormatted = computed(() => {
  if (!lastMessageTime.value) return "Never";
  return formatTimestamp(lastMessageTime.value.toISOString());
});

onMounted(() => {
  // WebSocket connection is initiated by useAPIGateway
});
</script>

<template>
  <main class="live-view">
    <div class="header">
      <h1>Live Trading Dashboard</h1>
      <div class="connection-info">
        <div class="connection-status" :class="connectionStatusClass">
          <span class="status-dot"></span>
          <span class="status-text">{{ connectionStatus }}</span>
        </div>
        <span class="last-update">Last update: {{ lastUpdateFormatted }}</span>
        <button
          v-if="connectionStatus !== 'connected'"
          @click="reconnect"
          class="reconnect-btn"
        >
          Reconnect
        </button>
      </div>
    </div>

    <div v-if="lastError" class="error-banner">
      {{ lastError }}
    </div>

    <!-- Live Quotes Section -->
    <section class="section">
      <h2>Live Market Quotes</h2>
      <div class="quotes-grid">
        <div v-for="quote in quotesList" :key="quote.symbol" class="quote-card">
          <div class="quote-symbol">{{ quote.symbol }}</div>
          <div class="quote-prices">
            <div class="price-row">
              <span class="price-label">Bid</span>
              <span class="price-value bid"
                >${{ formatPrice(quote.bid_price) }}</span
              >
            </div>
            <div class="price-row">
              <span class="price-label">Ask</span>
              <span class="price-value ask"
                >${{ formatPrice(quote.ask_price) }}</span
              >
            </div>
          </div>
          <div class="quote-time">{{ formatTime(quote.timestamp) }}</div>
        </div>
        <div v-if="quotesList.length === 0" class="empty-state">
          Waiting for market quotes...
        </div>
      </div>
    </section>

    <!-- Live Signals Section -->
    <section class="section">
      <h2>Live Trading Signals</h2>
      <div class="signals-feed">
        <div
          v-for="(signal, index) in signals.slice(0, 20)"
          :key="`${signal.timestamp}-${index}`"
          class="signal-card"
          :class="signal.action"
        >
          <div class="signal-header">
            <span class="signal-symbol">{{ signal.symbol }}</span>
            <span class="action-badge" :class="signal.action">
              {{ signal.action.toUpperCase() }}
            </span>
            <span class="confidence-badge">
              {{ (signal.confidence * 100).toFixed(0) }}%
            </span>
          </div>
          <div class="signal-body">
            <p class="signal-headline">
              {{ signal.headline || "No headline available" }}
            </p>
            <div class="signal-meta">
              <span
                v-if="signal.sentiment"
                class="sentiment-tag"
                :class="getSentimentClass(signal.sentiment)"
              >
                {{ signal.sentiment }}
              </span>
              <span v-if="signal.source" class="source-tag">{{
                signal.source
              }}</span>
              <span class="signal-time">{{
                formatTimestamp(signal.timestamp)
              }}</span>
            </div>
          </div>
        </div>
        <div v-if="signals.length === 0" class="empty-state">
          Waiting for trading signals...
        </div>
      </div>
    </section>
  </main>
</template>

<script lang="ts">
function getSentimentClass(sentiment?: string): string {
  if (!sentiment) return "";
  const s = sentiment.toLowerCase();
  if (s.includes("positive")) return "sentiment-positive";
  if (s.includes("negative")) return "sentiment-negative";
  return "sentiment-neutral";
}
</script>

<style scoped>
.live-view {
  padding: 2rem;
  max-width: 1400px;
  margin: 0 auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
  flex-wrap: wrap;
  gap: 1rem;
}

.header h1 {
  margin: 0;
  font-size: 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.connection-info {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  border-radius: 20px;
  font-weight: 600;
  font-size: 0.875rem;
  text-transform: capitalize;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  animation: pulse 2s infinite;
}

.status-connected {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-connected .status-dot {
  background: #4caf50;
}

.status-connecting {
  background: #fff3e0;
  color: #ef6c00;
}

.status-connecting .status-dot {
  background: #ff9800;
}

.status-disconnected {
  background: #f5f5f5;
  color: #757575;
}

.status-disconnected .status-dot {
  background: #9e9e9e;
  animation: none;
}

.status-error {
  background: #ffebee;
  color: #c62828;
}

.status-error .status-dot {
  background: #f44336;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.last-update {
  font-size: 0.875rem;
  color: #666;
}

.reconnect-btn {
  padding: 0.5rem 1rem;
  background: #2196f3;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.875rem;
  font-weight: 600;
  transition: background 0.2s;
}

.reconnect-btn:hover {
  background: #1976d2;
}

.error-banner {
  background: #ffebee;
  color: #c62828;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 2rem;
  font-weight: 500;
}

.section {
  margin-bottom: 2rem;
}

.section h2 {
  margin: 0 0 1rem 0;
  font-size: 1.25rem;
  color: #333;
}

/* Quotes Grid */
.quotes-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 1rem;
}

.quote-card {
  background: white;
  border-radius: 12px;
  padding: 1.25rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: all 0.3s;
}

.quote-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.quote-symbol {
  font-size: 1.125rem;
  font-weight: 700;
  font-family: monospace;
  margin-bottom: 0.75rem;
  color: #1a1a1a;
}

.quote-prices {
  margin-bottom: 0.5rem;
}

.price-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.25rem;
}

.price-label {
  font-size: 0.75rem;
  color: #666;
  text-transform: uppercase;
}

.price-value {
  font-size: 1rem;
  font-weight: 600;
  font-family: monospace;
}

.price-value.bid {
  color: #4caf50;
}

.price-value.ask {
  color: #f44336;
}

.quote-time {
  font-size: 0.75rem;
  color: #999;
  text-align: right;
}

/* Signals Feed */
.signals-feed {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.signal-card {
  background: white;
  border-radius: 12px;
  padding: 1.25rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  border-left: 4px solid transparent;
  transition: all 0.3s;
}

.signal-card.buy {
  border-left-color: #4caf50;
}

.signal-card.sell {
  border-left-color: #f44336;
}

.signal-card:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.signal-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}

.signal-symbol {
  font-size: 1.125rem;
  font-weight: 700;
  font-family: monospace;
}

.action-badge {
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 700;
}

.action-badge.buy {
  background: #e8f5e9;
  color: #2e7d32;
}

.action-badge.sell {
  background: #ffebee;
  color: #c62828;
}

.confidence-badge {
  padding: 0.25rem 0.5rem;
  background: #e3f2fd;
  color: #1565c0;
  border-radius: 8px;
  font-size: 0.75rem;
  font-weight: 600;
}

.signal-body {
  /* body styles */
}

.signal-headline {
  margin: 0 0 0.75rem 0;
  font-size: 0.9375rem;
  color: #333;
  line-height: 1.4;
}

.signal-meta {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.sentiment-tag {
  padding: 0.125rem 0.5rem;
  border-radius: 8px;
  font-size: 0.75rem;
  font-weight: 500;
}

.sentiment-positive {
  background: #e3f2fd;
  color: #1565c0;
}

.sentiment-negative {
  background: #fce4ec;
  color: #c2185b;
}

.sentiment-neutral {
  background: #f5f5f5;
  color: #757575;
}

.source-tag {
  font-size: 0.75rem;
  color: #666;
}

.signal-time {
  font-size: 0.75rem;
  color: #999;
  margin-left: auto;
}

.empty-state {
  text-align: center;
  padding: 3rem;
  background: white;
  border-radius: 12px;
  color: #999;
  font-size: 1rem;
}

@media (max-width: 768px) {
  .header {
    flex-direction: column;
    align-items: flex-start;
  }

  .connection-info {
    flex-wrap: wrap;
  }

  .quotes-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 480px) {
  .quotes-grid {
    grid-template-columns: 1fr;
  }
}
</style>
