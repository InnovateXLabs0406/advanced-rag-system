import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "../features/auth/AuthProvider";
import { WorkspaceLayout } from "./layouts/WorkspaceLayout";
import { ProtectedRoute, PublicOnlyRoute } from "./routes/ProtectedRoute";
import { LoadingState } from "./ui/LoadingState";

const AuthPage = lazy(() => import("../features/auth/AuthPage").then(module => ({ default: module.AuthPage })));
const WorkspaceHome = lazy(() => import("../features/dashboard/WorkspaceHome").then(module => ({ default: module.WorkspaceHome })));
const DocumentsPage = lazy(() => import("../features/documents/DocumentsPage").then(module => ({ default: module.DocumentsPage })));
const SearchPage = lazy(() => import("../features/search/SearchPage").then(module => ({ default: module.SearchPage })));
const ChatPage = lazy(() => import("../features/chat/ChatPage").then(module => ({ default: module.ChatPage })));

function Placeholder({ title, text }: { title: string; text: string }) {
  return <div className="panel"><p className="eyebrow">Coming next</p><h1>{title}</h1><p className="muted">{text}</p></div>;
}

export function AppRoutes() {
  return <AuthProvider><BrowserRouter><Suspense fallback={<LoadingState />}><Routes>
    <Route element={<PublicOnlyRoute />}>
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
    </Route>
    <Route element={<ProtectedRoute />}>
      <Route path="/app" element={<WorkspaceLayout />}>
        <Route index element={<WorkspaceHome />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="chat" element={<ChatPage />} />
      </Route>
    </Route>
    <Route path="/" element={<Navigate to="/app" replace />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></Suspense></BrowserRouter></AuthProvider>;
}
