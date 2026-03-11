import { useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { api } from "@/services/api";
import { AlertTriangle, CheckCircle2, Clock3, Cpu, ShieldCheck, Users } from "lucide-react";

interface UserItem {
  id: number;
  role: "admin" | "manager" | "user";
  status: "active" | "inactive" | "suspended";
}

interface DeviceItem {
  id: number;
  status: "online" | "offline" | "warning";
  last_active?: string | null;
}

interface AlertItem {
  id: number;
  severity: "critical" | "warning" | "info";
  is_acknowledged: boolean;
  message: string;
  created_at: string;
}

const recommendationCatalog = [
  "Manager alert center with acknowledge and resolve actions.",
  "Bulk user status updates for inactive and suspended accounts.",
  "Export options for users, devices, and analytics tables.",
  "Manager-visible password reset audit trail and reset expiry policy.",
  "Device health SLA indicators based on last reading freshness.",
];

const toneClasses: Record<string, string> = {
  secondary: "border-transparent bg-secondary text-secondary-foreground",
  warning: "border-warning/40 bg-warning/10 text-warning",
  destructive: "border-destructive/40 bg-destructive/10 text-destructive",
};

export default function ManagerUpdatesPage() {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [devices, setDevices] = useState<DeviceItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [usersData, devicesData, alertsData] = await Promise.all([
          api.getUsers(),
          api.getAdminDevices(),
          api.getAlerts(),
        ]);
        setUsers((usersData as UserItem[]).filter((user) => String(user.role).toLowerCase() !== "manager"));
        setDevices(devicesData as DeviceItem[]);
        setAlerts(alertsData as AlertItem[]);
      } catch (error) {
        console.error("Failed to load manager updates:", error);
      } finally {
        setLoading(false);
      }
    };

    load();
  }, []);

  const actionItems = useMemo(() => {
    const inactiveUsers = users.filter((user) => String(user.status).toLowerCase() === "inactive").length;
    const suspendedUsers = users.filter((user) => String(user.status).toLowerCase() === "suspended").length;
    const offlineDevices = devices.filter((device) => String(device.status).toLowerCase() === "offline").length;
    const warningDevices = devices.filter((device) => String(device.status).toLowerCase() === "warning").length;
    const criticalAlerts = alerts.filter((alert) => String(alert.severity).toLowerCase() === "critical" && !alert.is_acknowledged).length;

    return [
      {
        icon: AlertTriangle,
        label: "Critical alert follow-up",
        value: criticalAlerts,
        detail: criticalAlerts > 0 ? "Immediate review needed." : "No outstanding critical alerts.",
        tone: criticalAlerts > 0 ? "destructive" : "secondary",
      },
      {
        icon: Cpu,
        label: "Offline devices",
        value: offlineDevices,
        detail: offlineDevices > 0 ? "Check power, network, and sensor connectivity." : "All devices are responsive.",
        tone: offlineDevices > 0 ? "warning" : "secondary",
      },
      {
        icon: Clock3,
        label: "Warning devices",
        value: warningDevices,
        detail: warningDevices > 0 ? "Review sensor quality and thresholds." : "No warning-state devices.",
        tone: warningDevices > 0 ? "warning" : "secondary",
      },
      {
        icon: Users,
        label: "Inactive accounts",
        value: inactiveUsers,
        detail: inactiveUsers > 0 ? "Re-activate or clean up stale accounts." : "No inactive accounts.",
        tone: inactiveUsers > 0 ? "warning" : "secondary",
      },
      {
        icon: ShieldCheck,
        label: "Suspended accounts",
        value: suspendedUsers,
        detail: suspendedUsers > 0 ? "Review the reason and next action." : "No suspended accounts.",
        tone: suspendedUsers > 0 ? "destructive" : "secondary",
      },
    ];
  }, [alerts, devices, users]);

  const latestAlerts = useMemo(
    () =>
      alerts
        .slice()
        .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
        .slice(0, 5),
    [alerts]
  );

  if (loading) {
    return <div className="py-12 text-center">Loading updates...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Manager Updates</h1>
        <p className="text-sm text-muted-foreground">Operational follow-ups and recommended platform improvements.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Actionable Updates</CardTitle>
            <CardDescription>Current items that the manager should review from live system data.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {actionItems.map((item) => (
              <div key={item.label} className="rounded-lg border p-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <item.icon className="h-4 w-4 text-primary" />
                    <div>
                      <div className="font-medium">{item.label}</div>
                      <div className="text-sm text-muted-foreground">{item.detail}</div>
                    </div>
                  </div>
                  <Badge variant="outline" className={toneClasses[item.tone]}>
                    {item.value}
                  </Badge>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Suggested Product Updates</CardTitle>
            <CardDescription>Missing manager capabilities worth adding next.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {recommendationCatalog.map((recommendation, index) => (
              <div key={recommendation}>
                <div className="flex items-start gap-3">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 text-primary" />
                  <div className="text-sm">{recommendation}</div>
                </div>
                {index < recommendationCatalog.length - 1 && <Separator className="mt-3" />}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Recent Alert Feed</CardTitle>
          <CardDescription>Latest alerts visible to the manager role.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {latestAlerts.length === 0 ? (
            <p className="text-sm text-muted-foreground">No alerts available.</p>
          ) : (
            latestAlerts.map((alert) => (
              <div key={alert.id} className="rounded-lg border p-4">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <div className="font-medium">{alert.message}</div>
                    <div className="text-sm text-muted-foreground">{new Date(alert.created_at).toLocaleString()}</div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="outline">{alert.severity}</Badge>
                    <Badge variant={alert.is_acknowledged ? "secondary" : "destructive"}>
                      {alert.is_acknowledged ? "acknowledged" : "open"}
                    </Badge>
                  </div>
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
