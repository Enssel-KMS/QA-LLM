import { BrowserRouter, Routes, Route } from "react-router-dom";
import AppLayout from "./layout/AppLayout";
import GeneratePage from "../pages/GeneratePage";

export default function Router() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Layout 적용 */}
        <Route element={<AppLayout />}>
          <Route path="/" element={<GeneratePage />} />
          <Route path="/generate" element={<GeneratePage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}