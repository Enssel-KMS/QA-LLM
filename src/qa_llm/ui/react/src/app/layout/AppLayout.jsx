import { useState, useEffect } from "react";
import { Outlet, NavLink } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useQaStore } from "../../features/qa/store";

// ── 탭 아이콘 ─────────────────────────────────────────────
function SparkleTabIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
      <path d="M12 2 C12 2 11 7 9 9 C7 11 2 12 2 12 C2 12 7 13 9 15 C11 17 12 22 12 22 C12 22 13 17 15 15 C17 13 22 12 22 12 C22 12 17 11 15 9 C13 7 12 2 12 2 Z" />
    </svg>
  );
}
function UploadTabIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="17 8 12 3 7 8" />
      <line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  );
}
function ReviewTabIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
    </svg>
  );
}
function ExportTabIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="7 10 12 15 17 10" />
      <line x1="12" y1="15" x2="12" y2="3" />
    </svg>
  );
}

const NAV_TABS = [
  { to: "/generate", label: "테스트케이스 생성", Icon: SparkleTabIcon },
  { to: "/rag",      label: "문서 업로드",       Icon: UploadTabIcon  },
  { to: "/review",   label: "테스트케이스 검토",  Icon: ReviewTabIcon  },
  { to: "/export",   label: "문서 내보내기",      Icon: ExportTabIcon  },
];

// ── 상단 탭 바 ────────────────────────────────────────────
function TopTabBar() {
  return (
    <div style={{
      display: "flex",
      alignItems: "flex-end",
      gap: 0,
      borderBottom: "1px solid #e5e7eb",
      background: "#fff",
      padding: "0",
      flexShrink: 0,
      height: "48px",
    }}>
      {NAV_TABS.map(({ to, label, Icon }, idx) => (
        <NavLink
          key={to}
          to={to}
          style={({ isActive }) => ({
            flex: 1,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "7px",
            padding: "0 8px",
            height: "100%",
            fontSize: "14px",
            fontWeight: isActive ? "600" : "400",
            color: isActive ? "#2563eb" : "#6b7280",
            textDecoration: "none",
            borderBottom: isActive ? "2.5px solid #2563eb" : "2.5px solid transparent",
            borderRight: idx < NAV_TABS.length - 1 ? "1px solid #e5e7eb" : "none",
            transition: "color 0.15s",
            whiteSpace: "nowrap",
            boxSizing: "border-box",
          })}
        >
          {({ isActive }) => (
            <>
              <span style={{ color: isActive ? "#2563eb" : "#9ca3af" }}><Icon /></span>
              {label}
            </>
          )}
        </NavLink>
      ))}
    </div>
  );
}

// ── 세션 헤더 바 ──────────────────────────────────────────
function SessionHeader() {
  const { sessions, activeSessionId } = useQaStore();
  const activeSession = sessions.find((s) => s.id === activeSessionId);
  if (!activeSession) return null;

  const docCount = activeSession.docCount || 0;
  const tcCount  = activeSession.tcCount  || 0;
  const hasStat  = docCount > 0 || tcCount > 0;

  return (
    <div style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      padding: "0 20px",
      height: "40px",
      background: "#fff",
      borderBottom: "1px solid #f3f4f6",
      flexShrink: 0,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
        <span style={{
          width: "7px", height: "7px", borderRadius: "50%",
          background: "#2563eb", flexShrink: 0,
        }} />
        <span style={{ fontSize: "13px", fontWeight: "600", color: "#111827" }}>
          {activeSession.name}
        </span>
        <span style={{
          fontSize: "11px", fontWeight: "500",
          color: "#2563eb", background: "#eff6ff",
          padding: "2px 8px", borderRadius: "10px",
        }}>
          현재 작업
        </span>
      </div>

      {hasStat && (
        <span style={{ fontSize: "12px", color: "#9ca3af" }}>
          {docCount > 0 && `문서 ${docCount}개`}
          {docCount > 0 && tcCount > 0 && " · "}
          {tcCount > 0 && `TC ${tcCount}개`}
        </span>
      )}
    </div>
  );
}

// ── 메인 레이아웃 ─────────────────────────────────────────
export default function AppLayout() {
  const [windowWidth, setWindowWidth] = useState(window.innerWidth);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  useEffect(() => {
    const handleResize = () => setWindowWidth(window.innerWidth);
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  useEffect(() => {
    if (windowWidth >= 768) setSidebarOpen(false);
  }, [windowWidth]);

  const isMobile = windowWidth < 768;

  return (
    <div style={{ display: "flex", height: "100vh", overflow: "hidden", position: "relative" }}>

      {/* 모바일: 사이드바 어두운 배경 */}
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
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", minWidth: 0 }}>

        {/* 세션 헤더 */}
        <SessionHeader />

        {/* 탭 내비게이션 */}
        <TopTabBar />

        {/* 페이지 콘텐츠 */}
        <div style={{ flex: 1, overflow: "auto", display: "flex", flexDirection: "column", minWidth: 0 }}>
          <Outlet context={{ isMobile, windowWidth, setSidebarOpen }} />
        </div>
      </div>
    </div>
  );
}
