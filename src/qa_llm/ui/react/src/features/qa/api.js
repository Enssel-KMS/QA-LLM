const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

async function request(url, options = {}) {
  const res = await fetch(`${API_BASE_URL}${url}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  let text = await res.text();

  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    throw new Error(text || "서버 응답 파싱 실패");
  }

  if (!res.ok) {
    throw new Error(data?.detail || `HTTP ${res.status}`);
  }

  return data;
}


export async function uploadFiles(sessionId, files, isRag = true) {
  const formData = new FormData();
  formData.append("session_id", sessionId);
  formData.append("is_rag", String(isRag));
  files.forEach((file) => formData.append("files", file));

  const res = await fetch(`${API_BASE_URL}/api/qa/files/upload`, {
    method: "POST",
    body: formData,
  });

  let text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    throw new Error(text || "서버 응답 파싱 실패");
  }

  if (!res.ok) {
    throw new Error(data?.detail || `HTTP ${res.status}`);
  }

  return data;
}

export async function generateTestcaseStream(formData, onEvent) {
  const res = await fetch(`${API_BASE_URL}/api/qa/generate/stream`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  const handleLine = (line) => {
    if (!line.startsWith("data: ")) return;

    const jsonStr = line.slice(6).trim();
    if (!jsonStr) return;

    try {
      onEvent(JSON.parse(jsonStr));
    } catch (_) {}
  };

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      buffer += decoder.decode();
      if (buffer.trim()) {
        for (const line of buffer.split("\n")) {
          handleLine(line);
        }
      }
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop();

    for (const line of lines) {
      handleLine(line);
    }
  }
}

export async function generateTestcase(formData) {
  const res = await fetch(`${API_BASE_URL}/api/qa/generate`, {
    method: "POST",
    body: formData,
  });

  let text = await res.text();

  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    throw new Error(text || "서버 응답 파싱 실패");
  }

  if (!res.ok) {
    throw new Error(data?.detail || `HTTP ${res.status}`);
  }

  return data;
}

export async function fetchProfiles() {
  return request("/api/profiles", {
    method: "GET",
  });
}


export async function createProfile(name, color) {
  return request("/api/profiles", {
    method: "POST",
    body: JSON.stringify({ name, color }),
  });
}


export async function fetchSessions(profileId) {
  return request(`/api/profiles/${profileId}/sessions`, {
    method: "GET",
  });
}


export async function createSession(profileId, title) {
  return request(`/api/profiles/${profileId}/sessions`, {
    method: "POST",
    body: JSON.stringify({ title }), 
  });
}


export async function deleteSession(sessionId) {
  return request(`/api/sessions/${sessionId}`, {
    method: "DELETE",
  });
}

export async function deleteProfile(profileId) {
  return request(`/api/profiles/${profileId}`, {
    method: "DELETE",
  });
}

export async function updateProfile(profileId, name, color) {
  return request(`/api/profiles/${profileId}`, {
    method: "PATCH",
    body: JSON.stringify({ name, color }),
  });
}

export async function updateSessionTitle(sessionId, title) {
  return request(`/api/sessions/${sessionId}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
}

export async function sendChat(message, sessionId) {
  return request(`/api/sessions/${sessionId}/messages`, {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export async function fetchSessionMessages(sessionId, limit = 100) {
  const safeLimit = Math.max(1, Math.min(limit, 200));
  return request(`/api/sessions/${sessionId}/messages?limit=${safeLimit}`, {
    method: "GET",
  });
}

export async function fetchRequirements(sessionId) {
  return request(`/api/requirements?session_id=${sessionId}`, {
    method: "GET",
  });
}

export async function uploadTextContext(sessionId, text) {
  const formData = new FormData();
  formData.append("session_id", sessionId);
  formData.append("text", text);

  const res = await fetch(`${API_BASE_URL}/api/qa/context/text`, {
    method: "POST",
    body: formData,
  });

  let data;
  try {
    data = await res.json();
  } catch {
    throw new Error("서버 응답 파싱 실패");
  }

  if (!res.ok) {
    throw new Error(data?.detail || `HTTP ${res.status}`);
  }

  return data;
}

export async function updateReviewStatus(sessionId, testcaseIds) {
  return request("/api/testcases/review", {
    method: "PATCH",
    body: JSON.stringify({ session_id: sessionId, testcase_ids: testcaseIds }),
  });
}

export async function fetchTestcases(sessionId, reviewStatus) {
  const params = new URLSearchParams({
    session_id: sessionId,
  });

  if (reviewStatus) {
    params.append("review_status", reviewStatus);
  }

  return request(`/api/testcases?${params.toString()}`, {
    method: "GET",
  });
}

export async function fetchDocuments(sessionId) {
  return request(`/api/documents?session_id=${sessionId}`, {
    method: "GET",
  });
}

export async function setDocumentAiEnabled(documentId, sessionId, aiEnabled) {
  return request(`/api/documents/${documentId}/ai-enabled`, {
    method: "PATCH",
    body: JSON.stringify({ session_id: sessionId, ai_enabled: aiEnabled }),
  });
}

export async function deleteDocument(documentId, sessionId) {
  return request(`/api/documents/${documentId}?session_id=${sessionId}`, {
    method: "DELETE",
  });
}

export async function updateTestcase(sessionId, testcaseId, fields) {
  return request(`/api/testcases/${testcaseId}`, {
    method: "PUT",
    body: JSON.stringify({ session_id: sessionId, ...fields }),
  });
}

export async function deleteTestcase(sessionId, testcaseId) {
  return request(`/api/testcases/${testcaseId}?session_id=${sessionId}`, {
    method: "DELETE",
  });
}
