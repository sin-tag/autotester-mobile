const WS_BASE = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8026/api/v1";

export type WSEventHandler = (data: Record<string, unknown>) => void;

export interface WSConnection {
  send: (data: Record<string, unknown>) => void;
  close: () => void;
  onMessage: (handler: WSEventHandler) => void;
  onClose: (handler: () => void) => void;
  onError: (handler: (err: Event) => void) => void;
}

export function connectWebSocket(path: string): WSConnection {
  const ws = new WebSocket(`${WS_BASE}${path}`);

  let messageHandler: WSEventHandler | null = null;
  let closeHandler: (() => void) | null = null;
  let errorHandler: ((err: Event) => void) | null = null;

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      if (data.type === "ping") return; // Ignore keepalive
      messageHandler?.(data);
    } catch {
      // Ignore non-JSON messages
    }
  };

  ws.onclose = () => closeHandler?.();
  ws.onerror = (err) => errorHandler?.(err);

  return {
    send: (data) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(data));
      }
    },
    close: () => ws.close(),
    onMessage: (handler) => { messageHandler = handler; },
    onClose: (handler) => { closeHandler = handler; },
    onError: (handler) => { errorHandler = handler; },
  };
}
