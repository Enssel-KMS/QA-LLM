import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  {
    to: "/generate",
    label: "테스트케이스 생성",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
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

const styles = {
  sidebar: {
    width: "200px",
    minWidth: "200px",
    height: "100vh",
    backgroundColor: "#ffffff",
    borderRight: "1px solid #e5e7eb",
    display: "flex",
    flexDirection: "column",
    fontFamily: "'Pretendard', 'Noto Sans KR', sans-serif",
  },
  logoArea: {
    padding: "20px 16px 16px",
    borderBottom: "1px solid #e5e7eb",
  },
  logoInner: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
  },
  logoIcon: {
    width: "36px",
    height: "36px",
    backgroundColor: "#5b21b6",
    borderRadius: "8px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    flexShrink: 0,
  },
  appName: {
    color: "#111827",
    fontWeight: "700",
    fontSize: "15px",
    lineHeight: "1.2",
  },
  appVersion: {
    color: "#9ca3af",
    fontSize: "11px",
    marginTop: "2px",
  },
  nav: {
    flex: 1,
    padding: "12px 8px",
    display: "flex",
    flexDirection: "column",
    gap: "2px",
    overflowY: "auto",
  },
  statusBar: {
    padding: "12px 16px",
    borderTop: "1px solid #e5e7eb",
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  statusDot: {
    width: "6px",
    height: "6px",
    borderRadius: "50%",
    backgroundColor: "#10b981",
    flexShrink: 0,
  },
  statusText: {
    color: "#9ca3af",
    fontSize: "11px",
  },
};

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
  backgroundColor: "#ede9fe",
  color: "#5b21b6",
  fontWeight: "500",
};

export default function Sidebar() {
  return (
    <div style={styles.sidebar}>
      {/* 로고 */}
      <div style={styles.logoArea}>
        <div style={styles.logoInner}>
          <div style={styles.logoIcon}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="white" stroke="none">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
            </svg>
          </div>
          <div>
            <div style={styles.appName}>QA-LLM</div>
            <div style={styles.appVersion}>v1.2.0</div>
          </div>
        </div>
      </div>

      {/* 내비게이션 */}
      <nav style={styles.nav}>
        {NAV_ITEMS.map(({ to, label, icon }) => (
          <NavLink
            key={to}
            to={to}
            style={({ isActive }) => (isActive ? linkActive : linkBase)}
          >
            {icon}
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* 상태 바 */}
      <div style={styles.statusBar}>
        <div style={styles.statusDot} />
        <span style={styles.statusText}>로컬 실행 중 • AI 엔진 활성</span>
      </div>
    </div>
  );
}
