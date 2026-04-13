import { useState, useMemo, useEffect } from "react";
import { useOutletContext, useNavigate } from "react-router-dom";
import { useQaStore } from "../features/qa/store";

// ── 샘플 데이터 (스토어가 비어있을 때) ────────────────────
const SAMPLE_TESTCASES = [
  {
    testcase_id: "TC-001",
    req_id: "REQ-001",
    priority: "HIGH",
    title: "OAuth 2.0 인증 흐름 검증",
    description: "OAuth 2.0 인증 코드 흐름을 통한 사용자 인증 성공 여부를 테스트합니다.",
    preconditions: "시스템에 사용자 계정이 존재하고, OAuth 제공자가 설정되어 있어야 합니다.",
    test_steps: [
      "로그인 페이지로 이동합니다.",
      "'OAuth로 로그인' 버튼을 클릭합니다.",
      "OAuth 제공자 페이지에서 유효한 자격증명을 입력합니다.",
      "권한 요청이 나타나면 허가합니다.",
      "애플리케이션으로 리디렉션되는지 확인합니다.",
    ],
    expected_result: "사용자가 성공적으로 인증되고 유효한 액세스 토큰과 함께 대시보드로 리디렉션됩니다.",
  },
  {
    testcase_id: "TC-002",
    req_id: "REQ-001",
    priority: "HIGH",
    title: "60분 후 토큰 만료 검증",
    description: "비활동 상태로 60분 경과 시 인증 토큰이 만료되는지 테스트합니다.",
    preconditions: "사용자가 유효한 토큰으로 인증된 상태이어야 합니다.",
    test_steps: [
      "인증 후 액세스 토큰을 획득합니다.",
      "토큰 발급 시각을 기록합니다.",
      "60분 동안 활동 없이 대기합니다.",
      "보호된 리소스에 접근을 시도합니다.",
    ],
    expected_result: "토큰이 만료되어 사용자가 재인증 페이지로 리디렉션됩니다.",
  },
  {
    testcase_id: "TC-003",
    req_id: "REQ-002",
    priority: "MEDIUM",
    title: "잘못된 자격증명 오류 처리",
    description: "잘못된 사용자명 또는 비밀번호 입력 시 적절한 오류 메시지를 표시하는지 확인합니다.",
    preconditions: "로그인 페이지에 접근 가능한 상태이어야 합니다.",
    test_steps: [
      "로그인 페이지로 이동합니다.",
      "잘못된 사용자명을 입력합니다.",
      "잘못된 비밀번호를 입력합니다.",
      "로그인 버튼을 클릭합니다.",
      "화면에 표시되는 메시지를 확인합니다.",
    ],
    expected_result: "인증 실패 오류 메시지가 표시되고, 보안상의 이유로 구체적인 실패 원인은 노출되지 않습니다.",
  },
  {
    testcase_id: "TC-004",
    req_id: "REQ-002",
    priority: "LOW",
    title: "비밀번호 재설정 이메일 발송",
    description: "비밀번호 분실 시 이메일로 재설정 링크가 정상 발송되는지 확인합니다.",
    preconditions: "등록된 이메일 계정이 존재해야 합니다.",
    test_steps: [
      "로그인 페이지에서 '비밀번호 찾기'를 클릭합니다.",
      "등록된 이메일 주소를 입력합니다.",
      "전송 버튼을 클릭합니다.",
      "이메일 수신함을 확인합니다.",
    ],
    expected_result: "비밀번호 재설정 링크가 포함된 이메일이 5분 이내에 도착합니다.",
  },
  {
    testcase_id: "TC-005",
    req_id: "REQ-003",
    priority: "MEDIUM",
    title: "사용자 프로필 정보 수정",
    description: "로그인된 사용자가 자신의 프로필 정보를 수정할 수 있는지 확인합니다.",
    preconditions: "사용자가 로그인된 상태이어야 합니다.",
    test_steps: [
      "프로필 설정 페이지로 이동합니다.",
      "이름 필드를 수정합니다.",
      "저장 버튼을 클릭합니다.",
      "페이지를 새로고침 후 변경사항을 확인합니다.",
    ],
    expected_result: "수정된 프로필 정보가 저장되고 화면에 반영됩니다.",
  },
];

// ── 우선순위 설정 ──────────────────────────────────────────
const PRIORITY_CONFIG = {
  HIGH:   { label: "높음", bg: "#fee2e2", color: "#dc2626" },
  MEDIUM: { label: "보통", bg: "#fef3c7", color: "#d97706" },
  LOW:    { label: "낮음", bg: "#d1fae5", color: "#059669" },
};


// ── 스텝 정규화 ────────────────────────────────────────────
function normalizeStep(step) {
  if (typeof step === "string") return step;
  if (step && step.action) return step.action;
  return JSON.stringify(step);
}

// ── 필드 레이블 ────────────────────────────────────────────
function FieldLabel({ children }) {
  return (
    <div style={{
      fontSize: "10px", fontWeight: "600", color: "#9ca3af",
      textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "3px",
    }}>
      {children}
    </div>
  );
}

const editTextareaStyle = {
  width: "100%", boxSizing: "border-box",
  fontSize: "12px", color: "#374151",
  border: "none", borderRadius: "6px",
  backgroundColor: "#f3f4f6", padding: "7px 9px",
  marginBottom: "10px", outline: "none",
  fontFamily: "inherit", resize: "vertical",
  lineHeight: "1.6", minHeight: "52px",
};

// ── 테스트케이스 카드 ──────────────────────────────────────
function TestCaseCard({ tc, globalIndex, onUpdate, onDelete }) {
  const [isEditing, setIsEditing] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [draft, setDraft] = useState({
    ...tc,
    test_steps: (tc.test_steps || []).map(normalizeStep),
  });

  const ps = PRIORITY_CONFIG[tc.priority] || { label: tc.priority, bg: "#f3f4f6", color: "#6b7280" };

  const handleSave = () => { onUpdate(globalIndex, { ...draft }); setIsEditing(false); };
  const handleCancel = () => { setDraft({ ...tc, test_steps: (tc.test_steps || []).map(normalizeStep) }); setIsEditing(false); };
  const handleStepChange = (i, value) =>
    setDraft((d) => ({ ...d, test_steps: d.test_steps.map((s, idx) => (idx === i ? value : s)) }));
  const handleAddStep = () =>
    setDraft((d) => ({ ...d, test_steps: [...(d.test_steps || []), ""] }));
  const handleRemoveStep = (i) =>
    setDraft((d) => ({ ...d, test_steps: d.test_steps.filter((_, idx) => idx !== i) }));

  const badgeRow = (
    <div style={{ display: "flex", alignItems: "center", gap: "5px", flexWrap: "wrap" }}>
      <span style={{
        fontSize: "10px", fontWeight: "600", padding: "1px 7px",
        borderRadius: "4px", border: "1px solid #e5e7eb",
        color: "#374151", backgroundColor: "#f9fafb",
      }}>
        {tc.testcase_id}
      </span>
    </div>
  );

  // ── 편집 모드 ──────────────────────────────────────────
  if (isEditing) {
    return (
      <div style={{
        background: "#fff", border: "1px solid #3b82f6",
        borderRadius: "8px", padding: "14px 16px", marginBottom: "10px",
        boxShadow: "0 0 0 3px rgba(59,130,246,0.08)",
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "10px" }}>
          {badgeRow}
          <div style={{ display: "flex", gap: "6px", flexShrink: 0 }}>
            <button
              onClick={handleSave}
              style={{
                background: "#3b82f6", border: "none", cursor: "pointer",
                borderRadius: "6px", padding: "5px 10px",
                color: "#fff", fontSize: "11px", fontWeight: "600",
                display: "flex", alignItems: "center", gap: "4px",
                fontFamily: "inherit",
              }}
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <polyline points="20 6 9 17 4 12" />
              </svg>
              저장
            </button>
            <button
              onClick={() => setShowDeleteConfirm(true)}
              style={{
                background: "#ef4444", border: "none", cursor: "pointer",
                borderRadius: "6px", padding: "5px 10px",
                color: "#fff", fontSize: "11px", fontWeight: "600",
                display: "flex", alignItems: "center", gap: "4px",
                fontFamily: "inherit",
              }}
            >
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <polyline points="3 6 5 6 21 6" />
                <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                <path d="M10 11v6M14 11v6" />
                <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
              </svg>
              삭제
            </button>
          </div>
        </div>

        {/* 삭제 확인 팝업 */}
        {showDeleteConfirm && (
          <div style={{
            position: "fixed", inset: 0, zIndex: 1000,
            backgroundColor: "rgba(0,0,0,0.35)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}
            onClick={() => setShowDeleteConfirm(false)}
          >
            <div style={{
              background: "#fff", borderRadius: "12px",
              padding: "24px 24px 20px", width: "300px",
              boxShadow: "0 8px 32px rgba(0,0,0,0.18)",
            }}
              onClick={(e) => e.stopPropagation()}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "10px" }}>
                <div style={{
                  width: "32px", height: "32px", borderRadius: "50%",
                  backgroundColor: "#fee2e2", flexShrink: 0,
                  display: "flex", alignItems: "center", justifyContent: "center",
                }}>
                  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#ef4444" strokeWidth="2.5">
                    <polyline points="3 6 5 6 21 6" />
                    <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                    <path d="M10 11v6M14 11v6" />
                    <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
                  </svg>
                </div>
                <div style={{ fontSize: "14px", fontWeight: "700", color: "#111827" }}>
                  테스트케이스 삭제
                </div>
              </div>
              <p style={{ fontSize: "13px", color: "#6b7280", margin: "0 0 20px", lineHeight: "1.6" }}>
                <strong style={{ color: "#111827" }}>{tc.testcase_id}</strong>를 삭제하시겠습니까?<br />
                삭제 후에는 복구할 수 없습니다.
              </p>
              <div style={{ display: "flex", gap: "8px", justifyContent: "flex-end" }}>
                <button
                  onClick={() => setShowDeleteConfirm(false)}
                  style={{
                    padding: "7px 16px", borderRadius: "7px",
                    border: "1px solid #e5e7eb", background: "#fff",
                    fontSize: "12px", fontWeight: "600", color: "#374151",
                    cursor: "pointer", fontFamily: "inherit",
                  }}
                >
                  취소
                </button>
                <button
                  onClick={() => { setShowDeleteConfirm(false); onDelete(globalIndex); }}
                  style={{
                    padding: "7px 16px", borderRadius: "7px",
                    border: "none", background: "#ef4444",
                    fontSize: "12px", fontWeight: "600", color: "#fff",
                    cursor: "pointer", fontFamily: "inherit",
                  }}
                >
                  삭제
                </button>
              </div>
            </div>
          </div>
        )}

        <input
          value={draft.title || ""}
          onChange={(e) => setDraft((d) => ({ ...d, title: e.target.value }))}
          style={{
            width: "100%", boxSizing: "border-box",
            fontSize: "13px", fontWeight: "700", color: "#111827",
            border: "none", borderRadius: "6px",
            backgroundColor: "#f3f4f6", padding: "7px 9px",
            marginBottom: "10px", outline: "none", fontFamily: "inherit",
          }}
        />

        <FieldLabel>설명</FieldLabel>
        <textarea value={draft.description || ""} rows={2}
          onChange={(e) => setDraft((d) => ({ ...d, description: e.target.value }))}
          style={editTextareaStyle} />

        <FieldLabel>사전 조건</FieldLabel>
        <textarea value={draft.preconditions || ""} rows={2}
          onChange={(e) => setDraft((d) => ({ ...d, preconditions: e.target.value }))}
          style={editTextareaStyle} />

        <FieldLabel>테스트 단계</FieldLabel>
        <div style={{ marginBottom: "10px" }}>
          {(draft.test_steps || []).map((step, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: "6px", marginBottom: "5px" }}>
              <span style={{
                flexShrink: 0, width: "18px", fontSize: "11px",
                color: "#9ca3af", fontWeight: "600", textAlign: "right",
              }}>{i + 1}.</span>
              <input
                value={step}
                onChange={(e) => handleStepChange(i, e.target.value)}
                style={{
                  flex: 1, boxSizing: "border-box",
                  fontSize: "12px", color: "#374151",
                  border: "none", borderRadius: "5px",
                  backgroundColor: "#f3f4f6", padding: "5px 9px",
                  outline: "none", fontFamily: "inherit", height: "30px",
                }}
              />
              <button onClick={() => handleRemoveStep(i)}
                style={{
                  flexShrink: 0, background: "none", border: "none",
                  cursor: "pointer", padding: "3px", color: "#d1d5db",
                  borderRadius: "4px", display: "flex", alignItems: "center",
                }}
                onMouseEnter={(e) => (e.currentTarget.style.color = "#dc2626")}
                onMouseLeave={(e) => (e.currentTarget.style.color = "#d1d5db")}
              >
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>
          ))}
          <button onClick={handleAddStep}
            style={{
              display: "flex", alignItems: "center", gap: "4px",
              background: "none", border: "1px dashed #d1d5db",
              borderRadius: "5px", padding: "4px 10px",
              cursor: "pointer", color: "#9ca3af", fontSize: "11px",
              fontFamily: "inherit", marginTop: "2px",
            }}
            onMouseEnter={(e) => { e.currentTarget.style.borderColor = "#3b82f6"; e.currentTarget.style.color = "#3b82f6"; }}
            onMouseLeave={(e) => { e.currentTarget.style.borderColor = "#d1d5db"; e.currentTarget.style.color = "#9ca3af"; }}
          >
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
              <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            단계 추가
          </button>
        </div>

        <FieldLabel>기대 결과</FieldLabel>
        <textarea value={draft.expected_result || ""} rows={2}
          onChange={(e) => setDraft((d) => ({ ...d, expected_result: e.target.value }))}
          style={{ ...editTextareaStyle, marginBottom: "10px" }} />

        <div style={{ display: "flex", justifyContent: "flex-end" }}>
          <button onClick={handleCancel}
            style={{
              background: "none", border: "1px solid #e5e7eb",
              borderRadius: "5px", padding: "5px 12px",
              cursor: "pointer", color: "#6b7280",
              fontSize: "11px", fontFamily: "inherit",
            }}
          >취소</button>
        </div>
      </div>
    );
  }

  // ── 보기 모드 ──────────────────────────────────────────
  const displaySteps = (tc.test_steps || []).map(normalizeStep);

  return (
    <div style={{
      background: "#fff", border: "1px solid #e5e7eb",
      borderRadius: "8px", padding: "14px 16px", marginBottom: "10px",
      transition: "box-shadow 0.15s",
    }}
      onMouseEnter={(e) => (e.currentTarget.style.boxShadow = "0 2px 6px rgba(0,0,0,0.06)")}
      onMouseLeave={(e) => (e.currentTarget.style.boxShadow = "none")}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "8px" }}>
        {badgeRow}
        <button onClick={() => setIsEditing(true)}
          style={{
            background: "#eff6ff", border: "1px solid #bfdbfe",
            cursor: "pointer", borderRadius: "6px", padding: "5px 10px",
            color: "#2563eb", display: "flex", alignItems: "center", gap: "5px",
            flexShrink: 0, fontSize: "12px", fontWeight: "600",
            transition: "background 0.15s, border-color 0.15s", fontFamily: "inherit",
          }}
          onMouseEnter={(e) => { e.currentTarget.style.background = "#dbeafe"; e.currentTarget.style.borderColor = "#93c5fd"; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = "#eff6ff"; e.currentTarget.style.borderColor = "#bfdbfe"; }}
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
          </svg>
          수정
        </button>
      </div>

      <div style={{ fontSize: "13px", fontWeight: "700", color: "#111827", marginBottom: "10px" }}>
        {tc.title || tc.testcase_id}
      </div>

      {tc.description && (
        <div style={{ marginBottom: "8px" }}>
          <FieldLabel>설명</FieldLabel>
          <p style={{ margin: 0, fontSize: "12px", color: "#374151", lineHeight: "1.6" }}>{tc.description}</p>
        </div>
      )}

      {tc.preconditions && (
        <div style={{ marginBottom: "8px" }}>
          <FieldLabel>사전 조건</FieldLabel>
          <p style={{ margin: 0, fontSize: "12px", color: "#374151", lineHeight: "1.6" }}>{tc.preconditions}</p>
        </div>
      )}

      {displaySteps.length > 0 && (
        <div style={{ marginBottom: "8px" }}>
          <FieldLabel>테스트 단계</FieldLabel>
          <ol style={{ margin: 0, paddingLeft: "16px", fontSize: "12px", color: "#374151", lineHeight: "1.7" }}>
            {displaySteps.map((step, i) => <li key={i}>{step}</li>)}
          </ol>
        </div>
      )}

      {tc.expected_result && (
        <div style={{ borderTop: "1px solid #f3f4f6", paddingTop: "8px" }}>
          <FieldLabel>기대 결과</FieldLabel>
          <p style={{ margin: 0, fontSize: "12px", color: "#059669", lineHeight: "1.6" }}>
            {typeof tc.expected_result === "string" ? tc.expected_result : JSON.stringify(tc.expected_result)}
          </p>
        </div>
      )}
    </div>
  );
}

// ── 메인 페이지 ────────────────────────────────────────────
export default function ReviewPage() {
  const { isMobile } = useOutletContext();
  const {
      testcases: storeTestcases,
      setTestcases: setStoreTestcases,
      fetchTestcasesBySession,
      activeSessionId,
    } = useQaStore();
  const navigate = useNavigate();

  useEffect(() => {
    if (activeSessionId) {
      fetchTestcasesBySession(activeSessionId);
    }
  }, [activeSessionId]);

  // 활성 세션이 있으면 샘플 데이터 대신 빈 배열 사용 (실제 데이터 로딩 대기)
  const rawTestcases =
    storeTestcases.length > 0
      ? storeTestcases
      : activeSessionId
      ? []
      : SAMPLE_TESTCASES;

  const [testcases, setTestcases] = useState(() =>
    rawTestcases.map((tc, i) => ({
      req_id: `REQ-${String(Math.floor(i / 2) + 1).padStart(3, "0")}`,
      preconditions: "",
      ...tc,
      test_steps: (tc.test_steps || []).map(normalizeStep),
    }))
  );


    useEffect(() => {
      setTestcases(
        storeTestcases.map((tc, i) => ({
          req_id: `REQ-${String(Math.floor(i / 2) + 1).padStart(3, "0")}`,
          preconditions: "",
          ...tc,
          test_steps: (tc.test_steps || []).map(normalizeStep),
        }))
      );
    }, [storeTestcases]);


  // 요구사항별 그룹
  const reqGroups = useMemo(() => {
    const map = {};
    testcases.forEach((tc) => {
      const key = tc.req_id || "미분류";
      if (!map[key]) map[key] = [];
      map[key].push(tc);
    });
    return map;
  }, [testcases]);

  const reqIds = useMemo(() => Object.keys(reqGroups), [reqGroups]);
  const [selectedReq, setSelectedReq] = useState(() => reqIds[0] || null);
  const [checkedReqs, setCheckedReqs] = useState(() => new Set());

  const allReqsChecked = reqIds.length > 0 && checkedReqs.size === reqIds.length;
  const someReqsChecked = checkedReqs.size > 0 && !allReqsChecked;

  const toggleReqCheck = (reqId, e) => {
    e.stopPropagation();
    setCheckedReqs((prev) => {
      const next = new Set(prev);
      if (next.has(reqId)) next.delete(reqId); else next.add(reqId);
      return next;
    });
  };

  const toggleAllReqs = () => {
    setCheckedReqs(allReqsChecked ? new Set() : new Set(reqIds));
  };

  const handleComplete = () => {
    const selected = Array.from(checkedReqs).flatMap((reqId) => reqGroups[reqId] || []);
    setStoreTestcases(selected);
    navigate("/export");
  };

  const handleUpdate = (globalIndex, updated) => {
    setTestcases((tcs) => tcs.map((tc, i) => (i === globalIndex ? updated : tc)));
  };
  const handleDelete = (globalIndex) => {
    setTestcases((tcs) => tcs.filter((_, i) => i !== globalIndex));
  };

  const selectedTestcases = selectedReq ? (reqGroups[selectedReq] || []) : [];

  return (
    <div style={{
      flex: 1, display: "flex", flexDirection: "column",
      height: "100vh", overflow: "hidden",
      backgroundColor: "#f9fafb",
      fontFamily: "'Pretendard', 'Noto Sans KR', sans-serif",
    }}>
      {/* 헤더 */}
      <div style={{
        padding: isMobile ? "14px 16px" : "14px 24px",
        borderBottom: "1px solid #e5e7eb",
        backgroundColor: "#ffffff",
        display: "flex", alignItems: "center",
        justifyContent: "space-between",
        flexShrink: 0, gap: "12px",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <div style={{
            width: "34px", height: "34px",
            background: "linear-gradient(135deg, #0ea5e9, #6366f1)",
            borderRadius: "8px", display: "flex", alignItems: "center", justifyContent: "center",
            flexShrink: 0, boxShadow: "0 2px 8px rgba(99,102,241,0.3)",
          }}>
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
            </svg>
          </div>
          <div>
            <div style={{ fontSize: "14px", fontWeight: "700", color: "#111827" }}>테스트케이스 검토</div>
            <div style={{ fontSize: "11px", color: "#9ca3af", marginTop: "1px" }}>
              요구사항별 테스트케이스를 검토하고 수정하세요
            </div>
          </div>
        </div>

      </div>

      {/* 본문: 3-컬럼 레이아웃 */}
      <div style={{ flex: 1, display: "flex", overflow: "hidden" }}>

        {/* 왼쪽: 요구사항 목록 */}
        {!isMobile && (
          <div style={{
            width: "260px", flexShrink: 0,
            borderRight: "1px solid #e5e7eb",
            backgroundColor: "#ffffff",
            overflowY: "auto",
            display: "flex", flexDirection: "column",
          }}>
            {/* 헤더 */}
            <div style={{
              padding: "10px 14px 0",
              fontSize: "10px", fontWeight: "700", color: "#9ca3af",
              textTransform: "uppercase", letterSpacing: "0.06em",
            }}>
              요구사항 목록
            </div>
            {/* 전체 선택 토글 */}
            <div style={{ padding: "6px 14px 8px", borderBottom: "1px solid #f3f4f6" }}>
              <button
                onClick={toggleAllReqs}
                style={{
                  display: "flex", alignItems: "center", gap: "5px",
                  background: "none", border: "none", cursor: "pointer",
                  padding: "2px 0", borderRadius: "4px",
                  fontSize: "11px", fontWeight: "600",
                  color: allReqsChecked ? "#1d4ed8" : "#6b7280",
                  fontFamily: "inherit",
                }}
              >
                <div style={{
                  width: "14px", height: "14px", borderRadius: "3px", flexShrink: 0,
                  border: `1.5px solid ${allReqsChecked ? "#3b82f6" : someReqsChecked ? "#3b82f6" : "#d1d5db"}`,
                  backgroundColor: allReqsChecked ? "#3b82f6" : "transparent",
                  display: "flex", alignItems: "center", justifyContent: "center",
                }}>
                  {allReqsChecked && (
                    <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3">
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                  )}
                  {someReqsChecked && !allReqsChecked && (
                    <div style={{ width: "7px", height: "1.5px", backgroundColor: "#3b82f6", borderRadius: "1px" }} />
                  )}
                </div>
                {allReqsChecked ? "선택 해제" : "전체 선택"}
              </button>
            </div>
            <nav style={{ padding: "8px 8px", display: "flex", flexDirection: "column", gap: "2px" }}>
              {reqIds.map((reqId) => {
                const items = reqGroups[reqId];
                const isActive = selectedReq === reqId;
                const isChecked = checkedReqs.has(reqId);
                return (
                  <div
                    key={reqId}
                    onClick={() => setSelectedReq(reqId)}
                    style={{
                      display: "flex", alignItems: "flex-start", gap: "8px",
                      width: "100%", padding: "9px 10px", borderRadius: "7px",
                      cursor: "pointer",
                      backgroundColor: isActive ? "#eff6ff" : "transparent",
                      transition: "background 0.12s", boxSizing: "border-box",
                    }}
                    onMouseEnter={(e) => { if (!isActive) e.currentTarget.style.backgroundColor = "#f8fafc"; }}
                    onMouseLeave={(e) => { if (!isActive) e.currentTarget.style.backgroundColor = isActive ? "#eff6ff" : "transparent"; }}
                  >
                    {/* 체크박스 */}
                    <div
                      onClick={(e) => toggleReqCheck(reqId, e)}
                      style={{
                        marginTop: "2px", flexShrink: 0,
                        width: "14px", height: "14px", borderRadius: "3px",
                        border: `1.5px solid ${isChecked ? "#3b82f6" : "#d1d5db"}`,
                        backgroundColor: isChecked ? "#3b82f6" : "#fff",
                        display: "flex", alignItems: "center", justifyContent: "center",
                        cursor: "pointer",
                      }}
                    >
                      {isChecked && (
                        <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3">
                          <polyline points="20 6 9 17 4 12" />
                        </svg>
                      )}
                    </div>
                    {/* 텍스트 */}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "6px" }}>
                        <span style={{
                          fontSize: "12px", fontWeight: "700",
                          color: isActive ? "#1d4ed8" : "#374151",
                          fontFamily: "inherit", lineHeight: "1.4",
                          wordBreak: "keep-all",
                        }}>
                          {items[0]?.title?.length > 18
                            ? items[0].title.slice(0, 18) + "…"
                            : items[0]?.title || reqId}
                        </span>
                        <span style={{
                          fontSize: "10px", fontWeight: "700",
                          width: "20px", height: "20px", borderRadius: "50%",
                          backgroundColor: isActive ? "#dbeafe" : "#f3f4f6",
                          color: isActive ? "#1d4ed8" : "#6b7280",
                          flexShrink: 0,
                          display: "inline-flex", alignItems: "center", justifyContent: "center",
                        }}>
                          {items.length}
                        </span>
                      </div>
                      <div style={{ fontSize: "10px", color: "#9ca3af", marginTop: "1px", fontFamily: "inherit" }}>
                        {reqId}
                      </div>
                    </div>
                  </div>
                );
              })}
            </nav>
          </div>
        )}

        {/* 중앙: 테스트케이스 카드 목록 */}
        <div style={{
          flex: 1, overflowY: "auto",
          padding: isMobile ? "14px" : "20px 22px",
          backgroundColor: "#f9fafb",
        }}>
          {selectedReq && !isMobile && (
            <div style={{ marginBottom: "14px", display: "flex", flexDirection: "column", gap: "3px" }}>
              <span style={{ fontSize: "14px", fontWeight: "700", color: "#111827" }}>
                {selectedTestcases[0]?.title || selectedReq}
              </span>
              <span style={{ fontSize: "11px", color: "#9ca3af" }}>
                {selectedReq} · 테스트케이스 {selectedTestcases.length}개
              </span>
            </div>
          )}

          {testcases.length === 0 ? (
            <div style={{
              display: "flex", flexDirection: "column",
              alignItems: "center", justifyContent: "center",
              height: "60%", gap: "10px", color: "#9ca3af",
            }}>
              <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14 2 14 8 20 8" />
              </svg>
              <div style={{ fontSize: "13px" }}>검토할 테스트케이스가 없습니다.</div>
              <div style={{ fontSize: "11px" }}>테스트케이스 생성 페이지에서 먼저 생성해 주세요.</div>
            </div>
          ) : isMobile ? (
            testcases.map((tc, i) => (
              <TestCaseCard key={tc.testcase_id || i} tc={tc} globalIndex={i} onUpdate={handleUpdate} onDelete={handleDelete} />
            ))
          ) : (
            selectedTestcases.map((tc) => {
              const globalIndex = testcases.indexOf(tc);
              return (
                <TestCaseCard
                  key={tc.testcase_id || globalIndex}
                  tc={tc}
                  globalIndex={globalIndex}
                  onUpdate={handleUpdate}
                  onDelete={handleDelete}
                />
              );
            })
          )}
        </div>

        {/* 오른쪽: 요구사항 요약 */}
        {!isMobile && (
          <div style={{
            width: "256px", flexShrink: 0,
            borderLeft: "1px solid #e5e7eb",
            backgroundColor: "#ffffff",
            overflowY: "auto",
            display: "flex", flexDirection: "column",
          }}>
            {/* 패널 헤더 */}
            <div style={{
              padding: "10px 16px 0",
              fontSize: "10px", fontWeight: "700", color: "#9ca3af",
              textTransform: "uppercase", letterSpacing: "0.06em",
            }}>
              요구사항 요약
            </div>

            {checkedReqs.size === 0 ? (
              <div style={{
                flex: 1, display: "flex", flexDirection: "column",
                alignItems: "center", justifyContent: "center",
                gap: "6px", padding: "24px 16px", color: "#9ca3af",
              }}>
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                  <rect x="3" y="3" width="18" height="18" rx="2" />
                  <path d="M9 12l2 2 4-4" />
                </svg>
                <div style={{ fontSize: "12px", textAlign: "center", lineHeight: "1.5" }}>
                  왼쪽에서 요구사항을<br />선택하세요
                </div>
              </div>
            ) : (
              <div style={{ flex: 1, overflowY: "auto", padding: "10px 0 0" }}>
                {Array.from(checkedReqs).map((reqId, idx) => {
                  const items = reqGroups[reqId] || [];
                  return (
                    <div key={reqId}>
                      {idx > 0 && <div style={{ height: "1px", backgroundColor: "#f3f4f6", margin: "12px 0" }} />}

                      {/* 요구사항 요약 */}
                      <div style={{ padding: "0 16px 8px" }}>
                        <div style={{ fontSize: "12px", fontWeight: "700", color: "#111827", lineHeight: "1.4" }}>
                          {items[0]?.title || reqId}
                        </div>
                        <div style={{ fontSize: "10px", color: "#9ca3af", marginTop: "2px" }}>{reqId}</div>
                      </div>

                      {/* 테스트케이스 목록 */}
                      <div style={{
                        margin: "0 10px 4px",
                        backgroundColor: "#f8fafc", borderRadius: "7px",
                        padding: "6px 8px",
                      }}>
                        <div style={{
                          fontSize: "10px", fontWeight: "700", color: "#9ca3af",
                          textTransform: "uppercase", letterSpacing: "0.05em",
                          marginBottom: "6px",
                        }}>
                          테스트케이스
                        </div>
                        {items.map((tc) => (
                          <div key={tc.testcase_id} style={{ padding: "4px 2px" }}>
                            <div style={{ fontSize: "10px", fontWeight: "600", color: "#9ca3af" }}>
                              {tc.testcase_id}
                            </div>
                            <div style={{ fontSize: "11px", color: "#374151", lineHeight: "1.3", marginTop: "1px" }}>
                              {tc.title?.length > 24 ? tc.title.slice(0, 24) + "…" : tc.title}
                            </div>
                          </div>
                        ))}
                        <div style={{
                          marginTop: "6px", paddingTop: "6px",
                          borderTop: "1px solid #e5e7eb",
                          fontSize: "11px", fontWeight: "600", color: "#059669",
                        }}>
                          총 {items.length}개
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* 검토 완료 버튼 */}
            <div style={{ padding: "12px 12px 16px", borderTop: "1px solid #f3f4f6" }}>
              {checkedReqs.size > 0 && (
                <div style={{
                  fontSize: "10px", color: "#9ca3af", textAlign: "center",
                  marginBottom: "8px", lineHeight: "1.4",
                }}>
                  문서 내보내기 단계로 이동
                </div>
              )}
              <button
                onClick={checkedReqs.size > 0 ? handleComplete : undefined}
                disabled={checkedReqs.size === 0}
                style={{
                  width: "100%", padding: "9px",
                  borderRadius: "8px", border: "none",
                  background: checkedReqs.size > 0
                    ? "linear-gradient(135deg, #0ea5e9, #6366f1)"
                    : "#e5e7eb",
                  color: checkedReqs.size > 0 ? "#fff" : "#9ca3af",
                  fontSize: "12px", fontWeight: "700",
                  cursor: checkedReqs.size > 0 ? "pointer" : "not-allowed",
                  fontFamily: "inherit",
                  boxShadow: checkedReqs.size > 0 ? "0 2px 8px rgba(99,102,241,0.25)" : "none",
                  display: "flex", alignItems: "center", justifyContent: "center", gap: "5px",
                }}
              >
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <polyline points="20 6 9 17 4 12" />
                </svg>
                검토 완료
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
