"""Безопасная загрузка публичных правовых документов РФ по allowlist доменов
(для ответов на вопросы вне локальной базы знаний).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from html import unescape
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

try:
    from lxml import html as lxml_html
except Exception:  # pragma: no cover - optional dependency fallback
    lxml_html = None


RF_LAW_ALLOWLIST: dict[str, dict[str, Any]] = {
    'publication.pravo.gov.ru': {
        'path_prefixes': (),
        'tag': 'publication.pravo.gov.ru',
    },
    'pravo.gov.ru': {
        'path_prefixes': (),
        'tag': 'pravo.gov.ru',
    },
    'www.pravo.gov.ru': {
        'path_prefixes': (),
        'tag': 'pravo.gov.ru',
    },
    'kremlin.ru': {
        'path_prefixes': ('/acts/',),
        'tag': 'kremlin.ru',
    },
    'www.kremlin.ru': {
        'path_prefixes': ('/acts/',),
        'tag': 'kremlin.ru',
    },
    'government.ru': {
        'path_prefixes': ('/docs/',),
        'tag': 'government.ru',
    },
    'www.government.ru': {
        'path_prefixes': ('/docs/',),
        'tag': 'government.ru',
    },
}

TITLE_XPATHS = (
    "//h1[normalize-space()]",
    "//*[@itemprop='headline'][normalize-space()]",
    "//*[contains(@class, 'document-title')][normalize-space()]",
    "//*[contains(@class, 'page-title')][normalize-space()]",
    "//title[normalize-space()]",
)
BODY_XPATHS = (
    "//*[@itemprop='articleBody']",
    "//article",
    "//main",
    "//*[contains(@class, 'document-text')]",
    "//*[contains(@class, 'document-body')]",
    "//*[contains(@class, 'content')]",
)
SUMMARY_XPATHS = (
    "//*[@itemprop='description']",
    "//meta[@name='description']/@content",
    "//*[contains(@class, 'lead')]",
    "//p",
)
DATE_PATTERNS = (
    re.compile(r'\b(\d{4}-\d{2}-\d{2})\b'),
    re.compile(r'\b(\d{2}\.\d{2}\.\d{4})\b'),
)
DOC_ID_PATTERNS = (
    re.compile(r'\b(\d{1,4}-ФЗ)\b', flags=re.IGNORECASE),
    re.compile(r'\b(ТК РФ|ГК РФ|НК РФ|КоАП РФ|УК РФ|УПК РФ|АПК РФ|ГПК РФ)\b', flags=re.IGNORECASE),
    re.compile(r'№\s*([0-9A-Za-zА-Яа-я./-]+)'),
)
DISCOVERY_XPATHS = (
    "//a[@href]",
    "//*[@itemprop='articleBody']//a[@href]",
    "//main//a[@href]",
)


@dataclass(slots=True)
class LegalResourceDocument:
    requested_url: str
    canonical_url: str
    host: str
    title: str
    summary: str
    body: str
    published_at: str | None
    external_doc_id: str | None
    tags: list[str]
    metadata: dict[str, Any]


def _normalize_whitespace(value: str) -> str:
    return re.sub(r'\s+', ' ', value or '').strip()


def _strip_html(value: str) -> str:
    return _normalize_whitespace(unescape(re.sub(r'<[^>]+>', ' ', value or '')))


def _pick_first(values: list[str]) -> str:
    for value in values:
        normalized = _normalize_whitespace(value)
        if normalized:
            return normalized
    return ''


def _parse_host(url: str) -> tuple[str, str]:
    parsed = urlparse(url)
    host = (parsed.netloc or '').split('@')[-1].split(':')[0].lower()
    return host, parsed.path or '/'


def is_allowed_public_law_url(url: str, *, allowlist: dict[str, dict[str, Any]] | None = None) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {'http', 'https'}:
        return False

    source_rules = allowlist or RF_LAW_ALLOWLIST
    host, path = _parse_host(url)
    rule = source_rules.get(host)
    if not rule:
        return False

    prefixes = tuple(rule.get('path_prefixes') or ())
    return not prefixes or any(path.startswith(prefix) for prefix in prefixes)


def _extract_date(text: str) -> str | None:
    for pattern in DATE_PATTERNS:
        match = pattern.search(text or '')
        if match:
            return match.group(1)
    return None


def _extract_doc_id(text: str) -> str | None:
    for pattern in DOC_ID_PATTERNS:
        match = pattern.search(text or '')
        if match:
            return _normalize_whitespace(match.group(1).upper())
    return None


def _extract_links(base_url: str, html_text: str, *, limit: int) -> list[str]:
    if limit <= 0:
        return []

    if lxml_html is None:
        links = re.findall(r'href=["\']([^"\']+)["\']', html_text, flags=re.IGNORECASE)
        candidates = [urljoin(base_url, href) for href in links]
    else:
        tree = lxml_html.fromstring(html_text)
        candidates = []
        for xpath in DISCOVERY_XPATHS:
            for href in tree.xpath(xpath):
                raw_href = href.get('href')
                if raw_href:
                    candidates.append(urljoin(base_url, raw_href))

    unique: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        normalized = candidate.split('#', 1)[0]
        if normalized in seen or not is_allowed_public_law_url(normalized):
            continue
        seen.add(normalized)
        unique.append(normalized)
        if len(unique) >= limit:
            break
    return unique


def _extract_from_lxml(url: str, html_text: str) -> LegalResourceDocument:
    tree = lxml_html.fromstring(html_text)
    for node in tree.xpath('//script|//style|//noscript|//svg'):
        parent = node.getparent()
        if parent is not None:
            parent.remove(node)

    title = ''
    for xpath in TITLE_XPATHS:
        matches = tree.xpath(xpath)
        if not matches:
            continue
        if isinstance(matches[0], str):
            title = _pick_first(matches)
        else:
            title = _pick_first([node.text_content() for node in matches])
        if title:
            break

    body_blocks: list[str] = []
    for xpath in BODY_XPATHS:
        matches = tree.xpath(xpath)
        if not matches:
            continue
        candidate_blocks = [
            _normalize_whitespace(node.text_content())
            for node in matches
            if hasattr(node, 'text_content')
        ]
        best_block = max(candidate_blocks, key=len, default='')
        if len(best_block) > len(' '.join(body_blocks)):
            body_blocks = [best_block]

    body = _normalize_whitespace(' '.join(body_blocks))
    if not body:
        body = _normalize_whitespace(tree.text_content())

    summary = ''
    for xpath in SUMMARY_XPATHS:
        matches = tree.xpath(xpath)
        if not matches:
            continue
        if isinstance(matches[0], str):
            summary = _pick_first(list(matches))
        else:
            summary = _pick_first([node.text_content() for node in matches])
        if summary:
            break
    if not summary:
        summary = body[:280]

    canonical = url
    canon_matches = tree.xpath("//link[@rel='canonical']/@href")
    if canon_matches:
        canonical = urljoin(url, canon_matches[0])

    host, _ = _parse_host(canonical)
    title = title or host
    published_at = _extract_date(
        ' '.join(
            _normalize_whitespace(node.text_content())
            for node in tree.xpath('//time|//*[contains(@class, "date")]')
            if hasattr(node, 'text_content')
        )
    ) or _extract_date(summary) or _extract_date(body[:400])
    external_doc_id = _extract_doc_id(f'{title} {summary} {body[:600]}')

    rule = RF_LAW_ALLOWLIST.get(host, {})
    tags = ['rf-law', rule.get('tag') or host]
    if external_doc_id:
        tags.append(external_doc_id)

    return LegalResourceDocument(
        requested_url=url,
        canonical_url=canonical,
        host=host,
        title=title,
        summary=summary,
        body=body,
        published_at=published_at,
        external_doc_id=external_doc_id,
        tags=tags,
        metadata={
            'host': host,
            'discovered_from': url,
        },
    )


def _extract_fallback(url: str, html_text: str) -> LegalResourceDocument:
    body = _strip_html(html_text)
    host, _ = _parse_host(url)
    title_match = re.search(r'<title[^>]*>(.*?)</title>', html_text, flags=re.IGNORECASE | re.DOTALL)
    title = _strip_html(title_match.group(1)) if title_match else host
    summary = body[:280]
    external_doc_id = _extract_doc_id(f'{title} {summary} {body[:600]}')
    tags = ['rf-law', RF_LAW_ALLOWLIST.get(host, {}).get('tag') or host]
    if external_doc_id:
        tags.append(external_doc_id)
    return LegalResourceDocument(
        requested_url=url,
        canonical_url=url,
        host=host,
        title=title,
        summary=summary,
        body=body,
        published_at=_extract_date(body[:400]),
        external_doc_id=external_doc_id,
        tags=tags,
        metadata={'host': host, 'discovered_from': url},
    )


def fetch_public_law_document(
    url: str,
    *,
    timeout: float = 20.0,
    extra_headers: dict[str, str] | None = None,
) -> LegalResourceDocument:
    if not is_allowed_public_law_url(url):
        raise ValueError('URL is not allowed by RF law allowlist')

    headers = {
        'User-Agent': 'ServiceDeskAI/0.7 knowledge-ingest',
        'Accept': 'text/html,application/xhtml+xml',
    }
    if extra_headers:
        headers.update(extra_headers)

    with httpx.Client(timeout=timeout, follow_redirects=True, trust_env=False) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()
        html_text = response.text

    document = _extract_from_lxml(response.url.__str__(), html_text) if lxml_html is not None else _extract_fallback(response.url.__str__(), html_text)
    if not document.body:
        raise ValueError('Allowed legal resource page does not contain extractable text')
    return document


def discover_public_law_links(url: str, *, limit: int = 8, timeout: float = 20.0) -> list[str]:
    if not is_allowed_public_law_url(url):
        raise ValueError('URL is not allowed by RF law allowlist')

    with httpx.Client(timeout=timeout, follow_redirects=True, trust_env=False) as client:
        response = client.get(
            url,
            headers={
                'User-Agent': 'ServiceDeskAI/0.7 knowledge-discovery',
                'Accept': 'text/html,application/xhtml+xml',
            },
        )
        response.raise_for_status()
        return _extract_links(str(response.url), response.text, limit=limit)
