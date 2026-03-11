import { useEffect, useMemo, useState } from "react";
import { SensorChart, SensorChartPoint } from "@/components/SensorChart";
import { api } from "@/services/api";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

interface Device {
  id: number;
  name: string;
  device_code: string;
}

interface SensorReading {
  created_at: string;
  temperature: number | null;
  ph: number | null;
  dissolved_oxygen: number | null;
  turbidity: number | null;
  water_level: number | null;
  ammonia: number | null;
}

export default function AdminAnalyticsPage() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string>("");
  const [chartData, setChartData] = useState<SensorChartPoint[]>([]);

  useEffect(() => {
    const load = async () => {
      try {
        const adminDevices = await api.getAdminDevices();
        setDevices(adminDevices);
        if (adminDevices.length > 0) {
          const id = String(adminDevices[0].id);
          setSelectedDeviceId(id);
        }
      } catch (error) {
        console.error("Failed to load admin devices:", error);
      }
    };
    load();
  }, []);

  useEffect(() => {
    const loadReadings = async () => {
      if (!selectedDeviceId) {
        setChartData([]);
        return;
      }
      try {
        const readings = (await api.getReadingsLastDays(Number(selectedDeviceId), 30)) as SensorReading[];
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
            };
          })
          .sort((a, b) => a.timestamp - b.timestamp);
        setChartData(mapped);
      } catch (error) {
        console.error("Failed to load sensor readings:", error);
      }
    };
    loadReadings();
  }, [selectedDeviceId]);

  const selectedDeviceLabel = useMemo(() => {
    const d = devices.find((x) => String(x.id) === selectedDeviceId);
    return d ? `${d.name} (${d.device_code})` : "";
  }, [devices, selectedDeviceId]);

  const sensors = [
    { key: "temperature", title: "Temperature", color: "hsl(var(--chart-1))", unit: "C" },
    { key: "ph", title: "pH Level", color: "hsl(var(--chart-2))", unit: "" },
    { key: "dissolvedOxygen", title: "Dissolved Oxygen", color: "hsl(var(--chart-3))", unit: "mg/L" },
    { key: "turbidity", title: "Turbidity", color: "hsl(var(--chart-4))", unit: "NTU" },
    { key: "waterLevel", title: "Water Level", color: "hsl(var(--chart-5))", unit: "%" },
    { key: "ammonia", title: "Ammonia", color: "#f59e0b", unit: "mg/L" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Analytics</h1>
          <p className="text-muted-foreground text-sm">Device analytics from database readings only</p>
        </div>
        <div className="w-full md:w-[360px]">
          <Select value={selectedDeviceId} onValueChange={setSelectedDeviceId}>
            <SelectTrigger>
              <SelectValue placeholder="Select device">{selectedDeviceLabel}</SelectValue>
            </SelectTrigger>
            <SelectContent>
              {devices.map((d) => (
                <SelectItem key={d.id} value={String(d.id)}>{`${d.name} (${d.device_code})`}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {sensors.map((s) => (
          <SensorChart key={s.key} title={s.title} dataKey={s.key} color={s.color} unit={s.unit} data={chartData} />
        ))}
      </div>
    </div>
  );
}
