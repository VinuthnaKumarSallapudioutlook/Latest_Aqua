import React, { createContext, useContext, useState, useCallback } from "react";
import apiService from "@/services/api";
import { getApiErrorMessage } from "@/lib/getApiErrorMessage";

export type UserRole = "admin" | "manager" | "user";

export interface AuthUser {
  id: number;
  name: string;
  email: string;
  role: UserRole;
  avatar?: string;
}

interface AuthContextType {
  user: AuthUser | null;
  token: string | null;
  login: (email: string, password: string) => Promise<{ success: boolean; message?: string }>;
  logout: () => void;
  isAuthenticated: boolean;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(() => {
    const stored = localStorage.getItem("aqua_user");
    return stored ? JSON.parse(stored) : null;
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("aqua_token"));
  const [loading, setLoading] = useState(false);

  const login = useCallback(async (email: string, password: string) => {
    try {
      setLoading(true);
      const response = await apiService.login(email, password);
      const { access_token, refresh_token, user: userData } = response.data;
      
      setUser(userData);
      setToken(access_token);
      localStorage.setItem("aqua_user", JSON.stringify(userData));
      localStorage.setItem("aqua_token", access_token);
      localStorage.setItem("aqua_refresh_token", refresh_token);
      
      return { success: true };
    } catch (error: unknown) {
      console.error("Login failed:", error);
      return { success: false, message: getApiErrorMessage(error) };
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      if (user?.id) {
        await apiService.logout(user.id);
      }
    } catch (error) {
      console.error("Logout failed:", error);
    } finally {
      setUser(null);
      setToken(null);
      localStorage.removeItem("aqua_user");
      localStorage.removeItem("aqua_token");
      localStorage.removeItem("aqua_refresh_token");
    }
  }, [user]);

  return (
    <AuthContext.Provider value={{ user, token, login, logout, isAuthenticated: !!user, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
