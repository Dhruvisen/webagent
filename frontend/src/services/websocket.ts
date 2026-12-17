import { API_CONFIG } from "@/services/endpoints";
import type { SocketConnectionState } from "@/types/agent.types";
import type { ClientMessage, ServerEventEnvelope } from "@/types/websocket.types";

type EventListener = (event: ServerEventEnvelope) => void;
type StateListener = (state: SocketConnectionState) => void;

export class AgentWebSocketClient {
  private ws: WebSocket | null = null;
  private eventListeners = new Set<EventListener>();
  private stateListeners = new Set<StateListener>();
  private seenSequences = new Set<string>();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 4;
  private reconnectTimer: number | null = null;
  private heartbeatTimer: number | null = null;
  private intentionalClose = false;
  private shouldAutoReconnect = false;
  private state: SocketConnectionState = "disconnected";

  getConnectionState(): SocketConnectionState {
    return this.state;
  }

  onEvent(cb: EventListener): () => void {
    this.eventListeners.add(cb);
    return () => this.eventListeners.delete(cb);
  }

  onStateChange(cb: StateListener): () => void {
    this.stateListeners.add(cb);
    cb(this.state);
    return () => this.stateListeners.delete(cb);
  }

  private setState(next: SocketConnectionState): void {
    this.state = next;
    this.stateListeners.forEach((cb) => cb(next));
  }

  connect(): Promise<void> {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      return Promise.resolve();
    }

    this.intentionalClose = false;
    this.setState(this.reconnectAttempts > 0 ? "reconnecting" : "connecting");

    return new Promise((resolve, reject) => {
      const baseWs = localStorage.getItem("webagent_ws_url") || API_CONFIG.wsUrl;
      const token = localStorage.getItem("webagent_api_token") || "";
      const url = token ? `${baseWs}?token=${encodeURIComponent(token)}` : baseWs;

      const socket = new WebSocket(url);
      this.ws = socket;

      socket.onopen = () => {
        this.reconnectAttempts = 0;
        this.setState("connected");
        this.startHeartbeat();
        resolve();
      };

      socket.onmessage = (msgEvent) => {
        try {
          const parsed = JSON.parse(msgEvent.data) as ServerEventEnvelope;
          if (!parsed || typeof parsed.type !== "string") return;

          if (parsed.sequence > 0 && parsed.session_id) {
            const key = `${parsed.session_id}:${parsed.sequence}`;
            if (this.seenSequences.has(key)) return;
            this.seenSequences.add(key);
          }

          if (parsed.type === "done" || parsed.type === "cancelled") {
            this.shouldAutoReconnect = false;
            this.setState("completed");
          }

          this.eventListeners.forEach((cb) => cb(parsed));
        } catch {
          // Safely ignore malformed server frames
        }
      };

      socket.onerror = () => {
        if (this.state === "connecting") {
          reject(new Error("Failed to connect to WebAgent WebSocket server."));
        }
      };

      socket.onclose = () => {
        this.stopHeartbeat();
        this.ws = null;
        if (this.intentionalClose || !this.shouldAutoReconnect) {
          if (this.state !== "completed") {
            this.setState("disconnected");
          }
          return;
        }
        this.scheduleReconnect();
      };
    });
  }

  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      this.setState("disconnected");
      return;
    }
    this.reconnectAttempts += 1;
    const baseDelay = Math.min(1000 * 2 ** (this.reconnectAttempts - 1), 10000);
    const jitter = Math.floor(Math.random() * 400);
    this.setState("reconnecting");
    this.reconnectTimer = window.setTimeout(() => {
      this.connect().catch(() => {
        // handled by onclose
      });
    }, baseDelay + jitter);
  }

  private startHeartbeat(): void {
    this.stopHeartbeat();
    this.heartbeatTimer = window.setInterval(() => {
      this.send({ type: "ping" });
    }, 25000);
  }

  private stopHeartbeat(): void {
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  send(msg: ClientMessage): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return false;
    }
    if (msg.type === "start") {
      // Only enable reconnect after a session starts; never auto-send start on reconnect
      this.shouldAutoReconnect = true;
    }
    this.ws.send(JSON.stringify(msg));
    return true;
  }

  disconnect(): void {
    this.intentionalClose = true;
    this.shouldAutoReconnect = false;
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.stopHeartbeat();
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.setState("disconnected");
  }
}
