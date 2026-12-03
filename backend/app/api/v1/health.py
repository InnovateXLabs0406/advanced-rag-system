from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from app.infrastructure.database.session import check_database
from app.infrastructure.opensearch.client import check_opensearch

router = APIRouter(tags=["health"])


@router.get("/health/live", status_code=status.HTTP_200_OK)
async def liveness() -> dict[str, str]:
    """Report whether the API process is running."""

    return {"status": "ok"}


@router.get(
    "/health/ready",
    responses={503: {"description": "One or more dependencies are unavailable."}},
)
async def readiness(request: Request) -> JSONResponse:
    """Report readiness of the configured PostgreSQL and OpenSearch clients."""

    database_engine = getattr(request.app.state, "database_engine", None)
    opensearch_client = getattr(request.app.state, "opensearch_client", None)

    database_ready = (
        await check_database(database_engine) if database_engine is not None else False
    )
    opensearch_ready = (
        await check_opensearch(opensearch_client) if opensearch_client is not None else False
    )
    ready = database_ready and opensearch_ready

    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "ready" if ready else "not_ready",
            "checks": {
                "database": "ok" if database_ready else "unavailable",
                "opensearch": "ok" if opensearch_ready else "unavailable",
            },
        },
    )
