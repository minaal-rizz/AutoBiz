-- ============================================================
-- AutoBiz RAG System — Supabase Schema
-- Run this ONCE in your Supabase SQL Editor
-- Dashboard → SQL Editor → New Query → paste → Run
-- ============================================================

-- ── Documents table ───────────────────────────────────────────
-- Tracks every document uploaded by every user.
-- Pinecone stores the actual vectors; this table stores metadata.

CREATE TABLE IF NOT EXISTS rag_documents (
    doc_id       UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      TEXT         NOT NULL,
    filename     TEXT         NOT NULL,
    mime_type    TEXT,
    size_bytes   BIGINT       DEFAULT 0,
    chunk_count  INTEGER      DEFAULT 0,
    status       TEXT         DEFAULT 'processing',  -- processing | ready | error
    uploaded_at  TIMESTAMPTZ  DEFAULT NOW(),
    updated_at   TIMESTAMPTZ  DEFAULT NOW()
);

-- Index for fast per-user lookups (document list panel)
CREATE INDEX IF NOT EXISTS idx_rag_docs_user_id
    ON rag_documents(user_id);

-- Index for status filtering
CREATE INDEX IF NOT EXISTS idx_rag_docs_status
    ON rag_documents(status);

-- Auto-update updated_at on every row change
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_rag_documents_updated_at
    BEFORE UPDATE ON rag_documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();


-- ── Chat sessions table ───────────────────────────────────────
-- Tracks conversation sessions per user.
-- Used by the Gradio frontend and Flutter to persist session IDs.

CREATE TABLE IF NOT EXISTS chat_sessions (
    session_id   UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      TEXT         NOT NULL,
    title        TEXT         DEFAULT 'New conversation',
    last_intent  TEXT,
    turn_count   INTEGER      DEFAULT 0,
    created_at   TIMESTAMPTZ  DEFAULT NOW(),
    updated_at   TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id
    ON chat_sessions(user_id);

CREATE TRIGGER trg_chat_sessions_updated_at
    BEFORE UPDATE ON chat_sessions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();


-- ── Chat messages table ───────────────────────────────────────
-- Persists full conversation history.
-- LangGraph MemorySaver handles in-session memory;
-- this table is for long-term history visible in the UI.

CREATE TABLE IF NOT EXISTS chat_messages (
    id           BIGSERIAL    PRIMARY KEY,
    session_id   UUID         NOT NULL REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    user_id      TEXT         NOT NULL,
    role         TEXT         NOT NULL CHECK (role IN ('user', 'assistant')),
    content      TEXT         NOT NULL,
    intent       TEXT,
    created_at   TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_session_id
    ON chat_messages(session_id);

CREATE INDEX IF NOT EXISTS idx_messages_user_id
    ON chat_messages(user_id);


-- ── Row Level Security (RLS) ──────────────────────────────────
-- Prevents users from reading each other's data if you ever
-- expose Supabase directly to Flutter (not just via FastAPI).
-- Safe to leave enabled even when accessing via service role key.

ALTER TABLE rag_documents  ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_sessions  ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages  ENABLE ROW LEVEL SECURITY;

-- Service role (used by FastAPI) bypasses RLS automatically.
-- These policies are for future direct client access:

CREATE POLICY "Users see own documents"
    ON rag_documents FOR ALL
    USING (user_id = current_user);

CREATE POLICY "Users see own sessions"
    ON chat_sessions FOR ALL
    USING (user_id = current_user);

CREATE POLICY "Users see own messages"
    ON chat_messages FOR ALL
    USING (user_id = current_user);


-- ── Verify ────────────────────────────────────────────────────
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name IN ('rag_documents', 'chat_sessions', 'chat_messages')
ORDER BY table_name;
-- Expected output: 3 rows