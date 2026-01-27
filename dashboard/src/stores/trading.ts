import { defineStore } from "pinia";
import { ref, computed } from "vue";

export interface LiveSignal {
  symbol: string;
  action: "buy" | "sell";
  confidence: number;
  timestamp: string;
  headline?: string;
  sentiment?: string;
  source?: string;
  summary?: string;
  url?: string;
}

export interface LiveQuote {
  symbol: string;
  bid_price: number;
  ask_price: number;
  timestamp: string;
  source?: string;
}

export type ConnectionStatus =
  | "disconnected"
  | "connecting"
  | "connected"
  | "error";

export const useTradingStore = defineStore("trading", () => {
  // State
  const signals = ref<LiveSignal[]>([]);
  const latestSignalBySymbol = ref<Record<string, LiveSignal>>({});
  const quotes = ref<Record<string, LiveQuote>>({});
  const connectionStatus = ref<ConnectionStatus>("disconnected");
  const lastError = ref<string | null>(null);
  const lastMessageTime = ref<Date | null>(null);

  // Getters
  const isConnected = computed(() => connectionStatus.value === "connected");
  const recentSignals = computed(() => signals.value.slice(0, 20));
  const symbolList = computed(() => Object.keys(quotes.value));

  // Actions
  function handleBootstrap(data: {
    signals?: LiveSignal[];
    quotes?: Record<string, LiveQuote>;
  }) {
    const bootstrapSignals = data.signals || [];
    signals.value = bootstrapSignals;
    latestSignalBySymbol.value = {};
    for (const sig of bootstrapSignals) {
      latestSignalBySymbol.value[sig.symbol] = sig;
    }
    if (data.quotes) {
      quotes.value = data.quotes;
    }
    lastMessageTime.value = new Date();
  }

  function handleSignal(signal: LiveSignal) {
    signals.value.unshift(signal);
    // Keep max 100 signals in memory
    if (signals.value.length > 100) {
      signals.value = signals.value.slice(0, 100);
    }
    latestSignalBySymbol.value[signal.symbol] = signal;
    lastMessageTime.value = new Date();
  }

  function handleQuote(quote: LiveQuote) {
    quotes.value[quote.symbol] = quote;
    lastMessageTime.value = new Date();
  }

  function setConnectionStatus(status: ConnectionStatus, error?: string) {
    connectionStatus.value = status;
    lastError.value = error || null;
  }

  function reset() {
    signals.value = [];
    latestSignalBySymbol.value = {};
    quotes.value = {};
    lastError.value = null;
    lastMessageTime.value = null;
  }

  return {
    // State
    signals,
    latestSignalBySymbol,
    quotes,
    connectionStatus,
    lastError,
    lastMessageTime,
    // Getters
    isConnected,
    recentSignals,
    symbolList,
    // Actions
    handleBootstrap,
    handleSignal,
    handleQuote,
    setConnectionStatus,
    reset,
  };
});
