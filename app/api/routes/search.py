
from fastapi import APIRouter, Depends
from starlette.requests import Request
import asyncpg
import json
from redis.exceptions import RedisError

from app.core.limiter import limiter
from app.core.redis import redis_client
from app.core.config import settings
from app.db.database import get_db_connection
from app.schemas.search import SearchRequest
from app.services.embedding import embed_text
from app.api.dependencies import get_current_user


router = APIRouter(
    prefix="/api/v1/search",
    tags=["Search"]
)


@router.post("/")
@limiter.limit("30/minute")
async def hybrid_search(
    request: Request,
    search_request: SearchRequest,
    current_user: dict = Depends(get_current_user),
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    # 1. Get tenant ID
    tenant_id = current_user["tenant_id"]

    # 2. Generate tenant-specific cache key
    normalized_query = " ".join(
        search_request.query.lower().split()
    )

    cache_key = (
        f"search:{tenant_id}:{normalized_query}:{search_request.top_k}"
    )

    # 3. Check Redis cache
    try:
        cached_result = await redis_client.get(cache_key)

        if cached_result:
            response = json.loads(cached_result)
            response["cached"] = True
            return response

    except RedisError as error:
        print("REDIS CACHE READ ERROR:", repr(error))

    # 4. Generate query embedding
    query_embedding = await embed_text(search_request.query)

    embedding_string = (
        "[" + ",".join(map(str, query_embedding)) + "]"
    )

    # 5. Hybrid search: vector + keyword search
    query = """
        WITH vector_search AS (
            SELECT
                id, content_id, chunk_index, chunk_text,
                ROW_NUMBER() OVER (
                    ORDER BY embedding <=> $1::vector
                ) AS rank
            FROM document_chunks
            WHERE tenant_id = $2
            ORDER BY embedding <=> $1::vector
            LIMIT 20
        ),
        keyword_search AS (
            SELECT
                id, content_id, chunk_index, chunk_text,
                ROW_NUMBER() OVER (
                    ORDER BY ts_rank(
                        search_vector,
                        websearch_to_tsquery('english', $3)
                    ) DESC
                ) AS rank
            FROM document_chunks
            WHERE tenant_id = $2
              AND search_vector @@ websearch_to_tsquery('english', $3)
            ORDER BY ts_rank(
                search_vector,
                websearch_to_tsquery('english', $3)
            ) DESC
            LIMIT 20
        ),
        combined_results AS (
            SELECT
                COALESCE(v.id, k.id) AS id,
                COALESCE(v.content_id, k.content_id) AS content_id,
                COALESCE(v.chunk_index, k.chunk_index) AS chunk_index,
                COALESCE(v.chunk_text, k.chunk_text) AS chunk_text,
                COALESCE(1.0 / (60 + v.rank), 0) +
                COALESCE(1.0 / (60 + k.rank), 0) AS rrf_score
            FROM vector_search v
            FULL OUTER JOIN keyword_search k ON v.id = k.id
        )
        SELECT
            cr.*,
            d.id AS document_id,
            d.filename,
            d.doc_type
        FROM combined_results cr
        LEFT JOIN LATERAL (
            SELECT id, filename, doc_type
            FROM documents
            WHERE tenant_id = $2
              AND content_id = cr.content_id
            ORDER BY uploaded_at DESC
            LIMIT 1
        ) d ON TRUE
        ORDER BY cr.rrf_score DESC
        LIMIT $4;
    """

    rows = await connection.fetch(
        query,
        embedding_string,
        tenant_id,
        search_request.query,
        search_request.top_k
    )

    # 6. Format search results
    results = [
        {
            "chunk_id": str(row["id"]),
            "content_id": str(row["content_id"]),
            "chunk_index": row["chunk_index"],
            "chunk_text": row["chunk_text"],
            "rrf_score": float(row["rrf_score"]),
            "document_id": (
                str(row["document_id"])
                if row["document_id"] else None
            ),
            "filename": row["filename"],
            "doc_type": row["doc_type"]
        }
        for row in rows
    ]

    # 7. Prepare response
    response = {
        "query": search_request.query,
        "search_type": "hybrid",
        "results": results,
        "cached": False
    }

    # 8. Store results in Redis
    try:
        await redis_client.set(
            cache_key,
            json.dumps(response),
            ex=settings.CACHE_TTL
        )

    except RedisError as error:
        print("REDIS CACHE WRITE ERROR:", repr(error))

    return response
