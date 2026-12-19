def chunk_text(text: str, chunk_size: int = 125, overlap: int = 22) -> list[str]:
    """Make overlapping word windows, without repeating the final tail."""
    if not 0 <= overlap < chunk_size:
        raise ValueError("Require 0 <= overlap < chunk_size")
    words = (text or "").split()
    chunks = []
    for start in range(0, len(words), chunk_size - overlap):
        chunks.append(" ".join(words[start : start + chunk_size]))
        if start + chunk_size >= len(words):
            break
    return chunks
