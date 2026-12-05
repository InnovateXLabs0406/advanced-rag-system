import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, type User } from "../../lib/api-client";
import { clearAccessToken, getAccessToken, saveAccessToken } from "../../lib/auth";

type AuthContextValue = {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  error: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState(getAccessToken);
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(Boolean(token));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const handleExpired = () => {
      clearAccessToken();
      setToken(null);
      setUser(null);
      setError("Your session expired. Please sign in again.");
    };
    window.addEventListener("auth:expired", handleExpired);
    return () => window.removeEventListener("auth:expired", handleExpired);
  }, []);

  useEffect(() => {
    if (!token) return;
    api.me(token).then(setUser).catch(() => {
      clearAccessToken();
      setToken(null);
      setUser(null);
      setError("Your session expired. Please sign in again.");
    }).finally(() => setIsLoading(false));
  }, [token]);

  const login = useCallback(async (email: string, password: string) => {
    setError(null);
    try { const result = await api.login(email, password); saveAccessToken(result.access_token); setToken(result.access_token); setUser(await api.me(result.access_token)); }
    catch (cause) { const message = cause instanceof Error ? cause.message : "Unable to sign in."; setError(message); throw cause; }
  }, []);

  const register = useCallback(async (email: string, password: string) => {
    setError(null);
    try { await api.register(email, password); await login(email, password); }
    catch (cause) { const message = cause instanceof Error ? cause.message : "Unable to create account."; setError(message); throw cause; }
  }, [login]);

  const logout = useCallback(() => { clearAccessToken(); setToken(null); setUser(null); }, []);
  const value = useMemo(() => ({ user, token, isLoading, error, login, register, logout }), [user, token, isLoading, error, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
