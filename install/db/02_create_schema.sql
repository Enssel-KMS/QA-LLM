CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS profiles (
    profile_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    color VARCHAR(20),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES profiles(profile_id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS documents (
    document_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_type VARCHAR(50),
    file_hash VARCHAR(128),
    upload_status VARCHAR(20) NOT NULL DEFAULT 'uploaded',
    ai_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_documents_upload_status
        CHECK (upload_status IN ('uploaded', 'processing', 'ready', 'failed'))
);

CREATE TABLE IF NOT EXISTS requirements (
    requirement_id VARCHAR(100) PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    title VARCHAR(255),
    description TEXT NOT NULL,
    version_no INTEGER NOT NULL DEFAULT 1,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_requirements_status
        CHECK (status IN ('pending', 'completed'))
);

CREATE TABLE IF NOT EXISTS api_specs (
    api_id SERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(20) NOT NULL,
    headers TEXT,
    request_example TEXT,
    expected_status INTEGER,
    CONSTRAINT uq_api_specs_session_endpoint_method
        UNIQUE (session_id, endpoint, method)
);

CREATE TABLE IF NOT EXISTS scenarios (
    scenario_id VARCHAR(100) PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    requirement_id VARCHAR(100) NOT NULL REFERENCES requirements(requirement_id) ON DELETE CASCADE,
    api_id INTEGER REFERENCES api_specs(api_id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    test_perspective VARCHAR(30) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS testcases (
    testcase_id VARCHAR(100) PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    scenario_id VARCHAR(100) NOT NULL UNIQUE REFERENCES scenarios(scenario_id) ON DELETE CASCADE,
    feature VARCHAR(255),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    input_data JSONB,
    expected_status INTEGER,
    test_steps JSONB NOT NULL,
    expected_result TEXT[] NOT NULL,
    review_status VARCHAR(30) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_testcases_review_status
        CHECK (review_status IN ('draft', 'approved', 'rejected'))
);

CREATE TABLE IF NOT EXISTS chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chunk_id UUID NOT NULL,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    source_file_name VARCHAR(255) NOT NULL,
    source_file_path TEXT NOT NULL,
    source_file_type VARCHAR(50),
    file_hash VARCHAR(128),
    chunk_index INTEGER NOT NULL,
    page_no INTEGER,
    sheet_name VARCHAR(255),
    heading VARCHAR(255),
    chunk_text TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_chunks_session_chunk UNIQUE (session_id, chunk_id)
);

CREATE TABLE IF NOT EXISTS testcase_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    testcase_id VARCHAR(100) NOT NULL REFERENCES testcases(testcase_id) ON DELETE CASCADE,
    chunk_ref_id UUID NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
    source_role VARCHAR(30),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_testcase_sources_role
        CHECK (source_role IS NULL OR source_role IN ('primary', 'secondary'))
);

CREATE TABLE IF NOT EXISTS testcase_validations (
    validation_id VARCHAR(100) PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    testcase_id VARCHAR(100) NOT NULL UNIQUE REFERENCES testcases(testcase_id) ON DELETE CASCADE,
    expected_result_testable BOOLEAN NOT NULL,
    steps_executable BOOLEAN NOT NULL,
    input_valid BOOLEAN NOT NULL,
    status_valid BOOLEAN NOT NULL,
    score NUMERIC(4, 2),
    decision VARCHAR(20) NOT NULL,
    issues JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_testcase_validations_decision
        CHECK (decision IN ('PASS', 'FAIL')),
    CONSTRAINT chk_testcase_validations_score
        CHECK (score IS NULL OR (score >= 0 AND score <= 5))
);

CREATE TABLE IF NOT EXISTS exports (
    export_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    export_type VARCHAR(30) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    row_count INTEGER NOT NULL DEFAULT 0,
    exported_by VARCHAR(100),
    export_context JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_exports_type
        CHECK (export_type IN ('xlsx', 'csv')),
    CONSTRAINT chk_exports_row_count
        CHECK (row_count >= 0)
);

CREATE TABLE IF NOT EXISTS chat_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(session_id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_chat_messages_role
        CHECK (role IN ('user', 'assistant'))
);

CREATE TABLE IF NOT EXISTS session_memories (
    session_id UUID PRIMARY KEY REFERENCES sessions(session_id) ON DELETE CASCADE,
    summary_text TEXT NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_sessions_profile_id ON sessions(profile_id);
CREATE INDEX IF NOT EXISTS idx_requirements_session_id ON requirements(session_id);
CREATE INDEX IF NOT EXISTS idx_requirements_status ON requirements(status);
CREATE INDEX IF NOT EXISTS idx_api_specs_session_id ON api_specs(session_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_session_id ON scenarios(session_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_requirement_id ON scenarios(requirement_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_api_id ON scenarios(api_id);
CREATE INDEX IF NOT EXISTS idx_testcases_session_id ON testcases(session_id);
CREATE INDEX IF NOT EXISTS idx_testcases_scenario_id ON testcases(scenario_id);
CREATE INDEX IF NOT EXISTS idx_testcases_review_status ON testcases(review_status);
CREATE INDEX IF NOT EXISTS idx_testcases_input_data_gin ON testcases USING GIN (input_data);
CREATE INDEX IF NOT EXISTS idx_testcases_test_steps_gin ON testcases USING GIN (test_steps);
CREATE INDEX IF NOT EXISTS idx_documents_session_id ON documents(session_id);
CREATE INDEX IF NOT EXISTS idx_documents_file_hash ON documents(file_hash);
CREATE INDEX IF NOT EXISTS idx_documents_upload_status ON documents(upload_status);
CREATE INDEX IF NOT EXISTS idx_documents_is_deleted ON documents(is_deleted);
CREATE INDEX IF NOT EXISTS idx_chunks_session_id ON chunks(session_id);
CREATE INDEX IF NOT EXISTS idx_chunks_document_id ON chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_chunks_file_hash ON chunks(file_hash);
CREATE INDEX IF NOT EXISTS idx_chunks_document_index ON chunks(document_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_chunks_chunk_text_fts ON chunks USING GIN (to_tsvector('simple', chunk_text));
CREATE INDEX IF NOT EXISTS idx_testcase_sources_session_id ON testcase_sources(session_id);
CREATE INDEX IF NOT EXISTS idx_testcase_sources_testcase_id ON testcase_sources(testcase_id);
CREATE INDEX IF NOT EXISTS idx_testcase_sources_chunk_ref_id ON testcase_sources(chunk_ref_id);
CREATE INDEX IF NOT EXISTS idx_testcase_validations_session_id ON testcase_validations(session_id);
CREATE INDEX IF NOT EXISTS idx_testcase_validations_testcase_id ON testcase_validations(testcase_id);
CREATE INDEX IF NOT EXISTS idx_testcase_validations_issues_gin ON testcase_validations USING GIN (issues);
CREATE INDEX IF NOT EXISTS idx_exports_session_id ON exports(session_id);
CREATE INDEX IF NOT EXISTS idx_exports_export_type ON exports(export_type);
CREATE INDEX IF NOT EXISTS idx_exports_created_at ON exports(created_at);
CREATE INDEX IF NOT EXISTS idx_exports_export_context_gin ON exports USING GIN (export_context);
CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id ON chat_messages(session_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_created_at ON chat_messages(created_at);
CREATE INDEX IF NOT EXISTS idx_chat_messages_session_created_at ON chat_messages(session_id, created_at);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_profiles_updated_at ON profiles;
CREATE TRIGGER trg_profiles_updated_at
BEFORE UPDATE ON profiles
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_sessions_updated_at ON sessions;
CREATE TRIGGER trg_sessions_updated_at
BEFORE UPDATE ON sessions
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_documents_updated_at ON documents;
CREATE TRIGGER trg_documents_updated_at
BEFORE UPDATE ON documents
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_requirements_updated_at ON requirements;
CREATE TRIGGER trg_requirements_updated_at
BEFORE UPDATE ON requirements
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_scenarios_updated_at ON scenarios;
CREATE TRIGGER trg_scenarios_updated_at
BEFORE UPDATE ON scenarios
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_testcases_updated_at ON testcases;
CREATE TRIGGER trg_testcases_updated_at
BEFORE UPDATE ON testcases
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_session_memories_updated_at ON session_memories;
CREATE TRIGGER trg_session_memories_updated_at
BEFORE UPDATE ON session_memories
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();
