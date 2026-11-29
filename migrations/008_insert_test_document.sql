
INSERT INTO documents (
    tenant_id,
    content_id,
    filename,
    doc_type,
    metadata
)
SELECT
    dc.tenant_id,
    dc.id,
    'john_doe_resume.pdf',
    'RESUME',
    '{"candidate_name": "John Doe"}'::JSONB
FROM document_contents dc
JOIN tenants t ON t.id = dc.tenant_id
WHERE t.name = 'Acme Recruiting'
  AND dc.sha256 = repeat('a', 64)
RETURNING id, tenant_id, content_id, filename, doc_type, metadata;
