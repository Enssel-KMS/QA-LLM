import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import AppLayout from "./layout/AppLayout";
import GeneratePage from "../pages/GeneratePage";
import RagManagePage from "../pages/RagManagePage";

export default function Router() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/generate" replace />} />
          <Route path="/generate" element={<GeneratePage />} />
          <Route path="/rag" element={<RagManagePage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}