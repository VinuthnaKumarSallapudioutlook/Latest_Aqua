import { useEffect, useMemo, useState } from "react";
import { StatCard } from "@/components/StatCard";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { api } from "@/services/api";
import { Activity, AlertTriangle, Cpu, ShieldCheck, Users } from "lucide-react";

interface UserItem {
  id: number;
  name: string;
  email: string;
  role: "admin" | "manager" | "user";
  status: "active" | "inactive" | "suspended";
  devices_count?: number;
  managed_by_admin_id?: number | null;
}

interface DeviceItem {
  id: number;
  device_code: string;
  name: string;
  location: string;
  status: "online" | "offline" | "warning";
  last_active?: string | null;
  user_id: number;
}

interface DashboardStats {
  total_devices: number;
  online_devices: number;
  offline_devices: number;
  warning_devices: number;
  total_users: number;
  active_users: number;
  total_alerts: number;
  critical_alerts: number;
  warning_alerts: number;
  acknowledged_alerts: number;
}

interface SystemHealth {
  server_status?: string;
  database_status?: string;
  cpu_usage?: number;
  memory_usage?: number;
  disk_usage?: number;
}

const statusClassNames: Record<string, string> = {
  active: "border-success text-success",
  inactive: "border-muted-foreground text-muted-foreground",
  suspended: "border-destructive text-destructive",
  online: "border-success text-success",
  offline: "border-destructive text-destructive",
  warning: "border-warning text-warning",
};

export default function ManagerAnalyticsPage() {
  const [loading, setLoading] = useState(true);
  const [users, setUsers] = useState<UserItem[]>([]);
  const [devices, setDevices] = useState<DeviceItem[]>([]);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [statsResponse, healthResponse, usersData, devicesData] = await Promise.all([
          api.getDashboardStats(),
          api.getSystemHealth(),
          api.getUsers(),
          api.getAdminDevices(),
        ]);

        setStats(statsResponse.data as DashboardStats);
        setHealth(healthResponse.data as SystemHealth);
        setUsers((usersData as UserItem[]).filter((user) => String(user.role).toLowerCase() !== "manager"));
        setDevices(devicesData as DeviceItem[]);
      } catch (error) {
        console.error("Failed to load manager analytics:", error);
      } finally {
        setLoading(false);
      }
    };

    load();
  }, []);

  const admins = useMemo(
    () => users.filter((user) => String(user.role).toLowerCase() === "admin"),
    [users]
  );
  const standardUsers = useMemo(
    () => users.filter((user) => String(user.role).toLowerCase() === "user"),
    [users]
  );
  const usersByStatus = useMemo(
    () => ({
      active: users.filter((user) => String(user.status).toLowerCase() === "active").length,
      inactive: users.filter((user) => String(user.status).toLowerCase() === "inactive").length,
      suspended: users.filter((user) => String(user.status).toLowerCase() === "suspended").length,
    }),
    [users]
  );
  const ownerMap = useMemo(
    () => users.reduce<Record<number, string>>((acc, user) => {
      acc[user.id] = user.name;
      return acc;
    }, {}),
    [users]
  );
  const deviceUtilization = stats?.total_devices ? Math.round((stats.online_devices / stats.total_devices) * 100) : 0;

  if (loading) {
    return <div className="py-12 text-center">Loading analytics...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Manager Analytics</h1>
        <p className="text-sm text-muted-foreground">System-wide user and device visibility for manager operations.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard title="Admins" value={admins.length} icon={ShieldCheck} variant="default" />
        <StatCard title="Users" value={standardUsers.length} icon={Users} variant="primary" />
        <StatCard title="Devices" value={stats?.total_devices ?? devices.length} icon={Cpu} variant="default" />
        <StatCard title="Online Devices" value={stats?.online_devices ?? 0} icon={Activity} variant="accent" />
        <StatCard title="Open Alerts" value={(stats?.total_alerts ?? 0) - (stats?.acknowledged_alerts ?? 0)} icon={AlertTriangle} variant="warning" />
      </div>

      <Tabs defaultValue="overview" className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="users">Users</TabsTrigger>
          <TabsTrigger value="devices">Devices</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Device Utilization</CardTitle>
                <CardDescription>How many registered devices are currently online.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Online ratio</span>
                  <span className="font-medium">{deviceUtilization}%</span>
                </div>
                <Progress value={deviceUtilization} />
                <div className="grid grid-cols-3 gap-3 text-sm">
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">Online</div>
                    <div className="mt-1 text-lg font-semibold">{stats?.online_devices ?? 0}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">Offline</div>
                    <div className="mt-1 text-lg font-semibold">{stats?.offline_devices ?? 0}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">Warning</div>
                    <div className="mt-1 text-lg font-semibold">{stats?.warning_devices ?? 0}</div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg">User Health</CardTitle>
                <CardDescription>Current account distribution across active states.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between rounded-md border p-3">
                  <span className="text-sm text-muted-foreground">Active</span>
                  <span className="font-semibold">{usersByStatus.active}</span>
                </div>
                <div className="flex items-center justify-between rounded-md border p-3">
                  <span className="text-sm text-muted-foreground">Inactive</span>
                  <span className="font-semibold">{usersByStatus.inactive}</span>
                </div>
                <div className="flex items-center justify-between rounded-md border p-3">
                  <span className="text-sm text-muted-foreground">Suspended</span>
                  <span className="font-semibold">{usersByStatus.suspended}</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg">System Health</CardTitle>
                <CardDescription>Manager-facing health snapshot from the backend analytics endpoint.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between rounded-md border p-3">
                  <span className="text-sm text-muted-foreground">Server</span>
                  <Badge variant="outline">{health?.server_status ?? "unknown"}</Badge>
                </div>
                <div className="flex items-center justify-between rounded-md border p-3">
                  <span className="text-sm text-muted-foreground">Database</span>
                  <Badge variant="outline">{health?.database_status ?? "unknown"}</Badge>
                </div>
                <div className="space-y-2 rounded-md border p-3 text-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground">CPU usage</span>
                    <span>{health?.cpu_usage ?? 0}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground">Memory usage</span>
                    <span>{health?.memory_usage ?? 0}%</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground">Disk usage</span>
                    <span>{health?.disk_usage ?? 0}%</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="users">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">User Coverage</CardTitle>
              <CardDescription>All admins and users visible to the manager role.</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Devices</TableHead>
                    <TableHead>Managed By Admin</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {users.map((user) => (
                    <TableRow key={user.id}>
                      <TableCell className="font-medium">{user.name}</TableCell>
                      <TableCell className="text-muted-foreground">{user.email}</TableCell>
                      <TableCell>
                        <Badge variant={user.role === "admin" ? "default" : "secondary"}>{user.role}</Badge>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline" className={statusClassNames[String(user.status).toLowerCase()]}>
                          {String(user.status).toLowerCase()}
                        </Badge>
                      </TableCell>
                      <TableCell>{user.devices_count ?? 0}</TableCell>
                      <TableCell>{user.managed_by_admin_id ?? "-"}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="devices">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Device Fleet Detail</CardTitle>
              <CardDescription>Operational status and ownership for all registered devices.</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Code</TableHead>
                    <TableHead>Name</TableHead>
                    <TableHead>Owner</TableHead>
                    <TableHead>Location</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Last Active</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {devices.map((device) => (
                    <TableRow key={device.id}>
                      <TableCell className="font-mono text-xs">{device.device_code}</TableCell>
                      <TableCell className="font-medium">{device.name}</TableCell>
                      <TableCell>{ownerMap[device.user_id] || `User #${device.user_id}`}</TableCell>
                      <TableCell className="text-muted-foreground">{device.location}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className={statusClassNames[String(device.status).toLowerCase()]}>
                          {String(device.status).toLowerCase()}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-muted-foreground">
                        {device.last_active ? new Date(device.last_active).toLocaleString() : "Never"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
