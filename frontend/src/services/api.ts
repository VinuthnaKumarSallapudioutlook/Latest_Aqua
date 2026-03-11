import axios, { AxiosInstance, AxiosError } from 'axios';

interface ApiResponse<T> {
  data: T;
  status: number;
}

class ApiService {
  private api: AxiosInstance;
  private baseURL: string;

  constructor() {
    const envBaseUrl = import.meta.env.VITE_API_URL;
    const protocol = window.location.protocol;
    const hostname = window.location.hostname;
    const inferredBaseUrl = `${protocol}//${hostname}:8000/api/v1`;
    this.baseURL = envBaseUrl || inferredBaseUrl;
    
    this.api = axios.create({
      baseURL: this.baseURL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor
    this.api.interceptors.request.use((config) => {
      const token = localStorage.getItem('aqua_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Response interceptor
    this.api.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        if (error.response?.status === 401) {
          localStorage.removeItem('aqua_token');
          localStorage.removeItem('aqua_user');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // ===== AUTHENTICATION =====
  async login(email: string, password: string) {
    return this.api.post('/auth/login', { email, password });
  }

  async refreshToken(refresh_token: string) {
    return this.api.post('/auth/refresh-token', { refresh_token });
  }

  async logout(user_id: number) {
    return this.api.post(`/auth/logout?user_id=${user_id}`);
  }

  // ===== USERS =====
  async getUser(userId: number) {
    return this.api.get(`/users/${userId}`);
  }

  async getCurrentUser() {
    return this.api.get('/users/profile/me');
  }

  async listUsers(skip: number = 0, limit: number = 10) {
    return this.api.get('/users/', { params: { skip, limit } });
  }

  async getUsers(skip: number = 0, limit: number = 100) {
    const response = await this.listUsers(skip, limit);
    return this.extractItems(response.data);
  }

  async searchUsers(query: string) {
    return this.api.get(`/users/search?q=${query}`);
  }

  async updateUser(userId: number, data: any) {
    return this.api.patch(`/users/${userId}`, data);
  }

  async createUser(data: any) {
    return this.api.post('/users/', data);
  }

  async deleteUser(userId: number) {
    return this.api.delete(`/users/${userId}`);
  }

  async createAdminByManager(data: any) {
    return this.api.post('/users/manager/create-admin', data);
  }

  async activateUser(userId: number) {
    return this.api.post(`/users/${userId}/activate`);
  }

  async deactivateUser(userId: number) {
    return this.api.post(`/users/${userId}/deactivate`);
  }

  async suspendUser(userId: number) {
    return this.api.post(`/users/${userId}/suspend`);
  }

  async changePassword(userId: number, oldPassword: string, newPassword: string) {
    return this.api.post(`/users/${userId}/change-password`, { old_password: oldPassword, new_password: newPassword });
  }

  async resetUserPassword(userId: number, newPassword: string) {
    return this.api.post(`/users/${userId}/reset-password`, { new_password: newPassword });
  }

  // ===== DEVICES =====
  async listDevices(skip: number = 0, limit: number = 10) {
    return this.api.get('/devices/', { params: { skip, limit } });
  }

  async getDevices(skip: number = 0, limit: number = 100) {
    const response = await this.listDevices(skip, limit);
    return this.extractItems(response.data);
  }

  async listAdminDevices(skip: number = 0, limit: number = 10) {
    return this.api.get('/devices/admin/all', { params: { skip, limit } });
  }

  async getAdminDevices(skip: number = 0, limit: number = 100) {
    const response = await this.listAdminDevices(skip, limit);
    return this.extractItems(response.data);
  }

  async getDevice(deviceId: number) {
    return this.api.get(`/devices/${deviceId}`);
  }

  async createDevice(data: any) {
    return this.api.post('/devices/', data);
  }

  async createAdminDevice(userId: number, data: any) {
    return this.api.post('/devices/admin/create', data, { params: { user_id: userId } });
  }

  async updateDevice(deviceId: number, data: any) {
    return this.api.patch(`/devices/${deviceId}`, data);
  }

  async deleteDevice(deviceId: number) {
    return this.api.delete(`/devices/${deviceId}`);
  }

  async getDeviceLatestReading(deviceId: number) {
    return this.api.get(`/devices/${deviceId}/latest-reading`);
  }

  async activateDevice(deviceId: number) {
    return this.api.post(`/devices/${deviceId}/activate`);
  }

  async deactivateDevice(deviceId: number) {
    return this.api.post(`/devices/${deviceId}/deactivate`);
  }

  async updateDeviceStatus(deviceId: number, status: string) {
    return this.api.post(`/devices/${deviceId}/status/${status}`);
  }

  // ===== SENSORS =====
  async listDeviceReadings(deviceId: number, skip: number = 0, limit: number = 100) {
    return this.api.get(`/sensors/device/${deviceId}/readings`, { params: { skip, limit } });
  }

  async getDeviceReadings(deviceId: number, skip: number = 0, limit: number = 100) {
    const response = await this.listDeviceReadings(deviceId, skip, limit);
    return this.extractItems(response.data);
  }

  async getLatestReading(deviceId: number) {
    return this.api.get(`/sensors/device/${deviceId}/latest`);
  }

  async getReadingsLastHours(deviceId: number, hours: number) {
    const response = await this.api.get(`/sensors/device/${deviceId}/last-hours/${hours}`);
    return Array.isArray(response.data) ? response.data : [];
  }

  async getReadingsLastDays(deviceId: number, days: number) {
    const response = await this.api.get(`/sensors/device/${deviceId}/last-days/${days}`);
    return Array.isArray(response.data) ? response.data : [];
  }

  async getSensorStats(deviceId: number, sensorName: string, days: number = 7) {
    return this.api.get(`/sensors/device/${deviceId}/stats/${sensorName}`, { params: { days } });
  }

  async getAllSensorStats(deviceId: number, days: number = 7) {
    return this.api.get(`/sensors/device/${deviceId}/all-stats`, { params: { days } });
  }

  async getAquacultureProfiles() {
    return this.api.get("/sensors/aquaculture-profiles");
  }

  async getAquacultureProfile(aquacultureType: string, species: string) {
    return this.api.get(`/sensors/aquaculture-profiles/${encodeURIComponent(aquacultureType)}/${encodeURIComponent(species)}`);
  }

  // ===== ALERTS =====
  async listAlerts(skip: number = 0, limit: number = 10) {
    return this.api.get('/alerts/admin/all', { params: { skip, limit } });
  }

  async getAlerts(skip: number = 0, limit: number = 100) {
    const response = await this.listAlerts(skip, limit);
    return this.extractItems(response.data);
  }

  async getAlert(alertId: number) {
    return this.api.get(`/alerts/${alertId}`);
  }

  async getDeviceAlerts(deviceId: number, skip: number = 0, limit: number = 10) {
    return this.api.get(`/alerts/device/${deviceId}/alerts`, { params: { skip, limit } });
  }

  async getAlertsForDevices(deviceIds: number[], perDeviceLimit: number = 20) {
    if (deviceIds.length === 0) {
      return [];
    }

    const settled = await Promise.allSettled(
      deviceIds.map((deviceId) =>
        this.getDeviceAlerts(deviceId, 0, perDeviceLimit)
      )
    );

    const alerts = settled.flatMap((result) => {
      if (result.status !== "fulfilled") {
        return [];
      }
      return this.extractItems(result.value.data);
    });

    return alerts.sort((a: any, b: any) => {
      const aTime = new Date(a?.created_at ?? 0).getTime();
      const bTime = new Date(b?.created_at ?? 0).getTime();
      return bTime - aTime;
    });
  }

  async acknowledgeAlert(alertId: number) {
    return this.api.post(`/alerts/${alertId}/acknowledge`);
  }

  async resolveAlert(alertId: number) {
    return this.api.post(`/alerts/${alertId}/resolve`);
  }

  async deleteAlert(alertId: number) {
    return this.api.delete(`/alerts/${alertId}`);
  }

  async getUnacknowledgedAlerts(skip: number = 0, limit: number = 10) {
    return this.api.get('/alerts/admin/unacknowledged', { params: { skip, limit } });
  }

  async getCriticalAlerts(skip: number = 0, limit: number = 10) {
    return this.api.get('/alerts/admin/critical', { params: { skip, limit } });
  }

  async getWarningAlerts(skip: number = 0, limit: number = 10) {
    return this.api.get('/alerts/admin/warning', { params: { skip, limit } });
  }

  // ===== LOGS =====
  async listActivityLogs(skip: number = 0, limit: number = 100) {
    return this.api.get('/logs/activity', { params: { skip, limit } });
  }

  async getActivityLogs(skip: number = 0, limit: number = 100) {
    const response = await this.listActivityLogs(skip, limit);
    return this.extractItems(response.data);
  }

  async getUserActivityLogs(userId: number, skip: number = 0, limit: number = 50) {
    return this.api.get(`/logs/activity/user/${userId}`, { params: { skip, limit } });
  }

  async listAuditLogs(skip: number = 0, limit: number = 100) {
    return this.api.get('/logs/audit', { params: { skip, limit } });
  }

  async listErrorLogs(skip: number = 0, limit: number = 50) {
    return this.api.get('/logs/activity/errors', { params: { skip, limit } });
  }

  // ===== ANALYTICS =====
  async getDashboardStats() {
    return this.api.get('/analytics/dashboard');
  }

  async getSystemHealth() {
    return this.api.get('/analytics/system-health');
  }

  async getAlertsTrend(days: number = 7) {
    return this.api.get('/analytics/alerts-trend', { params: { days } });
  }

  async getDeviceAnalytics(deviceId: number) {
    return this.api.get(`/analytics/device/${deviceId}`);
  }

  async getUserAnalytics(userId: number) {
    return this.api.get(`/analytics/user/${userId}`);
  }

  async getAnalyticsOverview() {
    return this.api.get('/analytics/overview');
  }

  // ===== ADMIN =====
  async getAdminOverview() {
    return this.api.get('/admin/overview');
  }

  async getSystemOverview() {
    return this.api.get('/admin/overview');
  }

  async getDatabaseStats() {
    return this.api.get('/admin/database-stats');
  }

  async getUserManagementStats() {
    return this.api.get('/admin/user-management-stats');
  }

  // ===== SETTINGS =====
  async getNotificationPreferences() {
    return this.api.get('/settings/notifications/preferences');
  }

  async updateNotificationPreferences(data: any) {
    return this.api.patch('/settings/notifications/preferences', data);
  }

  async getSystemInfo() {
    return this.api.get('/settings/system/info');
  }

  // ===== MISC =====
  async healthCheck() {
    return this.api.get('/health');
  }

  private extractItems<T>(payload: unknown): T[] {
    if (Array.isArray(payload)) {
      return payload as T[];
    }
    if (
      payload &&
      typeof payload === 'object' &&
      'items' in payload &&
      Array.isArray((payload as { items: unknown }).items)
    ) {
      return (payload as { items: T[] }).items;
    }
    return [];
  }
}

const apiService = new ApiService();

export const api = apiService;
export default apiService;
