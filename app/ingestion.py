import argparse
import hashlib
from pathlib import Path

from app.config import settings
from app.documents import SUPPORTED_EXTENSIONS, read_document, split_text
from app.vector_store import upsert


def build_points(path: Path) -> list[dict]:
    points = []
    chunk_index = 0
    for page in read_document(path):
        for chunk in split_text(page.text, settings.chunk_size, settings.chunk_overlap):
            stable_key = f"{path.resolve()}:{page.page}:{chunk_index}:{chunk}".encode()
            points.append({
                "id": hashlib.sha256(stable_key).hexdigest(),
                "payload": {
                    "text": chunk, "source": str(path), "title": path.stem,
                    "doc_type": path.suffix.lower().lstrip("."), "page": page.page,
                    "chunk_index": chunk_index,
                },
            })
            chunk_index += 1
    return points


def ingest_directory(raw_dir: Path) -> tuple[int, int]:
    files = sorted(p for p in raw_dir.rglob("*") if p.suffix.lower() in SUPPORTED_EXTENSIONS)
    points = [point for path in files for point in build_points(path)]
    upsert(points)
    return len(files), len(points)


def main() -> None:
    parser = argparse.ArgumentParser(description="Indeksowanie dokumentów gminnych")
    parser.add_argument("--raw-dir", type=Path, default=settings.raw_dir)
    args = parser.parse_args()
    args.raw_dir.mkdir(parents=True, exist_ok=True)
    files, chunks = ingest_directory(args.raw_dir)
    print(f"Zaindeksowano: pliki={files}, fragmenty={chunks}")
    if files == 0:
        print(f"Brak dokumentów. Dodaj PDF/DOCX/HTML/TXT do {args.raw_dir}")


if __name__ == "__main__":
    main()

