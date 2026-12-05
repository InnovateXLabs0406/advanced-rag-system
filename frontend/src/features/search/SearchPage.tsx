import { useState, type FormEvent } from "react";
import { useAuth } from "../auth/AuthProvider";
import { useWorkspace } from "../workspace/WorkspaceContext";
import { api, type SearchResponse } from "../../lib/api-client";

export function SearchPage() {
  const { token } = useAuth(); const { workspaceId, workspace } = useWorkspace();
  const [query, setQuery] = useState(""); const [result, setResult] = useState<SearchResponse>(); const [error, setError] = useState<string>(); const [loading, setLoading] = useState(false);
  async function submit(event: FormEvent) { event.preventDefault(); if (!token || !workspaceId || !query.trim()) return; setLoading(true); setError(undefined); try { setResult(await api.search(token, workspaceId, query.trim())); } catch (err) { setError(err instanceof Error ? err.message : "Search failed."); } finally { setLoading(false); } }
  return <section aria-labelledby="search-title"><div className="page-heading"><div><p className="eyebrow">Retrieval</p><h1 id="search-title">Search {workspace ? `in ${workspace.name}` : "your knowledge"}</h1><p className="muted">Find relevant passages across ingested documents.</p></div></div><form className="search-form" onSubmit={submit}><input aria-label="Search query" value={query} onChange={event => setQuery(event.target.value)} placeholder="Ask a question or search for a topic…" /><button className="primary-button" disabled={loading || !workspaceId}>{loading ? "Searching…" : "Search"}</button></form>{error && <p className="error" role="alert">{error}</p>}{result && <div className="panel"><h2>{result.total ?? result.results.length} results</h2>{result.results.length ? result.results.map((item, index) => <article className="result-row" key={item.id ?? index}><strong>{item.filename ?? "Document passage"}</strong><p>{item.content ?? "No passage text returned."}</p>{item.score !== undefined && <small>Score: {item.score.toFixed(3)}</small>}</article>) : <p className="muted">No matching passages found.</p>}</div>}</section>;
}
