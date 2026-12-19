"""Provider boundary. Search errors stay visible to the user."""

from urllib.parse import urldefrag, urlsplit

from ddgs import DDGS

from app.config import settings


class SearchUnavailable(RuntimeError):
    pass


def search_web(query: str, max_results: int = 5) -> list[dict]:
    try:
        hits = DDGS(timeout=settings.request_timeout).text(
            query, max_results=max_results, safesearch="strict", backend="auto"
        )
    except Exception as exc:
        raise SearchUnavailable(
            "Web search is unavailable. Retry later, use a public URL or choose Sample notes."
        ) from exc
    seen, results = set(), []
    for hit in hits:
        try:
            url = urldefrag(hit.get("href") or hit.get("url") or "").url
            parsed = urlsplit(url)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or url in seen
                or len(url) > 2000
            ):
                continue
        except ValueError:
            continue
        results.append(
            {
                "title": (hit.get("title") or url)[:500],
                "url": url,
                "snippet": (hit.get("body") or "")[:1000],
            }
        )
        seen.add(url)
        if len(results) >= max_results:
            break
    if not results:
        raise SearchUnavailable(
            "No web results. Rephrase the query or choose Sample notes."
        )
    return results
