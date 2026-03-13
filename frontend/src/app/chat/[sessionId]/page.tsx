"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type ChatMessage, type ChatSession, type TaskStep } from "@/lib/api";
import { connectWebSocket } from "@/lib/ws";
import { ChatMessageList } from "@/components/chat/ChatMessageList";
import { ChatInput } from "@/components/chat/ChatInput";
import { DeviceScreenViewer } from "@/components/device/DeviceScreenViewer";
import { ArrowLeft, Smartphone } from "lucide-react";
import Link from "next/link";

export default function ChatSessionPage() {
  const params = useParams();
  const sessionId = params.sessionId as string;
  const queryClient = useQueryClient();

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [session, setSession] = useState<ChatSession | null>(null);
  const [isExecuting, setIsExecuting] = useState(false);
  const wsRef = useRef<ReturnType<typeof connectWebSocket> | null>(null);

  // Load session data
  const { data } = useQuery({
    queryKey: ["chat-session", sessionId],
    queryFn: () => api.chat.getSession(sessionId),
    enabled: !!sessionId,
  });

  useEffect(() => {
    if (data) {
      setSession(data.session);
      setMessages(data.messages);
    }
  }, [data]);

  // WebSocket for real-time updates
  useEffect(() => {
    const ws = connectWebSocket(`/ws/chat/${sessionId}`);
    wsRef.current = ws;

    ws.onMessage((event) => {
      const type = event.type as string;

      if (type === "task_list_created") {
        // Update the last assistant message with task list
        setMessages((prev) => {
          const updated = [...prev];
          const lastAssistant = [...updated].reverse().find((m) => m.role === "assistant");
          if (lastAssistant && event.tasks) {
            lastAssistant.task_list = (event.tasks as Array<Record<string, unknown>>).map((t) => ({
              order: t.order as number,
              description: t.description as string,
              action_type: (t.action_type as string) || null,
              action_args: null,
              status: "pending" as const,
              screenshot_before: null,
              screenshot_after: null,
              ai_observation: null,
              error: null,
              started_at: null,
              completed_at: null,
            }));
          }
          return [...updated];
        });
      } else if (type === "task_step_started" || type === "task_step_completed" || type === "task_step_failed") {
        const stepOrder = event.step_order as number;
        const status = type === "task_step_started" ? "running"
          : type === "task_step_completed" ? "completed" : "failed";

        setMessages((prev) => {
          const updated = [...prev];
          const lastAssistant = [...updated].reverse().find((m) => m.role === "assistant" && m.task_list);
          if (lastAssistant?.task_list) {
            const step = lastAssistant.task_list.find((s) => s.order === stepOrder);
            if (step) {
              step.status = status as TaskStep["status"];
              if (event.ai_observation) step.ai_observation = event.ai_observation as string;
              if (event.error) step.error = event.error as string;
            }
          }
          return [...updated];
        });
      } else if (type === "assistant_message") {
        const newMsg: ChatMessage = {
          id: (event.message_id as string) || Date.now().toString(),
          session_id: sessionId,
          role: "assistant",
          content: event.content as string,
          task_list: null,
          screenshots: [],
          cost_usd: 0,
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, newMsg]);
      } else if (type === "execution_completed" || type === "execution_error") {
        setIsExecuting(false);
        // Refresh from server to get final state
        queryClient.invalidateQueries({ queryKey: ["chat-session", sessionId] });
      }
    });

    ws.onClose(() => {
      // Reconnect after a delay
      setTimeout(() => {
        if (wsRef.current === ws) {
          // Component still mounted, reconnect handled by re-mount
        }
      }, 3000);
    });

    return () => {
      ws.close();
    };
  }, [sessionId, queryClient]);

  const handleSend = useCallback(
    async (content: string) => {
      // Optimistically add user message
      const userMsg: ChatMessage = {
        id: Date.now().toString(),
        session_id: sessionId,
        role: "user",
        content,
        task_list: null,
        screenshots: [],
        cost_usd: 0,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsExecuting(true);

      try {
        await api.chat.sendMessage(sessionId, content);
      } catch (err) {
        console.error("Failed to send message:", err);
        setIsExecuting(false);
      }
    },
    [sessionId]
  );

  const handleCancel = useCallback(async () => {
    try {
      await api.chat.cancelExecution(sessionId);
    } catch (err) {
      console.error("Failed to cancel:", err);
    }
  }, [sessionId]);

  return (
    <div className="flex h-[calc(100vh-4rem-3rem)] gap-0 -m-6">
      {/* Left: Chat */}
      <div className="flex flex-1 flex-col">
        {/* Header */}
        <div className="flex items-center gap-3 border-b px-4 py-3">
          <Link href="/chat" className="text-muted-foreground hover:text-foreground">
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div className="flex-1 min-w-0">
            <h2 className="text-sm font-semibold truncate">
              {session?.title || "New Chat Session"}
            </h2>
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Smartphone className="h-3 w-3" />
              <span>{session?.device_serial}</span>
            </div>
          </div>
        </div>

        {/* Messages */}
        <ChatMessageList messages={messages} />

        {/* Input */}
        <ChatInput
          onSend={handleSend}
          onCancel={handleCancel}
          disabled={isExecuting}
          isExecuting={isExecuting}
        />
      </div>

      {/* Right: Device screen */}
      <div className="hidden w-[400px] border-l bg-muted/30 p-4 lg:block">
        {session?.device_serial && (
          <DeviceScreenViewer
            serial={session.device_serial}
            intervalMs={1500}
          />
        )}
      </div>
    </div>
  );
}
