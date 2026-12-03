import asyncio
from urllib.parse import urlparse

from opensearchpy import OpenSearch

from app.core.config import Settings


def create_client(settings: Settings) -> OpenSearch:
    """Create an async OpenSearch client from application settings."""

    parsed_url = urlparse(settings.opensearch_url)
    scheme = parsed_url.scheme or "http"
    host = parsed_url.hostname or "localhost"
    port = parsed_url.port or (443 if scheme == "https" else 9200)

    client_kwargs: dict[str, object] = {
        "hosts": [{"host": host, "port": port}],
        "use_ssl": scheme == "https",
        "verify_certs": settings.opensearch_verify_certs,
        "ssl_assert_hostname": settings.opensearch_verify_certs,
        "ssl_show_warn": settings.opensearch_verify_certs,
        "timeout": settings.opensearch_timeout,
    }
    if settings.opensearch_username and settings.opensearch_password:
        client_kwargs["http_auth"] = (
            settings.opensearch_username,
            settings.opensearch_password,
        )

    return OpenSearch(**client_kwargs)


async def check_opensearch(client: OpenSearch) -> bool:
    """Return whether OpenSearch reports a healthy cluster state."""

    try:
        response = await asyncio.to_thread(client.cluster.health)
        return response.get("status") in {"green", "yellow"}
    except Exception:
        return False
