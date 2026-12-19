from contextlib import asynccontextmanager
from importlib.util import find_spec
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.database import get_db, init_db
from app.models import ReportMetadata, ResearchSession
from app.schemas import ResearchRequest, ResearchResponse, SourceRequest
from app.services.fetcher import fetch_page
from app.services.research import read_report, run_research, timestamp
from app.services.search import SearchUnavailable

WEB = Path(__file__).resolve().parents[1] / "frontend" / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    lifespan=lifespan,
    description="Research public sources with local Qwen or extractive answers.",
)
app.mount("/assets", StaticFiles(directory=WEB), name="assets")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB / "index.html")


@app.get("/health")
def health():
    deps = all(find_spec(name) is not None for name in ("torch", "transformers"))
    return {
        "status": "ok",
        "app": settings.app_name,
        "default_mode": settings.answer_mode,
        "qwen_dependencies": deps,
    }


@app.post("/research", response_model=ResearchResponse)
def research(payload: ResearchRequest, db: Session = Depends(get_db)):
    try:
        return run_research(
            db,
            payload.query,
            payload.max_results,
            source=payload.source,
            mode=payload.mode,
            url=str(payload.url) if payload.url else None,
        )
    except SearchUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except (ValueError, OSError, RuntimeError) as exc:
        raise HTTPException(
            422, "Could not read that source. Try an accessible public HTML page."
        ) from exc


@app.post("/sources")
def add_source(payload: SourceRequest):
    try:
        return fetch_page(str(payload.url))
    except Exception as exc:
        raise HTTPException(422, "Could not read the public HTML page.") from exc


@app.get("/sessions")
def list_sessions(
    limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)
):
    rows = (
        db.query(ResearchSession)
        .options(selectinload(ResearchSession.sources))
        .order_by(ResearchSession.id.desc())
        .limit(limit)
        .all()
    )
    return [
        dict(id=r.id, query=r.query, created_at=timestamp(r), source_count=len(r.sources))
        for r in rows
    ]


def find_session(db, session_id):
    row = db.get(ResearchSession, session_id)
    if row is None:
        raise HTTPException(404, "Session not found.")
    return row


@app.get("/sessions/{session_id}", response_model=ResearchResponse)
def get_session(session_id: int, db: Session = Depends(get_db)):
    return read_report(db, find_session(db, session_id))


@app.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    row = find_session(db, session_id)
    db.query(ReportMetadata).filter_by(session_id=session_id).delete()
    db.delete(row)
    db.commit()
    return {"deleted": session_id}
