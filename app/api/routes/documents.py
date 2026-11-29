from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Request

from pathlib import Path
from uuid import uuid4
from typing import Literal
import hashlib
import asyncpg
import asyncio
import json

from fastapi.responses import StreamingResponse
from uuid import UUID
from app.core.limiter import limiter
from fastapi import Request
from app.db.database import get_db_connection
from app.api.dependencies import get_current_user
from app.worker.tasks import process_document_task


STORAGE_DIR = Path("storage/uploads")
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"]
)


@router.post("/extract")
@limiter.limit("5/minute")
async def extract_pdf(
    request: Request,
    doc_type: Literal["RESUME", "JOB_DESCRIPTION"],
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    connection: asyncpg.Connection = Depends(get_db_connection)
):

    tenant_id = current_user["tenant_id"]

    file_path = None
    content_saved = False
    should_process = False

    try:
        # 1. Validate PDF
        if file.content_type != "application/pdf":
            raise HTTPException(400, "Only PDF files are allowed")

        file_bytes = await file.read()

        if not file_bytes.startswith(b"%PDF-"):
            raise HTTPException(400, "Invalid PDF file")

        # 2. Calculate SHA-256
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # 3. Check for existing content
        async with connection.transaction():

            content = await connection.fetchrow(
                """
                SELECT id, storage_key, status
                FROM document_contents
                WHERE tenant_id = $1 AND sha256 = $2
                """,
                tenant_id,
                file_hash
            )

            duplicate = content is not None

            if content is None:

                # 4. Save PDF
                file_id = uuid4()
                file_path = STORAGE_DIR / f"{file_id}.pdf"
                file_path.write_bytes(file_bytes)

                # 5. Create processing record
                content = await connection.fetchrow(
                    """
                    INSERT INTO document_contents (
                        tenant_id,
                        sha256,
                        storage_key,
                        media_type,
                        status
                    )
                    VALUES ($1, $2, $3, $4, 'PROCESSING')
                    ON CONFLICT (tenant_id, sha256) DO NOTHING
                    RETURNING id, storage_key, status
                    """,
                    tenant_id,
                    file_hash,
                    str(file_path),
                    "application/pdf"
                )

                if content is None:
                    # Another request inserted the same content
                    file_path.unlink(missing_ok=True)
                    file_path = None

                    content = await connection.fetchrow(
                        """
                        SELECT id, storage_key, status
                        FROM document_contents
                        WHERE tenant_id = $1 AND sha256 = $2
                        """,
                        tenant_id,
                        file_hash
                    )

                    duplicate = True

                else:
                    content_saved = True
                    should_process = True

            content_id = content["id"]
            storage_key = content["storage_key"]
            status = content["status"]

            # 6. Retry previously failed processing
            if status == "FAILED":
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
                should_process = True
                status = "PROCESSING"

            # 7. Create document metadata
            document = await connection.fetchrow(
                """
                INSERT INTO documents (
                    tenant_id,
                    content_id,
                    filename,
                    doc_type,
                    metadata
                )
                VALUES ($1, $2, $3, $4, '{}'::jsonb)
                RETURNING id, filename, doc_type, uploaded_at
                """,
                tenant_id,
                content_id,
                file.filename or "uploaded.pdf",
                doc_type
            )

        # 8. Dispatch background task AFTER transaction commits
        task_id = None

        if should_process:
            try:
                task = process_document_task.delay(
                    str(tenant_id),
                    str(content_id),
                    storage_key
                )
                task_id = task.id

            except Exception as error:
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

                raise HTTPException(
                    503,
                    "Could not queue document processing"
                )

        return {
            "document_id": str(document["id"]),
            "content_id": str(content_id),
            "filename": document["filename"],
            "doc_type": document["doc_type"],
            "sha256": file_hash,
            "duplicate": duplicate,
            "status": status,
            "task_id": task_id
        }

    except HTTPException:
        raise

    except Exception as error:

        if file_path is not None and not content_saved:
            file_path.unlink(missing_ok=True)

        print("UPLOAD ERROR:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Internal upload error"
        )


@router.get("/{document_id}/status")
async def get_document_status(
    document_id: str,
    current_user: dict = Depends(get_current_user),
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    tenant_id = current_user["tenant_id"]

    try:
        document = await connection.fetchrow(
            """
            SELECT
                d.id AS document_id,
                d.filename,
                d.doc_type,
                dc.id AS content_id,
                dc.status,
                dc.error_message,
                dc.processed_at,
                (
                    SELECT COUNT(*)
                    FROM document_chunks ch
                    WHERE ch.tenant_id = d.tenant_id
                      AND ch.content_id = d.content_id
                ) AS total_chunks
            FROM documents d
            JOIN document_contents dc
              ON dc.tenant_id = d.tenant_id
             AND dc.id = d.content_id
            WHERE d.id = $1
              AND d.tenant_id = $2
            """,
            document_id,
            tenant_id
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        return {
            "document_id": str(document["document_id"]),
            "content_id": str(document["content_id"]),
            "filename": document["filename"],
            "doc_type": document["doc_type"],
            "status": document["status"],
            "total_chunks": document["total_chunks"],
            "processed_at": document["processed_at"],
            "error_message": document["error_message"]
        }

    except HTTPException:
        raise

    except Exception as error:
        print("STATUS ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve document status"
        )


@router.get("/{document_id}/stream")
async def stream_document_status(
    document_id: UUID,
    current_user: dict = Depends(get_current_user),
    connection: asyncpg.Connection = Depends(get_db_connection)
):
    tenant_id = current_user["tenant_id"]

    # Verify document belongs to this tenant
    exists = await connection.fetchval(
        """
        SELECT EXISTS (
            SELECT 1
            FROM documents
            WHERE id = $1 AND tenant_id = $2
        )
        """,
        document_id,
        tenant_id
    )

    if not exists:
        raise HTTPException(404, "Document not found")

    async def event_generator():
        last_status = None

        while True:
            status = await connection.fetchrow(
                """
                SELECT
                    dc.status,
                    dc.error_message,
                    dc.processed_at,
                    (
                        SELECT COUNT(*)
                        FROM document_chunks ch
                        WHERE ch.tenant_id = dc.tenant_id
                          AND ch.content_id = dc.id
                    ) AS total_chunks
                FROM documents d
                JOIN document_contents dc
                  ON dc.tenant_id = d.tenant_id
                 AND dc.id = d.content_id
                WHERE d.id = $1
                  AND d.tenant_id = $2
                """,
                document_id,
                tenant_id
            )

            if status is None:
                break

            current_status = status["status"]

            if current_status != last_status:
                data = {
                    "status": current_status,
                    "total_chunks": status["total_chunks"],
                    "processed_at": (
                        status["processed_at"].isoformat()
                        if status["processed_at"] else None
                    ),
                    "error_message": status["error_message"]
                }

                yield (
                    f"event: status\n"
                    f"data: {json.dumps(data)}\n\n"
                )

                last_status = current_status

            if current_status in ("READY", "FAILED"):
                break

            await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
