"use client";

import { type TaskStep } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { CheckCircle2, Circle, Loader2, XCircle, SkipForward } from "lucide-react";

const statusConfig: Record<string, { icon: React.ElementType; color: string; label: string }> = {
  pending: { icon: Circle, color: "text-muted-foreground", label: "Pending" },
  running: { icon: Loader2, color: "text-yellow-500", label: "Running" },
  completed: { icon: CheckCircle2, color: "text-green-500", label: "Done" },
  failed: { icon: XCircle, color: "text-red-500", label: "Failed" },
  skipped: { icon: SkipForward, color: "text-muted-foreground", label: "Skipped" },
};

interface TaskProgressCardProps {
  tasks: TaskStep[];
}

export function TaskProgressCard({ tasks }: TaskProgressCardProps) {
  return (
    <div className="mt-2 space-y-1">
      {tasks.map((task) => {
        const config = statusConfig[task.status] || statusConfig.pending;
        const Icon = config.icon;
        return (
          <div
            key={task.order}
            className="flex items-start gap-2 rounded-md bg-muted/50 px-3 py-2 text-sm"
          >
            <Icon
              className={`mt-0.5 h-4 w-4 shrink-0 ${config.color} ${task.status === "running" ? "animate-spin" : ""}`}
            />
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-medium text-xs text-muted-foreground">
                  #{task.order}
                </span>
                <span>{task.description}</span>
              </div>
              {task.ai_observation && (
                <p className="mt-1 text-xs text-muted-foreground">
                  {task.ai_observation}
                </p>
              )}
              {task.error && (
                <p className="mt-1 text-xs text-destructive">
                  {task.error}
                </p>
              )}
            </div>
            <Badge variant="outline" className="text-xs shrink-0">
              {config.label}
            </Badge>
          </div>
        );
      })}
    </div>
  );
}
