from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from qa_llm.api.main import app


client = TestClient(app)


def assert_status(resp, expected: int, ctx: str):
    if resp.status_code != expected:
        raise AssertionError(f"{ctx} failed: {resp.status_code} {resp.text}")


def main() -> None:
    profile_name = f"session-smoke-{uuid.uuid4().hex[:8]}"

    # 1) profile 생성
    resp = client.post("/profiles", json={"name": profile_name})
    assert_status(resp, 200, "create profile")
    profile = resp.json()
    profile_id = profile["profile_id"]

    # 2) session 두 개 생성
    resp = client.post(f"/profiles/{profile_id}/sessions", json={"title": "smoke-session-a"})
    assert_status(resp, 200, "create session a")
    session_a_id = resp.json()["session_id"]

    resp = client.post(f"/profiles/{profile_id}/sessions", json={"title": "smoke-session-b"})
    assert_status(resp, 200, "create session b")
    session_b_id = resp.json()["session_id"]

    # 3) requirement upsert/get
    req_payload = {
        "session_id": session_a_id,
        "requirement_id": f"REQ-SMOKE-{uuid.uuid4().hex[:6]}",
        "description": "smoke test requirement",
        "title": "smoke",
    }
    resp = client.post("/requirements", json=req_payload)
    assert_status(resp, 200, "upsert requirement")

    resp = client.get(f"/requirements/{req_payload['requirement_id']}", params={"session_id": session_a_id})
    assert_status(resp, 200, "get requirement")

    # 4) 신규 표준 채팅 경로
    resp = client.post(
        f"/sessions/{session_a_id}/messages",
        json={"message": "세션 A 질문", "history_limit": 20},
    )
    assert_status(resp, 200, "post session message a")

    # 5) 기존 /chat 호환 경로
    resp = client.post(
        "/chat",
        json={"session_id": session_a_id, "message": "호환 경로 테스트", "history_limit": 20},
    )
    assert_status(resp, 200, "legacy /chat")

    # 6) 세션 B 채팅
    resp = client.post(
        f"/sessions/{session_b_id}/messages",
        json={"message": "세션 B 질문", "history_limit": 20},
    )
    assert_status(resp, 200, "post session message b")

    # 7) 세션별 메시지 분리 확인
    resp_a = client.get(f"/sessions/{session_a_id}/messages", params={"limit": 20})
    assert_status(resp_a, 200, "get messages a")
    msgs_a = resp_a.json().get("messages", [])

    resp_b = client.get(f"/sessions/{session_b_id}/messages", params={"limit": 20})
    assert_status(resp_b, 200, "get messages b")
    msgs_b = resp_b.json().get("messages", [])

    if not any("세션 A 질문" in m.get("content", "") for m in msgs_a):
        raise AssertionError("session A messages not found in session A")

    if any("세션 A 질문" in m.get("content", "") for m in msgs_b):
        raise AssertionError("cross-session leak: session A message found in session B")

    # 8) invalid session check
    fake_session_id = str(uuid.uuid4())
    resp = client.get("/requirements", params={"session_id": fake_session_id})
    assert_status(resp, 404, "invalid session check(requirements)")

    # 9) exports list valid/invalid session
    resp = client.get("/exports", params={"session_id": session_a_id, "limit": 5})
    assert_status(resp, 200, "list exports(valid session)")

    resp = client.get("/exports", params={"session_id": fake_session_id, "limit": 5})
    assert_status(resp, 404, "list exports(invalid session)")

    # cleanup
    resp = client.delete(f"/sessions/{session_a_id}")
    assert_status(resp, 200, "delete session a")

    resp = client.delete(f"/sessions/{session_b_id}")
    assert_status(resp, 200, "delete session b")

    resp = client.delete(f"/profiles/{profile_id}")
    if resp.status_code not in (200, 404):
        raise AssertionError(f"delete profile failed: {resp.status_code} {resp.text}")

    print("session_api_smoke_test: PASS")


if __name__ == "__main__":
    main()
