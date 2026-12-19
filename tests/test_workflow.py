import pytest

from app.database import SessionLocal
from app.models import ReportMetadata, ResearchSession, Source
from app.services import local_llm, research
from app.services.search import SearchUnavailable

QUESTION = "How does RAG use citations?"
SAMPLE = {"query": QUESTION, "source": "sample", "mode": "extractive"}


def test_history_round_trip_and_deletion(client):
    resp = client.post("/research", json=SAMPLE)
    assert resp.status_code == 200
    report = resp.json()
    assert len(report["sources"]) >= 2
    assert report["mode"] == "extractive" and report["warning"] is None
    assert report["stats"]["pages"] == 0
    for i, item in enumerate(report["sources"], 1):
        assert item["id"] == i and f"[{i}]" in report["answer"]
        assert item["kind"] == "sample"
    route = f"/sessions/{report['session_id']}"
    assert client.get(route).json() == report
    assert client.get("/sessions").json()[0]["source_count"] == len(report["sources"])
    assert client.delete(route).status_code == 200
    assert client.get(route).status_code == 404
    with SessionLocal() as db:
        assert not db.query(Source).count()
        assert not db.query(ReportMetadata).count()


def test_legacy_session(client):
    with SessionLocal() as db:
        row = ResearchSession(query="Original query", answer="earlier text")
        row.sources.append(
            Source(title="Original source", url="https://example.org", content="old note")
        )
        db.add(row)
        db.commit()
        ident = row.id
    report = client.get(f"/sessions/{ident}").json()
    assert report["mode"] == "legacy"
    assert report["sources"][0]["excerpt"] == "old note"


@pytest.mark.parametrize(
    "fields",
    [
        {"query": "  "},
        {"max_results": 0},
        {"max_results": 11},
        {"source": "url"},
        {"mode": "remote"},
        {"url": "https://example.org"},
        {"query": "x" * 601},
    ],
)
def test_reject_invalid_inputs(client, fields):
    assert client.post("/research", json={**SAMPLE, **fields}).status_code == 422


def test_live_snippet_path(client, monkeypatch):
    hits = [
        dict(
            url="https://example.org/a",
            title="Research",
            snippet="RAG citations support claims.",
        ),
        dict(url="https://example.org/b", title="Skipped", snippet=""),
    ]
    monkeypatch.setattr(research, "search_web", lambda *a, **k: hits)

    def denied(url):
        raise PermissionError("robots")

    monkeypatch.setattr(research, "fetch_page", denied)
    report = client.post("/research", json={**SAMPLE, "source": "web"}).json()
    assert report["sources"][0]["kind"] == "snippet"
    assert report["stats"]["skipped"] == 1 and report["stats"]["snippets"] == 1
    assert report["stats"]["pages"] == 0


def test_direct_page(client, monkeypatch):
    monkeypatch.setattr(
        research,
        "fetch_page",
        lambda url: dict(
            title="Page",
            url=url,
            content="RAG uses citations for grounding.",
            kind="page",
        ),
    )
    report = client.post(
        "/research", json={**SAMPLE, "source": "url", "url": "https://example.org/"}
    ).json()
    assert report["sources"][0]["kind"] == "page" and report["stats"]["pages"] == 1
    assert report["input_url"] == "https://example.org/"


def test_down_provider(client, monkeypatch):
    def offline(*a, **k):
        raise SearchUnavailable("No web results.")

    monkeypatch.setattr(research, "search_web", offline)
    assert client.post("/research", json={**SAMPLE, "source": "web"}).status_code == 503
    assert client.get("/sessions").json() == []


def test_no_matches_skip_generation(client, monkeypatch):
    monkeypatch.setattr(local_llm, "generate", lambda _: pytest.fail("LLM must not run"))
    data = client.post(
        "/research", json={**SAMPLE, "mode": "qwen", "query": "zzxxqqrr"}
    ).json()
    assert data["mode"] == "no_evidence" and data["sources"] == []


def test_frontend_files(client):
    assert "TraceNote" in client.get("/").text
    for asset in ("main.js", "style.css"):
        assert client.get("/assets/" + asset).status_code == 200
