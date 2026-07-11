import time
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.logger import log_run
from app.rag_graph import run_rag
from app.schemas import AskRequest, AskResponse, RetrievedChunk

app = FastAPI(title=settings.app_name, version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "unconfigured" if not settings.raw_dir.exists() or not any(settings.raw_dir.iterdir()) else "configured"}


@app.post("/api/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    started, run_id = time.perf_counter(), str(uuid.uuid4())
    result = run_rag(request.question, request.device_id)
    latency_ms = round((time.perf_counter() - started) * 1000)
    sources = [RetrievedChunk(**item) for item in result["contexts"]]
    response = AskResponse(run_id=run_id, answer=result["answer"], latency_ms=latency_ms, confidence=result["confidence"], abstained=result["abstained"], rewritten_query=result["rewritten_query"], sources=sources)
    log_run({**response.model_dump(), "device_id": request.device_id, "question": request.question, "sources": [s.model_dump() for s in sources]})
    return response


STATIC_DIR = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")

