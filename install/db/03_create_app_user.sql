DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_catalog.pg_roles
        WHERE rolname = 'qa_llm_user'
    ) THEN
        CREATE ROLE qa_llm_user LOGIN PASSWORD 'change_this_password';
    ELSE
        ALTER ROLE qa_llm_user WITH LOGIN PASSWORD 'change_this_password';
    END IF;
END;
$$;

GRANT CONNECT ON DATABASE qa_llm TO qa_llm_user;
GRANT USAGE ON SCHEMA public TO qa_llm_user;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA public
TO qa_llm_user;

GRANT USAGE, SELECT, UPDATE
ON ALL SEQUENCES IN SCHEMA public
TO qa_llm_user;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT, INSERT, UPDATE, DELETE
ON TABLES TO qa_llm_user;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT USAGE, SELECT, UPDATE
ON SEQUENCES TO qa_llm_user;
