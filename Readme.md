# Resume & Job Description Intelligence Engine

A multi-tenant document intelligence backend that processes resumes and job descriptions, generates vector embeddings, and retrieves relevant information through hybrid semantic and keyword search.

Built with **FastAPI, PostgreSQL, pgvector, Gemini Embeddings, Redis, Celery, and Docker**.

## Architecture

```mermaid
flowchart TD
    A[Client / Swagger UI] --> B[FastAPI]
    B --> C[JWT Authentication]
    B --> D[PostgreSQL]

    B --> E[Redis Cache]
    B --> F[Celery Task Queue]

    F --> G[Celery Worker]
    G --> H[PDF Extraction]
    H --> I[Text Chunking]
    I --> J[Gemini Embeddings]
    J --> D

    B --> K[Hybrid Search]
    K --> L[Vector Search - pgvector]
    K --> M[Keyword Search - PostgreSQL FTS]
    L --> N[Reciprocal Rank Fusion]
    M --> N
    N --> B

    B --> O[SSE Status Updates]
```

## Core Features

### 1. Multi-Tenant Architecture

- Tenant-scoped document storage and retrieval.
- Tenant isolation enforced in database queries.
- JWT-based authentication prototype.
- SHA-256 document deduplication within each tenant.

### 2. Asynchronous Document Ingestion

- PDF upload and validation through FastAPI.
- Background processing using Celery and Redis.
- Text extraction and overlapping chunk generation.
- Gemini embedding generation with 1536-dimensional vectors.
- Embedding persistence in PostgreSQL using pgvector.
- Processing states: `PROCESSING`, `READY`, and `FAILED`.
- Automatic task retries with exponential backoff.

### 3. Hybrid Search Engine

Combines two retrieval strategies:

- **Semantic Search:** Uses Gemini embeddings and pgvector cosine distance to retrieve contextually relevant chunks.
- **Keyword Search:** Uses PostgreSQL full-text search with `tsvector`, GIN indexing, and `websearch_to_tsquery`.

Results are combined using **Reciprocal Rank Fusion (RRF)** to produce a unified ranking.

### 4. Performance and Reliability

- Redis-based search result caching.
- Server-Sent Events (SSE) for document processing updates.
- API rate limiting using SlowAPI.
- Database connection pooling with asyncpg.
- Idempotent chunk insertion using database constraints.

## Technology Stack

| Component       | Technology                  |
| --------------- | --------------------------- |
| Backend API     | Python, FastAPI             |
| Validation      | Pydantic                    |
| Database        | PostgreSQL                  |
| Vector Search   | pgvector                    |
| Embeddings      | Google Gemini               |
| Keyword Search  | PostgreSQL Full-Text Search |
| Background Jobs | Celery                      |
| Message Broker  | Redis                       |
| Caching         | Redis                       |
| Database Driver | asyncpg                     |
| Authentication  | JWT                         |
| Rate Limiting   | SlowAPI                     |
| Deployment      | Docker, Docker Compose      |

## Project Structure

```text
resume_intelligence_engine/
│
├── app/
│   ├── api/
│   │   ├── routes/
│   │   └── dependencies.py
│   ├── core/
│   ├── db/
│   ├── schemas/
│   ├── services/
│   ├── worker/
│   └── main.py
│
├── infra/
│   └── postgres/
│       └── init/
│
├── migrations/
├── storage/
│   └── uploads/
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Running the Project

### Prerequisites

- Docker Desktop with WSL2 (Windows) or Docker Engine
- Google Gemini API key

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd resume_intelligence_engine
```

### 2. Configure environment variables

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the following values in `.env`:

- PostgreSQL credentials
- Gemini API key
- JWT secret key
- Redis configuration

Never commit your actual `.env` file.

### 3. Start the application

```bash
docker compose up -d --build
```

This starts four services:

| Service    | Purpose                          |
| ---------- | -------------------------------- |
| API        | FastAPI application              |
| Worker     | Asynchronous document processing |
| PostgreSQL | Relational and vector storage    |
| Redis      | Task broker and caching          |

Ensure the required database migrations have been applied before using the API. PostgreSQL initialization scripts in `infra/postgres/init/` run when the database volume is first initialized; existing volumes do not automatically rerun them.

### 4. Access API documentation

Open:

```text
http://localhost:8000/docs
```

Use the authentication endpoints to obtain a JWT before accessing protected endpoints.

## API Endpoints

| Method | Endpoint                                 | Description                           |
| ------ | ---------------------------------------- | ------------------------------------- |
| POST   | `/api/v1/auth/register`                  | Register a user                       |
| POST   | `/api/v1/auth/login`                     | Authenticate and obtain JWT           |
| GET    | `/api/v1/auth/me`                        | Retrieve authenticated user           |
| POST   | `/api/v1/documents/extract`              | Upload a PDF document                 |
| GET    | `/api/v1/documents/{document_id}/status` | Retrieve processing status            |
| GET    | `/api/v1/documents/{document_id}/stream` | Stream processing updates through SSE |
| POST   | `/api/v1/search/`                        | Perform hybrid document search        |

## Document Processing Workflow

1. Client uploads a PDF through the API.
2. The API validates the file and calculates its SHA-256 hash.
3. Document metadata and content references are stored in PostgreSQL.
4. A background task is dispatched to Celery through Redis.
5. The worker extracts text and divides it into overlapping chunks.
6. Gemini generates embeddings for each chunk.
7. Chunks and vectors are persisted in PostgreSQL.
8. The document status is updated to `READY`.
9. Clients can monitor processing through the status endpoint or SSE stream.

## Hybrid Retrieval Workflow

For every search query:

1. Normalize the query and check the tenant-specific Redis cache.
2. Generate an embedding for the query.
3. Retrieve semantically similar chunks using pgvector.
4. Retrieve keyword matches using PostgreSQL full-text search.
5. Combine rankings using Reciprocal Rank Fusion.
6. Return ranked chunks with associated document metadata.
7. Cache the result for subsequent requests.

## Engineering Highlights

- Designed tenant-aware relational constraints and queries to prevent cross-tenant document access.
- Used asynchronous background processing to keep document ingestion separate from API request handling.
- Combined vector similarity and lexical retrieval to improve search coverage.
- Implemented RRF to combine rankings from retrieval methods with different scoring scales.
- Used Redis to reduce repeated search computation.
- Containerized the API, worker, database, and cache infrastructure for reproducible deployment.

## Future Improvements

- Retrieval quality evaluation using Recall@K and other ranking metrics.
- Document format expansion.
- Improved observability and structured logging.
- Automated database migration management.
- More comprehensive automated integration testing.

---

**Project:** Resume & Job Description Intelligence Engine  
**Focus:** Multi-tenant backend systems, asynchronous processing, vector databases, and hybrid information retrieval.

https://sqltoerdiagram.com/#s=zzVdtb5tIEP4rI3SSQcJX51111UrE3iS0DuQwTpvWPbRmN_Y2eJfCOnUV-X77iXdsSNLeqbrLl9iemWdmZ59nBh4UHIZKXyEzwuZY0ZV7GsVMcKW_pyvx10DpK4OIYklB4llAQVKOuYxBnXIAAEZgMjGHcOWYl4ZzA-_QDQzRmTEZuTCn3IswJ2LprVaMqJqexXC8pHCPI3-BI3X_6EgDy3bBmoxGuYOfJiQeluCal2jsGpdX8N50L9Kv8NG2UJmEi2-qNuXaqyk3Ri5ywDVOR6goc8qN4RAG9mhyaQGLPexLdk_h1LZHyLDKvCWa60zQqyl_HovQgO6W6H5MQwcOMlyUxxLhr5aUS88XXNJ_0bgsKivFK4Jrfcvs8QLvHx3DteEMLgxHPT7UWnykiPCcenf0O7jog9v0WFLCsCe_h7RE2uv1WqGwXMWl037NpzxM58qxB2g8Nq3zThlI1zLCftJASdcyLaOyRZGIvCWNYzyn26Y2Yrgfmzkt-32taWEkfBrHjbjSYWBbY9cxTMuF27viprys15lH8ndmO8g8t9KbUsuL0CoHB50hB1kDNC4oo27ZbQuGaIRcBA4au445cNsqWH3NM5eFLHC8qFAmlvnHBNUq0PNb134MjZEnsRhpxfEXVWOydBXK4AIN3oGac-8v6Pz5CXdve92Xnx-ODze_dZ4HTGnUBMzYZVqgbpEIOg4yhjfJhzPDHKFhR3s2RUXpRpoa29NUOAwD5mPJBH8RktskTULSF2GAGe9o-bB5VOm_WOHVNT7icMsCmk7YUpU7EzZzI8LfVvhBm8CXVGKCJYa3Y9s6bRH3w6bT76fGMmYVBgKTn1bptgjLufkfqbBeQt7y52rQa3fTXk9jGewI72eLTAheNaqN2-Utp8x20HhyiRJCv7VPvSEaDxzzyjVt6wkBlfgFFRo5vsSCz9Is4lYtvDR4DR0x-0J92SkVk-vFtIboAzCyLsHjYkgV3Jly26orqtanOr2SI_wodNafR2GLTj0LV7LhUagaDZ4aFJ6_WPG7XzYufmhYpCV4jBO6BtNy0TlyGhipS7mmd81S3FHu-WLFZRtCvtKXM0oI43O4p74Ukbp3dHDcMm7-2X7vdgHxeBVRkAua1QszGgg-j0GK7EcRRdSXebsAcwJbqt55AkiP_P-SfbcLVxG9p1wCWWULqjhrKGKWbKu4bftvnSW76Sf3f3UYvc6OrW5f44CRKn81FXaXbxXfmBp15r15Db3HN3jGv4pmDag6Bd88j0TXTYgRss7dC9V1zEu1ctO0FK8YX90uGGEYiTVbJofnFEc0ll1O2XwxE1HObYhp8mrzxAzJhe-VqvAWPP62NVBylymfJI88kNhB3VWR54uYceqJMM4KNK0xctxEhnb1npY8C2hTfm2MJmgMasfwlxQc6kcrJhmfJ9PZQe7EsZJEya0nAXr1sqTXVPlK0RXCcEB9qfSVUMRyHtFY0ZWSgkr_QclTJx_XSv-wpyvfk38bXWkoofA5eNl0Kownx60IaYNyl73eyUHhs9EVHy9phHPbcWrY3z_QldjHAVX6vd9PTg43uoI5FxLnZX_6rCsLRgjl2ecl5iscjFiaJPnBF4GIkoSbzd8
