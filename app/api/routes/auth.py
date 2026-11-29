from fastapi import APIRouter, Depends, HTTPException, status
import asyncpg

from app.db.database import get_db_connection
from app.schemas.auth import RegisterRequest, RegisterResponse
from app.services.auth import hash_password
from app.schemas.auth import LoginRequest, LoginResponse
from app.services.auth import verify_password
from app.services.token import create_access_token
from app.api.dependencies import get_current_user

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED
)
async def register(
    request: RegisterRequest,
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    async with connection.transaction():

        existing_user = await connection.fetchval(
            "SELECT id FROM users WHERE email = $1",
            request.email
        )

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        tenant_id = await connection.fetchval(
            """
            INSERT INTO tenants (name)
            VALUES ($1)
            RETURNING id
            """,
            request.tenant_name
        )

        password_hash_value = hash_password(request.password)

        user = await connection.fetchrow(
            """
            INSERT INTO users (tenant_id, email, password_hash)
            VALUES ($1, $2, $3)
            RETURNING id, tenant_id, email
            """,
            tenant_id,
            request.email,
            password_hash_value
        )

    return {
        "user_id": str(user["id"]),
        "tenant_id": str(user["tenant_id"]),
        "email": user["email"],
        "message": "Registration successful"
    }

@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    user = await connection.fetchrow(
        """
        SELECT id, tenant_id, password_hash, is_active
        FROM users
        WHERE email = $1
        """,
        request.email
    )

    if not user or not verify_password(
        request.password,
        user["password_hash"] if user else ""
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user["is_active"]:
        raise HTTPException(
            status_code=403,
            detail="Account is disabled"
        )

    token = create_access_token(
        user_id=str(user["id"]),
        tenant_id=str(user["tenant_id"])
    )

    return {
        "access_token": token,
        "token_type": "bearer"
    }

@router.get("/me")
async def get_me(
    current_user: dict = Depends(get_current_user)
):
    return current_user