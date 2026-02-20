"use client";

import { useQuery } from "@tanstack/react-query";
import { api, type SystemStatus } from "@/lib/api";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Monitor, Smartphone, Brain, CheckCircle, XCircle } from "lucide-react";

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery<SystemStatus>({
    queryKey: ["system-status"],
    queryFn: api.system.status,
    refetchInterval: 10_000,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          AutoTester Mobile — LLM-powered autonomous testing
        </p>
      </div>

      {isLoading && (
        <p className="text-sm text-muted-foreground">Loading system status...</p>
      )}

      {error && (
        <Card className="border-destructive">
          <CardHeader>
            <CardTitle className="text-destructive">Connection Error</CardTitle>
            <CardDescription>
              Cannot reach backend. Make sure the backend is running on port 8000.
            </CardDescription>
          </CardHeader>
        </Card>
      )}

      {data && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {/* OS Info */}
          <Card>
            <CardHeader className="flex flex-row items-center gap-3 space-y-0 pb-2">
              <Monitor className="h-5 w-5 text-muted-foreground" />
              <CardTitle className="text-sm font-medium">
                Operating System
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-lg font-bold">
                {data.os.system} {data.os.release}
              </div>
              <p className="text-xs text-muted-foreground">
                {data.os.machine} &middot; Python {data.os.python_version}
              </p>
            </CardContent>
          </Card>

          {/* ADB Status */}
          <Card>
            <CardHeader className="flex flex-row items-center gap-3 space-y-0 pb-2">
              {data.adb.installed ? (
                <CheckCircle className="h-5 w-5 text-green-500" />
              ) : (
                <XCircle className="h-5 w-5 text-destructive" />
              )}
              <CardTitle className="text-sm font-medium">ADB Status</CardTitle>
            </CardHeader>
            <CardContent>
              {data.adb.installed ? (
                <>
                  <div className="text-lg font-bold">
                    <Badge variant="default" className="bg-green-600">
                      Installed
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {data.adb.version}
                  </p>
                </>
              ) : (
                <>
                  <Badge variant="destructive">Not Found</Badge>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {data.adb.error}
                  </p>
                </>
              )}
            </CardContent>
          </Card>

          {/* Connected Devices */}
          <Card>
            <CardHeader className="flex flex-row items-center gap-3 space-y-0 pb-2">
              <Smartphone className="h-5 w-5 text-muted-foreground" />
              <CardTitle className="text-sm font-medium">Devices</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{data.devices.length}</div>
              <p className="text-xs text-muted-foreground">
                {data.devices.length === 0
                  ? "No devices connected"
                  : `${data.devices.filter((d) => !d.is_emulator).length} physical, ${data.devices.filter((d) => d.is_emulator).length} emulator`}
              </p>
            </CardContent>
          </Card>

          {/* LLM Config Placeholder */}
          <Card>
            <CardHeader className="flex flex-row items-center gap-3 space-y-0 pb-2">
              <Brain className="h-5 w-5 text-muted-foreground" />
              <CardTitle className="text-sm font-medium">
                LLM Providers
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">-</div>
              <p className="text-xs text-muted-foreground">
                Configure in LLM Config page
              </p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Device List */}
      {data && data.devices.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Connected Devices</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {data.devices.map((device) => (
                <div
                  key={device.serial}
                  className="flex items-center justify-between rounded-md border p-3"
                >
                  <div className="flex items-center gap-3">
                    <Smartphone className="h-4 w-4 text-muted-foreground" />
                    <div>
                      <p className="text-sm font-medium">{device.serial}</p>
                      <p className="text-xs text-muted-foreground">
                        {device.model || device.device || "Unknown device"}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {device.is_emulator && (
                      <Badge variant="outline">Emulator</Badge>
                    )}
                    <Badge
                      variant={
                        device.state === "device" ? "default" : "secondary"
                      }
                    >
                      {device.state}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
