"""Processamento de PDF, HTML, texto e RSS."""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass, field
from typing import Any

from bs4 import BeautifulSoup

MAX_BYTES = 25_000_000
MAX_PAGES = 200


@dataclass(slots=True)
class DocumentPage:
    number: int
    text: str
    section: str | None = None


@dataclass(slots=True)
class ProcessedDocument:
    document_id: str
    document_version_id: str
    content_hash: str
    text: str
    pages: list[DocumentPage]
    content_type: str
    source_url: str | None = None
    titulo: str | None = None
    instituicao: str | None = None
    processo_seletivo_id: str | None = None
    metadados: dict[str, Any] = field(default_factory=dict)

    @property
    def page_count(self) -> int:
        return len(self.pages)


def _hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _html_text(content: bytes) -> tuple[str, str | None]:
    soup = BeautifulSoup(content, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else None
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "form"]):
        tag.decompose()
    text = soup.get_text("\n", strip=True)
    return text, title


def process_bytes(
    content: bytes,
    *,
    document_id: str,
    content_type: str = "text/plain",
    source_url: str | None = None,
    titulo: str | None = None,
    instituicao: str | None = None,
    processo_seletivo_id: str | None = None,
) -> ProcessedDocument:
    if len(content) > MAX_BYTES:
        raise ValueError("documento excede limite de bytes")
    digest = _hash(content)
    ctype = (content_type or "").lower()
    pages: list[DocumentPage] = []
    title = titulo
    if "pdf" in ctype or content.startswith(b"%PDF"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        for index, page in enumerate(reader.pages[:MAX_PAGES], start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(DocumentPage(number=index, text=text))
        text = "\n".join(p.text for p in pages)
    elif "html" in ctype or b"<html" in content[:1000].lower():
        text, parsed_title = _html_text(content)
        title = title or parsed_title
        pages = [DocumentPage(number=1, text=text)]
    else:
        text = content.decode("utf-8", errors="replace")
        pages = [DocumentPage(number=1, text=text)]
    if not text.strip():
        raise ValueError("documento sem texto extraível")
    return ProcessedDocument(
        document_id=document_id,
        document_version_id=digest[:32],
        content_hash=digest,
        text=text,
        pages=pages,
        content_type=ctype or "text/plain",
        source_url=source_url,
        titulo=title,
        instituicao=instituicao,
        processo_seletivo_id=processo_seletivo_id,
        metadados={"page_count": len(pages), "bytes": len(content)},
    )
