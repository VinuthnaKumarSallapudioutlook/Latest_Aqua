import { useParams, useNavigate, useLocation } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ArrowLeft, Cpu, MapPin, Clock, Activity, UserRound } from "lucide-react";
import { api } from "@/services/api";

interface User {
  id: number;
  name: string;
  email: string;
  role: "admin" | "manager" | "user";
  status: "active" | "inactive" | "suspended";
  created_at: string;
  managed_by_admin_id?: number | null;
}

interface Device {
  id: number;
  name: string;
  device_code: string;
  location: string;
  status: "online" | "offline" | "warning";
  last_active: string;
  user_id: number;
}

export default function UserDetailsPage() {
  const { userId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const routePrefix = location.pathname.startsWith("/manager") ? "/manager" : "/admin";
  const [user, setUser] = useState<User | null>(null);
  const [allUsers, setAllUsers] = useState<User[]>([]);
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [usersData, devicesData] = await Promise.all([
          api.getUsers(),
          api.getAdminDevices(),
        ]);

        const parsedUsers = usersData as User[];
        const foundUser = parsedUsers.find((u) => u.id === parseInt(userId || "0"));
        setAllUsers(parsedUsers);
        setUser(foundUser || null);
        setDevices(devicesData as Device[]);
      } catch (error) {
        console.error("Failed to fetch user details:", error);
      } finally {
        setLoading(false);
      }
    };

    if (userId) {
      fetchData();
    }
  }, [userId]);

  const statusColors: Record<string, string> = {
    online: "border-success text-success",
    offline: "border-destructive text-destructive",
    warning: "border-warning text-warning",
  };

  const adminCreatedUsers = useMemo(() => {
    if (!user || user.role !== "admin") return [];
    return allUsers.filter((u) => u.role === "user" && u.managed_by_admin_id === user.id);
  }, [user, allUsers]);

  const directUserDevices = useMemo(() => {
    if (!user) return [];
    return devices.filter((d) => d.user_id === user.id);
  }, [user, devices]);

  const adminManagedDevices = useMemo(() => {
    if (!user || user.role !== "admin") return [];
    const userIds = new Set(adminCreatedUsers.map((u) => u.id));
    return devices.filter((d) => userIds.has(d.user_id));
  }, [user, adminCreatedUsers, devices]);

  const creatorAdmin = useMemo(() => {
    if (!user || user.role !== "user" || !user.managed_by_admin_id) return null;
    return allUsers.find((u) => u.id === user.managed_by_admin_id) || null;
  }, [user, allUsers]);

  if (loading) {
    return <div className="text-center py-12">Loading...</div>;
  }

  if (!user) {
    return <div className="text-center text-muted-foreground py-20">User not found</div>;
  }

  return (
    <div className="space-y-6">
      <Button variant="ghost" size="sm" onClick={() => navigate(-1)} className="text-muted-foreground">
        <ArrowLeft className="h-4 w-4 mr-1" /> Back
      </Button>

      <div className="rounded-lg border bg-card shadow-card p-6">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-foreground">{user.name}</h1>
            <p className="text-muted-foreground">{user.email}</p>
            <div className="flex gap-2 mt-3">
              <Badge variant={user.role === "admin" ? "default" : "secondary"}>
                {user.role.toLowerCase()}
              </Badge>
              <Badge variant="outline" className={user.status === "active" ? "border-success text-success" : ""}>
                {user.status.toLowerCase()}
              </Badge>
            </div>
          </div>
          <p className="text-sm text-muted-foreground">
            Joined {new Date(user.created_at).toLocaleDateString()}
          </p>
        </div>
      </div>

      {user.role === "admin" && (
        <div className="space-y-6">
          <div className="rounded-lg border bg-card shadow-card p-4">
            <h2 className="text-lg font-semibold text-foreground mb-2">Users Created Under This Admin ({adminCreatedUsers.length})</h2>
            {adminCreatedUsers.length === 0 ? (
              <p className="text-sm text-muted-foreground">No users created by this admin.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {adminCreatedUsers.map((u) => {
                  const count = devices.filter((d) => d.user_id === u.id).length;
                  return (
                    <div key={u.id} className="border rounded-md p-3 cursor-pointer hover:bg-muted/30" onClick={() => navigate(`${routePrefix}/users/${u.id}`)}>
                      <div className="font-medium">{u.name}</div>
                      <div className="text-sm text-muted-foreground">{u.email}</div>
                      <div className="text-xs mt-1 text-muted-foreground">Devices: {count}</div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div>
            <h2 className="text-lg font-semibold text-foreground mb-4">Managed Devices ({adminManagedDevices.length})</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {adminManagedDevices.length === 0 ? (
                <p className="text-muted-foreground col-span-full text-center py-8">No devices assigned under this admin</p>
              ) : (
                adminManagedDevices.map((device) => (
                  <div
                    key={device.id}
                    className="rounded-lg border bg-card shadow-card p-5 cursor-pointer hover:shadow-elevated transition-shadow"
                    onClick={() => navigate(`${routePrefix}/devices/${device.id}`)}
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-2">
                        <Cpu className="h-5 w-5 text-primary" />
                        <span className="font-mono text-sm font-medium text-foreground">{device.device_code}</span>
                      </div>
                      <Badge variant="outline" className={statusColors[String(device.status).toLowerCase()]}>
                        {device.status.toLowerCase()}
                      </Badge>
                    </div>
                    <p className="text-sm font-medium text-foreground">{device.name}</p>
                    <div className="flex items-center gap-1 text-xs text-muted-foreground mt-1">
                      <MapPin className="h-3 w-3" /> {device.location}
                    </div>
                    <div className="flex items-center gap-1 text-xs text-muted-foreground mt-1">
                      <Clock className="h-3 w-3" /> {new Date(device.last_active).toLocaleDateString()}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {user.role === "user" && (
        <div className="space-y-6">
          <div className="rounded-lg border bg-card shadow-card p-4">
            <h2 className="text-lg font-semibold text-foreground mb-2">Created By</h2>
            {creatorAdmin ? (
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <UserRound className="h-4 w-4 text-primary" />
                  <div>
                    <div className="font-medium">{creatorAdmin.name}</div>
                    <div className="text-sm text-muted-foreground">{creatorAdmin.email}</div>
                  </div>
                </div>
                <Button variant="outline" size="sm" onClick={() => navigate(`${routePrefix}/users/${creatorAdmin.id}`)}>
                  View Admin
                </Button>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">Creator admin not available.</p>
            )}
          </div>

          <div>
            <h2 className="text-lg font-semibold text-foreground mb-4">Devices ({directUserDevices.length})</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {directUserDevices.length === 0 ? (
                <p className="text-muted-foreground col-span-full text-center py-8">No devices assigned</p>
              ) : (
                directUserDevices.map((device) => (
                  <div
                    key={device.id}
                    className="rounded-lg border bg-card shadow-card p-5 cursor-pointer hover:shadow-elevated transition-shadow"
                    onClick={() => navigate(`${routePrefix}/devices/${device.id}`)}
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-center gap-2">
                        <Cpu className="h-5 w-5 text-primary" />
                        <span className="font-mono text-sm font-medium text-foreground">{device.device_code}</span>
                      </div>
                      <Badge variant="outline" className={statusColors[String(device.status).toLowerCase()]}>
                        {device.status.toLowerCase()}
                      </Badge>
                    </div>
                    <p className="text-sm font-medium text-foreground">{device.name}</p>
                    <div className="flex items-center gap-1 text-xs text-muted-foreground mt-1">
                      <MapPin className="h-3 w-3" /> {device.location}
                    </div>
                    <div className="flex items-center gap-1 text-xs text-muted-foreground mt-1">
                      <Clock className="h-3 w-3" /> {new Date(device.last_active).toLocaleDateString()}
                    </div>
                    <div className="flex items-center gap-1 text-xs mt-2">
                      <Activity className="h-3 w-3 text-success" />
                      <span className="text-success">Active</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
