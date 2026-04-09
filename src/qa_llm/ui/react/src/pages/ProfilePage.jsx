import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useQaStore } from "../features/qa/store";
import { fetchProfiles, createProfile } from "../features/qa/api";

const COLOR_PALETTE = [
  "#EFA927", "#4CAF82", "#E0944A", "#378ADD",
  "#D4537E", "#5C9A3E","#7C6FE0" , "#5A4FC8",
  "#2E9E68", "#D85A30", "#8B5CF6", "#0EA5E9",
];

function SparkleIcon() {
  // 4-pointed star: outer radius 10, inner radius 3.5 → slim elegant arms
  return (
    <svg width={28} height={28} viewBox="0 0 24 24" fill="white">
      <path d="M12 1 L13.8 9.5 L22 12 L13.8 14.5 L12 23 L10.2 14.5 L2 12 L10.2 9.5 Z" />
    </svg>
  );
}

function AddModal({ onConfirm, onCancel, count }) {
  const [color, setColor] = useState(COLOR_PALETTE[0]);
  const [name, setName] = useState("");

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
          fontFamily: "'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <p style={{ margin: "0 0 20px", fontSize: 17, fontWeight: 700, color: "#1a1a1a" }}>
          새 프로필 추가
        </p>

        {/* 미리보기 */}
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

        {/* 이름 입력 */}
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

        {/* 색상 팔레트 */}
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
            }}
          >
            취소
          </button>
          <button
            onClick={() => onConfirm(color, name.trim() || `QA ${count + 1}`)}
            style={{
              padding: "9px 22px", borderRadius: 10,
              border: "none", background: "#7C6FE0",
              color: "#fff", fontSize: 14, fontWeight: 600, cursor: "pointer",
            }}
          >
            추가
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
  const [showAddModal, setShowAddModal] = useState(false);

  useEffect(() => {
    fetchProfiles()
      .then((data) => {
        const withColor = (data.profiles || []).map((p, i) => ({
          ...p,
          color: COLOR_PALETTE[i % COLOR_PALETTE.length],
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
      setProfiles((prev) => [
        ...prev,
        { ...newProfile, color },
      ]);
    } catch (e) {
      alert(e.message);
    }
    setShowAddModal(false);
  };

  return (
    <div style={{
      width: "100vw", height: "100vh",
      background: "#F2F2F7",
      display: "flex", flexDirection: "column",
      alignItems: "center", justifyContent: "center",
      overflow: "auto",
      fontFamily: "'Pretendard', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif",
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
          QA-LLM
        </p>
        <p style={{ margin: 0, fontSize: 14, color: "#ABABAB" }}>
          프로필을 선택하세요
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
            <button
              key={p.profile_id}
              onClick={() => setSelectedId(p.profile_id)}
              style={{
                display: "flex", flexDirection: "column",
                alignItems: "center", gap: 10,
                background: "none", border: "none",
                padding: 0, cursor: "pointer",
              }}
            >
              {/* 흰 카드 */}
              <div style={{
                width: 88, height: 88,
                borderRadius: 22,
                background: "#fff",
                padding: 12,
                boxSizing: "border-box",
                boxShadow: isSelected
                  ? "0 0 0 2.5px #7C6FE0, 0 4px 16px rgba(124,111,224,0.15)"
                  : "0 2px 10px rgba(0,0,0,0.08)",
                transform: isSelected ? "translateY(-2px)" : "none",
                transition: "all 0.18s ease",
              }}>
                {/* 컬러 아바타 */}
                <div style={{
                  width: "100%", height: "100%",
                  borderRadius: 13,
                  background: p.color,
                }} />
              </div>
              <span style={{
                fontSize: 13,
                color: isSelected ? "#5A4FC8" : "#888",
                fontWeight: isSelected ? 600 : 400,
                transition: "all 0.15s",
              }}>
                {p.name}
              </span>
            </button>
          );
        })}

        {/* 새 프로필 */}
        <button
          onClick={() => setShowAddModal(true)}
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
        </button>
      </div>

      {/* 시작하기 */}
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
        }}
      >
        시작하기
      </button>

      {showAddModal && (
        <AddModal
          count={profiles.length}
          onConfirm={handleConfirmAdd}
          onCancel={() => setShowAddModal(false)}
        />
      )}
    </div>
  );
}
