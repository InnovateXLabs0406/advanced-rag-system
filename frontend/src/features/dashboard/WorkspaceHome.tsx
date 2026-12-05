import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../auth/AuthProvider";
import { api } from "../../lib/api-client";

export function WorkspaceHome() {
  const { token, user } = useAuth();
  const workspaces = useQuery({ queryKey: ["workspaces"], queryFn: () => api.workspaces(token!), enabled: Boolean(token) });
  const items = workspaces.data ?? [];
  return <section aria-labelledby="workspace-title"><div className="page-heading"><div><p className="eyebrow">Workspace overview</p><h1 id="workspace-title">Good to see you, {user?.email.split("@")[0]}</h1><p className="muted">Your foundation for searchable, grounded knowledge.</p></div><span className="status">Connected</span></div><div className="metric-grid"><article><span>Workspaces</span><strong>{items.length}</strong></article><article><span>Documents</span><strong>—</strong></article><article><span>Retrieval status</span><strong>Ready soon</strong></article></div><div className="panel"><h2>Your workspaces</h2>{workspaces.isPending && <p className="muted" aria-live="polite">Loading workspaces…</p>}{workspaces.isError && <p className="error" role="alert">Unable to load workspaces. Check that the backend is running.</p>}{workspaces.isSuccess && !items.length && <p className="muted">No workspaces yet.</p>}{items.map(workspace => <div className="workspace-row" key={workspace.id}><div><strong>{workspace.name}</strong><small>{workspace.slug}</small></div><span>Owner</span></div>)}</div></section>;
}
