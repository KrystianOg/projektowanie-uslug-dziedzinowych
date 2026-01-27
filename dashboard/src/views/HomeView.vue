<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { api, type Stats, type Signal, type Trade } from "@/services/api";
import { useRouter } from "vue-router";

const router = useRouter();

const stats = ref<Stats | null>(null);
const recentSignals = ref<Signal[]>([]);
const recentTrades = ref<Trade[]>([]);
const loading = ref(true);

const loadDashboard = async () => {
  loading.value = true;
  try {
    const [statsData, signalsData, tradesData] = await Promise.all([
      api.getStats(),
      api.getSignals(10, 0),
      api.getTrades(10, 0),
    ]);
    stats.value = statsData;
    recentSignals.value = signalsData;
    recentTrades.value = tradesData;
  } catch (error) {
    console.error("Failed to load dashboard:", error);
  } finally {
    loading.value = false;
  }
};

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const minutes = Math.floor(diff / 60000);

  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes}m ago`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)}h ago`;
  return date.toLocaleDateString();
};

const successRate = computed(() => {
  if (!stats.value) return 0;
  const total = stats.value.trades.total;
  if (total === 0) return 0;
  return ((stats.value.trades.submitted / total) * 100).toFixed(1);
});

onMounted(loadDashboard);
</script>

<template>
  <main class="dashboard">
    <div class="dashboard-header">
      <h1>Trading Dashboard</h1>
      <button @click="loadDashboard" :disabled="loading" class="refresh-btn">
        Refresh
      </button>
    </div>

    <div v-if="loading" class="loading">Loading dashboard...</div>

    <div v-else class="dashboard-content">
      <!-- Stats Cards -->
      <div class="stats-grid" v-if="stats">
        <div class="stat-card">
          <div class="stat-icon">📊</div>
          <div class="stat-content">
            <div class="stat-label">Total Signals</div>
            <div class="stat-value">{{ stats.signals.total }}</div>
            <div class="stat-detail">
              <span class="buy-count">{{ stats.signals.buy_count }} BUY</span>
              <span class="sell-count"
                >{{ stats.signals.sell_count }} SELL</span
              >
            </div>
          </div>
        </div>

        <div class="stat-card">
          <div class="stat-icon">💹</div>
          <div class="stat-content">
            <div class="stat-label">Total Trades</div>
            <div class="stat-value">{{ stats.trades.total }}</div>
            <div class="stat-detail">Success rate: {{ successRate }}%</div>
          </div>
        </div>

        <div class="stat-card">
          <div class="stat-icon">🎯</div>
          <div class="stat-content">
            <div class="stat-label">Avg Confidence</div>
            <div class="stat-value">
              {{ (stats.signals.avg_confidence * 100).toFixed(1) }}%
            </div>
            <div class="stat-detail">Across all signals</div>
          </div>
        </div>

        <div class="stat-card">
          <div class="stat-icon">📈</div>
          <div class="stat-content">
            <div class="stat-label">Total Volume</div>
            <div class="stat-value">
              {{ stats.trades.total_quantity.toFixed(4) }}
            </div>
            <div class="stat-detail">Crypto units traded</div>
          </div>
        </div>
      </div>

      <!-- Recent Activity -->
      <div class="activity-section">
        <div class="activity-column">
          <div class="section-header">
            <h2>Recent Signals</h2>
            <button @click="router.push('/data/signals')" class="view-all-btn">
              View All →
            </button>
          </div>
          <div class="activity-list">
            <div v-if="recentSignals.length === 0" class="empty-state">
              No signals yet
            </div>
            <div
              v-else
              v-for="signal in recentSignals.slice(0, 5)"
              :key="signal.id"
              class="activity-item"
            >
              <div class="activity-main">
                <span class="symbol">{{ signal.symbol }}</span>
                <span
                  class="badge"
                  :class="signal.action === 'buy' ? 'badge-buy' : 'badge-sell'"
                >
                  {{ signal.action.toUpperCase() }}
                </span>
                <span class="confidence"
                  >{{ (signal.confidence * 100).toFixed(0) }}%</span
                >
              </div>
              <div class="activity-meta">
                <span class="headline">{{
                  signal.headline || "No headline"
                }}</span>
                <span class="time">{{ formatDate(signal.timestamp) }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="activity-column">
          <div class="section-header">
            <h2>Recent Trades</h2>
            <button
              @click="router.push('/trading/history')"
              class="view-all-btn"
            >
              View All →
            </button>
          </div>
          <div class="activity-list">
            <div v-if="recentTrades.length === 0" class="empty-state">
              No trades yet
            </div>
            <div
              v-else
              v-for="trade in recentTrades.slice(0, 5)"
              :key="trade.id"
              class="activity-item"
            >
              <div class="activity-main">
                <span class="symbol">{{ trade.symbol }}</span>
                <span
                  class="badge"
                  :class="trade.action === 'buy' ? 'badge-buy' : 'badge-sell'"
                >
                  {{ trade.action.toUpperCase() }}
                </span>
                <span class="quantity">{{ trade.quantity.toFixed(4) }}</span>
              </div>
              <div class="activity-meta">
                <span
                  class="badge-status"
                  :class="
                    trade.status === 'submitted'
                      ? 'status-success'
                      : 'status-error'
                  "
                >
                  {{ trade.status }}
                </span>
                <span class="time">{{ formatDate(trade.executed_at) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>
</template>

<style scoped>
.dashboard {
  padding: 2rem;
  max-width: 1400px;
  margin: 0 auto;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
}

.dashboard-header h1 {
  margin: 0;
  font-size: 2.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.refresh-btn {
  padding: 0.75rem 1.5rem;
  background: #4caf50;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1rem;
  font-weight: 600;
  transition: all 0.2s;
}

.refresh-btn:hover:not(:disabled) {
  background: #45a049;
  transform: translateY(-1px);
}

.refresh-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.loading {
  text-align: center;
  padding: 4rem;
  font-size: 1.5rem;
  color: #666;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1.5rem;
  margin-bottom: 3rem;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  gap: 1rem;
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}

.stat-icon {
  font-size: 3rem;
}

.stat-content {
  flex: 1;
}

.stat-label {
  font-size: 0.875rem;
  color: #666;
  margin-bottom: 0.25rem;
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: #1a1a1a;
  margin-bottom: 0.25rem;
}

.stat-detail {
  font-size: 0.875rem;
  color: #999;
}

.buy-count {
  color: #4caf50;
  font-weight: 600;
  margin-right: 0.5rem;
}

.sell-count {
  color: #f44336;
  font-weight: 600;
}

.activity-section {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
  gap: 2rem;
}

.activity-column {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid #eee;
}

.section-header h2 {
  margin: 0;
  font-size: 1.25rem;
}

.view-all-btn {
  background: none;
  border: none;
  color: #2196f3;
  cursor: pointer;
  font-size: 0.9375rem;
  font-weight: 600;
}

.view-all-btn:hover {
  color: #1976d2;
  text-decoration: underline;
}

.activity-list {
  padding: 1rem;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #999;
}

.activity-item {
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 0.5rem;
  transition: background 0.2s;
}

.activity-item:hover {
  background: #f9f9f9;
}

.activity-main {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}

.symbol {
  font-weight: 700;
  font-family: monospace;
  font-size: 1rem;
}

.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 600;
}

.badge-buy {
  background: #e8f5e9;
  color: #2e7d32;
}

.badge-sell {
  background: #ffebee;
  color: #c62828;
}

.confidence,
.quantity {
  font-weight: 600;
  color: #666;
}

.activity-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.875rem;
  color: #999;
}

.headline {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: 1rem;
}

.badge-status {
  padding: 0.125rem 0.5rem;
  border-radius: 8px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
}

.status-success {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-error {
  background: #ffebee;
  color: #c62828;
}

.time {
  font-size: 0.8125rem;
}

@media (max-width: 768px) {
  .activity-section {
    grid-template-columns: 1fr;
  }
}
</style>
