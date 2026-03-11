import { useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Cpu, MapPin, Clock } from "lucide-react";
import { api } from "@/services/api";

interface Device {
  id: number;
  name: string;
  device_code: string;
  location: string;
  status: "online" | "offline" | "warning";
  last_active: string;
  user_id: number;
}

const statusColors: Record<string, string> = {
  online: "border-success text-success",
  offline: "border-destructive text-destructive",
  warning: "border-warning text-warning",
};

export default function UserDevicesPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDevices = async () => {
      try {
        const data = await api.getDevices();
        // Filter devices for current user
        const userDevices = data.filter((d) => d.user_id === user?.id);
        setDevices(userDevices);
      } catch (error) {
        console.error("Failed to fetch devices:", error);
      } finally {
        setLoading(false);
      }
    };

    if (user?.id) {
      fetchDevices();
    }
  }, [user?.id]);

  if (loading) {
    return <div className="text-center py-12">Loading devices...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">My Devices</h1>
        <p className="text-muted-foreground text-sm">Your registered IoT devices</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {devices.length === 0 ? (
          <div className="col-span-full text-center py-12 text-muted-foreground">No devices found</div>
        ) : (
          devices.map((device) => (
            <div
              key={device.id}
              className="rounded-lg border bg-card shadow-card p-5 cursor-pointer hover:shadow-elevated transition-all"
              onClick={() => navigate(`/dashboard/devices/${device.id}`)}
            >
              <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-lg bg-primary/10">
                    <Cpu className="h-5 w-5 text-primary" />
                  </div>
                  <div>
                    <p className="font-medium text-foreground">{device.name}</p>
                    <p className="font-mono text-xs text-muted-foreground">{device.device_code}</p>
                  </div>
                </div>
                <Badge variant="outline" className={statusColors[String(device.status).toLowerCase()]}>
                  {String(device.status).toLowerCase()}
                </Badge>
              </div>
              <div className="space-y-1 text-sm text-muted-foreground">
                <div className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" />
                  {device.location}
                </div>
                <div className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  Last active: {new Date(device.last_active).toLocaleDateString()}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
