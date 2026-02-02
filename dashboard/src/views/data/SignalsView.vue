<script setup lang="ts">
import { ref, onMounted } from "vue";
import { api, type Signal } from "@/services/api";

const signals = ref<Signal[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);
const limit = ref(50);
const offset = ref(0);

const loadSignals = async () => {
  loading.value = true;
  error.value = null;
  try {
    signals.value = await api.getSignals(limit.value, offset.value);
  } catch (err) {
    error.value = err instanceof Error ? err.message : "Failed to load signals";
  } finally {
    loading.value = false;
  }
};

const nextPage = () => {
  offset.value += limit.value;
  loadSignals();
};

const prevPage = () => {
  offset.value = Math.max(0, offset.value - limit.value);
  loadSignals();
};

const getSentimentClass = (sentiment?: string) => {
  if (!sentiment) return "";
  if (sentiment.includes("positive")) return "sentiment-positive";
  if (sentiment.includes("negative")) return "sentiment-negative";
  return "sentiment-neutral";
};

const getActionClass = (action: string) => {
  return action === "buy" ? "action-buy" : "action-sell";
};

const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleString();
};

onMounted(loadSignals);
</script>

<template>
  <main class="signals-view">
    <div class="header">
      <h1>Trading Signals</h1>
      <div class="controls">
        <button @click="loadSignals" :disabled="loading">Refresh</button>
      </div>
    </div>

    <div v-if="loading" class="loading">Loading signals...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="signals.length === 0" class="empty">No signals found</div>

    <div v-else class="signals-container">
      <div class="table-wrapper">
        <table class="signals-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Symbol</th>
              <th>Action</th>
              <th>Confidence</th>
              <th>Sentiment</th>
              <th>Headline</th>
              <th>Source</th>
              <th>Timestamp</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="signal in signals" :key="signal.id">
              <td>{{ signal.id }}</td>
              <td class="symbol">{{ signal.symbol }}</td>
              <td>
                <span class="badge" :class="getActionClass(signal.action)">
                  {{ signal.action.toUpperCase() }}
                </span>
              </td>
              <td class="confidence">
                {{ (signal.confidence * 100).toFixed(1) }}%
              </td>
              <td>
                <span
                  v-if="signal.sentiment"
                  class="badge"
                  :class="getSentimentClass(signal.sentiment)"
                >
                  {{ signal.sentiment }}
                </span>
              </td>
              <td class="headline">
                <a
                  v-if="signal.url"
                  :href="signal.url"
                  target="_blank"
                  rel="noopener"
                >
                  {{ signal.headline || "-" }}
                </a>
                <span v-else>{{ signal.headline || "-" }}</span>
              </td>
              <td class="source">{{ signal.source || "-" }}</td>
              <td class="timestamp">{{ formatDate(signal.timestamp) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="pagination">
        <button @click="prevPage" :disabled="offset === 0">Previous</button>
        <span>Showing {{ offset + 1 }} - {{ offset + signals.length }}</span>
        <button @click="nextPage" :disabled="signals.length < limit">
          Next
        </button>
      </div>
    </div>
  </main>
</template>

<style scoped>
.signals-view {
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

.signals-container {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.table-wrapper {
  overflow-x: auto;
}

.signals-table {
  width: 100%;
  border-collapse: collapse;
}

.signals-table th {
  background: #f5f5f5;
  padding: 1rem;
  text-align: left;
  font-weight: 600;
  border-bottom: 2px solid #ddd;
  white-space: nowrap;
}

.signals-table td {
  padding: 1rem;
  border-bottom: 1px solid #eee;
}

.signals-table tr:hover {
  background: #f9f9f9;
}

.symbol {
  font-weight: 600;
  font-family: monospace;
}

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

.headline {
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.headline a {
  color: #1976d2;
  text-decoration: none;
}

.headline a:hover {
  text-decoration: underline;
}

.source {
  font-size: 0.875rem;
  color: #666;
}

.timestamp {
  font-size: 0.875rem;
  color: #666;
  white-space: nowrap;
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
