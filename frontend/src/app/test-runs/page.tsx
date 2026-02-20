import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Play } from "lucide-react";

export default function TestRunsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Test Runs</h1>
        <p className="text-muted-foreground">
          View test execution history and live running tests
        </p>
      </div>
      <Card>
        <CardHeader className="flex flex-col items-center py-12">
          <Play className="h-12 w-12 text-muted-foreground/50" />
          <CardTitle className="mt-4">No test runs yet</CardTitle>
          <CardDescription>
            Execute test cases from the Test Cases page to see results here.
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  );
}
