import pytest
from pydantic import ValidationError

from app.modules.workspaces.schemas import WorkspaceCreateRequest


def test_workspace_request_normalizes_display_name_and_slug() -> None:
    request = WorkspaceCreateRequest(name="  Product   Docs ", slug="Product-Docs")

    assert request.name == "Product Docs"
    assert request.slug == "product-docs"


def test_workspace_request_rejects_invalid_slug() -> None:
    with pytest.raises(ValidationError):
        WorkspaceCreateRequest(name="Product Docs", slug="product_docs")
