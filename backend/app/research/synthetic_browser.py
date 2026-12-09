"""Synthetic / lifelike corpus browser — list/filter media for commission demo."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def artifacts_root() -> Path:
    """Resolve showcase/media artifacts for monorepo and Docker layouts.

    Local: <repo>/artifacts
    Docker (WORKDIR=/app): /app/artifacts via mount or ARTIFACTS_ROOT.
    """
    forced = os.environ.get('ARTIFACTS_ROOT', '').strip()
    if forced:
        return Path(forced)

    here = Path(__file__).resolve()
    candidates = [
        here.parents[3] / 'artifacts',  # monorepo: backend/app/research -> repo root
        here.parents[2] / 'artifacts',  # docker: /app/app/research -> /app/artifacts
        Path('/artifacts'),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    # Prefer /app/artifacts when running under container workdir layout.
    if (here.parents[2] / 'app').is_dir():
        return here.parents[2] / 'artifacts'
    return candidates[0]


def lifelike_root() -> Path:
    return artifacts_root() / 'lifelike_dataset'


def synthetic_live_root() -> Path:
    return artifacts_root() / 'synthetic_live_dataset'


def preferred_bundle_root() -> Path:
    """Prefer lifelike (OCR-correct Cyr + Qwen voices) when available."""
    forced = os.environ.get('SYNTHETIC_CORPUS_ROOT', '').strip()
    if forced:
        return Path(forced)
    life = lifelike_root()
    if (life / 'manifest.json').exists():
        return life
    return synthetic_live_root()


def bundle_root() -> Path:
    return preferred_bundle_root()


def load_live_manifest() -> dict[str, Any]:
    root = bundle_root()
    path = root / 'manifest.json'
    if not path.exists():
        return {
            'generated_at': None,
            'total_cases': 0,
            'total_media_files': 0,
            'entries': [],
            'available': False,
            'path': str(path),
            'corpus': root.name,
        }
    data = json.loads(path.read_text(encoding='utf-8'))
    # Lifelike manifest may store dataset cases instead of entries
    if not data.get('entries'):
        dataset_path = root / 'cases' / 'dataset_lifelike.json'
        if dataset_path.exists():
            cases = json.loads(dataset_path.read_text(encoding='utf-8'))
            entries = []
            for case in cases:
                entries.append(
                    {
                        'case_id': case.get('id'),
                        'perturbation_type': case.get('perturbation_type'),
                        'archetype_key': case.get('archetype_key'),
                        'period_date': case.get('period_date'),
                        'flow_key': (case.get('request_flow') or {}).get('flow_key'),
                        'channels': (case.get('request_flow') or {}).get('channel_sequence'),
                        'persona': (case.get('request_flow') or {}).get('persona', {}),
                        'media_files': case.get('media_files') or [],
                        'title': case.get('title'),
                        'expected_triage': {
                            'category': case.get('expected_category'),
                            'priority': case.get('expected_priority'),
                            'assigned_group': case.get('expected_assigned_group'),
                        },
                    }
                )
            data['entries'] = entries
            data['total_cases'] = data.get('total_cases') or len(entries)
    data['available'] = True
    data['path'] = str(path)
    data['corpus'] = root.name
    return data


def list_synthetic_cases(
    *,
    media_only: bool = True,
    perturbation: str | None = None,
    kind: str | None = None,
    q: str | None = None,
    limit: int = 48,
    offset: int = 0,
) -> dict[str, Any]:
    manifest = load_live_manifest()
    entries = list(manifest.get('entries') or [])
    if media_only:
        entries = [e for e in entries if e.get('media_files')]
    if perturbation:
        entries = [e for e in entries if e.get('perturbation_type') == perturbation]
    if kind:
        filtered = []
        for e in entries:
            files = e.get('media_files') or []
            if any(f.get('kind') == kind for f in files):
                filtered.append(e)
        entries = filtered
    if q:
        ql = q.lower()
        entries = [
            e
            for e in entries
            if ql in str(e.get('case_id', '')).lower()
            or ql in str(e.get('archetype_key', '')).lower()
            or ql in str(e.get('perturbation_type', '')).lower()
            or ql in str(e.get('title', '')).lower()
            or ql in str(e.get('flow_key', '')).lower()
            or any(ql in str(f.get('expected_ocr', '')).lower() for f in (e.get('media_files') or []))
            or any(ql in str(f.get('transcript', '')).lower() for f in (e.get('media_files') or []))
            or any(ql in str(f.get('provider', '')).lower() for f in (e.get('media_files') or []))
        ]

    total = len(entries)
    page = entries[offset : offset + max(1, min(limit, 200))]
    for e in page:
        for f in e.get('media_files') or []:
            rel = str(f.get('path') or '').replace('\\', '/').lstrip('/')
            # paths in dataset are often "media/case/file.png" — strip one media/ prefix for URL
            if rel.startswith('media/'):
                rel = rel[len('media/') :]
            f['url'] = f'/api/research/synthetic-live/media/{rel}' if rel else None

    kinds: dict[str, int] = {}
    perts: dict[str, int] = {}
    providers: dict[str, int] = {}
    for e in manifest.get('entries') or []:
        p = e.get('perturbation_type') or 'unknown'
        perts[p] = perts.get(p, 0) + 1
        for f in e.get('media_files') or []:
            k = f.get('kind') or 'unknown'
            kinds[k] = kinds.get(k, 0) + 1
            prov = f.get('provider') or 'unknown'
            providers[prov] = providers.get(prov, 0) + 1

    return {
        'available': bool(manifest.get('available')),
        'corpus': manifest.get('corpus'),
        'total': total,
        'offset': offset,
        'limit': limit,
        'items': page,
        'summary': {
            'total_cases': manifest.get('total_cases'),
            'total_media_files': manifest.get('total_media_files'),
            'media_coverage_pct': manifest.get('media_coverage_pct'),
            'seed': manifest.get('seed'),
            'generated_at': manifest.get('generated_at'),
            'voice_engine': manifest.get('voice_engine'),
            'kinds': kinds,
            'perturbations': perts,
            'providers': providers,
            'corpus': manifest.get('corpus'),
        },
    }


def resolve_media_path(relative: str) -> Path | None:
    """Resolve media under preferred corpus (lifelike or synthetic_live)."""
    roots = [preferred_bundle_root(), lifelike_root(), synthetic_live_root()]
    seen: set[str] = set()
    cleaned = relative.replace('\\', '/').lstrip('/')
    if cleaned.startswith('media/'):
        cleaned = cleaned[len('media/') :]
    if not cleaned or '..' in cleaned.split('/'):
        return None

    for root in roots:
        key = str(root.resolve())
        if key in seen or not root.exists():
            continue
        seen.add(key)
        media_root = (root / 'media').resolve()
        target = (media_root / cleaned).resolve()
        if not str(target).startswith(str(media_root)):
            continue
        if target.exists() and target.is_file():
            return target
    return None
