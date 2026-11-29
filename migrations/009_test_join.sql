
SELECT
    t.name AS organization,
    d.filename,
    d.doc_type,
    dc.status,
    dc.extracted_text
FROM tenants t

JOIN documents d
    ON t.id = d.tenant_id

JOIN document_contents dc
    ON d.tenant_id = dc.tenant_id
    AND d.content_id = dc.id

WHERE t.name = 'Acme Recruiting';
