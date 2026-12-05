import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "./AuthProvider";

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { login, register, error } = useAuth();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [busy, setBusy] = useState(false);
  const navigate = useNavigate(); const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? "/app";
  const submit = async (event: FormEvent) => { event.preventDefault(); setBusy(true); try { await (mode === "login" ? login(email, password) : register(email, password)); navigate(from, { replace: true }); } finally { setBusy(false); } };
  return <main className="auth-shell"><section className="auth-card"><p className="eyebrow">Advanced RAG System</p><h1>{mode === "login" ? "Welcome back" : "Create your workspace account"}</h1><p className="muted">{mode === "login" ? "Sign in to continue to your knowledge workspace." : "Start organizing knowledge for grounded answers."}</p><form onSubmit={submit}><label htmlFor="email">Email<input id="email" type="email" value={email} onChange={e => setEmail(e.target.value)} required autoComplete="email" /></label><label htmlFor="password">Password<input id="password" type="password" value={password} onChange={e => setPassword(e.target.value)} required minLength={8} autoComplete={mode === "login" ? "current-password" : "new-password"} /></label>{error && <p className="error" role="alert">{error}</p>}<button className="primary-button" disabled={busy}>{busy ? "Working…" : mode === "login" ? "Sign in" : "Create account"}</button></form><p className="auth-switch">{mode === "login" ? "New here?" : "Already have an account?"} <Link to={mode === "login" ? "/register" : "/login"}>{mode === "login" ? "Create an account" : "Sign in"}</Link></p></section></main>;
}
