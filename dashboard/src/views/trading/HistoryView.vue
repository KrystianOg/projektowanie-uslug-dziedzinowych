<script setup lang="ts">
import { ref, onMounted } from "vue";
import { api, type Trade } from "@/services/api";

const trades = ref<Trade[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);
const limit = ref(50);
const offset = ref(0);

const loadTrades = async () => {
  loading.value = true;
  error.value = null;
  try {
    trades.value = await api.getTrades(limit.value, offset.value);
  } catch (err) {
    error.value = err instanceof Error ? err.message : "Failed to load trades";
  } finally {
    loading.value = false;
  }
};

const nextPage = () => {
  offset.value += limit.value;
  loadTrades();
};

const prevPage = () => {
  offset.value = Math.max(0, offset.value - limit.value);
  loadTrades();
};

const getActionClass = (action: string) => {
  return action === "buy" ? "action-buy" : "action-sell";
};

const getStatusClass = (status: string) => {
  if (status === "submitted") return "status-success";
  if (status === "failed") return "status-error";
  return "status-pending";
};

const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleString();
};

onMounted(loadTrades);
</script>

<template>
  <main class="trades-view">
    <div class="header">
      <h1>Trade History</h1>
      <div class="controls">
        <button @click="loadTrades" :disabled="loading">Refresh</button>
      </div>
    </div>

    <div v-if="loading" class="loading">Loading trades...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="trades.length === 0" class="empty">No trades found</div>

    <div v-else class="trades-container">
      <div class="table-wrapper">
        <table class="trades-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Symbol</th>
              <th>Action</th>
              <th>Quantity</th>
              <th>Confidence</th>
              <th>Status</th>
              <th>Alpaca Order ID</th>
              <th>Executed At</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="trade in trades" :key="trade.id">
              <td>{{ trade.id }}</td>
              <td class="symbol">{{ trade.symbol }}</td>
              <td>
                <span class="badge" :class="getActionClass(trade.action)">
                  {{ trade.action.toUpperCase() }}
                </span>
              </td>
              <td class="quantity">{{ trade.quantity.toFixed(6) }}</td>
              <td class="confidence">
                {{ (trade.confidence * 100).toFixed(1) }}%
              </td>
              <td>
                <span class="badge" :class="getStatusClass(trade.status)">
                  {{ trade.status }}
                </span>
              </td>
              <td class="order-id">
                <span v-if="trade.alpaca_order_id" class="monospace">
                  {{ trade.alpaca_order_id.substring(0, 12) }}...
                </span>
                <span v-else class="muted">-</span>
              </td>
              <td class="timestamp">{{ formatDate(trade.executed_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="trades.some((t) => t.error_message)" class="errors-section">
        <h3>Failed Trades</h3>
        <div
          v-for="trade in trades.filter((t) => t.error_message)"
          :key="'error-' + trade.id"
          class="error-item"
        >
          <strong>Trade #{{ trade.id }} ({{ trade.symbol }}):</strong>
          {{ trade.error_message }}
        </div>
      </div>

      <div class="pagination">
        <button @click="prevPage" :disabled="offset === 0">Previous</button>
        <span>Showing {{ offset + 1 }} - {{ offset + trades.length }}</span>
        <button @click="nextPage" :disabled="trades.length < limit">
          Next
        </button>
      </div>
    </div>
  </main>
</template>

<style scoped>
.trades-view {
  padding: 2rem;
  max-width: 1400px;
  margin: 0 auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
}

.header h1 {
  margin: 0;
  font-size: 2rem;
}

.controls button {
  padding: 0.5rem 1rem;
  background: #4caf50;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 1rem;
}

.controls button:hover:not(:disabled) {
  background: #45a049;
}

.controls button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.loading,
.error,
.empty {
  text-align: center;
  padding: 3rem;
  font-size: 1.2rem;
}

.error {
  color: #f44336;
}

.trades-container {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.table-wrapper {
  overflow-x: auto;
}

.trades-table {
  width: 100%;
  border-collapse: collapse;
}

.trades-table th {
  background: #f5f5f5;
  padding: 1rem;
  text-align: left;
  font-weight: 600;
  border-bottom: 2px solid #ddd;
  white-space: nowrap;
}

.trades-table td {
  padding: 1rem;
  border-bottom: 1px solid #eee;
}

.trades-table tr:hover {
  background: #f9f9f9;
}

.symbol {
  font-weight: 600;
  font-family: monospace;
}

.quantity,
.confidence {
  font-weight: 600;
}

.badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
}

.action-buy {
  background: #e8f5e9;
  color: #2e7d32;
}

.action-sell {
  background: #ffebee;
  color: #c62828;
}

.status-success {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-error {
  background: #ffebee;
  color: #c62828;
}

.status-pending {
  background: #fff3e0;
  color: #f57c00;
}

.order-id {
  font-size: 0.875rem;
}

.monospace {
  font-family: monospace;
  color: #666;
}

.muted {
  color: #999;
}

.timestamp {
  font-size: 0.875rem;
  color: #666;
  white-space: nowrap;
}

.errors-section {
  padding: 1rem;
  background: #fff3e0;
  border-top: 1px solid #ffb74d;
}

.errors-section h3 {
  margin: 0 0 1rem 0;
  color: #e65100;
}

.error-item {
  padding: 0.5rem;
  margin-bottom: 0.5rem;
  background: white;
  border-radius: 4px;
  font-size: 0.875rem;
  border-left: 3px solid #ff6f00;
}

.pagination {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: #f9f9f9;
  border-top: 1px solid #eee;
}

.pagination button {
  padding: 0.5rem 1rem;
  background: #2196f3;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.pagination button:hover:not(:disabled) {
  background: #1976d2;
}

.pagination button:disabled {
  background: #ccc;
  cursor: not-allowed;
}
</style>
