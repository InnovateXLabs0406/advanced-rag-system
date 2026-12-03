# Backend

FastAPI backend for document ingestion, retrieval, generation, and chat APIs.

## Local development

From this directory, install the project and development dependencies:

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Run the API:

```bash
uvicorn app.main:app --reload
```

Health checks:

- `GET /health/live` confirms that the API process is running.
- `GET /health/ready` checks PostgreSQL and OpenSearch connectivity.

Authentication endpoints:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me` (Bearer token required)
- `GET /api/v1/workspaces/{workspace_id}/access` (Bearer token and membership required)

For host-run development, copy `.env.example` to `.env` and replace the
placeholder credentials with the values used by the local Compose services.

Run tests with:

```bash
pytest
```

