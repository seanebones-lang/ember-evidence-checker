"""Fetch layer.

A *surface* is one published artifact of a tool: its llms.txt, its MCP
server card, a registry listing, its docs page, its homepage. Every fetch
returns a FetchResult; failures are data (status=None), never exceptions,
because a dead surface is itself a finding ("unproven"), not a crash.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol

USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 "
              "ember-evidence-checker/0.2")


@dataclass
class FetchResult:
    url: str
    status: int | None  # HTTP status, or None if the fetch failed outright
    text: str = ""
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.status is not None and 200 <= self.status < 300

    def json(self):
        try:
            return json.loads(self.text)
        except (ValueError, TypeError):
            return None


class Fetcher(Protocol):
    def fetch(self, url: str) -> FetchResult: ...


class HttpFetcher:
    """HTTP fetcher with an on-disk cache so repeat runs cost ~0.

    Hardened (Day 2): browser-like headers, one retry, IncompleteRead
    recovery (the live Directory homepage truncated urllib's chunked
    read while curl returned 200 — Day 1 finding), and a curl fallback
    when urllib fails outright or is refused (403/406/429) but curl is
    available. A genuine 404 is never retried via curl: it is a finding.
    """

    def __init__(self, cache_dir: str | None = None, timeout: float = 15.0,
                 use_curl_fallback: bool = True):
        self.cache_dir = cache_dir
        self.timeout = timeout
        self.use_curl_fallback = use_curl_fallback and shutil.which("curl") is not None
        if cache_dir:
            os.makedirs(cache_dir, exist_ok=True)

    def _cache_path(self, url: str) -> str:
        key = hashlib.sha256(url.encode()).hexdigest()[:24]
        return os.path.join(self.cache_dir, key + ".json")

    def _fetch_urllib(self, url: str) -> FetchResult:
        req = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/json,text/plain,*/*",
            "Accept-Language": "en-US,en;q=0.9",
        })
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = resp.status
                try:
                    body = resp.read()
                except http.client.IncompleteRead as exc:
                    # Server/proxy cut the chunked stream early; the
                    # partial body is still the page (curl proves the
                    # URL live). Use it rather than reporting a failure.
                    body = exc.partial or b""
                    if not body:
                        raise
                return FetchResult(url=url, status=status,
                                   text=body.decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            return FetchResult(url=url, status=exc.code, error=str(exc))
        except Exception as exc:  # DNS, timeout, TLS — all just "unproven"
            return FetchResult(url=url, status=None, error=str(exc))

    def _fetch_curl(self, url: str) -> FetchResult:
        marker = "\n__EMBER_STATUS__:"
        try:
            proc = subprocess.run(
                ["curl", "-sS", "-L", "--max-time", str(int(self.timeout)),
                 "-A", USER_AGENT, "-w", marker + "%{http_code}", url],
                capture_output=True, timeout=self.timeout + 10)
        except Exception as exc:
            return FetchResult(url=url, status=None, error=f"curl fallback: {exc}")
        out = proc.stdout.decode("utf-8", "replace")
        if marker not in out:
            return FetchResult(url=url, status=None,
                               error=f"curl fallback: {proc.stderr.decode('utf-8', 'replace')[:200]}")
        body, _, code = out.rpartition(marker)
        try:
            status = int(code.strip())
        except ValueError:
            status = None
        return FetchResult(url=url, status=status, text=body,
                           error=None if status and status < 400 else f"curl status {status}")

    def fetch(self, url: str) -> FetchResult:
        if self.cache_dir:
            path = self._cache_path(url)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    data = json.load(fh)
                return FetchResult(**data)
        result = self._fetch_urllib(url)
        needs_fallback = result.status is None or result.status in (403, 406, 429)
        if not needs_fallback and result.ok and url.split("?")[0].endswith(".json"):
            # A truncated chunked read can return 200 with half a JSON
            # body (the live listings.json did exactly this). Partial
            # HTML is usable evidence; partial JSON is not — refetch.
            needs_fallback = result.json() is None
        if needs_fallback and self.use_curl_fallback:
            alt = self._fetch_curl(url)
            if alt.status is not None and (result.status is None or alt.ok):
                result = alt
        if self.cache_dir and result.ok:
            with open(self._cache_path(url), "w", encoding="utf-8") as fh:
                json.dump({"url": result.url, "status": result.status,
                           "text": result.text, "error": result.error}, fh)
        return result


class FixtureFetcher:
    """Offline fetcher: maps URLs to files under a fixture root.

    A fixture directory mirrors a tool's published surfaces:
        <root>/llms.txt, <root>/server-card.json, <root>/docs.html, ...
    URL paths are matched by basename; a missing file = 404.
    """

    def __init__(self, root: str):
        self.root = root

    def fetch(self, url: str) -> FetchResult:
        from urllib.parse import urlparse
        url_path = urlparse(url).path
        name = "index.html" if url_path in ("", "/") else url_path.rstrip("/").rsplit("/", 1)[-1]
        path = os.path.join(self.root, name)
        if not os.path.isfile(path):
            return FetchResult(url=url, status=404, error="fixture missing")
        with open(path, encoding="utf-8") as fh:
            return FetchResult(url=url, status=200, text=fh.read())


@dataclass
class ToolSurfaces:
    """Everything we know how to fetch about one tool, by surface name."""

    name: str
    base_url: str
    urls: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_base(cls, name: str, base_url: str, **extra: str) -> "ToolSurfaces":
        base = base_url.rstrip("/")
        urls = {
            "homepage": base + "/",
            "llms_txt": base + "/llms.txt",
            # Both published card locations (Day 2 fix): the MCP spec's
            # server-card path and the /.well-known/mcp.json manifest the
            # Directory (and others) actually serve.
            "server_card": base + "/.well-known/mcp/server-card.json",
            "server_card_alt": base + "/.well-known/mcp.json",
            "server_json": base + "/server.json",
        }
        urls.update(extra)
        return cls(name=name, base_url=base, urls=urls)

    def fetch_all(self, fetcher: Fetcher) -> dict[str, FetchResult]:
        return {key: fetcher.fetch(url) for key, url in self.urls.items()}
