import { useState, useRef } from 'react';
import { useOutletContext } from 'react-router-dom';

const INITIAL_DOCUMENTS = [
  { id: 1, name: '로그인 API 명세서', status: 'done', aiEnabled: true },
  { id: 2, name: '결제 요구사항서', status: 'processing', aiEnabled: false },
  { id: 3, name: '사용자인증 기능목록', status: 'done', aiEnabled: true },
  { id: 4, name: '시스템 아키텍처 문서', status: 'waiting', aiEnabled: false },
];

const STATUS_CONFIG = {
  done: { label: '완료' },
  processing: { label: '처리 중' },
  waiting: { label: '대기 중' },
};

export default function RagManagePage() {
  const { isMobile } = useOutletContext();
  const [documents, setDocuments] = useState(INITIAL_DOCUMENTS);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const totalDocs = documents.length;
  const doneDocs = documents.filter((d) => d.status === 'done').length;
  const processingDocs = documents.filter((d) => d.status === 'processing').length;

  const addFiles = (files) => {
    const newDocs = Array.from(files).map((file) => ({
      id: Date.now() + Math.random(),
      name: file.name,
      status: 'waiting',
      aiEnabled: false,
    }));
    setDocuments((prev) => [...prev, ...newDocs]);
  };

  const handleFileChange = (e) => {
    if (e.target.files.length > 0) addFiles(e.target.files);
    e.target.value = '';
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files.length > 0) addFiles(e.dataTransfer.files);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => setIsDragging(false);

  const toggleAI = (id) => {
    setDocuments((prev) =>
      prev.map((d) => (d.id === id ? { ...d, aiEnabled: !d.aiEnabled } : d))
    );
  };

  const deleteDocument = (id) => {
    setDocuments((prev) => prev.filter((d) => d.id !== id));
  };

  return (
    <div style={{ ...styles.page, padding: isMobile ? '20px 16px' : '32px 48px' }}>
      <div style={styles.header}>
        <h2 style={{ ...styles.title, fontSize: isMobile ? 18 : 22 }}>문서 업로드</h2>
        {!isMobile && (
          <p style={styles.subtitle}>
            요구사항서, 기능 목록, API 명세서를 업로드하여 컨텍스트를 구성합니다 (Document Upload &amp; RAG)
          </p>
        )}
      </div>

      {/* Drop Zone */}
      <div
        style={{
          ...styles.dropZone,
          padding: isMobile ? '32px 16px' : '48px 24px',
          ...(isDragging ? styles.dropZoneActive : {}),
        }}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.xlsx,.yaml,.json"
          style={{ display: 'none' }}
          onChange={handleFileChange}
        />
        <div style={styles.uploadIconWrap}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#6366f1" strokeWidth="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </div>
        {!isMobile && <p style={styles.dropText}>파일을 드래그하여 업로드</p>}
        <p style={styles.dropSubText}>{isMobile ? '탭하여 파일 선택' : '또는 클릭하여 파일 선택'}</p>
        <button
          style={styles.selectBtn}
          onClick={(e) => {
            e.stopPropagation();
            fileInputRef.current?.click();
          }}
        >
          파일 선택
        </button>
        <p style={styles.supportText}>지원 형식: PDF, DOCX, XLSX, YAML, JSON (최대 10MB)</p>
      </div>

      {/* Stats */}
      <div style={{ ...styles.statsRow, flexDirection: isMobile ? 'column' : 'row' }}>
        <StatCard label="전체 문서" value={totalDocs} color="#4f46e5" isMobile={isMobile} />
        <StatCard label="파싱 완료" value={doneDocs} color="#16a34a" isMobile={isMobile} />
        <StatCard label="처리 중" value={processingDocs} color="#d97706" isMobile={isMobile} />
      </div>

      {/* Document List */}
      <div style={styles.tableCard}>
        <h3 style={styles.tableTitle}>업로드된 문서 목록</h3>
        {documents.length === 0 ? (
          <p style={styles.emptyText}>업로드된 문서가 없습니다.</p>
        ) : isMobile ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {documents.map((doc) => {
              const { label } = STATUS_CONFIG[doc.status] || {};
              return (
                <div key={doc.id} style={styles.docCard}>
                  <div style={styles.docCardTop}>
                    <span style={styles.docCardName}>📄 {doc.name}</span>
                    <span style={{ ...styles.statusBadge, ...statusBadgeStyle(doc.status) }}>
                      {label}
                    </span>
                  </div>
                  <div style={styles.docCardBottom}>
                    <div style={styles.docCardAI}>
                      <span style={styles.docCardAILabel}>AI 사용</span>
                      <Toggle enabled={doc.aiEnabled} disabled={doc.status !== 'done'} onToggle={() => toggleAI(doc.id)} />
                    </div>
                    <button style={styles.deleteBtn} onClick={() => deleteDocument(doc.id)}>
                      삭제
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <table style={styles.table}>
            <thead>
              <tr style={styles.theadRow}>
                <th style={styles.th}>문서명</th>
                <th style={{ ...styles.th, textAlign: 'center' }}>상태</th>
                <th style={{ ...styles.th, textAlign: 'center' }}>AI 사용</th>
                <th style={{ ...styles.th, textAlign: 'center' }}>삭제</th>
              </tr>
            </thead>
            <tbody>
              {documents.map((doc) => {
                const { label } = STATUS_CONFIG[doc.status] || {};
                return (
                  <tr key={doc.id} style={styles.tbodyRow}>
                    <td style={styles.td}>
                      <span style={styles.docIcon}>📄</span> {doc.name}
                    </td>
                    <td style={{ ...styles.td, textAlign: 'center' }}>
                      <span style={{ ...styles.statusBadge, ...statusBadgeStyle(doc.status) }}>
                        {label}
                      </span>
                    </td>
                    <td style={{ ...styles.td, textAlign: 'center' }}>
                      <Toggle enabled={doc.aiEnabled} disabled={doc.status !== 'done'} onToggle={() => toggleAI(doc.id)} />
                    </td>
                    <td style={{ ...styles.td, textAlign: 'center' }}>
                      <button style={styles.deleteBtn} onClick={() => deleteDocument(doc.id)}>
                        삭제
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

function StatCard({ label, value, color, isMobile }) {
  return (
    <div style={{ ...styles.statCard, flexDirection: isMobile ? 'row' : 'column', justifyContent: isMobile ? 'space-between' : 'flex-start', alignItems: isMobile ? 'center' : 'flex-start' }}>
      <p style={styles.statLabel}>{label}</p>
      <p style={{ ...styles.statValue, color }}>{value}</p>
    </div>
  );
}

function Toggle({ enabled, disabled, onToggle }) {
  return (
    <button
      onClick={disabled ? undefined : onToggle}
      style={{
        ...styles.toggle,
        backgroundColor: disabled ? '#e5e7eb' : enabled ? '#4f46e5' : '#d1d5db',
        justifyContent: enabled && !disabled ? 'flex-end' : 'flex-start',
        cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.5 : 1,
      }}
      title={disabled ? '처리 완료 후 활성화 가능' : enabled ? 'ON' : 'OFF'}
    >
      <span style={styles.toggleKnob} />
    </button>
  );
}

function statusBadgeStyle(status) {
  if (status === 'done') return { backgroundColor: '#dcfce7', color: '#16a34a' };
  if (status === 'processing') return { backgroundColor: '#fef9c3', color: '#d97706' };
  return { backgroundColor: '#f3f4f6', color: '#6b7280' };
}

const styles = {
  page: {
    maxWidth: 1400,
    width: '100%',
    margin: '0 auto',
    fontFamily: 'sans-serif',
    color: '#111827',
    boxSizing: 'border-box',
  },
  header: { marginBottom: 24 },
  title: { fontWeight: 700, margin: '0 0 6px' },
  subtitle: { fontSize: 13, color: '#6b7280', margin: 0 },
  dropZone: {
    border: '2px dashed #c7d2fe',
    borderRadius: 12,
    textAlign: 'center',
    cursor: 'pointer',
    background: '#f8f9ff',
    marginBottom: 24,
    transition: 'border-color 0.2s, background 0.2s',
  },
  dropZoneActive: {
    borderColor: '#4f46e5',
    background: '#eef2ff',
  },
  uploadIconWrap: {
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    background: '#e0e7ff',
    borderRadius: '50%',
    width: 56,
    height: 56,
    marginBottom: 8,
  },
  dropText: { fontSize: 15, fontWeight: 600, margin: '8px 0 4px' },
  dropSubText: { fontSize: 13, color: '#9ca3af', margin: '0 0 16px' },
  selectBtn: {
    background: '#4f46e5',
    color: '#fff',
    border: 'none',
    borderRadius: 8,
    padding: '10px 24px',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
    marginBottom: 12,
  },
  supportText: { fontSize: 12, color: '#9ca3af', margin: 0 },
  statsRow: {
    display: 'flex',
    gap: 16,
    marginBottom: 24,
  },
  statCard: {
    flex: 1,
    background: '#fff',
    border: '1px solid #e5e7eb',
    borderRadius: 12,
    padding: '20px 24px',
    display: 'flex',
  },
  statLabel: { fontSize: 13, color: '#6b7280', margin: '0 0 8px' },
  statValue: { fontSize: 28, fontWeight: 700, margin: 0 },
  tableCard: {
    background: '#fff',
    border: '1px solid #e5e7eb',
    borderRadius: 12,
    padding: '24px',
  },
  tableTitle: { fontSize: 16, fontWeight: 600, margin: '0 0 16px' },
  emptyText: { color: '#9ca3af', textAlign: 'center', padding: '32px 0' },
  table: { width: '100%', borderCollapse: 'collapse' },
  theadRow: { borderBottom: '1px solid #e5e7eb' },
  th: {
    padding: '10px 12px',
    fontSize: 13,
    fontWeight: 600,
    color: '#6b7280',
    textAlign: 'left',
  },
  tbodyRow: { borderBottom: '1px solid #f3f4f6' },
  td: { padding: '14px 12px', fontSize: 14, verticalAlign: 'middle' },
  docIcon: { marginRight: 6 },
  statusBadge: {
    display: 'inline-block',
    padding: '3px 10px',
    borderRadius: 999,
    fontSize: 12,
    fontWeight: 600,
  },
  toggle: {
    display: 'inline-flex',
    alignItems: 'center',
    width: 44,
    height: 24,
    borderRadius: 999,
    border: 'none',
    cursor: 'pointer',
    padding: '2px',
    transition: 'background-color 0.2s',
  },
  toggleKnob: {
    width: 20,
    height: 20,
    borderRadius: '50%',
    background: '#fff',
    boxShadow: '0 1px 3px rgba(0,0,0,0.2)',
    display: 'block',
  },
  deleteBtn: {
    background: '#ef4444',
    color: '#fff',
    border: 'none',
    borderRadius: 6,
    padding: '6px 14px',
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer',
  },
  // 모바일 카드
  docCard: {
    border: '1px solid #e5e7eb',
    borderRadius: 10,
    padding: '14px 16px',
    display: 'flex',
    flexDirection: 'column',
    gap: 12,
    background: '#fafafa',
  },
  docCardTop: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  docCardName: { fontSize: 14, fontWeight: 500, flex: 1, wordBreak: 'break-all' },
  docCardBottom: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  docCardAI: { display: 'flex', alignItems: 'center', gap: 8 },
  docCardAILabel: { fontSize: 13, color: '#6b7280' },
};
