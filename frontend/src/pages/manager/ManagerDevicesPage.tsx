import { useNavigate } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { StatCard } from "@/components/StatCard";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api } from "@/services/api";
import { Activity, Cpu, Eye, MapPin, ShieldAlert, WifiOff } from "lucide-react";

interface Device {
  id: number;
  device_code: string;
  name: string;
  location: string;
  status: "online" | "offline" | "warning";
  last_active: string | null;
  user_id: number;
}

interface User {
  id: number;
  name: string;
}

interface SensorReading {
  created_at?: string;
  temperature?: number | null;
  ph?: number | null;
  dissolved_oxygen?: number | null;
  turbidity?: number | null;
  water_level?: number | null;
  ammonia?: number | null;
  salinity?: number | null;
  nitrate?: number | null;
  orp?: number | null;
}

const statusColors: Record<string, string> = {
  online: "border-success text-success",
  offline: "border-destructive text-destructive",
  warning: "border-warning text-warning",
};

const sensorEntries = (reading: SensorReading | null) => [
  ["Temperature", reading?.temperature, "C"],
  ["pH", reading?.ph, ""],
  ["Dissolved Oxygen", reading?.dissolved_oxygen, "mg/L"],
  ["Turbidity", reading?.turbidity, "NTU"],
  ["Water Level", reading?.water_level, "%"],
  ["Ammonia", reading?.ammonia, "mg/L"],
  ["Salinity", reading?.salinity, "ppt"],
  ["Nitrate", reading?.nitrate, "mg/L"],
  ["ORP", reading?.orp, "mV"],
];

export default function ManagerDevicesPage() {
  const navigate = useNavigate();
  const [devices, setDevices] = useState<Device[]>([]);
  const [owners, setOwners] = useState<Record<number, string>>({});
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [selectedDevice, setSelectedDevice] = useState<Device | null>(null);
  const [latestReading, setLatestReading] = useState<SensorReading | null>(null);
  const [detailsOpen, setDetailsOpen] = useState(false);

  useEffect(() => {
    const fetchDevices = async () => {
      try {
        const [deviceData, usersData] = await Promise.all([
          api.getAdminDevices(),
          api.getUsers(),
        ]);
        setDevices(deviceData as Device[]);
        setOwners(
          (usersData as User[]).reduce<Record<number, string>>((acc, user) => {
            acc[user.id] = user.name;
            return acc;
          }, {})
        );
      } catch (error) {
        console.error("Failed to fetch devices:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchDevices();
  }, []);

  const filteredDevices = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return devices;
    return devices.filter((device) =>
      device.name.toLowerCase().includes(normalized) ||
      device.device_code.toLowerCase().includes(normalized) ||
      device.location.toLowerCase().includes(normalized) ||
      (owners[device.user_id] || "").toLowerCase().includes(normalized)
    );
  }, [devices, owners, query]);

  const deviceSummary = useMemo(
    () => ({
      total: devices.length,
      online: devices.filter((device) => String(device.status).toLowerCase() === "online").length,
      offline: devices.filter((device) => String(device.status).toLowerCase() === "offline").length,
      warning: devices.filter((device) => String(device.status).toLowerCase() === "warning").length,
    }),
    [devices]
  );

  const inspectDevice = async (device: Device) => {
    try {
      const response = await api.getDeviceLatestReading(device.id);
      setSelectedDevice(device);
      setLatestReading(response.data && !("message" in response.data) ? (response.data as SensorReading) : null);
      setDetailsOpen(true);
    } catch (error) {
      console.error("Failed to fetch latest reading:", error);
      setSelectedDevice(device);
      setLatestReading(null);
      setDetailsOpen(true);
    }
  };

  if (loading) {
    return <div className="py-12 text-center">Loading devices...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Devices</h1>
          <p className="text-sm text-muted-foreground">Review status, ownership, latest readings, and drill into full analytics.</p>
        </div>
        <Input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search by code, name, location, or owner"
          className="sm:max-w-sm"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Total Devices" value={deviceSummary.total} icon={Cpu} variant="default" />
        <StatCard title="Online" value={deviceSummary.online} icon={Activity} variant="accent" />
        <StatCard title="Offline" value={deviceSummary.offline} icon={WifiOff} variant={deviceSummary.offline > 0 ? "destructive" : "default"} />
        <StatCard title="Warnings" value={deviceSummary.warning} icon={ShieldAlert} variant={deviceSummary.warning > 0 ? "warning" : "default"} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Device Fleet</CardTitle>
          <CardDescription>Read-only device details for the entire system.</CardDescription>
        </CardHeader>
        <CardContent className="overflow-hidden rounded-lg border px-0 py-0">
          <Table>
            <TableHeader>
              <TableRow className="bg-muted/50">
                <TableHead>Device Code</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Owner</TableHead>
                <TableHead>Location</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Last Active</TableHead>
                <TableHead className="text-right">Inspect</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredDevices.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="py-12 text-center text-muted-foreground">
                    No devices found
                  </TableCell>
                </TableRow>
              ) : (
                filteredDevices.map((device) => (
                  <TableRow key={device.id} className="hover:bg-muted/30">
                    <TableCell className="font-mono text-sm">{device.device_code}</TableCell>
                    <TableCell className="font-medium">{device.name}</TableCell>
                    <TableCell>{owners[device.user_id] || `User #${device.user_id}`}</TableCell>
                    <TableCell className="text-muted-foreground">{device.location}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className={statusColors[String(device.status).toLowerCase()]}>
                        {String(device.status).toLowerCase()}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {device.last_active ? new Date(device.last_active).toLocaleString() : "N/A"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-2">
                        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => inspectDevice(device)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => navigate(`/manager/devices/${device.id}`)}>
                          Open
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <Dialog open={detailsOpen} onOpenChange={setDetailsOpen}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>{selectedDevice?.name || "Device details"}</DialogTitle>
            <DialogDescription>
              {selectedDevice ? `${selectedDevice.device_code} • ${owners[selectedDevice.user_id] || `User #${selectedDevice.user_id}`}` : "Inspecting device"}
            </DialogDescription>
          </DialogHeader>

          {selectedDevice && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <div className="rounded-lg border p-4">
                  <div className="text-sm text-muted-foreground">Location</div>
                  <div className="mt-1 flex items-center gap-2 font-medium">
                    <MapPin className="h-4 w-4 text-primary" />
                    {selectedDevice.location}
                  </div>
                </div>
                <div className="rounded-lg border p-4">
                  <div className="text-sm text-muted-foreground">Status</div>
                  <div className="mt-1">
                    <Badge variant="outline" className={statusColors[String(selectedDevice.status).toLowerCase()]}>
                      {selectedDevice.status}
                    </Badge>
                  </div>
                </div>
                <div className="rounded-lg border p-4">
                  <div className="text-sm text-muted-foreground">Last Active</div>
                  <div className="mt-1 font-medium">
                    {selectedDevice.last_active ? new Date(selectedDevice.last_active).toLocaleString() : "N/A"}
                  </div>
                </div>
              </div>

              <div className="rounded-lg border p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <div className="font-medium">Latest Sensor Snapshot</div>
                    <div className="text-sm text-muted-foreground">
                      {latestReading?.created_at ? new Date(latestReading.created_at).toLocaleString() : "No latest reading available"}
                    </div>
                  </div>
                  <Button variant="outline" onClick={() => navigate(`/manager/devices/${selectedDevice.id}`)}>
                    Open full analytics
                  </Button>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {sensorEntries(latestReading).map(([label, value, unit]) => (
                    <div key={label} className="rounded-md border p-3">
                      <div className="text-sm text-muted-foreground">{label}</div>
                      <div className="mt-1 text-lg font-semibold">
                        {value == null ? "N/A" : `${value} ${unit}`.trim()}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
