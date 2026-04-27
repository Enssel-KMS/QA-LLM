# QA-LLM

QA-LLM은 요구사항과 참고 문서를 기반으로 테스트 시나리오와 테스트케이스를 생성하고, 검토 및 Export까지 지원하는 QA 보조 시스템입니다.

## 1. 구성 요소

- Backend: FastAPI
- Frontend: React + Vite
- Database: PostgreSQL
- Vector DB: ChromaDB, 기본 경로 `project_data/vector_db/chroma`
- LLM: Ollama 호환 API, 기본 모델 `qwen3.5:35b`

## 2. 사전 준비

- Windows Server 또는 Windows PC
- Python 3.11 이상 권장
- Node.js 20 이상 권장
- PostgreSQL 15 이상 권장
- Ollama
- `qwen3.5:35b` 모델
- `nomic-embed-text` 임베딩 모델

## 3. 설치 파일

설치에 필요한 파일은 `install/` 아래에 정리되어 있습니다.

```text
install/
├─ db/
│  ├─ 01_create_database.sql
│  ├─ 02_create_schema.sql
│  ├─ 03_create_app_user.sql
│  └─ README_DB_INSTALL.md
├─ env/
│  └─ .env.example
└─ scripts/
   └─ check_db_connection.ps1
```

## 4. 설치 순서

1. PostgreSQL을 설치합니다.
2. `install/db/01_create_database.sql`로 `qa_llm` DB를 생성합니다.
3. `install/db/02_create_schema.sql`로 테이블과 인덱스를 생성합니다.
4. `install/db/03_create_app_user.sql`의 `change_this_password`를 운영 비밀번호로 변경한 뒤 앱 전용 계정을 생성합니다.
5. `install/env/.env.example`을 `.env`로 복사하고 `DATABASE_URL`의 비밀번호를 4번에서 설정한 값과 동일하게 수정합니다.
6. Python 가상환경을 만들고 `requirements.txt`를 설치합니다.
7. Ollama를 설치하고 `qwen3.5:35b`, `nomic-embed-text` 모델을 내려받습니다.
8. Backend와 Frontend를 실행합니다.
9. `/health/db`로 DB 연결을 확인합니다.

## 5. DB 설치

DB 설치 상세 절차는 [README_DB_INSTALL.md](install/db/README_DB_INSTALL.md)를 따릅니다.

요약:

```powershell
psql -U postgres -f install\db\01_create_database.sql
psql -U postgres -d qa_llm -f install\db\02_create_schema.sql
psql -U postgres -d qa_llm -f install\db\03_create_app_user.sql
```

`03_create_app_user.sql`을 실행하기 전에 파일 안의 `change_this_password`를 운영 비밀번호로 변경하세요.

## 6. 환경 변수

프로젝트 루트에 `.env` 파일을 생성합니다.

```powershell
copy install\env\.env.example .env
```

현재 코드에서 사용하는 주요 환경 변수는 다음과 같습니다.

```env
DATABASE_URL=postgresql+psycopg2://qa_llm_user:운영비밀번호@127.0.0.1:5432/qa_llm
LLM_PROVIDER=ollama
LLM_BASE_URL=http://127.0.0.1:11434
LLM_MODEL=qwen3.5:35b
OLLAMA_THINK=false
```

`DATABASE_URL`의 비밀번호는 `install/db/03_create_app_user.sql`에 설정한 비밀번호와 동일해야 합니다.

## 7. Backend 실행

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn qa_llm.api.main:app --app-dir src --host 127.0.0.1 --port 8000
```

DB 연결 확인:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health/db
```

정상 응답:

```json
{"status":"ok"}
```

## 8. Ollama 설치

Windows용 Ollama를 설치한 뒤 모델을 내려받습니다.

```powershell
ollama --version
ollama pull qwen3.5:35b
ollama pull nomic-embed-text
ollama list
```

API 확인:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:11434/api/tags"
```

모델 실행 상태 확인:

```powershell
ollama ps
```

모델을 미리 로드하고 계속 유지하려면 다음 명령을 실행합니다.

```powershell
$body = @{
    model = "qwen3.5:35b"
    prompt = "안녕 한 줄로만 답해"
    stream = $false
    keep_alive = -1
    think = $false
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
  -Method Post `
  -Uri "http://localhost:11434/api/generate" `
  -ContentType "application/json; charset=utf-8" `
  -Body $body
```

## 9. Frontend 실행

```powershell
cd src\qa_llm\ui\react
npm install
npm run dev
```

Vite 개발 서버는 `/api` 요청을 `http://127.0.0.1:8000`으로 프록시합니다.
Backend 주소를 변경하는 경우 [vite.config.js](src/qa_llm/ui/react/vite.config.js)의 proxy `target` 값을 수정합니다.
현재 Frontend 안내는 Vite 개발 서버 기준입니다. 별도 웹 서버에 정적 파일을 배포하는 경우 `/api` 요청이 Backend로 전달되도록 웹 서버의 reverse proxy를 함께 구성해야 합니다.

## 10. 설치 후 확인

1. 프로필을 생성합니다.
2. 새 작업 세션을 생성합니다.
3. 요구사항을 입력합니다.
4. 필요한 문서나 API 명세를 업로드합니다.
5. 시나리오 및 테스트케이스를 생성합니다.
6. 검토 화면에서 테스트케이스를 확인하고 승인합니다.
7. Export 화면에서 Excel 또는 CSV로 내보냅니다.

## 11. 장애 점검

1. `.env`의 `DATABASE_URL`을 확인합니다.
2. Python 가상환경을 활성화하고 `requirements.txt` 설치가 끝났는지 확인합니다.
3. `.\install\scripts\check_db_connection.ps1`을 실행합니다.
4. `Invoke-RestMethod http://127.0.0.1:8000/health/db` 응답을 확인합니다.
5. `ollama list`로 `qwen3.5:35b`, `nomic-embed-text` 모델 설치 여부를 확인합니다.
6. `http://127.0.0.1:11434/api/tags` 응답을 확인합니다.
7. `ollama ps`로 모델 실행 상태를 확인합니다.
8. Backend 실행 포트와 Frontend 프록시 포트가 일치하는지 확인합니다.

## 12. 운영 참고

- Backend 포트: 기본 `8000`
- Frontend 개발 서버: Vite 기본 포트
- Ollama API: 기본 `http://127.0.0.1:11434`
- Vector DB 기본 경로: `project_data/vector_db/chroma`
- Export 기본 경로: `project_data/uploads/{session_id}/exports`
- 문서 업로드 및 Export 데이터 백업 대상: `project_data/`

## 13. 주의 사항

- `.env`의 DB 비밀번호와 LLM 서버 주소를 반드시 운영 환경에 맞게 변경하세요.
- 운영 DB에서 직접 SQL을 실행할 때는 대상 DB가 `qa_llm`인지 먼저 확인하세요.
- `project_data/` 아래 데이터는 업로드 문서, Export 결과, Vector DB를 포함할 수 있으므로 운영 백업 정책에 포함하는 것을 권장합니다.
- 기본 구성은 내부망 사용을 전제로 합니다. 외부망에 공개하는 경우 방화벽, CORS, 인증, HTTPS 구성을 별도로 검토하세요.
