from app.services.retrieval import retrieve


def test_retrieve_relevant_chunk():
    docs = [
        {
            "title": "Python",
            "url": "https://example.org",
            "content": "Python is a programming language used for data science and automation.",
        }
    ]
    results = retrieve("Python programming", docs)
    assert results
    assert results[0]["url"] == "https://example.org"


def test_empty_vocabulary():
    assert retrieve("the", [{"url": "a", "content": "the and of"}]) == []


def test_stable_ids_and_deduplication():
    docs = [
        dict(url="a", content="data science"),
        dict(url="b", content="data science"),
        dict(url="c", content="science experiment"),
    ]
    out = retrieve("science", docs)
    assert [d["id"] for d in out] == [1, 2]
    assert len({d["text"] for d in out}) == 2
