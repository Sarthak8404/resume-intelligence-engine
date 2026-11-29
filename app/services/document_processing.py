
from pathlib import Path
import asyncpg
from pypdf import PdfReader

from uuid import UUID
from app.core.config import settings
from app.services.chunking import chunk_text
from app.services.embedding import embed_text


class PermanentDocumentError(Exception):
    pass

async def process_document(
    tenant_id: str,
    content_id: str,
    storage_key: str
):
    tenant_id = UUID(tenant_id)
    content_id = UUID(content_id)
    connection = None
    

    try:
        # 1. Establish a database connection
        connection = await asyncpg.connect(
            host=settings.DATABASE_HOST,
            port=settings.DATABASE_PORT,
            user=settings.DATABASE_USER,
            password=settings.DATABASE_PASSWORD,
            database=settings.DATABASE_NAME
        )

        await connection.execute(
             """
                UPDATE document_contents
                SET status = 'PROCESSING',
                    error_message = NULL
                WHERE tenant_id = $1 AND id = $2
                """,
                tenant_id,
                content_id
            )
        
        # 2. Extract text from the PDF
        pdf = PdfReader(str(Path(storage_key)))

        extracted_text = ""

        for page in pdf.pages:
            extracted_text += page.extract_text() or ""

        if not extracted_text.strip():
            raise PermanentDocumentError(
                "No extractable text found in PDF"
            )

        # 3. Update extracted text in database
        await connection.execute(
            """
            UPDATE document_contents
            SET extracted_text = $1,
                status = 'PROCESSING'
            WHERE tenant_id = $2 AND id = $3
            """,
            extracted_text,
            tenant_id,
            content_id
        )

        # 4. Split text into chunks
        chunks = chunk_text(extracted_text)

        # 5. Generate embeddings
        embedded_chunks = []

        for index, chunk in enumerate(chunks):
            embedding = await embed_text(chunk)

            if len(embedding) != 1536:
                raise ValueError("Unexpected embedding dimension")

            embedded_chunks.append({
                "index": index,
                "text": chunk,
                "token_count": len(chunk.split()),
                "embedding": (
                    "[" + ",".join(map(str, embedding)) + "]"
                )
            })

        # 6. Store chunks and embeddings
        async with connection.transaction():

            for item in embedded_chunks:
                await connection.execute(
                    """
                    INSERT INTO document_chunks (
                        tenant_id,
                        content_id,
                        chunk_index,
                        chunk_text,
                        token_count,
                        embedding
                    )
                    VALUES ($1, $2, $3, $4, $5, $6::vector)
                    ON CONFLICT (
                        tenant_id, content_id, chunk_index
                    ) DO NOTHING
                    """,
                    tenant_id,
                    content_id,
                    item["index"],
                    item["text"],
                    item["token_count"],
                    item["embedding"]
                )

            # 7. Mark document as ready
            await connection.execute(
                """
                UPDATE document_contents
                SET status = 'READY',
                    processed_at = NOW(),
                    error_message = NULL
                WHERE tenant_id = $1 AND id = $2
                """,
                tenant_id,
                content_id
            )

    except Exception as error:

        if connection is not None:
            await connection.execute(
                """
                UPDATE document_contents
                SET status = 'FAILED',
                    error_message = $1
                WHERE tenant_id = $2 AND id = $3
                """,
                str(error)[:1000],
                tenant_id,
                content_id
            )

        raise

    finally:
        if connection is not None:
            await connection.close()
