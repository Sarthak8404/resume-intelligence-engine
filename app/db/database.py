import asyncpg
from app.core.config import settings

pool: asyncpg.pool.Pool | None =None

async def connect_to_db():
    global pool
    pool = await asyncpg.create_pool(
        host=settings.DATABASE_HOST,
        port=settings.DATABASE_PORT,
        user=settings.DATABASE_USER,
        password=settings.DATABASE_PASSWORD,
        database=settings.DATABASE_NAME,
        min_size=1,
        max_size=10
    )

async def close_db_connection():
    global pool
    if pool is not None:
        await pool.close()
        pool = None


async def get_db_connection():
    if pool is None:
        raise RuntimeError("Database connection pool is not initialized")

    async with pool.acquire() as connection:
        yield connection