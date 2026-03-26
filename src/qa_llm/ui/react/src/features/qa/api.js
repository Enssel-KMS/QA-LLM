// features/qa/api.js
export async function generateTestcaseStream(formData, onEvent) {
  const res = await fetch("/api/qa/generate/stream", {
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

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop();

    for (const line of lines) {
      if (line.startsWith("data: ")) {
        const jsonStr = line.slice(6).trim();
        if (jsonStr) {
          try {
            onEvent(JSON.parse(jsonStr));
          } catch (_) {}
        }
      }
    }
  }
}

export async function generateTestcase(formData) {
  const res = await fetch("/api/qa/generate", {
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
    throw new Error(data?.error || `HTTP ${res.status}`);
  }

  return data;
}