import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../../features/auth/AuthProvider";
import { WorkspaceProvider, useWorkspace } from "../../features/workspace/WorkspaceContext";

function WorkspaceLayoutContent() {
  const { user, logout } = useAuth();
  const { workspaces, workspaceId, setWorkspaceId } = useWorkspace();
  const navigate = useNavigate();
  const linkClass = ({ isActive }: { isActive: boolean }) => isActive ? "active" : undefined;
  return <div className="workspace-layout"><aside className="sidebar"><div className="brand">RAG<span>•</span>Studio</div><p className="sidebar-label">Workspace</p><select aria-label="Select workspace" value={workspaceId ?? ""} onChange={event => setWorkspaceId(event.target.value)} disabled={!workspaces.length}><option value="" disabled>Select workspace</option>{workspaces.map(workspace => <option key={workspace.id} value={workspace.id}>{workspace.name}</option>)}</select><nav aria-label="Workspace navigation"><NavLink to="/app" end className={linkClass}>Overview</NavLink><NavLink to="/app/documents" className={linkClass}>Documents</NavLink><NavLink to="/app/search" className={linkClass}>Search</NavLink><NavLink to="/app/chat" className={linkClass}>Chat</NavLink></nav><div className="sidebar-footer"><small>{user?.email}</small><button className="link-button" onClick={() => { logout(); navigate("/login", { replace: true }); }}>Sign out</button></div></aside><main className="workspace-main"><Outlet /></main></div>;
}

export function WorkspaceLayout() { return <WorkspaceProvider><WorkspaceLayoutContent /></WorkspaceProvider>; }
