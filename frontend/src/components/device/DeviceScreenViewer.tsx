"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { connectWebSocket } from "@/lib/ws";
import { Loader2, WifiOff, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

interface DeviceScreenViewerProps {
  serial: string;
  className?: string;
  intervalMs?: number;
}

export function DeviceScreenViewer({
  serial,
  className = "",
  intervalMs = 1000,
}: DeviceScreenViewerProps) {
  const [frame, setFrame] = useState<string | null>(null);
  const [status, setStatus] = useState<"connecting" | "connected" | "disconnected" | "error">("connecting");
  const wsRef = useRef<ReturnType<typeof connectWebSocket> | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const connect = useCallback(() => {
    setStatus("connecting");

    const ws = connectWebSocket(`/ws/device-screen/${serial}`);
    wsRef.current = ws;

    // Set initial interval
    setTimeout(() => {
      ws.send({ type: "set_interval", interval_ms: intervalMs });
    }, 500);

    ws.onMessage((data) => {
      if (data.type === "frame" && typeof data.data === "string") {
        setFrame(data.data);
        setStatus("connected");
      } else if (data.type === "error") {
        setStatus("error");
      }
    });

    ws.onClose(() => {
      setStatus("disconnected");
      // Auto-reconnect after 3 seconds
      reconnectTimerRef.current = setTimeout(connect, 3000);
    });

    ws.onError(() => {
      setStatus("error");
    });
  }, [serial, intervalMs]);

  useEffect(() => {
    connect();

    return () => {
      wsRef.current?.close();
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
    };
  }, [connect]);

  return (
    <div className={`relative flex flex-col items-center ${className}`}>
      {/* Status bar */}
      <div className="mb-2 flex w-full items-center justify-between">
        <div className="flex items-center gap-2">
          <div
            className={`h-2 w-2 rounded-full ${
              status === "connected"
                ? "bg-green-500"
                : status === "connecting"
                  ? "bg-yellow-500 animate-pulse"
                  : "bg-red-500"
            }`}
          />
          <span className="text-xs text-muted-foreground">
            {status === "connected" ? serial : status}
          </span>
        </div>
        {status !== "connecting" && (
          <Button
            variant="ghost"
            size="icon"
            className="h-6 w-6"
            onClick={() => {
              wsRef.current?.close();
              if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
              connect();
            }}
          >
            <RefreshCw className="h-3 w-3" />
          </Button>
        )}
      </div>

      {/* Screen display */}
      <div className="relative w-full overflow-hidden rounded-lg border bg-black">
        {frame ? (
          <img
            src={frame}
            alt="Device screen"
            className="w-full object-contain"
            style={{ maxHeight: "70vh" }}
          />
        ) : (
          <div className="flex aspect-[9/19.5] w-full items-center justify-center">
            {status === "connecting" ? (
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            ) : (
              <div className="flex flex-col items-center gap-2 text-muted-foreground">
                <WifiOff className="h-8 w-8" />
                <span className="text-xs">No signal</span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
