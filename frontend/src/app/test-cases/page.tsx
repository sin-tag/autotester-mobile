import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { FileText } from "lucide-react";

export default function TestCasesPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Test Cases</h1>
        <p className="text-muted-foreground">
          Manage your test cases, define steps, and link dependencies
        </p>
      </div>
      <Card>
        <CardHeader className="flex flex-col items-center py-12">
          <FileText className="h-12 w-12 text-muted-foreground/50" />
          <CardTitle className="mt-4">No test cases yet</CardTitle>
          <CardDescription>
            Create your first test case to get started with automated testing.
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  );
}
