import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../auth/AuthProvider";
import { api, type Workspace } from "../../lib/api-client";

type WorkspaceContextValue = { workspaces: Workspace[]; workspace: Workspace | undefined; workspaceId: string | undefined; isLoading: boolean; error: Error | null; setWorkspaceId: (id: string) => void };
const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const { token } = useAuth();
  const query = useQuery({ queryKey: ["workspaces"], queryFn: () => api.workspaces(token!), enabled: Boolean(token) });
  const [chosenId, setChosenId] = useState<string>();
  const workspaces = query.data ?? [];
  const workspaceId = workspaces.some(item => item.id === chosenId) ? chosenId : workspaces[0]?.id;
  const value = useMemo(() => ({ workspaces, workspace: workspaces.find(item => item.id === workspaceId), workspaceId, isLoading: query.isPending, error: query.error as Error | null, setWorkspaceId: setChosenId }), [query.error, query.isPending, workspaceId, workspaces]);
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace() { const context = useContext(WorkspaceContext); if (!context) throw new Error("useWorkspace must be used within WorkspaceProvider"); return context; }
