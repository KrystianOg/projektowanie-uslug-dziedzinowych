<script setup lang="ts">
import { ref, onMounted } from "vue";
import { api, type Article } from "@/services/api";

const articles = ref<Article[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);
const limit = ref(50);
const offset = ref(0);

const loadArticles = async () => {
  loading.value = true;
  error.value = null;
  try {
    articles.value = await api.getArticles(limit.value, offset.value);
  } catch (err) {
    error.value =
      err instanceof Error ? err.message : "Failed to load articles";
  } finally {
    loading.value = false;
  }
};

const nextPage = () => {
  offset.value += limit.value;
  loadArticles();
};

const prevPage = () => {
  offset.value = Math.max(0, offset.value - limit.value);
  loadArticles();
};

const formatDate = (dateString: string) => {
  return new Date(dateString).toLocaleString();
};

onMounted(loadArticles);
</script>

<template>
  <main class="articles-view">
    <div class="header">
      <h1>News & Articles</h1>
      <div class="controls">
        <button @click="loadArticles" :disabled="loading">Refresh</button>
      </div>
    </div>

    <div v-if="loading" class="loading">Loading articles...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="articles.length === 0" class="empty">No articles found</div>

    <div v-else class="articles-container">
      <div class="articles-grid">
        <div v-for="article in articles" :key="article.id" class="article-card">
          <div class="article-header">
            <h3 class="article-title">
              <a
                v-if="article.url"
                :href="article.url"
                target="_blank"
                rel="noopener"
              >
                {{ article.headline }}
              </a>
              <span v-else>{{ article.headline }}</span>
            </h3>
            <div class="article-meta">
              <span class="source">{{ article.source || "Unknown" }}</span>
              <span class="date">{{ formatDate(article.created_at) }}</span>
            </div>
          </div>

          <div v-if="article.summary" class="article-summary">
            {{ article.summary }}
          </div>

          <div
            v-if="article.symbols && article.symbols.length > 0"
            class="article-symbols"
          >
            <span
              class="symbol-badge"
              v-for="symbol in article.symbols"
              :key="symbol"
            >
              {{ symbol }}
            </span>
          </div>

          <div class="article-footer">
            <span class="article-id">#{{ article.id }}</span>
          </div>
        </div>
      </div>

      <div class="pagination">
        <button @click="prevPage" :disabled="offset === 0">Previous</button>
        <span>Showing {{ offset + 1 }} - {{ offset + articles.length }}</span>
        <button @click="nextPage" :disabled="articles.length < limit">
          Next
        </button>
      </div>
    </div>
  </main>
</template>

<style scoped>
.articles-view {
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

.articles-container {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.articles-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
  gap: 1.5rem;
  padding: 1.5rem;
}

.article-card {
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 1.5rem;
  transition:
    box-shadow 0.2s,
    transform 0.2s;
}

.article-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transform: translateY(-2px);
}

.article-header {
  margin-bottom: 1rem;
}

.article-title {
  margin: 0 0 0.5rem 0;
  font-size: 1.1rem;
  line-height: 1.4;
}

.article-title a {
  color: #1976d2;
  text-decoration: none;
}

.article-title a:hover {
  text-decoration: underline;
}

.article-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.875rem;
  color: #666;
}

.source {
  font-weight: 600;
  color: #757575;
}

.date {
  color: #999;
}

.article-summary {
  margin-bottom: 1rem;
  color: #424242;
  line-height: 1.6;
  font-size: 0.95rem;
}

.article-symbols {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.symbol-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  background: #e3f2fd;
  color: #1565c0;
  border-radius: 12px;
  font-size: 0.8125rem;
  font-weight: 600;
  font-family: monospace;
}

.article-footer {
  display: flex;
  justify-content: flex-end;
  padding-top: 0.5rem;
  border-top: 1px solid #f0f0f0;
}

.article-id {
  font-size: 0.8125rem;
  color: #999;
  font-family: monospace;
}

.pagination {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1.5rem;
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

@media (max-width: 768px) {
  .articles-grid {
    grid-template-columns: 1fr;
  }
}
</style>
