import { useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { StatCard } from "@/components/StatCard";
import { Badge } from "@/components/ui/badge";
import { Cpu, Activity, AlertTriangle } from "lucide-react";
import { api } from "@/services/api";

interface Device {
  id: number;
  name: string;
  status: "online" | "offline" | "warning";
  user_id: number;
}

interface Alert {
  id: number;
  message: string;
  severity: "CRITICAL" | "WARNING" | "INFO";
  is_acknowledged: boolean;
  device_id: number;
  created_at: string;
}

export default function UserDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [devices, setDevices] = useState<Device[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // /devices endpoint is already scoped to the current user.
        const userDevices = await api.getDevices();
        setDevices(userDevices);

        const userDeviceIds = userDevices.map((d) => d.id);
        const userAlerts = await api.getAlertsForDevices(userDeviceIds);
        setAlerts(userAlerts);
      } catch (error) {
        console.error("Failed to fetch dashboard data:", error);
      } finally {
        setLoading(false);
      }
    };

    if (user?.id) {
      fetchData();
      const intervalId = window.setInterval(fetchData, 15000);
      return () => window.clearInterval(intervalId);
    }
  }, [user?.id]);

  const activeDevices = devices.filter((d) => String(d.status).toLowerCase() === "online").length;
  const unresolvedAlerts = alerts.filter((a) => !a.is_acknowledged);

  const statusColors: Record<string, string> = {
    online: "border-success text-success",
    offline: "border-destructive text-destructive",
    warning: "border-warning text-warning",
  };

  if (loading) {
    return <div className="text-center py-12">Loading dashboard...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Welcome, {user?.name}</h1>
        <p className="text-muted-foreground text-sm">Your aquaculture monitoring overview</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard title="My Devices" value={devices.length} icon={Cpu} variant="primary" />
        <StatCard title="Active Devices" value={activeDevices} icon={Activity} variant="accent" />
        <StatCard title="Active Alerts" value={unresolvedAlerts.length} icon={AlertTriangle} variant={unresolvedAlerts.length > 0 ? "warning" : "default"} />
      </div>

      {/* Latest readings */}
      {devices.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold text-foreground mb-3">Your Devices</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {devices.map((device) => (
              <div
                key={device.id}
                className="rounded-lg border bg-card shadow-card p-4 cursor-pointer hover:shadow-elevated transition-shadow"
                onClick={() => navigate(`/dashboard/devices/${device.id}`)}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="font-medium text-foreground">{device.name}</span>
                  <Badge variant="outline" className={statusColors[String(device.status).toLowerCase()]}>
                    {String(device.status).toLowerCase()}
                  </Badge>
                </div>
                <p className="text-sm text-muted-foreground">Device #{device.id}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent alerts */}
      {unresolvedAlerts.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold text-foreground mb-3">Recent Alerts</h2>
          <div className="space-y-2">
            {unresolvedAlerts.slice(0, 3).map((alert) => (
              <div key={alert.id} className={`rounded-lg border p-3 flex items-center gap-3 ${alert.severity === "CRITICAL" ? "border-destructive/30 bg-destructive/5" : "border-warning/30 bg-warning/5"}`}>
                <AlertTriangle className={`h-4 w-4 shrink-0 ${alert.severity === "CRITICAL" ? "text-destructive" : "text-warning"}`} />
                <div className="flex-1">
                  <p className="text-sm font-medium text-foreground">{alert.message}</p>
                  <p className="text-xs text-muted-foreground">Device #{alert.device_id} | {new Date(alert.created_at).toLocaleString()}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

