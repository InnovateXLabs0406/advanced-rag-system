# advanced-rag-system
A production-oriented Advanced RAG framework featuring hybrid search, semantic retrieval, reranking, multimodal ingestion, metadata filtering, and scalable LLM-powered question answering.

## Local development

Start PostgreSQL, OpenSearch, and the backend container from the repository root:

```bash
docker compose --project-directory . --env-file .env \
  -f infrastructure/docker/docker-compose.yml up -d --build
```

The backend API is available at `http://127.0.0.1:8000` and its Swagger UI is at
`http://127.0.0.1:8000/docs`.

For host-run backend development, use the environment and commands documented in
`backend/README.md`. For frontend development:

```bash
cd frontend
npm install
npm run dev
```

CI runs backend Ruff/Pytest/Alembic checks and frontend build/tests.
