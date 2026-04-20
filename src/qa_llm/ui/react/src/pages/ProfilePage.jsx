import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useQaStore } from "../features/qa/store";
import { fetchProfiles, createProfile, updateProfile, deleteProfile } from "../features/qa/api";

const COLOR_PALETTE = [
  "#EFA927", "#4CAF82", "#E0944A", "#378ADD",
  "#D4537E", "#5C9A3E", "#7C6FE0", "#5A4FC8",
  "#2E9E68", "#D85A30", "#8B5CF6", "#0EA5E9",
];

const FONT = "'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif";

function SparkleIcon() {
  return (
    <svg width={28} height={28} viewBox="0 0 24 24" fill="white">
      <path d="M12 1 L13.8 9.5 L22 12 L13.8 14.5 L12 23 L10.2 14.5 L2 12 L10.2 9.5 Z" />
    </svg>
  );
}

function ProfileModal({ title, confirmLabel, initialName, initialColor, count, onConfirm, onCancel }) {
  const [color, setColor] = useState(initialColor || COLOR_PALETTE[0]);
  const [name, setName] = useState(initialName || "");

  return (
    <div
      style={{
        position: "fixed", inset: 0,
        background: "rgba(0,0,0,0.28)",
        display: "flex", alignItems: "center", justifyContent: "center",
        zIndex: 999,
      }}
      onClick={onCancel}
    >
      <div
        style={{
          background: "#fff", borderRadius: 20,
          padding: "28px 28px 24px", width: 320,
          boxShadow: "0 12px 48px rgba(0,0,0,0.15)",
          fontFamily: FONT,
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <p style={{ margin: "0 0 20px", fontSize: 17, fontWeight: 700, color: "#1a1a1a" }}>
          {title}
        </p>

        <div style={{ display: "flex", justifyContent: "center", marginBottom: 20 }}>
          <div style={{
            width: 82, height: 82, borderRadius: 22,
            background: "#fff", padding: 11, boxSizing: "border-box",
            boxShadow: "0 2px 12px rgba(0,0,0,0.10)",
          }}>
            <div style={{
              width: "100%", height: "100%",
              borderRadius: 13, background: color,
              transition: "background 0.15s",
            }} />
          </div>
        </div>

        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="프로필 이름을 입력해주세요"
          maxLength={12}
          style={{
            width: "100%", boxSizing: "border-box",
            padding: "10px 14px", marginBottom: 16,
            border: "1.5px solid #e5e5e5", borderRadius: 10,
            fontSize: 14, color: "#1a1a1a", outline: "none",
            fontFamily: "inherit",
          }}
          onFocus={(e) => { e.target.style.borderColor = "#7C6FE0"; }}
          onBlur={(e) => { e.target.style.borderColor = "#e5e5e5"; }}
        />

        <div style={{
          display: "grid", gridTemplateColumns: "repeat(6,1fr)",
          gap: 8, marginBottom: 24,
        }}>
          {COLOR_PALETTE.map((c) => (
            <button
              key={c}
              onClick={() => setColor(c)}
              style={{
                width: 36, height: 36, borderRadius: 10,
                background: c, border: "none", cursor: "pointer",
                outline: color === c ? "3px solid #7C6FE0" : "3px solid transparent",
                outlineOffset: 2, transition: "outline 0.1s",
              }}
            />
          ))}
        </div>

        <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
          <button
            onClick={onCancel}
            style={{
              padding: "9px 20px", borderRadius: 10,
              border: "1.5px solid #e5e5e5", background: "#fff",
              color: "#666", fontSize: 14, fontWeight: 500, cursor: "pointer",
              fontFamily: "inherit",
            }}
          >
            취소
          </button>
          <button
            onClick={() => onConfirm(color, name.trim() || (count != null ? `QA ${count + 1}` : initialName))}
            style={{
              padding: "9px 22px", borderRadius: 10,
              border: "none", background: "#7C6FE0",
              color: "#fff", fontSize: 14, fontWeight: 600, cursor: "pointer",
              fontFamily: "inherit",
            }}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

function DeleteModal({ profileName, onConfirm, onCancel }) {
  return (
    <div
      style={{
        position: "fixed", inset: 0,
        background: "rgba(0,0,0,0.28)",
        display: "flex", alignItems: "center", justifyContent: "center",
        zIndex: 999,
      }}
      onClick={onCancel}
    >
      <div
        style={{
          background: "#fff", borderRadius: 20,
          padding: "28px 28px 24px", width: 300,
          boxShadow: "0 12px 48px rgba(0,0,0,0.15)",
          fontFamily: FONT,
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <p style={{ margin: "0 0 10px", fontSize: 17, fontWeight: 700, color: "#1a1a1a" }}>
          프로필 삭제
        </p>
        <p style={{ margin: "0 0 24px", fontSize: 14, color: "#555", lineHeight: 1.6 }}>
          <strong>{profileName}</strong> 프로필을 삭제할까요?<br />
          이 작업은 되돌릴 수 없습니다.
        </p>
        <div style={{ display: "flex", gap: 8, justifyContent: "flex-end" }}>
          <button
            onClick={onCancel}
            style={{
              padding: "9px 20px", borderRadius: 10,
              border: "1.5px solid #e5e5e5", background: "#fff",
              color: "#666", fontSize: 14, fontWeight: 500, cursor: "pointer",
              fontFamily: "inherit",
            }}
          >
            취소
          </button>
          <button
            onClick={onConfirm}
            style={{
              padding: "9px 22px", borderRadius: 10,
              border: "none", background: "#EF4444",
              color: "#fff", fontSize: 14, fontWeight: 600, cursor: "pointer",
              fontFamily: "inherit",
            }}
          >
            삭제
          </button>
        </div>
      </div>
    </div>
  );
}

export default function ProfilePage() {
  const navigate = useNavigate();
  const setProfile = useQaStore((s) => s.setProfile);

  const [profiles, setProfiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState(null);
  const [manageMode, setManageMode] = useState(false);

  const [addModal, setAddModal] = useState(false);
  const [editTarget, setEditTarget] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);

  useEffect(() => {
    fetchProfiles()
      .then((data) => {
        const withColor = (data.profiles || []).map((p, i) => ({
          ...p,
          color: p.color || COLOR_PALETTE[i % COLOR_PALETTE.length],
        }));
        setProfiles(withColor);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const selectedProfile = profiles.find((p) => p.profile_id === selectedId);

  const handleEnter = () => {
    if (!selectedProfile) return;
    setProfile({ id: selectedProfile.profile_id, name: selectedProfile.name });
    navigate("/generate");
  };

  const handleConfirmAdd = async (color, name) => {
    try {
      const newProfile = await createProfile(name);
      setProfiles((prev) => [...prev, { ...newProfile, color }]);
    } catch (e) {
      alert(e.message);
    }
    setAddModal(false);
  };

  const handleConfirmEdit = async (color, name) => {
    try {
      await updateProfile(editTarget.profile_id, name);
      setProfiles((prev) =>
        prev.map((p) =>
          p.profile_id === editTarget.profile_id ? { ...p, name, color } : p
        )
      );
    } catch (e) {
      alert(e.message);
    }
    setEditTarget(null);
  };

  const handleConfirmDelete = async () => {
    try {
      await deleteProfile(deleteTarget.profile_id);
      setProfiles((prev) => prev.filter((p) => p.profile_id !== deleteTarget.profile_id));
      if (selectedId === deleteTarget.profile_id) setSelectedId(null);
    } catch (e) {
      alert(e.message);
    }
    setDeleteTarget(null);
  };

  return (
    <div style={{
      width: "100vw", height: "100vh",
      background: "#F2F2F7",
      display: "flex", flexDirection: "column",
      alignItems: "center", justifyContent: "center",
      overflow: "auto",
      fontFamily: FONT,
    }}>

      {/* 브랜드 */}
      <div style={{
        display: "flex", flexDirection: "column",
        alignItems: "center", marginBottom: 48,
      }}>
        <div style={{
          width: 62, height: 62, borderRadius: "50%",
          background: "#7C6FE0",
          display: "flex", alignItems: "center", justifyContent: "center",
          marginBottom: 16,
          boxShadow: "0 4px 20px rgba(124,111,224,0.30)",
        }}>
          <SparkleIcon />
        </div>
        <p style={{ margin: "0 0 6px", fontSize: 22, fontWeight: 700, color: "#1a1a1a" }}>
          {manageMode ? "프로필 관리" : "QA-LLM"}
        </p>
        <p style={{ margin: 0, fontSize: 14, color: "#ABABAB" }}>
          {manageMode ? "편집하거나 삭제할 프로필을 선택하세요" : "프로필을 선택하세요"}
        </p>
      </div>

      {/* 프로필 카드 목록 */}
      <div style={{
        display: "flex", flexDirection: "row",
        alignItems: "flex-start", justifyContent: "center",
        gap: 20, flexWrap: "wrap",
        marginBottom: 44,
        padding: "0 24px",
      }}>
        {loading ? (
          <p style={{ color: "#ABABAB", fontSize: 14 }}>불러오는 중...</p>
        ) : profiles.map((p) => {
          const isSelected = selectedId === p.profile_id;
          return (
            <div
              key={p.profile_id}
              style={{
                display: "flex", flexDirection: "column",
                alignItems: "center", gap: 10,
              }}
            >
              {/* 카드 + 뱃지 wrapper — relative 기준점 */}
              <div style={{ position: "relative" }}>
                {/* 흰 카드 */}
                <div
                  onClick={() => manageMode ? setEditTarget(p) : setSelectedId(p.profile_id)}
                  style={{
                    width: 88, height: 88,
                    borderRadius: 22,
                    background: "#fff",
                    padding: 12,
                    boxSizing: "border-box",
                    boxShadow: isSelected && !manageMode
                      ? "0 0 0 2.5px #7C6FE0, 0 4px 16px rgba(124,111,224,0.15)"
                      : "0 2px 10px rgba(0,0,0,0.08)",
                    transform: isSelected && !manageMode ? "translateY(-2px)" : "none",
                    transition: "all 0.18s ease",
                    cursor: "pointer",
                    position: "relative",
                  }}
                >
                  {/* 컬러 아바타 */}
                  <div style={{
                    width: "100%", height: "100%",
                    borderRadius: 13,
                    background: p.color,
                  }} />

                  {/* 관리 모드: 연필 뱃지 (흰 원) */}
                  {manageMode && (
                    <div style={{
                      position: "absolute", inset: 0,
                      display: "flex", alignItems: "center", justifyContent: "center",
                      pointerEvents: "none",
                    }}>
                      <div style={{
                        width: 30, height: 30, borderRadius: "50%",
                        background: "rgba(255,255,255,0.88)",
                        display: "flex", alignItems: "center", justifyContent: "center",
                        boxShadow: "0 1px 4px rgba(0,0,0,0.15)",
                      }}>
                        <svg width={15} height={15} viewBox="0 0 24 24" fill="none" stroke="#555" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
                          <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                          <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                        </svg>
                      </div>
                    </div>
                  )}
                </div>

                {/* 관리 모드: 삭제 뱃지 — 카드 div 기준 top-right */}
                {manageMode && (
                  <button
                    onClick={() => setDeleteTarget(p)}
                    style={{
                      position: "absolute", top: -7, right: -7,
                      width: 22, height: 22, borderRadius: "50%",
                      background: "#EF4444", border: "2.5px solid #F2F2F7",
                      color: "#fff", fontSize: 11, fontWeight: 700,
                      display: "flex", alignItems: "center", justifyContent: "center",
                      cursor: "pointer", lineHeight: 1, padding: 0,
                      zIndex: 2,
                    }}
                  >
                    ✕
                  </button>
                )}
              </div>

              <span style={{
                fontSize: 13,
                color: isSelected && !manageMode ? "#5A4FC8" : "#888",
                fontWeight: isSelected && !manageMode ? 600 : 400,
                transition: "all 0.15s",
              }}>
                {p.name}
              </span>
            </div>
          );
        })}

        {/* 새 프로필 — 관리 모드에서만 표시 */}
        {manageMode && <button
          onClick={() => setAddModal(true)}
          style={{
            display: "flex", flexDirection: "column",
            alignItems: "center", gap: 10,
            background: "none", border: "none",
            padding: 0, cursor: "pointer",
          }}
        >
          <div style={{
            width: 88, height: 88,
            borderRadius: 22,
            background: "#FAFAFA",
            border: "2px dashed #D8D8D8",
            display: "flex", alignItems: "center", justifyContent: "center",
            transition: "all 0.18s ease",
          }}>
            <span style={{ fontSize: 30, color: "#C8C8C8", lineHeight: 1 }}>+</span>
          </div>
          <span style={{ fontSize: 13, color: "#C0C0C0" }}>새 프로필</span>
        </button>}
      </div>

      {/* 하단 버튼 */}
      {manageMode ? (
        <button
          onClick={() => setManageMode(false)}
          style={{
            padding: "13px 56px",
            borderRadius: 14,
            border: "none",
            background: "#7C6FE0",
            color: "#fff",
            fontSize: 15,
            fontWeight: 700,
            cursor: "pointer",
            boxShadow: "0 4px 16px rgba(124,111,224,0.3)",
            fontFamily: FONT,
          }}
        >
          완료
        </button>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 14 }}>
          <button
            onClick={handleEnter}
            disabled={!selectedProfile}
            style={{
              padding: "13px 56px",
              borderRadius: 14,
              border: "none",
              background: selectedProfile ? "#7C6FE0" : "#D5D0F5",
              color: "#fff",
              fontSize: 15,
              fontWeight: 700,
              letterSpacing: "0.02em",
              cursor: selectedProfile ? "pointer" : "not-allowed",
              transition: "background 0.2s",
              boxShadow: selectedProfile ? "0 4px 16px rgba(124,111,224,0.3)" : "none",
              fontFamily: FONT,
            }}
          >
            시작하기
          </button>
          <button
            onClick={() => setManageMode(true)}
            style={{
              background: "none", border: "none",
              color: "#ABABAB", fontSize: 13,
              cursor: "pointer", padding: "4px 8px",
              textDecoration: "underline",
              fontFamily: FONT,
            }}
          >
            프로필 관리
          </button>
        </div>
      )}

      {addModal && (
        <ProfileModal
          title="새 프로필 추가"
          confirmLabel="추가"
          count={profiles.length}
          onConfirm={handleConfirmAdd}
          onCancel={() => setAddModal(false)}
        />
      )}

      {editTarget && (
        <ProfileModal
          title="프로필 수정"
          confirmLabel="저장"
          initialName={editTarget.name}
          initialColor={editTarget.color}
          onConfirm={handleConfirmEdit}
          onCancel={() => setEditTarget(null)}
        />
      )}

      {deleteTarget && (
        <DeleteModal
          profileName={deleteTarget.name}
          onConfirm={handleConfirmDelete}
          onCancel={() => setDeleteTarget(null)}
        />
      )}
    </div>
  );
}
