// widgets/ProcessPanel.jsx
import { useState, useEffect } from "react";

function CheckCircleIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
      <polyline points="22 4 12 14.01 9 11.01" />
    </svg>
  );
}

function SpinnerIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
      style={{ animation: "spin 1s linear infinite" }}>
      <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  );
}

const PRIORITY_CONFIG = {
  HIGH:   { label: "기능 테스트",   color: "#7c3aed", bg: "#f5f3ff", border: "#ddd6fe" },
  MEDIUM: { label: "보안 테스트",   color: "#1d4ed8", bg: "#eff6ff", border: "#bfdbfe" },
  LOW:    { label: "경계값 테스트", color: "#b45309", bg: "#fffbeb", border: "#fde68a" },
};

const SCENARIO_DOT_COLORS = ["#22c55e", "#f97316", "#ef4444", "#f97316", "#3b82f6", "#8b5cf6"];

const PRIORITY_BADGE = {
  HIGH:   { bg: "#fee2e2", color: "#dc2626", label: "높음" },
  MEDIUM: { bg: "#fef3c7", color: "#d97706", label: "중간" },
  LOW:    { bg: "#d1fae5", color: "#059669", label: "정상" },
};

// 테스트케이스 미리보기 카드 (간략)
function PreviewCard({ tc, index }) {
  const badge = PRIORITY_BADGE[tc.priority] || { bg: "#f3f4f6", color: "#6b7280", label: tc.priority || "일반" };
  const steps = Array.isArray(tc.steps) ? tc.steps.slice(0, 3) : [];

  return (
    <div style={{
      background: "#fff", border: "1px solid #e5e7eb",
      borderRadius: 8, padding: "10px 14px", marginBottom: 8,
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
        <span style={{ fontSize: 11, color: "#9ca3af", fontWeight: 500 }}>
          {tc.testcase_id || `TC-${String(index + 1).padStart(3, "0")}`}
        </span>
        <span style={{
          fontSize: 11, padding: "2px 8px", borderRadius: 12,
          background: badge.bg, color: badge.color, fontWeight: 500,
        }}>{badge.label}</span>
      </div>
      <div style={{ fontSize: 13, fontWeight: 600, color: "#111827", marginBottom: 6 }}>
        {tc.title || tc.testcase_id}
      </div>
      {steps.length > 0 && (
        <ul style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: "#6b7280", lineHeight: 1.8 }}>
          {steps.map((step, i) => (
            <li key={i}>{typeof step === "string" ? step : step.action || JSON.stringify(step)}</li>
          ))}
        </ul>
      )}
      {tc.expected_result && (
        <div style={{ fontSize: 12, color: "#6b7280", marginTop: 6, borderTop: "1px solid #f3f4f6", paddingTop: 6 }}>
          <span style={{ fontWeight: 600, color: "#374151" }}>예상 결과 </span>
          {typeof tc.expected_result === "string" ? tc.expected_result : JSON.stringify(tc.expected_result)}
        </div>
      )}
    </div>
  );
}

export default function ProcessPanel({ messages, processResult, isGenerating, onGenerate }) {
  const [revealStep, setRevealStep] = useState(0);

  const testcases = processResult?.testcases || [];
  const lastUserMsg = [...messages].reverse().find((m) => m.role === "user");
  const hasUserMessages = messages.some((m) => m.role === "user");

  const status =
    isGenerating              ? "loading"
    : processResult?.error    ? "error"
    : testcases.length > 0   ? "done"
    :                           "idle";

  const statusConfig = {
    idle:    { label: "대기 중",    bg: "#f3f4f6", color: "#6b7280", icon: null },
    loading: { label: "생성 중...", bg: "#eff6ff", color: "#2563eb", icon: <SpinnerIcon /> },
    done:    { label: "생성 완료",  bg: "#d1fae5", color: "#065f46", icon: <CheckCircleIcon /> },
    error:   { label: "생성 실패",  bg: "#fee2e2", color: "#dc2626", icon: null },
  };
  const sc = statusConfig[status];

  // 생성 시작 시 revealStep 초기화
  useEffect(() => {
    if (isGenerating) {
      setRevealStep(0);
    }
  }, [isGenerating]);

  // 결과 도착 시 섹션 순차 노출
  useEffect(() => {
    if (!processResult || processResult.error || testcases.length === 0) return;

    const t1 = setTimeout(() => setRevealStep(1), 300);
    const t2 = setTimeout(() => setRevealStep(2), 800);
    const t3 = setTimeout(() => setRevealStep(3), 1300);
    const t4 = setTimeout(() => setRevealStep(4), 1800);
    return () => { clearTimeout(t1); clearTimeout(t2); clearTimeout(t3); clearTimeout(t4); };
  }, [processResult]);

  const categoryGroups = Object.entries(PRIORITY_CONFIG)
    .map(([priority, config]) => ({
      ...config,
      priority,
      items: testcases.filter((tc) => tc.priority === priority),
    }))
    .filter((g) => g.items.length > 0);

  const scenarios = testcases.slice(0, 6);
  const previewTc = testcases[0];

  const canGenerate = hasUserMessages && !isGenerating;

  return (
    <>
      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(10px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        .ps-section { animation: fadeInUp 0.4s ease; }
      `}</style>
      <div style={{
        width: "280px", minWidth: "280px", height: "100%",
        borderLeft: "1px solid #e5e7eb", background: "#fff",
        display: "flex", flexDirection: "column",
        fontFamily: "'Pretendard', 'Noto Sans KR', sans-serif",
      }}>

        {/* 헤더 */}
        <div style={{ padding: "20px 20px 14px", borderBottom: "1px solid #e5e7eb", flexShrink: 0 }}>
          <div style={{ fontSize: 15, fontWeight: 700, color: "#111827", marginBottom: 4 }}>생성 프로세스</div>
          <div style={{ fontSize: 12, color: "#9ca3af" }}>AI가 분석한 결과를 확인하세요</div>
        </div>

        {/* 스크롤 콘텐츠 */}
        <div style={{ flex: 1, overflowY: "auto", padding: "16px 20px" }}>

          {/* 생성 상태 */}
          <section style={{ marginBottom: 20 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>생성 상태</div>
            <div style={{
              display: "flex", alignItems: "center", gap: 8,
              padding: "10px 14px", background: sc.bg, borderRadius: 8,
            }}>
              {sc.icon && <span style={{ color: sc.color, display: "flex" }}>{sc.icon}</span>}
              <span style={{ fontSize: 13, fontWeight: 600, color: sc.color }}>{sc.label}</span>
            </div>
          </section>

          {/* 요구사항 요약 */}
          {revealStep >= 1 && lastUserMsg && (
            <section className="ps-section" style={{ marginBottom: 20 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>요구사항 요약</div>
              <div style={{
                background: "#f9fafb", borderRadius: 8, padding: "12px 14px",
                border: "1px solid #e5e7eb", fontSize: 12, lineHeight: 1.7,
              }}>
                {processResult?.analysis ? (
                  <>
                    {processResult.analysis.main_feature && (
                      <div style={{ marginBottom: 6 }}>
                        <span style={{ fontWeight: 600, color: "#6b7280", display: "block", marginBottom: 1 }}>주요 기능</span>
                        <span style={{ color: "#111827" }}>{processResult.analysis.main_feature}</span>
                      </div>
                    )}
                    {processResult.analysis.scope && (
                      <div style={{ marginBottom: 6 }}>
                        <span style={{ fontWeight: 600, color: "#6b7280", display: "block", marginBottom: 1 }}>범위</span>
                        <span style={{ color: "#111827" }}>{processResult.analysis.scope}</span>
                      </div>
                    )}
                    {processResult.analysis.constraints && (
                      <div>
                        <span style={{ fontWeight: 600, color: "#6b7280", display: "block", marginBottom: 1 }}>제약사항</span>
                        <span style={{ color: "#111827" }}>{processResult.analysis.constraints}</span>
                      </div>
                    )}
                  </>
                ) : (
                  <>
                    <div style={{ marginBottom: 6 }}>
                      <span style={{ fontWeight: 600, color: "#6b7280", display: "block", marginBottom: 1 }}>요구사항</span>
                      <span style={{ color: "#111827" }}>
                        {lastUserMsg.content.length > 120
                          ? lastUserMsg.content.slice(0, 120) + "..."
                          : lastUserMsg.content}
                      </span>
                    </div>
                    <div style={{ borderTop: "1px solid #e5e7eb", paddingTop: 6, marginTop: 2 }}>
                      <span style={{ fontWeight: 600, color: "#6b7280", display: "block", marginBottom: 1 }}>생성 건수</span>
                      <span style={{ color: "#111827" }}>총 {testcases.length}개 테스트케이스</span>
                    </div>
                  </>
                )}
              </div>
            </section>
          )}

          {/* 테스트 관점 */}
          {revealStep >= 2 && categoryGroups.length > 0 && (
            <section className="ps-section" style={{ marginBottom: 20 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>테스트 관점</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {categoryGroups.map((group) => (
                  <div key={group.priority} style={{
                    background: group.bg, border: `1px solid ${group.border}`,
                    borderRadius: 8, padding: "10px 14px",
                  }}>
                    <div style={{ fontSize: 12, fontWeight: 700, color: group.color, marginBottom: 6 }}>
                      {group.label}
                    </div>
                    <ul style={{ margin: 0, paddingLeft: 14, fontSize: 12, color: "#374151", lineHeight: 1.9 }}>
                      {group.items.slice(0, 3).map((tc, i) => (
                        <li key={i}>{tc.title || tc.testcase_id}</li>
                      ))}
                      {group.items.length > 3 && (
                        <li style={{ color: "#9ca3af" }}>+{group.items.length - 3}개 더...</li>
                      )}
                    </ul>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 시나리오 */}
          {revealStep >= 3 && scenarios.length > 0 && (
            <section className="ps-section" style={{ marginBottom: 20 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>시나리오</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                {scenarios.map((tc, i) => (
                  <div key={i} style={{
                    display: "flex", alignItems: "center", gap: 10,
                    background: "#f9fafb", borderRadius: 8, padding: "8px 12px",
                    border: "1px solid #e5e7eb", fontSize: 12, color: "#374151",
                  }}>
                    <span style={{
                      width: 8, height: 8, borderRadius: "50%",
                      background: SCENARIO_DOT_COLORS[i % SCENARIO_DOT_COLORS.length],
                      flexShrink: 0,
                    }} />
                    <span style={{ lineHeight: 1.5 }}>{tc.title || tc.testcase_id}</span>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 테스트케이스 미리보기 */}
          {revealStep >= 4 && previewTc && (
            <section className="ps-section" style={{ marginBottom: 12 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>테스트케이스 미리보기</div>
              <PreviewCard tc={previewTc} index={0} />
              {testcases.length > 1 && (
                <div style={{ fontSize: 11, color: "#9ca3af", textAlign: "center", marginTop: 4 }}>
                  외 {testcases.length - 1}개 더
                </div>
              )}
            </section>
          )}

          {/* 초기 안내 */}
          {!hasUserMessages && status === "idle" && (
            <div style={{ textAlign: "center", padding: "32px 0" }}>
              <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"
                style={{ marginBottom: 10, opacity: 0.3 }}>
                <path d="M12 2 C12 2 11 7 9 9 C7 11 2 12 2 12 C2 12 7 13 9 15 C11 17 12 22 12 22 C12 22 13 17 15 15 C17 13 22 12 22 12 C22 12 17 11 15 9 C13 7 12 2 12 2 Z" />
              </svg>
              <div style={{ fontSize: 12, color: "#9ca3af", lineHeight: 1.6 }}>
                요구사항을 입력한 후<br />'시나리오 및 테스트케이스 생성'<br />버튼을 눌러주세요
              </div>
            </div>
          )}

          {/* 에러 */}
          {processResult?.error && (
            <div style={{
              fontSize: 12, color: "#dc2626", background: "#fef2f2",
              border: "1px solid #fecaca", borderRadius: 8, padding: "10px 14px",
            }}>
              {processResult.error}
            </div>
          )}
        </div>

        {/* 하단 CTA */}
        <div style={{ padding: "14px 20px 20px", borderTop: "1px solid #e5e7eb", flexShrink: 0 }}>
          <button
            onClick={onGenerate}
            disabled={!canGenerate}
            style={{
              width: "100%", padding: "12px 0",
              background: canGenerate
                ? "linear-gradient(135deg, #3b82f6 0%, #6366f1 100%)"
                : "#e5e7eb",
              color: canGenerate ? "#fff" : "#9ca3af",
              border: "none", borderRadius: 10,
              fontSize: 13, fontWeight: 600,
              cursor: canGenerate ? "pointer" : "default",
              display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
              transition: "opacity 0.15s",
              fontFamily: "inherit",
            }}
          >
            {isGenerating ? <SpinnerIcon /> : <SendIcon />}
            시나리오 및 테스트케이스 생성
          </button>
        </div>
      </div>
    </>
  );
}
