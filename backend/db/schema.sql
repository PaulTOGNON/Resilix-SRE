-- CockroachDB Schema for Resilix SRE Agentic Memory

-- Enable vector extension if PostgreSQL compatible
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Incidents Table (Transactional & State Memory)
CREATE TABLE IF NOT EXISTS incidents (
    incident_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title STRING NOT NULL,
    status STRING NOT NULL CHECK (status IN ('TRIGGERED', 'ANALYZING', 'PENDING_APPROVAL', 'MITIGATING', 'RESOLVED', 'FAILED')),
    severity STRING NOT NULL CHECK (severity IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW')),
    affected_service STRING NOT NULL,
    error_signature STRING NOT NULL,
    metrics_snapshot JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT now(),
    resolved_at TIMESTAMPTZ
);

-- 2. Incident Memories Table (Distributed Vector Indexing)
CREATE TABLE IF NOT EXISTS incident_memories (
    memory_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID REFERENCES incidents(incident_id) ON DELETE CASCADE,
    service_name STRING NOT NULL,
    summary STRING NOT NULL,
    root_cause STRING NOT NULL,
    remediation_steps JSONB NOT NULL,
    embedding VECTOR(1536) NOT NULL,
    success_rate FLOAT DEFAULT 1.0,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Distributed Vector Index for fast HNSW Cosine Similarity Search
CREATE INDEX IF NOT EXISTS idx_incident_memories_embedding 
ON incident_memories USING HNSW (embedding vector_cosine_ops);

-- 3. Agent Action Logs Table (Auditability & Human-in-the-Loop)
CREATE TABLE IF NOT EXISTS agent_action_logs (
    action_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID REFERENCES incidents(incident_id) ON DELETE CASCADE,
    agent_name STRING NOT NULL,
    tool_used STRING NOT NULL,
    action_payload JSONB NOT NULL,
    human_approved BOOLEAN DEFAULT FALSE,
    approved_by STRING,
    execution_result JSONB DEFAULT '{}'::jsonb,
    executed_at TIMESTAMPTZ DEFAULT now()
);
