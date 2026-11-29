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
Copy-
```
