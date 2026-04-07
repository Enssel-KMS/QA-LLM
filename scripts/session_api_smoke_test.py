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

    # 2) session 생성
    resp = client.post(f"/profiles/{profile_id}/sessions", json={"title": "smoke-session"})
    assert_status(resp, 200, "create session")
    session = resp.json()
    session_id = session["session_id"]

    # 3) 빈 requirement 목록
    resp = client.get("/requirements", params={"session_id": session_id})
    assert_status(resp, 200, "list requirements(empty)")

    # 4) requirement upsert
    req_payload = {
        "session_id": session_id,
        "requirement_id": f"REQ-SMOKE-{uuid.uuid4().hex[:6]}",
        "description": "smoke test requirement",
        "title": "smoke",
    }
    resp = client.post("/requirements", json=req_payload)
    assert_status(resp, 200, "upsert requirement")

    # 5) requirement get
    resp = client.get(f"/requirements/{req_payload['requirement_id']}", params={"session_id": session_id})
    assert_status(resp, 200, "get requirement")

    # 6) invalid session check
    fake_session_id = str(uuid.uuid4())
    resp = client.get("/requirements", params={"session_id": fake_session_id})
    assert_status(resp, 404, "invalid session check(requirements)")

    # 7) exports list valid/invalid session
    resp = client.get("/exports", params={"session_id": session_id, "limit": 5})
    assert_status(resp, 200, "list exports(valid session)")

    resp = client.get("/exports", params={"session_id": fake_session_id, "limit": 5})
    assert_status(resp, 404, "list exports(invalid session)")

    # cleanup
    resp = client.delete(f"/sessions/{session_id}")
    assert_status(resp, 200, "delete session")

    resp = client.delete(f"/profiles/{profile_id}")
    if resp.status_code not in (200, 404):
        raise AssertionError(f"delete profile failed: {resp.status_code} {resp.text}")

    print("session_api_smoke_test: PASS")


if __name__ == "__main__":
    main()
