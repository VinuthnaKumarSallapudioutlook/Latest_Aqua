import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { StatCard } from "@/components/StatCard";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { api } from "@/services/api";
import { useToast } from "@/hooks/use-toast";
import { Activity, AlertTriangle, ArrowRight, ClipboardList, Cpu, Eye, EyeOff, Plus, ShieldCheck, Users } from "lucide-react";
import { getApiErrorMessage } from "@/lib/getApiErrorMessage";

interface UserItem {
  id: number;
  name: string;
  email: string;
  role: "admin" | "manager" | "user";
}

interface DeviceItem {
  id: number;
  device_code: string;
  name: string;
  status: "online" | "offline" | "warning";
  location: string;
}

interface AlertItem {
  id: number;
  severity: "critical" | "warning" | "info";
  is_acknowledged: boolean;
  message: string;
  created_at: string;
}

export default function ManagerDashboard() {
  const navigate = useNavigate();
  const { toast } = useToast();
  const [usersList, setUsersList] = useState<UserItem[]>([]);
  const [devicesList, setDevicesList] = useState<DeviceItem[]>([]);
  const [alertsList, setAlertsList] = useState<AlertItem[]>([]);
  const [stats, setStats] = useState({
    totalAdmins: 0,
    totalUsers: 0,
    totalDevices: 0,
    onlineDevices: 0,
    unresolvedAlerts: 0,
  });
  const [isAddAdminOpen, setIsAddAdminOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [showAdminPassword, setShowAdminPassword] = useState(false);
  const [showAdminConfirmPassword, setShowAdminConfirmPassword] = useState(false);
  const [adminConfirmPassword, setAdminConfirmPassword] = useState("");
  const [adminForm, setAdminForm] = useState({
    name: "",
    email: "",
    password: "",
    phone: "",
    location: "",
    farm_name: "",
    acres: "",
    company: "",
  });

  const admins = useMemo(() => usersList.filter((user) => String(user.role).toLowerCase() === "admin"), [usersList]);
  const standardUsers = useMemo(() => usersList.filter((user) => String(user.role).toLowerCase() === "user"), [usersList]);
  const recentAlerts = useMemo(
    () => alertsList.slice().sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()).slice(0, 5),
    [alertsList]
  );
  const spotlightDevices = useMemo(
    () => devicesList.filter((device) => String(device.status).toLowerCase() !== "online").slice(0, 5),
    [devicesList]
  );

  const loadDashboard = async () => {
    try {
      const [usersData, devicesData, alertsData] = await Promise.all([
        api.getUsers(),
        api.getAdminDevices(),
        api.getAlerts(),
      ]);

      const filteredUsers = (usersData as UserItem[]).filter((user) => String(user.role).toLowerCase() !== "manager");
      const parsedDevices = devicesData as DeviceItem[];
      const parsedAlerts = alertsData as AlertItem[];

      setUsersList(filteredUsers);
      setDevicesList(parsedDevices);
      setAlertsList(parsedAlerts);
      setStats({
        totalAdmins: filteredUsers.filter((user) => String(user.role).toLowerCase() === "admin").length,
        totalUsers: filteredUsers.filter((user) => String(user.role).toLowerCase() === "user").length,
        totalDevices: parsedDevices.length,
        onlineDevices: parsedDevices.filter((device) => String(device.status).toLowerCase() === "online").length,
        unresolvedAlerts: parsedAlerts.filter((alert) => !alert.is_acknowledged).length,
      });
    } catch (error) {
      console.error("Failed to load manager dashboard:", error);
      toast({
        variant: "destructive",
        title: "Load failed",
        description: "Could not load dashboard data.",
      });
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const resetAdminCreationForm = () => {
    setAdminForm({
      name: "",
      email: "",
      password: "",
      phone: "",
      location: "",
      farm_name: "",
      acres: "",
      company: "",
    });
    setAdminConfirmPassword("");
    setShowAdminPassword(false);
    setShowAdminConfirmPassword(false);
  };

  const handleCreateAdmin = async () => {
    const emailValue = adminForm.email.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailValue)) {
      toast({
        variant: "destructive",
        title: "Invalid email",
        description: "Enter a valid email address.",
      });
      return;
    }

    if (!adminForm.password || adminForm.password !== adminConfirmPassword) {
      toast({
        variant: "destructive",
        title: "Password mismatch",
        description: "Password and confirm password must match.",
      });
      return;
    }

    if (!/^\d{10}$/.test(adminForm.phone)) {
      toast({
        variant: "destructive",
        title: "Invalid phone number",
        description: "Phone number must be exactly 10 digits.",
      });
      return;
    }

    const acresValue = Number(adminForm.acres);
    if (Number.isNaN(acresValue) || acresValue < 0) {
      toast({
        variant: "destructive",
        title: "Invalid acres",
        description: "Acres must be a non-negative number.",
      });
      return;
    }

    try {
      setSaving(true);
      await api.createAdminByManager({
        name: adminForm.name,
        email: emailValue,
        password: adminForm.password,
        role: "admin",
        phone: adminForm.phone,
        location: adminForm.location,
        farm_name: adminForm.farm_name,
        acres: acresValue,
        company: adminForm.company || null,
      });
      setIsAddAdminOpen(false);
      resetAdminCreationForm();
      await loadDashboard();
      toast({
        title: "Admin created",
        description: "The admin account has been created successfully.",
      });
    } catch (error: unknown) {
      const message = getApiErrorMessage(error) || "Unable to create admin";
      toast({
        variant: "destructive",
        title: "Create admin failed",
        description: String(message),
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Manager Dashboard</h1>
          <p className="text-sm text-muted-foreground">Track platform-wide users, device health, and operational follow-ups.</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => navigate("/manager/analytics")}>
            Analytics
            <ArrowRight className="ml-2 h-4 w-4" />
          </Button>
          <Button variant="outline" onClick={() => navigate("/manager/updates")}>
            Updates
            <ClipboardList className="ml-2 h-4 w-4" />
          </Button>
          <Dialog
            open={isAddAdminOpen}
            onOpenChange={(open) => {
              setIsAddAdminOpen(open);
              if (!open) resetAdminCreationForm();
            }}
          >
            <DialogTrigger asChild>
              <Button className="gradient-ocean border-0 text-primary-foreground">
                <Plus className="mr-2 h-4 w-4" />
                Add Admin
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl">
              <DialogHeader>
                <DialogTitle>Create Admin</DialogTitle>
                <DialogDescription>Managers can onboard new admin accounts directly from the dashboard.</DialogDescription>
              </DialogHeader>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                <div className="space-y-1.5">
                  <Label>Admin Name *</Label>
                  <Input value={adminForm.name} onChange={(event) => setAdminForm((previous) => ({ ...previous, name: event.target.value }))} />
                </div>
                <div className="space-y-1.5">
                  <Label>Email *</Label>
                  <Input type="email" value={adminForm.email} onChange={(event) => setAdminForm((previous) => ({ ...previous, email: event.target.value }))} />
                </div>
                <div className="space-y-1.5">
                  <Label>Password *</Label>
                  <div className="relative">
                    <Input
                      type={showAdminPassword ? "text" : "password"}
                      className="pr-10"
                      value={adminForm.password}
                      onChange={(event) => setAdminForm((previous) => ({ ...previous, password: event.target.value }))}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="absolute right-1 top-1/2 h-8 w-8 -translate-y-1/2"
                      onClick={() => setShowAdminPassword((previous) => !previous)}
                      aria-label={showAdminPassword ? "Hide password" : "Show password"}
                    >
                      {showAdminPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </Button>
                  </div>
                </div>
                <div className="space-y-1.5">
                  <Label>Confirm Password *</Label>
                  <div className="relative">
                    <Input
                      type={showAdminConfirmPassword ? "text" : "password"}
                      className="pr-10"
                      value={adminConfirmPassword}
                      onChange={(event) => setAdminConfirmPassword(event.target.value)}
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="absolute right-1 top-1/2 h-8 w-8 -translate-y-1/2"
                      onClick={() => setShowAdminConfirmPassword((previous) => !previous)}
                      aria-label={showAdminConfirmPassword ? "Hide confirm password" : "Show confirm password"}
                    >
                      {showAdminConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </Button>
                  </div>
                  {adminConfirmPassword && adminForm.password !== adminConfirmPassword ? (
                    <p className="text-sm text-destructive">Passwords do not match.</p>
                  ) : null}
                </div>
                <div className="space-y-1.5">
                  <Label>Phone *</Label>
                  <Input
                    inputMode="numeric"
                    pattern="[0-9]*"
                    maxLength={10}
                    value={adminForm.phone}
                    onChange={(event) =>
                      setAdminForm((previous) => ({
                        ...previous,
                        phone: event.target.value.replace(/\D/g, "").slice(0, 10),
                      }))
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label>Location *</Label>
                  <Input value={adminForm.location} onChange={(event) => setAdminForm((previous) => ({ ...previous, location: event.target.value }))} />
                </div>
                <div className="space-y-1.5">
                  <Label>Farm/Pond Name *</Label>
                  <Input value={adminForm.farm_name} onChange={(event) => setAdminForm((previous) => ({ ...previous, farm_name: event.target.value }))} />
                </div>
                <div className="space-y-1.5">
                  <Label>How Many Acres *</Label>
                  <Input type="number" min="0" step="0.01" value={adminForm.acres} onChange={(event) => setAdminForm((previous) => ({ ...previous, acres: event.target.value }))} />
                </div>
                <div className="space-y-1.5 md:col-span-2">
                  <Label>Company / Group</Label>
                  <Input value={adminForm.company} onChange={(event) => setAdminForm((previous) => ({ ...previous, company: event.target.value }))} />
                </div>
              </div>

              <DialogFooter>
                <Button variant="outline" onClick={() => setIsAddAdminOpen(false)}>Cancel</Button>
                <Button
                  onClick={handleCreateAdmin}
                  disabled={
                    saving ||
                    !adminForm.name ||
                    !adminForm.email ||
                    !adminForm.password ||
                    !adminConfirmPassword ||
                    adminForm.password !== adminConfirmPassword ||
                    !adminForm.phone ||
                    adminForm.phone.length !== 10 ||
                    !adminForm.location ||
                    !adminForm.farm_name ||
                    adminForm.acres === ""
                  }
                >
                  {saving ? "Creating..." : "Create Admin"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard title="Admins" value={stats.totalAdmins} icon={ShieldCheck} variant="default" />
        <StatCard title="Users" value={stats.totalUsers} icon={Users} variant="primary" />
        <StatCard title="Devices" value={stats.totalDevices} icon={Cpu} variant="default" />
        <StatCard title="Online Devices" value={stats.onlineDevices} icon={Activity} variant="accent" />
        <StatCard title="Unresolved Alerts" value={stats.unresolvedAlerts} icon={AlertTriangle} variant={stats.unresolvedAlerts > 3 ? "destructive" : "warning"} />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.15fr_0.85fr]">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Quick Visibility</CardTitle>
            <CardDescription>Direct access to the main manager workflows.</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <button type="button" className="rounded-lg border p-4 text-left transition-colors hover:bg-muted/30" onClick={() => navigate("/manager/users")}>
              <div className="font-medium">User management</div>
              <div className="mt-1 text-sm text-muted-foreground">Edit profiles, change status, and reset passwords.</div>
            </button>
            <button type="button" className="rounded-lg border p-4 text-left transition-colors hover:bg-muted/30" onClick={() => navigate("/manager/devices")}>
              <div className="font-medium">Device visibility</div>
              <div className="mt-1 text-sm text-muted-foreground">Inspect ownership, health status, and recent activity.</div>
            </button>
            <button type="button" className="rounded-lg border p-4 text-left transition-colors hover:bg-muted/30" onClick={() => navigate("/manager/updates")}>
              <div className="font-medium">Operational updates</div>
              <div className="mt-1 text-sm text-muted-foreground">Review current issues and recommended improvements.</div>
            </button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Coverage Snapshot</CardTitle>
            <CardDescription>Managed accounts and devices at a glance.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-sm text-muted-foreground">Admins with accounts</span>
              <Badge variant="secondary">{admins.length}</Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-sm text-muted-foreground">Users under admins</span>
              <Badge variant="secondary">{standardUsers.length}</Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-sm text-muted-foreground">Devices needing review</span>
              <Badge variant="outline">{spotlightDevices.length}</Badge>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Latest Alerts</CardTitle>
            <CardDescription>Newest alert activity visible to the manager role.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {recentAlerts.length === 0 ? (
              <p className="text-sm text-muted-foreground">No recent alerts.</p>
            ) : (
              recentAlerts.map((alert) => (
                <div key={alert.id} className="rounded-lg border p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-medium">{alert.message}</div>
                      <div className="mt-1 text-sm text-muted-foreground">{new Date(alert.created_at).toLocaleString()}</div>
                    </div>
                    <Badge variant={alert.is_acknowledged ? "secondary" : "destructive"}>{alert.is_acknowledged ? "acknowledged" : alert.severity}</Badge>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Devices Requiring Attention</CardTitle>
            <CardDescription>Offline or warning devices that need follow-up.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {spotlightDevices.length === 0 ? (
              <p className="text-sm text-muted-foreground">All listed devices are online.</p>
            ) : (
              spotlightDevices.map((device) => (
                <button
                  key={device.id}
                  type="button"
                  className="flex w-full items-center justify-between rounded-lg border p-3 text-left transition-colors hover:bg-muted/30"
                  onClick={() => navigate(`/manager/devices/${device.id}`)}
                >
                  <div>
                    <div className="font-medium">{device.name}</div>
                    <div className="mt-1 text-sm text-muted-foreground">{device.device_code} • {device.location}</div>
                  </div>
                  <Badge variant="outline" className={String(device.status).toLowerCase() === "warning" ? "border-warning text-warning" : "border-destructive text-destructive"}>
                    {device.status}
                  </Badge>
                </button>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
