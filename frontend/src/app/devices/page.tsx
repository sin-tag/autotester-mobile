"use client";

import { useQuery } from "@tanstack/react-query";
import { api, type SystemStatus } from "@/lib/api";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Smartphone, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function DevicesPage() {
  const { data, isLoading, refetch } = useQuery<SystemStatus>({
    queryKey: ["system-status"],
    queryFn: api.system.status,
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Devices</h1>
          <p className="text-muted-foreground">
            Manage connected Android devices and emulators
          </p>
        </div>
        <Button variant="outline" onClick={() => refetch()} disabled={isLoading}>
          <RefreshCw className={`mr-2 h-4 w-4 ${isLoading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>

      {/* ADB Status */}
      {data && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">ADB Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-4">
              <Badge variant={data.adb.installed ? "default" : "destructive"}>
                {data.adb.installed ? "Installed" : "Not Found"}
              </Badge>
              {data.adb.version && (
                <span className="text-sm text-muted-foreground">
                  {data.adb.version}
                </span>
              )}
              {data.adb.error && (
                <span className="text-sm text-destructive">{data.adb.error}</span>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Device List */}
      {data && data.devices.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data.devices.map((device) => (
            <Card key={device.serial}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">{device.serial}</CardTitle>
                  <Badge
                    variant={device.state === "device" ? "default" : "secondary"}
                  >
                    {device.state}
                  </Badge>
                </div>
                <CardDescription>
                  {device.model || device.device || "Unknown device"}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2">
                  {device.is_emulator && (
                    <Badge variant="outline">Emulator</Badge>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        data && (
          <Card>
            <CardHeader className="flex flex-col items-center py-12">
              <Smartphone className="h-12 w-12 text-muted-foreground/50" />
              <CardTitle className="mt-4">No devices connected</CardTitle>
              <CardDescription>
                Connect an Android device via USB or start an emulator.
              </CardDescription>
            </CardHeader>
          </Card>
        )
      )}
    </div>
  );
}
