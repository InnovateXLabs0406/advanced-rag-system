from typing import Protocol


class EmbeddingProvider(Protocol):
    name: str
    dimension: int

    def embed(self, text: str) -> list[float]:
        """Create one embedding synchronously."""

    async def aembed(self, text: str) -> list[float]:
        """Create one embedding asynchronously."""
