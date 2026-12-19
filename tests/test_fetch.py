import socket

import pytest

from app.services import fetcher, search


@pytest.mark.parametrize(
    "url", ["file:///tmp/test", "http://user@example.net", "http://example.net:22"]
)
def test_bad_url(url):
    with pytest.raises(ValueError):
        fetcher.validate_url(url)


@pytest.mark.parametrize("ip", ["127.0.0.1", "::1", "10.5.4.3", "169.254.169.254"])
def test_nonpublic_dns(monkeypatch, ip):
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **k: [(None, None, None, None, (ip, 443))]
    )
    with pytest.raises(ValueError):
        fetcher.validate_url("https://example.net")


def test_redirect_and_robots_checked(monkeypatch):
    visited = []
    monkeypatch.setattr(fetcher, "validate_url", visited.append)

    def fake(url, limit):
        if url == "https://a.test/robots.txt":
            return 404, {}, b""
        if url == "https://a.test/topic":
            return 302, {"Location": "https://b.test/topic"}, b""
        assert url == "https://b.test/robots.txt"
        return 200, {}, b"User-agent: *\nDisallow: /topic"

    monkeypatch.setattr(fetcher, "_get", fake)
    with pytest.raises(PermissionError):
        fetcher.fetch_page("https://a.test/topic")
    assert visited == ["https://a.test/topic", "https://b.test/topic"]


def test_html_extraction():
    page = fetcher.parse_html(
        "<title>Notes</title><main><p>SQLite transactions group updates.</p><script>hidden code</script></main>",
        "https://example.net",
    )
    assert page["title"] == "Notes" and "SQLite" in page["content"]
    assert "hidden code" not in page["content"]


def test_provider_normalization(monkeypatch):
    class Provider:
        def __init__(self, **kwargs):
            pass

        def text(self, *args, **kwargs):
            return [
                {"href": "https://example.org/#section", "body": "Short text"},
                {"href": "https://example.org/"},
                {"href": "javascript:alert(1)"},
                {"href": "file:///test"},
            ]

    monkeypatch.setattr(search, "DDGS", Provider)
    assert search.search_web("query") == [
        dict(
            title="https://example.org/",
            url="https://example.org/",
            snippet="Short text",
        )
    ]
