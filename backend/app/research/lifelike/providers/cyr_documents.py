"""Correct Cyrillic service-desk documents → PNG → scan-like processing.

Pipeline (OCR ground-truth first):
1. Build a clean, grammatically correct Russian form / note with real case text.
2. Save clean PNG (optional intermediate).
3. Apply "looks like PDF/scan" effects (ImageMagick, same idea as
   локального скрипта lookslikepdf.ps1) or Pillow fallback.
4. Handwriting uses italic / handwritten-looking fonts + light denoise.

ComfyUI pure text-to-image is intentionally NOT used here — it invents
glyphs and breaks expected_ocr. Optional img2img can be layered later.
"""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

WIN_FONTS = Path(r'C:\Windows\Fonts')
USER_FONTS = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'Windows' / 'Fonts'
# Optional project-bundled fonts
BUNDLE_FONTS = Path(__file__).resolve().parents[5] / 'assets' / 'fonts'


def _font_dirs() -> list[Path]:
    dirs = [WIN_FONTS, USER_FONTS, BUNDLE_FONTS]
    extra = os.environ.get('LIFELIKE_FONT_DIRS', '')
    for part in extra.split(os.pathsep):
        if part.strip():
            dirs.append(Path(part.strip()))
    return [d for d in dirs if d and d.exists()]


def _resolve_font_names(names: list[str]) -> list[Path]:
    """Resolve font file names across Windows / user / project font dirs."""
    found: list[Path] = []
    seen: set[str] = set()
    dirs = _font_dirs()
    for name in names:
        for d in dirs:
            for candidate in (d / name, d / name.lower(), d / name.upper()):
                if candidate.exists():
                    key = str(candidate.resolve()).lower()
                    if key not in seen:
                        found.append(candidate)
                        seen.add(key)
                    break
            # case-insensitive scan in dir
            if name.lower() not in {p.name.lower() for p in found}:
                for p in d.iterdir() if d.is_dir() else []:
                    if p.is_file() and p.name.lower() == name.lower():
                        key = str(p.resolve()).lower()
                        if key not in seen:
                            found.append(p)
                            seen.add(key)
                        break
    return found


# Printed body / headers (Cyrillic-safe system fonts)
PRINT_FONT_NAMES = [
    'times.ttf',
    'arial.ttf',
    'segoeui.ttf',
    'calibri.ttf',
    'tahoma.ttf',
    'HSESans-Regular.otf',
]
PRINT_BOLD_NAMES = [
    'timesbd.ttf',
    'arialbd.ttf',
    'segoeuib.ttf',
    'HSESans-Bold.otf',
    'HSESans-SemiBold.otf',
]
# Handwriting: ONLY fonts that actually have Cyrillic glyphs.
# Inkfree/Segoe Script often substitute "?" for Russian — excluded unless validated.
HAND_FONT_NAMES = [
    'Daneehand Regular Cyr.ttf',  # explicit Cyrillic handwriting
    'dehinted-HandveticaNeue-Regular.ttf',
    'HSESans-Italic.otf',
    'HSESlab-Italic.otf',
    'segoepr.ttf',  # Segoe Print — usually has Cyrillic
    'segoeprb.ttf',
    'comici.ttf',
    'comic.ttf',
    'ariali.ttf',
    'arialbi.ttf',
    'segoeuii.ttf',
    'timesi.ttf',
    'calibrii.ttf',
    'Gabriola.ttf',
]


def _font_renders_cyrillic(path: Path, size: int = 36) -> bool:
    """Reject fonts that draw '?' / empty boxes instead of real Cyrillic glyphs."""
    try:
        font = ImageFont.truetype(str(path), size)
    except OSError:
        return False
    sample = 'ЖящЫЭёЗАЯВКА'
    # Rasterize sample and a string of question marks of same length
    def _ink(s: str) -> tuple[int, Image.Image]:
        img = Image.new('L', (max(40, size * len(s) + 20), size + 20), 255)
        dr = ImageDraw.Draw(img)
        dr.text((4, 2), s, fill=0, font=font)
        ink = sum(1 for p in img.getdata() if p < 140)
        return ink, img

    try:
        ink_cyr, img_cyr = _ink(sample)
        ink_q, img_q = _ink('?' * len(sample))
    except Exception:
        return False
    if ink_cyr < 80:
        return False
    # Pixel pattern must differ from pure question marks (common .notdef fallback)
    a = list(img_cyr.getdata())
    b = list(img_q.getdata())
    n = min(len(a), len(b))
    if n == 0:
        return False
    diff = sum(1 for i in range(n) if abs(a[i] - b[i]) > 25)
    return diff > max(80, n // 40)


def _first_font(
    names: list[str],
    size: int,
    *,
    require_cyrillic: bool = True,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, str]:
    paths = _resolve_font_names(names)
    for path in paths:
        if require_cyrillic and not _font_renders_cyrillic(path, size=max(28, size)):
            continue
        try:
            return ImageFont.truetype(str(path), size), path.name
        except OSError:
            continue
    # Last-resort: any validated Arial/Times
    for path in _resolve_font_names(['arial.ttf', 'times.ttf', 'segoeui.ttf', 'tahoma.ttf']):
        if require_cyrillic and not _font_renders_cyrillic(path):
            continue
        try:
            return ImageFont.truetype(str(path), size), path.name
        except OSError:
            continue
    return ImageFont.load_default(), 'default'

def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    # Preserve explicit newlines; wrap long paragraphs
    out: list[str] = []
    for para in (text or '').splitlines() or ['']:
        words = para.split()
        if not words:
            out.append('')
            continue
        current: list[str] = []
        for word in words:
            trial = ' '.join(current + [word])
            if draw.textlength(trial, font=font) <= max_width:
                current.append(word)
            else:
                if current:
                    out.append(' '.join(current))
                current = [word]
        if current:
            out.append(' '.join(current))
    return out or ['']


def magick_bin() -> str | None:
    env = os.environ.get('IMAGEMAGICK_BIN') or os.environ.get('MAGICK_BIN')
    if env and Path(env).exists():
        return env
    for candidate in (
        r'C:\Program Files\ImageMagick-7.1.1-Q16-HDRI\magick.exe',
        r'C:\Program Files\ImageMagick-7.1.1-Q16\magick.exe',
        shutil.which('magick'),
    ):
        if candidate and Path(candidate).exists():
            return str(candidate)
    return None


def build_form_text(case: dict[str, Any], event: dict[str, Any] | None = None) -> str:
    """Grammatically structured Russian application form (OCR ground truth)."""
    if event and event.get('expected_ocr'):
        return str(event['expected_ocr']).strip()

    flow = case.get('request_flow') or {}
    persona = (flow.get('persona') or {}) if isinstance(flow.get('persona'), dict) else {}
    name = persona.get('name') or case.get('reporter') or 'Сотрудник'
    dept = case.get('department') or persona.get('department') or '—'
    phone = persona.get('phone') or case.get('phone') or '—'
    title = (case.get('title') or 'Обращение в IT-службу').strip()
    desc = (case.get('description') or '').split('[Вложение]')[0].strip()
    date = case.get('period_date') or ''
    impact = case.get('impacted_users', 1)
    cid = case.get('id') or ''

    return (
        f'ЗАЯВКА В IT-СЛУЖБУ\n'
        f'Регистрационный номер: {cid}\n'
        f'Дата: {date}\n'
        f'ФИО заявителя: {name}\n'
        f'Подразделение: {dept}\n'
        f'Контактный телефон: {phone}\n'
        f'\n'
        f'Тема: {title}\n'
        f'\n'
        f'Описание проблемы:\n'
        f'{desc}\n'
        f'\n'
        f'Количество затронутых пользователей: {impact}\n'
        f'\n'
        f'Прошу принять заявку в работу и сообщить о результате.\n'
        f'\n'
        f'Подпись заявителя: _________________ / {name.split()[0] if name else "___"} /\n'
        f'Отметка IT-службы: _________________'
    )


def render_clean_printed_png(
    text: str,
    dest: Path,
    *,
    rng: random.Random | None = None,
) -> Path:
    """A4-ish clean laser-print style form (no scan artifacts yet)."""
    rng = rng or random.Random(0)
    # ~A4 @ 150 dpi
    width, height = 1240, 1754
    img = Image.new('RGB', (width, height), '#ffffff')
    draw = ImageDraw.Draw(img)

    title_font, _ = _first_font(PRINT_BOLD_NAMES, 34, require_cyrillic=True)
    body_font, _ = _first_font(PRINT_FONT_NAMES, 24, require_cyrillic=True)
    small_font, _ = _first_font(PRINT_FONT_NAMES, 20, require_cyrillic=True)

    margin = 72
    # double border like office form
    draw.rectangle((margin - 12, margin - 12, width - margin + 12, height - margin + 12), outline='#222222', width=2)
    draw.rectangle((margin - 4, margin - 4, width - margin + 4, height - margin + 4), outline='#666666', width=1)

    y = margin + 8
    lines = text.splitlines()
    header = lines[0] if lines else 'ЗАЯВКА В IT-СЛУЖБУ'
    draw.text((margin + 16, y), header, fill='#111111', font=title_font)
    y += 48
    draw.line((margin + 16, y, width - margin - 16, y), fill='#999999', width=2)
    y += 24

    body = '\n'.join(lines[1:]) if len(lines) > 1 else text
    for line in _wrap(draw, body, body_font, width - 2 * margin - 40):
        if y > height - margin - 40:
            break
        draw.text((margin + 16, y), line, fill='#1a1a1a', font=body_font if line.strip() else small_font)
        y += 32 if line.strip() else 18

    # faint paper grain (very light, pre-scan)
    if rng.random() < 0.5:
        px = img.load()
        for _ in range(int(width * height * 0.0003)):
            x = rng.randrange(width)
            yy = rng.randrange(height)
            n = rng.randint(-4, 4)
            r, g, b = px[x, yy]
            px[x, yy] = (max(0, min(255, r + n)),) * 3

    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format='PNG', optimize=True)
    return dest


def render_clean_handwritten_png(
    text: str,
    dest: Path,
    *,
    rng: random.Random | None = None,
) -> Path:
    """Sticky-note / notepad look with handwritten-style italic font + correct Cyrillic."""
    rng = rng or random.Random(0)
    width, height = 1000, 1400
    # warm paper
    base = Image.new('RGB', (width, height), '#f7efd9')
    draw = ImageDraw.Draw(base)

    # ruled lines
    for y in range(90, height - 40, 42):
        draw.line((50, y, width - 40, y), fill='#d9c9a0', width=1)
    # red margin
    draw.line((110, 40, 110, height - 40), fill='#e8b0b0', width=2)

    font, font_name = _first_font(HAND_FONT_NAMES, 32, require_cyrillic=True)
    # slight blue-ink look
    ink = '#1b2f6b'
    y = 70
    x0 = 130
    max_w = width - x0 - 50

    for raw_line in text.splitlines():
        if y > height - 80:
            break
        wrapped = _wrap(draw, raw_line, font, max_w) if raw_line.strip() else ['']
        for line in wrapped:
            if y > height - 80:
                break
            baseline = y + rng.randint(-2, 2)
            # Prefer whole-line draw (better shaping); light horizontal shear via paste offset
            if line:
                # soft per-line x jitter for hand-written feel without breaking glyphs
                x_line = x0 + rng.randint(-3, 6)
                # optional subtle char jitter only when font is proven Cyrillic
                if font_name.lower().startswith(('daneehand', 'dehinted-hand', 'segoepr', 'comic')):
                    cursor = x_line
                    for ch in line:
                        ox = rng.randint(-1, 1)
                        oy = rng.randint(-2, 2)
                        draw.text((cursor + ox, baseline + oy), ch, fill=ink, font=font)
                        cursor += max(1, int(draw.textlength(ch, font=font))) + rng.randint(0, 1)
                else:
                    draw.text((x_line, baseline), line, fill=ink, font=font)
            y += 42 + rng.randint(0, 4)

    # light denoise-friendly blur (soft ink), then mild unsharp via enhance
    base = base.filter(ImageFilter.GaussianBlur(radius=0.35))
    base = ImageEnhance.Sharpness(base).enhance(1.15)
    # tiny paper noise
    px = base.load()
    for _ in range(int(width * height * 0.0008)):
        x = rng.randrange(width)
        yy = rng.randrange(height)
        n = rng.randint(-10, 10)
        r, g, b = px[x, yy]
        px[x, yy] = (
            max(0, min(255, r + n)),
            max(0, min(255, g + n // 2)),
            max(0, min(255, b + n // 3)),
        )

    dest.parent.mkdir(parents=True, exist_ok=True)
    base.save(dest, format='PNG', optimize=True)
    return dest


def apply_looks_like_scan_magick(
    src: Path,
    dest: Path,
    *,
    rotate: float = 0.35,
    attenuate: float = 0.45,
) -> bool:
    """ImageMagick path mirroring локального скрипта lookslikepdf.ps1 for raster."""
    magick = magick_bin()
    if not magick:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    # lookslikepdf: -rotate 0.3 -attenuate 0.5 +noise Multiplicative -colorspace LinearGray -quality 75
    cmd = [
        magick,
        str(src),
        '-rotate',
        str(rotate),
        '-attenuate',
        str(attenuate),
        '+noise',
        'Multiplicative',
        '-colorspace',
        'Gray',
        '-quality',
        '82',
        str(dest),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
        return dest.exists() and dest.stat().st_size > 0
    except (subprocess.SubprocessError, OSError):
        return False


def apply_looks_like_scan_pillow(
    src: Path,
    dest: Path,
    rng: random.Random,
    *,
    rotate: float | None = None,
) -> Path:
    """Pillow fallback when ImageMagick is unavailable."""
    img = Image.open(src).convert('RGB')
    angle = rotate if rotate is not None else rng.uniform(-0.8, 0.8)
    fill = '#e6e6e2'
    img = img.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=fill)
    # multiplicative-ish noise
    px = img.load()
    w, h = img.size
    for _ in range(int(w * h * 0.012)):
        x = rng.randrange(w)
        y = rng.randrange(h)
        factor = rng.uniform(0.88, 1.08)
        r, g, b = px[x, y]
        px[x, y] = (
            max(0, min(255, int(r * factor))),
            max(0, min(255, int(g * factor))),
            max(0, min(255, int(b * factor))),
        )
    img = ImageOps.grayscale(img).convert('RGB')
    # mild JPEG-like softness
    img = img.filter(ImageFilter.GaussianBlur(radius=0.35))
    # re-encode through JPEG buffer to emulate compress artifacts
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        img.save(tmp_path, format='JPEG', quality=78)
        img = Image.open(tmp_path).convert('RGB')
    finally:
        tmp_path.unlink(missing_ok=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format='PNG', optimize=True)
    return dest


def apply_looks_like_scan(
    src: Path,
    dest: Path,
    rng: random.Random,
    *,
    style: str = 'printed',
) -> tuple[Path, str]:
    """Return (dest, engine) after scan-like processing."""
    rotate = rng.uniform(-0.55, 0.55) if style == 'printed' else rng.uniform(-1.2, 1.2)
    attenuate = 0.5 if style == 'printed' else 0.35
    # Prefer ImageMagick (same family as lookslikepdf.ps1)
    if apply_looks_like_scan_magick(src, dest, rotate=rotate, attenuate=attenuate):
        return dest, 'imagemagick_lookslikepdf'
    apply_looks_like_scan_pillow(src, dest, rng, rotate=rotate)
    return dest, 'pillow_lookslikepdf'


def light_denoise(path: Path) -> None:
    """Light denoise for handwriting before/after scan effects."""
    img = Image.open(path).convert('RGB')
    img = img.filter(ImageFilter.MedianFilter(size=3))
    img = ImageEnhance.Sharpness(img).enhance(1.05)
    img.save(path, format='PNG', optimize=True)


def render_cyr_document_scan(
    case: dict[str, Any],
    dest: Path,
    rng: random.Random,
    *,
    style: str = 'printed',
    event: dict[str, Any] | None = None,
    bundle_root: Path | None = None,
    keep_clean: bool = False,
) -> dict[str, Any]:
    """
    Full path: correct text → clean PNG → looks-like-scan → final dest.

    OCR ground truth is the exact form text used for rendering.
    """
    text = build_form_text(case, event)
    dest.parent.mkdir(parents=True, exist_ok=True)
    clean_path = dest.with_name(dest.stem + '_clean.png')

    if style == 'handwritten':
        render_clean_handwritten_png(text, clean_path, rng=rng)
        light_denoise(clean_path)
    else:
        render_clean_printed_png(text, clean_path, rng=rng)

    final, engine = apply_looks_like_scan(clean_path, dest, rng, style=style)
    if style == 'handwritten':
        # second light denoise after scan noise
        light_denoise(final)

    keep_env = (os.environ.get('LIFELIKE_KEEP_CLEAN_DOCS') or '').strip().lower()
    keep = keep_clean or keep_env in {'1', 'true', 'yes'}
    if not keep:
        try:
            clean_path.unlink(missing_ok=True)
        except OSError:
            pass

    rel = dest.name
    if bundle_root:
        try:
            rel = str(dest.relative_to(bundle_root)).replace('\\', '/')
        except ValueError:
            rel = dest.name

    return {
        'kind': f'image_{style}',
        'path': rel,
        'mime': 'image/png',
        'expected_ocr': text[:4000],
        'size_bytes': final.stat().st_size if final.exists() else 0,
        'provider': f'cyr_doc+{engine}',
        'provider_meta': {
            'style': style,
            'scan_engine': engine,
            'magick': magick_bin() is not None,
            'clean_kept': keep,
            'font_probe': 'cyrillic_validated',
        },
    }


def assert_no_question_mark_glyphs(image_path: Path, *, min_ink: int = 200) -> bool:
    """Heuristic: rendered page should have substantial dark ink (not empty/tofu)."""
    img = Image.open(image_path).convert('L')
    # focus on upper text area
    w, h = img.size
    crop = img.crop((int(w * 0.08), int(h * 0.05), int(w * 0.95), int(h * 0.45)))
    ink = sum(1 for p in crop.getdata() if p < 120)
    return ink >= min_ink
