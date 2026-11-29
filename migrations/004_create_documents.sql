
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    tenant_id UUID NOT NULL,

    content_id UUID NOT NULL,

    filename VARCHAR(255) NOT NULL,

    doc_type VARCHAR(30) NOT NULL,

    metadata JSONB NOT NULL DEFAULT '{}'::JSONB,

    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_document_tenant
        FOREIGN KEY (tenant_id)
        REFERENCES tenants(id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_document_content
        FOREIGN KEY (tenant_id, content_id)
        REFERENCES document_contents(tenant_id, id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_document_type
        CHECK (doc_type IN ('RESUME', 'JOB_DESCRIPTION')),

    CONSTRAINT chk_document_metadata
        CHECK (jsonb_typeof(metadata) = 'object')
);

CREATE INDEX idx_documents_tenant_uploaded
ON documents (tenant_id, uploaded_at DESC);

CREATE INDEX idx_documents_tenant_type
ON documents (tenant_id, doc_type);

CREATE INDEX idx_documents_content
ON documents (tenant_id, content_id);
