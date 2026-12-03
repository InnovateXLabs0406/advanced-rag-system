import { useRouter } from "../routes/router";
import { useAuth } from "../../features/auth/AuthProvider";

export function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const { navigate } = useRouter();
  const link = (path: string, label: string) => <a href={path} onClick={event => { event.preventDefault(); navigate(path); }}>{label}</a>;
  return <div className="workspace-layout">
    <aside className="sidebar"><div className="brand">RAG<span>•</span>Studio</div><p className="sidebar-label">Workspace</p><nav>{link("/app", "Overview")}{link("/app/documents", "Documents")}{link("/app/chat", "Chat")}</nav><div className="sidebar-footer"><small>{user?.email}</small><button className="link-button" onClick={() => { logout(); navigate("/login"); }}>Sign out</button></div></aside>
    <main className="workspace-main">{children}</main>
  </div>;
}
