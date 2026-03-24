// pages/GeneratePage.jsx
import { useQaStore } from "../features/qa/store";
import { generateTestcase } from "../features/qa/api";

export default function GeneratePage() {
  const {
    requirement,
    testcases,
    status,
    error,
    setRequirement,
    setTestcases,
    setStatus,
    setError,
  } = useQaStore();

  const handleGenerate = async () => {
    if (!requirement.trim()) {
      alert("요구사항을 입력하세요");
      return;
    }

    try {
      setStatus("loading");
      setError(null);
      setTestcases([]);

      const formData = new FormData();
      formData.append("requirement", requirement);
      formData.append("requirement_id", "REQ-001");
      formData.append("summary", "테스트 요약");

      const data = await generateTestcase(formData);

      setTestcases(Array.isArray(data.testcases) ? data.testcases : []);
      setStatus("done");

    } catch (err) {
      setError(err.message || "요청 실패");
      setStatus("error");
    }
  };

  return (
    <div style={{ padding: 40 }}>
      
      <h2>테스트케이스 생성</h2>

      {/* 입력 */}
      <textarea
        value={requirement}
        onChange={(e) => setRequirement(e.target.value)}
        placeholder="요구사항 입력"
        style={{
          width: "100%",
          height: "120px",
          marginBottom: "20px",
        }}
      />

      {/* 버튼 */}
      <button onClick={handleGenerate}>
        {status === "loading" ? "생성 중..." : "생성"}
      </button>

      {/* 에러 */}
      {error && (
        <div style={{ color: "red", marginTop: "10px" }}>
          {error}
        </div>
      )}

      {/* 로딩 */}
      {status === "loading" && <p>⏳ 생성 중...</p>}

      {/* 결과 */}
      <div style={{ marginTop: "20px" }}>
        {testcases.length === 0 && status === "done" && (
          <p>결과 없음</p>
        )}

        {testcases.map((item, idx) => (
          <div
            key={idx}
            style={{
              border: "1px solid #ddd",
              padding: "10px",
              marginBottom: "10px",
            }}
          >
            <h3>{item.title}</h3>

            <p>
              <b>시나리오:</b> {item.scenario || "-"}
            </p>

            {item.steps && (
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