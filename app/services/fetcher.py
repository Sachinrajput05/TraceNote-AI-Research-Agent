"""Conservative public-page fetching for a single-user local service."""

import ipaddress
import socket
import time
from threading import Lock
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
import trafilatura
from bs4 import BeautifulSoup

from app.config import settings

_spacing = Lock()
_last_call = 0.0
_PAGE_LIMIT = 2_000_000


def validate_url(url: str) -> None:
    parsed = urlsplit(url)
    if (
        parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 80, 443)
        or "\\" in url
        or len(url) > 2000
    ):
        raise ValueError("Only standard public HTTP(S) addresses are accepted.")
    try:
        infos = socket.getaddrinfo(
            parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM
        )
    except socket.gaierror as exc:
        raise ValueError("Cannot resolve page host.") from exc
    addresses = [ipaddress.ip_address(x[4][0]) for x in infos]
    if not addresses or any(not ip.is_global or ip.is_multicast for ip in addresses):
        raise ValueError("Only public addresses are accepted.")


def _get(url: str, limit: int):
    global _last_call
    with _spacing:
        delay = settings.request_delay_seconds - (time.monotonic() - _last_call)
        if delay > 0:
            time.sleep(delay)
        _last_call = time.monotonic()
    with requests.get(
        url,
        headers={"User-Agent": settings.user_agent},
        timeout=settings.request_timeout,
        allow_redirects=False,
        stream=True,
    ) as r:
        if r.is_redirect or r.status_code in (404, 410):
            return r.status_code, r.headers, b""
        r.raise_for_status()
        data = bytearray()
        for piece in r.iter_content(chunk_size=16384):
            data.extend(piece)
            if len(data) > limit:
                raise ValueError("Response too large.")
        return r.status_code, r.headers, bytes(data)


def _robots_allowed(url: str) -> bool:
    robot_url = urljoin(url, "/robots.txt")
    code, _, body = _get(robot_url, 512_000)
    if code in (404, 410):
        return True
    if code != 200:
        return False
    parser = RobotFileParser()
    parser.set_url(robot_url)
    parser.parse(body.decode("utf-8", "replace").splitlines())
    return parser.can_fetch(settings.user_agent, url)


def _render(url: str) -> str:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            page = browser.new_page(user_agent=settings.user_agent, service_workers="block")

            def guard(route):
                try:
                    request = route.request
                    validate_url(request.url)
                    if request.resource_type not in (
                        "document",
                        "script",
                        "xhr",
                        "fetch",
                    ):
                        return route.abort()
                    if urlsplit(request.url).netloc != urlsplit(url).netloc:
                        return route.abort()
                    if request.method != "GET" or request.redirected_from:
                        return route.abort()
                    return route.continue_()
                except (ValueError, OSError):
                    return route.abort()

            page.route("**/*", guard)
            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=settings.request_timeout * 1000,
            )
            if not response or not response.ok or page.url != url:
                raise ValueError("Could not render this page.")
            return page.content()[:_PAGE_LIMIT]
        finally:
            browser.close()


def parse_html(html: str | bytes, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside"]):
        tag.decompose()
    text = trafilatura.extract(str(soup), include_comments=False, include_tables=True)
    text = text or (soup.find("main") or soup.find("article") or soup).get_text(
        " ", strip=True
    )
    if not text.strip():
        raise ValueError("Page has no readable text.")
    return {"title": title[:500], "url": url, "content": text[:100000], "kind": "page"}


def fetch_page(url: str) -> dict:
    for _ in range(4):
        validate_url(url)
        if not _robots_allowed(url):
            raise PermissionError(
                "Automated fetching is disallowed or could not be confirmed."
            )
        if settings.use_playwright:
            return parse_html(_render(url), url)
        code, headers, html = _get(url, _PAGE_LIMIT)
        if code in (301, 302, 303, 307, 308) and headers.get("Location"):
            url = urljoin(url, headers["Location"])
            continue
        if code != 200 or "html" not in headers.get("Content-Type", "").lower():
            raise ValueError("Expected a readable HTML page.")
        return parse_html(html, url)
    raise ValueError("Too many redirects.")
