import { watch, onUnmounted } from "vue";
import { useWebSocket } from "@vueuse/core";
import {
  useTradingStore,
  type LiveSignal,
  type LiveQuote,
} from "@/stores/trading";

const WS_URL = import.meta.env.VITE_API_GATEWAY_WS || "ws://localhost:8000/ws";

interface BootstrapMessage {
  type: "bootstrap";
  signals: LiveSignal[];
  quotes?: Record<string, LiveQuote>;
}

interface SignalMessage extends LiveSignal {
  type?: "signal";
}

interface QuoteMessage extends LiveQuote {
  type: "quote";
}

interface ErrorMessage {
  type: "error";
  message: string;
  recoverable?: boolean;
}

type WebSocketMessage =
  | BootstrapMessage
  | SignalMessage
  | QuoteMessage
  | ErrorMessage;

export function useAPIGateway() {
  const store = useTradingStore();

  const { status, data, open, close } = useWebSocket(WS_URL, {
    autoReconnect: {
      retries: 10,
      delay: 1000,
      onFailed() {
        store.setConnectionStatus("error", "Max reconnection attempts reached");
      },
    },
    heartbeat: {
      message: JSON.stringify({ type: "ping" }),
      interval: 30000,
      pongTimeout: 5000,
    },
    onConnected() {
      store.setConnectionStatus("connected");
    },
    onDisconnected() {
      store.setConnectionStatus("disconnected");
    },
    onError() {
      store.setConnectionStatus("error", "WebSocket connection error");
    },
  });

  // Process incoming WebSocket messages
  watch(data, (rawData) => {
    if (!rawData) return;

    try {
      const message: WebSocketMessage =
        typeof rawData === "string" ? JSON.parse(rawData) : rawData;

      if (message.type === "bootstrap") {
        store.handleBootstrap({
          signals: message.signals || [],
          quotes: message.quotes,
        });
      } else if (message.type === "quote") {
        store.handleQuote(message as LiveQuote);
      } else if (message.type === "error") {
        const errorMsg = message as ErrorMessage;
        store.setConnectionStatus("error", errorMsg.message);
      } else if ("symbol" in message && "action" in message) {
        // Signal message (may or may not have type: 'signal')
        store.handleSignal(message as LiveSignal);
      }
    } catch (e) {
      console.error("Failed to parse WebSocket message:", e);
    }
  });

  function reconnect() {
    close();
    store.setConnectionStatus("connecting");
    setTimeout(() => {
      open();
    }, 500);
  }

  function disconnect() {
    close();
    store.setConnectionStatus("disconnected");
  }

  // Cleanup on unmount
  onUnmounted(() => {
    close();
  });

  return {
    status,
    reconnect,
    disconnect,
    isConnected: () => status.value === "OPEN",
  };
}
