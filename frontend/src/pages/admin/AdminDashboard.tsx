import { useEffect, useMemo, useState } from "react";
import { StatCard } from "@/components/StatCard";
import { SensorChart, SensorChartPoint } from "@/components/SensorChart";
import { Users, Cpu, Activity, Database, AlertTriangle, Plus, Clock } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { api } from "@/services/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

interface UserItem {
  id: number;
  name: string;
  email: string;
  role: "admin" | "user";
}

interface DeviceItem {
  id: number;
  status: "online" | "offline" | "warning";
}

interface AlertItem {
  id: number;
  message: string;
  severity: "CRITICAL" | "WARNING" | "INFO";
  is_acknowledged: boolean;
  sensor: string;
  value: number;
  threshold: number;
  created_at: string;
  device_id: number;
}

interface SensorReading {
  created_at: string;
  temperature: number | null;
  ph: number | null;
  dissolved_oxygen: number | null;
  water_level: number | null;
}

export default function AdminDashboard() {
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalDevices: 0,
    activeDevices: 0,
    unresolvedAlerts: 0,
    sensorRecords: 0,
  });
  const [chartData, setChartData] = useState<SensorChartPoint[]>([]);
  const [recentAlerts, setRecentAlerts] = useState<AlertItem[]>([]);

  const [users, setUsers] = useState<UserItem[]>([]);
  const [isAddDeviceOpen, setIsAddDeviceOpen] = useState(false);
  const [savingDevice, setSavingDevice] = useState(false);
  const [deviceForm, setDeviceForm] = useState({
    userId: "",
    deviceCode: "",
    name: "",
    location: "",
    serialNumber: "",
    description: "",
  });

  const onlyUsers = useMemo(() => users.filter((u) => String(u.role).toLowerCase() !== "admin"), [users]);

  const fetchDashboardData = async () => {
    try {
      const [allUsers, devices, alerts] = await Promise.all([
        api.getUsers(),
        api.getAdminDevices(),
        api.getAlerts(),
      ]);

      setUsers(allUsers as UserItem[]);

      const userCount = (allUsers as UserItem[]).filter((u) => String(u.role).toLowerCase() !== "admin").length;
      const active = (devices as DeviceItem[]).filter((d) => String(d.status).toLowerCase() === "online").length;
      const unresolved = (alerts as AlertItem[]).filter((a) => !a.is_acknowledged).length;
      setRecentAlerts(
        (alerts as AlertItem[])
          .filter((a) => !a.is_acknowledged)
          .slice(0, 5)
      );

      let sensorRecords = 0;
      if ((devices as DeviceItem[]).length > 0) {
        const readingsByDevice = await Promise.all((devices as DeviceItem[]).map((d) => api.getReadingsLastDays(d.id, 1)));
        sensorRecords = readingsByDevice.reduce((acc, readings) => acc + readings.length, 0);

        const firstDeviceReadings = readingsByDevice[0] as SensorReading[];
        const mapped = firstDeviceReadings
          .map((r) => {
            const t = new Date(r.created_at);
            return {
              time: t.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
              timestamp: t.getTime(),
              temperature: r.temperature,
              ph: r.ph,
              dissolvedOxygen: r.dissolved_oxygen,
              waterLevel: r.water_level,
            };
          })
          .sort((a, b) => a.timestamp - b.timestamp);
        setChartData(mapped);
      } else {
        setChartData([]);
      }

      setStats({
        totalUsers: userCount,
        totalDevices: (devices as DeviceItem[]).length,
        activeDevices: active,
        unresolvedAlerts: unresolved,
        sensorRecords,
      });
    } catch (error) {
      console.error("Failed to fetch dashboard stats:", error);
    }
  };

  useEffect(() => {
    fetchDashboardData();
    const intervalId = window.setInterval(fetchDashboardData, 15000);
    return () => window.clearInterval(intervalId);
  }, []);

  const handleCreateDevice = async () => {
    if (!deviceForm.userId || !deviceForm.deviceCode || !deviceForm.name || !deviceForm.location) {
      return;
    }

    try {
      setSavingDevice(true);
      await api.createAdminDevice(Number(deviceForm.userId), {
        device_code: deviceForm.deviceCode,
        name: deviceForm.name,
        location: deviceForm.location,
        serial_number: deviceForm.serialNumber || null,
        description: deviceForm.description || null,
      });

      setIsAddDeviceOpen(false);
      setDeviceForm({
        userId: "",
        deviceCode: "",
        name: "",
        location: "",
        serialNumber: "",
        description: "",
      });

      await fetchDashboardData();
    } catch (error) {
      console.error("Failed to create device:", error);
    } finally {
      setSavingDevice(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Dashboard</h1>
          <p className="text-muted-foreground text-sm">Overview of your aquaculture monitoring system</p>
        </div>

        <Dialog open={isAddDeviceOpen} onOpenChange={setIsAddDeviceOpen}>
          <DialogTrigger asChild>
            <Button className="gradient-ocean text-primary-foreground border-0">
              <Plus className="h-4 w-4 mr-2" />
              Add Device
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-xl">
            <DialogHeader>
              <DialogTitle>Add Device</DialogTitle>
              <DialogDescription>Create a new device and assign it to a user.</DialogDescription>
            </DialogHeader>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="space-y-1.5 md:col-span-2">
                <Label>Assign To User</Label>
                <Select value={deviceForm.userId} onValueChange={(value) => setDeviceForm((p) => ({ ...p, userId: value }))}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select user" />
                  </SelectTrigger>
                  <SelectContent>
                    {onlyUsers.map((u) => (
                      <SelectItem key={u.id} value={String(u.id)}>{`${u.name} (${u.email})`}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label>Device Code</Label>
                <Input value={deviceForm.deviceCode} onChange={(e) => setDeviceForm((p) => ({ ...p, deviceCode: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Device Name</Label>
                <Input value={deviceForm.name} onChange={(e) => setDeviceForm((p) => ({ ...p, name: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Location</Label>
                <Input value={deviceForm.location} onChange={(e) => setDeviceForm((p) => ({ ...p, location: e.target.value }))} />
              </div>
              <div className="space-y-1.5">
                <Label>Serial Number</Label>
                <Input value={deviceForm.serialNumber} onChange={(e) => setDeviceForm((p) => ({ ...p, serialNumber: e.target.value }))} />
              </div>
              <div className="space-y-1.5 md:col-span-2">
                <Label>Description</Label>
                <Input value={deviceForm.description} onChange={(e) => setDeviceForm((p) => ({ ...p, description: e.target.value }))} />
              </div>
            </div>

            <DialogFooter>
              <Button variant="outline" onClick={() => setIsAddDeviceOpen(false)}>Cancel</Button>
              <Button onClick={handleCreateDevice} disabled={savingDevice || !deviceForm.userId || !deviceForm.deviceCode || !deviceForm.name || !deviceForm.location}>
                {savingDevice ? "Creating..." : "Create Device"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard title="Total Users" value={stats.totalUsers} icon={Users} variant="primary" />
        <StatCard title="Total Devices" value={stats.totalDevices} icon={Cpu} variant="default" />
        <StatCard
          title="Active Devices"
          value={stats.activeDevices}
          icon={Activity}
          variant="accent"
          trend={stats.totalDevices > 0 ? `${Math.round((stats.activeDevices / stats.totalDevices) * 100)}% uptime` : "0% uptime"}
        />
        <StatCard title="Sensor Records (24h)" value={stats.sensorRecords} icon={Database} variant="default" />
        <StatCard title="Active Alerts" value={stats.unresolvedAlerts} icon={AlertTriangle} variant={stats.unresolvedAlerts > 3 ? "destructive" : "warning"} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <SensorChart title="Temperature Trends" dataKey="temperature" color="hsl(var(--chart-1))" unit="C" data={chartData} />
        <SensorChart title="pH Trends" dataKey="ph" color="hsl(var(--chart-2))" unit="" data={chartData} />
        <SensorChart title="Dissolved Oxygen" dataKey="dissolvedOxygen" color="hsl(var(--chart-3))" unit="mg/L" data={chartData} />
        <SensorChart title="Water Level" dataKey="waterLevel" color="hsl(var(--chart-4))" unit="%" data={chartData} />
      </div>

      <div className="space-y-3">
        <h2 className="text-lg font-semibold text-foreground">Recent Alerts</h2>
        {recentAlerts.length === 0 ? (
          <div className="rounded-lg border bg-card p-4 text-sm text-muted-foreground">No active alerts</div>
        ) : (
          recentAlerts.map((alert) => (
            <div
              key={alert.id}
              className={`rounded-lg border p-4 flex items-start gap-4 ${
                alert.severity === "CRITICAL" ? "border-destructive/30 bg-destructive/5" : "border-warning/30 bg-warning/5"
              }`}
            >
              <AlertTriangle className={`h-5 w-5 shrink-0 mt-0.5 ${alert.severity === "CRITICAL" ? "text-destructive" : "text-warning"}`} />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-medium text-foreground">{alert.message}</span>
                </div>
                <div className="flex items-center gap-3 mt-1 text-sm text-muted-foreground">
                  <span>Device #{alert.device_id}</span>
                  <span>|</span>
                  <span>
                    {alert.sensor}: {alert.value} (threshold: {alert.threshold})
                  </span>
                </div>
                <div className="flex items-center gap-1 mt-1 text-xs text-muted-foreground">
                  <Clock className="h-3 w-3" />
                  {new Date(alert.created_at).toLocaleString()}
                </div>
              </div>
              <Badge variant={alert.severity === "CRITICAL" ? "destructive" : "outline"} className={alert.severity === "WARNING" ? "border-warning text-warning" : ""}>
                {alert.severity}
              </Badge>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
