// features/qa/api.js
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