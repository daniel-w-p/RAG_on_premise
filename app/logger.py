import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

from app.config import settings


def connect() -> sqlite3.Connection:
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(settings.database_path)
    connection.execute("""CREATE TABLE IF NOT EXISTS rag_runs (
        run_id TEXT PRIMARY KEY, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        device_id TEXT, question TEXT NOT NULL, rewritten_query TEXT,
        answer TEXT NOT NULL, confidence TEXT NOT NULL, abstained INTEGER NOT NULL,
        latency_ms INTEGER NOT NULL, retrieved_chunks TEXT NOT NULL
    )""")
    return connection


def log_run(row: dict[str, Any]) -> None:
    with connect() as db:
        db.execute("""INSERT INTO rag_runs
            (run_id, device_id, question, rewritten_query, answer, confidence, abstained, latency_ms, retrieved_chunks)
            VALUES (:run_id, :device_id, :question, :rewritten_query, :answer, :confidence, :abstained, :latency_ms, :retrieved_chunks)""",
            {**row, "abstained": int(row["abstained"]), "retrieved_chunks": json.dumps(row["sources"], ensure_ascii=False)})


def export_runs(destination: Path, format: str) -> int:
    with connect() as db:
        db.row_factory = sqlite3.Row
        rows = [dict(row) for row in db.execute("SELECT * FROM rag_runs ORDER BY created_at")]
    destination.parent.mkdir(parents=True, exist_ok=True)
    if format == "jsonl":
        destination.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    elif format == "csv":
        with destination.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]) if rows else ["run_id"])
            writer.writeheader()
            writer.writerows(rows)
    else:
        raise ValueError("Format musi być csv albo jsonl")
    return len(rows)
