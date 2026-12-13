"""Extracción de texto por página (1-indexada) desde un PDF."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class Page:
    number: int  # 1-indexada, igual que la numeración física del PDF
    text: str

    @property
    def empty(self) -> bool:
        return len(self.text.strip()) < 20


def extract_pages(pdf_path: str | Path) -> list[Page]:
    reader = PdfReader(str(pdf_path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:  # página corrupta: se trata como vacía, no rompe el lote
            text = ""
        pages.append(Page(number=i, text=text.strip()))
    return pages


def chunk_pages(pages: list[Page], max_chars: int = 24000) -> list[list[Page]]:
    """Agrupa páginas con texto en bloques de ~max_chars sin partir páginas."""
    chunks: list[list[Page]] = []
    current: list[Page] = []
    size = 0
    for p in pages:
        if p.empty:
            continue
        if current and size + len(p.text) > max_chars:
            chunks.append(current)
            current, size = [], 0
        current.append(p)
        size += len(p.text)
    if current:
        chunks.append(current)
    return chunks


def render_for_prompt(pages: list[Page]) -> str:
    return "\n".join(f'<pagina n="{p.number}">\n{p.text}\n</pagina>' for p in pages)
