import { useEffect } from "react";
import { AuthProvider } from "../features/auth/AuthProvider";
import { AuthPage } from "../features/auth/AuthPage";
import { WorkspaceHome } from "../features/dashboard/WorkspaceHome";
import { WorkspaceLayout } from "./layouts/WorkspaceLayout";
import { Router, useRouter } from "./routes/router";
import { useAuth } from "../features/auth/AuthProvider";

export function AppRoutes() { return <Router><AuthProvider><RouteView /></AuthProvider></Router>; }

function RouteView() {
  const { path, navigate } = useRouter(); const { token, isLoading } = useAuth();
  useEffect(() => { if (!isLoading && !token && path.startsWith("/app")) navigate("/login"); if (!isLoading && token && (path === "/login" || path === "/register" || path === "/")) navigate("/app"); }, [isLoading, token, path, navigate]);
  if (isLoading) return <main className="centered"><p>Restoring your session…</p></main>;
  if (!token) return <AuthPage mode={path === "/register" ? "register" : "login"} />;
  return <WorkspaceLayout><>{path === "/app/documents" ? <Placeholder title="Documents" text="Document upload and lifecycle management are next." /> : path === "/app/chat" ? <Placeholder title="Chat" text="Grounded chat will appear here once retrieval is connected." /> : <WorkspaceHome />}</></WorkspaceLayout>;
}

function Placeholder({ title, text }: { title: string; text: string }) { return <div className="panel"><p className="eyebrow">Coming next</p><h1>{title}</h1><p className="muted">{text}</p></div>; }
