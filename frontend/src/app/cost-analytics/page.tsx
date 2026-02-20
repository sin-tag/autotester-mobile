import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { DollarSign } from "lucide-react";

export default function CostAnalyticsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Cost Analytics</h1>
        <p className="text-muted-foreground">
          Track LLM spending by provider, model, and test run
        </p>
      </div>
      <Card>
        <CardHeader className="flex flex-col items-center py-12">
          <DollarSign className="h-12 w-12 text-muted-foreground/50" />
          <CardTitle className="mt-4">No cost data yet</CardTitle>
          <CardDescription>
            Run some tests to see cost breakdown by provider, model, and vision vs text.
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  );
}
