"""End-to-end lifelike dataset builder: flows + ComfyUI/TTS/local media."""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.research.lifelike.flow_generator import (
    enrich_dataset_with_flows,
    generate_lifelike_cases,
)
from app.research.lifelike.providers.comfyui import is_comfy_available, render_image_comfy
from app.research.lifelike.providers.cyr_documents import render_cyr_document_scan
from app.research.lifelike.providers.tts import synthesize_voice
from app.research.media_generator import (
    render_bsod_screenshot,
    render_handwritten_note,
    render_printed_form,
    render_voice_wav,
)

LIFELIKE_ROOT = Path(__file__).resolve().parents[4] / 'artifacts' / 'lifelike_dataset'
GENERATOR_VERSION = '2.1-cyr-docs'


def _doc_scan_mode() -> str:
    """local (default) | hybrid | comfy

    local  — correct Cyrillic PNG + lookslikepdf effects (OCR-safe)
    hybrid — same as local; Comfy only if LIFELIKE_HANDWRITING_COMFY=1 for handwritten
    comfy  — pure Comfy T2I (may invent text; not OCR-safe)
    """
    import os

    mode = (os.environ.get('LIFELIKE_DOC_MODE') or 'local').strip().lower()
    if mode not in {'local', 'hybrid', 'comfy'}:
        return 'local'
    return mode


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root)).replace('\\', '/')
    except ValueError:
        return path.name


def _render_scan_for_event(
    case: dict[str, Any],
    event: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path,
    prefer_comfy: bool,
) -> dict[str, Any]:
    """OCR-correct Cyrillic document first; scan effects like lookslikepdf.ps1.

    Comfy pure T2I is only used when LIFELIKE_DOC_MODE=comfy (not default),
    because generative models invent glyphs and break expected_ocr.
    """
    import os

    style = event.get('scan_style') or 'printed'
    prompt = event.get('comfy_prompt') or ''
    mode = _doc_scan_mode()

    # Explicit legacy pure-Comfy path (demo only — not OCR-safe)
    if mode == 'comfy' and prefer_comfy and is_comfy_available():
        if not prompt:
            prompt = (
                f'photorealistic scanned Russian IT service desk form, '
                f'{case.get("title")}. {str(case.get("description") or "")[:200]}'
            )
        provider_meta = render_image_comfy(prompt, dest, seed=rng.randint(1, 10**9))
        if provider_meta and dest.exists():
            expected = event.get('expected_ocr') or case.get('description') or ''
            return {
                'kind': f'image_{style}',
                'path': _rel(dest, bundle_root),
                'mime': 'image/png',
                'expected_ocr': expected[:4000],
                'size_bytes': dest.stat().st_size,
                'provider': provider_meta.get('provider', 'comfyui'),
                'provider_meta': {k: v for k, v in provider_meta.items() if k != 'path'},
                'warning': 'comfy_t2i_may_not_match_expected_ocr',
            }

    # Default: correct grammar Cyrillic → clean PNG → lookslikepdf-style scan
    try:
        meta = render_cyr_document_scan(
            case,
            dest,
            rng,
            style=style,
            event=event,
            bundle_root=bundle_root,
            keep_clean=bool(os.environ.get('LIFELIKE_KEEP_CLEAN_DOCS')),
        )
        # Optional: handwritten can still request Comfy aesthetics ONLY if user opts in
        # (does not replace expected_ocr; leaves local image if Comfy fails / not requested)
        if (
            style == 'handwritten'
            and prefer_comfy
            and mode == 'hybrid'
            and os.environ.get('LIFELIKE_HANDWRITING_COMFY', '').lower() in {'1', 'true', 'yes'}
            and is_comfy_available()
        ):
            # Keep local image; log that pure T2I would break OCR — skip overwrite
            meta.setdefault('provider_meta', {})['comfy_skipped'] = 'ocr_safe_local_preferred'
        return meta
    except Exception as exc:  # pragma: no cover - defensive fallback
        case_view = {
            **case,
            'description': event.get('expected_ocr') or case.get('description'),
            'reporter': (case.get('request_flow') or {}).get('persona', {}).get('name')
            or case.get('reporter'),
        }
        if style == 'handwritten':
            meta = render_handwritten_note(case_view, dest, rng, bundle_root=bundle_root)
        else:
            meta = render_printed_form(case_view, dest, rng, bundle_root=bundle_root)
        meta['provider'] = 'pillow_local_fallback'
        meta['provider_meta'] = {'error': str(exc)[:300]}
        meta['expected_ocr'] = (event.get('expected_ocr') or meta.get('expected_ocr') or '')[:4000]
        return meta


def _render_voice_for_event(
    case: dict[str, Any],
    event: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path,
) -> dict[str, Any]:
    text = event.get('tts_text') or event.get('transcript') or case.get('description') or case.get('title') or ''
    flow = case.get('request_flow') or {}
    persona = flow.get('persona') if isinstance(flow.get('persona'), dict) else {}
    # persona may be short string in older flows
    if not persona and isinstance(flow.get('persona'), str):
        persona = {'short': flow.get('persona')}
    if not persona.get('short') and event.get('persona'):
        persona = {**persona, 'short': event.get('persona')}
    if event.get('speaker_name') and not persona.get('name'):
        persona = {**persona, 'name': event.get('speaker_name')}
    style = persona.get('style') or event.get('voice_style')
    instruct = (
        event.get('voice_instruct')
        or event.get('speech_prompt')
        or persona.get('voice_instruct')
    )

    tts_meta = synthesize_voice(
        text,
        dest.with_suffix('.wav'),
        persona=persona,
        style=style,
        instruct=instruct,
    )
    if tts_meta and Path(tts_meta['path']).exists():
        out = Path(tts_meta['path'])
        return {
            'kind': 'voice_message',
            'path': _rel(out, bundle_root),
            'mime': 'audio/wav' if out.suffix.lower() == '.wav' else 'audio/mpeg',
            'transcript': text[:2000],
            'size_bytes': out.stat().st_size,
            'provider': tts_meta.get('provider', 'tts'),
            'provider_meta': {k: v for k, v in tts_meta.items() if k != 'path'},
            'speech_prompt': (tts_meta.get('instruct') or instruct or '')[:500],
        }

    # Envelope / tone fallback (existing research generator)
    case_view = {**case, 'description': text, 'attachment_text': text}
    meta = render_voice_wav(case_view, dest.with_suffix('.wav'), rng, bundle_root=bundle_root)
    meta['provider'] = 'wav_synth_fallback'
    meta['transcript'] = text[:2000]
    return meta


def materialize_flow_media(
    case: dict[str, Any],
    media_dir: Path,
    rng: random.Random,
    *,
    bundle_root: Path,
    prefer_comfy: bool = True,
) -> list[dict[str, Any]]:
    flow = case.get('request_flow') or {}
    events = flow.get('events') or []
    case_dir = media_dir / case['id']
    case_dir.mkdir(parents=True, exist_ok=True)
    files: list[dict[str, Any]] = []

    for event in events:
        kind = event.get('kind')
        seq = event.get('seq', 0)
        if kind == 'image':
            style = event.get('scan_style') or 'printed'
            dest = case_dir / f'{seq:02d}_{style}.png'
            files.append(
                _render_scan_for_event(
                    case,
                    event,
                    dest,
                    rng,
                    bundle_root=bundle_root,
                    prefer_comfy=prefer_comfy,
                )
            )
            event['media_path'] = files[-1]['path']
        elif kind == 'audio':
            dest = case_dir / f'{seq:02d}_voice.wav'
            files.append(
                _render_voice_for_event(case, event, dest, rng, bundle_root=bundle_root)
            )
            event['media_path'] = files[-1]['path']

    # Optional BSOD screenshot for workstation cases
    if case.get('archetype_key') == 'bsod' and rng.random() < 0.4:
        dest = case_dir / 'screenshot_bsod.png'
        files.append(render_bsod_screenshot(case, dest, rng, bundle_root=bundle_root))
        files[-1]['provider'] = 'pillow_local'

    # If flow had no media events but perturbation demands media
    if not files:
        pert = case.get('perturbation_type')
        if pert == 'attachment_image_printed':
            files.append(
                render_printed_form(case, case_dir / 'printed_form.png', rng, bundle_root=bundle_root)
            )
            files[-1]['provider'] = 'pillow_local'
        elif pert == 'attachment_image_handwritten':
            files.append(
                render_handwritten_note(case, case_dir / 'handwritten_note.png', rng, bundle_root=bundle_root)
            )
            files[-1]['provider'] = 'pillow_local'
        elif pert == 'attachment_voice':
            files.append(render_voice_wav(case, case_dir / 'voice_message.wav', rng, bundle_root=bundle_root))
            files[-1]['provider'] = 'wav_synth_fallback'

    return files


def build_lifelike_bundle(
    *,
    seed: int = 42,
    mode: str = 'enrich',  # enrich | generate
    variants_per_flow: int = 1,
    prefer_comfy: bool = True,
    max_cases: int | None = None,
    bundle_root: Path | None = None,
) -> dict[str, Any]:
    """
    Build impressive multi-channel dataset.

    mode=enrich  — attach flows + media to existing 360 research corpus
    mode=generate — new grid archetypes × flow templates
    """
    root = bundle_root or LIFELIKE_ROOT
    media_dir = root / 'media'
    cases_dir = root / 'cases'
    root.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    cases_dir.mkdir(parents=True, exist_ok=True)

    if mode == 'generate':
        cases = generate_lifelike_cases(seed=seed, variants_per_flow=variants_per_flow)
    else:
        cases = enrich_dataset_with_flows(seed=seed)

    if max_cases is not None:
        cases = cases[: max(1, max_cases)]

    comfy_online = prefer_comfy and is_comfy_available()
    providers_used: dict[str, int] = {}
    manifest_entries: list[dict[str, Any]] = []
    enriched: list[dict[str, Any]] = []
    total_media = 0

    for case in cases:
        rng = random.Random(seed + abs(hash(case['id'])) % 10_000)
        media_files = materialize_flow_media(
            case,
            media_dir,
            rng,
            bundle_root=root,
            prefer_comfy=comfy_online,
        )
        total_media += len(media_files)
        for f in media_files:
            providers_used[f.get('provider', 'unknown')] = providers_used.get(f.get('provider', 'unknown'), 0) + 1

        row = {
            **case,
            'media_files': media_files,
            'request_flow': case.get('request_flow'),
        }
        enriched.append(row)
        manifest_entries.append(
            {
                'case_id': case['id'],
                'perturbation_type': case.get('perturbation_type'),
                'archetype_key': case.get('archetype_key'),
                'period_date': case.get('period_date'),
                'flow_key': (case.get('request_flow') or {}).get('flow_key'),
                'channels': (case.get('request_flow') or {}).get('channel_sequence'),
                'persona': (case.get('request_flow') or {}).get('persona', {}).get('short'),
                'media_files': media_files,
                'expected_triage': {
                    'category': case.get('expected_category'),
                    'priority': case.get('expected_priority'),
                    'assigned_group': case.get('expected_assigned_group'),
                },
            }
        )

    (cases_dir / 'dataset_lifelike.json').write_text(
        json.dumps(enriched, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )
    manifest = {
        'generated_at': datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        'generator_version': GENERATOR_VERSION,
        'mode': mode,
        'seed': seed,
        'total_cases': len(enriched),
        'total_media_files': total_media,
        'media_coverage_pct': round(100.0 * sum(1 for e in enriched if e.get('media_files')) / max(1, len(enriched)), 1),
        'comfyui_online': comfy_online,
        'providers_used': providers_used,
        'entries': manifest_entries,
    }
    (root / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

    readme = f"""# Lifelike Service Desk Dataset

- version: `{GENERATOR_VERSION}`
- mode: `{mode}`
- cases: **{len(enriched)}**
- media files: **{total_media}**
- ComfyUI online during build: **{comfy_online}**
- providers: `{providers_used}`

## Document scans (OCR-correct Cyrillic)

1. Build grammatically correct RU form / note from case + persona.
2. Rasterize clean PNG (Times/Arial print; Inkfree/Segoe Print handwriting).
3. Apply scan look via ImageMagick (`lookslikepdf.ps1`-style) or Pillow fallback.
4. Pure Comfy T2I is **off by default** (`LIFELIKE_DOC_MODE=local`) so OCR ground truth stays valid.

## Channels
portal · email · voice · chat · walk-in · printed scan · handwritten note

## Rebuild
```bash
cd backend
pip install edge-tts   # quality RU neural TTS
# OCR-safe scans (default):
python -m app.research.lifelike.cli --mode generate --max-cases 20 --no-comfy
# or with edge-tts voices only:
python -m app.research.lifelike.cli --mode generate --max-cases 20
```

## Env
- `LIFELIKE_DOC_MODE` = `local` (default) | `hybrid` | `comfy`
- `IMAGEMAGICK_BIN` / magick on PATH (optional, preferred for lookslikepdf effects)
- `LIFELIKE_KEEP_CLEAN_DOCS=1` — keep `*_clean.png` intermediates
- `COMFYUI_URL` / `COMFYUI_WORKFLOW_JSON` — only for `LIFELIKE_DOC_MODE=comfy`
- `TTS_VOICE` (default ru-RU-SvetlanaNeural)
"""
    (root / 'README.md').write_text(readme, encoding='utf-8')

    return {
        'path': str(root),
        'total_cases': len(enriched),
        'total_media_files': total_media,
        'comfyui_online': comfy_online,
        'providers_used': providers_used,
        'manifest': str(root / 'manifest.json'),
        'dataset': str(cases_dir / 'dataset_lifelike.json'),
    }
