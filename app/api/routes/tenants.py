
from fastapi import APIRouter, Depends, status
import asyncpg

from app.db.database import get_db_connection
from app.schemas.tenant import TenantResponse, TenantCreate


router = APIRouter(
    prefix="/api/v1/tenants",
    tags=["Tenants"]
)


@router.get("/", response_model=list[TenantResponse])
async def get_tenants(
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    query = """
        SELECT id, name, is_active, created_at
        FROM tenants
        ORDER BY created_at DESC;
    """

    rows = await connection.fetch(query)

    return [dict(row) for row in rows]


@router.post("/", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant: TenantCreate,
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    query = """
        INSERT INTO tenants (name)
        VALUES ($1)
        RETURNING id, name, is_active, created_at;
    """

    row = await connection.fetchrow(query, tenant.name)

    return dict(row)
