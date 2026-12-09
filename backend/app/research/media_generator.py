"""Synthetic live media generator: scans, handwriting, screenshots, voice."""

from __future__ import annotations

import argparse
import json
import math
import random
import struct
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.research.generator import load_dataset

GENERATOR_VERSION = '1.0'
BUNDLE_ROOT = Path(__file__).resolve().parents[3] / 'artifacts' / 'synthetic_live_dataset'
SAMPLES_COLLAGE = Path(__file__).resolve().parents[3] / 'artifacts' / 'synthetic_media' / 'samples_collage.jpg'

FONT_REG = Path(r'C:\Windows\Fonts\arial.ttf')
FONT_BOLD = Path(r'C:\Windows\Fonts\arialbd.ttf')


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = FONT_BOLD if bold else FONT_REG
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current: list[str] = []
    for word in words:
        trial = ' '.join(current + [word])
        if draw.textlength(trial, font=font) <= max_width:
            current.append(word)
        else:
            if current:
                lines.append(' '.join(current))
            current = [word]
    if current:
        lines.append(' '.join(current))
    return lines or [text[:80]]


def _add_scan_noise(image: Image.Image, rng: random.Random) -> Image.Image:
    pixels = image.load()
    width, height = image.size
    for _ in range(int(width * height * 0.002)):
        x = rng.randrange(width)
        y = rng.randrange(height)
        noise = rng.randint(-18, 18)
        r, g, b = pixels[x, y][:3]
        pixels[x, y] = (
            max(0, min(255, r + noise)),
            max(0, min(255, g + noise)),
            max(0, min(255, b + noise)),
        )
    if rng.random() < 0.7:
        image = image.filter(ImageFilter.GaussianBlur(radius=0.4))
    return image


def _relative_media_path(dest: Path, bundle_root: Path) -> str:
    try:
        return str(dest.relative_to(bundle_root)).replace('\\', '/')
    except ValueError:
        return dest.name


def render_printed_form(
    case: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path | None = None,
) -> dict[str, Any]:
    width, height = 1240, 1754
    image = Image.new('RGB', (width, height), '#f4f4f0')
    draw = ImageDraw.Draw(image)

    title_font = _load_font(36, bold=True)
    body_font = _load_font(28)
    small_font = _load_font(22)

    draw.rectangle((60, 60, width - 60, height - 60), outline='#888888', width=2)
    draw.text((90, 90), 'ЗАЯВКА В IT-СЛУЖБУ', fill='#1a1a1a', font=title_font)
    draw.line((90, 150, width - 90, 150), fill='#cccccc', width=2)

    meta_lines = [
        f'Номер: {case["id"]}',
        f'Дата: {case.get("period_date", "2026-03-12")}',
        f'Заявитель: {case.get("reporter", "Сотрудник")}',
        f'Подразделение: {case.get("department", "—")}',
        f'Затронуто пользователей: {case.get("impacted_users", 1)}',
    ]
    y = 180
    for line in meta_lines:
        draw.text((90, y), line, fill='#333333', font=small_font)
        y += 38

    draw.text((90, y + 20), 'Описание проблемы:', fill='#1a1a1a', font=body_font)
    y += 70
    description = case.get('title', '') + '. ' + case.get('description', '').split('\n')[0]
    for line in _wrap_text(draw, description[:500], body_font, width - 180):
        draw.text((90, y), line, fill='#222222', font=body_font)
        y += 40

    draw.text((90, height - 160), 'Подпись: ___________________', fill='#333333', font=small_font)
    draw.text((90, height - 110), 'Печать отдела: [      ]', fill='#666666', font=small_font)

    angle = rng.uniform(-1.5, 1.5)
    image = image.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor='#e8e8e4')
    image = _add_scan_noise(image, rng)

    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, format='PNG', optimize=True)

    expected_ocr = (
        f'ЗАЯВКА В IT-СЛУЖБУ. {case.get("title", "")}. '
        f'{case.get("description", "").split("[Вложение]")[0].strip()[:300]}'
    )
    root = bundle_root or BUNDLE_ROOT
    return {
        'kind': 'image_printed',
        'path': _relative_media_path(dest, root),
        'mime': 'image/png',
        'expected_ocr': expected_ocr.strip(),
        'size_bytes': dest.stat().st_size,
    }


def _draw_handwritten_line(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    font: ImageFont.ImageFont,
    rng: random.Random,
    color: str = '#1a2a5a',
) -> int:
    cursor = x
    baseline = y
    for char in text:
        offset_x = rng.randint(-2, 2)
        offset_y = rng.randint(-3, 3)
        draw.text((cursor + offset_x, baseline + offset_y), char, fill=color, font=font)
        cursor += int(draw.textlength(char, font=font)) + rng.randint(0, 2)
    return baseline + 48


def render_handwritten_note(
    case: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path | None = None,
) -> dict[str, Any]:
    width, height = 800, 600
    paper = Image.new('RGB', (width, height), '#f5e6c8')
    draw = ImageDraw.Draw(paper)

    for _ in range(40):
        x1, y1 = rng.randint(0, width), rng.randint(0, height)
        x2, y2 = x1 + rng.randint(-30, 30), y1 + rng.randint(-30, 30)
        draw.line((x1, y1, x2, y2), fill='#e8d4a8', width=1)

    font = _load_font(32)
    lines = [
        case.get('title', 'принтер не работает')[:45],
        'срочно!!! линия 2 стоит',
        f'отдел: {case.get("department", "склад")[:20]}',
    ]
    y = 80
    for line in lines:
        y = _draw_handwritten_line(draw, line, 60, y, font, rng)

    paper = paper.filter(ImageFilter.GaussianBlur(radius=0.3))
    paper = _add_scan_noise(paper, rng)
    dest.parent.mkdir(parents=True, exist_ok=True)
    paper.save(dest, format='PNG', optimize=True)

    expected = f'{lines[0]}. {lines[1]}. {lines[2]}'
    root = bundle_root or BUNDLE_ROOT
    return {
        'kind': 'image_handwritten',
        'path': _relative_media_path(dest, root),
        'mime': 'image/png',
        'expected_ocr': expected,
        'size_bytes': dest.stat().st_size,
    }


def render_bsod_screenshot(
    case: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path | None = None,
) -> dict[str, Any]:
    width, height = 1280, 720
    image = Image.new('RGB', (width, height), '#0078d7')
    draw = ImageDraw.Draw(image)
    font = _load_font(28)
    small = _load_font(20)

    draw.text((80, 120), ':(', fill='#ffffff', font=_load_font(120))
    lines = [
        'Ваш компьютер столкнулся с проблемой и нуждается в перезагрузке.',
        'STOP CODE: SYSTEM_THREAD_EXCEPTION_NOT_HANDLED',
        f'Case: {case.get("id", "bsod")}',
        '0x0000007E · nvlddmkm.sys',
    ]
    y = 280
    for line in lines:
        draw.text((80, y), line, fill='#ffffff', font=font if y < 360 else small)
        y += 44

    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, format='PNG', optimize=True)
    root = bundle_root or BUNDLE_ROOT
    return {
        'kind': 'screenshot_error',
        'path': _relative_media_path(dest, root),
        'mime': 'image/png',
        'expected_ocr': ' '.join(lines),
        'size_bytes': dest.stat().st_size,
    }


def render_voice_wav(
    case: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path | None = None,
) -> dict[str, Any]:
    sample_rate = 16000
    duration = rng.uniform(3.5, 7.0)
    n_samples = int(sample_rate * duration)
    transcript = (
        case.get('attachment_text')
        or case.get('description', '').split('\n')[0][:200]
        or 'Голосовое обращение в службу поддержки'
    )

    samples: list[int] = []
    for i in range(n_samples):
        t = i / sample_rate
        envelope = math.sin(math.pi * t / duration) ** 0.5
        freq = 180 + 40 * math.sin(2 * math.pi * 2.5 * t)
        value = envelope * (
            0.6 * math.sin(2 * math.pi * freq * t)
            + 0.2 * math.sin(2 * math.pi * (freq * 1.5) * t)
            + 0.05 * rng.uniform(-1, 1)
        )
        samples.append(int(max(-32767, min(32767, value * 12000))))

    dest.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dest), 'w') as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(struct.pack(f'<{len(samples)}h', *samples))

    root = bundle_root or BUNDLE_ROOT
    return {
        'kind': 'voice_message',
        'path': _relative_media_path(dest, root),
        'mime': 'audio/wav',
        'transcript': transcript.replace('[Вложение]:', '').strip(),
        'duration_sec': round(duration, 2),
        'sample_rate': sample_rate,
        'size_bytes': dest.stat().st_size,
    }


def render_receipt_scan(
    case: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    bundle_root: Path | None = None,
) -> dict[str, Any]:
    width, height = 900, 1200
    image = Image.new('RGB', (width, height), '#fafafa')
    draw = ImageDraw.Draw(image)
    font = _load_font(24)
    bold = _load_font(26, bold=True)

    draw.rectangle((40, 40, width - 40, height - 40), outline='#999999', width=2)
    draw.text((60, 60), 'СЛУЖЕБНАЯ ЗАПИСКА', fill='#111111', font=bold)
    rows = [
        ('Заявитель', case.get('reporter', '—')),
        ('Отдел', case.get('department', '—')),
        ('Тема', case.get('title', '—')[:60]),
        ('Обоснование', case.get('description', '')[:120]),
    ]
    y = 130
    for label, value in rows:
        draw.text((60, y), f'{label}:', fill='#444444', font=font)
        draw.text((60, y + 32), value, fill='#222222', font=font)
        y += 90

    image = _add_scan_noise(image, rng)
    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, format='PNG', optimize=True)
    root = bundle_root or BUNDLE_ROOT
    return {
        'kind': 'receipt_scan',
        'path': _relative_media_path(dest, root),
        'mime': 'image/png',
        'expected_ocr': ' '.join(f'{k} {v}' for k, v in rows),
        'size_bytes': dest.stat().st_size,
    }


def _media_for_case(
    case: dict[str, Any],
    media_dir: Path,
    rng: random.Random,
    *,
    bundle_root: Path,
) -> list[dict[str, Any]]:
    case_id = case['id']
    case_media_dir = media_dir / case_id
    files: list[dict[str, Any]] = []
    perturbation = case.get('perturbation_type', 'baseline')
    archetype = case.get('archetype_key', '')

    if perturbation == 'attachment_image_printed':
        files.append(
            render_printed_form(case, case_media_dir / 'printed_form.png', rng, bundle_root=bundle_root)
        )
    elif perturbation == 'attachment_image_handwritten':
        files.append(
            render_handwritten_note(case, case_media_dir / 'handwritten_note.png', rng, bundle_root=bundle_root)
        )
    elif perturbation == 'attachment_voice':
        files.append(
            render_voice_wav(case, case_media_dir / 'voice_message.wav', rng, bundle_root=bundle_root)
        )

    if archetype == 'bsod' and perturbation == 'baseline' and rng.random() < 0.35:
        files.append(
            render_bsod_screenshot(case, case_media_dir / 'screenshot_bsod.png', rng, bundle_root=bundle_root)
        )
    if archetype in {'audit_access', 'shared_folder'} and perturbation == 'baseline' and rng.random() < 0.25:
        files.append(
            render_receipt_scan(case, case_media_dir / 'receipt_scan.png', rng, bundle_root=bundle_root)
        )

    return files


def _build_collage(sample_paths: list[Path], dest: Path) -> None:
    labels = ['Печатный скан', 'Рукопись', 'BSOD', 'Голос (WAV)']
    cell_w, cell_h = 420, 320
    collage = Image.new('RGB', (cell_w * 2, cell_h * 2), '#0f1419')
    draw = ImageDraw.Draw(collage)
    font = _load_font(18, bold=True)

    for index, path in enumerate(sample_paths[:4]):
        col, row = index % 2, index // 2
        x, y = col * cell_w, row * cell_h
        draw.rectangle((x + 8, y + 8, x + cell_w - 8, y + cell_h - 8), outline='#2dd4bf', width=2)
        if path.suffix.lower() == '.wav':
            preview = Image.new('RGB', (cell_w - 40, cell_h - 70), '#1a2332')
            pdraw = ImageDraw.Draw(preview)
            pdraw.text((30, 80), '~~~ voice ~~~', fill='#2dd4bf', font=_load_font(24))
            pdraw.text((20, 140), path.name, fill='#94a3b8', font=_load_font(14))
        else:
            preview = Image.open(path).convert('RGB')
            preview.thumbnail((cell_w - 40, cell_h - 70))
        px = x + (cell_w - preview.width) // 2
        py = y + 36 + (cell_h - 70 - preview.height) // 2
        collage.paste(preview, (px, py))
        draw.text((x + 16, y + 12), labels[index] if index < len(labels) else path.stem, fill='#e2e8f0', font=font)

    dest.parent.mkdir(parents=True, exist_ok=True)
    collage.save(dest, format='JPEG', quality=92)


def build_synthetic_live_bundle(
    *,
    seed: int = 42,
    bundle_root: Path | None = None,
    dataset: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    root = bundle_root or BUNDLE_ROOT
    media_dir = root / 'media'
    cases_dir = root / 'cases'
    root.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    cases_dir.mkdir(parents=True, exist_ok=True)

    cases = dataset or load_dataset()
    manifest_entries: list[dict[str, Any]] = []
    enriched_cases: list[dict[str, Any]] = []
    total_media = 0
    collage_samples: list[Path] = []

    for case in cases:
        rng = random.Random(seed + hash(case['id']) % 10_000)
        media_files = _media_for_case(case, media_dir, rng, bundle_root=root)
        total_media += len(media_files)

        enriched = {**case, 'media_files': media_files}
        enriched_cases.append(enriched)

        manifest_entries.append(
            {
                'case_id': case['id'],
                'perturbation_type': case.get('perturbation_type'),
                'archetype_key': case.get('archetype_key'),
                'period_date': case.get('period_date'),
                'media_files': media_files,
                'expected_triage': {
                    'category': case.get('expected_category'),
                    'priority': case.get('expected_priority'),
                    'assigned_group': case.get('expected_assigned_group'),
                },
            }
        )

        for mf in media_files:
            full = root / mf['path']
            if full.exists() and len(collage_samples) < 4:
                collage_samples.append(full)

    manifest = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'generator_version': GENERATOR_VERSION,
        'seed': seed,
        'total_cases': len(cases),
        'total_media_files': total_media,
        'media_coverage_pct': round(100 * sum(1 for e in manifest_entries if e['media_files']) / max(len(cases), 1), 1),
        'entries': manifest_entries,
    }

    (root / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    (cases_dir / 'dataset_enriched.json').write_text(
        json.dumps(enriched_cases, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )

    readme = f"""# Synthetic Live Dataset

Синтетический «живой» корпус: {len(cases)} кейсов, {total_media} медиа-файлов.

## Воспроизведение
```bash
cd backend
python -m app.research.media_generator --seed {seed}
```

## Состав
- `manifest.json` — пути, expected_ocr, transcript
- `cases/dataset_enriched.json` — кейсы + media_files
- `media/{{case_id}}/` — PNG, WAV

Seed: {seed}
"""
    (root / 'README.md').write_text(readme, encoding='utf-8')

    if collage_samples:
        _build_collage(collage_samples, SAMPLES_COLLAGE)

    return {
        'bundle_path': str(root),
        'total_cases': len(cases),
        'media_files': total_media,
        'media_coverage_pct': manifest['media_coverage_pct'],
        'collage_path': str(SAMPLES_COLLAGE) if collage_samples else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description='Build synthetic live media bundle')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    result = build_synthetic_live_bundle(seed=args.seed)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()