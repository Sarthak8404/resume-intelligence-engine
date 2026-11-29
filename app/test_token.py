from app.services.token import (
    create_access_token,
    decode_access_token
)

token = create_access_token(
    user_id="test-user-123",
    tenant_id="test-tenant-456"
)

print("Token:", token)

decoded = decode_access_token(token)

print("Decoded:", decoded)
print("User ID:", decoded["sub"])
print("Tenant ID:", decoded["tenant_id"])