import { API_BASE_URL } from "./constants";

export type User = { id: string; email: string; is_active: boolean };
export type AuthToken = { access_token: string; token_type: string };
export type Workspace = { id: string; name: string; slug: string };
export type Document = { id: string; workspace_id: string; owner_id: string; filename: string; content_type: string; size_bytes: number; status: string; created_at: string; updated_at: string; ingestion_job_id?: string };
export type IngestionJob = { id: string; document_id: string; workspace_id: string; status: "pending" | "processing" | "completed" | "failed"; progress_percent: number; attempts: number; error_message: string | null; started_at: string | null; completed_at: string | null; created_at: string; updated_at: string };
export type SearchResult = { id?: string; chunk_id?: string; document_id?: string; filename?: string; content?: string; score?: number; metadata?: Record<string, unknown> };
export type SearchResponse = { results: SearchResult[]; query?: string; total?: number };
export type ChatCitation = { id?: string; chunk_id?: string; document_id?: string; filename?: string; metadata?: Record<string, unknown> };
export type ChatResponse = { question: string; answer: string; citations: ChatCitation[]; retrieval_provider: string; degraded: boolean };

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new ApiError(response.status, payload?.detail ?? "The request could not be completed.");
  }
  return (await response.json()) as T;
}

export const api = {
  register: (email: string, password: string) =>
    request<User>("/api/v1/auth/register", { method: "POST", body: JSON.stringify({ email, password }) }),
  login: (email: string, password: string) =>
    request<AuthToken>("/api/v1/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: (token: string) => request<User>("/api/v1/auth/me", {}, token),
  workspaces: (token: string) => request<Workspace[]>("/api/v1/workspaces", {}, token),
  documents: (token: string, workspaceId: string) => request<Document[]>(`/api/v1/workspaces/${workspaceId}/documents`, {}, token),
  uploadDocument: (token: string, workspaceId: string, file: File) => { const body = new FormData(); body.append("file", file); return request<Document>(`/api/v1/workspaces/${workspaceId}/documents/upload`, { method: "POST", body }, token); },
  ingestionJob: (token: string, jobId: string) => request<IngestionJob>(`/api/v1/ingestion/jobs/${jobId}`, {}, token),
  search: (token: string, workspaceId: string, query: string, topK = 8) => request<SearchResponse>(`/api/v1/workspaces/${workspaceId}/search`, { method: "POST", body: JSON.stringify({ query, top_k: topK }) }, token),
  chat: (token: string, workspaceId: string, question: string, topK = 5) => request<ChatResponse>(`/api/v1/workspaces/${workspaceId}/chat`, { method: "POST", body: JSON.stringify({ question, top_k: topK }) }, token),
};
