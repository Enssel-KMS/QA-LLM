// widgets/ProcessPanel.jsx
import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";

function CheckCircleIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
      <polyline points="22 4 12 14.01 9 11.01" />
    </svg>
  );
}

function SpinnerIcon({ size = 14 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
      style={{ animation: "spin 1s linear infinite", flexShrink: 0 }}>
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

// 단계 정의
const STEPS = [
  { key: "summary",    label: "요구사항 분석" },
  { key: "scenarios",  label: "시나리오 생성" },
  { key: "testcases",  label: "테스트케이스 생성" },
];

function getStepIndex(processResult, isGenerating) {
  if (!processResult) return -1;
  if (processResult.done) return 3; // 완료
  if (!isGenerating) return -1;
  if (!processResult.summary) return 0;
  if (!processResult.scenarios) return 1;
  return 2;
}

function StepIndicator({ processResult, isGenerating }) {
  const currentIdx = getStepIndex(processResult, isGenerating);
  const isDone = processResult?.done;
  const totalScenarios = processResult?.scenarios?.length ?? 0;
  const doneTestcases = processResult?.testcases?.length ?? 0;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      {STEPS.map((step, i) => {
        const done = isDone || i < currentIdx;
        const active = !isDone && i === currentIdx;

        let labelExtra = "";
        if (step.key === "testcases" && active && totalScenarios > 0) {
          labelExtra = ` (${doneTestcases}/${totalScenarios})`;
        }

        return (
          <div key={step.key} style={{
            display: "flex", alignItems: "center", gap: 8,
            padding: "7px 10px", borderRadius: 8,
            background: done ? "#d1fae5" : active ? "#eff6ff" : "#f9fafb",
            border: `1px solid ${done ? "#6ee7b7" : active ? "#bfdbfe" : "#e5e7eb"}`,
            transition: "all 0.3s ease",
          }}>
            <span style={{
              width: 20, height: 20, borderRadius: "50%",
              display: "flex", alignItems: "center", justifyContent: "center",
              flexShrink: 0,
              background: done ? "#10b981" : active ? "#3b82f6" : "#e5e7eb",
              color: "#fff",
            }}>
              {done ? (
                <svg width="11" height="11" viewBox="0 0 12 12" fill="none">
                  <path d="M2 6l3 3 5-5" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              ) : active ? (
                <SpinnerIcon size={11} />
              ) : (
                <span style={{ fontSize: 10, fontWeight: 700, color: "#9ca3af" }}>{i + 1}</span>
              )}
            </span>
            <span style={{
              fontSize: 12, fontWeight: active ? 600 : 500,
              color: done ? "#065f46" : active ? "#1d4ed8" : "#9ca3af",
            }}>
              {step.label}{labelExtra}
            </span>
          </div>
        );
      })}
    </div>
  );
}

// 테스트케이스 미리보기 카드
function PreviewCard({ tc, index, isNew }) {
  const steps = Array.isArray(tc.test_steps) ? tc.test_steps.slice(0, 3) : [];

  return (
    <div className={isNew ? "ps-fadein" : ""} style={{
      background: "#fff", border: "1px solid #e5e7eb",
      borderRadius: 8, padding: "10px 14px", marginBottom: 8,
    }}>
      <div style={{ marginBottom: 6 }}>
        <span style={{ fontSize: 11, color: "#9ca3af", fontWeight: 500 }}>
          {tc.testcase_id || `TC-${String(index + 1).padStart(3, "0")}`}
        </span>
      </div>
      <div style={{ fontSize: 13, fontWeight: 600, color: "#111827", marginBottom: 6 }}>
        {tc.title || tc.testcase_id}
      </div>
      {steps.length > 0 && (
        <ol style={{ margin: 0, paddingLeft: 16, fontSize: 12, color: "#6b7280", lineHeight: 1.8 }}>
          {steps.map((step, i) => (
            <li key={i}>{typeof step === "string" ? step : step.action || JSON.stringify(step)}</li>
          ))}
        </ol>
      )}
      {tc.expected_result && (
        <div style={{ fontSize: 12, color: "#6b7280", marginTop: 6, borderTop: "1px solid #f3f4f6", paddingTop: 6 }}>
          <span style={{ fontWeight: 600, color: "#374151" }}>예상 결과</span>
          {(() => {
            const items = Array.isArray(tc.expected_result)
              ? tc.expected_result
              : (() => {
                  try { return JSON.parse(tc.expected_result); } catch { return [tc.expected_result]; }
                })();
            return (
              <ol style={{ margin: "4px 0 0", paddingLeft: 18, lineHeight: 1.6 }}>
                {items.map((item, idx) => (
                  <li key={idx} style={{ marginBottom: 2 }}>{item}</li>
                ))}
              </ol>
            );
          })()}
        </div>
      )}
    </div>
  );
}

export default function ProcessPanel({ messages, processResult, isGenerating, onGenerate }) {
  const navigate = useNavigate();
  const testcases = processResult?.testcases || [];
  const hasUserMessages = messages.some((m) => m.role === "user");
  const prevTcLenRef = useRef(0);

  useEffect(() => {
    prevTcLenRef.current = testcases.length;
  });

  const isDone = processResult?.done;
  const hasError = !!processResult?.error;
  const hasWarning = processResult?.hasWarning;
  const warningMessage = processResult?.warningMessage;

  const status =
    isGenerating             ? "loading"
    : hasError               ? "error"
    : isDone && hasWarning   ? "done_warning"
    : isDone                 ? "done"
    :                          "idle";

  const statusConfig = {
    idle:         { label: "대기 중",          bg: "#f3f4f6", color: "#6b7280", icon: null },
    loading:      { label: "생성 중...",        bg: "#eff6ff", color: "#2563eb", icon: <SpinnerIcon size={16} /> },
    done:         { label: "생성 완료",         bg: "#d1fae5", color: "#065f46", icon: <CheckCircleIcon /> },
    done_warning: { label: "생성 완료 (검토 필요)", bg: "#fef3c7", color: "#d97706", icon: <CheckCircleIcon /> },
    error:        { label: "생성 실패",         bg: "#fee2e2", color: "#dc2626", icon: null },
  };
  const sc = statusConfig[status];

  const categoryGroups = Object.entries(PRIORITY_CONFIG)
    .map(([priority, config]) => ({
      ...config,
      priority,
      items: testcases.filter((tc) => tc.priority === priority),
    }))
    .filter((g) => g.items.length > 0);

  const scenarios = processResult?.scenarios || [];
  const canGenerate = hasUserMessages && !isGenerating;

  return (
    <>
      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(8px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        .ps-section { animation: fadeInUp 0.35s ease; }
        .ps-fadein  { animation: fadeInUp 0.3s ease; }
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
          <section style={{ marginBottom: 16 }}>
            <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>생성 상태</div>
            <div style={{
              display: "flex", alignItems: "center", gap: 8,
              padding: "10px 14px", background: sc.bg, borderRadius: 8,
            }}>
              {sc.icon && <span style={{ color: sc.color, display: "flex" }}>{sc.icon}</span>}
              <span style={{ fontSize: 13, fontWeight: 600, color: sc.color }}>{sc.label}</span>
            </div>
          </section>

          {/* 진행 단계 (생성 중 또는 완료 시) */}
          {(isGenerating || isDone) && processResult && (
            <section className="ps-section" style={{ marginBottom: 16 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>진행 단계</div>
              <StepIndicator processResult={processResult} isGenerating={isGenerating} />
            </section>
          )}

          {/* 요구사항 요약 (summary 도착 시) */}
          {processResult?.summary && (
            <section className="ps-section" style={{ marginBottom: 16 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>요구사항 분석</div>
              <div style={{
                background: "#eef2ff", border: "1px solid #c7d2fe",
                borderRadius: 8, padding: "12px 14px",
                fontSize: 12, lineHeight: 1.7, color: "#3730a3",
              }}>
                {processResult.summary}
              </div>
            </section>
          )}

          {/* 시나리오 목록 (scenarios 도착 시) */}
          {scenarios.length > 0 && (
            <section className="ps-section" style={{ marginBottom: 16 }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8 }}>
                시나리오 ({scenarios.length}개)
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
                {scenarios.slice(0, 6).map((sc, i) => (
                  <div key={i} style={{
                    display: "flex", alignItems: "center", gap: 8,
                    background: "#f9fafb", borderRadius: 8, padding: "7px 10px",
                    border: "1px solid #e5e7eb", fontSize: 12, color: "#374151",
                  }}>
                    <span style={{
                      width: 8, height: 8, borderRadius: "50%", flexShrink: 0,
                      background: SCENARIO_DOT_COLORS[i % SCENARIO_DOT_COLORS.length],
                    }} />
                    <span style={{ lineHeight: 1.5 }}>
                      {sc.title || sc.scenario_id || `시나리오 ${i + 1}`}
                    </span>
                  </div>
                ))}
                {scenarios.length > 6 && (
                  <div style={{ fontSize: 11, color: "#9ca3af", textAlign: "center", paddingTop: 2 }}>
                    외 {scenarios.length - 6}개 더
                  </div>
                )}
              </div>
            </section>
          )}

          {/* 테스트케이스 (하나씩 추가) */}
          {testcases.length > 0 && (
            <section style={{ marginBottom: 12 }}>
              <div style={{
                fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 8,
                display: "flex", alignItems: "center", gap: 6,
              }}>
                테스트케이스
                <span style={{
                  fontSize: 11, padding: "1px 7px", borderRadius: 10,
                  background: isDone ? "#d1fae5" : "#eff6ff",
                  color: isDone ? "#065f46" : "#2563eb",
                  fontWeight: 500,
                }}>
                  {testcases.length}{scenarios.length > 0 && !isDone ? `/${scenarios.length}` : ""}
                </span>
                {isGenerating && !isDone && <SpinnerIcon size={12} />}
              </div>

              {/* 테스트 관점 분류 */}
              {categoryGroups.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: 7, marginBottom: 10 }}>
                  {categoryGroups.map((group) => (
                    <div key={group.priority} style={{
                      background: group.bg, border: `1px solid ${group.border}`,
                      borderRadius: 8, padding: "9px 12px",
                    }}>
                      <div style={{ fontSize: 12, fontWeight: 700, color: group.color, marginBottom: 5 }}>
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
              )}

              {/* 최근 생성된 테스트케이스 미리보기 */}
              <div style={{ fontSize: 11, fontWeight: 600, color: "#9ca3af", marginBottom: 6 }}>최근 생성</div>
              {testcases.slice(-2).map((tc, i) => {
                const absIdx = testcases.length - (testcases.slice(-2).length) + i;
                const isNew = absIdx >= prevTcLenRef.current;
                return <PreviewCard key={absIdx} tc={tc} index={absIdx} isNew={isNew} />;
              })}
              {testcases.length > 2 && (
                <div style={{ fontSize: 11, color: "#9ca3af", textAlign: "center", marginTop: 2 }}>
                  외 {testcases.length - 2}개 더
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
          {hasError && (
            <div style={{
              fontSize: 12, color: "#dc2626", background: "#fef2f2",
              border: "1px solid #fecaca", borderRadius: 8, padding: "10px 14px",
            }}>
              {processResult.error}
            </div>
          )}

          {/* 검증 경고 */}
          {isDone && hasWarning && warningMessage && (
            <div style={{
              fontSize: 12, color: "#92400e", background: "#fef3c7",
              border: "1px solid #fcd34d", borderRadius: 8, padding: "10px 14px",
              lineHeight: 1.6,
            }}>
              ⚠️ {warningMessage}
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
            {isGenerating ? <SpinnerIcon size={16} /> : <SendIcon />}
            시나리오 및 테스트케이스 생성
          </button>
          <button
            onClick={() => navigate("/review")}
            style={{
              width: "100%", padding: "10px 0", marginTop: 8,
              background: "#fff",
              color: "#374151",
              border: "1px solid #e5e7eb", borderRadius: 10,
              fontSize: 13, fontWeight: 600,
              cursor: "pointer",
              display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
              transition: "background 0.15s, border-color 0.15s",
              fontFamily: "inherit",
            }}
            onMouseEnter={(e) => { e.currentTarget.style.background = "#f9fafb"; e.currentTarget.style.borderColor = "#3b82f6"; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = "#fff"; e.currentTarget.style.borderColor = "#e5e7eb"; }}
          >
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M9 11l3 3L22 4" />
              <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
            </svg>
            테스트 케이스 검토
          </button>
        </div>
      </div>
    </>
  );
}
