import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

type RouterValue = { path: string; navigate: (path: string) => void; state: { from?: string } | null };
const RouterContext = createContext<RouterValue | undefined>(undefined);

export function Router({ children }: { children: ReactNode }) {
  const [path, setPath] = useState(() => window.location.pathname || "/login");
  const [state, setState] = useState<{ from?: string } | null>(null);
  useEffect(() => { const onPopState = () => setPath(window.location.pathname); window.addEventListener("popstate", onPopState); return () => window.removeEventListener("popstate", onPopState); }, []);
  const value = useMemo(() => ({ path, state, navigate: (next: string) => { window.history.pushState(null, "", next); setState(null); setPath(next); } }), [path, state]);
  return <RouterContext.Provider value={value}>{children}</RouterContext.Provider>;
}

export function useRouter() { const value = useContext(RouterContext); if (!value) throw new Error("useRouter must be used inside Router"); return value; }
