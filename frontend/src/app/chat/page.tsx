"use client";

import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, type ChatSession, type SystemStatus, type LLMProvider } from "@/lib/api";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { MessageSquare, Plus, Smartphone, Trash2 } from "lucide-react";

export default function ChatPage() {
  const router = useRouter();
  const [creating, setCreating] = useState(false);
  const [selectedDevice, setSelectedDevice] = useState("");
  const [selectedProvider, setSelectedProvider] = useState("");

  const { data: sessions, refetch: refetchSessions } = useQuery<ChatSession[]>({
    queryKey: ["chat-sessions"],
    queryFn: api.chat.listSessions,
  });

  const { data: systemStatus } = useQuery<SystemStatus>({
    queryKey: ["system-status"],
    queryFn: api.system.status,
  });

  const { data: providers } = useQuery<LLMProvider[]>({
    queryKey: ["llm-providers"],
    queryFn: api.llmConfig.list,
  });

  const handleCreate = async () => {
    if (!selectedDevice || !selectedProvider) return;
    try {
      const session = await api.chat.createSession({
        device_serial: selectedDevice,
        llm_provider_id: selectedProvider,
      });
      router.push(`/chat/${session.id}`);
    } catch (err) {
      console.error("Failed to create session:", err);
    }
  };

  const handleDelete = async (id: string) => {
    await api.chat.deleteSession(id);
    refetchSessions();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Chat</h1>
          <p className="text-muted-foreground">
            Control Android devices with natural language
          </p>
        </div>
        <Button onClick={() => setCreating(!creating)}>
          <Plus className="mr-2 h-4 w-4" />
          New Session
        </Button>
      </div>

      {/* Create session dialog */}
      {creating && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">New Chat Session</CardTitle>
            <CardDescription>Select a device and LLM provider</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">Device</label>
              <select
                value={selectedDevice}
                onChange={(e) => setSelectedDevice(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                <option value="">Select a device...</option>
                {systemStatus?.devices.map((d) => (
                  <option key={d.serial} value={d.serial}>
                    {d.serial} ({d.model || d.device || "Unknown"})
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">LLM Provider</label>
              <select
                value={selectedProvider}
                onChange={(e) => setSelectedProvider(e.target.value)}
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                <option value="">Select a provider...</option>
                {providers?.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.provider})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex gap-2">
              <Button onClick={handleCreate} disabled={!selectedDevice || !selectedProvider}>
                Create Session
              </Button>
              <Button variant="outline" onClick={() => setCreating(false)}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Session list */}
      {sessions && sessions.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {sessions.map((session) => (
            <Card
              key={session.id}
              className="cursor-pointer hover:border-primary/50 transition-colors"
              onClick={() => router.push(`/chat/${session.id}`)}
            >
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base truncate">
                    {session.title || "New session"}
                  </CardTitle>
                  <Badge
                    variant={session.status === "active" ? "default" : "secondary"}
                  >
                    {session.status}
                  </Badge>
                </div>
                <CardDescription className="flex items-center gap-2">
                  <Smartphone className="h-3 w-3" />
                  {session.device_serial}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>{new Date(session.created_at).toLocaleDateString()}</span>
                  <div className="flex items-center gap-2">
                    {session.total_cost_usd > 0 && (
                      <span>${session.total_cost_usd.toFixed(4)}</span>
                    )}
                    <button
                      className="hover:text-destructive"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(session.id);
                      }}
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardHeader className="flex flex-col items-center py-12">
            <MessageSquare className="h-12 w-12 text-muted-foreground/50" />
            <CardTitle className="mt-4">No chat sessions</CardTitle>
            <CardDescription>
              Create a new session to start controlling a device with AI.
            </CardDescription>
          </CardHeader>
        </Card>
      )}
    </div>
  );
}
