ALTER TABLE document_chunks
ADD COLUMN search_vector TSVECTOR
GENERATED ALWAYS AS (
    to_tsvector('english', chunk_text)
) STORED;

CREATE INDEX idx_document_chunks_search
ON document_chunks
USING GIN (search_vector);
