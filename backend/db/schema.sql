CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS alloydb_scann;

CREATE TABLE IF NOT EXISTS schemes (
    slug                TEXT PRIMARY KEY,
    scheme_name         TEXT NOT NULL,
    details             TEXT NOT NULL,
    benefits            TEXT NOT NULL,
    eligibility         TEXT NOT NULL,
    application         TEXT,
    documents           TEXT,
    level               TEXT NOT NULL,                          -- 'Central' | 'State'
    scheme_category     TEXT,
    tags                TEXT,

    -- LLM-Extracted Deterministic Filter Columns
    state               TEXT,                                   -- NULL for Central; normalized State/UT name otherwise
    target_audience     TEXT NOT NULL DEFAULT 'individual',     -- 'individual' | 'institution' | 'business'
    min_age             INT,
    max_age             INT,
    max_income          INT,                                    -- Annual income cap in INR (NULL = no cap)
    gender              TEXT NOT NULL DEFAULT 'all',            -- 'all' | 'male' | 'female' | 'transgender'
    category            TEXT NOT NULL DEFAULT 'all',            -- 'all' | 'SC' | 'ST' | 'OBC' | 'EWS' | 'Minority'
    bpl_required        BOOLEAN NOT NULL DEFAULT FALSE,

    -- 768-dim Matryoshka vector from gemini-embedding-2
    embedding           vector(768) NOT NULL,
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- B-Tree indexes for Stage A deterministic SQL filtering
CREATE INDEX IF NOT EXISTS idx_schemes_audience_level_state
    ON schemes (target_audience, level, state);

CREATE INDEX IF NOT EXISTS idx_schemes_gender_category
    ON schemes (gender, category, bpl_required);


-- Citizen Call Sessions table for call tracking, profile extraction, and audit logs
CREATE TABLE IF NOT EXISTS call_sessions (
    session_id          TEXT PRIMARY KEY,
    caller_phone        TEXT,
    channel             TEXT NOT NULL DEFAULT 'twilio',         -- 'twilio' | 'mobile'
    state               TEXT,
    age                 INT,
    annual_income       INT,
    gender              TEXT,
    category            TEXT,
    is_bpl              BOOLEAN,
    need_summary        TEXT,
    matched_schemes     JSONB DEFAULT '[]'::jsonb,
    transcript          JSONB DEFAULT '[]'::jsonb,
    recording_url       TEXT,
    status              TEXT NOT NULL DEFAULT 'active',         -- 'active' | 'completed' | 'escalated'
    escalation_reason   TEXT,
    sms_text            TEXT,
    sms_status          TEXT,                                   -- 'pending' | 'sent' | 'failed' | 'not_applicable'
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_call_sessions_caller_phone
    ON call_sessions (caller_phone);

CREATE INDEX IF NOT EXISTS idx_call_sessions_status
    ON call_sessions (status);
