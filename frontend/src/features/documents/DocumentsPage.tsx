import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../auth/AuthProvider";
import { useWorkspace } from "../workspace/WorkspaceContext";
import { api, type Document } from "../../lib/api-client";

function JobStatus({ jobId, token }: { jobId: string; token: string }) {
  const query = useQuery({ queryKey: ["ingestion-job", jobId], queryFn: () => api.ingestionJob(token, jobId), refetchInterval: data => data.state.data?.status === "completed" || data.state.data?.status === "failed" ? false : 1500 });
  if (query.isPending) return <div className="ingestion-progress"><div className="progress-track progress-indeterminate"><div className="progress-fill" /></div><span className="progress-label">Starting...</span></div>;
  if (query.isError) return <span className="badge badge-error">Status unavailable</span>;
  const progress = query.data.progress_percent;
  return <div className="ingestion-progress"><div className="progress-track" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={progress} aria-label={`${progress}% processed`}><div className={`progress-fill progress-${query.data.status}`} style={{ width: `${progress}%` }} /></div><span className={`progress-label progress-text-${query.data.status}`}>{progress}% · {query.data.status}</span></div>;
}

export function DocumentsPage() {
  const { token } = useAuth();
  const { workspace, workspaceId, isLoading: workspaceLoading } = useWorkspace();
  const queryClient = useQueryClient();
  const [uploadError, setUploadError] = useState<string>();
  const [uploading, setUploading] = useState(false);
  const [jobs, setJobs] = useState<Record<string, string>>({});
  const inputRef = useRef<HTMLInputElement>(null);
  const documents = useQuery({ queryKey: ["documents", workspaceId], queryFn: () => api.documents(token!, workspaceId!), enabled: Boolean(token && workspaceId) });

  async function upload(file: File) {
    if (!token || !workspaceId) return;
    setUploading(true); setUploadError(undefined);
    try {
      const document = await api.uploadDocument(token, workspaceId, file);
      if (document.ingestion_job_id) setJobs(previous => ({ ...previous, [document.id]: document.ingestion_job_id! }));
      await queryClient.invalidateQueries({ queryKey: ["documents", workspaceId] });
    } catch (error) { setUploadError(error instanceof Error ? error.message : "Upload failed."); }
    finally { setUploading(false); if (inputRef.current) inputRef.current.value = ""; }
  }

  const items = documents.data ?? [];
  return <section aria-labelledby="documents-title"><div className="page-heading"><div><p className="eyebrow">Knowledge base</p><h1 id="documents-title">Documents</h1><p className="muted">Upload source material and track ingestion progress.</p></div><label className="upload-button">{uploading ? "Uploading…" : "Upload document"}<input ref={inputRef} type="file" accept=".pdf,.docx,.txt,.csv" disabled={uploading || !workspaceId} onChange={event => { const file = event.target.files?.[0]; if (file) void upload(file); }} /></label></div>{workspaceLoading && <p className="muted">Loading workspaces…</p>}{!workspace && !workspaceLoading && <div className="panel"><p className="muted">Create a workspace before uploading documents.</p></div>}{uploadError && <p className="error" role="alert">{uploadError}</p>}{documents.isError && <p className="error" role="alert">Unable to load documents: {documents.error.message}</p>}<div className="panel"><h2>{workspace?.name ?? "Selected workspace"}</h2>{documents.isPending && <p className="muted">Loading documents…</p>}{!documents.isPending && !items.length && <p className="muted">No documents uploaded yet.</p>}<div className="document-list">{items.map(document => <DocumentRow key={document.id} document={document} jobId={jobs[document.id]} token={token!} />)}</div></div></section>;
}

function DocumentRow({ document, jobId, token }: { document: Document; jobId?: string; token: string }) {
  const effectiveJobId = jobId ?? document.ingestion_job_id;
  return <div className="document-row"><div><strong>{document.filename}</strong><small>{formatBytes(document.size_bytes)} · {new Date(document.created_at).toLocaleDateString()}</small></div>{effectiveJobId ? <JobStatus jobId={effectiveJobId} token={token} /> : <span className="badge">{document.status}</span>}</div>;
}

function formatBytes(bytes: number) { if (bytes < 1024) return `${bytes} B`; if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`; return `${(bytes / (1024 * 1024)).toFixed(1)} MB`; }
