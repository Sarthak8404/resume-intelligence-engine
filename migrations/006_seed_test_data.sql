INSERT INTO tenants (name)
VALUES ('Acme Recruiting')
RETURNING id, name, is_active, created_at;