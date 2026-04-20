import { useState, useRef, useEffect, useCallback } from 'react';
import { useOutletContext } from 'react-router-dom';
import { useQaStore } from '../features/qa/store';
import {
  fetchDocuments,
  uploadFiles,
  setDocumentAiEnabled,
  deleteDocument as deleteDocApi,
} from '../features/qa/api';


const STATUS_CONFIG = {
  done: { label: '완료' },
  processing: { label: '처리 중' },
  waiting: { label: '대기 중' },
};

const POLL_INTERVAL_MS = 2000;

const mapDocs = (apiDocs) =>
  (apiDocs || []).map((doc) => ({
    id: doc.document_id,
    name: doc.file_name,
    status: doc.upload_status === 'ready' ? 'done' : doc.upload_status === 'processing' ? 'processing' : 'waiting',
    aiEnabled: doc.ai_enabled,
  }));

export default function RagManagePage() {
  const { isMobile } = useOutletContext();

  const { activeSessionId, documentsBySession, setDocumentsForSession } = useQaStore();

  // store에서 읽어 탭 전환 시 깜빡임 방지
  const documents = documentsBySession[activeSessionId] || [];

  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [showErrorModal, setShowErrorModal] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null); // { id, name }
  const fileInputRef = useRef(null);

  const ALLOWED_EXTENSIONS = ['pdf', 'docx', 'xlsx', 'json', 'yaml'];

  const validateFiles = (files) => {
    const invalid = files.filter((f) => {
      const ext = f.name.split('.').pop().toLowerCase();
      return !ALLOWED_EXTENSIONS.includes(ext);
    });
    return invalid;
  };

  const refreshDocuments = useCallback(async () => {
    if (!activeSessionId) return [];
    const res = await fetchDocuments(activeSessionId);
    const mapped = mapDocs(res.documents);
    setDocumentsForSession(activeSessionId, mapped);
    return mapped;
  }, [activeSessionId, setDocumentsForSession]);

  // 세션 변경 시 문서 목록 로드 (캐시가 있으면 즉시 표시 후 백그라운드 갱신)
  useEffect(() => {
    if (!activeSessionId) return;
    refreshDocuments();
  }, [activeSessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  // 처리 중 문서가 있으면 폴링
  useEffect(() => {
    const hasProcessing = documents.some((d) => d.status === 'processing');
    if (!hasProcessing || !activeSessionId) return;

    const timer = setInterval(async () => {
      const updated = await refreshDocuments();
      if (!updated.some((d) => d.status === 'processing')) {
        clearInterval(timer);
      }
    }, POLL_INTERVAL_MS);

    return () => clearInterval(timer);
  }, [documents, activeSessionId, refreshDocuments]);

  const totalDocs = documents.filter((d) => !d._optimistic).length;
  const doneDocs = documents.filter((d) => d.status === 'done').length;
  const processingDocs = documents.filter((d) => d.status === 'processing').length;

  const handleUpload = async (files) => {
    if (!files.length || !activeSessionId || uploading) return;

    const invalidFiles = validateFiles(files);
    if (invalidFiles.length > 0) {
      setShowErrorModal(true);
      return;
    }

    // Optimistic UI: 즉시 처리 중으로 표시
    const optimisticDocs = files.map((f) => ({
      id: `optimistic-${f.name}-${Date.now()}`,
      name: f.name,
      status: 'processing',
      aiEnabled: true,
      _optimistic: true,
    }));
    setDocumentsForSession(activeSessionId, [...documents, ...optimisticDocs]);

    setUploading(true);
    try {
      await uploadFiles(activeSessionId, files);
      await refreshDocuments();
    } catch (err) {
      // 업로드 실패 시 optimistic 항목 제거
      setDocumentsForSession(activeSessionId, documents);
    } finally {
      setUploading(false);
    }
  };

  const handleFileChange = async (e) => {
    const files = Array.from(e.target.files);
    await handleUpload(files);
    e.target.value = '';
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    setIsDragging(false);
    const files = Array.from(e.dataTransfer.files);
    await handleUpload(files);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => setIsDragging(false);

  const toggleAI = async (id) => {
    const doc = documents.find((d) => d.id === id);
    if (!doc) return;

    const prevDocs = documents;
    const newAiEnabled = !doc.aiEnabled;

    // 즉시 UI 반영 (ON→OFF: 토글만, OFF→ON: 토글 + 처리 중 표시)
    setDocumentsForSession(
      activeSessionId,
      documents.map((d) =>
        d.id === id
          ? { ...d, aiEnabled: newAiEnabled, ...(newAiEnabled ? { status: 'processing' } : {}) }
          : d
      )
    );

    try {
      await setDocumentAiEnabled(id, activeSessionId, newAiEnabled);
      await refreshDocuments();
    } catch (err) {
      // 실패 시 원복
      setDocumentsForSession(activeSessionId, prevDocs);
    }
  };

  const deleteDocument = async (id) => {
    const prev = documents;
    setDocumentsForSession(activeSessionId, documents.filter((d) => d.id !== id));
    setDeleteTarget(null);
    try {
      await deleteDocApi(id, activeSessionId);
    } catch (err) {
      setDocumentsForSession(activeSessionId, prev);
    }
  };

  return (
    <div style={{ ...styles.page, padding: isMobile ? '20px 16px' : '32px 48px' }}>
      <div style={styles.header}>
        <h2 style={{ ...styles.title, fontSize: isMobile ? 18 : 22 }}>문서 업로드</h2>
        {!isMobile && (
          <p style={styles.subtitle}>
            사내 문서를 업로드하면 AI가 이를 기반으로 더 정확한 답변과 테스트 케이스를 생성합니다
          </p>
        )}
      </div>

      {/* Drop Zone */}
      <div
        style={{
          ...styles.dropZone,
          padding: isMobile ? '32px 16px' : '48px 24px',
          ...(isDragging ? styles.dropZoneActive : {}),
          pointerEvents: uploading ? 'none' : 'auto',
        }}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !uploading && fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.xlsx,.yaml,.json"
          style={{ display: 'none' }}
          onChange={handleFileChange}
          disabled={uploading}
        />
        <div style={styles.uploadIconWrap}>
          {uploading ? (
            <Spinner />
          ) : (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#6366f1" strokeWidth="2">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
          )}
        </div>
        {!isMobile && (
          <p style={styles.dropText}>{uploading ? '업로드 중...' : '파일을 드래그하여 업로드'}</p>
        )}
        <p style={styles.dropSubText}>{isMobile ? '탭하여 파일 선택' : '또는 클릭하여 파일 선택'}</p>
        <button
          style={{ ...styles.selectBtn, opacity: uploading ? 0.6 : 1 }}
          onClick={(e) => {
            e.stopPropagation();
            if (!uploading) fileInputRef.current?.click();
          }}
          disabled={uploading}
        >
          {uploading ? '업로드 중...' : '파일 선택'}
        </button>
        <p style={styles.supportText}>지원 형식: PDF, DOCX, XLSX, YAML, JSON </p>
      </div>

      {/* Stats */}
      <div style={{ ...styles.statsRow, flexDirection: isMobile ? 'column' : 'row' }}>
        <StatCard label="전체 문서" value={totalDocs} color="#4f46e5" isMobile={isMobile} />
        <StatCard label="사용 가능" value={doneDocs} color="#16a34a" isMobile={isMobile} />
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
                      {doc.status === 'processing' && <InlineSpinner />}
                      {label}
                    </span>
                  </div>
                  <div style={styles.docCardBottom}>
                    <div style={styles.docCardAI}>
                      <span style={styles.docCardAILabel}>AI 사용</span>
                      <Toggle enabled={doc.aiEnabled} disabled={doc.status !== 'done'} onToggle={() => toggleAI(doc.id)} />
                    </div>
                    <button
                      style={{ ...styles.deleteBtn, opacity: doc._optimistic ? 0.4 : 1 }}
                      onClick={() => !doc._optimistic && setDeleteTarget({ id: doc.id, name: doc.name })}
                      disabled={!!doc._optimistic}
                    >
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
                      <span style={{ ...styles.statusBadge, ...statusBadgeStyle(doc.status), display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                        {doc.status === 'processing' && <InlineSpinner />}
                        {label}
                      </span>
                    </td>
                    <td style={{ ...styles.td, textAlign: 'center' }}>
                      <Toggle enabled={doc.aiEnabled} disabled={doc.status !== 'done'} onToggle={() => toggleAI(doc.id)} />
                    </td>
                    <td style={{ ...styles.td, textAlign: 'center' }}>
                      <button
                        style={{ ...styles.deleteBtn, opacity: doc._optimistic ? 0.4 : 1 }}
                        onClick={() => !doc._optimistic && setDeleteTarget({ id: doc.id, name: doc.name })}
                        disabled={!!doc._optimistic}
                      >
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

      {deleteTarget && (
        <div style={styles.modalOverlay} onClick={() => setDeleteTarget(null)}>
          <div style={styles.modalBox} onClick={(e) => e.stopPropagation()}>
            <div style={{ ...styles.modalIconWrap, background: '#fef2f2' }}>
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="2" strokeLinecap="round">
                <polyline points="3 6 5 6 21 6" />
                <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                <path d="M10 11v6M14 11v6" />
                <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
              </svg>
            </div>
            <p style={styles.modalTitle}>문서 삭제</p>
            <p style={styles.modalMessage}>아래 문서를 삭제하시겠습니까?</p>
            <p style={styles.deleteTargetName}>{deleteTarget.name}</p>
            <p style={{ fontSize: 12, color: '#9ca3af', margin: '0 0 24px' }}>삭제 후 복구할 수 없습니다.</p>
            <div style={{ display: 'flex', gap: 10 }}>
              <button style={styles.cancelBtn} onClick={() => setDeleteTarget(null)}>취소</button>
              <button style={styles.confirmDeleteBtn} onClick={() => deleteDocument(deleteTarget.id)}>삭제</button>
            </div>
          </div>
        </div>
      )}

      {showErrorModal && (
        <div style={styles.modalOverlay} onClick={() => setShowErrorModal(false)}>
          <div style={styles.modalBox} onClick={(e) => e.stopPropagation()}>
            <div style={styles.modalIconWrap}>
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="2" strokeLinecap="round">
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="7" x2="12" y2="13" />
                <circle cx="12" cy="17" r="0.5" fill="#dc2626" stroke="#dc2626" strokeWidth="1.5" />
              </svg>
            </div>
            <p style={styles.modalTitle}>파일 형식 오류</p>
            <p style={styles.modalMessage}>지원하지 않는 형식의 파일입니다.</p>
            <p style={styles.modalSub}>지원 형식: PDF, DOCX, XLSX, YAML, JSON</p>
            <button style={styles.modalBtn} onClick={() => setShowErrorModal(false)}>확인</button>
          </div>
        </div>
      )}
    </div>
  );
}

function Spinner() {
  return (
    <div style={styles.spinner} />
  );
}

function InlineSpinner() {
  return (
    <span style={styles.inlineSpinner} />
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
  modalOverlay: {
    position: 'fixed',
    inset: 0,
    background: 'rgba(0,0,0,0.45)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
  },
  modalBox: {
    background: '#fff',
    borderRadius: 16,
    padding: '36px 40px',
    textAlign: 'center',
    boxShadow: '0 20px 60px rgba(0,0,0,0.2)',
    minWidth: 300,
    maxWidth: 360,
  },
  modalIconWrap: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    background: '#fef2f2',
    borderRadius: '50%',
    width: 64,
    height: 64,
    margin: '0 auto 16px',
  },
  modalTitle: { fontSize: 18, fontWeight: 700, color: '#111827', margin: '0 0 8px' },
  modalMessage: { fontSize: 15, color: '#374151', margin: '0 0 6px' },
  modalSub: { fontSize: 13, color: '#9ca3af', margin: '0 0 24px' },
  modalBtn: {
    background: '#4f46e5',
    color: '#fff',
    border: 'none',
    borderRadius: 8,
    padding: '10px 32px',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
    width: '100%',
  },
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
  deleteTargetName: {
    fontSize: 14,
    fontWeight: 600,
    color: '#111827',
    background: '#f3f4f6',
    borderRadius: 8,
    padding: '8px 14px',
    margin: '0 0 10px',
    wordBreak: 'break-all',
  },
  cancelBtn: {
    flex: 1,
    background: '#f3f4f6',
    color: '#374151',
    border: 'none',
    borderRadius: 8,
    padding: '10px 0',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
  },
  confirmDeleteBtn: {
    flex: 1,
    background: '#ef4444',
    color: '#fff',
    border: 'none',
    borderRadius: 8,
    padding: '10px 0',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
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
  spinner: {
    width: 24,
    height: 24,
    border: '3px solid #c7d2fe',
    borderTop: '3px solid #4f46e5',
    borderRadius: '50%',
    animation: 'spin 0.8s linear infinite',
  },
  inlineSpinner: {
    display: 'inline-block',
    width: 10,
    height: 10,
    border: '2px solid #fde68a',
    borderTop: '2px solid #d97706',
    borderRadius: '50%',
    animation: 'spin 0.8s linear infinite',
    verticalAlign: 'middle',
  },
};
