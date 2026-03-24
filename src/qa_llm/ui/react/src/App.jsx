import { useState } from "react";

function App() {
  const [input, setInput] = useState("");
  const [result, setResult] = useState([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleGenerate = async () => {
    if (!input.trim()) {
      alert("요구사항을 입력하세요");
      return;
    }

    try {
      setLoading(true);
      setErrorMsg("");
      setResult([]);

      const formData = new FormData();
      formData.append("requirement", input);
      formData.append("requirement_id", "REQ-001");
      formData.append("summary", "테스트 요약");

      const res = await fetch("/api/qa/generate", {
        method: "POST",
        body: formData,
      });

      // 🔥 JSON 파싱 안전 처리 (핵심)
      let data;
      let text;

      try {
        text = await res.text();
        data = text ? JSON.parse(text) : {};
      } catch (e) {
        throw new Error(text || "서버 응답 파싱 실패");
      }

      // 🔥 HTTP 에러 처리
      if (!res.ok) {
        throw new Error(data?.error || `HTTP ${res.status}`);
      }

      console.log("응답:", data);

      // 🔥 안전하게 결과 처리
      setResult(Array.isArray(data.testcases) ? data.testcases : []);

      // 🔥 fallback 에러 메시지
      if (data.error) {
        setErrorMsg(data.error);
      }

    } catch (err) {
      console.error("에러:", err);
      setErrorMsg(err.message || "요청 실패");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: "40px", fontFamily: "sans-serif" }}>
      <h1>QA LLM 테스트</h1>

      {/* 입력창 */}
      <textarea
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="요구사항 입력 (예: 로그인 3회 실패 시 계정 잠금)"
        style={{
          width: "100%",
          height: "150px",
          fontSize: "16px",
          padding: "10px",
          marginBottom: "20px",
        }}
      />

      {/* 버튼 */}
      <button
        onClick={handleGenerate}
        disabled={loading}
        style={{
          padding: "10px 20px",
          fontSize: "16px",
          cursor: "pointer",
        }}
      >
        {loading ? "생성 중..." : "생성"}
      </button>

      {/* 에러 메시지 */}
      {errorMsg && (
        <div style={{ color: "red", marginTop: "20px" }}>
          ⚠️ {errorMsg}
        </div>
      )}

      {/* 결과 영역 */}
      <div style={{ marginTop: "30px" }}>
        {loading && <p>⏳ LLM 생성 중...</p>}

        {result.length === 0 && !loading && !errorMsg && (
          <p>결과가 없습니다</p>
        )}

        {result.map((item, idx) => (
          <div
            key={idx}
            style={{
              border: "1px solid #ddd",
              padding: "15px",
              marginBottom: "10px",
              borderRadius: "8px",
              background: "#fafafa",
            }}
          >
            <h3>{item.title || "제목 없음"}</h3>

            <p>
              <b>시나리오:</b> {item.scenario || "-"}
            </p>

            {item.steps && Array.isArray(item.steps) && (
              <p>
                <b>Steps:</b> {item.steps.join(" → ")}
              </p>
            )}

            {item.expected_result && (
              <p>
                <b>Expected:</b> {item.expected_result}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;