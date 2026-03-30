// pages/ExportPage.jsx
import { useState, useMemo } from "react";
import { useQaStore } from "../features/qa/store";

// ── 샘플 데이터 ────────────────────────────────────────────
const SAMPLE_TESTCASES = [
  {
    testcase_id: "TC-001", req_id: "REQ-AUTH-001", feature: "사용자 인증", priority: "HIGH",
    title: "올바른 자격증명으로 로그인 성공",
    scenario: "사용자가 올바른 이메일/비밀번호를 입력하여 로그인한다",
    api_endpoint: "/api/v1/auth/login", method: "POST",
    request_headers: '{"Content-Type": "application/json"}',
    input_data: '{"email": "test@example.com", "password": "correct"}',
    expected_status: "200",
    steps: ["로그인 페이지로 이동", "올바른 이메일 입력", "올바른 비밀번호 입력", "로그인 버튼 클릭"],
    expected_result: "200 OK와 함께 JWT 토큰 반환",
  },
  {
    testcase_id: "TC-002", req_id: "REQ-AUTH-001", feature: "사용자 인증", priority: "MEDIUM",
    title: "60분 후 토큰 만료 검증",
    scenario: "비활동 상태 60분 경과 후 토큰이 만료된다",
    api_endpoint: "/api/v1/user/profile", method: "GET",
    request_headers: '{"Authorization": "Bearer <expired_token>"}',
    input_data: "-",
    expected_status: "401",
    steps: ["유효한 토큰으로 인증", "60분 대기", "보호된 리소스 접근 시도"],
    expected_result: "401 Unauthorized 응답과 토큰 만료 메시지",
  },
  {
    testcase_id: "TC-003", req_id: "REQ-AUTH-002", feature: "사용자 인증", priority: "HIGH",
    title: "잘못된 자격증명으로 로그인 실패",
    scenario: "사용자가 잘못된 비밀번호를 입력하여 로그인 시도한다",
    api_endpoint: "/api/v1/auth/login", method: "POST",
    request_headers: '{"Content-Type": "application/json"}',
    input_data: '{"email": "test@example.com", "password": "wrong"}',
    expected_status: "401",
    steps: ["로그인 페이지로 이동", "올바른 이메일 입력", "잘못된 비밀번호 입력", "로그인 버튼 클릭"],
    expected_result: "401 오류와 함께 '인증 실패' 메시지 표시",
  },
  {
    testcase_id: "TC-004", req_id: "REQ-AUTH-002", feature: "사용자 인증", priority: "LOW",
    title: "비밀번호 재설정 이메일 발송",
    scenario: "사용자가 비밀번호 재설정을 요청한다",
    api_endpoint: "/api/v1/auth/reset-password", method: "POST",
    request_headers: '{"Content-Type": "application/json"}',
    input_data: '{"email": "test@example.com"}',
    expected_status: "200",
    steps: ["'비밀번호 찾기' 클릭", "이메일 입력", "전송 버튼 클릭", "이메일 수신함 확인"],
    expected_result: "재설정 링크가 포함된 이메일이 5분 이내 도착",
  },
  {
    testcase_id: "TC-005", req_id: "REQ-PROFILE-001", feature: "프로필 관리", priority: "MEDIUM",
    title: "만료된 토큰으로 프로필 접근 차단",
    scenario: "만료된 토큰으로 프로필 API 접근 시 차단된다",
    api_endpoint: "/api/v1/user/profile", method: "GET",
    request_headers: '{"Authorization": "Bearer <expired>"}',
    input_data: "-",
    expected_status: "401",
    steps: ["만료된 토큰 준비", "프로필 API 호출", "응답 상태 확인"],
    expected_result: "401과 함께 토큰 재발급 안내 응답",
  },
  {
    testcase_id: "TC-006", req_id: "REQ-PROFILE-001", feature: "프로필 관리", priority: "LOW",
    title: "사용자 프로필 정보 수정",
    scenario: "인증된 사용자가 자신의 프로필을 수정한다",
    api_endpoint: "/api/v1/user/profile", method: "PUT",
    request_headers: '{"Authorization": "Bearer <valid>", "Content-Type": "application/json"}',
    input_data: '{"name": "홍길동", "phone": "010-0000-0000"}',
    expected_status: "200",
    steps: ["프로필 설정 페이지 이동", "이름 수정", "저장 클릭", "변경사항 확인"],
    expected_result: "200과 함께 수정된 프로필 정보 반환",
  },
];

const METHOD_COLORS = {
  GET:    { bg: "#eff6ff", color: "#1d4ed8" },
  POST:   { bg: "#f0fdf4", color: "#15803d" },
  PUT:    { bg: "#fffbeb", color: "#b45309" },
  PATCH:  { bg: "#fdf4ff", color: "#9333ea" },
  DELETE: { bg: "#fef2f2", color: "#dc2626" },
};
const STATUS_COLORS = {
  "200": { bg: "#d1fae5", color: "#065f46" },
  "201": { bg: "#d1fae5", color: "#065f46" },
  "400": { bg: "#fef3c7", color: "#92400e" },
  "401": { bg: "#fee2e2", color: "#991b1b" },
  "403": { bg: "#fee2e2", color: "#991b1b" },
  "404": { bg: "#f3f4f6", color: "#374151" },
  "500": { bg: "#fee2e2", color: "#991b1b" },
};
// ── 아이콘 ────────────────────────────────────────────────
function DownloadIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="7 10 12 15 17 10" />
      <line x1="12" y1="15" x2="12" y2="3" />
    </svg>
  );
}
function ChevronDownIcon({ size = 14, rotated }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
      style={{ transition: "transform 0.2s", transform: rotated ? "rotate(180deg)" : "rotate(0deg)", flexShrink: 0 }}>
      <polyline points="6 9 12 15 18 9" />
    </svg>
  );
}
function CheckboxIcon({ checked, indeterminate }) {
  if (indeterminate) return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <rect x="0.5" y="0.5" width="15" height="15" rx="3.5" fill="#3b82f6" stroke="#3b82f6" />
      <line x1="4" y1="8" x2="12" y2="8" stroke="white" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
  if (checked) return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <rect x="0.5" y="0.5" width="15" height="15" rx="3.5" fill="#3b82f6" stroke="#3b82f6" />
      <path d="M3.5 8l3 3 6-6" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
      <rect x="0.5" y="0.5" width="15" height="15" rx="3.5" fill="white" stroke="#d1d5db" />
    </svg>
  );
}

// ── 테이블 셀 ─────────────────────────────────────────────
function TruncatedCell({ text, maxW = 120 }) {
  const [hovered, setHovered] = useState(false);
  const [pos, setPos] = useState({ x: 0, y: 0 });
  const str = typeof text === "string" ? text : JSON.stringify(text);

  const handleMouseEnter = (e) => {
    if (str.length > 30) {
      setPos({ x: e.clientX, y: e.clientY });
      setHovered(true);
    }
  };
  return (
    <div
      style={{ maxWidth: maxW, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", cursor: str.length > 30 ? "help" : "default" }}
      onMouseEnter={handleMouseEnter}
      onMouseMove={(e) => setPos({ x: e.clientX, y: e.clientY })}
      onMouseLeave={() => setHovered(false)}
    >
      {str}
      {hovered && (
        <div style={{
          position: "fixed", left: pos.x + 12, top: pos.y + 12, zIndex: 9999,
          background: "#111827", color: "#f9fafb", fontSize: 12, padding: "8px 12px",
          borderRadius: 8, maxWidth: 320, lineHeight: 1.6, whiteSpace: "pre-wrap",
          wordBreak: "break-word", boxShadow: "0 4px 16px rgba(0,0,0,0.3)",
          pointerEvents: "none",
        }}>
          {str}
        </div>
      )}
    </div>
  );
}

// ── 요구사항 아이템 (왼쪽 사이드바) ─────────────────────────
function RequirementItem({ reqId, testcases, selectedIds, onToggleReq, onToggleTc, expanded, onToggleExpand }) {
  const reqTcIds = testcases.map((tc) => tc.testcase_id);
  const selectedCount = reqTcIds.filter((id) => selectedIds.has(id)).length;
  const allSelected = selectedCount === reqTcIds.length;
  const someSelected = selectedCount > 0 && !allSelected;

  return (
    <div style={{ borderBottom: "1px solid #f3f4f6" }}>
      {/* 요구사항 헤더 */}
      <div style={{
        display: "flex", alignItems: "center", gap: 8,
        padding: "10px 14px", cursor: "pointer",
        background: someSelected || allSelected ? "#eff6ff" : "#fff",
        transition: "background 0.15s",
      }}>
        <button
          onClick={(e) => { e.stopPropagation(); onToggleReq(reqId, reqTcIds); }}
          style={{ background: "none", border: "none", cursor: "pointer", padding: 0, display: "flex", flexShrink: 0 }}
        >
          <CheckboxIcon checked={allSelected} indeterminate={someSelected} />
        </button>
        <div
          style={{ flex: 1, minWidth: 0, display: "flex", alignItems: "center", gap: 6 }}
          onClick={() => onToggleExpand(reqId)}
        >
          <span style={{
            fontSize: 12, fontWeight: 700, color: "#111827",
            overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", flex: 1,
          }}>{reqId}</span>
          <span style={{
            fontSize: 11, padding: "1px 7px", borderRadius: 10,
            background: allSelected ? "#dbeafe" : "#f3f4f6",
            color: allSelected ? "#1d4ed8" : "#6b7280", fontWeight: 500, flexShrink: 0,
          }}>
            {selectedCount}/{reqTcIds.length}
          </span>
          <ChevronDownIcon rotated={expanded} />
        </div>
      </div>

      {/* 테스트케이스 목록 */}
      {expanded && (
        <div style={{ background: "#f9fafb" }}>
          {testcases.map((tc) => {
            const isSelected = selectedIds.has(tc.testcase_id);
            return (
              <div
                key={tc.testcase_id}
                onClick={() => onToggleTc(tc.testcase_id)}
                style={{
                  display: "flex", alignItems: "flex-start", gap: 8,
                  padding: "8px 14px 8px 30px",
                  background: isSelected ? "#eff6ff" : "transparent",
                  cursor: "pointer", borderTop: "1px solid #f3f4f6",
                  transition: "background 0.1s",
                }}
              >
                <button
                  onClick={(e) => { e.stopPropagation(); onToggleTc(tc.testcase_id); }}
                  style={{ background: "none", border: "none", cursor: "pointer", padding: 0, display: "flex", flexShrink: 0, marginTop: 1 }}
                >
                  <CheckboxIcon checked={isSelected} />
                </button>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ marginBottom: 3 }}>
                    <span style={{ fontSize: 11, color: "#6b7280", fontWeight: 500 }}>
                      {tc.testcase_id}
                    </span>
                  </div>
                  <div style={{ fontSize: 12, color: "#374151", lineHeight: 1.4,
                    overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {tc.title}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ── 메인 ──────────────────────────────────────────────────
export default function ExportPage() {
  const { testcases: storeTc } = useQaStore();
  const rawTc = storeTc.length > 0 ? storeTc : SAMPLE_TESTCASES;

  // 요구사항별 그룹핑
  const grouped = useMemo(() => {
    const map = {};
    rawTc.forEach((tc) => {
      const reqId = tc.req_id || "REQ-UNKNOWN";
      if (!map[reqId]) map[reqId] = [];
      map[reqId].push(tc);
    });
    return map;
  }, [rawTc]);

  const allTcIds = rawTc.map((tc) => tc.testcase_id);

  const [selectedIds, setSelectedIds] = useState(new Set(allTcIds));
  const [expandedReqs, setExpandedReqs] = useState(new Set());

  const selectedTcs = useMemo(() => {
    return rawTc.filter((tc) => selectedIds.has(tc.testcase_id));
  }, [rawTc, selectedIds]);

  // 전체 선택/해제
  const allSelected = allTcIds.every((id) => selectedIds.has(id));
  const someSelected = allTcIds.some((id) => selectedIds.has(id)) && !allSelected;

  const toggleAll = () => {
    setSelectedIds(allSelected ? new Set() : new Set(allTcIds));
  };

  // 요구사항 단위 토글
  const toggleReq = (reqId, tcIds) => {
    const allReqSelected = tcIds.every((id) => selectedIds.has(id));
    setSelectedIds((prev) => {
      const next = new Set(prev);
      tcIds.forEach((id) => allReqSelected ? next.delete(id) : next.add(id));
      return next;
    });
  };

  // 개별 TC 토글
  const toggleTc = (tcId) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      next.has(tcId) ? next.delete(tcId) : next.add(tcId);
      return next;
    });
  };

  // 요구사항 접기/펼치기
  const toggleExpand = (reqId) => {
    setExpandedReqs((prev) => {
      const next = new Set(prev);
      next.has(reqId) ? next.delete(reqId) : next.add(reqId);
      return next;
    });
  };

  // CSV 내보내기 (Excel 호환)
  const exportToExcel = (tcList, filename = "testcases.csv") => {
    const headers = [
      "요구사항 ID", "테스트케이스 ID", "기능", "제목", "시나리오",
      "API 엔드포인트", "메서드", "요청 헤더", "입력 데이터",
      "예상 상태코드", "테스트 단계", "예상 결과",
    ];
    const rows = tcList.map((tc) => [
      tc.req_id || "",
      tc.testcase_id || "",
      tc.feature || "",
      tc.title || "",
      tc.scenario || tc.description || "",
      tc.api_endpoint || "",
      tc.method || "",
      tc.request_headers || "",
      tc.input_data || "",
      tc.expected_status || "",
      Array.isArray(tc.steps) ? tc.steps.map((s, i) => `${i + 1}. ${typeof s === "string" ? s : s.action || JSON.stringify(s)}`).join(" | ") : "",
      typeof tc.expected_result === "string" ? tc.expected_result : JSON.stringify(tc.expected_result || ""),
    ]);
    const csv = [headers, ...rows]
      .map((row) => row.map((cell) => `"${String(cell).replace(/"/g, '""')}"`).join(","))
      .join("\r\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const COLS = [
    { key: "req_id",           label: "Requirement ID",  w: 130 },
    { key: "testcase_id",      label: "TestCase ID",     w: 110 },
    { key: "feature",          label: "Feature",         w: 100 },
    { key: "title",            label: "Title",           w: 160 },
    { key: "scenario",         label: "Scenario",        w: 160 },
    { key: "api_endpoint",     label: "API Endpoint",    w: 160 },
    { key: "method",           label: "Method",          w: 80  },
    { key: "request_headers",  label: "Request Headers", w: 140 },
    { key: "input_data",       label: "Input Data",      w: 140 },
    { key: "expected_status",  label: "Expected Status", w: 110 },
    { key: "steps",            label: "Test Steps",      w: 200 },
    { key: "expected_result",  label: "Expected Result", w: 200 },
  ];

  return (
    <div style={{
      display: "flex", height: "100%", overflow: "hidden",
      fontFamily: "'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      background: "#f9fafb",
    }}>
      <style>{`
        .req-item:hover { background: #f9fafb !important; }
        .tc-row:hover { background: #f0f9ff !important; }
        .export-btn:hover { opacity: 0.9; }
      `}</style>

      {/* ── 왼쪽: 요구사항 목록 ── */}
      <div style={{
        width: 280, minWidth: 280, height: "100%",
        borderRight: "1px solid #e5e7eb", background: "#fff",
        display: "flex", flexDirection: "column", overflow: "hidden",
      }}>
        {/* 사이드바 헤더 */}
        <div style={{ padding: "18px 16px 12px", borderBottom: "1px solid #e5e7eb", flexShrink: 0 }}>
          <div style={{ fontSize: 14, fontWeight: 700, color: "#111827", marginBottom: 2 }}>요구사항 목록</div>
          <div style={{ fontSize: 12, color: "#9ca3af" }}>
            {Object.keys(grouped).length}개 요구사항 · {rawTc.length}개 테스트케이스
          </div>
          {/* 전체 선택 */}
          <div style={{
            display: "flex", alignItems: "center", gap: 8, marginTop: 10,
            padding: "8px 10px", background: "#f9fafb", borderRadius: 8, cursor: "pointer",
          }} onClick={toggleAll}>
            <CheckboxIcon checked={allSelected} indeterminate={someSelected} />
            <span style={{ fontSize: 12, fontWeight: 600, color: "#374151" }}>전체 선택</span>
            <span style={{ fontSize: 11, color: "#9ca3af", marginLeft: "auto" }}>
              {selectedIds.size}/{rawTc.length}
            </span>
          </div>
        </div>

        {/* 요구사항 목록 스크롤 */}
        <div style={{ flex: 1, overflowY: "auto" }}>
          {Object.entries(grouped).map(([reqId, tcs]) => (
            <RequirementItem
              key={reqId}
              reqId={reqId}
              testcases={tcs}
              selectedIds={selectedIds}
              onToggleReq={toggleReq}
              onToggleTc={toggleTc}
              expanded={expandedReqs.has(reqId)}
              onToggleExpand={toggleExpand}
            />
          ))}
        </div>
      </div>

      {/* ── 오른쪽: 미리보기 ── */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", minWidth: 0 }}>

        {/* 미리보기 헤더 */}
        <div style={{
          padding: "18px 24px 14px", borderBottom: "1px solid #e5e7eb",
          background: "#fff", flexShrink: 0,
          display: "flex", alignItems: "center", justifyContent: "space-between",
        }}>
          <div>
            <div style={{ fontSize: 15, fontWeight: 700, color: "#111827" }}>테스트케이스 미리보기</div>
            <div style={{ fontSize: 12, color: "#9ca3af", marginTop: 2 }}>
              총 {selectedTcs.length}개의 테스트케이스
            </div>
          </div>
          <button
            onClick={() => exportToExcel(SAMPLE_TESTCASES, "sample_testcases.csv")}
            style={{
              display: "flex", alignItems: "center", gap: 6,
              padding: "8px 14px", background: "#fff",
              border: "1px solid #e5e7eb", borderRadius: 8,
              fontSize: 13, color: "#374151", cursor: "pointer", fontFamily: "inherit",
              fontWeight: 500,
            }}
          >
            <DownloadIcon size={14} />
            샘플 다운로드
          </button>
        </div>

        {/* 테이블 영역 */}
        <div style={{ flex: 1, overflow: "auto" }}>
          {selectedTcs.length === 0 ? (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "100%", color: "#9ca3af" }}>
              <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" style={{ marginBottom: 12, opacity: 0.4 }}>
                <rect x="3" y="3" width="18" height="18" rx="3" />
                <path d="M8 12h8M12 8v8" />
              </svg>
              <div style={{ fontSize: 14 }}>선택된 테스트케이스가 없습니다</div>
              <div style={{ fontSize: 12, marginTop: 4 }}>왼쪽에서 요구사항 또는 테스트케이스를 선택하세요</div>
            </div>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, tableLayout: "fixed" }}>
              <colgroup>
                {COLS.map((col) => <col key={col.key} style={{ width: col.w }} />)}
              </colgroup>
              <thead style={{ position: "sticky", top: 0, zIndex: 1 }}>
                <tr style={{ background: "#f9fafb" }}>
                  {COLS.map((col) => (
                    <th key={col.key} style={{
                      padding: "10px 14px", textAlign: "left",
                      fontSize: 11, fontWeight: 600, color: "#6b7280",
                      letterSpacing: "0.04em", textTransform: "uppercase",
                      borderBottom: "1px solid #e5e7eb",
                      whiteSpace: "nowrap", overflow: "hidden",
                    }}>
                      {col.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {selectedTcs.map((tc, idx) => {
                  const method = tc.method || "";
                  const methodStyle = METHOD_COLORS[method] || { bg: "#f3f4f6", color: "#374151" };
                  const statusStyle = STATUS_COLORS[tc.expected_status] || { bg: "#f3f4f6", color: "#374151" };
                  const stepsStr = Array.isArray(tc.steps)
                    ? tc.steps.map((s, i) => `${i + 1}. ${typeof s === "string" ? s : s.action || ""}`)
                      .join(" · ")
                    : "";

                  return (
                    <tr
                      key={tc.testcase_id}
                      className="tc-row"
                      style={{
                        background: idx % 2 === 0 ? "#fff" : "#fafafa",
                        borderBottom: "1px solid #f3f4f6",
                        transition: "background 0.1s",
                      }}
                    >
                      <td style={{ padding: "12px 14px", color: "#374151" }}>
                        <TruncatedCell text={tc.req_id || ""} maxW={110} />
                      </td>
                      <td style={{ padding: "12px 14px" }}>
                        <span style={{ fontSize: 12, fontWeight: 600, color: "#3b82f6" }}>
                          {tc.testcase_id}
                        </span>
                      </td>
                      <td style={{ padding: "12px 14px", color: "#374151" }}>
                        <TruncatedCell text={tc.feature || ""} maxW={90} />
                      </td>
                      <td style={{ padding: "12px 14px", color: "#111827", fontWeight: 500 }}>
                        <TruncatedCell text={tc.title || ""} maxW={148} />
                      </td>
                      <td style={{ padding: "12px 14px", color: "#6b7280" }}>
                        <TruncatedCell text={tc.scenario || tc.description || ""} maxW={148} />
                      </td>
                      <td style={{ padding: "12px 14px", color: "#374151", fontFamily: "monospace", fontSize: 11 }}>
                        <TruncatedCell text={tc.api_endpoint || ""} maxW={148} />
                      </td>
                      <td style={{ padding: "12px 14px" }}>
                        {method && (
                          <span style={{
                            display: "inline-block",
                            padding: "2px 8px", borderRadius: 6, fontSize: 11, fontWeight: 700,
                            background: methodStyle.bg, color: methodStyle.color,
                            letterSpacing: "0.03em",
                          }}>
                            {method}
                          </span>
                        )}
                      </td>
                      <td style={{ padding: "12px 14px", color: "#6b7280", fontFamily: "monospace", fontSize: 11 }}>
                        <TruncatedCell text={tc.request_headers || ""} maxW={128} />
                      </td>
                      <td style={{ padding: "12px 14px", color: "#6b7280", fontFamily: "monospace", fontSize: 11 }}>
                        <TruncatedCell text={tc.input_data || ""} maxW={128} />
                      </td>
                      <td style={{ padding: "12px 14px" }}>
                        {tc.expected_status && (
                          <span style={{
                            display: "inline-block",
                            padding: "2px 10px", borderRadius: 6, fontSize: 12, fontWeight: 700,
                            background: statusStyle.bg, color: statusStyle.color,
                          }}>
                            {tc.expected_status}
                          </span>
                        )}
                      </td>
                      <td style={{ padding: "12px 14px", color: "#6b7280" }}>
                        <TruncatedCell text={stepsStr} maxW={188} />
                      </td>
                      <td style={{ padding: "12px 14px", color: "#6b7280" }}>
                        <TruncatedCell
                          text={typeof tc.expected_result === "string" ? tc.expected_result : JSON.stringify(tc.expected_result || "")}
                          maxW={188}
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>

        {/* 하단 바 */}
        <div style={{
          padding: "14px 24px", borderTop: "1px solid #e5e7eb",
          background: "#fff", flexShrink: 0,
          display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 10,
        }}>
          <span style={{ fontSize: 12, color: "#9ca3af", marginRight: "auto" }}>
            {selectedIds.size}개 선택됨 · {selectedTcs.length}개 표시
          </span>
          <button
            className="export-btn"
            onClick={() => exportToExcel(selectedTcs, "testcases_export.csv")}
            disabled={selectedTcs.length === 0}
            style={{
              display: "flex", alignItems: "center", gap: 8,
              padding: "9px 20px", border: "none", borderRadius: 8,
              background: selectedTcs.length > 0
                ? "linear-gradient(135deg, #10b981 0%, #059669 100%)"
                : "#e5e7eb",
              color: selectedTcs.length > 0 ? "#fff" : "#9ca3af",
              fontSize: 13, fontWeight: 600,
              cursor: selectedTcs.length > 0 ? "pointer" : "default",
              fontFamily: "inherit", transition: "opacity 0.15s",
            }}
          >
            <DownloadIcon size={15} />
            전체 내보내기 (Excel)
          </button>
        </div>
      </div>
    </div>
  );
}
