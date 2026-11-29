import asyncio

from app.worker.celery_app import celery_app
from app.services.document_processing import (
    process_document,
    PermanentDocumentError
)


@celery_app.task(
    name="app.worker.tasks.process_document_task",
    bind=True,
    autoretry_for=(Exception,),
    dont_autoretry_for=(PermanentDocumentError,),
    retry_kwargs={"max_retries": 3},
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True
)
def process_document_task(
    self,
    tenant_id: str,
    content_id: str,
    storage_key: str
):
    return asyncio.run(
        process_document(
            tenant_id=tenant_id,
            content_id=content_id,
            storage_key=storage_key
        )
    )
