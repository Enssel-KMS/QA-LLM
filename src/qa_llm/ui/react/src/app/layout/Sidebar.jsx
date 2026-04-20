import { useEffect, useState, useRef } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { useQaStore } from "../../features/qa/store";
import { fetchSessions, createSession, deleteSession, updateSessionTitle } from "../../features/qa/api";

export default function Sidebar({ isMobile, onClose }) {
  const navigate = useNavigate();
  const { sessions, activeSessionId, addSession, setSessions, setActiveSession, removeSession, renameSession, profile } = useQaStore();
  const [hoveredId, setHoveredId] = useState(null);
  const [openMenuId, setOpenMenuId] = useState(null);
  const [menuPos, setMenuPos] = useState({ top: 0, left: 0 });
  const [renamingId, setRenamingId] = useState(null);
  const [renameValue, setRenameValue] = useState("");
  const menuRef = useRef(null);
  const renameInputRef = useRef(null);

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

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    setOpenMenuId(null);
    try {
      await deleteSession(sessionId);
      removeSession(sessionId);
    } catch (err) {
      console.error("세션 삭제 실패:", err);
    }
  };

  const handleRenameStart = (e, session) => {
    e.stopPropagation();
    setOpenMenuId(null);
    setRenamingId(session.session_id);
    setRenameValue(session.title);
    setTimeout(() => renameInputRef.current?.select(), 0);
  };

  const handleRenameSubmit = async (sessionId) => {
    const trimmed = renameValue.trim();
    if (trimmed && trimmed !== sessions.find((s) => s.session_id === sessionId)?.title) {
      try {
        await updateSessionTitle(sessionId, trimmed);
        renameSession(sessionId, trimmed);
      } catch (err) {
        console.error("세션 이름 변경 실패:", err);
      }
    }
    setRenamingId(null);
  };

  const handleMenuToggle = (e, sessionId) => {
    e.stopPropagation();
    if (openMenuId === sessionId) {
      setOpenMenuId(null);
    } else {
      const rect = e.currentTarget.getBoundingClientRect();
      setMenuPos({ top: rect.bottom + 4, left: rect.left - 100 });
      setOpenMenuId(sessionId);
    }
  };

  // 외부 클릭 시 메뉴 닫기
  useEffect(() => {
    const handleClickOutside = () => setOpenMenuId(null);
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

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

        <div style={{ display: "flex", flexDirection: "column", gap: "2px" }} ref={menuRef}>
          {sessions.map((session) => {
            const isActive = session.session_id === activeSessionId;
            const isHovered = hoveredId === session.session_id;
            const isMenuOpen = openMenuId === session.session_id;

            return (
              <div
                key={session.session_id}
                style={{ position: "relative" }}
                onMouseEnter={() => setHoveredId(session.session_id)}
                onMouseLeave={() => setHoveredId(null)}
              >
                <div
                  style={{
                    width: "100%",
                    padding: "7px 6px 7px 10px",
                    background: isActive ? "#eff6ff" : isHovered ? "#f3f4f6" : "none",
                    borderRadius: "7px",
                    cursor: "pointer",
                    display: "flex",
                    alignItems: "center",
                    gap: "8px",
                    transition: "background 0.12s",
                    boxSizing: "border-box",
                  }}
                  onClick={() => handleSelectSession(session.session_id)}
                >
                  {renamingId === session.session_id ? (
                    <input
                      ref={renameInputRef}
                      value={renameValue}
                      onChange={(e) => setRenameValue(e.target.value)}
                      onBlur={() => handleRenameSubmit(session.session_id)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") handleRenameSubmit(session.session_id);
                        if (e.key === "Escape") setRenamingId(null);
                      }}
                      onClick={(e) => e.stopPropagation()}
                      style={{
                        flex: 1, minWidth: 0,
                        fontSize: "13px", fontWeight: isActive ? "600" : "400",
                        color: isActive ? "#1d4ed8" : "#374151",
                        border: "1px solid #93c5fd", borderRadius: "4px",
                        padding: "1px 5px", outline: "none",
                        background: "#fff", fontFamily: "inherit",
                      }}
                      autoFocus
                    />
                  ) : (
                    <span style={{
                      fontSize: "13px",
                      color: isActive ? "#1d4ed8" : "#374151",
                      fontWeight: isActive ? "600" : "400",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                      flex: 1,
                      minWidth: 0,
                    }}>
                      {session.title}
                    </span>
                  )}

                  {/* ... 버튼 - hover 시 표시 */}
                  <button
                    onClick={(e) => handleMenuToggle(e, session.session_id)}
                    style={{
                      flexShrink: 0,
                      width: "24px",
                      height: "24px",
                      borderRadius: "5px",
                      border: "none",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      color: "#9ca3af",
                      background: isMenuOpen ? "#e5e7eb" : "transparent",
                      cursor: "pointer",
                      opacity: (isHovered || isMenuOpen) ? 1 : 0,
                      transition: "opacity 0.1s, background 0.1s",
                      padding: 0,
                      fontFamily: "inherit",
                      alignSelf: "flex-end",
                      marginBottom: "1px",
                    }}
                    onMouseEnter={(e) => { e.currentTarget.style.background = "#e5e7eb"; e.currentTarget.style.color = "#374151"; }}
                    onMouseLeave={(e) => { e.currentTarget.style.background = isMenuOpen ? "#e5e7eb" : "transparent"; e.currentTarget.style.color = "#9ca3af"; }}
                  >
                    <svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor">
                      <circle cx="2.5" cy="8" r="1.5" />
                      <circle cx="8" cy="8" r="1.5" />
                      <circle cx="13.5" cy="8" r="1.5" />
                    </svg>
                  </button>
                </div>

                {/* 드롭다운 메뉴 - portal로 overflow 영역 밖에 렌더링 */}
                {isMenuOpen && createPortal(
                  <div
                    onMouseDown={(e) => e.stopPropagation()}
                    style={{
                      position: "fixed",
                      top: menuPos.top,
                      left: menuPos.left,
                      zIndex: 9999,
                      background: "#ffffff",
                      border: "1px solid #e5e7eb",
                      borderRadius: "8px",
                      boxShadow: "0 8px 24px rgba(0,0,0,0.10), 0 2px 6px rgba(0,0,0,0.06)",
                      minWidth: "130px",
                      padding: "4px",
                    }}
                  >
                    <button
                      onClick={(e) => handleRenameStart(e, session)}
                      style={{
                        width: "100%",
                        padding: "7px 10px",
                        background: "none",
                        border: "none",
                        borderRadius: "6px",
                        cursor: "pointer",
                        textAlign: "left",
                        fontSize: "13px",
                        color: "#374151",
                        fontFamily: "inherit",
                        display: "flex",
                        alignItems: "center",
                        gap: "8px",
                        fontWeight: "500",
                      }}
                      onMouseEnter={(e) => { e.currentTarget.style.background = "#f3f4f6"; }}
                      onMouseLeave={(e) => { e.currentTarget.style.background = "none"; }}
                    >
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                        <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                      </svg>
                      이름 바꾸기
                    </button>
                    <button
                      onClick={(e) => handleDeleteSession(e, session.session_id)}
                      style={{
                        width: "100%",
                        padding: "7px 10px",
                        background: "none",
                        border: "none",
                        borderRadius: "6px",
                        cursor: "pointer",
                        textAlign: "left",
                        fontSize: "13px",
                        color: "#ef4444",
                        fontFamily: "inherit",
                        display: "flex",
                        alignItems: "center",
                        gap: "8px",
                        fontWeight: "500",
                      }}
                      onMouseEnter={(e) => { e.currentTarget.style.background = "#fef2f2"; }}
                      onMouseLeave={(e) => { e.currentTarget.style.background = "none"; }}
                    >
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="3 6 5 6 21 6" />
                        <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                        <path d="M10 11v6M14 11v6" />
                        <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
                      </svg>
                      삭제
                    </button>
                  </div>,
                  document.body
                )}
              </div>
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
