"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Brain, Plus, Trash2, Zap, Star } from "lucide-react";

interface ProviderDoc {
  _id: string;
  name: string;
  provider: string;
  api_key?: string;
  api_key_masked?: string;
  api_base?: string;
  text_model: string;
  vision_model: string;
  max_tokens: number;
  temperature: number;
  is_default: boolean;
  is_active: boolean;
}

const PROVIDER_PRESETS: Record<string, { text_model: string; vision_model: string; api_base?: string }> = {
  openrouter: { text_model: "openrouter/google/gemini-2.0-flash-001", vision_model: "openrouter/google/gemini-2.0-flash-001" },
  openai: { text_model: "gpt-4o-mini", vision_model: "gpt-4o" },
  google: { text_model: "gemini-2.0-flash", vision_model: "gemini-2.0-flash" },
  ollama: { text_model: "llama3.2", vision_model: "llava", api_base: "http://localhost:11434" },
};

export default function LLMConfigPage() {
  const queryClient = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ id: string; success: boolean; message: string } | null>(null);
  const [error, setError] = useState("");

  // Form state
  const [name, setName] = useState("");
  const [provider, setProvider] = useState("openrouter");
  const [apiKey, setApiKey] = useState("");
  const [apiBase, setApiBase] = useState("");
  const [textModel, setTextModel] = useState(PROVIDER_PRESETS.openrouter.text_model);
  const [visionModel, setVisionModel] = useState(PROVIDER_PRESETS.openrouter.vision_model);
  const [maxTokens, setMaxTokens] = useState(2048);
  const [temperature, setTemperature] = useState(0);
  const [isDefault, setIsDefault] = useState(false);

  const { data: providers, refetch } = useQuery<ProviderDoc[]>({
    queryKey: ["llm-providers"],
    queryFn: () => apiFetch<ProviderDoc[]>("/llm-config"),
  });

  const handleProviderChange = (p: string) => {
    setProvider(p);
    const preset = PROVIDER_PRESETS[p];
    if (preset) {
      setTextModel(preset.text_model);
      setVisionModel(preset.vision_model);
      setApiBase(preset.api_base || "");
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/llm-config", {
        method: "POST",
        body: JSON.stringify({
          name: name || `${provider} provider`,
          provider,
          api_key: apiKey || null,
          api_base: apiBase || null,
          text_model: textModel,
          vision_model: visionModel,
          max_tokens: maxTokens,
          temperature,
          is_default: isDefault,
          is_active: true,
        }),
      });
      setCreating(false);
      setName("");
      setApiKey("");
      setApiBase("");
      refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create provider");
    }
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/llm-config/${id}`, { method: "DELETE" });
    refetch();
  };

  const handleSetDefault = async (id: string) => {
    await apiFetch(`/llm-config/${id}`, {
      method: "PUT",
      body: JSON.stringify({ is_default: true }),
    });
    refetch();
  };

  const handleTest = async (id: string) => {
    setTesting(id);
    setTestResult(null);
    try {
      const result = await apiFetch<{ success: boolean; response?: string; error?: string }>(
        `/llm-config/${id}/test`,
        { method: "POST" }
      );
      setTestResult({
        id,
        success: result.success,
        message: result.success ? `OK: ${result.response}` : `Error: ${result.error}`,
      });
    } catch (err) {
      setTestResult({ id, success: false, message: err instanceof Error ? err.message : "Test failed" });
    } finally {
      setTesting(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">LLM Configuration</h1>
          <p className="text-muted-foreground">
            Configure AI providers, models, and API keys
          </p>
        </div>
        <Button onClick={() => setCreating(!creating)}>
          <Plus className="mr-2 h-4 w-4" />
          Add Provider
        </Button>
      </div>

      {error && (
        <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">{error}</div>
      )}

      {/* Create form */}
      {creating && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Add LLM Provider</CardTitle>
            <CardDescription>
              OpenRouter is recommended - it gives access to all major models with a single API key.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Provider</label>
                  <select
                    value={provider}
                    onChange={(e) => handleProviderChange(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  >
                    <option value="openrouter">OpenRouter</option>
                    <option value="openai">OpenAI</option>
                    <option value="google">Google Gemini</option>
                    <option value="azure">Azure OpenAI</option>
                    <option value="bedrock">AWS Bedrock</option>
                    <option value="ollama">Ollama (local)</option>
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Display Name</label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    placeholder={`My ${provider} provider`}
                  />
                </div>
              </div>

              {provider !== "ollama" && (
                <div className="space-y-2">
                  <label className="text-sm font-medium">API Key</label>
                  <input
                    type="password"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    placeholder={provider === "openrouter" ? "sk-or-..." : "sk-..."}
                  />
                  {provider === "openrouter" && (
                    <p className="text-xs text-muted-foreground">
                      Get your key at openrouter.ai/keys. Or set OPENROUTER_API_KEY in .env
                    </p>
                  )}
                </div>
              )}

              {(provider === "ollama" || provider === "azure") && (
                <div className="space-y-2">
                  <label className="text-sm font-medium">API Base URL</label>
                  <input
                    type="text"
                    value={apiBase}
                    onChange={(e) => setApiBase(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    placeholder="http://localhost:11434"
                  />
                </div>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Text Model</label>
                  <input
                    type="text"
                    value={textModel}
                    onChange={(e) => setTextModel(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Vision Model</label>
                  <input
                    type="text"
                    value={visionModel}
                    onChange={(e) => setVisionModel(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Max Tokens</label>
                  <input
                    type="number"
                    value={maxTokens}
                    onChange={(e) => setMaxTokens(Number(e.target.value))}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Temperature</label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    max="2"
                    value={temperature}
                    onChange={(e) => setTemperature(Number(e.target.value))}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>
              </div>

              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={isDefault}
                  onChange={(e) => setIsDefault(e.target.checked)}
                  className="rounded border-input"
                />
                Set as default provider
              </label>

              <div className="flex gap-2">
                <Button type="submit">Add Provider</Button>
                <Button variant="outline" onClick={() => setCreating(false)}>Cancel</Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Provider list */}
      {providers && providers.length > 0 ? (
        <div className="space-y-4">
          {providers.map((p) => (
            <Card key={p._id}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CardTitle className="text-base">{p.name}</CardTitle>
                    <Badge variant="outline">{p.provider}</Badge>
                    {p.is_default && (
                      <Badge variant="default" className="text-xs">
                        <Star className="mr-1 h-3 w-3" />
                        Default
                      </Badge>
                    )}
                    <Badge variant={p.is_active ? "default" : "secondary"}>
                      {p.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-1">
                    {!p.is_default && (
                      <Button variant="ghost" size="sm" onClick={() => handleSetDefault(p._id)}>
                        <Star className="mr-1 h-3 w-3" />
                        Set Default
                      </Button>
                    )}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleTest(p._id)}
                      disabled={testing === p._id}
                    >
                      <Zap className="mr-1 h-3 w-3" />
                      {testing === p._id ? "Testing..." : "Test"}
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-destructive"
                      onClick={() => handleDelete(p._id)}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid gap-2 text-sm md:grid-cols-3">
                  <div>
                    <span className="text-muted-foreground">Text: </span>
                    <span className="font-mono text-xs">{p.text_model}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Vision: </span>
                    <span className="font-mono text-xs">{p.vision_model}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Key: </span>
                    <span className="font-mono text-xs">{p.api_key_masked || "env var"}</span>
                  </div>
                </div>
                {testResult && testResult.id === p._id && (
                  <div
                    className={`mt-2 rounded-md p-2 text-xs ${
                      testResult.success ? "bg-green-500/10 text-green-500" : "bg-destructive/10 text-destructive"
                    }`}
                  >
                    {testResult.message}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        !creating && (
          <Card>
            <CardHeader className="flex flex-col items-center py-12">
              <Brain className="h-12 w-12 text-muted-foreground/50" />
              <CardTitle className="mt-4">No providers configured</CardTitle>
              <CardDescription>
                Add an LLM provider to start. OpenRouter is recommended for easy access to all models.
              </CardDescription>
            </CardHeader>
          </Card>
        )
      )}
    </div>
  );
}
