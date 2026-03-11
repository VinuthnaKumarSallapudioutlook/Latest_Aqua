import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { ProtectedRoute } from "@/components/ProtectedRoute";

import LoginPage from "./pages/LoginPage";
import AdminLayout from "./layouts/AdminLayout";
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import UserDetailsPage from "./pages/admin/UserDetailsPage";
import AdminDevicesPage from "./pages/admin/AdminDevicesPage";
import DeviceAnalyticsPage from "./pages/admin/DeviceAnalyticsPage";
import AdminAnalyticsPage from "./pages/admin/AdminAnalyticsPage";
import AdminAlertsPage from "./pages/admin/AdminAlertsPage";
import AdminLogsPage from "./pages/admin/AdminLogsPage";
import AdminSettingsPage from "./pages/admin/AdminSettingsPage";

import UserLayout from "./layouts/UserLayout";
import UserDashboard from "./pages/user/UserDashboard";
import UserDevicesPage from "./pages/user/UserDevicesPage";
import UserAlertsPage from "./pages/user/UserAlertsPage";
import UserProfilePage from "./pages/user/UserProfilePage";
import UserAnalyticsPage from "./pages/user/UserAnalyticsPage";
import ManagerLayout from "./layouts/ManagerLayout";
import ManagerDashboard from "./pages/manager/ManagerDashboard";
import ManagerUsersPage from "./pages/manager/ManagerUsersPage";
import ManagerDevicesPage from "./pages/manager/ManagerDevicesPage";
import ManagerAnalyticsPage from "./pages/manager/ManagerAnalyticsPage";
import ManagerUpdatesPage from "./pages/manager/ManagerUpdatesPage";

import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

function RootRedirect() {
  const { isAuthenticated, user } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (user?.role === "admin") return <Navigate to="/admin" replace />;
  if (user?.role === "manager") return <Navigate to="/manager" replace />;
  return <Navigate to="/dashboard" replace />;
}

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<RootRedirect />} />
            <Route path="/login" element={<LoginPage />} />

            {/* Admin routes */}
            <Route path="/admin" element={<ProtectedRoute allowedRoles={["admin"]}><AdminLayout /></ProtectedRoute>}>
              <Route index element={<AdminDashboard />} />
              <Route path="users" element={<AdminUsersPage />} />
              <Route path="users/:userId" element={<UserDetailsPage />} />
              <Route path="devices" element={<AdminDevicesPage />} />
              <Route path="devices/:deviceId" element={<DeviceAnalyticsPage />} />
              <Route path="analytics" element={<AdminAnalyticsPage />} />
              <Route path="alerts" element={<AdminAlertsPage />} />
              <Route path="logs" element={<AdminLogsPage />} />
              <Route path="settings" element={<AdminSettingsPage />} />
            </Route>

            {/* User routes */}
            <Route path="/dashboard" element={<ProtectedRoute allowedRoles={["user"]}><UserLayout /></ProtectedRoute>}>
              <Route index element={<UserDashboard />} />
              <Route path="devices" element={<UserDevicesPage />} />
              <Route path="devices/:deviceId" element={<DeviceAnalyticsPage />} />
              <Route path="analytics" element={<UserAnalyticsPage />} />
              <Route path="alerts" element={<UserAlertsPage />} />
              <Route path="profile" element={<UserProfilePage />} />
            </Route>

            {/* Manager routes */}
            <Route path="/manager" element={<ProtectedRoute allowedRoles={["manager"]}><ManagerLayout /></ProtectedRoute>}>
              <Route index element={<ManagerDashboard />} />
              <Route path="users" element={<ManagerUsersPage />} />
              <Route path="users/:userId" element={<UserDetailsPage />} />
              <Route path="devices" element={<ManagerDevicesPage />} />
              <Route path="devices/:deviceId" element={<DeviceAnalyticsPage />} />
              <Route path="analytics" element={<ManagerAnalyticsPage />} />
              <Route path="updates" element={<ManagerUpdatesPage />} />
            </Route>

            <Route path="*" element={<NotFound />} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
