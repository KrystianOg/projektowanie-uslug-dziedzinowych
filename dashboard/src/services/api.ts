const API_BASE =
  import.meta.env.VITE_API_GATEWAY_HTTP_BASE || "http://localhost:8000";

export interface Signal {
  id: number;
  symbol: string;
  action: "buy" | "sell";
  confidence: number;
  timestamp: string;
  sentiment?: string;
  sentiment_score?: number;
  headline?: string;
  summary?: string;
  url?: string;
  source?: string;
  source_type?: string;
  article_id?: number;
  created_at: string;
}

export interface Trade {
  id: number;
  signal_id?: number;
  symbol: string;
  alpaca_symbol: string;
  action: "buy" | "sell";
  quantity: number;
  confidence: number;
  status: string;
  alpaca_order_id?: string;
  error_message?: string;
  executed_at: string;
  created_at: string;
}

export interface Article {
  id: number;
  headline: string;
  summary?: string;
  text?: string;
  url?: string;
  source?: string;
  symbols: string[];
  published_at?: string;
  created_at: string;
}

export interface Stats {
  signals: {
    total: number;
    buy_count: number;
    sell_count: number;
    avg_confidence: number;
  };
  trades: {
    total: number;
    submitted: number;
    failed: number;
    total_quantity: number;
  };
}

export const api = {
  async getSignals(limit = 50, offset = 0): Promise<Signal[]> {
    const response = await fetch(
      `${API_BASE}/db/signals?limit=${limit}&offset=${offset}`,
    );
    if (!response.ok) throw new Error("Failed to fetch signals");
    return response.json();
  },

  async getTrades(limit = 50, offset = 0): Promise<Trade[]> {
    const response = await fetch(
      `${API_BASE}/db/trades?limit=${limit}&offset=${offset}`,
    );
    if (!response.ok) throw new Error("Failed to fetch trades");
    return response.json();
  },

  async getArticles(limit = 50, offset = 0): Promise<Article[]> {
    const response = await fetch(
      `${API_BASE}/db/articles?limit=${limit}&offset=${offset}`,
    );
    if (!response.ok) throw new Error("Failed to fetch articles");
    return response.json();
  },

  async getStats(): Promise<Stats> {
    const response = await fetch(`${API_BASE}/db/stats`);
    if (!response.ok) throw new Error("Failed to fetch stats");
    return response.json();
  },

  async getLatestSignals(): Promise<Signal[]> {
    const response = await fetch(`${API_BASE}/signals/latest`);
    if (!response.ok) throw new Error("Failed to fetch latest signals");
    return response.json();
  },

  async getSignalHistory(limit = 50): Promise<Signal[]> {
    const response = await fetch(`${API_BASE}/signals/history?limit=${limit}`);
    if (!response.ok) throw new Error("Failed to fetch signal history");
    return response.json();
  },
};
