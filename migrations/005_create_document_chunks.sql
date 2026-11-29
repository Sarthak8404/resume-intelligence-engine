
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    tenant_id UUID NOT NULL,
    content_id UUID NOT NULL,

    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    token_count INTEGER NOT NULL,

    embedding vector(1536) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Ensure the chunk belongs to the correct tenant and content
    CONSTRAINT fk_chunk_content
        FOREIGN KEY (tenant_id, content_id)
        REFERENCES document_contents(tenant_id, id)
        ON DELETE RESTRICT,

    -- Prevent duplicate chunk positions
    CONSTRAINT uq_chunk_content_index
        UNIQUE (tenant_id, content_id, chunk_index),

    -- Validate chunk data
    CONSTRAINT chk_chunk_index
        CHECK (chunk_index >= 0),

    CONSTRAINT chk_chunk_token_count
        CHECK (token_count > 0),

    CONSTRAINT chk_chunk_text
        CHECK (LENGTH(TRIM(chunk_text)) > 0)
);

-- Approximate nearest-neighbor vector search
CREATE INDEX idx_document_chunks_embedding_hnsw
ON document_chunks
USING hnsw (embedding vector_cosine_ops);
