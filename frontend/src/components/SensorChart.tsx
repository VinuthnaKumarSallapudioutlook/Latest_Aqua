import { useState } from "react";
import { CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart, XAxis, YAxis } from "recharts";

export interface SensorChartPoint {
  time: string;
  timestamp: number;
  [key: string]: string | number | null;
}

interface SensorChartProps {
  title: string;
  dataKey: string;
  color: string;
  unit: string;
  data: SensorChartPoint[];
  showTimeFilter?: boolean;
}

const timeOptions = [
  { label: "24h", hours: 24 },
  { label: "7d", hours: 168 },
  { label: "30d", hours: 720 },
];

export function SensorChart({ title, dataKey, color, unit, data, showTimeFilter = true }: SensorChartProps) {
  const [selectedTime, setSelectedTime] = useState(24);
  const filteredData = data
    .filter((item) => item.timestamp >= Date.now() - selectedTime * 60 * 60 * 1000)
    .sort((a, b) => a.timestamp - b.timestamp);

  return (
    <div className="rounded-lg border bg-card p-4 shadow-card">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        {showTimeFilter && (
          <div className="flex gap-1">
            {timeOptions.map((opt) => (
              <button
                key={opt.hours}
                onClick={() => setSelectedTime(opt.hours)}
                className={`px-2.5 py-1 text-xs rounded-md transition-colors ${
                  selectedTime === opt.hours
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        )}
      </div>
      {filteredData.length === 0 ? (
        <div className="h-[200px] flex items-center justify-center text-sm text-muted-foreground">No data available</div>
      ) : (
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={filteredData}>
          <defs>
            <linearGradient id={`grad-${dataKey}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={color} stopOpacity={0.2} />
              <stop offset="95%" stopColor={color} stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis dataKey="time" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
          <YAxis tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(var(--card))",
              border: "1px solid hsl(var(--border))",
              borderRadius: "8px",
              fontSize: "12px",
            }}
            formatter={(value: number) => [`${value ?? "-"} ${unit}`, title]}
          />
          <Area type="monotone" dataKey={dataKey} stroke={color} fill={`url(#grad-${dataKey})`} strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>
      )}
    </div>
  );
}
