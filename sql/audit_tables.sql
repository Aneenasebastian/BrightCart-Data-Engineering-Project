
-- ==========================================
-- BRIGHTCART PIPELINE AUDIT TABLE
-- ==========================================

CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS audit.pipeline_runs (

    run_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    batch_id VARCHAR(100) NOT NULL,

    run_type VARCHAR(30) NOT NULL,

    started_at TIMESTAMPTZ NOT NULL,

    completed_at TIMESTAMPTZ,

    status VARCHAR(20) NOT NULL,

    source_rows BIGINT DEFAULT 0,

    silver_rows BIGINT DEFAULT 0,

    gold_rows BIGINT DEFAULT 0,

    error_message TEXT,

    CONSTRAINT chk_pipeline_status
        CHECK (
            status IN ('RUNNING', 'SUCCESS', 'FAILED')
        )
);

CREATE INDEX IF NOT EXISTS idx_pipeline_batch
ON audit.pipeline_runs(batch_id);


-- Verify audit table

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'audit';
