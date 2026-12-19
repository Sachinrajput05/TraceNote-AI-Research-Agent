import json
from datetime import UTC
from time import perf_counter

from sqlalchemy.orm import Session

from app.config import settings
from app.models import ReportMetadata, ResearchSession, Source
from app.services.answer import answer_with_status
from app.services.fetcher import fetch_page
from app.services.retrieval import retrieve
from app.services.samples import sample_documents
from app.services.search import search_web


def timestamp(row):
    value = row.created_at
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def read_report(db: Session, row: ResearchSession):
    meta = db.get(ReportMetadata, row.id)
    data = (
        json.loads(meta.payload)
        if meta
        else {
            "mode": "legacy",
            "source": "legacy",
            "stats": {},
            "warning": "Original session. Citation order was not recorded.",
            "sources": [
                dict(
                    id=i,
                    title=s.title,
                    url=s.url,
                    excerpt=s.content[:500],
                    kind="legacy",
                    score=None,
                )
                for i, s in enumerate(row.sources, 1)
            ],
        }
    )
    return dict(
        data,
        session_id=row.id,
        query=row.query,
        answer=row.answer,
        created_at=timestamp(row),
    )


def run_research(
    db: Session, query: str, max_results: int = 5, *, source="web", mode=None, url=None
) -> dict:
    start = perf_counter()
    skipped = 0
    if source == "sample":
        documents = sample_documents()
    elif source == "url":
        documents = [fetch_page(url)]
    else:
        documents = []
        for hit in search_web(query, max_results=max_results):
            try:
                documents.append(fetch_page(hit["url"]))
            except Exception:
                # An unreadable page must never be described as a successful scrape.
                if hit.get("snippet"):
                    documents.append(
                        dict(
                            title=hit["title"],
                            url=hit["url"],
                            content=hit["snippet"],
                            kind="snippet",
                        )
                    )
                else:
                    skipped += 1
    evidence = retrieve(query, documents, top_k=min(5, max_results))
    retrieved_at = perf_counter()
    outcome = answer_with_status(query, evidence, mode or settings.answer_mode)
    finished = perf_counter()
    answer = outcome.pop("answer")
    payload = dict(
        **outcome,
        source=source,
        input_url=url,
        sources=[
            dict(
                id=d["id"],
                title=d["title"],
                url=d["url"],
                excerpt=d["text"],
                kind=d["kind"],
                score=d["score"],
            )
            for d in evidence
        ],
        stats=dict(
            documents=len(documents),
            skipped=skipped,
            pages=sum(d["kind"] == "page" for d in documents),
            snippets=sum(d["kind"] == "snippet" for d in documents),
            retrieval_ms=round(1000 * (retrieved_at - start)),
            generation_ms=round(1000 * (finished - retrieved_at)),
        ),
    )
    row = ResearchSession(query=query, answer=answer)
    db.add(row)
    db.flush()
    for d in evidence:
        db.add(Source(session_id=row.id, title=d["title"], url=d["url"], content=d["text"]))
    db.add(
        ReportMetadata(session_id=row.id, payload=json.dumps(payload, ensure_ascii=False))
    )
    db.commit()
    return read_report(db, row)
