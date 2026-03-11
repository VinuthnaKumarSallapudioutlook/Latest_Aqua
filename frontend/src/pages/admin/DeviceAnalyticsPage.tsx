import { useParams, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { SensorChart, SensorChartPoint } from "@/components/SensorChart";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ArrowLeft, MapPin, Clock } from "lucide-react";
import { api } from "@/services/api";

interface Device {
  id: number;
  name: string;
  device_code: string;
  location: string;
  status: "online" | "offline" | "warning";
  last_active: string;
}

interface SensorReading {
  created_at: string;
  temperature: number | null;
  ph: number | null;
  dissolved_oxygen: number | null;
  turbidity: number | null;
  water_level: number | null;
  ammonia: number | null;
  salinity: number | null;
  nitrate: number | null;
  orp: number | null;
}

const sensorConfigs = [
  { key: "temperature", title: "Temperature", color: "hsl(var(--chart-1))", unit: "C" },
  { key: "ph", title: "pH Level", color: "hsl(var(--chart-2))", unit: "" },
  { key: "dissolvedOxygen", title: "Dissolved Oxygen", color: "hsl(var(--chart-3))", unit: "mg/L" },
  { key: "turbidity", title: "Turbidity", color: "hsl(var(--chart-4))", unit: "NTU" },
  { key: "waterLevel", title: "Water Level", color: "hsl(var(--chart-5))", unit: "%" },
  { key: "ammonia", title: "Ammonia", color: "#f59e0b", unit: "mg/L" },
  { key: "salinity", title: "Salinity", color: "#06b6d4", unit: "ppt" },
  { key: "nitrate", title: "Nitrate", color: "#8b5cf6", unit: "mg/L" },
  { key: "orp", title: "ORP", color: "#ec4899", unit: "mV" },
];

const statusColors: Record<string, string> = {
  online: "border-success text-success",
  offline: "border-destructive text-destructive",
  warning: "border-warning text-warning",
};

export default function DeviceAnalyticsPage() {
  const { deviceId } = useParams();
  const navigate = useNavigate();
  const [device, setDevice] = useState<Device | null>(null);
  const [chartData, setChartData] = useState<SensorChartPoint[]>([]);
  const [latestReading, setLatestReading] = useState<SensorReading | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDevice = async () => {
      try {
        const id = parseInt(deviceId || "0");
        if (!id) {
          setDevice(null);
          setChartData([]);
          return;
        }

        const deviceResponse = await api.getDevice(id);
        const foundDevice = deviceResponse.data as Device;
        setDevice(foundDevice);

        if (foundDevice?.id) {
          const [readings, latestReadingResponse] = await Promise.all([
            api.getReadingsLastDays(foundDevice.id, 30),
            api.getDeviceLatestReading(foundDevice.id),
          ]);
          const mapped = readings
            .map((r) => {
              const t = new Date(r.created_at);
              return {
                time: t.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit" }),
                timestamp: t.getTime(),
                temperature: r.temperature,
                ph: r.ph,
                dissolvedOxygen: r.dissolved_oxygen,
                turbidity: r.turbidity,
                waterLevel: r.water_level,
                ammonia: r.ammonia,
                salinity: r.salinity,
                nitrate: r.nitrate,
                orp: r.orp,
              };
            })
            .sort((a, b) => a.timestamp - b.timestamp);
          setChartData(mapped);
          setLatestReading(latestReadingResponse.data && !("message" in latestReadingResponse.data) ? (latestReadingResponse.data as SensorReading) : null);
        } else {
          setChartData([]);
          setLatestReading(null);
        }
      } catch (error) {
        console.error("Failed to fetch device:", error);
        setDevice(null);
        setChartData([]);
        setLatestReading(null);
      } finally {
        setLoading(false);
      }
    };

    if (deviceId) {
      fetchDevice();
    }
  }, [deviceId]);

  if (loading) {
    return <div className="text-center py-12">Loading...</div>;
  }

  if (!device) {
    return <div className="text-center text-muted-foreground py-20">Device not found</div>;
  }

  const latestSnapshot = [
    ["Temperature", latestReading?.temperature, "C"],
    ["pH", latestReading?.ph, ""],
    ["Dissolved Oxygen", latestReading?.dissolved_oxygen, "mg/L"],
    ["Turbidity", latestReading?.turbidity, "NTU"],
    ["Water Level", latestReading?.water_level, "%"],
    ["Ammonia", latestReading?.ammonia, "mg/L"],
    ["Salinity", latestReading?.salinity, "ppt"],
    ["Nitrate", latestReading?.nitrate, "mg/L"],
    ["ORP", latestReading?.orp, "mV"],
  ];

  return (
    <div className="space-y-6">
      <Button variant="ghost" size="sm" onClick={() => navigate(-1)} className="text-muted-foreground">
        <ArrowLeft className="h-4 w-4 mr-1" /> Back
      </Button>

      <div className="rounded-lg border bg-card shadow-card p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-foreground">{device.name}</h1>
            <p className="font-mono text-sm text-muted-foreground">{device.device_code}</p>
            <div className="flex items-center gap-4 mt-2 text-sm text-muted-foreground">
              <span className="flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5" /> {device.location}
              </span>
              <span className="flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" /> {new Date(device.last_active).toLocaleDateString()}
              </span>
            </div>
          </div>
          <Badge variant="outline" className={statusColors[String(device.status).toLowerCase()]}>
            {String(device.status).toLowerCase()}
          </Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
        <Card className="xl:col-span-3">
          <CardHeader>
            <CardTitle className="text-lg">Latest Device Snapshot</CardTitle>
            <CardDescription>
              {latestReading?.created_at ? `Latest reading captured on ${new Date(latestReading.created_at).toLocaleString()}` : "No latest reading available for this device."}
            </CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {latestSnapshot.map(([label, value, unit]) => (
              <div key={String(label)} className="rounded-lg border p-4">
                <div className="text-sm text-muted-foreground">{label}</div>
                <div className="mt-1 text-lg font-semibold">{value == null ? "N/A" : `${value} ${unit}`.trim()}</div>
              </div>
            ))}
          </CardContent>
        </Card>
        {sensorConfigs.map((sensor) => (
          <SensorChart key={sensor.key} title={sensor.title} dataKey={sensor.key} color={sensor.color} unit={sensor.unit} data={chartData} />
        ))}
      </div>
    </div>
  );
}
