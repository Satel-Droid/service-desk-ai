"""CLI: python -m app.research.lifelike.cli --mode generate|enrich"""

from __future__ import annotations

import argparse
import json

from app.research.lifelike.pipeline import build_lifelike_bundle
from app.research.lifelike.providers.comfyui import is_comfy_available
from app.research.lifelike.providers.tts import tts_voice


def main() -> None:
    parser = argparse.ArgumentParser(description='Lifelike multi-channel service desk dataset builder')
    parser.add_argument('--mode', choices=['enrich', 'generate'], default='generate')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--variants', type=int, default=1, help='variants per flow (generate mode)')
    parser.add_argument('--max-cases', type=int, default=None, help='limit cases (demo/quick)')
    parser.add_argument(
        '--no-comfy',
        action='store_true',
        help='do not use ComfyUI (doc scans stay OCR-safe local by default anyway)',
    )
    parser.add_argument(
        '--doc-mode',
        choices=['local', 'hybrid', 'comfy'],
        default=None,
        help='document scans: local=Cyrillic+lookslikepdf (default), comfy=pure T2I, hybrid=local',
    )
    args = parser.parse_args()

    import os

    if args.doc_mode:
        os.environ['LIFELIKE_DOC_MODE'] = args.doc_mode

    print(
        json.dumps(
            {
                'comfyui_available': is_comfy_available(),
                'tts_voice': tts_voice(),
                'mode': args.mode,
                'doc_mode': os.environ.get('LIFELIKE_DOC_MODE', 'local'),
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    result = build_lifelike_bundle(
        seed=args.seed,
        mode=args.mode,
        variants_per_flow=args.variants,
        prefer_comfy=not args.no_comfy,
        max_cases=args.max_cases,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
