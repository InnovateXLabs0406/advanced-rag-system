from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.documents import router as documents_router
from app.api.v1.health import router as health_router
from app.api.v1.ingestion import router as ingestion_router
from app.api.v1.retrieval import router as retrieval_router
from app.api.v1.workspaces import router as workspaces_router
from app.core.config import get_settings
from app.infrastructure.database import models as _database_models  # noqa: F401
from app.infrastructure.database.session import create_engine, create_session_factory
from app.infrastructure.opensearch.client import create_client
from app.infrastructure.storage.local import LocalStorage


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage shared application resources."""

    settings = get_settings()
    database_engine = create_engine(settings)
    application.state.database_engine = database_engine
    application.state.database_session_factory = create_session_factory(database_engine)
    application.state.opensearch_client = create_client(settings)
    application.state.storage = LocalStorage(settings.storage_path)

    try:
        yield
    finally:
        application.state.opensearch_client.close()
        await database_engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(health_router)
    application.include_router(auth_router, prefix=settings.api_prefix)
    application.include_router(workspaces_router, prefix=settings.api_prefix)
    application.include_router(documents_router, prefix=settings.api_prefix)
    application.include_router(ingestion_router, prefix=settings.api_prefix)
    application.include_router(retrieval_router, prefix=settings.api_prefix)
    application.include_router(chat_router, prefix=settings.api_prefix)
    return application


app = create_app()
