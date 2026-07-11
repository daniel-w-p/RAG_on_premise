import re
from dataclasses import dataclass
from pathlib import Path


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".html", ".htm", ".txt"}


@dataclass(frozen=True)
class PageText:
    text: str
    page: int | None = None


def clean_text(text: str) -> str:
    text = text.replace("\u00ad", "").replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def read_document(path: Path) -> list[PageText]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import fitz
        with fitz.open(path) as document:
            return [PageText(clean_text(page.get_text()), index + 1) for index, page in enumerate(document) if page.get_text().strip()]
    if suffix == ".docx":
        from docx import Document
        text = "\n".join(p.text for p in Document(path).paragraphs if p.text.strip())
        return [PageText(clean_text(text))] if text.strip() else []
    if suffix in {".html", ".htm"}:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")
        for tag in soup(["script", "style", "nav"]):
            tag.decompose()
        return [PageText(clean_text(soup.get_text("\n")))]
    if suffix == ".txt":
        return [PageText(clean_text(path.read_text(encoding="utf-8", errors="replace")))]
    raise ValueError(f"Nieobsługiwany format: {suffix}")


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if boundary > start + chunk_size // 2:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks

