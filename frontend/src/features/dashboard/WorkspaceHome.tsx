import { useEffect, useState } from "react";
import { useAuth } from "../auth/AuthProvider";
import { api, type Workspace } from "../../lib/api-client";

export function WorkspaceHome() {
  const { token, user } = useAuth(); const [workspaces, setWorkspaces] = useState<Workspace[]>([]); const [status, setStatus] = useState("Loading workspaces…");
  useEffect(() => { if (!token) return; api.workspaces(token).then(items => { setWorkspaces(items); setStatus(items.length ? "" : "No workspaces yet"); }).catch(() => setStatus("Unable to load workspaces. Check that the backend is running.")); }, [token]);
  return <section><div className="page-heading"><div><p className="eyebrow">Workspace overview</p><h1>Good to see you, {user?.email.split("@")[0]}</h1><p className="muted">Your foundation for searchable, grounded knowledge.</p></div><span className="status">Connected</span></div><div className="metric-grid"><article><span>Workspaces</span><strong>{workspaces.length}</strong></article><article><span>Documents</span><strong>—</strong></article><article><span>Retrieval status</span><strong>Ready soon</strong></article></div><div className="panel"><h2>Your workspaces</h2>{status && <p className="muted">{status}</p>}{workspaces.map(workspace => <div className="workspace-row" key={workspace.id}><div><strong>{workspace.name}</strong><small>{workspace.slug}</small></div><span>Owner</span></div>)}</div></section>;
}
