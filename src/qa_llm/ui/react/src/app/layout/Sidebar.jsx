import { Link } from "react-router-dom";

export default function Sidebar() {
  return (
    <div style={{ width: "200px", borderRight: "1px solid #ddd", padding: "20px" }}>
      <div style={{ marginBottom: "20px", fontWeight: "bold" }}>
        QA-LLM
      </div>

      <nav style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
        <Link to="/generate">테스트케이스 생성</Link>
        <Link to="/rag">문서 업로드</Link>
        <Link to="/export">문서 내보내기</Link>
      </nav>
    </div>
  );
}