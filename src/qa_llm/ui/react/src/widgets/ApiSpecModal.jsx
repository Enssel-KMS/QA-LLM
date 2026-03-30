// widgets/ApiSpecModal.jsx
import { useRef, useState } from "react";

function FileIcon({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  );
}

function PlusIcon({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <line x1="12" y1="5" x2="12" y2="19" />
      <line x1="5" y1="12" x2="19" y2="12" />
    </svg>
  );
}

export default function ApiSpecModal({ onClose, onAdd }) {
  const [specFiles, setSpecFiles] = useState([]);
  const [specText, setSpecText] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const newFiles = Array.from(e.target.files);
    setSpecFiles((prev) => [...prev, ...newFiles]);
    e.target.value = "";
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const dropped = Array.from(e.dataTransfer.files);
    setSpecFiles((prev) => [...prev, ...dropped]);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => setIsDragging(false);

  const removeFile = (idx) => setSpecFiles((prev) => prev.filter((_, i) => i !== idx));

  const handleAdd = () => {
    if (specFiles.length === 0 && !specText.trim()) return;
    onAdd({ files: specFiles, text: specText.trim() });
    onClose();
  };

  const canAdd = specFiles.length > 0 || specText.trim();

  return (
    <div
      style={{
        position: "fixed", inset: 0, zIndex: 1000,
        background: "rgba(0,0,0,0.4)",
        display: "flex", alignItems: "center", justifyContent: "center",
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div style={{
        background: "#fff", borderRadius: 14, width: "100%", maxWidth: 480,
        boxShadow: "0 8px 32px rgba(0,0,0,0.18)",
        display: "flex", flexDirection: "column",
        fontFamily: "'Pretendard', 'Noto Sans KR', -apple-system, sans-serif",
      }}>
        {/* 헤더 */}
        <div style={{
          display: "flex", alignItems: "center", justifyContent: "space-between",
          padding: "18px 22px 14px",
          borderBottom: "1px solid #f3f4f6",
        }}>
          <span style={{ fontWeight: 700, fontSize: 16, color: "#111827" }}>API 명세서 추가하기</span>
          <button
            onClick={onClose}
            style={{
              background: "none", border: "none", cursor: "pointer",
              color: "#9ca3af", fontSize: 22, lineHeight: 1, padding: "0 4px",
              display: "flex", alignItems: "center",
            }}
          >×</button>
        </div>

        {/* 바디 */}
        <div style={{ padding: "18px 22px 20px", display: "flex", flexDirection: "column", gap: 16 }}>
          {/* 설명 */}
          <p style={{ margin: 0, fontSize: 13, color: "#6b7280", lineHeight: 1.6 }}>
            파일을 첨부하거나 API 명세를 붙여넣기하여 테스트할 API 스펙을 추가하세요.
          </p>

          {/* 파일 드롭 영역 */}
          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
            style={{
              border: `2px dashed ${isDragging ? "#3b82f6" : "#d1d5db"}`,
              borderRadius: 10,
              padding: "20px 16px",
              cursor: "pointer",
              display: "flex", flexDirection: "column",
              alignItems: "center", justifyContent: "center", gap: 6,
              background: isDragging ? "#eff6ff" : "#fafafa",
              transition: "all 0.15s",
              minHeight: 90,
            }}
          >
            <div style={{
              width: 32, height: 32, borderRadius: 8,
              background: isDragging ? "#dbeafe" : "#f3f4f6",
              display: "flex", alignItems: "center", justifyContent: "center",
              color: isDragging ? "#3b82f6" : "#9ca3af",
              transition: "all 0.15s",
            }}>
              <PlusIcon size={18} />
            </div>
            <span style={{ fontSize: 13, color: isDragging ? "#3b82f6" : "#6b7280", fontWeight: 500 }}>
              API 명세 파일을 첨부하세요.
            </span>
            <span style={{ fontSize: 11, color: "#9ca3af" }}>.yaml / .yml / .json / .txt 지원</span>
          </div>
          <input
            ref={fileInputRef}
            type="file" multiple
            accept=".yaml,.yml,.json,.txt"
            onChange={handleFileChange}
            style={{ display: "none" }}
          />

          {/* 첨부된 파일 목록 */}
          {specFiles.length > 0 && (
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {specFiles.map((file, i) => (
                <div key={i} style={{
                  display: "flex", alignItems: "center", justifyContent: "space-between",
                  background: "#eff6ff", border: "1px solid #bfdbfe",
                  borderRadius: 8, padding: "7px 12px",
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                    <span style={{ color: "#3b82f6", flexShrink: 0 }}><FileIcon size={14} /></span>
                    <span style={{ fontSize: 13, color: "#1e40af", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {file.name}
                    </span>
                  </div>
                  <button onClick={() => removeFile(i)} style={{
                    background: "none", border: "none", cursor: "pointer",
                    color: "#9ca3af", fontSize: 17, lineHeight: 1, padding: "0 2px",
                    flexShrink: 0,
                  }}>×</button>
                </div>
              ))}
            </div>
          )}

          {/* 구분선 */}
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ flex: 1, height: 1, background: "#e5e7eb" }} />
            <span style={{ fontSize: 12, color: "#9ca3af" }}>또는</span>
            <div style={{ flex: 1, height: 1, background: "#e5e7eb" }} />
          </div>

          {/* 텍스트 입력 */}
          <div>
            <div style={{ fontSize: 12, fontWeight: 600, color: "#374151", marginBottom: 6 }}>텍스트로 직접 입력</div>
            <textarea
              value={specText}
              onChange={(e) => setSpecText(e.target.value)}
              placeholder={`{ "endpoint": "/api/login",\n  "method": "POST",\n  "request": { ... }`}
              rows={5}
              style={{
                width: "100%", boxSizing: "border-box",
                border: "1px solid #e5e7eb", borderRadius: 8,
                padding: "10px 12px", fontSize: 12,
                fontFamily: "'JetBrains Mono', 'Fira Code', 'Consolas', monospace",
                color: "#374151", background: "#fafafa",
                resize: "vertical", lineHeight: 1.6,
                outline: "none", minHeight: 110,
              }}
              onFocus={(e) => { e.target.style.borderColor = "#3b82f6"; e.target.style.background = "#fff"; }}
              onBlur={(e) => { e.target.style.borderColor = "#e5e7eb"; e.target.style.background = "#fafafa"; }}
            />
          </div>
        </div>

        {/* 푸터 */}
        <div style={{
          display: "flex", justifyContent: "flex-end", gap: 8,
          padding: "12px 22px 18px",
          borderTop: "1px solid #f3f4f6",
        }}>
          <button
            onClick={onClose}
            style={{
              background: "#f3f4f6", border: "none", borderRadius: 8,
              padding: "8px 20px", fontSize: 14, fontWeight: 500,
              color: "#374151", cursor: "pointer",
            }}
          >취소</button>
          <button
            onClick={handleAdd}
            disabled={!canAdd}
            style={{
              background: canAdd ? "#3b82f6" : "#bfdbfe",
              border: "none", borderRadius: 8,
              padding: "8px 24px", fontSize: 14, fontWeight: 600,
              color: "#fff", cursor: canAdd ? "pointer" : "default",
              transition: "background 0.15s",
            }}
          >추가</button>
        </div>
      </div>
    </div>
  );
}
