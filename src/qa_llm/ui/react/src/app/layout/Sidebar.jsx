import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useQaStore } from "../../features/qa/store";
import { fetchSessions, createSession } from "../../features/qa/api";

export default function Sidebar({ isMobile, onClose }) {
  const navigate = useNavigate();
  const { sessions, activeSessionId, addSession, setSessions, setActiveSession, profile } = useQaStore();

  useEffect(() => {
    if (!profile?.id) return;
    fetchSessions(profile.id)
      .then((data) => {
        const list = data.sessions || [];
        setSessions(list);
        if (!activeSessionId && list.length > 0) {
          setActiveSession(list[0].session_id);
        }
      })
      .catch(() => {});
  }, [profile?.id]);

  const handleNewSession = async () => {
    if (!profile?.id) return;
    const alreadyNew = sessions.some((s) => s.title === "새 작업");
    if (alreadyNew) return;
    try {
      const newSession = await createSession(profile.id, "새 작업");
      addSession(newSession);
      if (isMobile) onClose();
    } catch (e) {
      console.error(e);
    }
  };

  const handleSelectSession = (id) => {
    setActiveSession(id);
    navigate("/generate");
    if (isMobile) onClose();
  };

  return (
    <div style={{
      width: "240px",
      minWidth: "240px",
      height: "100vh",
      backgroundColor: "#ffffff",
      borderRight: "1px solid #e5e7eb",
      display: "flex",
      flexDirection: "column",
      fontFamily: "'Pretendard', 'Noto Sans KR', sans-serif",
      boxShadow: isMobile ? "4px 0 16px rgba(0,0,0,0.12)" : "none",
    }}>

      {/* 로고 + 모바일 닫기 */}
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
            background: "linear-gradient(135deg, #2563eb, #6366f1)",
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

      {/* + 새 작업 시작 */}
      <div style={{ padding: "12px 10px 8px" }}>
        <button
          onClick={handleNewSession}
          style={{
            width: "100%",
            padding: "9px 12px",
            background: "#eff6ff",
            border: "1.5px dashed #bfdbfe",
            borderRadius: "8px",
            color: "#2563eb",
            fontSize: "13px",
            fontWeight: "600",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            gap: "6px",
            transition: "background 0.15s",
            fontFamily: "inherit",
          }}
          onMouseEnter={(e) => { e.currentTarget.style.background = "#ede9fe"; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = "#eff6ff"; }}
        >
          <span style={{ fontSize: "16px", lineHeight: 1 }}>+</span>
          새 작업 시작
        </button>
      </div>

      {/* 최근 작업 목록 */}
      <div style={{ flex: 1, overflowY: "auto", padding: "4px 10px 12px" }}>
        <div style={{
          fontSize: "11px",
          fontWeight: "600",
          color: "#9ca3af",
          padding: "6px 4px 8px",
          letterSpacing: "0.04em",
        }}>
          최근 작업
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "2px" }}>
          {sessions.map((session) => {
            const isActive = session.session_id === activeSessionId;

            return (
              <button
                key={session.session_id}
                onClick={() => handleSelectSession(session.session_id)}
                style={{
                  width: "100%",
                  padding: "8px 10px",
                  background: isActive ? "#eff6ff" : "none",
                  border: "none",
                  borderRadius: "7px",
                  cursor: "pointer",
                  textAlign: "left",
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  transition: "background 0.12s",
                  fontFamily: "inherit",
                }}
                onMouseEnter={(e) => { if (!isActive) e.currentTarget.style.background = "#f9fafb"; }}
                onMouseLeave={(e) => { if (!isActive) e.currentTarget.style.background = "none"; }}
              >
                <span style={{
                  width: "7px", height: "7px",
                  borderRadius: "50%",
                  background: isActive ? "#2563eb" : "#d1d5db",
                  flexShrink: 0,
                }} />
                <span style={{
                  fontSize: "13px",
                  color: isActive ? "#1d4ed8" : "#374151",
                  fontWeight: isActive ? "600" : "400",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}>
                  {session.title}
                </span>
              </button>
            );
          })}
        </div>
      </div>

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
