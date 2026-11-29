from contextlib import asynccontextmanager
# asynccontextmanager helps us define code that runs when an application starts and when it shuts down.
from fastapi import FastAPI
# FastAPI is the framework we're using to build our REST APIs.


from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.limiter import limiter
from app.db.database import connect_to_db, close_db_connection
from app.api.routes.health import router as health_router
from app.api.routes.tenants import router as tenants_router
from app.api.routes.documents import router as documents_router
from app.api.routes.search import router as search_router
from app.api.routes import auth
# Reuse code from another file

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_db()
    print("Connected to the database")

    yield

    await close_db_connection()
    print("Closed the database connection")


app=FastAPI(
    title="Resume Intelligence Engine",
    description="Multi-tenant resume and job description intelligence API",
    version="1.0.0",
    lifespan=lifespan
)
# Main application object
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

@app.get("/")
async def root():
    return {
        "message" : "Resume Intelligence Engine API is running"
    }

app.include_router(health_router)
app.include_router(tenants_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(auth.router)
# Connect API modules to the application