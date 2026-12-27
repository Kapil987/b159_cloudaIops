-- Schema for the Skylark Air document assistant.
-- Safe to rerun on a fresh DB: every statement is IF NOT EXISTS.
--
-- Postgres stores metadata only — chunk embeddings live in self-hosted
-- Qdrant (app/retrieval/vector_store.py), keyed by the same chunk_id UUID
-- used here as the primary key. See init_qdrant.py for the Qdrant-side setup.

CREATE TABLE IF NOT EXISTS users (
    auth0_sub   TEXT PRIMARY KEY,
    email       TEXT,
    department  TEXT,
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS documents (
    doc_id            UUID PRIMARY KEY,
    doc_family_id     UUID,
    version_number    INT,
    s3_key            TEXT,
    filename          TEXT,
    uploaded_by       TEXT REFERENCES users(auth0_sub),
    acl               TEXT[],
    sensitivity_level TEXT,
    status            TEXT,
    effective_date    DATE,
    superseded_at     TIMESTAMPTZ,
    created_at        TIMESTAMPTZ DEFAULT now()
);

-- Versioning: whole-file hash lets uploads detect a byte-identical
-- re-upload of the current active version and skip re-ingesting it entirely.
ALTER TABLE documents ADD COLUMN IF NOT EXISTS file_hash TEXT;

-- Approval workflow: staff uploads default to 'pending_approval' and are held
-- out of the ingestion pipeline (never enqueued) until a manager approves
-- or rejects them via POST /documents/{doc_id}/approve|reject. Manager
-- uploads (and any upload with the "skip approval" checkbox) go straight
-- to 'approved'. This is a separate axis from `status`, which tracks
-- ingestion progress once a document is actually approved.
ALTER TABLE documents ADD COLUMN IF NOT EXISTS approval_status TEXT DEFAULT 'approved';

-- No embedding column — chunk vectors live in Qdrant, keyed by chunk_id.
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id          UUID PRIMARY KEY,
    doc_id            UUID REFERENCES documents(doc_id),
    chunk_index       INT,
    content_hash      TEXT,
    text              TEXT,
    source            TEXT,
    acl               TEXT[],
    sensitivity_level TEXT,
    status            TEXT,
    created_at        TIMESTAMPTZ DEFAULT now()
);

-- BM25-style keyword search (hybrid search). Generated column stays
-- automatically in sync with `text` on every insert/update — no ingestion
-- changes needed.
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS text_search tsvector
    GENERATED ALWAYS AS (to_tsvector('english', text)) STORED;

CREATE INDEX IF NOT EXISTS idx_chunks_text_search ON chunks USING GIN (text_search);

-- Feedback (thumbs up/down). Table always exists; FEEDBACK_ENABLED only
-- gates whether POST /feedback and the UI buttons are active — see
-- app/config.py and api.py.
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id     UUID PRIMARY KEY,
    auth0_sub       TEXT REFERENCES users(auth0_sub),
    question        TEXT NOT NULL,
    answer          TEXT NOT NULL,
    context_sources TEXT[],
    rating          TEXT NOT NULL,  -- 'up' or 'down'
    comment         TEXT,           -- optional, only ever set when rating='down'
    created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_feedback_rating ON feedback (rating, created_at);
