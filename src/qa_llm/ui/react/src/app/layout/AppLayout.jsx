import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";

export default function AppLayout() {
  return (
    <div style={{ display: "flex", height: "100vh" }}>
      
      {/* 사이드바 */}
      <Sidebar />

      {/* 메인 */}
      <div style={{ flex: 1 }}>
        <header style={{ borderBottom: "1px solid #ddd", padding: "10px" }}>
          QA-LLM
        </header>

        <main style={{ padding: "20px" }}>
          <Outlet />  
        </main>
      </div>
    </div>
  );
}