# QA-LLM DB 설치 가이드

이 문서는 PostgreSQL DB를 구성하기 위한 절차입니다. SQL 파일은 현재 애플리케이션의 SQLAlchemy 모델 기준으로 작성되어 있습니다.

## 1. PostgreSQL 설치

PostgreSQL 15 이상을 권장합니다. 설치 후 `psql` 명령이 PowerShell에서 실행되는지 확인합니다.

```powershell
psql --version
```

## 2. DB 생성

관리자 계정으로 실행합니다.

```powershell
psql -U postgres -f install\db\01_create_database.sql
```

직접 실행할 경우:

```sql
CREATE DATABASE qa_llm;
```

## 3. 스키마 생성

`qa_llm` DB에 접속해 테이블, 인덱스, 트리거를 생성합니다.

```powershell
psql -U postgres -d qa_llm -f install\db\02_create_schema.sql
```

## 4. 앱 전용 계정 생성

먼저 [03_create_app_user.sql](03_create_app_user.sql)의 `change_this_password`를 운영 비밀번호로 변경합니다.
이미 `qa_llm_user` 계정이 존재하는 경우, 이 SQL은 해당 계정의 비밀번호를 파일에 적힌 값으로 변경합니다.

그 다음 실행합니다.

```powershell
psql -U postgres -d qa_llm -f install\db\03_create_app_user.sql
```

## 5. 환경 변수 설정

프로젝트 루트에서 `.env` 파일을 생성합니다.

```powershell
copy install\env\.env.example .env
```

아래 값을 설치 환경에 맞게 수정합니다.

```env
DATABASE_URL=postgresql+psycopg2://qa_llm_user:운영비밀번호@127.0.0.1:5432/qa_llm
LLM_PROVIDER=ollama
LLM_BASE_URL=http://127.0.0.1:11434
LLM_MODEL=qwen3.5:35b
```

## 6. DB 연결 확인

이 스크립트는 Python 가상환경에서 `requirements.txt` 설치가 끝난 뒤 실행합니다.

```powershell
.\install\scripts\check_db_connection.ps1
```

정상이라면 다음과 유사하게 출력됩니다.

```text
DB connection OK: 2026-04-27 10:00:00
```

## 7. 서버 헬스체크

Backend 실행 후 DB 상태를 확인합니다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health/db
```

정상 응답:

```json
{"status":"ok"}
```

## 8. pgAdmin 확인

pgAdmin에서 `qa_llm` DB에 접속한 뒤 아래 위치에서 테이블을 확인합니다.

```text
Servers > PostgreSQL 서버 > Databases > qa_llm > Schemas > public > Tables
```

운영 데이터 수정 전에는 반드시 대상 DB와 WHERE 조건을 확인하세요.

## 9. 주요 테이블

- `profiles`: 사용자/업무 프로필
- `sessions`: 작업 세션
- `requirements`: 요구사항, `pending/completed` 상태 포함
- `documents`: 업로드 문서 메타데이터
- `chunks`: 문서 검색용 텍스트 조각
- `scenarios`: 테스트 관점별 시나리오
- `testcases`: 생성된 테스트케이스, `expected_result`는 `text[]` 형식의 기대 결과 목록
- `testcase_sources`: 테스트케이스와 근거 chunk 연결
- `testcase_validations`: 테스트케이스 품질 검증 결과
- `exports`: 내보내기 이력
- `chat_messages`: 세션별 채팅 기록
- `session_memories`: 세션 요약 메모리

`chunks.id`는 DB 내부 참조용 PK입니다.
`chunks.chunk_id`는 문서 파싱/검색 로직에서 사용하는 chunk 식별자입니다.
`testcase_sources.chunk_ref_id`는 `chunks.id`를 참조합니다.

## 10. 재설치 주의

기존 DB가 있는 상태에서 `02_create_schema.sql`을 다시 실행하면 이미 존재하는 테이블은 유지됩니다. 운영 데이터를 완전히 초기화하려면 별도의 백업과 삭제 절차가 필요합니다.
