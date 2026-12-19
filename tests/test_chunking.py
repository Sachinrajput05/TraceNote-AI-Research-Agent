from app.services.chunking import chunk_text


def test_chunk_text_empty():
    assert chunk_text("") == []


def test_chunk_text_splits_long_text():
    text = " ".join(f"w{i}" for i in range(2200))
    chunks = chunk_text(text, chunk_size=500, overlap=50)
    assert len(chunks) > 1
    assert chunks[0].startswith("w0")


def test_overlap_and_boundaries():
    assert chunk_text("a b c d e", 3, 1) == ["a b c", "c d e"]
    import pytest

    with pytest.raises(ValueError):
        chunk_text("a b", 2, 2)
