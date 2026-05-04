// pages/GeneratePage.jsx
import { useRef, useState, useEffect } from "react";
import { useOutletContext } from "react-router-dom";
import { useQaStore } from "../features/qa/store";
import { generateTestcaseStream, uploadFiles, updateSessionTitle, uploadTextContext, fetchSessionMessages, fetchRequirements, fetchTestcases, createSession } from "../features/qa/api";
import ProcessPanel from "../widgets/ProcessPanel";
import ApiSpecModal from "../widgets/ApiSpecModal";

// ── 아이콘 ───────────────────────────────────────────────
function FileIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  );
}
function SparkleIcon({ size = 22 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="white">
      <path d="M12 2 C12 2 11 7 9 9 C7 11 2 12 2 12 C2 12 7 13 9 15 C11 17 12 22 12 22 C12 22 13 17 15 15 C17 13 22 12 22 12 C22 12 17 11 15 9 C13 7 12 2 12 2 Z" />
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
// ── 테스트케이스 카드 ─────────────────────────────────────
function TestCaseCard({ tc }) {
  const priorityStyle = {
    HIGH:   { bg: "#fee2e2", color: "#dc2626" },
    MEDIUM: { bg: "#fef3c7", color: "#d97706" },
    LOW:    { bg: "#d1fae5", color: "#059669" },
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
  const parsedExpected =
    typeof tc.expected_result === "string" &&
    tc.expected_result.startsWith("[")
      ? (() => {
          try {
            return JSON.parse(tc.expected_result);
          } catch {
            return [tc.expected_result];
          }
        })()
      : Array.isArray(tc.expected_result)
      ? tc.expected_result
      : [tc.expected_result];

  return (
    <div style={{
      background: "#fff", border: "1px solid #e5e7eb",
      borderRadius: 8, padding: "12px 16px", marginBottom: 8,
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
        <strong style={{ fontSize: 14, color: "#111827", flex: 1, minWidth: 0, wordBreak: "break-word" }}>
          {tc.title || tc.testcase_id}
        </strong>
        {tc.priority && (
          <span style={{
            fontSize: 11, padding: "2px 8px", borderRadius: 12,
            background: ps.bg, color: ps.color, fontWeight: 500,
            whiteSpace: "nowrap", marginLeft: 8, flexShrink: 0,
          }}>{tc.priority}</span>
        )}
      </div>
      {tc.description && (
        <p style={{ fontSize: 13, color: "#6b7280", margin: "0 0 8px", lineHeight: 1.5 }}>{tc.description}</p>
      )}
      {tc.test_steps && tc.test_steps.length > 0 && (
        <div style={{ marginBottom: 8 }}>
          <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 4 }}>Steps</div>
          <ol style={{ margin: 0, paddingLeft: 18, fontSize: 13, color: "#374151", lineHeight: 1.6 }}>
            {renderSteps(tc.test_steps)}
          </ol>
        </div>
      )}
      {tc.expected_result && (
        <div style={{
          fontSize: 13,
          color: "#059669",
          borderTop: "1px solid #f3f4f6",
          paddingTop: 8
        }}>
          <strong>Expected:</strong>

          <ol style={{
            margin: "4px 0 0",
            paddingLeft: 18,
            lineHeight: 1.6
          }}>
            {parsedExpected.map((item, idx) => (
              <li key={idx} style={{ marginBottom: 4 }}>
                {item}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

// ── 채팅 메시지 ──────────────────────────────────────────
function UserMessage({ content }) {
  return (
    <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 20 }}>
      <div style={{
        background: "#3b82f6", color: "#fff",
        borderRadius: "18px 18px 4px 18px",
        padding: "10px 16px", maxWidth: "75%",
        fontSize: 14, lineHeight: 1.6,
        whiteSpace: "pre-wrap", wordBreak: "break-word",
      }}>{content}</div>
    </div>
  );
}
function AssistantMessage({ msg }) {
  const renderContent = (content) => {
    if (!content) return null;

    const lines = content.split("\n");
    const reqHeaderIdx = lines.findIndex((l) => l.trim() === "현재 입력된 요구사항");

    if (reqHeaderIdx === -1) {
      return lines.map((line, i) => {
        if (line.trim() === "") return <div key={i} style={{ height: 8 }} />;
        return <div key={i} style={{ color: "#374151", fontSize: 14, lineHeight: 1.8 }}>{line}</div>;
      });
    }

    const result = [];

    for (let i = 0; i < reqHeaderIdx; i++) {
      const line = lines[i];
      if (line.trim() === "") {
        result.push(<div key={`pre-${i}`} style={{ height: 8 }} />);
      } else {
        result.push(<div key={`pre-${i}`} style={{ color: "#374151", fontSize: 14, lineHeight: 1.8 }}>{line}</div>);
      }
    }

    result.push(
      <div key="req-header" style={{ fontWeight: 700, fontSize: 14, color: "#111827", margin: "10px 0 8px" }}>
        현재 입력된 요구사항
      </div>
    );

    let reqStart = reqHeaderIdx + 1;
    while (reqStart < lines.length && lines[reqStart].trim() === "") reqStart++;

    const blockLines = [];
    let endIdx = reqStart;
    while (endIdx < lines.length && lines[endIdx].trim() !== "") {
      blockLines.push(lines[endIdx]);
      endIdx++;
    }

    if (blockLines.length > 0) {
      result.push(
        <div key="req-blockquote" style={{
          borderLeft: "3px solid #3b82f6",
          background: "#eff6ff",
          borderRadius: "0 6px 6px 0",
          padding: "10px 14px",
          margin: "0 0 10px",
          color: "#1e3a8a",
          fontSize: 14,
          fontWeight: 600,
          lineHeight: 1.7,
          whiteSpace: "pre-wrap",
          wordBreak: "break-word",
        }}>
          {blockLines.join("\n")}
        </div>
      );
    }

    for (let i = endIdx; i < lines.length; i++) {
      const line = lines[i];
      if (line.trim() === "") {
        result.push(<div key={`post-${i}`} style={{ height: 6 }} />);
      } else {
        result.push(<div key={`post-${i}`} style={{ color: "#374151", fontSize: 14, lineHeight: 1.8, marginBottom: 6 }}>{line}</div>);
      }
    }

    return result;
  };

  return (
    <div style={{ display: "flex", gap: 10, marginBottom: 20, alignItems: "flex-start" }}>
      <div style={{
        width: 32, height: 32, borderRadius: 8, flexShrink: 0,
        background: "linear-gradient(135deg, #3b82f6, #6366f1)",
        display: "flex", alignItems: "center", justifyContent: "center",
      }}>
        <SparkleIcon size={18} />
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        {msg.loading && (
          <div style={{ fontSize: 14, color: "#6b7280", padding: "6px 0" }}>답변 생성 중...</div>
        )}
        {msg.error && (
          <div style={{
            fontSize: 14, color: "#dc2626", background: "#fef2f2",
            border: "1px solid #fecaca", borderRadius: 8, padding: "10px 14px",
          }}>{msg.error}</div>
        )}
        {!msg.loading && !msg.error && msg.isDoneNotice && (
          <div style={{
            border: "1px solid #e5e7eb",
            borderRadius: 10,
            background: "#fff",
            padding: "14px 16px",
            boxShadow: "0 1px 4px rgba(0,0,0,0.04)",
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" style={{ flexShrink: 0 }}>
                <path d="M2 8l4 4 8-8" stroke="#10b981" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              <span style={{ fontSize: 14, fontWeight: 700, color: "#111827" }}>생성이 완료되었습니다!</span>
            </div>
            <div style={{ fontSize: 14, color: "#374151", lineHeight: 1.8, marginBottom: 6 }}>
              요구사항 기준으로 시나리오 및 테스트케이스가 생성되었습니다.
            </div>
            <div style={{ fontSize: 14, color: "#374151", lineHeight: 1.8 }}>
              새로운 요구사항을 입력하거나 테스트케이스 검토 페이지에서 결과를 확인할 수 있습니다.
            </div>
          </div>
        )}
        {!msg.loading && !msg.error && !msg.isDoneNotice && (
          <div style={{
            border: "1px solid #e5e7eb",
            borderRadius: 10,
            background: "#fff",
            padding: "14px 16px",
            boxShadow: "0 1px 4px rgba(0,0,0,0.04)",
          }}>
            <div style={{ fontSize: 14, lineHeight: 1.8, marginBottom: msg.testcases?.length ? 12 : 0 }}>
              {renderContent(msg.content)}
            </div>
            {msg.testcases && msg.testcases.map((tc, i) => (
              <TestCaseCard key={i} tc={tc} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ── 메인 페이지 ──────────────────────────────────────────
export default function GeneratePage() {
  const { isMobile, windowWidth } = useOutletContext();
  const {
    profile,
    sessions,
    requirement,
    setRequirement,
    activeSessionId,
    setActiveSession,
    setSessions,
    updateActiveSession,
    conversationBySession,
    saveConversation,
  } = useQaStore();

  // 마운트 시 이전 세션 대화 상태 복원
  const savedConv = conversationBySession[activeSessionId] || {};
  const [files, setFiles]         = useState(savedConv.files || []);
  const [apiSpecs, setApiSpecs]   = useState(savedConv.apiSpecs || []);
  const [messages, setMessages]   = useState(savedConv.messages || []);
  const [processResult, setProcessResult] = useState(savedConv.processResult ?? null);
  const [isGenerating, setIsGenerating]   = useState(Boolean(savedConv.isGenerating));
  const [isSending, setIsSending] = useState(false);
  const [isMessagesLoading, setIsMessagesLoading] = useState(false);
  const [showAttachMenu, setShowAttachMenu] = useState(false);
  const [showApiModal, setShowApiModal]     = useState(false);
  const [requirementList, setRequirementList] = useState(savedConv.requirementList || []);
  const [requirementId, setRequirementId] = useState(savedConv.requirementId || null);

  const fileInputRef    = useRef(null);
  const attachBtnRef    = useRef(null);
  const textareaRef     = useRef(null);
  const messagesEndRef  = useRef(null);
  const shouldFocusTextareaRef = useRef(false);

  const focusTextarea = () => {
    window.requestAnimationFrame(() => {
      const textarea = textareaRef.current;
      if (!textarea) return;

      textarea.focus();
      const cursorPosition = textarea.value.length;
      textarea.setSelectionRange(cursorPosition, cursorPosition);
    });
  };

  useEffect(() => {
    if (isSending || !shouldFocusTextareaRef.current) return;

    shouldFocusTextareaRef.current = false;
    focusTextarea();
  }, [isSending]);

  // 최신 상태를 ref에 동기화 (unmount 시 저장에 사용)
  const getPersistableMessages = (items = []) => items.filter((msg) => !msg.isDoneNotice);

  const stateRef = useRef({ messages, files, apiSpecs, processResult, requirementList, requirementId, isGenerating });
  const sessionIdRef = useRef(activeSessionId);
  stateRef.current = {
    messages: getPersistableMessages(messages),
    files,
    apiSpecs,
    processResult,
    requirementList,
    requirementId,
    isGenerating,
  };
  sessionIdRef.current = activeSessionId;

  // 언마운트(탭 이동) 시 현재 대화 상태를 스토어에 저장
  useEffect(() => {
    if (!activeSessionId) return;

    saveConversation(activeSessionId, {
      messages: getPersistableMessages(messages),
      files,
      apiSpecs,
      processResult,
      requirementList,
      requirementId,
      isGenerating,
    });
  }, [messages, files, apiSpecs, processResult, requirementList, isGenerating]);

  // 세션이 변경되면 해당 세션의 저장된 대화로 전환
  const prevSessionRef = useRef(activeSessionId);
  useEffect(() => {
    if (prevSessionRef.current === activeSessionId) return;
    
    const prevSessionId = prevSessionRef.current;
    prevSessionRef.current = activeSessionId;

    if (prevSessionId) {
    saveConversation(prevSessionId, stateRef.current);
  }

    const conv = conversationBySession[activeSessionId] || {};
    setFiles(conv.files || []);
    setApiSpecs(conv.apiSpecs || []);
    setMessages(conv.messages || []);
    setRequirementList(conv.requirementList || []);
    setRequirementId(conv.requirementId || null);
    setProcessResult(conv.processResult ?? null);
    setIsGenerating(Boolean(conv.isGenerating));

    if (!activeSessionId) return;

    let alive = true;
    setIsMessagesLoading(true);
    fetchSessionMessages(activeSessionId, 100)
      .then((data) => {
        if (!alive) return;
        const rows = Array.isArray(data?.messages) ? data.messages : [];
        setMessages(
          rows.map((row) => ({
            role: row.role,
            content: row.content,
          }))
        );
      })
      .catch(() => {})
      .finally(() => {
        if (alive) setIsMessagesLoading(false);
      });

    fetchRequirements(activeSessionId)
      .then((data) => {
        if (!alive) return;
        const reqs = Array.isArray(data?.requirements) ? data.requirements : [];
        if (reqs.length > 0) {
          setRequirementList([reqs[0].description]);
          setRequirementId(reqs[0].requirement_id);
          return;
        }
        setRequirementList([]);
        setRequirementId(null);
      })
      .catch(() => {
        if (alive) {
          setRequirementList([]);
          setRequirementId(null);
        }
      });

    fetchTestcases(activeSessionId)
      .then((data) => {
        if (!alive) return;
        const tcs = Array.isArray(data?.testcases) ? data.testcases : [];
        if (tcs.length > 0) {
          setProcessResult({ summary: null, scenarios: null, testcases: tcs, done: true, error: null });
          setIsGenerating(false);
        }
      })
      .catch(() => {});

    return () => {
      alive = false;
    };

  }, [activeSessionId]);

  // 오른쪽 프로세스 패널: 1100px 이상에서만 표시
  const showProcessPanel = windowWidth >= 1100;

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

  const handleFileChange = async (e) => {
    const newFiles = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...newFiles]);
    e.target.value = "";

    if (newFiles.length > 0 && activeSessionId) {
      try {
        await uploadFiles(activeSessionId, newFiles, false);
      } catch (err) {
        console.error("파일 업로드 실패:", err);
      }
    }
  };

  const removeFile = (idx) => setFiles((prev) => prev.filter((_, i) => i !== idx));
  const removeApiSpec = (idx) => setApiSpecs((prev) => prev.filter((_, i) => i !== idx));

  const toSessionTitle = (rawSummary) => {
    const base = String(rawSummary || "")
      .replace(/\s+/g, " ")
      .replace(/^[*().\d-]+/, "")
      .trim();

    if (!base) return "";

    const firstSentence = base.split(/[.!?]/)[0].trim() || base;
    const maxLen = 18;
    if (firstSentence.length <= maxLen) return firstSentence;
    return `${firstSentence.slice(0, maxLen).trim()}...`;
  };

  const handleApiSpecAdd = async ({ files: specFiles, text }) => {
    if (specFiles.length === 0 && !text) return;

    setApiSpecs((prev) => [...prev, { files: specFiles, text }]);

    if (!activeSessionId) return;

    try {
      if (specFiles.length > 0) {
        await uploadFiles(activeSessionId, specFiles, false);
      }
      if (text) {
        await uploadTextContext(activeSessionId, text);
      }
    } catch (err) {
      console.error("API 명세서 업로드 실패:", err);
    }
  };

  // 첨부 메뉴 외부 클릭 닫기
  useEffect(() => {
    if (!showAttachMenu) return;
    const handler = (e) => {
      if (attachBtnRef.current && !attachBtnRef.current.contains(e.target)) {
        setShowAttachMenu(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, [showAttachMenu]);

  // 전송 버튼 
  const handleSend = async () => {
    if (!requirement.trim() || isSending) return;

    const reqText = requirement;
    const requestId = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    let pendingActivateSessionId = null;
    setIsSending(true);
    setRequirement("");
    if (textareaRef.current) textareaRef.current.style.height = "auto";

    setMessages((prev) => [
      ...prev,
      { role: "user", content: reqText },
      {
        role: "assistant",
        loading: true,
        requestId,
      },
    ]);

    try {
      let sessionId = activeSessionId;

      if (!sessionId) {
        const fallbackSessionId = sessions?.[0]?.session_id;
        if (fallbackSessionId) {
          sessionId = fallbackSessionId;
          pendingActivateSessionId = fallbackSessionId;
        }
      }

      if (!sessionId) {
        if (!profile?.id) {
          throw new Error("프로필이 없습니다. 프로필 화면에서 다시 시작해 주세요.");
        }
        const created = await createSession(profile.id, "새 작업");
        const currentSessions = useQaStore.getState().sessions || [];
        setSessions([created, ...currentSessions.filter((s) => s.session_id !== created.session_id)]);
        sessionId = created.session_id;
        pendingActivateSessionId = created.session_id;
      }

      let res = await fetch(`/api/sessions/${sessionId}/messages`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message: reqText }),
      });

      if (res.status === 404 && profile?.id) {
        const created = await createSession(profile.id, "새 작업");
        const currentSessions = useQaStore.getState().sessions || [];
        setSessions([created, ...currentSessions.filter((s) => s.session_id !== created.session_id)]);
        sessionId = created.session_id;
        pendingActivateSessionId = created.session_id;
        res = await fetch(`/api/sessions/${sessionId}/messages`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ message: reqText }),
        });
      }

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.detail || `HTTP ${res.status}`);
      }

      if (data.requirement) {
        setRequirementList([data.requirement]);
        setRequirementId(data.requirement_id || null);
      }
      if (data.requirement_deleted) {
        setRequirementList([]);
        setRequirementId(null);
      }

      setMessages((prev) => {
        return prev.map((msg) => {
          if (msg.role === "assistant" && msg.loading && msg.requestId === requestId) {
            return {
              role: "assistant",
              content: data.answer,
            };
          }
          return msg;
        });
      });

    } catch {
      setMessages((prev) => {
        return prev.map((msg) => {
          if (msg.role === "assistant" && msg.loading && msg.requestId === requestId) {
            return {
              role: "assistant",
              error: "요청 실패: 서버 확인 필요",
            };
          }
          return msg;
        });
      });
    } finally {
      if (pendingActivateSessionId) {
        setActiveSession(pendingActivateSessionId);
      }
      shouldFocusTextareaRef.current = true;
      setIsSending(false);
    }
  };
  const handleGenerate = async () => {
    if (isGenerating) return;

    if (requirementList.length === 0) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "아직 저장된 요구사항이 없습니다. 요구사항을 먼저 입력해 주세요.",
        },
      ]);
      return;
    }

    if (!activeSessionId) {
      setMessages((prev) => [...prev, { role: "assistant", content: "세션이 없습니다. 사이드바에서 새 작업을 시작해 주세요." }]);
      return;
    }

    setIsGenerating(true);
    setProcessResult({ summary: null, scenarios: null, testcases: [], done: false, error: null });

    try {
      const formData = new FormData();
      formData.append("session_id", activeSessionId);
      formData.append("requirement", requirementList[0]);
      formData.append("requirement_id", requirementId || `REQ-${Date.now()}`);

      await generateTestcaseStream(formData, (event) => {
        if (event.type === "summary") {
          setProcessResult((prev) => ({ ...prev, summary: event.data.summary }));
          const title = toSessionTitle(event.data.summary);
          if (title) {
            updateActiveSession({ title });
            updateSessionTitle(activeSessionId, title).catch(() => {});
          }
        } else if (event.type === "scenarios") {
          setProcessResult((prev) => ({ ...prev, scenarios: event.data.scenarios }));
        } else if (event.type === "testcase") {
          setProcessResult((prev) => ({ ...prev, testcases: [...prev.testcases, event.data.testcase] }));
        } else if (event.type === "done") {
          setProcessResult((prev) => ({
            ...prev,
            done: true,
            hasWarning: event.data?.has_warning ?? false,
            warningMessage: event.data?.message ?? null,
          }));
          setRequirementList([]);
          setRequirementId(null);
          setMessages((prev) => [...prev, { role: "assistant", isDoneNotice: true }]);
        } else if (event.type === "error") {
          setProcessResult((prev) => ({ ...prev, error: event.data.message }));
        }
      });
    } catch (err) {
      setProcessResult((prev) => ({ ...prev, error: err.message || "요청에 실패했습니다. 서버 상태를 확인해주세요." }));
    } finally {
      setIsGenerating(false);
    }
  };

  const hasMessages = messages.length > 0;
  // 채팅 콘텐츠 최대 너비: 프로세스 패널 숨겨질 때 더 넓게
  const chatMaxWidth = showProcessPanel ? 760 : 860;

  return (
    <div style={{
      display: "flex",
      flexDirection: "column",
      height: "100%",
      background: "#f9fafb",
      fontFamily: "'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      overflow: "hidden",
    }}>

      {/* ── 바디: 채팅 + 오른쪽 패널 ── */}
      <div style={{ display: "flex", flex: 1, overflow: "hidden", minWidth: 0 }}>

        {/* 중앙 채팅 영역 */}
        <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden", minWidth: 0 }}>

          {/* 메시지 있을 때 상단 첨부 파일 표시 */}
          {hasMessages && files.length > 0 && (
            <div style={{
              margin: "12px 12px 0",
              background: "#eff6ff",
              border: "1px solid #bfdbfe",
              borderRadius: 10,
              padding: "10px 14px",
              flexShrink: 0,
            }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                <span style={{ color: "#1e40af" }}><FileIcon /></span>
                <span style={{ fontSize: 12, fontWeight: 600, color: "#1e40af" }}>첨부된 문서 Context</span>
              </div>
              {files.map((file, i) => (
                <div key={i} style={{
                  display: "flex", alignItems: "center", justifyContent: "space-between",
                  background: "#fff", borderRadius: 8, padding: "7px 12px",
                  marginBottom: i < files.length - 1 ? 4 : 0,
                  border: "1px solid #dbeafe",
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                    <span style={{ color: "#3b82f6", flexShrink: 0 }}><FileIcon /></span>
                    <span style={{ fontSize: 13, color: "#374151", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {file.name}
                    </span>
                  </div>
                  <button onClick={() => removeFile(i)} style={{
                    background: "none", border: "none", cursor: "pointer",
                    color: "#9ca3af", fontSize: 18, lineHeight: 1, padding: "0 4px",
                    display: "flex", alignItems: "center", flexShrink: 0,
                  }}>×</button>
                </div>
              ))}
            </div>
          )}

          {/* 메시지 영역 */}
          <div style={{ flex: 1, overflow: "auto", padding: isMobile ? "16px 12px 0" : "24px 20px 0" }}>
            {!hasMessages ? (
              <div style={{
                display: "flex", flexDirection: "column", alignItems: "center",
                padding: isMobile ? "32px 12px 24px" : "40px 24px 24px",
              }}>
                {isMessagesLoading && (
                  <p style={{ margin: "0 0 12px", fontSize: 13, color: "#9ca3af" }}>대화 내역 불러오는 중...</p>
                )}
                {/* AI 어시스턴트 카드 */}
                <div style={{
                  width: "100%", maxWidth: 720,
                  background: "#fff",
                  border: "1px solid #e5e7eb",
                  borderRadius: 12,
                  padding: "18px 22px",
                  marginBottom: 12,
                  boxShadow: "0 1px 4px rgba(0,0,0,0.04)",
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
                    <div style={{
                      width: 36, height: 36, borderRadius: "50%",
                      background: "linear-gradient(135deg, #7c3aed, #6366f1)",
                      display: "flex", alignItems: "center", justifyContent: "center",
                      flexShrink: 0, boxShadow: "0 2px 8px rgba(99,102,241,0.35)",
                    }}>
                      <SparkleIcon size={18} />
                    </div>
                    <span style={{ fontWeight: 700, fontSize: 14, color: "#111827" }}>AI 어시스턴트</span>
                  </div>
                  <p style={{
                    fontSize: 14, color: "#3b82f6", margin: 0,
                    lineHeight: 1.6, paddingLeft: 46,
                  }}>
                    안녕하세요! 테스트케이스 작성을 도와드리겠습니다. 요구사항을 입력하거나 문서를 업로드해 주세요.
                  </p>
                </div>

                {/* 첨부된 문서 Context 카드 */}
                {files.length > 0 && (
                  <div style={{
                    width: "100%", maxWidth: 720,
                    background: "#eff6ff",
                    border: "1px solid #bfdbfe",
                    borderRadius: 12,
                    padding: "14px 20px",
                    marginBottom: 20,
                  }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
                      <span style={{ color: "#1e40af" }}><FileIcon size={15} /></span>
                      <span style={{ fontSize: 13, fontWeight: 600, color: "#1e40af" }}>첨부된 문서 Context</span>
                    </div>
                    {files.map((file, i) => (
                      <div key={i} style={{
                        display: "flex", alignItems: "center", justifyContent: "space-between",
                        background: "#fff", borderRadius: 8, padding: "8px 12px",
                        marginBottom: i < files.length - 1 ? 6 : 0,
                        border: "1px solid #dbeafe",
                      }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                          <span style={{ color: "#3b82f6", flexShrink: 0 }}><FileIcon size={15} /></span>
                          <span style={{ fontSize: 13, color: "#374151", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                            {file.name}
                          </span>
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
                          <span style={{
                            fontSize: 11, color: "#059669", background: "#d1fae5",
                            padding: "3px 10px", borderRadius: 12, fontWeight: 500,
                            display: "flex", alignItems: "center", gap: 4, whiteSpace: "nowrap",
                          }}>
                            <svg width="11" height="11" viewBox="0 0 12 12" fill="none">
                              <path d="M2 6l3 3 5-5" stroke="#059669" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                            </svg>
                            완료
                          </span>
                          <button onClick={() => removeFile(i)} style={{
                            background: "none", border: "none", cursor: "pointer",
                            color: "#9ca3af", fontSize: 17, lineHeight: 1, padding: "0 2px",
                            display: "flex", alignItems: "center",
                          }}>×</button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* API 명세서 Context 카드 */}
                {apiSpecs.length > 0 && (
                  <div style={{
                    width: "100%", maxWidth: 720,
                    background: "#f5f3ff",
                    border: "1px solid #c4b5fd",
                    borderRadius: 12,
                    padding: "14px 20px",
                    marginBottom: 20,
                  }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#6d28d9" strokeWidth="2">
                        <rect x="3" y="3" width="18" height="18" rx="3" />
                        <path d="M8 12h8M12 8v8" />
                      </svg>
                      <span style={{ fontSize: 13, fontWeight: 600, color: "#6d28d9" }}>API 명세서</span>
                    </div>
                    {apiSpecs.map((spec, i) => (
                      <div key={i} style={{
                        background: "#fff", borderRadius: 8, padding: "8px 12px",
                        marginBottom: i < apiSpecs.length - 1 ? 6 : 0,
                        border: "1px solid #ddd6fe",
                      }}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                          <div style={{ display: "flex", flexDirection: "column", gap: 4, minWidth: 0, flex: 1 }}>
                            {spec.files.map((f, fi) => (
                              <div key={fi} style={{ display: "flex", alignItems: "center", gap: 6 }}>
                                <span style={{ color: "#7c3aed", flexShrink: 0 }}><FileIcon size={13} /></span>
                                <span style={{ fontSize: 13, color: "#374151", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{f.name}</span>
                              </div>
                            ))}
                            {spec.text && (
                              <div style={{ fontSize: 12, color: "#6b7280", fontFamily: "monospace", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                                {spec.text.slice(0, 60)}{spec.text.length > 60 ? "..." : ""}
                              </div>
                            )}
                          </div>
                          <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0, marginLeft: 8 }}>
                            <span style={{
                              fontSize: 11, color: "#059669", background: "#d1fae5",
                              padding: "3px 10px", borderRadius: 12, fontWeight: 500,
                              display: "flex", alignItems: "center", gap: 4, whiteSpace: "nowrap",
                            }}>
                              <svg width="11" height="11" viewBox="0 0 12 12" fill="none">
                                <path d="M2 6l3 3 5-5" stroke="#059669" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
                              </svg>
                              완료
                            </span>
                            <button onClick={() => removeApiSpec(i)} style={{
                              background: "none", border: "none", cursor: "pointer",
                              color: "#9ca3af", fontSize: 17, lineHeight: 1, padding: "0 2px",
                            }}>×</button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

              </div>
            ) : (
              <div style={{ maxWidth: chatMaxWidth, margin: "0 auto", paddingBottom: 12, width: "100%" }}>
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
          <div style={{ padding: isMobile ? "10px 12px 12px" : "12px 20px 16px", flexShrink: 0 }}>
            <div style={{
              background: "#fff", border: "1px solid #e5e7eb", borderRadius: 12,
              boxShadow: "0 2px 8px rgba(0,0,0,0.06)",
              display: "flex", flexDirection: "column",
              maxWidth: chatMaxWidth, margin: "0 auto",
            }}>
              <textarea
                ref={textareaRef}
                value={requirement}
                onChange={(e) => setRequirement(e.target.value)}
                onKeyDown={handleKeyDown}
                onInput={handleTextareaInput}
                disabled={isSending}
                placeholder="요구사항을 입력하세요..."
                rows={1}
                style={{
                  width: "100%", border: "none", outline: "none",
                  padding: "13px 14px 8px", fontSize: 14, lineHeight: 1.6,
                  resize: "none", minHeight: 48, maxHeight: 200,
                  borderRadius: "12px 12px 0 0", background: "transparent",
                  color: "#111827", boxSizing: "border-box", fontFamily: "inherit",
                }}
              />
              <div style={{
                display: "flex", alignItems: "center", justifyContent: "space-between",
                padding: "6px 10px 10px",
              }}>
                {/* 첨부 버튼 + 드롭다운 */}
                <div ref={attachBtnRef} style={{ position: "relative" }}>
                  <button
                    onClick={() => setShowAttachMenu((v) => !v)}
                    disabled={isSending}
                    title="첨부"
                    style={{
                      background: "none", border: "1px solid #e5e7eb", borderRadius: 8,
                      padding: "6px 10px", cursor: isSending ? "default" : "pointer",
                      display: "flex", alignItems: "center", transition: "all 0.15s",
                      borderColor: isSending ? "#e5e7eb" : (showAttachMenu ? "#3b82f6" : "#e5e7eb"),
                      color: isSending ? "#d1d5db" : (showAttachMenu ? "#3b82f6" : "#6b7280"),
                    }}
                    onMouseEnter={(e) => { if (!isSending && !showAttachMenu) { e.currentTarget.style.borderColor = "#3b82f6"; e.currentTarget.style.color = "#3b82f6"; }}}
                    onMouseLeave={(e) => { if (!isSending && !showAttachMenu) { e.currentTarget.style.borderColor = "#e5e7eb"; e.currentTarget.style.color = "#6b7280"; }}}
                  >
                    <UploadIcon />
                  </button>

                  {/* 드롭다운 메뉴 */}
                  {showAttachMenu && (
                    <div style={{
                      position: "absolute", bottom: "calc(100% + 8px)", left: 0,
                      background: "#fff", border: "1px solid #e5e7eb", borderRadius: 10,
                      boxShadow: "0 4px 16px rgba(0,0,0,0.12)",
                      minWidth: 180, zIndex: 100, overflow: "hidden",
                    }}>
                      <button
                        onClick={() => { setShowAttachMenu(false); fileInputRef.current?.click(); }}
                        style={{
                          width: "100%", background: "none", border: "none",
                          padding: "11px 16px", cursor: "pointer", textAlign: "left",
                          fontSize: 14, color: "#374151",
                          display: "flex", alignItems: "center", gap: 10,
                        }}
                        onMouseEnter={(e) => e.currentTarget.style.background = "#f9fafb"}
                        onMouseLeave={(e) => e.currentTarget.style.background = "none"}
                      >
                        <span style={{ color: "#6b7280" }}><FileIcon size={15} /></span>
                        파일 첨부
                      </button>
                      <div style={{ height: 1, background: "#f3f4f6", margin: "0 8px" }} />
                      <button
                        onClick={() => { setShowAttachMenu(false); setShowApiModal(true); }}
                        style={{
                          width: "100%", background: "none", border: "none",
                          padding: "11px 16px", cursor: "pointer", textAlign: "left",
                          fontSize: 14, color: "#374151",
                          display: "flex", alignItems: "center", gap: 10,
                        }}
                        onMouseEnter={(e) => e.currentTarget.style.background = "#f9fafb"}
                        onMouseLeave={(e) => e.currentTarget.style.background = "none"}
                      >
                        <span style={{ color: "#6b7280" }}>
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <rect x="3" y="3" width="18" height="18" rx="3" />
                            <path d="M8 12h8M12 8v8" />
                          </svg>
                        </span>
                        API 명세서 추가하기
                      </button>
                    </div>
                  )}
                </div>

                <input
                  ref={fileInputRef}
                  type="file" multiple
                  accept=".pdf,.docx,.xlsx,.txt,.yaml,.yml"
                  onChange={handleFileChange}
                  style={{ display: "none" }}
                />
                <button
                  onClick={handleSend}
                  disabled={!requirement.trim() || isSending}
                  style={{
                    background: requirement.trim() && !isSending ? "#3b82f6" : "#e5e7eb",
                    border: "none", borderRadius: 8, padding: "8px 12px",
                    cursor: requirement.trim() && !isSending ? "pointer" : "default",
                    color: requirement.trim() && !isSending ? "#fff" : "#9ca3af",
                    display: "flex", alignItems: "center", transition: "background 0.15s",
                  }}
                >
                  {isSending ? (
                    <span style={{ fontSize: 12, fontWeight: 600 }}>전송 중...</span>
                  ) : (
                    <SendIcon />
                  )}
                </button>
              </div>
            </div>
            {!isMobile && (
              <div style={{ textAlign: "center", fontSize: 11, color: "#9ca3af", marginTop: 6 }}>
                Shift + Enter로 줄 바꿈 | Enter로 전송
              </div>
            )}
          </div>
        </div>

        {/* ── 오른쪽: 생성 프로세스 패널 (1100px 이상) ── */}
        {showProcessPanel && (
          <ProcessPanel
            messages={messages}
            processResult={processResult}
            isGenerating={isGenerating}
            onGenerate={handleGenerate}
          />
        )}
      </div>

      {/* API 명세서 모달 */}
      {showApiModal && (
        <ApiSpecModal
          onClose={() => setShowApiModal(false)}
          onAdd={handleApiSpecAdd}
        />
      )}
    </div>
  );
}
