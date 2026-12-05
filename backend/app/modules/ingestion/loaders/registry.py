from pathlib import PurePath

from app.modules.ingestion.loaders.builtin import CsvLoader, DocxLoader, PdfLoader, TextLoader
from app.modules.ingestion.loaders.types import DocumentLoader


class UnsupportedLoaderError(ValueError):
    """Raised when no loader is registered for a file extension."""


class LoaderRegistry:
    def __init__(self, loaders: list[DocumentLoader] | None = None) -> None:
        configured_loaders = loaders or [TextLoader(), CsvLoader(), PdfLoader(), DocxLoader()]
        self._loaders = {
            extension.lower(): loader
            for loader in configured_loaders
            for extension in loader.extensions
        }

    def for_filename(self, filename: str) -> DocumentLoader:
        extension = PurePath(filename).suffix.lower()
        try:
            return self._loaders[extension]
        except KeyError:
            message = f"No loader registered for {extension or 'file'}"
            raise UnsupportedLoaderError(message) from None
