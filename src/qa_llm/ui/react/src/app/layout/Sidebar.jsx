import { NavLink } from "react-router-dom";
import { useState } from "react";

const NAV_ITEMS = [
  {
    to: "/generate",
    label: "테스트케이스 생성",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
        <path d="M12 2 C12 2 11 7 9 9 C7 11 2 12 2 12 C2 12 7 13 9 15 C11 17 12 22 12 22 C12 22 13 17 15 15 C17 13 22 12 22 12 C22 12 17 11 15 9 C13 7 12 2 12 2 Z" />
      </svg>
    ),
  },
  {
    to: "/rag",
    label: "문서 업로드",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
        <polyline points="17 8 12 3 7 8" />
        <line x1="12" y1="3" x2="12" y2="15" />
      </svg>
    ),
  },
  {
    to: "/review",
    label: "테스트케이스 검토",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
        <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
      </svg>
    ),
  },
  {
    to: "/export",
    label: "문서 내보내기",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
        <polyline points="7 10 12 15 17 10" />
        <line x1="12" y1="15" x2="12" y2="3" />
      </svg>
    ),
  },
];

const linkBase = {
  display: "flex",
  alignItems: "center",
  gap: "10px",
  padding: "8px 10px",
  borderRadius: "6px",
  textDecoration: "none",
  color: "#6b7280",
  fontSize: "13px",
  fontWeight: "400",
  transition: "background 0.15s, color 0.15s",
};

const linkActive = {
  ...linkBase,
  backgroundColor: "#dbeafe",
  color: "#1d4ed8",
  fontWeight: "600",
};

function NavItem({ to, label, icon, isMobile, onClose }) {
  const [hovered, setHovered] = useState(false);
  return (
    <NavLink
      to={to}
      onClick={isMobile ? onClose : undefined}
      style={({ isActive }) => {
        if (isActive) return linkActive;
        return { ...linkBase, ...(hovered ? { backgroundColor: "#eff6ff", color: "#1d4ed8" } : {}) };
      }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {icon}
      <span>{label}</span>
    </NavLink>
  );
}

export default function Sidebar({ isMobile, onClose }) {
  return (
    <div style={{
      width: "200px",
      minWidth: "200px",
      height: "100vh",
      backgroundColor: "#ffffff",
      borderRight: "1px solid #e5e7eb",
      display: "flex",
      flexDirection: "column",
      fontFamily: "'Pretendard', 'Noto Sans KR', sans-serif",
      boxShadow: isMobile ? "4px 0 16px rgba(0,0,0,0.12)" : "none",
    }}>

      {/* 로고 + 모바일 닫기 버튼 */}
      <div style={{
        padding: "20px 16px 16px",
        borderBottom: "1px solid #e5e7eb",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <div style={{
            width: "38px", height: "38px",
            background: "linear-gradient(135deg, #7c3aed, #6366f1)",
            borderRadius: "50%",
            display: "flex", alignItems: "center", justifyContent: "center",
            flexShrink: 0,
            boxShadow: "0 2px 8px rgba(99,102,241,0.35)",
          }}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="white">
              <path d="M12 2 C12 2 11 7 9 9 C7 11 2 12 2 12 C2 12 7 13 9 15 C11 17 12 22 12 22 C12 22 13 17 15 15 C17 13 22 12 22 12 C22 12 17 11 15 9 C13 7 12 2 12 2 Z" />
            </svg>
          </div>
          <div style={{ color: "#111827", fontWeight: "700", fontSize: "15px" }}>QA-LLM</div>
        </div>

        {/* 모바일 닫기 버튼 */}
        {isMobile && (
          <button
            onClick={onClose}
            style={{
              background: "none", border: "none", cursor: "pointer",
              padding: 4, color: "#9ca3af", display: "flex",
              alignItems: "center", justifyContent: "center",
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        )}
      </div>

      {/* 내비게이션 */}
      <nav style={{
        flex: 1,
        padding: "12px 8px",
        display: "flex",
        flexDirection: "column",
        gap: "2px",
        overflowY: "auto",
      }}>
        {NAV_ITEMS.map(({ to, label, icon }) => (
          <NavItem key={to} to={to} label={label} icon={icon} isMobile={isMobile} onClose={onClose} />
        ))}
      </nav>

      {/* 상태 바 */}
      <div style={{
        padding: "12px 16px 16px",
        borderTop: "1px solid #e5e7eb",
        display: "flex",
        alignItems: "center",
        gap: "6px",
      }}>
        <div style={{
          width: "6px", height: "6px", borderRadius: "50%",
          backgroundColor: "#10b981", flexShrink: 0,
        }} />
        <span style={{ color: "#9ca3af", fontSize: "11px" }}>로컬 실행 중 • AI 엔진 활성</span>
      </div>
    </div>
  );
}
