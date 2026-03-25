import { useState, useEffect } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";

export default function AppLayout() {
  const [windowWidth, setWindowWidth] = useState(window.innerWidth);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    const handleResize = () => setWindowWidth(window.innerWidth);
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // 사이드바가 크기 커지면 드로어 닫기
  useEffect(() => {
    if (windowWidth >= 768) setSidebarOpen(false);
  }, [windowWidth]);

  const isMobile = windowWidth < 768;

  return (
    <div style={{ display: "flex", height: "100vh", overflow: "hidden", position: "relative" }}>

      {/* 모바일: 사이드바 열렸을 때 어두운 배경 */}
      {isMobile && sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          style={{
            position: "fixed", inset: 0,
            background: "rgba(0,0,0,0.45)",
            zIndex: 40,
          }}
        />
      )}

      {/* 사이드바 */}
      <div style={
        isMobile
          ? {
              position: "fixed",
              top: 0, bottom: 0, left: 0,
              transform: sidebarOpen ? "translateX(0)" : "translateX(-100%)",
              transition: "transform 0.25s cubic-bezier(0.4,0,0.2,1)",
              zIndex: 50,
            }
          : { flexShrink: 0 }
      }>
        <Sidebar isMobile={isMobile} onClose={() => setSidebarOpen(false)} />
      </div>

      {/* 메인 콘텐츠 */}
      <div style={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column", minWidth: 0 }}>
        <Outlet context={{ isMobile, windowWidth, setSidebarOpen }} />
      </div>
    </div>
  );
}
