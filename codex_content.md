# Advanced RAG System — Codex Project Context

> This file is the source of truth for project architecture, engineering decisions, implementation phases, and instructions for Codex. Read it before making project changes. Update it when an architectural decision changes.

## 1. Project identity

- Project: `advanced-rag-system`
- GitHub organization: `InnovateXLabs0406`
- Repository: https://github.com/InnovateXLabs0406/advanced-rag-system
- Default branch: `main`
- Initial development model: solo maintainer; additional contributors may join later.
- Product goal: build a full-stack, production-oriented Advanced Retrieval-Augmented Generation (RAG) platform demonstrating strong backend engineering, search/retrieval engineering, and applied GenAI capabilities.

This is not intended to be only a basic PDF chatbot. The longer-term product should support document ingestion, configurable embeddings and LLMs, hybrid retrieval, reranking, grounded answers with citations, evaluation, agentic workflows, and multimodal document processing.

## 2. Existing repository structure — preserve it

The developer has already created this structure in VS Code:

```text
advanced-rag-system/
├── backend/
│   ├── app/
│   ├── tests/
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── hooks/
│   │   └── lib/
│   ├── public/
│   └── package.json
├── infrastructure/
│   └── docker/
│       └── docker-compose.yml
├── docs/
├── scripts/
└── README.md
```

**Do not replace this structure with a different top-level structure.** Extend the existing directories. Before editing, inspect the actual files and Git status. Some files may already contain implementation.

## 3. Confirmed technology and architecture decisions

| Area | Decision |
|---|---|
| Backend | Python + FastAPI |
| Frontend | React + TypeScript (confirm exact tooling from existing `package.json`) |
| Architecture | Modular Monolith |
| Primary database | PostgreSQL |
| Search and vector retrieval | OpenSearch |
| ORM | SQLAlchemy 2.x |
| Database migrations | Alembic |
| Configuration | Pydantic Settings |
| Embeddings | Configurable provider behind an interface; OpenAI-compatible adapter |
| LLM generation | Configurable provider behind an interface |
| Background processing | Separate worker process, initially within the same backend codebase |
| Local infrastructure | Docker Compose |
| Backend tests | Pytest |
| Frontend tests | Use the test tooling already present; add one if absent and justified |
| Observability | Structured logging first; OpenTelemetry integration as the platform grows |

### Architecture choice: Modular Monolith

Build one backend application with clear internal modules. Run the FastAPI API and background worker as separate processes/containers from the same codebase when needed.

Do **not** start with microservices. A modular monolith is easier for a solo developer to build, test, debug, and deploy. Preserve module boundaries so components can be extracted into services later if a concrete scaling, reliability, deployment, or team-ownership need arises.

Modules must communicate through public service interfaces. Avoid reaching into another module's internal repositories, ORM models, or private implementation details.

## 4. Logical system architecture

### Client layer — React frontend

The frontend will provide:
- Authentication and workspace selection.
- Dashboard and usage overview.
- Document upload and document lifecycle management.
- Ingestion status and error visibility.
- RAG chat with streaming responses and source citations.
- Search interface.
- Evaluation and quality dashboard.

### Application layer — FastAPI modular monolith

The backend modules are:

| Module | Responsibility |
|---|---|
| `auth` | Registration, login, token management, authorization |
| `workspaces` | Workspace/tenant membership and access boundaries |
| `documents` | Document metadata, lifecycle and ownership |
| `ingestion` | File extraction, parsing, chunking and ingestion jobs |
| `embeddings` | Embedding provider abstraction and vector generation |
| `retrieval` | Keyword/vector/hybrid search, filters and reranking |
| `generation` | Prompt construction and grounded LLM responses |
| `conversations` | Chat sessions and message history |
| `evaluation` | Retrieval and answer quality metrics and evaluation runs |

### Data and infrastructure layer

- **PostgreSQL:** source of truth for users, workspaces, memberships, document metadata, ingestion jobs, conversations, messages, and evaluation records.
- **OpenSearch:** searchable chunks, vector embeddings, keyword indexes, and retrieval metadata.
- **Object storage:** original uploaded files. Use a storage interface so local development storage and S3-compatible storage can be supported.
- **Embedding/LLM providers:** external model APIs accessed through provider interfaces, with configurable endpoints, model names, credentials, timeouts, and retry policies.
- **Background worker:** handles long-running ingestion outside HTTP request handlers.

## 5. Data ownership and RAG design rules

1. PostgreSQL is the source of truth for application and workflow metadata.
2. OpenSearch stores derived searchable chunk records and embeddings; it is not the source of truth for document lifecycle.
3. Store original files in object storage, not as large PostgreSQL blobs.
4. Each chunk must retain `document_id`, `workspace_id`, chunk order, source location (page/section where available), and relevant metadata.
5. Every retrieval query must enforce workspace/tenant authorization filters. Never rely only on the frontend to enforce data isolation.
6. Ingestion and query embedding must use compatible embedding model/version and vector dimensions.
7. Store embedding provider, model/version, dimension, chunking configuration/version, and index version so re-indexing can be managed safely.
8. Design ingestion operations to be idempotent. Retries must not create uncontrolled duplicate chunks.
9. Handle partial failures between PostgreSQL, object storage, and OpenSearch. Persist job states and make retry/reconciliation possible.
10. Keep citations grounded in retrieved source metadata. If evidence is insufficient, the answer should say so rather than fabricate an answer.

### Example OpenSearch chunk record

This is an illustrative schema, not a fixed embedding dimension:

```json
{
  "chunk_id": "uuid",
  "document_id": "uuid",
  "workspace_id": "uuid",
  "content": "Extracted document text...",
  "embedding": [],
  "metadata": {
    "filename": "policy.pdf",
    "page_number": 5,
    "chunk_index": 12
  },
  "embedding_provider": "configured-provider",
  "embedding_model": "configured-model",
  "embedding_dimension": 1536,
  "index_version": "v1"
}
```

The actual vector dimension must match the selected embedding model. Never hardcode a sample dimension as a universal value.

## 6. Target backend structure

Extend `backend/app/` toward this structure incrementally. Do not create every empty file at once; add modules when their implementation phase begins.

```text
backend/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── dependencies.py
│   │   └── v1/
│   │       ├── health.py
│   │       ├── auth.py
│   │       ├── documents.py
│   │       ├── ingestion.py
│   │       ├── retrieval.py
│   │       ├── chat.py
│   │       └── evaluation.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── exceptions.py
│   │   └── security.py
│   ├── modules/
│   │   ├── auth/
│   │   ├── workspaces/
│   │   ├── documents/
│   │   ├── ingestion/
│   │   │   ├── loaders/
│   │   │   ├── parsers/
│   │   │   └── chunking/
│   │   ├── embeddings/
│   │   │   └── providers/
│   │   ├── retrieval/
│   │   │   ├── search/
│   │   │   └── reranking/
│   │   ├── generation/
│   │   │   ├── prompts/
│   │   │   └── providers/
│   │   ├── conversations/
│   │   └── evaluation/
│   ├── infrastructure/
│   │   ├── database/
│   │   ├── opensearch/
│   │   ├── storage/
│   │   └── llm/
│   └── workers/
│       └── ingestion_worker.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── Dockerfile
├── pyproject.toml
└── .env.example
```

## 7. Target frontend structure

Preserve the existing `frontend/src/` directories and organize feature code within them:

```text
frontend/
└── src/
    ├── app/
    │   ├── routes/
    │   ├── providers/
    │   └── layouts/
    ├── components/
    │   ├── ui/
    │   ├── layout/
    │   └── common/
    ├── features/
    │   ├── auth/
    │   ├── dashboard/
    │   ├── documents/
    │   ├── ingestion/
    │   ├── chat/
    │   ├── search/
    │   └── evaluation/
    ├── hooks/
    └── lib/
        ├── api-client.ts
        ├── auth.ts
        ├── constants.ts
        └── utils.ts
```

Inspect the existing frontend stack and dependencies before changing them. Do not replace the frontend framework or build tooling without approval.

## 8. API direction

Use versioned REST endpoints. Implement them only in the relevant phase.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Register user |
| `POST` | `/api/v1/auth/login` | Login |
| `GET` | `/api/v1/documents` | List accessible documents |
| `POST` | `/api/v1/documents/upload` | Upload document |
| `GET` | `/api/v1/documents/{document_id}` | Document details |
| `DELETE` | `/api/v1/documents/{document_id}` | Delete document |
| `GET` | `/api/v1/ingestion/jobs/{job_id}` | Ingestion job status |
| `POST` | `/api/v1/retrieval/search` | Search chunks |
| `POST` | `/api/v1/chat/completions` | Ask a RAG question |
| `GET` | `/api/v1/conversations` | List conversations |
| `POST` | `/api/v1/evaluation/runs` | Start evaluation |
| `GET` | `/health/live` | Liveness check |
| `GET` | `/health/ready` | Dependency readiness check |

Health endpoints may be implemented outside `/api/v1` for deployment probes.

## 9. End-to-end workflows

### A. Document ingestion

1. Authenticated user uploads a supported file.
2. Backend validates file size, extension, MIME/content type, workspace access, and upload policy.
3. Original file is stored through the storage abstraction.
4. PostgreSQL records document metadata and an ingestion job.
5. Worker claims a pending job safely.
6. Worker extracts text using a parser selected by file type.
7. Text is normalized and split into configurable chunks.
8. Embedding provider generates vectors in batches.
9. Worker indexes chunks and metadata in OpenSearch.
10. Worker updates document/job state in PostgreSQL.
11. Failures are recorded with safe error details and retry policy.

Initial file types can include PDF, DOCX, TXT and CSV. Add OCR and more complex formats in later phases.

### B. Query and retrieval

1. User submits a question in the React chat.
2. Backend authenticates the user and resolves workspace access.
3. Query is validated and optionally rewritten.
4. Query embedding is generated using a compatible embedding model.
5. OpenSearch performs vector and BM25 keyword retrieval.
6. Results are fused/ranked and filtered by workspace/document permissions.
7. Optional reranker reorders candidates.
8. Context builder deduplicates chunks and respects token limits.
9. LLM generates an answer grounded in the retrieved context.
10. API returns answer, source citations, and useful metadata; support streaming when implemented.

### C. Evaluation

Track retrieval and answer quality separately. Candidate metrics:
- Recall@K and Precision@K
- MRR and NDCG
- Context precision and context recall
- Faithfulness and answer relevance
- Latency, token usage, and estimated provider cost

Do not report an evaluation metric unless it is computed from a defined dataset and documented methodology.

## 10. Implementation roadmap

Build in the following order. Each phase must produce a working, testable increment.

### Phase 1 — Foundation

- Inspect repository and current implementation.
- Verify Python and frontend versions/tooling.
- Configure backend dependencies and development tooling.
- Implement typed settings and `.env.example`.
- Implement FastAPI application startup/lifespan.
- Configure PostgreSQL connection/session lifecycle.
- Configure OpenSearch client lifecycle.
- Add liveness and readiness endpoints.
- Set up Alembic and an initial migration workflow.
- Configure Docker Compose for local development.
- Add baseline backend tests and CI checks.
- Document local setup.

**Acceptance criteria:** backend starts locally; configuration is validated; PostgreSQL and OpenSearch connect; health endpoints work; migrations can be run; tests pass; frontend remains buildable.

### Phase 2 — Authentication, workspaces, and documents

- User registration and login.
- Secure password hashing and token handling.
- Workspace and membership models.
- Authorization dependencies.
- Document metadata model and repository/service/API.
- Upload validation and storage interface.
- Basic document management UI.

**Acceptance criteria:** authenticated users can manage documents only within authorized workspaces.

### Phase 3 — Ingestion pipeline

- Ingestion job model and state transitions.
- Separate worker process.
- Safe job claiming, retries, and idempotency.
- File-type detection and parsers for initial formats.
- Text extraction and normalization.
- Configurable chunking strategies.
- Page/section/source metadata.
- Ingestion status UI.

**Acceptance criteria:** upload creates a job; worker processes it asynchronously; status and failures are visible; retries do not create uncontrolled duplicates.

### Phase 4 — Embeddings and indexing

- Embedding interface/protocol.
- Configurable OpenAI-compatible embedding adapter.
- Timeouts, retries, batching and provider error handling.
- Model and dimension validation.
- Versioned OpenSearch index mapping.
- Chunk indexing and deletion/re-indexing behavior.
- Workspace and document metadata filters.

**Acceptance criteria:** processed chunks are indexed and can be retrieved with correct metadata and tenant filters.

### Phase 5 — Advanced retrieval

- BM25 keyword search.
- Vector similarity search.
- Hybrid retrieval and rank fusion.
- Metadata filters.
- Query rewriting or multi-query retrieval where useful.
- Reranking interface and provider implementation.
- Retrieval evaluation dataset and metrics.

**Acceptance criteria:** search returns ranked, authorized chunks with traceable source metadata and measurable retrieval quality.

### Phase 6 — Generation and chat

- LLM provider abstraction.
- Prompt templates/versioning.
- Context assembly and token budgeting.
- Grounded response generation.
- Citation formatting.
- Conversation and message persistence.
- Streaming responses.
- Insufficient-evidence behavior and error handling.
- Chat UI with citations and conversation history.

**Acceptance criteria:** user can ask questions about authorized documents and receive grounded responses with source citations.

### Phase 7 — Advanced AI capabilities

Add only after the core RAG pipeline is reliable:
- Agentic RAG and controlled tool execution.
- Query intent classification and routing.
- Multi-step retrieval.
- Knowledge graph integration where it improves the use case.
- Multimodal ingestion for images, audio, and video.
- OCR and image understanding.
- Feedback loops and advanced evaluation.

**Acceptance criteria:** each advanced capability has a defined use case, tests, measurable benefit, and documented limitations.

### Phase 8 — Production hardening and deployment

- Redis caching only where justified.
- Rate limiting, quotas, and abuse controls.
- Workspace isolation/security review.
- Structured logs, metrics, tracing and OpenTelemetry.
- Load/performance testing.
- Database backup and restore procedures.
- Secure secrets management and TLS.
- Container/resource limits and deployment configuration.
- CI/CD and operational documentation.

**Acceptance criteria:** deployment process, security controls, observability, recovery procedures, and performance limits are documented and tested. Do not call the system production-ready until these controls are actually implemented and verified.

## 11. Infrastructure and local development

The existing Compose file is:

`infrastructure/docker/docker-compose.yml`

Start with services needed for Phase 1:
- PostgreSQL
- OpenSearch
- FastAPI backend
- Frontend (if the current frontend setup supports containerized development)
- Worker when the worker entry point is implemented

Add Redis and object storage when the corresponding features are introduced.

Pin tested container image versions. Local OpenSearch configurations that disable security are development-only. Production must use authentication, TLS, secure secrets, network restrictions, backups, and monitoring.

Keep Docker Compose commands and environment assumptions documented in `README.md`.

## 12. Engineering standards

- Use Python type hints and Pydantic validation.
- Use SQLAlchemy 2.x consistently; if async database access is selected, use `asyncpg` consistently.
- Manage database schema changes with Alembic.
- Use FastAPI lifespan for startup/shutdown of shared clients and connection pools.
- Use dependency injection for request-scoped resources.
- Keep configuration centralized and typed.
- Commit `.env.example`; never commit `.env`, API keys, tokens, or secrets.
- Use structured logs and correlation/request IDs.
- Apply timeouts and bounded retries to external calls.
- Validate file size, content type, file contents, and parser resource limits.
- Ensure tenant/workspace authorization in backend services and retrieval queries.
- Add unit tests for business logic and integration tests for database/search adapters.
- Use linting, formatting, type checks, and automated tests in CI.
- Avoid unnecessary abstractions, infrastructure, and premature optimization.
- Document architectural trade-offs and operational assumptions.

## 13. Git and pull request workflow

- Do development on feature branches, not directly on `main`.
- Suggested first branch: `feature/phase-1-foundation`.
- Keep commits focused and descriptive.
- Open a pull request for each meaningful milestone.
- Keep `main` protected with pull-request rules.
- As a solo maintainer, do not require an approval count that prevents your own PR from merging. Increase the approval requirement when another reviewer is available.
- Add required status checks only after CI workflows exist and pass.
- Never force-push or rewrite shared history without explicit approval.

Example:

```bash
git checkout main
git pull origin main
git checkout -b feature/phase-1-foundation
```

## 14. Rules for Codex

Before every task:

1. Read this file and the relevant project documentation.
2. Inspect the actual repository tree, current branch, and `git status`.
3. Read existing files before editing them.
4. Identify the smallest useful implementation step.
5. State the intended changes and affected files before substantial edits.

During implementation:

- Preserve the existing top-level folder structure.
- Do not replace existing code blindly.
- Do not change confirmed architecture or technology decisions without asking.
- Do not introduce microservices, Kubernetes, Kafka, Redis, or other infrastructure without a concrete requirement and explanation.
- Do not implement all phases in one pass.
- Keep changes scoped to the current phase.
- Do not invent credentials or put secrets in source code.
- Do not silently weaken security or tests.
- Ask before destructive operations, deleting files, force-pushing, or changing GitHub settings.

After implementation:

1. Run relevant tests, linting, type checks, and build commands.
2. Report exact commands and actual outcomes.
3. Summarize files created/changed.
4. Explain any limitations, failures, or skipped checks.
5. Recommend the next smallest task.

Never claim a command or test passed unless it was actually run and passed.

## 15. First task for Codex — Phase 1 repository assessment

Start with inspection only; do not make broad changes immediately.

1. Read this `codex_content.md` and the existing `README.md`.
2. Inspect all current files under `backend/`, `frontend/`, and `infrastructure/docker/`.
3. Check `git status` and the current branch.
4. Identify existing dependencies, code, configuration, and tests.
5. Compare the current repository with Phase 1 requirements above.
6. Produce:
   - Current-state assessment.
   - Missing or incomplete Phase 1 items.
   - Risks or inconsistencies.
   - A short, ordered implementation plan.
   - The first small coding task and its acceptance criteria.
7. Wait for approval before major structural changes or destructive edits.

The first coding milestone should be a minimal, runnable backend foundation using the existing structure. Do not implement the complete RAG pipeline yet.
