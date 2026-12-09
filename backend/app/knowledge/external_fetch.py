"""Live fetch of allowlisted external knowledge sources with disk cache."""

from __future__ import annotations

import hashlib
import json
import re
import time
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings


CACHE_PATH = Path(__file__).resolve().parents[2] / 'data' / 'external_fetch_cache.json'
ALLOWED_DOMAINS = {
    'support.atlassian.com',
    'learn.microsoft.com',
    'docs.github.com',
    'www.nist.gov',
    'owasp.org',
}


def _load_cache() -> dict[str, Any]:
    if not CACHE_PATH.exists():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return {}


def _save_cache(payload: dict[str, Any]) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')


def _normalize_whitespace(value: str) -> str:
    return re.sub(r'\s+', ' ', value or '').strip()


def _strip_html(html: str) -> str:
    text = re.sub(r'<script[^>]*>.*?</script>', ' ', html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', ' ', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = unescape(text)
    return _normalize_whitespace(text)


def _domain_allowed(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return host in ALLOWED_DOMAINS or host.endswith('.atlassian.com')


def _cache_get(url: str) -> dict[str, Any] | None:
    cache = _load_cache()
    entry = cache.get(url)
    if not entry:
        return None
    ttl = settings.external_fetch_cache_ttl_seconds
    if time.time() - entry.get('fetched_at', 0) > ttl:
        return None
    return entry


def _cache_put(url: str, *, title: str, excerpt: str, status: str) -> None:
    cache = _load_cache()
    cache[url] = {
        'fetched_at': time.time(),
        'title': title,
        'excerpt': excerpt,
        'status': status,
        'url': url,
    }
    _save_cache(cache)


def fetch_allowlisted_url(url: str, *, title: str = '') -> dict[str, Any] | None:
    if not settings.external_fetch_enabled:
        return None
    if not _domain_allowed(url):
        return None

    cached = _cache_get(url)
    if cached:
        return {
            'title': cached.get('title') or title,
            'excerpt': cached.get('excerpt', ''),
            'external_url': url,
            'source': 'external:live_fetch',
            'trust_level': 'external_live',
            'fetch_status': cached.get('status', 'cache_hit'),
        }

    try:
        with httpx.Client(
            timeout=settings.external_fetch_timeout_seconds,
            follow_redirects=True,
            trust_env=False,
            headers={'User-Agent': 'ServiceDeskAI-MagisterResearch/1.0'},
        ) as client:
            response = client.get(url)
            response.raise_for_status()
            excerpt = _strip_html(response.text)[: settings.external_fetch_max_chars]
            if not excerpt:
                return None
            title_match = re.search(r'<title[^>]*>(.*?)</title>', response.text, flags=re.IGNORECASE | re.DOTALL)
            resolved_title = title or (_normalize_whitespace(title_match.group(1)) if title_match else '')
            _cache_put(url, title=resolved_title, excerpt=excerpt, status='live_ok')
            return {
                'title': resolved_title or title or url,
                'excerpt': excerpt,
                'external_url': url,
                'source': 'external:live_fetch',
                'trust_level': 'external_live',
                'fetch_status': 'live_ok',
            }
    except Exception as exc:
        _cache_put(url, title=title, excerpt='', status=f'live_failed:{type(exc).__name__}')
        return None


def live_fetch_for_snippet(snippet: dict[str, Any]) -> dict[str, Any] | None:
    urls = snippet.get('fetch_urls') or []
    if snippet.get('fetch_url'):
        urls = [snippet['fetch_url'], *urls]
    for url in urls:
        fetched = fetch_allowlisted_url(url, title=snippet.get('title', ''))
        if fetched and fetched.get('excerpt'):
            fetched['id'] = snippet.get('id')
            fetched['keywords'] = snippet.get('keywords', [])
            return fetched
    return None


def live_fetch_status() -> dict[str, Any]:
    cache = _load_cache()
    return {
        'enabled': settings.external_fetch_enabled,
        'allowed_domains': sorted(ALLOWED_DOMAINS),
        'cache_entries': len(cache),
        'cache_path': str(CACHE_PATH),
        'timeout_seconds': settings.external_fetch_timeout_seconds,
    }