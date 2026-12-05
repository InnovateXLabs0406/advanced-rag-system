from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class LoadedPage:
    """A logical source unit produced by a file loader."""

    content: str
    page_number: int | None = None
    metadata: dict[str, str | int | float | bool] = field(default_factory=dict)


class DocumentLoader(Protocol):
    extensions: Sequence[str]

    def load(self, content: bytes) -> list[LoadedPage]:
        """Extract logical pages or sections from a document."""
