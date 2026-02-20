import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Brain } from "lucide-react";

export default function LLMConfigPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">LLM Configuration</h1>
        <p className="text-muted-foreground">
          Configure AI providers, models, and API keys
        </p>
      </div>
      <Card>
        <CardHeader className="flex flex-col items-center py-12">
          <Brain className="h-12 w-12 text-muted-foreground/50" />
          <CardTitle className="mt-4">No providers configured</CardTitle>
          <CardDescription>
            Add an LLM provider (OpenAI, Gemini, Azure, Bedrock, Ollama, or OpenRouter) to start testing.
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  );
}
