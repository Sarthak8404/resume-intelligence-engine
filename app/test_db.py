import asyncio
import asyncpg

from app.core.config import settings


async def test_connection():
    print("Host:", settings.DATABASE_HOST)
    print("Port:", settings.DATABASE_PORT)
    print("User:", settings.DATABASE_USER)
    print("Database:", settings.DATABASE_NAME)
    print("Password length:", len(settings.DATABASE_PASSWORD))

    try:
        connection = await asyncpg.connect(
            host=settings.DATABASE_HOST,
            port=settings.DATABASE_PORT,
            user=settings.DATABASE_USER,
            password=settings.DATABASE_PASSWORD,
            database=settings.DATABASE_NAME,
        )

        print("Python database connection successful!")

        await connection.close()

    except Exception as error:
        print("Connection failed:", type(error).__name__, error)


asyncio.run(test_connection())