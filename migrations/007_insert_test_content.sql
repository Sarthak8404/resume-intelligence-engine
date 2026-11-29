INSERT INTO document_contents (
    tenant_id,
    sha256,
    storage_key,
    media_type,
    status,
    extracted_text,
    processed_at
)
SELECT
    id,
    repeat('a', 64),
    'uploads/acme/resume_001.pdf',
    'application/pdf',
    'READY',
    'Experienced Python developer with FastAPI and PostgreSQL experience.',
    NOW()
FROM tenants
WHERE name = 'Acme Recruiting'
RETURNING id, tenant_id, sha256, status;