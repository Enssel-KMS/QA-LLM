import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppLayout from "./layout/AppLayout";
import GeneratePage from "../pages/GeneratePage";
import RagManagePage from "../pages/RagManagePage";
import ReviewPage from "../pages/ReviewPage";
import ExportPage from "../pages/ExportPage";
import ProfilePage from "../pages/ProfilePage";
import { useQaStore } from "../features/qa/store";

function ProtectedLayout() {
  const profile = useQaStore((s) => s.profile);
  if (!profile) return <Navigate to="/profile" replace />;
  return <AppLayout />;
}

export default function Router() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/profile" element={<ProfilePage />} />
        <Route element={<ProtectedLayout />}>
          <Route index element={<Navigate to="/generate" replace />} />
          <Route path="/generate" element={<GeneratePage />} />
          <Route path="/rag" element={<RagManagePage />} />
          <Route path="/review" element={<ReviewPage />} />
          <Route path="/export" element={<ExportPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
