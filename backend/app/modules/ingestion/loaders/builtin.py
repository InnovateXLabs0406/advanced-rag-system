import csv
import io
from collections.abc import Sequence

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.modules.ingestion.loaders.types import LoadedPage


class TextLoader:
    extensions: Sequence[str] = (".txt",)

    def load(self, content: bytes) -> list[LoadedPage]:
        return [LoadedPage(content=content.decode("utf-8-sig"), page_number=1)]


class CsvLoader:
    extensions: Sequence[str] = (".csv",)

    def load(self, content: bytes) -> list[LoadedPage]:
        text = content.decode("utf-8-sig")
        rows = csv.reader(io.StringIO(text))
        rendered_rows = [" | ".join(cell.strip() for cell in row) for row in rows]
        return [LoadedPage(content="\n".join(rendered_rows), page_number=1)]


class PdfLoader:
    extensions: Sequence[str] = (".pdf",)

    def load(self, content: bytes) -> list[LoadedPage]:
        reader = PdfReader(io.BytesIO(content))
        return [
            LoadedPage(content=page.extract_text() or "", page_number=index)
            for index, page in enumerate(reader.pages, start=1)
        ]


class DocxLoader:
    extensions: Sequence[str] = (".docx",)

    def load(self, content: bytes) -> list[LoadedPage]:
        document = DocxDocument(io.BytesIO(content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
        for table in document.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text.strip() for cell in row.cells))
        return [LoadedPage(content="\n".join(paragraphs))]
