from app.infrastructure.database.base import Base
from app.modules.auth.models import User
from app.modules.documents.models import Document
from app.modules.workspaces.models import Workspace, WorkspaceMembership


def test_phase_two_models_are_registered() -> None:
    assert {"users", "workspaces", "workspace_memberships", "documents"} <= set(
        Base.metadata.tables
    )
    assert User.__tablename__ == "users"
    assert Workspace.__tablename__ == "workspaces"
    assert WorkspaceMembership.__tablename__ == "workspace_memberships"
    assert Document.__tablename__ == "documents"
