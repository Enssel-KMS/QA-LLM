// pages/GeneratePage.jsx
import { useRef, useState, useEffect } from "react";
import { useQaStore } from "../features/qa/store";
import { generateTestcase } from "../features/qa/api";

const EXAMPLE_PROMPTS = [
  "로그인 기능 테스트케이스 생성",
  "회원가입 예외 케이스 포함",
  "결제 프로세스 정상/예외 시나리오",
  "API 토큰 인증 테스트케이스",
];

function FileIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  );
}

function SparkleIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="white">
      <path d="M12 2L9.5 9.5 2 12l7.5 2.5L12 22l2.5-7.5L22 12l-7.5-2.5z" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  );
}

function UploadIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="17 8 12 3 7 8" />
      <line x1="12" y1="3" x2="12" y2="15" />
    </svg>
  );
}

function TestCaseCard({ tc }) {
  const priorityStyle = {
    HIGH: { bg: "#fee2e2", color: "#dc2626" },
    MEDIUM: { bg: "#fef3c7", color: "#d97706" },
    LOW: { bg: "#d1fae5", color: "#059669" },
  };
  const ps = priorityStyle[tc.priority] || { bg: "#f3f4f6", color: "#6b7280" };

  const renderSteps = (steps) => {
    if (!steps || steps.length === 0) return null;
    return steps.map((step, i) => {
      if (typeof step === "string") return <li key={i}>{step}</li>;
      if (step.action) return <li key={i}>{step.action}</li>;
      return <li key={i}>{JSON.stringify(step)}</li>;
    });
  };

  return (
    <div style={{
      background: "#fff",
      border: "1px solid #e5e7eb",
      borderRadius: 8,
      padding: "12px 16px",
      marginBottom: 8,
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
        <strong style={{ fontSize: 14, color: "#111827" }}>{tc.title || tc.testcase_id}</strong>
        {tc.priority && (
          <span style={{
            fontSize: 11, padding: "2px 8px", borderRadius: 12,
            background: ps.bg, color: ps.color, fontWeight: 500, whiteSpace: "nowrap", marginLeft: 8,
          }}>{tc.priority}</span>
        )}
      </div>
      {tc.description && (
        <p style={{ fontSize: 13, color: "#6b7280", margin: "0 0 8px", lineHeight: 1.5 }}>{tc.description}</p>
      )}
      {tc.steps && tc.steps.length > 0 && (
        <div style={{ marginBottom: 8 }}>
          <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 4 }}>Steps</div>
          <ol style={{ margin: 0, paddingLeft: 18, fontSize: 13, color: "#374151", lineHeight: 1.6 }}>
            {renderSteps(tc.steps)}
          </ol>
        </div>
      )}
      {tc.expected_result && (
        <div style={{ fontSize: 13, color: "#059669", borderTop: "1px solid #f3f4f6", paddingTop: 8 }}>
          <strong>Expected:</strong>{" "}
          {typeof tc.expected_result === "string" ? tc.expected_result : JSON.stringify(tc.expected_result)}
        </div>
      )}
    </div>
  );
}

function UserMessage({ content }) {
  return (
    <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 20 }}>
      <div style={{
        background: "#3b82f6",
        color: "#fff",
        borderRadius: "18px 18px 4px 18px",
        padding: "10px 16px",
        maxWidth: "70%",
        fontSize: 14,
        lineHeight: 1.6,
        whiteSpace: "pre-wrap",
        wordBreak: "break-word",
      }}>{content}</div>
    </div>
  );
}

function AssistantMessage({ msg }) {
  return (
    <div style={{ display: "flex", gap: 10, marginBottom: 20, alignItems: "flex-start" }}>
      <div style={{
        width: 32, height: 32, borderRadius: 8, flexShrink: 0,
        background: "linear-gradient(135deg, #3b82f6, #6366f1)",
        display: "flex", alignItems: "center", justifyContent: "center",
      }}>
        <SparkleIcon />
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        {msg.loading && (
          <div style={{ fontSize: 14, color: "#6b7280", padding: "6px 0" }}>
            테스트케이스 생성 중...
          </div>
        )}
        {msg.error && (
          <div style={{
            fontSize: 14, color: "#dc2626", background: "#fef2f2",
            border: "1px solid #fecaca", borderRadius: 8, padding: "10px 14px",
          }}>{msg.error}</div>
        )}
        {!msg.loading && !msg.error && (
          <>
            <p style={{ fontSize: 14, color: "#374151", margin: "0 0 12px", lineHeight: 1.6 }}>
              {msg.content}
            </p>
            {msg.testcases && msg.testcases.map((tc, i) => (
              <TestCaseCard key={i} tc={tc} />
            ))}
          </>
        )}
      </div>
    </div>
  );
}

export default function GeneratePage() {
  const { requirement, setRequirement } = useQaStore();
  const [files, setFiles] = useState([]);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const fileInputRef = useRef(null);
  const textareaRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleTextareaInput = (e) => {
    e.target.style.height = "auto";
    e.target.style.height = Math.min(e.target.scrollHeight, 200) + "px";
  };

  const handleFileChange = (e) => {
    const newFiles = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...newFiles]);
    e.target.value = "";
  };

  const removeFile = (idx) => {
    setFiles((prev) => prev.filter((_, i) => i !== idx));
  };

  const handlePromptClick = (prompt) => {
    setRequirement(prompt);
    textareaRef.current?.focus();
  };

  const handleSend = async () => {
    if (!requirement.trim() || isLoading) return;

    const reqText = requirement;
    setRequirement("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }

    const assistantPlaceholder = { role: "assistant", loading: true };
    setMessages((prev) => [
      ...prev,
      { role: "user", content: reqText },
      assistantPlaceholder,
    ]);
    setIsLoading(true);

    try {
      const formData = new FormData();
      formData.append("requirement", reqText);
      formData.append("requirement_id", `REQ-${Date.now()}`);
      formData.append("summary", "");
      files.forEach((file) => formData.append("files", file));

      const data = await generateTestcase(formData);
      const testcases = Array.isArray(data.testcases) ? data.testcases : [];

      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content: `총 ${testcases.length}개의 테스트케이스를 생성했습니다.`,
          testcases,
        };
        return updated;
      });
    } catch (err) {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          error: err.message || "요청에 실패했습니다. 서버 상태를 확인해주세요.",
        };
        return updated;
      });
    } finally {
      setIsLoading(false);
      setFiles([]);
    }
  };

  const hasMessages = messages.length > 0;

  return (
    <div style={{
      display: "flex",
      flexDirection: "column",
      height: "100%",
      background: "#f9fafb",
      fontFamily: "'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    }}>

      {/* 첨부 문서 패널 */}
      {files.length > 0 && (
        <div style={{
          margin: "16px 16px 0",
          background: "#eff6ff",
          border: "1px solid #bfdbfe",
          borderRadius: 12,
          padding: "12px 16px",
          flexShrink: 0,
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
            <span style={{ color: "#1e40af" }}><FileIcon /></span>
            <span style={{ fontSize: 13, fontWeight: 600, color: "#1e40af" }}>첨부된 문서 Context</span>
          </div>
          {files.map((file, i) => (
            <div key={i} style={{
              display: "flex", alignItems: "center", justifyContent: "space-between",
              background: "#fff", borderRadius: 8, padding: "8px 12px",
              marginBottom: i < files.length - 1 ? 4 : 0,
              border: "1px solid #dbeafe",
            }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                <span style={{ color: "#3b82f6", flexShrink: 0 }}><FileIcon /></span>
                <span style={{ fontSize: 13, color: "#374151", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {file.name}
                </span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0, marginLeft: 12 }}>
                <span style={{
                  fontSize: 11, padding: "2px 10px", borderRadius: 12,
                  background: "#d1fae5", color: "#065f46", fontWeight: 500,
                  display: "flex", alignItems: "center", gap: 4,
                }}>
                  <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  완료
                </span>
                <button onClick={() => removeFile(i)} style={{
                  background: "none", border: "none", cursor: "pointer",
                  color: "#9ca3af", fontSize: 18, lineHeight: 1, padding: "0 2px",
                  display: "flex", alignItems: "center",
                }}>×</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 메시지 영역 */}
      <div style={{ flex: 1, overflow: "auto", padding: "24px 24px 0" }}>
        {!hasMessages ? (
          <div style={{
            display: "flex", flexDirection: "column", alignItems: "center",
            paddingTop: 60, paddingBottom: 24,
          }}>
            <div style={{
              width: 52, height: 52, borderRadius: 12,
              background: "linear-gradient(135deg, #3b82f6, #6366f1)",
              display: "flex", alignItems: "center", justifyContent: "center",
              marginBottom: 18, boxShadow: "0 4px 12px rgba(99,102,241,0.3)",
            }}>
              <SparkleIcon />
            </div>
            <p style={{
              fontSize: 15, color: "#374151", textAlign: "center",
              marginBottom: 36, lineHeight: 1.7, maxWidth: 480,
            }}>
              안녕하세요. 테스트케이스 작성을 도와드리겠습니다.{" "}
              요구사항을 입력하거나 문서를 업로드해 주세요.
            </p>
            <div style={{ fontSize: 12, color: "#9ca3af", marginBottom: 10, alignSelf: "flex-start", maxWidth: 560 }}>
              예시 프롬프트:
            </div>
            <div style={{
              display: "grid", gridTemplateColumns: "1fr 1fr",
              gap: 8, width: "100%", maxWidth: 560,
            }}>
              {EXAMPLE_PROMPTS.map((prompt, i) => (
                <button
                  key={i}
                  onClick={() => handlePromptClick(prompt)}
                  style={{
                    background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10,
                    padding: "12px 16px", fontSize: 13, color: "#374151", cursor: "pointer",
                    textAlign: "left", lineHeight: 1.4, transition: "all 0.15s",
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.borderColor = "#3b82f6";
                    e.currentTarget.style.boxShadow = "0 0 0 3px #dbeafe";
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.borderColor = "#e5e7eb";
                    e.currentTarget.style.boxShadow = "none";
                  }}
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div style={{ maxWidth: 760, margin: "0 auto", paddingBottom: 12 }}>
            {messages.map((msg, i) =>
              msg.role === "user"
                ? <UserMessage key={i} content={msg.content} />
                : <AssistantMessage key={i} msg={msg} />
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* 입력 영역 */}
      <div style={{ padding: "12px 24px 8px", flexShrink: 0 }}>
        <div style={{
          background: "#fff",
          border: "1px solid #e5e7eb",
          borderRadius: 12,
          boxShadow: "0 2px 8px rgba(0,0,0,0.06)",
          display: "flex",
          flexDirection: "column",
          maxWidth: 760,
          margin: "0 auto",
        }}>
          <textarea
            ref={textareaRef}
            value={requirement}
            onChange={(e) => setRequirement(e.target.value)}
            onKeyDown={handleKeyDown}
            onInput={handleTextareaInput}
            placeholder="요구사항을 입력하세요... (예: 로그인 API 테스트케이스 생성)"
            disabled={isLoading}
            rows={1}
            style={{
              width: "100%",
              border: "none",
              outline: "none",
              padding: "14px 16px 8px",
              fontSize: 14,
              lineHeight: 1.6,
              resize: "none",
              minHeight: 52,
              maxHeight: 200,
              borderRadius: "12px 12px 0 0",
              background: "transparent",
              color: "#111827",
              boxSizing: "border-box",
              fontFamily: "inherit",
            }}
          />
          <div style={{
            display: "flex", alignItems: "center", justifyContent: "space-between",
            padding: "6px 10px 10px",
          }}>
            <button
              onClick={() => fileInputRef.current?.click()}
              title="파일 첨부 (.pdf, .docx, .xlsx, .txt, .yaml)"
              style={{
                background: "none",
                border: "1px solid #e5e7eb",
                borderRadius: 8,
                padding: "6px 10px",
                cursor: "pointer",
                color: "#6b7280",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                transition: "all 0.15s",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = "#3b82f6";
                e.currentTarget.style.color = "#3b82f6";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = "#e5e7eb";
                e.currentTarget.style.color = "#6b7280";
              }}
            >
              <UploadIcon />
            </button>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".pdf,.docx,.xlsx,.txt,.yaml,.yml"
              onChange={handleFileChange}
              style={{ display: "none" }}
            />
            <button
              onClick={handleSend}
              disabled={!requirement.trim() || isLoading}
              style={{
                background: requirement.trim() && !isLoading ? "#3b82f6" : "#e5e7eb",
                border: "none",
                borderRadius: 8,
                padding: "8px 12px",
                cursor: requirement.trim() && !isLoading ? "pointer" : "default",
                color: requirement.trim() && !isLoading ? "#fff" : "#9ca3af",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                transition: "background 0.15s",
              }}
            >
              <SendIcon />
            </button>
          </div>
        </div>
        <div style={{ textAlign: "center", fontSize: 11, color: "#9ca3af", marginTop: 6 }}>
          Shift + Enter로 줄 바꿈 | Enter로 전송
        </div>
      </div>
    </div>
  );
}
