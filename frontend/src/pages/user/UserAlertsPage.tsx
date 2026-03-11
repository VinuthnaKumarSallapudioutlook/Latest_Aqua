import { useAuth } from "@/contexts/AuthContext";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle, AlertCircle, Clock, Send, Mail, Phone, CheckCircle, AlertCircle as AlertIcon } from "lucide-react";
import { api } from "@/services/api";

interface Device {
  id: number;
}

interface NotificationStatus {
  sms_sent: boolean;
  email_sent: boolean;
  sms_error?: string;
  email_error?: string;
  sent_at?: string;
}

interface Alert {
  id: number;
  message: string;
  severity: "CRITICAL" | "WARNING" | "INFO";
  is_acknowledged: boolean;
  device_id: number;
  sensor: string;
  value: number;
  created_at: string;
  notification_status?: NotificationStatus;
}

export default function UserAlertsPage() {
  const { user } = useAuth();
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const userDevices: Device[] = await api.getDevices();
        const userDeviceIds = userDevices.map((d) => d.id);
        const userAlerts = await api.getAlertsForDevices(userDeviceIds);
        setAlerts(userAlerts);
      } catch (error) {
        console.error("Failed to fetch alerts:", error);
      } finally {
        setLoading(false);
      }
    };

    if (user?.id) {
      fetchData();
    }
  }, [user?.id]);

  if (loading) {
    return <div className="text-center py-12">Loading alerts...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Alerts</h1>
        <p className="text-muted-foreground text-sm">Alerts from your devices</p>
      </div>

      {alerts.length === 0 ? (
        <div className="text-center py-12 text-muted-foreground">No alerts for your devices</div>
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => (
            <div
              key={alert.id}
              className={`rounded-lg border p-4 flex flex-col gap-3 ${
                alert.severity === "CRITICAL" ? "border-destructive/30 bg-destructive/5" : "border-warning/30 bg-warning/5"
              } ${alert.is_acknowledged ? "opacity-60" : ""}`}
            >
              <div className="flex items-start gap-4">
                {alert.severity === "CRITICAL" ? (
                  <AlertCircle className="h-5 w-5 text-destructive shrink-0 mt-0.5" />
                ) : (
                  <AlertTriangle className="h-5 w-5 text-warning shrink-0 mt-0.5" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-medium text-foreground">{alert.message}</span>
                    {alert.is_acknowledged && <Badge variant="secondary" className="text-xs">Acknowledged</Badge>}
                  </div>
                  <p className="text-sm text-muted-foreground mt-1">
                    Device #{alert.device_id} • {alert.sensor}: {alert.value}
                  </p>
                  <div className="flex items-center gap-1 mt-1 text-xs text-muted-foreground">
                    <Clock className="h-3 w-3" />
                    {new Date(alert.created_at).toLocaleString()}
                  </div>
                </div>
                <Badge
                  variant={alert.severity === "CRITICAL" ? "destructive" : "outline"}
                  className={alert.severity === "WARNING" ? "border-warning text-warning" : ""}
                >
                  {alert.severity}
                </Badge>
              </div>

              {/* Notification Status */}
              {alert.notification_status && (
                <div className="mt-2 pt-3 border-t border-current border-opacity-20">
                  <div className="text-xs font-semibold text-foreground mb-2 flex items-center gap-2">
                    <Send className="h-3 w-3" />
                    Notification Status
                  </div>
                  <div className="flex flex-wrap gap-3">
                    {/* SMS Status */}
                    <div className="flex items-center gap-2 text-xs">
                      <Phone className="h-4 w-4" />
                      <span className="text-muted-foreground">SMS:</span>
                      {alert.notification_status.sms_sent ? (
                        <div className="flex items-center gap-1 text-green-600">
                          <CheckCircle className="h-3 w-3" />
                          <span>Sent</span>
                        </div>
                      ) : alert.notification_status.sms_error ? (
                        <div className="flex items-center gap-1 text-red-600">
                          <AlertIcon className="h-3 w-3" />
                          <span title={alert.notification_status.sms_error}>Failed</span>
                        </div>
                      ) : (
                        <span className="text-muted-foreground">Pending</span>
                      )}
                    </div>

                    {/* Email Status */}
                    <div className="flex items-center gap-2 text-xs">
                      <Mail className="h-4 w-4" />
                      <span className="text-muted-foreground">Email:</span>
                      {alert.notification_status.email_sent ? (
                        <div className="flex items-center gap-1 text-green-600">
                          <CheckCircle className="h-3 w-3" />
                          <span>Sent</span>
                        </div>
                      ) : alert.notification_status.email_error ? (
                        <div className="flex items-center gap-1 text-red-600">
                          <AlertIcon className="h-3 w-3" />
                          <span title={alert.notification_status.email_error}>Failed</span>
                        </div>
                      ) : (
                        <span className="text-muted-foreground">Pending</span>
                      )}
                    </div>
                  </div>

                  {/* Error Messages */}
                  {(alert.notification_status.sms_error || alert.notification_status.email_error) && (
                    <div className="mt-2 text-xs text-red-600 space-y-1">
                      {alert.notification_status.sms_error && (
                        <div className="flex items-start gap-2">
                          <span className="font-semibold">SMS Error:</span>
                          <span>{alert.notification_status.sms_error}</span>
                        </div>
                      )}
                      {alert.notification_status.email_error && (
                        <div className="flex items-start gap-2">
                          <span className="font-semibold">Email Error:</span>
                          <span>{alert.notification_status.email_error}</span>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Sent At */}
                  {alert.notification_status.sent_at && (
                    <div className="mt-2 text-xs text-muted-foreground">
                      Sent at: {new Date(alert.notification_status.sent_at).toLocaleString()}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
