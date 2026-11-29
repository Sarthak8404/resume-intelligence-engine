from uuid import UUID

import asyncpg
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings
from app.db.database import get_db_connection

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    connection: asyncpg.Connection = Depends(get_db_connection),
):
    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )

        user_id = UUID(payload["sub"])
        tenant_id = UUID(payload["tenant_id"])

    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await connection.fetchrow(
        """
        SELECT u.id, u.tenant_id, u.email
        FROM users u
        JOIN tenants t ON t.id = u.tenant_id
        WHERE u.id = $1
          AND u.tenant_id = $2
          AND u.is_active = TRUE
          AND t.is_active = TRUE
        """,
        user_id,
        tenant_id,
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found or account inactive",
        )

    return {
        "user_id": user["id"],
        "tenant_id": user["tenant_id"],
        "email": user["email"],
    }