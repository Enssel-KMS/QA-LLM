from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import List, Dict, Any
from uuid import UUID

import yaml

from qa_llm.rag.schemas import Chunk


def load_api_spec_bytes(content: bytes, filename: str, session_id: UUID) -> Dict[str, Any]:
    file_hash = hashlib.sha256(content).hexdigest()
    text = content.decode("utf-8")
    if filename.endswith(".json"):
        data = json.loads(text)
    elif filename.endswith((".yaml", ".yml")):
        data = yaml.safe_load(text)
    else:
        raise ValueError("지원하지 않는 파일 형식입니다. (.json, .yaml)")
    return _build_result(data, filename, filename, file_hash, session_id)


def load_api_spec(file_path: str, session_id: UUID) -> Dict[str, Any]:
    path = Path(file_path)
    file_hash = _hash_file(path)
    data = _load_file(file_path)
    return _build_result(data, path.name, str(path.resolve()), file_hash, session_id)


def _build_result(
    data: Dict[str, Any],
    file_name: str,
    file_path: str,
    file_hash: str,
    session_id: UUID,
) -> Dict[str, Any]:
    suffix = Path(file_name).suffix.lstrip(".")
    paths = data.get("paths", {}) if isinstance(data, dict) else {}

    # OpenAPI Spec 형식 (paths 키 존재)
    if paths:
        api_specs = []
        chunks = []
        chunk_index = 1

        for endpoint, methods in paths.items():
            for method, spec in methods.items():

                method_upper = method.upper()

                summary = spec.get("summary", "")
                parameters = spec.get("parameters", [])
                request_body = spec.get("requestBody", {})
                responses = spec.get("responses", {})

                api_spec = {
                    "session_id": session_id,
                    "endpoint": endpoint,
                    "method": method_upper,
                    "headers": _extract_headers(parameters),
                    "request_example": _extract_request_example(request_body),
                    "expected_status": _extract_status_code(responses),
                }

                api_specs.append(api_spec)

                chunk_text = _build_chunk_content(
                    path=endpoint,
                    method=method_upper,
                    summary=summary,
                    parameters=parameters,
                    request_body=request_body,
                    responses=responses,
                )

                chunk_id = hashlib.md5(f"{file_hash}_{chunk_index}".encode()).hexdigest()

                chunks.append(Chunk(
                    chunk_id=chunk_id,
                    document_id=None,
                    source_file_name=file_name,
                    source_file_path=file_path,
                    source_file_type=suffix,
                    file_hash=file_hash,
                    chunk_index=chunk_index,
                    page_no=None,
                    sheet_name=None,
                    heading=f"{method_upper} {endpoint}",
                    chunk_text=chunk_text,
                ))

                chunk_index += 1

        return {
            "api_specs": api_specs,
            "chunks": chunks,
        }

    # 일반 YAML/JSON 문서 형식 (정책서, 설정 파일 등) → 섹션별 텍스트 청킹
    chunks = _build_section_chunks(data, file_name, file_path, file_hash, suffix)
    return {
        "api_specs": [],
        "chunks": chunks,
    }



def _build_section_chunks(
    data: Any,
    file_name: str,
    file_path: str,
    file_hash: str,
    suffix: str,
) -> List[Chunk]:
    """OpenAPI paths가 없는 일반 YAML/JSON 문서를 최상위 섹션별로 청킹."""
    chunks = []
    chunk_index = 1

    if isinstance(data, dict):
        sections = data.items()
    else:
        # 최상위가 리스트인 경우 인덱스를 키로 사용
        sections = ((str(i), v) for i, v in enumerate(data))

    for key, value in sections:
        section_text = yaml.dump(
            {key: value},
            allow_unicode=True,
            default_flow_style=False,
            sort_keys=False,
        ).strip()

        if len(section_text) < 10:
            continue

        chunk_id = hashlib.md5(f"{file_hash}_{chunk_index}".encode()).hexdigest()
        chunks.append(Chunk(
            chunk_id=chunk_id,
            document_id=None,
            source_file_name=file_name,
            source_file_path=file_path,
            source_file_type=suffix,
            file_hash=file_hash,
            chunk_index=chunk_index,
            page_no=None,
            sheet_name=None,
            heading=str(key),
            chunk_text=section_text,
        ))
        chunk_index += 1

    return chunks


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_file(file_path: str) -> Dict[str, Any]:
    if file_path.endswith(".json"):
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    elif file_path.endswith(".yaml") or file_path.endswith(".yml"):
        with open(file_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    else:
        raise ValueError("지원하지 않는 파일 형식입니다. (.json, .yaml)")



def _extract_headers(parameters: List[Dict[str, Any]]) -> str:
    headers = [p for p in parameters if p.get("in") == "header"]

    if not headers:
        return ""

    return json.dumps(headers, ensure_ascii=False)


def _extract_request_example(request_body: Dict[str, Any]) -> str:
    try:
        content = request_body.get("content", {})
        app_json = content.get("application/json", {})
        example = app_json.get("example") or app_json.get("examples")

        if example:
            return json.dumps(example, ensure_ascii=False)

    except Exception:
        pass

    return ""


def _extract_status_code(responses: Dict[str, Any]) -> int | None:
    if not responses:
        return None

   
    for code in responses.keys():
        try:
            return int(code)
        except ValueError:
            continue

    return None



def _build_chunk_content(
    path: str,
    method: str,
    summary: str,
    parameters: List[Dict[str, Any]],
    request_body: Dict[str, Any],
    responses: Dict[str, Any],
) -> str:

    return f"""
[API]
{method} {path}

[Summary]
{summary}

[Parameters]
{json.dumps(parameters, ensure_ascii=False, indent=2)}

[Request Body]
{json.dumps(request_body, ensure_ascii=False, indent=2)}

[Responses]
{json.dumps(responses, ensure_ascii=False, indent=2)}
""".strip()
