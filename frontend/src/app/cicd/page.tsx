import { Card, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { GitBranch } from "lucide-react";

export default function CICDPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">CI/CD Integration</h1>
        <p className="text-muted-foreground">
          Upload APKs, configure webhooks, and automate test triggers
        </p>
      </div>
      <Card>
        <CardHeader className="flex flex-col items-center py-12">
          <GitBranch className="h-12 w-12 text-muted-foreground/50" />
          <CardTitle className="mt-4">No APK builds yet</CardTitle>
          <CardDescription>
            Upload an APK file or provide a download URL to get started.
          </CardDescription>
        </CardHeader>
      </Card>
    </div>
  );
}
