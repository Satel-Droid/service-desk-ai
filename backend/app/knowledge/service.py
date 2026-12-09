"""База знаний и RAG-контур (grounded retrieval).

* реестр источников/категорий/документов в SQLite, разбиение на чанки
  (``RAG_CHUNK_SIZE``/``RAG_CHUNK_OVERLAP``), связи между документами;
* поиск: SQLite FTS5 → переранжирование по косинусной близости эмбеддингов
  (если эмбеддинги недоступны — режим FTS-only);
* ``ticket_knowledge_pack`` собирает контекст и цитаты для AI-анализа заявки;
* загрузка документов по URL (allowlist публичных правовых ресурсов) и из файлов;
* засев демо-корпуса из ``knowledge/seed/*.md``.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

from app.agents.llm_client import answer_with_citations, embed_texts
from app.attachment_extractor import extract_attachment_text
from app.config import settings
from app.db import get_connection, utc_now_iso
from app.knowledge.rf_legal import (
    discover_public_law_links,
    fetch_public_law_document,
    is_allowed_public_law_url,
)


SEED_DIR = Path(__file__).resolve().parent / 'seed'
EXTERNAL_SNIPPETS_PATH = Path(__file__).resolve().parent / 'external_snippets.json'
STOPWORDS = {
    'а', 'без', 'более', 'бы', 'в', 'во', 'для', 'до', 'если', 'же', 'за', 'и', 'из',
    'или', 'к', 'как', 'когда', 'ли', 'на', 'над', 'не', 'но', 'о', 'об', 'от', 'по',
    'под', 'при', 'с', 'со', 'так', 'то', 'у', 'что', 'это', 'этот', 'эта', 'the',
    'and', 'for', 'with', 'from', 'into', 'can', 'are', 'not', 'где', 'ещё', 'также',
    'нужно', 'можно',
}
CATEGORY_HINTS = {
    'Сетевая инфраструктура': ['vpn', 'internet', 'wifi', 'wi-fi', 'сеть', 'шлюз'],
    'Управление доступом': ['access', 'login', 'password', 'mfa', 'доступ', 'пароль'],
    'Периферийное оборудование': ['printer', 'label', 'hardware', 'принтер', 'этикет'],
    'Рабочее место пользователя': ['workstation', 'bios', 'bsod', 'ноутбук', 'рабочее'],
    'Корпоративные коммуникации': ['email', 'outlook', 'crm', '1c', 'почта'],
    'Инцидент ИБ': ['phishing', 'security', 'malware', 'подозрительное письмо', 'фишинг'],
}
DEFAULT_CATEGORIES = [
    {
        'slug': 'general-ops',
        'title': 'Общие операционные знания',
        'description': 'Общие регламенты и playbook без узкой доменной привязки.',
        'visibility': 'internal',
        'keywords': ['service', 'desk', 'incident', 'support', 'заявка', 'инцидент'],
    },
    {
        'slug': 'network-infrastructure',
        'title': 'Сетевая инфраструктура',
        'description': 'VPN, Wi-Fi, интернет-шлюзы и сетевые инциденты.',
        'visibility': 'internal',
        'keywords': ['vpn', 'wifi', 'internet', 'gateway', 'сеть', 'шлюз'],
    },
    {
        'slug': 'identity-access',
        'title': 'Управление доступом',
        'description': 'Учётные записи, MFA, права доступа, онбординг.',
        'visibility': 'internal',
        'keywords': ['access', 'login', 'password', 'mfa', 'доступ', 'пароль'],
    },
    {
        'slug': 'workplace-support',
        'title': 'Рабочее место пользователя',
        'description': 'Периферия, рабочие станции и офисное оборудование.',
        'visibility': 'internal',
        'keywords': ['printer', 'hardware', 'workstation', 'bsod', 'принтер', 'ноутбук'],
    },
    {
        'slug': 'business-applications',
        'title': 'Бизнес-приложения',
        'description': 'CRM, 1С и прикладные корпоративные системы.',
        'visibility': 'internal',
        'keywords': ['crm', '1c', 'erp', 'outlook', 'почта', 'приложение'],
    },
    {
        'slug': 'security-incidents',
        'title': 'Инциденты ИБ',
        'description': 'Фишинг, подозрительные письма, malware и эскалации SOC.',
        'visibility': 'internal',
        'keywords': ['security', 'phishing', 'malware', 'soc', 'фишинг', 'иб'],
    },
    {
        'slug': 'rf-legal',
        'title': 'Открытые правовые акты РФ',
        'description': 'Официальные открытые нормативные и правовые документы РФ.',
        'visibility': 'public',
        'keywords': ['закон', 'фз', 'кодекс', 'право', 'акт', 'rf-law'],
    },
]
DEFAULT_SOURCES = [
    {
        'slug': 'seed-playbooks',
        'title': 'Seed Playbooks',
        'source_kind': 'seed',
        'base_url': None,
        'domain': None,
        'trust_level': 'internal',
        'allowed_path_prefixes': [],
        'metadata': {},
        'is_enabled': 1,
        'is_public': 0,
    },
    {
        'slug': 'manual-upload',
        'title': 'Manual Uploads',
        'source_kind': 'upload',
        'base_url': None,
        'domain': None,
        'trust_level': 'internal',
        'allowed_path_prefixes': [],
        'metadata': {},
        'is_enabled': 1,
        'is_public': 0,
    },
    {
        'slug': 'external-url',
        'title': 'External URLs',
        'source_kind': 'url',
        'base_url': None,
        'domain': None,
        'trust_level': 'reference',
        'allowed_path_prefixes': [],
        'metadata': {},
        'is_enabled': 1,
        'is_public': 0,
    },
    {
        'slug': 'rf-law-open',
        'title': 'Открытые правовые ресурсы РФ',
        'source_kind': 'rf_law_registry',
        'base_url': 'https://publication.pravo.gov.ru/',
        'domain': 'publication.pravo.gov.ru',
        'trust_level': 'official',
        'allowed_path_prefixes': [],
        'metadata': {
            'seed_urls': ['https://publication.pravo.gov.ru/'],
            'discover_links': True,
        },
        'is_enabled': 1,
        'is_public': 1,
    },
]
SEED_SYNC_SOURCE_SLUG = 'seed-playbooks'
UPLOAD_SOURCE_SLUG = 'manual-upload'
RF_LAW_SOURCE_SLUG = 'rf-law-open'
LEGAL_REFERENCE_PATTERNS = (
    re.compile(r'\b(\d{1,4}-ФЗ)\b', flags=re.IGNORECASE),
    re.compile(r'\b(ТК РФ|ГК РФ|НК РФ|КоАП РФ|УК РФ|УПК РФ|АПК РФ|ГПК РФ)\b', flags=re.IGNORECASE),
)
_REGISTRY_SYNCED = False
_SEED_SYNCED = False


@dataclass(slots=True)
class SeedDocument:
    slug: str
    title: str
    summary: str
    source_type: str
    tags: list[str]
    body: str


@dataclass(slots=True)
class KnowledgeDocumentInput:
    slug: str
    title: str
    summary: str
    source_type: str
    tags: list[str]
    body: str
    source_slug: str
    category_slug: str | None = None
    visibility: str = 'internal'
    external_url: str | None = None
    external_doc_id: str | None = None
    language: str = 'ru'
    published_at: str | None = None
    metadata: dict[str, Any] | None = None


def _normalize_whitespace(value: str) -> str:
    return re.sub(r'\s+', ' ', value or '').strip()


def _tokenize(value: str) -> list[str]:
    words = re.findall(r'[\w-]+', (value or '').lower(), flags=re.UNICODE)
    seen: set[str] = set()
    tokens: list[str] = []
    for word in words:
        if len(word) < 3 or word in STOPWORDS or word.isdigit():
            continue
        if word not in seen:
            seen.add(word)
            tokens.append(word)
    return tokens


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _json_loads(value: Any, default: Any) -> Any:
    if value in (None, ''):
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default


def _slugify(value: str, *, prefix: str = 'doc') -> str:
    cleaned = re.sub(r'[^\w-]+', '-', (value or '').strip().lower(), flags=re.UNICODE).strip('-_')
    return cleaned[:96] if cleaned else prefix


def _cosine_similarity(left: list[float] | None, right: list[float] | None) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = sum(a * a for a in left) ** 0.5
    right_norm = sum(b * b for b in right) ** 0.5
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def _estimate_token_count(text: str) -> int:
    return len(re.findall(r'\S+', text or '', flags=re.UNICODE))


def _top_keywords(*parts: str, limit: int = 12, extra: Iterable[str] | None = None) -> list[str]:
    counter: Counter[str] = Counter()
    for part in parts:
        counter.update(_tokenize(part))
    for item in extra or ():
        token = _normalize_whitespace(str(item).lower())
        if token and token not in STOPWORDS:
            counter[token] += 2
    return [token for token, _ in counter.most_common(limit)]


def _extract_legal_references(text: str) -> list[str]:
    values: list[str] = []
    seen: set[str] = set()
    for pattern in LEGAL_REFERENCE_PATTERNS:
        for match in pattern.findall(text or ''):
            item = _normalize_whitespace(str(match).upper())
            if item and item not in seen:
                seen.add(item)
                values.append(item)
    return values


def _infer_category(*, title: str, summary: str, body: str, tags: list[str], source_slug: str) -> str:
    if source_slug == RF_LAW_SOURCE_SLUG or any(str(tag).lower() == 'rf-law' for tag in tags):
        return 'rf-legal'

    haystack = ' '.join([title, summary, body, ' '.join(tags)]).lower()
    best_slug = 'general-ops'
    best_score = 0
    for category in DEFAULT_CATEGORIES:
        if category['slug'] == 'rf-legal':
            continue
        score = sum(1 for keyword in category['keywords'] if keyword.lower() in haystack)
        if score > best_score:
            best_score = score
            best_slug = category['slug']
    return best_slug


def _visibility_scope(visibility: str | None) -> list[str]:
    if visibility == 'public':
        return ['public']
    return ['public', 'internal']


def _document_checksum(document: KnowledgeDocumentInput, *, keywords: list[str]) -> str:
    payload = {
        'title': document.title,
        'summary': document.summary,
        'tags': sorted(set(document.tags)),
        'keywords': keywords,
        'body': document.body,
        'external_url': document.external_url,
        'external_doc_id': document.external_doc_id,
        'published_at': document.published_at,
        'visibility': document.visibility,
    }
    return hashlib.sha256(_json_dumps(payload).encode('utf-8')).hexdigest()


def _parse_seed_document(path: Path) -> SeedDocument:
    raw = path.read_text(encoding='utf-8')
    match = re.match(r'^---\n(.*?)\n---\n(.*)$', raw, flags=re.DOTALL)
    if not match:
        raise ValueError(f'Missing YAML front matter in {path}')
    metadata = _parse_frontmatter(match.group(1), path)
    return SeedDocument(
        slug=metadata['slug'],
        title=metadata['title'],
        summary=metadata['summary'],
        source_type=metadata.get('source_type', 'playbook'),
        tags=[str(item).strip() for item in metadata.get('tags', []) if str(item).strip()],
        body=match.group(2).strip(),
    )


def _parse_frontmatter(raw: str, path: Path) -> dict[str, Any]:
    try:
        metadata = yaml.safe_load(raw) or {}
        if isinstance(metadata, dict):
            return metadata
    except yaml.YAMLError:
        pass

    parsed: dict[str, Any] = {}
    current_key: str | None = None
    list_keys = {'tags'}
    for line in raw.splitlines():
        if not line.strip():
            continue
        if line.startswith('  - ') and current_key in list_keys:
            parsed.setdefault(current_key, []).append(line[4:].strip())
            continue
        if ':' not in line:
            current_key = None
            continue
        key, value = line.split(':', 1)
        current_key = key.strip()
        value = value.strip()
        if current_key in list_keys and not value:
            parsed[current_key] = []
            continue
        parsed[current_key] = value.strip("'\"")

    required = {'slug', 'title', 'summary'}
    missing = required.difference(parsed)
    if missing:
        raise ValueError(f'Invalid front matter in {path}: missing {", ".join(sorted(missing))}')
    return parsed


def _chunk_text(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r'\n\s*\n', text.strip()) if part.strip()]
    if not paragraphs:
        return []

    chunks: list[str] = []
    current = ''
    for paragraph in paragraphs:
        candidate = paragraph if not current else f'{current}\n\n{paragraph}'
        if len(candidate) <= chunk_size:
            current = candidate
            continue
        if current:
            chunks.append(current.strip())
        if len(paragraph) <= chunk_size:
            current = paragraph
            continue

        start = 0
        while start < len(paragraph):
            end = min(start + chunk_size, len(paragraph))
            piece = paragraph[start:end].strip()
            if piece:
                chunks.append(piece)
            if end >= len(paragraph):
                current = ''
                break
            start = max(end - overlap, start + 1)
        else:
            current = ''

    if current:
        chunks.append(current.strip())
    return chunks


def _load_seed_documents() -> list[SeedDocument]:
    return [_parse_seed_document(path) for path in sorted(SEED_DIR.glob('*.md'))]


def _document_count() -> int:
    conn = get_connection()
    try:
        return conn.execute('SELECT COUNT(*) FROM knowledge_documents').fetchone()[0]
    finally:
        conn.close()


def _registry_exists() -> bool:
    conn = get_connection()
    try:
        source_count = conn.execute(
            f"SELECT COUNT(*) FROM knowledge_sources WHERE slug IN ({', '.join('?' for _ in DEFAULT_SOURCES)})",
            [item['slug'] for item in DEFAULT_SOURCES],
        ).fetchone()[0]
        category_count = conn.execute(
            f"SELECT COUNT(*) FROM knowledge_categories WHERE slug IN ({', '.join('?' for _ in DEFAULT_CATEGORIES)})",
            [item['slug'] for item in DEFAULT_CATEGORIES],
        ).fetchone()[0]
        return source_count >= len(DEFAULT_SOURCES) and category_count >= len(DEFAULT_CATEGORIES)
    finally:
        conn.close()


def _seed_corpus_exists() -> bool:
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT COUNT(*)
            FROM knowledge_documents d
            JOIN knowledge_sources s ON s.id = d.source_id
            WHERE s.slug = ? AND d.status = 'active'
            """,
            (SEED_SYNC_SOURCE_SLUG,),
        ).fetchone()
        return bool(row[0])
    finally:
        conn.close()


def _ensure_registry() -> None:
    global _REGISTRY_SYNCED
    if _REGISTRY_SYNCED and _registry_exists():
        return

    now_iso = utc_now_iso()
    conn = get_connection()
    try:
        for category in DEFAULT_CATEGORIES:
            conn.execute(
                """
                INSERT OR IGNORE INTO knowledge_categories (
                    slug, title, description, visibility, keywords_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    category['slug'],
                    category['title'],
                    category['description'],
                    category['visibility'],
                    _json_dumps(category['keywords']),
                    now_iso,
                    now_iso,
                ),
            )

        for source in DEFAULT_SOURCES:
            conn.execute(
                """
                INSERT OR IGNORE INTO knowledge_sources (
                    slug, title, source_kind, base_url, domain, trust_level,
                    allowed_path_prefixes_json, metadata_json, is_enabled, is_public,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source['slug'],
                    source['title'],
                    source['source_kind'],
                    source['base_url'],
                    source['domain'],
                    source['trust_level'],
                    _json_dumps(source['allowed_path_prefixes']),
                    _json_dumps(source['metadata']),
                    source['is_enabled'],
                    source['is_public'],
                    now_iso,
                    now_iso,
                ),
            )
        conn.commit()
    finally:
        conn.close()
    _REGISTRY_SYNCED = True


def _resolve_source(conn, source_slug: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT
            id, slug, title, source_kind, base_url, domain, trust_level,
            allowed_path_prefixes_json, metadata_json, is_enabled, is_public, last_synced_at,
            created_at, updated_at
        FROM knowledge_sources
        WHERE slug = ?
        """,
        (source_slug,),
    ).fetchone()
    if not row:
        raise ValueError(f'Unknown knowledge source: {source_slug}')
    return {
        **dict(row),
        'allowed_path_prefixes': _json_loads(row['allowed_path_prefixes_json'], []),
        'metadata': _json_loads(row['metadata_json'], {}),
        'is_enabled': bool(row['is_enabled']),
        'is_public': bool(row['is_public']),
    }


def _resolve_source_by_identifier(identifier: str | int) -> dict[str, Any]:
    _ensure_registry()
    conn = get_connection()
    try:
        if isinstance(identifier, int) or str(identifier).isdigit():
            row = conn.execute(
                """
                SELECT
                    id, slug, title, source_kind, base_url, domain, trust_level,
                    allowed_path_prefixes_json, metadata_json, is_enabled, is_public,
                    last_synced_at, created_at, updated_at
                FROM knowledge_sources
                WHERE id = ?
                """,
                (int(identifier),),
            ).fetchone()
            if row:
                return {
                    **dict(row),
                    'allowed_path_prefixes': _json_loads(row['allowed_path_prefixes_json'], []),
                    'metadata': _json_loads(row['metadata_json'], {}),
                    'is_enabled': bool(row['is_enabled']),
                    'is_public': bool(row['is_public']),
                }
        return _resolve_source(conn, str(identifier))
    finally:
        conn.close()


def _resolve_category(conn, category_slug: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT id, slug, title, description, visibility, keywords_json, created_at, updated_at
        FROM knowledge_categories
        WHERE slug = ?
        """,
        (category_slug,),
    ).fetchone()
    if not row:
        raise ValueError(f'Unknown knowledge category: {category_slug}')
    return {
        **dict(row),
        'keywords': _json_loads(row['keywords_json'], []),
    }


def _collect_embedding_target_rows(*, only_missing: bool) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, body
            FROM knowledge_chunks
            WHERE ? = 0 OR embedding_json IS NULL
            ORDER BY id
            """,
            (1 if only_missing else 0,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _embed_and_store_rows(
    rows: list[dict[str, Any]],
    *,
    batch_size: int = 8,
    conn=None,
) -> dict[str, Any]:
    if not rows:
        return {
            'processed_count': 0,
            'updated_count': 0,
            'runtime_embedding_available': None,
        }

    updated_count = 0
    runtime_embedding_available: bool | None = None
    managed_conn = conn is None
    db = conn or get_connection()
    try:
        for start in range(0, len(rows), batch_size):
            batch = rows[start:start + batch_size]
            texts = [row['body'] for row in batch]
            embeddings = embed_texts(texts, model=settings.rag_embedding_model)
            if not embeddings or len(embeddings) != len(batch):
                runtime_embedding_available = False
                break
            runtime_embedding_available = True
            for row, embedding in zip(batch, embeddings):
                db.execute(
                    """
                    UPDATE knowledge_chunks
                    SET embedding_json = ?, embedding_model = ?
                    WHERE id = ?
                    """,
                    (_json_dumps(embedding), settings.rag_embedding_model, row['id']),
                )
                updated_count += 1
        if managed_conn:
            db.commit()
    finally:
        if managed_conn:
            db.close()

    return {
        'processed_count': len(rows),
        'updated_count': updated_count,
        'runtime_embedding_available': runtime_embedding_available,
    }


def _start_ingestion_run(conn, *, source_id: int | None, actor_id: int | None, mode: str) -> int:
    now_iso = utc_now_iso()
    return conn.execute(
        """
        INSERT INTO knowledge_ingestion_runs (
            source_id, triggered_by_user_id, mode, status, created_at, started_at
        ) VALUES (?, ?, ?, 'running', ?, ?)
        """,
        (source_id, actor_id, mode, now_iso, now_iso),
    ).lastrowid


def _finish_ingestion_run(
    conn,
    run_id: int,
    *,
    status: str,
    documents_total: int,
    documents_changed: int,
    chunks_total: int,
    stats: dict[str, Any],
    error_text: str | None = None,
) -> None:
    conn.execute(
        """
        UPDATE knowledge_ingestion_runs
        SET status = ?, documents_total = ?, documents_changed = ?, chunks_total = ?,
            stats_json = ?, error_text = ?, finished_at = ?
        WHERE id = ?
        """,
        (
            status,
            documents_total,
            documents_changed,
            chunks_total,
            _json_dumps(stats),
            error_text,
            utc_now_iso(),
            run_id,
        ),
    )


def _document_lookup_row(
    conn,
    *,
    slug: str,
    external_url: str | None,
    source_id: int,
    external_doc_id: str | None,
) -> Any:
    if external_url:
        row = conn.execute(
            'SELECT id, checksum FROM knowledge_documents WHERE external_url = ?',
            (external_url,),
        ).fetchone()
        if row:
            return row
    if external_doc_id:
        row = conn.execute(
            'SELECT id, checksum FROM knowledge_documents WHERE source_id = ? AND external_doc_id = ?',
            (source_id, external_doc_id),
        ).fetchone()
        if row:
            return row
    return conn.execute(
        'SELECT id, checksum FROM knowledge_documents WHERE slug = ?',
        (slug,),
    ).fetchone()


def _upsert_document(conn, document: KnowledgeDocumentInput) -> dict[str, Any]:
    source = _resolve_source(conn, document.source_slug)
    category_slug = document.category_slug or _infer_category(
        title=document.title,
        summary=document.summary,
        body=document.body,
        tags=document.tags,
        source_slug=document.source_slug,
    )
    category = _resolve_category(conn, category_slug)
    tags = sorted({tag.strip() for tag in document.tags if tag and tag.strip()})
    legal_refs = _extract_legal_references(f'{document.title} {document.summary} {document.body[:1500]}')
    keywords = _top_keywords(document.title, document.summary, document.body, extra=[*tags, *legal_refs])
    if source['source_kind'] == 'rf_law_registry' and 'rf-law' not in tags:
        tags.append('rf-law')
    for item in legal_refs:
        if item not in tags:
            tags.append(item)
    checksum = _document_checksum(document, keywords=keywords)
    lookup_row = _document_lookup_row(
        conn,
        slug=document.slug,
        external_url=document.external_url,
        source_id=source['id'],
        external_doc_id=document.external_doc_id,
    )
    now_iso = utc_now_iso()

    if lookup_row and lookup_row['checksum'] == checksum:
        conn.execute(
            """
            UPDATE knowledge_documents
            SET title = ?, summary = ?, source_type = ?, source_id = ?, category_id = ?, visibility = ?,
                tags_json = ?, keywords_json = ?, body_markdown = ?, external_url = ?, external_doc_id = ?,
                language = ?, status = 'active', published_at = ?, metadata_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                document.title,
                document.summary,
                document.source_type,
                source['id'],
                category['id'],
                document.visibility,
                _json_dumps(tags),
                _json_dumps(keywords),
                document.body,
                document.external_url,
                document.external_doc_id,
                document.language,
                document.published_at,
                _json_dumps(document.metadata or {}),
                now_iso,
                lookup_row['id'],
            ),
        )
        chunk_count = conn.execute(
            'SELECT COUNT(*) FROM knowledge_chunks WHERE document_id = ?',
            (lookup_row['id'],),
        ).fetchone()[0]
        return {'document_id': lookup_row['id'], 'changed': False, 'chunk_count': chunk_count}

    if lookup_row:
        document_id = lookup_row['id']
        conn.execute(
            """
            UPDATE knowledge_documents
            SET slug = ?, title = ?, summary = ?, source_type = ?, source_id = ?, category_id = ?,
                visibility = ?, tags_json = ?, keywords_json = ?, body_markdown = ?, external_url = ?,
                external_doc_id = ?, checksum = ?, language = ?, status = 'active', published_at = ?,
                metadata_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                document.slug,
                document.title,
                document.summary,
                document.source_type,
                source['id'],
                category['id'],
                document.visibility,
                _json_dumps(tags),
                _json_dumps(keywords),
                document.body,
                document.external_url,
                document.external_doc_id,
                checksum,
                document.language,
                document.published_at,
                _json_dumps(document.metadata or {}),
                now_iso,
                document_id,
            ),
        )
        conn.execute(
            'DELETE FROM knowledge_chunks_fts WHERE chunk_id IN (SELECT id FROM knowledge_chunks WHERE document_id = ?)',
            (document_id,),
        )
        conn.execute('DELETE FROM knowledge_chunks WHERE document_id = ?', (document_id,))
    else:
        document_id = conn.execute(
            """
            INSERT INTO knowledge_documents (
                slug, title, summary, source_type, source_id, category_id, visibility,
                tags_json, keywords_json, body_markdown, external_url, external_doc_id, checksum,
                language, status, published_at, metadata_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?)
            """,
            (
                document.slug,
                document.title,
                document.summary,
                document.source_type,
                source['id'],
                category['id'],
                document.visibility,
                _json_dumps(tags),
                _json_dumps(keywords),
                document.body,
                document.external_url,
                document.external_doc_id,
                checksum,
                document.language,
                document.published_at,
                _json_dumps(document.metadata or {}),
                now_iso,
                now_iso,
            ),
        ).lastrowid

    chunks = _chunk_text(document.body, chunk_size=settings.rag_chunk_size, overlap=settings.rag_chunk_overlap)
    chunk_records: list[dict[str, Any]] = []
    for chunk_index, chunk_body in enumerate(chunks):
        excerpt = _normalize_whitespace(chunk_body)[:240]
        chunk_keywords = _top_keywords(document.title, chunk_body, extra=tags)[:10]
        chunk_id = conn.execute(
            """
            INSERT INTO knowledge_chunks (
                document_id, chunk_index, heading, body, excerpt, token_count, keywords_json,
                embedding_model, embedding_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?)
            """,
            (
                document_id,
                chunk_index,
                document.title,
                chunk_body,
                excerpt,
                _estimate_token_count(chunk_body),
                _json_dumps(chunk_keywords),
                now_iso,
            ),
        ).lastrowid
        conn.execute(
            """
            INSERT INTO knowledge_chunks_fts (chunk_id, title, heading, body, tags, source_type)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                chunk_id,
                document.title,
                document.title,
                chunk_body,
                ' '.join(tags + keywords + [category['title'], source['title']]),
                document.source_type,
            ),
        )
        chunk_records.append({'id': chunk_id, 'body': chunk_body})

    _embed_and_store_rows(chunk_records, conn=conn)
    _rebuild_links_for_document(conn, document_id)
    return {'document_id': document_id, 'changed': True, 'chunk_count': len(chunk_records)}


def _rebuild_links_for_document(conn, document_id: int) -> None:
    source_row = conn.execute(
        """
        SELECT id, source_id, category_id, title, tags_json, keywords_json, body_markdown, external_doc_id
        FROM knowledge_documents
        WHERE id = ?
        """,
        (document_id,),
    ).fetchone()
    if not source_row:
        return

    source_tags = set(_json_loads(source_row['tags_json'], []))
    source_keywords = set(_json_loads(source_row['keywords_json'], []))
    source_body = str(source_row['body_markdown'] or '')
    source_external = str(source_row['external_doc_id'] or '').upper()
    conn.execute(
        'DELETE FROM knowledge_document_links WHERE from_document_id = ? OR to_document_id = ?',
        (document_id, document_id),
    )

    peers = conn.execute(
        """
        SELECT id, source_id, category_id, title, tags_json, keywords_json, body_markdown, external_doc_id
        FROM knowledge_documents
        WHERE id != ? AND status = 'active'
        """,
        (document_id,),
    ).fetchall()
    now_iso = utc_now_iso()

    for peer in peers:
        peer_tags = set(_json_loads(peer['tags_json'], []))
        peer_keywords = set(_json_loads(peer['keywords_json'], []))
        peer_body = str(peer['body_markdown'] or '')
        peer_external = str(peer['external_doc_id'] or '').upper()
        shared_tags = sorted(source_tags.intersection(peer_tags))
        shared_keywords = sorted(source_keywords.intersection(peer_keywords))
        legal_reference = bool(
            (source_external and source_external in peer_body.upper())
            or (peer_external and peer_external in source_body.upper())
        )
        score = min(len(shared_tags), 3) * 0.22 + min(len(shared_keywords), 5) * 0.08
        if source_row['category_id'] and source_row['category_id'] == peer['category_id']:
            score += 0.10
        if source_row['source_id'] and source_row['source_id'] == peer['source_id']:
            score += 0.06
        if legal_reference:
            score += 0.42
        if score < 0.26:
            continue
        link_type = 'legal_reference' if legal_reference else 'shared_context'
        evidence = {
            'shared_tags': shared_tags[:6],
            'shared_keywords': shared_keywords[:8],
            'matched_legal_ref': source_external or peer_external or None,
        }
        conn.execute(
            """
            INSERT INTO knowledge_document_links (
                from_document_id, to_document_id, link_type, score, evidence_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(from_document_id, to_document_id, link_type) DO UPDATE SET
                score = excluded.score,
                evidence_json = excluded.evidence_json,
                created_at = excluded.created_at
            """,
            (document_id, peer['id'], link_type, round(score, 4), _json_dumps(evidence), now_iso),
        )
        conn.execute(
            """
            INSERT INTO knowledge_document_links (
                from_document_id, to_document_id, link_type, score, evidence_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(from_document_id, to_document_id, link_type) DO UPDATE SET
                score = excluded.score,
                evidence_json = excluded.evidence_json,
                created_at = excluded.created_at
            """,
            (peer['id'], document_id, link_type, round(score, 4), _json_dumps(evidence), now_iso),
        )


def _rebuild_all_links() -> int:
    _ensure_registry()
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id FROM knowledge_documents WHERE status = 'active' ORDER BY id"
        ).fetchall()
        for row in rows:
            _rebuild_links_for_document(conn, row['id'])
        conn.commit()
        return len(rows)
    finally:
        conn.close()


def knowledge_status(*, probe_runtime: bool = False) -> dict[str, Any]:
    _ensure_registry()
    ensure_seed_corpus()
    if not settings.rag_enabled:
        return {
            'enabled': False,
            'seed_enabled': False,
            'document_count': 0,
            'chunk_count': 0,
            'embedded_chunk_count': 0,
            'missing_embedding_chunks': 0,
            'embedding_coverage_pct': 0,
            'embedding_model': settings.rag_embedding_model,
            'grounding_mode': 'disabled',
            'runtime_embedding_available': None,
            'source_count': 0,
            'category_count': 0,
            'link_count': 0,
            'last_ingestion_at': None,
        }

    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM knowledge_sources WHERE is_enabled = 1) AS source_count,
                (SELECT COUNT(*) FROM knowledge_categories) AS category_count,
                (SELECT COUNT(*) FROM knowledge_documents WHERE status = 'active') AS document_count,
                (SELECT COUNT(*) FROM knowledge_chunks) AS chunk_count,
                (SELECT COUNT(*) FROM knowledge_chunks WHERE embedding_json IS NOT NULL) AS embedded_chunk_count,
                (SELECT COUNT(*) FROM knowledge_document_links) AS link_count,
                (SELECT MAX(finished_at) FROM knowledge_ingestion_runs) AS last_ingestion_at
            """
        ).fetchone()
    finally:
        conn.close()

    document_count = int(row['document_count'] or 0)
    chunk_count = int(row['chunk_count'] or 0)
    embedded_chunk_count = int(row['embedded_chunk_count'] or 0)
    missing_embedding_chunks = max(chunk_count - embedded_chunk_count, 0)
    embedding_coverage_pct = round((embedded_chunk_count / chunk_count) * 100, 1) if chunk_count else 0.0

    if chunk_count == 0:
        grounding_mode = 'empty'
    elif embedded_chunk_count == 0:
        grounding_mode = 'lexical_only'
    elif embedded_chunk_count < chunk_count:
        grounding_mode = 'partial_embeddings'
    else:
        grounding_mode = 'grounded_ready'

    runtime_embedding_available: bool | None = None
    if probe_runtime:
        probe = embed_texts(['knowledge health probe'], model=settings.rag_embedding_model)
        runtime_embedding_available = bool(probe)

    return {
        'enabled': True,
        'seed_enabled': True,
        'document_count': document_count,
        'chunk_count': chunk_count,
        'embedded_chunk_count': embedded_chunk_count,
        'missing_embedding_chunks': missing_embedding_chunks,
        'embedding_coverage_pct': embedding_coverage_pct,
        'embedding_model': settings.rag_embedding_model,
        'grounding_mode': grounding_mode,
        'runtime_embedding_available': runtime_embedding_available,
        'source_count': int(row['source_count'] or 0),
        'category_count': int(row['category_count'] or 0),
        'link_count': int(row['link_count'] or 0),
        'last_ingestion_at': row['last_ingestion_at'],
    }


def reindex_knowledge_embeddings(*, force: bool = False) -> dict[str, Any]:
    _ensure_registry()
    ensure_seed_corpus()
    target_rows = _collect_embedding_target_rows(only_missing=not force)
    index_result = _embed_and_store_rows(target_rows)
    linked_documents = _rebuild_all_links() if target_rows or force else 0
    status = knowledge_status(probe_runtime=False)
    return {
        **status,
        'force': force,
        'linked_documents': linked_documents,
        **index_result,
    }


# Засев демо-корпуса плейбуков из knowledge/seed, если база знаний пуста.
def ensure_seed_corpus() -> None:
    global _SEED_SYNCED
    if not settings.rag_enabled:
        return

    # Always (re)seed when the live corpus is empty so /ready never stays
    # "empty · chunks 0" after a fresh volume or accidental wipe.
    corpus_present = _seed_corpus_exists()
    if _SEED_SYNCED and corpus_present:
        return

    _ensure_registry()
    documents = _load_seed_documents()
    if not documents:
        logger = __import__('logging').getLogger(__name__)
        logger.warning('knowledge seed dir has no markdown playbooks: %s', SEED_DIR)
        return

    conn = get_connection()
    try:
        run_id = _start_ingestion_run(
            conn,
            source_id=_resolve_source(conn, SEED_SYNC_SOURCE_SLUG)['id'],
            actor_id=None,
            mode='seed_sync',
        )
        documents_total = 0
        documents_changed = 0
        chunks_total = 0
        for seed in documents:
            payload = KnowledgeDocumentInput(
                slug=seed.slug,
                title=seed.title,
                summary=seed.summary,
                source_type=seed.source_type,
                tags=list(seed.tags),
                body=seed.body,
                source_slug=SEED_SYNC_SOURCE_SLUG,
                visibility='internal',
                metadata={'origin': 'seed'},
            )
            result = _upsert_document(conn, payload)
            documents_total += 1
            documents_changed += 1 if result['changed'] else 0
            chunks_total += result['chunk_count']
        _finish_ingestion_run(
            conn,
            run_id,
            status='completed',
            documents_total=documents_total,
            documents_changed=documents_changed,
            chunks_total=chunks_total,
            stats={'source': SEED_SYNC_SOURCE_SLUG, 'seed_files': len(documents)},
        )
        conn.commit()
    finally:
        conn.close()
    _SEED_SYNCED = True

    # Best-effort embedding fill so UI leaves lexical_only / empty ASAP.
    try:
        missing = _collect_embedding_target_rows(only_missing=True)
        if missing:
            _embed_and_store_rows(missing)
    except Exception:
        pass


def _build_ticket_query(ticket: dict[str, Any]) -> str:
    parts = [
        ticket.get('title', ''),
        ticket.get('description', ''),
        ticket.get('department', ''),
        ticket.get('category', ''),
        ticket.get('priority', ''),
        ticket.get('asset_id', ''),
        ticket.get('location', ''),
        ticket.get('source_channel', ''),
    ]
    for attachment in (ticket.get('attachments') or [])[:2]:
        parts.append(attachment.get('original_name', ''))
        parts.append((attachment.get('extracted_text') or '')[:320])
    for hint in CATEGORY_HINTS.get(ticket.get('category', ''), []):
        parts.append(hint)
    return _normalize_whitespace(' '.join(str(part) for part in parts if part))


def _fts_query(query: str) -> str | None:
    tokens = _tokenize(query)[:8]
    if not tokens:
        return None
    sanitized = [token.replace('"', '') for token in tokens]
    return ' OR '.join(f'"{token}"' for token in sanitized if token)


def _attachment_evidence(ticket: dict[str, Any] | None, *, query: str, limit: int) -> list[dict[str, Any]]:
    if not ticket:
        return []

    query_tokens = set(_tokenize(query))
    ranked: list[dict[str, Any]] = []
    for attachment in ticket.get('attachments') or []:
        extracted_text = _normalize_whitespace(attachment.get('extracted_text') or '')
        haystack = _normalize_whitespace(
            f"{attachment.get('original_name', '')} {attachment.get('mime_type', '')} {extracted_text}"
        )
        attachment_tokens = set(_tokenize(haystack))
        overlap = len(query_tokens.intersection(attachment_tokens)) if query_tokens else 0
        if query_tokens and not overlap and extracted_text:
            continue

        base_score = 0.64 + min(overlap, 6) * 0.06
        if extracted_text and attachment.get('extraction_status') != 'metadata_only':
            base_score += 0.08
        excerpt = extracted_text[:240] if extracted_text else f"Вложение {attachment.get('original_name', 'attachment')}"
        ranked.append(
            {
                'document_id': -int(attachment['id']),
                'title': attachment.get('original_name', 'attachment'),
                'chunk_id': int(attachment['id']),
                'excerpt': excerpt,
                'score': round(min(base_score, 0.98), 4),
                'source_type': 'attachment',
                'summary': f"{attachment.get('mime_type', 'attachment')} · {attachment.get('extraction_status', 'pending')}",
                'tags': ['attachment', attachment.get('extraction_status', 'pending')],
                'heading': attachment.get('original_name', 'attachment'),
                'chunk_index': 0,
                'category_slug': None,
                'category_title': None,
                'source_slug': None,
                'source_title': 'Ticket Attachment',
                'external_url': None,
                'link_reason': None,
            }
        )

    ranked.sort(key=lambda item: item['score'], reverse=True)
    return ranked[:limit]


def _raw_candidates(
    query: str,
    *,
    limit: int,
    visibility: str,
    source_slug: str | None = None,
    category_slug: str | None = None,
) -> list[dict[str, Any]]:
    allowed_visibilities = _visibility_scope(visibility)
    fts_query = _fts_query(query)
    visibility_placeholders = ', '.join('?' for _ in allowed_visibilities)
    where = [f"kd.visibility IN ({visibility_placeholders})", "kd.status = 'active'"]
    params: list[Any] = list(allowed_visibilities)
    if source_slug:
        where.append('ks.slug = ?')
        params.append(source_slug)
    if category_slug:
        where.append('kcg.slug = ?')
        params.append(category_slug)

    conn = get_connection()
    try:
        if fts_query:
            where_sql = ' AND '.join(['knowledge_chunks_fts MATCH ?', *where])
            rows = conn.execute(
                f"""
                SELECT
                    kc.id AS chunk_id,
                    kd.id AS document_id,
                    kd.title,
                    kd.summary,
                    kd.source_type,
                    kd.tags_json,
                    kd.keywords_json,
                    kd.external_url,
                    kc.chunk_index,
                    kc.heading,
                    kc.body,
                    kc.excerpt,
                    kc.embedding_json,
                    ks.slug AS source_slug,
                    ks.title AS source_title,
                    kcg.slug AS category_slug,
                    kcg.title AS category_title
                FROM knowledge_chunks_fts
                JOIN knowledge_chunks kc ON kc.id = knowledge_chunks_fts.chunk_id
                JOIN knowledge_documents kd ON kd.id = kc.document_id
                LEFT JOIN knowledge_sources ks ON ks.id = kd.source_id
                LEFT JOIN knowledge_categories kcg ON kcg.id = kd.category_id
                WHERE {where_sql}
                ORDER BY bm25(knowledge_chunks_fts)
                LIMIT ?
                """,
                [fts_query, *params, limit],
            ).fetchall()
        else:
            where_sql = ' AND '.join(where)
            rows = conn.execute(
                f"""
                SELECT
                    kc.id AS chunk_id,
                    kd.id AS document_id,
                    kd.title,
                    kd.summary,
                    kd.source_type,
                    kd.tags_json,
                    kd.keywords_json,
                    kd.external_url,
                    kc.chunk_index,
                    kc.heading,
                    kc.body,
                    kc.excerpt,
                    kc.embedding_json,
                    ks.slug AS source_slug,
                    ks.title AS source_title,
                    kcg.slug AS category_slug,
                    kcg.title AS category_title
                FROM knowledge_chunks kc
                JOIN knowledge_documents kd ON kd.id = kc.document_id
                LEFT JOIN knowledge_sources ks ON ks.id = kd.source_id
                LEFT JOIN knowledge_categories kcg ON kcg.id = kd.category_id
                WHERE {where_sql}
                ORDER BY kd.updated_at DESC, kc.chunk_index ASC
                LIMIT ?
                """,
                [*params, limit],
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _rank_candidates(query: str, candidates: list[dict[str, Any]], *, top_k: int) -> tuple[list[dict[str, Any]], str]:
    if not candidates:
        return [], 'no_context'

    query_embeddings = embed_texts([query], model=settings.rag_embedding_model)
    query_embedding = query_embeddings[0] if query_embeddings else None
    grounding_status = 'lexical_only'
    ranked: list[dict[str, Any]] = []
    total = max(len(candidates), 1)
    for index, row in enumerate(candidates):
        lexical_bonus = (total - index) / total
        embedding = _json_loads(row.get('embedding_json'), None)
        semantic_bonus = _cosine_similarity(query_embedding, embedding) if query_embedding and embedding else 0.0
        final_score = semantic_bonus * 0.68 + lexical_bonus * 0.32 if query_embedding and embedding else lexical_bonus
        if semantic_bonus:
            grounding_status = 'grounded'
        ranked.append(
            {
                **row,
                'score': round(final_score, 4),
                'semantic_score': round(semantic_bonus, 4),
                'lexical_rank': index + 1,
            }
        )
    ranked.sort(key=lambda item: item['score'], reverse=True)
    return ranked[:top_k], grounding_status


def _linked_candidates(
    document_ids: list[int],
    *,
    visibility: str,
    limit: int,
    excluded_document_ids: set[int],
) -> list[dict[str, Any]]:
    if not document_ids or limit <= 0:
        return []

    allowed_visibilities = _visibility_scope(visibility)
    document_placeholders = ', '.join('?' for _ in document_ids)
    visibility_placeholders = ', '.join('?' for _ in allowed_visibilities)
    conn = get_connection()
    try:
        rows = conn.execute(
            f"""
            SELECT
                l.from_document_id,
                l.to_document_id,
                l.link_type,
                l.score AS link_score,
                l.evidence_json,
                kd.id AS document_id,
                kd.title,
                kd.summary,
                kd.source_type,
                kd.tags_json,
                kd.keywords_json,
                kd.external_url,
                ks.slug AS source_slug,
                ks.title AS source_title,
                kcg.slug AS category_slug,
                kcg.title AS category_title,
                kc.id AS chunk_id,
                kc.chunk_index,
                kc.heading,
                kc.body,
                kc.excerpt,
                kc.embedding_json
            FROM knowledge_document_links l
            JOIN knowledge_documents kd ON kd.id = l.to_document_id
            LEFT JOIN knowledge_sources ks ON ks.id = kd.source_id
            LEFT JOIN knowledge_categories kcg ON kcg.id = kd.category_id
            LEFT JOIN knowledge_chunks kc ON kc.id = (
                SELECT id
                FROM knowledge_chunks
                WHERE document_id = kd.id
                ORDER BY chunk_index ASC
                LIMIT 1
            )
            WHERE l.from_document_id IN ({document_placeholders})
              AND kd.visibility IN ({visibility_placeholders})
              AND kd.status = 'active'
            ORDER BY l.score DESC
            LIMIT ?
            """,
            [*document_ids, *allowed_visibilities, limit * 2],
        ).fetchall()
    finally:
        conn.close()

    items: list[dict[str, Any]] = []
    for row in rows:
        payload = dict(row)
        if payload['document_id'] in excluded_document_ids:
            continue
        evidence = _json_loads(payload['evidence_json'], {})
        payload['link_reason'] = {
            'type': payload['link_type'],
            'score': payload['link_score'],
            'evidence': evidence,
        }
        items.append(payload)
        excluded_document_ids.add(payload['document_id'])
        if len(items) >= limit:
            break
    return items


def _serialize_result(item: dict[str, Any]) -> dict[str, Any]:
    return {
        'document_id': item['document_id'],
        'title': item['title'],
        'chunk_id': item['chunk_id'],
        'excerpt': _normalize_whitespace(item.get('excerpt') or item.get('body') or '')[:240],
        'score': item['score'],
        'source_type': item['source_type'],
        'summary': item.get('summary') or '',
        'tags': _json_loads(item.get('tags_json'), item.get('tags', [])),
        'keywords': _json_loads(item.get('keywords_json'), []),
        'heading': item.get('heading') or item['title'],
        'chunk_index': item.get('chunk_index') or 0,
        'category_slug': item.get('category_slug'),
        'category_title': item.get('category_title'),
        'source_slug': item.get('source_slug'),
        'source_title': item.get('source_title'),
        'external_url': item.get('external_url'),
        'link_reason': item.get('link_reason'),
    }


# Публичный поиск по базе знаний: FTS5-кандидаты → ранжирование (эмбеддинги, если есть).
def search_knowledge(
    *,
    q: str | None = None,
    ticket: dict[str, Any] | None = None,
    limit: int | None = None,
    visibility: str = 'internal',
    source_slug: str | None = None,
    category_slug: str | None = None,
) -> dict[str, Any]:
    _ensure_registry()
    ensure_seed_corpus()
    if not settings.rag_enabled:
        return {
            'items': [],
            'query': q or '',
            'grounding_status': 'disabled',
            'total': 0,
            'ticket_id': ticket.get('id') if ticket else None,
        }

    query = _normalize_whitespace(q or (_build_ticket_query(ticket) if ticket else ''))
    top_k = limit or settings.rag_top_k
    candidates = _raw_candidates(
        query,
        limit=settings.rag_candidate_limit,
        visibility=visibility,
        source_slug=source_slug,
        category_slug=category_slug,
    )
    ranked, grounding_status = _rank_candidates(query, candidates, top_k=top_k)
    excluded_document_ids = {int(item['document_id']) for item in ranked if int(item['document_id']) > 0}
    linked = _linked_candidates(
        [int(item['document_id']) for item in ranked if int(item['document_id']) > 0],
        visibility=visibility,
        limit=max(1, min(2, top_k)),
        excluded_document_ids=excluded_document_ids,
    )
    for item in linked:
        item['score'] = round(min(0.99, item['link_reason']['score'] * 0.65 + 0.24), 4)
    combined = ranked + linked
    items = [_serialize_result(item) for item in combined[:top_k]]
    attachment_items = _attachment_evidence(ticket, query=query, limit=max(1, min(top_k, 2)))
    if attachment_items:
        items = sorted(items + attachment_items, key=lambda item: item['score'], reverse=True)[:top_k]
        grounding_status = 'grounded'
    if not items and not query:
        defaults = _raw_candidates('', limit=top_k, visibility=visibility, source_slug=source_slug, category_slug=category_slug)
        items = [
            _serialize_result({**item, 'score': round((len(defaults) - index) / max(len(defaults), 1), 4)})
            for index, item in enumerate(defaults)
        ]
        grounding_status = 'catalog'

    return {
        'items': items,
        'query': query,
        'grounding_status': grounding_status if items else 'no_context',
        'total': len(items),
        'ticket_id': ticket.get('id') if ticket else None,
    }


def _build_citations(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            'document_id': item['document_id'],
            'title': item['title'],
            'chunk_id': item['chunk_id'],
            'excerpt': item['excerpt'],
            'score': item['score'],
            'source_type': item['source_type'],
            'source_slug': item.get('source_slug'),
            'source_title': item.get('source_title'),
            'category_slug': item.get('category_slug'),
            'category_title': item.get('category_title'),
            'external_url': item.get('external_url'),
            'trust_level': item.get('trust_level'),
            'source': item.get('source_slug'),
        }
        for item in items
    ]


def _load_external_snippets() -> list[dict[str, Any]]:
    if not EXTERNAL_SNIPPETS_PATH.exists():
        return []
    return json.loads(EXTERNAL_SNIPPETS_PATH.read_text(encoding='utf-8'))


def search_external_snippets(query: str, *, limit: int = 2, live_fetch: bool = True) -> list[dict[str, Any]]:
    from app.knowledge.external_fetch import live_fetch_for_snippet

    normalized = _normalize_whitespace(query).lower()
    if not normalized:
        return []

    tokens = [token for token in re.split(r'[^a-zа-яё0-9]+', normalized) if len(token) >= 3]
    scored: list[tuple[float, dict[str, Any]]] = []
    for snippet in _load_external_snippets():
        haystack = ' '.join(
            [
                snippet.get('title', ''),
                snippet.get('excerpt', ''),
                ' '.join(snippet.get('keywords', [])),
            ]
        ).lower()
        overlap = sum(1 for token in tokens if token in haystack)
        if overlap:
            scored.append((overlap / max(len(tokens), 1), snippet))

    scored.sort(key=lambda item: item[0], reverse=True)
    results: list[dict[str, Any]] = []
    for score, snippet in scored[:limit]:
        payload = snippet
        trust_level = snippet.get('trust_level', 'external')
        fetch_status = 'static'
        if live_fetch and (snippet.get('fetch_url') or snippet.get('fetch_urls')):
            live_payload = live_fetch_for_snippet(snippet)
            if live_payload and live_payload.get('excerpt'):
                payload = {**snippet, **live_payload}
                trust_level = 'external_live'
                fetch_status = live_payload.get('fetch_status', 'live_ok')

        results.append(
            {
                'document_id': 0,
                'chunk_id': 0,
                'title': payload['title'],
                'excerpt': payload.get('excerpt', ''),
                'score': round(min(0.92 if trust_level == 'external_live' else 0.88, 0.45 + score * 0.4), 4),
                'source_type': 'external_live' if trust_level == 'external_live' else 'external',
                'source_slug': payload.get('source', 'external'),
                'source_title': payload.get('source', 'external'),
                'trust_level': trust_level,
                'external_url': payload.get('external_url') or payload.get('fetch_url'),
                'fetch_status': fetch_status,
            }
        )
    return results


# Контекст для AI-анализа заявки: релевантные фрагменты + цитаты (+ внешние сниппеты по флагу).
def ticket_knowledge_pack(ticket: dict[str, Any], *, allow_external: bool = False) -> dict[str, Any]:
    payload = search_knowledge(ticket=ticket, limit=settings.rag_top_k, visibility='internal')
    items = list(payload['items'])
    grounding_status = payload['grounding_status']

    best_score = max((item['score'] for item in items), default=0.0)
    if allow_external and (not items or best_score < 0.42):
        external_items = search_external_snippets(payload['query'], limit=2, live_fetch=True)
        if external_items:
            items = sorted(items + external_items, key=lambda item: item['score'], reverse=True)[: settings.rag_top_k]
            grounding_status = 'external_live' if any(item.get('trust_level') == 'external_live' for item in external_items) else 'external_supplement'

    payload['items'] = items
    payload['grounding_status'] = grounding_status if items else 'no_context'
    payload['citations'] = _build_citations(items)
    return payload


def knowledge_dialog(
    *,
    question: str,
    ticket: dict[str, Any] | None = None,
    visibility: str = 'internal',
    source_slug: str | None = None,
    category_slug: str | None = None,
    limit: int = 6,
) -> dict[str, Any]:
    normalized_question = _normalize_whitespace(question)
    if not normalized_question:
        raise ValueError('Question is required')
    if visibility not in {'public', 'internal'}:
        raise ValueError('visibility must be public or internal')

    payload = search_knowledge(
        q=normalized_question,
        ticket=ticket,
        limit=max(1, min(limit, 12)),
        visibility=visibility,
        source_slug=source_slug,
        category_slug=category_slug,
    )
    citations = _build_citations(payload['items'])
    if not citations or max((item['score'] for item in payload['items']), default=0.0) < 0.42:
        external_items = search_external_snippets(normalized_question, limit=2)
        if external_items:
            citations = _build_citations(external_items)
            payload['grounding_status'] = 'external_supplement'
    answer_payload = answer_with_citations(
        normalized_question,
        citations,
        context={
            'ticket': {
                'id': ticket.get('id'),
                'title': ticket.get('title'),
                'description': ticket.get('description'),
                'department': ticket.get('department'),
            } if ticket else None,
            'filters': {
                'visibility': visibility,
                'source_slug': source_slug,
                'category_slug': category_slug,
            },
        },
    )
    return {
        **payload,
        'question': normalized_question,
        'answer': answer_payload['answer'],
        'answer_source': answer_payload['source'],
        'citations': answer_payload['citations'],
        'used_ticket_context': bool(ticket),
        'visibility': visibility,
        'source_slug': source_slug,
        'category_slug': category_slug,
    }


def list_knowledge_sources() -> dict[str, Any]:
    _ensure_registry()
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                s.id, s.slug, s.title, s.source_kind, s.base_url, s.domain, s.trust_level,
                s.allowed_path_prefixes_json, s.metadata_json, s.is_enabled, s.is_public,
                s.last_synced_at, s.created_at, s.updated_at,
                (
                    SELECT COUNT(*)
                    FROM knowledge_documents d
                    WHERE d.source_id = s.id AND d.status = 'active'
                ) AS document_count,
                (
                    SELECT MAX(finished_at)
                    FROM knowledge_ingestion_runs r
                    WHERE r.source_id = s.id
                ) AS last_run_at
            FROM knowledge_sources s
            ORDER BY s.title ASC
            """
        ).fetchall()
    finally:
        conn.close()
    return {
        'items': [
            {
                **dict(row),
                'allowed_path_prefixes': _json_loads(row['allowed_path_prefixes_json'], []),
                'metadata': _json_loads(row['metadata_json'], {}),
                'is_enabled': bool(row['is_enabled']),
                'is_public': bool(row['is_public']),
            }
            for row in rows
        ],
        'total': len(rows),
    }


def list_knowledge_categories() -> dict[str, Any]:
    _ensure_registry()
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                c.id, c.slug, c.title, c.description, c.visibility, c.keywords_json,
                c.created_at, c.updated_at,
                (
                    SELECT COUNT(*)
                    FROM knowledge_documents d
                    WHERE d.category_id = c.id AND d.status = 'active'
                ) AS document_count
            FROM knowledge_categories c
            ORDER BY c.title ASC
            """
        ).fetchall()
    finally:
        conn.close()
    return {
        'items': [
            {**dict(row), 'keywords': _json_loads(row['keywords_json'], [])}
            for row in rows
        ],
        'total': len(rows),
    }


def list_knowledge_documents(
    *,
    q: str | None = None,
    source_slug: str | None = None,
    category_slug: str | None = None,
    visibility: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _ensure_registry()
    conn = get_connection()
    try:
        where = ["d.status = 'active'"]
        params: list[Any] = []
        if q:
            where.append('(d.title LIKE ? OR d.summary LIKE ? OR d.body_markdown LIKE ? OR d.external_doc_id LIKE ?)')
            like_value = f'%{q}%'
            params.extend([like_value, like_value, like_value, like_value])
        if source_slug:
            where.append('s.slug = ?')
            params.append(source_slug)
        if category_slug:
            where.append('c.slug = ?')
            params.append(category_slug)
        if visibility:
            where.append('d.visibility = ?')
            params.append(visibility)
        where_sql = ' AND '.join(where)
        rows = conn.execute(
            f"""
            SELECT
                d.id, d.slug, d.title, d.summary, d.source_type, d.visibility, d.external_url,
                d.external_doc_id, d.language, d.published_at, d.created_at, d.updated_at,
                d.tags_json, d.keywords_json, d.metadata_json,
                s.slug AS source_slug, s.title AS source_title,
                c.slug AS category_slug, c.title AS category_title,
                (
                    SELECT COUNT(*)
                    FROM knowledge_chunks kc
                    WHERE kc.document_id = d.id
                ) AS chunk_count,
                (
                    SELECT COUNT(*)
                    FROM knowledge_document_links l
                    WHERE l.from_document_id = d.id
                ) AS association_count
            FROM knowledge_documents d
            LEFT JOIN knowledge_sources s ON s.id = d.source_id
            LEFT JOIN knowledge_categories c ON c.id = d.category_id
            WHERE {where_sql}
            ORDER BY d.updated_at DESC, d.id DESC
            LIMIT ?
            """,
            [*params, limit],
        ).fetchall()
    finally:
        conn.close()
    return {
        'items': [
            {
                **dict(row),
                'tags': _json_loads(row['tags_json'], []),
                'keywords': _json_loads(row['keywords_json'], []),
                'metadata': _json_loads(row['metadata_json'], {}),
            }
            for row in rows
        ],
        'total': len(rows),
    }


def upsert_knowledge_source(payload: dict[str, Any], actor: dict[str, Any] | None) -> dict[str, Any]:
    _ensure_registry()
    slug = _slugify(str(payload.get('slug') or payload.get('title') or 'knowledge-source'), prefix='source')
    source_kind = str(payload.get('source_kind') or 'url').strip()
    title = _normalize_whitespace(str(payload.get('title') or slug))
    base_url = _normalize_whitespace(str(payload.get('base_url') or '')) or None
    metadata = payload.get('metadata') or {}
    if not isinstance(metadata, dict):
        raise ValueError('metadata must be an object')
    if source_kind == 'rf_law_registry' and base_url and not is_allowed_public_law_url(base_url):
        raise ValueError('Only explicitly allowed open RF law resources are supported for rf_law_registry')
    domain = None
    if base_url:
        domain = re.sub(r'^www\.', '', re.sub(r'^https?://', '', base_url).split('/', 1)[0].lower())
    trust_level = _normalize_whitespace(str(payload.get('trust_level') or ('official' if source_kind == 'rf_law_registry' else 'reference')))
    allowed_path_prefixes = payload.get('allowed_path_prefixes') or []
    if not isinstance(allowed_path_prefixes, list):
        raise ValueError('allowed_path_prefixes must be a list')

    now_iso = utc_now_iso()
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO knowledge_sources (
                slug, title, source_kind, base_url, domain, trust_level,
                allowed_path_prefixes_json, metadata_json, is_enabled, is_public,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                title = excluded.title,
                source_kind = excluded.source_kind,
                base_url = excluded.base_url,
                domain = excluded.domain,
                trust_level = excluded.trust_level,
                allowed_path_prefixes_json = excluded.allowed_path_prefixes_json,
                metadata_json = excluded.metadata_json,
                is_enabled = excluded.is_enabled,
                is_public = excluded.is_public,
                updated_at = excluded.updated_at
            """,
            (
                slug,
                title,
                source_kind,
                base_url,
                domain,
                trust_level,
                _json_dumps(allowed_path_prefixes),
                _json_dumps(metadata),
                1 if payload.get('is_enabled', True) else 0,
                1 if payload.get('is_public', source_kind == 'rf_law_registry') else 0,
                now_iso,
                now_iso,
            ),
        )
        conn.commit()
    finally:
        conn.close()
    del actor
    return _resolve_source_by_identifier(slug)


def ingest_uploaded_document(
    *,
    name: str,
    mime_type: str,
    content: bytes,
    actor: dict[str, Any] | None,
    title: str | None = None,
    summary: str | None = None,
    category_slug: str | None = None,
    visibility: str = 'internal',
    source_slug: str = UPLOAD_SOURCE_SLUG,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    _ensure_registry()
    if visibility not in {'public', 'internal'}:
        raise ValueError('visibility must be public or internal')

    extraction_status, extracted_text = extract_attachment_text(name, mime_type, content)
    if extraction_status == 'metadata_only' or not extracted_text:
        raise ValueError('Knowledge upload requires extractable text content')

    safe_title = _normalize_whitespace(title or Path(name).stem or 'Knowledge document')
    safe_summary = _normalize_whitespace(summary or extracted_text[:240])
    doc_tags = list(tags or [])
    doc_tags.extend(['upload', Path(name).suffix.lower().lstrip('.') or 'file'])
    slug_seed = f'{safe_title}-{hashlib.sha1(content).hexdigest()[:8]}'

    conn = get_connection()
    try:
        source = _resolve_source(conn, source_slug)
        run_id = _start_ingestion_run(
            conn,
            source_id=source['id'],
            actor_id=actor['id'] if actor else None,
            mode='upload_ingest',
        )
        payload = KnowledgeDocumentInput(
            slug=_slugify(slug_seed, prefix='upload'),
            title=safe_title,
            summary=safe_summary,
            source_type='upload',
            tags=doc_tags,
            body=extracted_text,
            source_slug=source_slug,
            category_slug=category_slug,
            visibility=visibility,
            metadata={
                'file_name': name,
                'mime_type': mime_type,
                'extraction_status': extraction_status,
                'uploaded_by': actor['username'] if actor else None,
            },
        )
        result = _upsert_document(conn, payload)
        _finish_ingestion_run(
            conn,
            run_id,
            status='completed',
            documents_total=1,
            documents_changed=1 if result['changed'] else 0,
            chunks_total=result['chunk_count'],
            stats={'file_name': name, 'source_slug': source_slug},
        )
        conn.commit()
        item = next(
            (row for row in list_knowledge_documents(q=safe_title, source_slug=source_slug, limit=10)['items'] if row['id'] == result['document_id']),
            None,
        )
        return {
            'document': item,
            'ingestion': {
                'changed': result['changed'],
                'chunk_count': result['chunk_count'],
                'extraction_status': extraction_status,
            },
        }
    except Exception as exc:
        if 'run_id' in locals():
            _finish_ingestion_run(
                conn,
                run_id,
                status='failed',
                documents_total=0,
                documents_changed=0,
                chunks_total=0,
                stats={'file_name': name},
                error_text=str(exc),
            )
            conn.commit()
        raise
    finally:
        conn.close()


def ingest_url_document(
    *,
    url: str,
    actor: dict[str, Any] | None,
    category_slug: str | None = None,
    visibility: str = 'public',
    source_slug: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    _ensure_registry()
    normalized_url = _normalize_whitespace(url)
    if not normalized_url:
        raise ValueError('URL is required')
    if not is_allowed_public_law_url(normalized_url):
        raise ValueError('Only explicitly allowed open RF law resources are supported in prototype URL ingest')

    document = fetch_public_law_document(normalized_url)
    selected_source_slug = source_slug or RF_LAW_SOURCE_SLUG
    safe_tags = list(tags or []) + list(document.tags)
    slug_seed = document.external_doc_id or document.title or document.canonical_url

    conn = get_connection()
    try:
        source = _resolve_source(conn, selected_source_slug)
        run_id = _start_ingestion_run(
            conn,
            source_id=source['id'],
            actor_id=actor['id'] if actor else None,
            mode='url_ingest',
        )
        payload = KnowledgeDocumentInput(
            slug=_slugify(f'{source["slug"]}-{slug_seed}', prefix='rf-law'),
            title=document.title,
            summary=document.summary,
            source_type='rf_law_registry',
            tags=safe_tags,
            body=document.body,
            source_slug=selected_source_slug,
            category_slug=category_slug or 'rf-legal',
            visibility=visibility,
            external_url=document.canonical_url,
            external_doc_id=document.external_doc_id,
            published_at=document.published_at,
            metadata=document.metadata,
        )
        result = _upsert_document(conn, payload)
        timestamp = utc_now_iso()
        conn.execute(
            'UPDATE knowledge_sources SET last_synced_at = ?, updated_at = ? WHERE id = ?',
            (timestamp, timestamp, source['id']),
        )
        _finish_ingestion_run(
            conn,
            run_id,
            status='completed',
            documents_total=1,
            documents_changed=1 if result['changed'] else 0,
            chunks_total=result['chunk_count'],
            stats={'url': document.canonical_url, 'source_slug': selected_source_slug},
        )
        conn.commit()
        item = next(
            (row for row in list_knowledge_documents(q=document.title, source_slug=selected_source_slug, limit=10)['items'] if row['id'] == result['document_id']),
            None,
        )
        return {
            'document': item,
            'ingestion': {
                'changed': result['changed'],
                'chunk_count': result['chunk_count'],
                'canonical_url': document.canonical_url,
            },
        }
    except Exception as exc:
        if 'run_id' in locals():
            _finish_ingestion_run(
                conn,
                run_id,
                status='failed',
                documents_total=0,
                documents_changed=0,
                chunks_total=0,
                stats={'url': normalized_url, 'source_slug': selected_source_slug},
                error_text=str(exc),
            )
            conn.commit()
        raise
    finally:
        conn.close()


def sync_knowledge_source(
    identifier: int | str,
    *,
    actor: dict[str, Any] | None,
    discover_limit: int = 6,
    max_documents: int = 10,
) -> dict[str, Any]:
    _ensure_registry()
    source = _resolve_source_by_identifier(identifier)
    if not source['is_enabled']:
        raise ValueError('Knowledge source is disabled')
    if source['source_kind'] != 'rf_law_registry':
        raise ValueError('Prototype source sync is implemented only for rf_law_registry sources')

    seed_urls = list(source['metadata'].get('seed_urls') or ([source['base_url']] if source['base_url'] else []))
    candidates: list[str] = []
    seen: set[str] = set()
    for seed_url in seed_urls:
        if not seed_url or not is_allowed_public_law_url(seed_url):
            continue
        if seed_url not in seen:
            seen.add(seed_url)
            candidates.append(seed_url)
        if source['metadata'].get('discover_links', True):
            for link in discover_public_law_links(seed_url, limit=discover_limit):
                if link not in seen:
                    seen.add(link)
                    candidates.append(link)
        if len(candidates) >= max_documents:
            break
    candidates = candidates[:max_documents]
    if not candidates:
        raise ValueError('No allowed URLs available for source sync')

    conn = get_connection()
    try:
        run_id = _start_ingestion_run(
            conn,
            source_id=source['id'],
            actor_id=actor['id'] if actor else None,
            mode='source_sync',
        )
        conn.commit()
    finally:
        conn.close()

    documents_changed = 0
    chunks_total = 0
    items: list[dict[str, Any]] = []
    errors: list[str] = []
    for candidate in candidates:
        try:
            result = ingest_url_document(
                url=candidate,
                actor=actor,
                category_slug='rf-legal',
                visibility='public' if source['is_public'] else 'internal',
                source_slug=source['slug'],
            )
            items.append(result['document'])
            documents_changed += 1 if result['ingestion']['changed'] else 0
            chunks_total += int(result['ingestion']['chunk_count'] or 0)
        except Exception as exc:
            errors.append(f'{candidate}: {exc}')

    conn = get_connection()
    try:
        timestamp = utc_now_iso()
        conn.execute(
            'UPDATE knowledge_sources SET last_synced_at = ?, updated_at = ? WHERE id = ?',
            (timestamp, timestamp, source['id']),
        )
        _finish_ingestion_run(
            conn,
            run_id,
            status='completed' if not errors else 'completed_with_errors',
            documents_total=len(candidates),
            documents_changed=documents_changed,
            chunks_total=chunks_total,
            stats={
                'source_slug': source['slug'],
                'processed_urls': candidates,
                'errors': errors,
            },
            error_text='\n'.join(errors) if errors else None,
        )
        conn.commit()
    finally:
        conn.close()

    return {
        'source': source,
        'processed_urls': candidates,
        'documents_changed': documents_changed,
        'chunks_total': chunks_total,
        'errors': errors,
        'items': items,
    }
