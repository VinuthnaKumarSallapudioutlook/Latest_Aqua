import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";

export default function AdminSettingsPage() {
  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Settings</h1>
        <p className="text-muted-foreground text-sm">System configuration</p>
      </div>

      <div className="rounded-lg border bg-card shadow-card p-6 space-y-6">
        <h2 className="font-semibold text-foreground">General</h2>
        <div className="space-y-4">
          <div className="space-y-2">
            <Label>System Name</Label>
            <Input defaultValue="AquaSense Platform" />
          </div>
          <div className="space-y-2">
            <Label>Data Collection Interval (minutes)</Label>
            <Input type="number" defaultValue={5} />
          </div>
        </div>
      </div>

      <div className="rounded-lg border bg-card shadow-card p-6 space-y-6">
        <h2 className="font-semibold text-foreground">Notifications</h2>
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-foreground">Email Alerts</p>
              <p className="text-xs text-muted-foreground">Send email on critical alerts</p>
            </div>
            <Switch defaultChecked />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-foreground">SMS Alerts</p>
              <p className="text-xs text-muted-foreground">Send SMS for device offline</p>
            </div>
            <Switch />
          </div>
        </div>
      </div>

      <div className="rounded-lg border bg-card shadow-card p-6 space-y-6">
        <h2 className="font-semibold text-foreground">Alert Thresholds</h2>
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2"><Label>Max Temperature (°C)</Label><Input type="number" defaultValue={29} /></div>
          <div className="space-y-2"><Label>Min pH</Label><Input type="number" defaultValue={6.8} step={0.1} /></div>
          <div className="space-y-2"><Label>Min DO (mg/L)</Label><Input type="number" defaultValue={5} step={0.1} /></div>
          <div className="space-y-2"><Label>Max Ammonia (mg/L)</Label><Input type="number" defaultValue={0.05} step={0.01} /></div>
        </div>
      </div>

      <Button className="gradient-ocean text-primary-foreground border-0">Save Settings</Button>
    </div>
  );
}
