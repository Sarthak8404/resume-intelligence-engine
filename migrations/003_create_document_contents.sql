
CREATE TABLE document_contents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    tenant_id UUID NOT NULL,

    sha256 VARCHAR(64) NOT NULL,

    storage_key TEXT NOT NULL,

    media_type VARCHAR(100) NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'PROCESSING',

    extracted_text TEXT,

    error_message TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    processed_at TIMESTAMPTZ,

    CONSTRAINT fk_content_tenant
        FOREIGN KEY (tenant_id)
        REFERENCES tenants(id)
        ON DELETE RESTRICT,

    CONSTRAINT uq_tenant_content_hash
        UNIQUE (tenant_id, sha256),

    CONSTRAINT uq_tenant_content_id
        UNIQUE (tenant_id, id),

    CONSTRAINT chk_content_sha256
        CHECK (sha256 ~ '^[a-f0-9]{64}$'),

    CONSTRAINT chk_content_status
        CHECK (status IN ('PROCESSING', 'READY', 'FAILED')),

    CONSTRAINT chk_content_media_type
        CHECK (media_type IN ('application/pdf', 'text/plain'))
);
