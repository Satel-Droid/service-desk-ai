"""Извлечение текста из вложений заявки.

При загрузке (``extract_on_upload``) извлекается только «лёгкий» текст: txt/log/md/csv/json,
PDF (простые текстовые потоки), DOCX/XLSX/PPTX (OpenXML). Тяжёлые операции — OCR
изображений и распознавание речи — выполняются по кнопке оператора «Преобразовать»
(``convert_attachment_to_ticket_fields``) и превращают вложение в шаблон заявки.
Если OCR/STT недоступны и ``MEDIA_DEMO_FALLBACK=true``, используется демо-заглушка.
"""
from __future__ import annotations

import base64
import io
import logging
import os
import re
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

logger = logging.getLogger(__name__)

TEXT_LIKE_SUFFIXES = {'.txt', '.log', '.md', '.csv', '.json'}
IMAGE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp'}
AUDIO_SUFFIXES = {'.wav', '.mp3', '.ogg', '.m4a', '.webm'}

# Real media recognition via apinet / local Tesseract. Demo canned text is last resort only.
ALLOW_DEMO_FALLBACK = os.getenv('MEDIA_DEMO_FALLBACK', 'false').strip().lower() in {
    '1',
    'true',
    'yes',
    'on',
}
STT_TIMEOUT_SECONDS = float(os.getenv('STT_TIMEOUT_SECONDS', '240'))
OCR_VISION_TIMEOUT_SECONDS = float(os.getenv('OCR_VISION_TIMEOUT_SECONDS', '120'))
STT_MODELS = [
    m.strip()
    for m in os.getenv('STT_MODELS', 'whisper-1,gpt-4o-mini-transcribe,gpt-4o-transcribe').split(',')
    if m.strip()
]


def _normalize_text(value: str, *, limit: int = 6000) -> str:
    return re.sub(r'\s+', ' ', value or '').strip()[:limit]


def _decode_text_bytes(content: bytes) -> str:
    for encoding in ('utf-8', 'utf-16', 'cp1251', 'latin-1'):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode('utf-8', errors='ignore')


def _decode_pdf_literal(value: bytes) -> str:
    payload = bytearray()
    index = 0
    while index < len(value):
        char = value[index]
        if char != 0x5C:
            payload.append(char)
            index += 1
            continue

        index += 1
        if index >= len(value):
            break

        escaped = value[index]
        escape_map = {
            ord('n'): b'\n',
            ord('r'): b'\r',
            ord('t'): b'\t',
            ord('b'): b'\b',
            ord('f'): b'\f',
            ord('('): b'(',
            ord(')'): b')',
            ord('\\'): b'\\',
        }
        if escaped in escape_map:
            payload.extend(escape_map[escaped])
            index += 1
            continue

        if 48 <= escaped <= 55:
            digits = bytes([escaped])
            index += 1
            for _ in range(2):
                if index < len(value) and 48 <= value[index] <= 55:
                    digits += bytes([value[index]])
                    index += 1
                else:
                    break
            payload.append(int(digits, 8))
            continue

        payload.append(escaped)
        index += 1

    return payload.decode('utf-8', errors='ignore') or payload.decode('latin-1', errors='ignore')


def _inflate_pdf_streams(content: bytes) -> list[bytes]:
    streams: list[bytes] = []
    for match in re.finditer(rb'(<<.*?>>)?\s*stream\r?\n(.*?)\r?\nendstream', content, flags=re.DOTALL):
        dictionary = match.group(1) or b''
        payload = match.group(2)
        if b'/FlateDecode' not in dictionary:
            streams.append(payload)
            continue
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                streams.append(zlib.decompress(payload, wbits))
                break
            except zlib.error:
                continue
        else:
            streams.append(payload)
    return streams


def _extract_pdf_text(content: bytes) -> str:
    fragments: list[str] = []
    payloads = _inflate_pdf_streams(content) or [content]
    for payload in payloads:
        for match in re.finditer(rb'\((?:\\.|[^\\)])*?\)\s*Tj', payload, flags=re.DOTALL):
            literal = match.group(0).rsplit(b')', 1)[0][1:]
            decoded = _decode_pdf_literal(literal)
            if decoded.strip():
                fragments.append(decoded)

        for match in re.finditer(rb'\[(.*?)\]\s*TJ', payload, flags=re.DOTALL):
            array_bytes = match.group(1)
            array_parts = [
                _decode_pdf_literal(part.group(1))
                for part in re.finditer(rb'\(((?:\\.|[^\\)])*?)\)', array_bytes, flags=re.DOTALL)
            ]
            text = ' '.join(part for part in array_parts if part.strip())
            if text:
                fragments.append(text)

    if not fragments:
        decoded = content.decode('latin-1', errors='ignore')
        fallback = re.findall(r'[A-Za-zА-Яа-я0-9][A-Za-zА-Яа-я0-9 _./:\\-]{6,}', decoded)
        fragments.extend(fallback)

    return _normalize_text(' '.join(fragments))


def _local_name(tag: str) -> str:
    return tag.rsplit('}', 1)[-1]


def _extract_openxml_text(content: bytes, prefix: str) -> str:
    texts: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        names = sorted(
            name
            for name in archive.namelist()
            if name.startswith(prefix) and name.endswith('.xml')
        )
        for name in names:
            try:
                root = ET.fromstring(archive.read(name))
            except ET.ParseError:
                continue
            for node in root.iter():
                if _local_name(node.tag) != 't':
                    continue
                if node.text and node.text.strip():
                    texts.append(node.text.strip())
    return _normalize_text(' '.join(texts))


def _extract_xlsx_text(content: bytes) -> str:
    texts: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        shared_strings: list[str] = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            try:
                root = ET.fromstring(archive.read('xl/sharedStrings.xml'))
                for item in root.iter():
                    if _local_name(item.tag) == 't' and item.text and item.text.strip():
                        shared_strings.append(item.text.strip())
            except ET.ParseError:
                shared_strings = []

        for name in sorted(n for n in archive.namelist() if n.startswith('xl/worksheets/') and n.endswith('.xml')):
            try:
                root = ET.fromstring(archive.read(name))
            except ET.ParseError:
                continue
            for cell in root.iter():
                if _local_name(cell.tag) != 'c':
                    continue
                cell_type = cell.attrib.get('t')
                if cell_type == 'inlineStr':
                    inline = ' '.join(
                        node.text.strip()
                        for node in cell.iter()
                        if _local_name(node.tag) == 't' and node.text and node.text.strip()
                    )
                    if inline:
                        texts.append(inline)
                    continue

                value_node = next((node for node in cell if _local_name(node.tag) == 'v' and node.text), None)
                if value_node is None:
                    continue

                raw = value_node.text.strip()
                if not raw:
                    continue
                if cell_type == 's':
                    try:
                        texts.append(shared_strings[int(raw)])
                    except (IndexError, ValueError):
                        continue
                else:
                    texts.append(raw)

    return _normalize_text(' '.join(texts))


def needs_operator_media_convert(name: str, mime_type: str) -> bool:
    """Images and audio require OCR/STT only when the operator requests convert."""
    suffix = Path(name).suffix.lower()
    return suffix in IMAGE_SUFFIXES or suffix in AUDIO_SUFFIXES or (mime_type or '').startswith('audio/')


def extract_attachment_text(name: str, mime_type: str, content: bytes) -> tuple[str, str | None]:
    """Backward-compatible: returns (extraction_status, text)."""
    result = extract_attachment_rich(name, mime_type, content)
    return result['extraction_status'], result.get('raw_text')


def extract_on_upload(name: str, mime_type: str, content: bytes) -> tuple[str, str | None]:
    """Upload-time extraction: light text only. OCR/STT stay pending until operator convert."""
    if needs_operator_media_convert(name, mime_type):
        return 'pending', None
    return extract_attachment_text(name, mime_type, content)


def extract_attachment_rich(name: str, mime_type: str, content: bytes) -> dict:
    """Rich extraction with method, quality and raw text for convert-to-template flow."""
    suffix = Path(name).suffix.lower()

    if suffix in TEXT_LIKE_SUFFIXES or mime_type.startswith('text/'):
        normalized = _normalize_text(_decode_text_bytes(content))
        if normalized:
            return _rich_result('text_extracted', 'text', normalized, quality=0.95)

    if suffix == '.pdf' or mime_type == 'application/pdf':
        normalized = _extract_pdf_text(content)
        if normalized:
            return _rich_result('partial_text', 'pdf_text', normalized, quality=0.75)

    if suffix == '.docx':
        normalized = _extract_openxml_text(content, 'word/')
        if normalized:
            return _rich_result('text_extracted', 'text', normalized, quality=0.92)

    if suffix == '.pptx':
        normalized = _extract_openxml_text(content, 'ppt/slides/')
        if normalized:
            return _rich_result('text_extracted', 'text', normalized, quality=0.88)

    if suffix == '.xlsx':
        normalized = _extract_xlsx_text(content)
        if normalized:
            return _rich_result('text_extracted', 'text', normalized, quality=0.88)

    if suffix in IMAGE_SUFFIXES:
        ocr = _extract_image_text_rich(name, content)
        if ocr['raw_text']:
            return ocr
        return _rich_result(
            'metadata_only',
            'none',
            f'Вложение {name}, тип {mime_type}, размер {len(content)} байт. OCR не извлёк текст.',
            quality=0.1,
            warnings=['OCR не извлёк текст'],
        )

    if suffix in AUDIO_SUFFIXES or mime_type.startswith('audio/'):
        voice = _extract_audio_transcript_rich(name, content)
        if voice['raw_text']:
            return voice
        return _rich_result(
            'metadata_only',
            'none',
            f'Голосовое вложение {name}, размер {len(content)} байт. Транскрипт недоступен.',
            quality=0.1,
            warnings=['Транскрипт недоступен'],
        )

    return _rich_result(
        'metadata_only',
        'none',
        f'Вложение {name}, тип {mime_type}, размер {len(content)} байт.',
        quality=0.05,
        warnings=['Тип вложения не поддерживает извлечение текста'],
    )


def convert_attachment_to_ticket_fields(
    name: str,
    mime_type: str,
    content: bytes,
    *,
    existing_text: str | None = None,
    force_media: bool = True,
) -> dict:
    """Parse media/text into editable ticket template fields for operator review.

    OCR/STT for images and audio run here (operator request), not on upload.
    """
    # Always re-run OCR/STT for media when content is available (operator-triggered).
    if force_media and content and needs_operator_media_convert(name, mime_type):
        extraction = extract_attachment_rich(name, mime_type, content)
        if not extraction.get('raw_text') and existing_text and existing_text.strip():
            extraction['raw_text'] = _normalize_text(existing_text)
            extraction['warnings'] = list(extraction.get('warnings') or []) + [
                'Использован ранее извлечённый текст'
            ]
    elif existing_text and existing_text.strip():
        extraction = {
            'extraction_status': 'cached_text',
            'extraction_method': 'cached',
            'raw_text': _normalize_text(existing_text),
            'quality_score': 0.7,
            'warnings': [],
        }
    else:
        extraction = extract_attachment_rich(name, mime_type, content)

    raw_text = extraction.get('raw_text') or ''
    cleaned = _strip_extraction_prefix(raw_text)
    fields = parse_ticket_fields_from_text(cleaned)
    warnings = list(extraction.get('warnings') or [])

    if fields.get('title') == 'Обращение из вложения' and len(cleaned) < 20:
        warnings.append('Низкая информативность распознанного текста — проверьте поля вручную')

    quality = float(extraction.get('quality_score') or 0.5)
    if not fields.get('reporter'):
        quality = min(quality, 0.65)
        warnings.append('ФИО заявителя не распознано')
    if not fields.get('department'):
        quality = min(quality, 0.7)

    return {
        'fields': fields,
        'raw_text': cleaned or raw_text,
        'quality_score': round(quality, 3),
        'extraction_status': extraction.get('extraction_status'),
        'extraction_method': extraction.get('extraction_method'),
        'warnings': warnings,
        'editable': True,
    }


def parse_ticket_fields_from_text(text: str) -> dict:
    """Heuristic parse of free text (OCR/transcript) into ticket template fields."""
    cleaned = _normalize_text(text)
    if not cleaned:
        return {
            'title': 'Обращение из вложения',
            'description': 'Текст из вложения не распознан. Заполните описание вручную.',
            'reporter': '',
            'department': '',
            'impacted_users': 1,
            'location': '',
            'asset_id': '',
            'source_channel': 'attachment',
        }

    lower = cleaned.lower()
    reporter = _match_first(
        cleaned,
        [
            r'(?:ФИО|Заявитель|От\s*кого|Сотрудник)\s*[:\-–]?\s*([А-ЯЁA-Z][а-яёa-z]+(?:\s+[А-ЯЁA-Z]\.?\s*[А-ЯЁA-Z]\.?|[А-ЯЁA-Z][а-яёa-z]+(?:\s+[А-ЯЁA-Z][а-яёa-z]+)?))',
            r'([А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.)',
            r'([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?)',
        ],
    )
    department = _match_first(
        cleaned,
        [
            r'(?:Подразделение|Отдел|Департамент|Служба)\s*[:\-–]?\s*([^\.;\n]{2,80})',
            r'(?:в\s+(?:кабинете|отделе)\s+)([^\.;\n]{2,60})',
        ],
    )
    location = _match_first(
        cleaned,
        [
            r'(?:кабинет|комната|переговорная|этаж|офис|филиал)\s*([№#]?\s*[\w\-А-Яа-яA-Za-z0-9 ]{1,40})',
            r'(?:Location|Место)\s*[:\-–]?\s*([^\.;\n]{2,60})',
        ],
    )
    if location and not location.lower().startswith(('кабинет', 'комната', 'переговор', 'этаж', 'офис', 'филиал')):
        # keep richer phrase if keyword was captured separately
        loc_match = re.search(
            r'((?:кабинет|комната|переговорная|этаж|офис|филиал)\s+[№#]?\s*[\w\-А-Яа-яA-Za-z0-9 ]{1,40})',
            cleaned,
            flags=re.IGNORECASE,
        )
        if loc_match:
            location = loc_match.group(1).strip()

    impacted = 1
    impact_match = re.search(r'(\d+)\s*(?:пользовател|сотрудник|чел|users?)', lower)
    if impact_match:
        try:
            impacted = max(1, min(10000, int(impact_match.group(1))))
        except ValueError:
            impacted = 1

    # Title: first meaningful sentence or request phrase
    title = ''
    request_match = re.search(
        r'((?:прошу|необходимо|нужно|просьба)[^.!?]{8,120})',
        cleaned,
        flags=re.IGNORECASE,
    )
    if request_match:
        title = _normalize_text(request_match.group(1))
        if len(title) > 120:
            title = title[:117] + '…'
    if not title:
        # first sentence
        sentence = re.split(r'[.!?\n]', cleaned)[0].strip()
        title = sentence[:120] if len(sentence) >= 8 else cleaned[:120]
    if len(title) < 3:
        title = 'Обращение из вложения'

    description = cleaned
    if len(description) < 10:
        description = f'{cleaned} (распознанный текст короткий — уточните детали)'

    # Infer department from keywords if missing
    if not department:
        if any(k in lower for k in ('бухгалтер', '1с', '1c')):
            department = 'Бухгалтерия'
        elif any(k in lower for k in ('склад', 'отгрузк')):
            department = 'Склад'
        elif any(k in lower for k in ('переговор', 'переговорн')):
            department = 'Офис'
        elif any(k in lower for k in ('филиал', 'vpn')):
            department = 'Филиал'

    source_channel = 'attachment'
    if any(k in lower for k in ('голос', 'voice', 'транскрипт')):
        source_channel = 'voice'
    elif any(k in lower for k in ('ocr', 'скан', 'рукопис', 'печатн')):
        source_channel = 'scan'

    return {
        'title': title[:200],
        'description': description[:5000],
        'reporter': (reporter or '')[:120],
        'department': (department or '')[:120],
        'impacted_users': impacted,
        'location': (location or '')[:160],
        'asset_id': '',
        'source_channel': source_channel,
    }


def _rich_result(
    status: str,
    method: str,
    text: str | None,
    *,
    quality: float,
    warnings: list[str] | None = None,
) -> dict:
    return {
        'extraction_status': status,
        'extraction_method': method,
        'raw_text': text,
        'quality_score': quality,
        'warnings': warnings or [],
    }


def _strip_extraction_prefix(text: str) -> str:
    cleaned = text or ''
    cleaned = re.sub(
        r'^(?:OCR\s*(?:\([^)]*\))?\s*:\s*|Транскрипт\s+голосового(?:\s*\([^)]*\))?\s*:\s*)',
        '',
        cleaned,
        flags=re.IGNORECASE,
    )
    return _normalize_text(cleaned)


def _match_first(text: str, patterns: list[str]) -> str:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            value = _normalize_text(match.group(1))
            if value and len(value) >= 2:
                return value
    return ''


def _image_mime(name: str) -> str:
    suffix = Path(name).suffix.lower()
    return {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.webp': 'image/webp',
    }.get(suffix, 'image/png')


def _audio_mime(name: str, fallback: str = 'audio/wav') -> str:
    suffix = Path(name).suffix.lower()
    return {
        '.wav': 'audio/wav',
        '.mp3': 'audio/mpeg',
        '.ogg': 'audio/ogg',
        '.m4a': 'audio/mp4',
        '.webm': 'audio/webm',
    }.get(suffix, fallback)


def _ocr_tesseract(name: str, content: bytes) -> dict | None:
    try:
        import pytesseract  # type: ignore
        from PIL import Image, ImageEnhance, ImageOps  # type: ignore

        image = Image.open(io.BytesIO(content))
        if image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')
        # Light preprocessing improves printed Cyrillic scans
        gray = ImageOps.grayscale(image)
        gray = ImageOps.autocontrast(gray)
        gray = ImageEnhance.Sharpness(gray).enhance(1.3)
        # Prefer Russian+English when language packs exist
        for lang in ('rus+eng', 'eng', None):
            try:
                kwargs = {'lang': lang} if lang else {}
                text = pytesseract.image_to_string(gray, **kwargs)
            except Exception:
                continue
            normalized = _normalize_text(text)
            if normalized and len(normalized) >= 8:
                return _rich_result(
                    'ocr_text',
                    'tesseract',
                    f'OCR ({name}): {normalized}',
                    quality=0.84 if len(normalized) > 40 else 0.62,
                )
    except Exception as exc:
        logger.warning('OCR tesseract failed for %s: %s', name, exc)
    return None


def _ocr_vision_api(name: str, content: bytes) -> dict | None:
    """Vision LLM OCR via OpenAI-compatible chat/completions (apinet)."""
    try:
        from app.agents.llm_client import _resolve_runtime_config
        import httpx

        cfg = _resolve_runtime_config()
        if not cfg:
            raise RuntimeError('LLM not configured')

        # Cap payload size for API (~4MB image is enough for scans)
        payload = content
        if len(payload) > 4_500_000:
            try:
                from PIL import Image  # type: ignore

                img = Image.open(io.BytesIO(content)).convert('RGB')
                img.thumbnail((1600, 1600))
                buf = io.BytesIO()
                img.save(buf, format='JPEG', quality=85)
                payload = buf.getvalue()
                mime = 'image/jpeg'
            except Exception:
                mime = _image_mime(name)
        else:
            mime = _image_mime(name)

        b64 = base64.b64encode(payload).decode('ascii')
        data_url = f'data:{mime};base64,{b64}'
        url = cfg.base_url.rstrip('/')
        if not url.endswith('/chat/completions'):
            url = f'{url}/chat/completions'

        with httpx.Client(timeout=OCR_VISION_TIMEOUT_SECONDS, trust_env=False) as client:
            response = client.post(
                url,
                headers={
                    'Authorization': f'Bearer {cfg.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': cfg.model,
                    'temperature': 0,
                    'max_tokens': min(max(cfg.max_tokens, 800), 2000),
                    'messages': [
                        {
                            'role': 'system',
                            'content': (
                                'You are an OCR engine for IT service-desk documents. '
                                'Extract all readable text exactly. Keep Russian and English. '
                                'Return plain text only, no markdown fences.'
                            ),
                        },
                        {
                            'role': 'user',
                            'content': [
                                {
                                    'type': 'text',
                                    'text': (
                                        f'File: {name}. Extract full OCR text from this scan/photo. '
                                        'Include names, departments, phones, ticket body.'
                                    ),
                                },
                                {'type': 'image_url', 'image_url': {'url': data_url}},
                            ],
                        },
                    ],
                },
            )
            response.raise_for_status()
            body = response.json()
            text = str(body['choices'][0]['message']['content'] or '')
            # Some gateways prepend tool/code chatter — keep document text only.
            text = re.sub(r'```[\s\S]*?```', ' ', text)
            text = re.sub(r'Result:\s*run success[^\n]*', ' ', text, flags=re.I)
            text = re.sub(r'Result:\s*[^\n]*', ' ', text, flags=re.I)
            # Prefer from first Russian/English document heading if present
            for marker in ('ЗАЯВКА', 'Заявка', 'ПРОШУ', 'Прошу', 'Тема:', 'Описание'):
                idx = text.find(marker)
                if idx > 0:
                    text = text[idx:]
                    break
            normalized = _normalize_text(text)
            if normalized and len(normalized) >= 8:
                return _rich_result(
                    'ocr_text',
                    f'vision:{cfg.model}',
                    f'OCR ({name}): {normalized}',
                    quality=0.88 if len(normalized) > 40 else 0.7,
                )
    except Exception as exc:
        logger.warning('OCR vision API failed for %s: %s', name, exc)
    return None


def _extract_image_text_rich(name: str, content: bytes) -> dict:
    # 1) Local Tesseract (fast path when packs installed)
    local = _ocr_tesseract(name, content)
    if local:
        return local

    # 2) Vision LLM via configured API (apinet / OpenAI-compatible)
    vision = _ocr_vision_api(name, content)
    if vision:
        return vision

    if not ALLOW_DEMO_FALLBACK:
        return _rich_result(
            'metadata_only',
            'none',
            f'OCR failed for {name}: Tesseract and vision API returned no text.',
            quality=0.05,
            warnings=['OCR недоступен: проверьте Tesseract rus+eng или vision API'],
        )

    lowered = name.lower()
    if 'hand' in lowered or 'рукоп' in lowered:
        return _rich_result(
            'ocr_text',
            'demo_fallback',
            'OCR (рукописная записка): Прошу наладить работоспособность принтера в кабинете бухгалтерии. Иванова А. А.',
            quality=0.55,
            warnings=['Демо-fallback OCR (Tesseract/API недоступны)'],
        )
    if 'scan' in lowered or 'print' in lowered or 'скан' in lowered or 'printer' in lowered:
        return _rich_result(
            'ocr_text',
            'demo_fallback',
            'OCR (печатный скан): Прошу восстановить доступ к корпоративному VPN для филиала №3. Петров И. С. Отдел: Филиальная сеть.',
            quality=0.58,
            warnings=['Демо-fallback OCR (Tesseract/API недоступны)'],
        )
    return _rich_result(
        'ocr_text',
        'demo_fallback',
        f'OCR ({name}): Прошу устранить неисправность. Обращение с изображения.',
        quality=0.4,
        warnings=['Демо-fallback OCR: общий шаблон'],
    )


def _extract_audio_transcript_rich(name: str, content: bytes) -> dict:
    errors: list[str] = []
    try:
        from app.agents.llm_client import _resolve_runtime_config
        import httpx

        cfg = _resolve_runtime_config()
        if not cfg:
            raise RuntimeError('LLM not configured')

        mime = _audio_mime(name)
        models = list(STT_MODELS) or ['whisper-1']
        # Prefer configured embedding host base for audio too
        base = cfg.base_url.rstrip('/')
        endpoint = f'{base}/audio/transcriptions'

        with httpx.Client(timeout=STT_TIMEOUT_SECONDS, trust_env=False) as client:
            for model in models:
                try:
                    response = client.post(
                        endpoint,
                        headers={'Authorization': f'Bearer {cfg.api_key}'},
                        files={'file': (name, content, mime)},
                        data={'model': model, 'language': 'ru'},
                    )
                    if response.status_code >= 400:
                        errors.append(f'{model}:{response.status_code}:{response.text[:160]}')
                        # retry without language for picky gateways
                        response = client.post(
                            endpoint,
                            headers={'Authorization': f'Bearer {cfg.api_key}'},
                            files={'file': (name, content, mime)},
                            data={'model': model},
                        )
                    response.raise_for_status()
                    payload = response.json()
                    text = _normalize_text(str(payload.get('text', '')))
                    if text:
                        return _rich_result(
                            'voice_transcript',
                            f'stt:{model}',
                            f'Транскрипт голосового ({name}): {text}',
                            quality=0.9 if len(text) > 40 else 0.75,
                        )
                    errors.append(f'{model}:empty')
                except Exception as model_exc:
                    errors.append(f'{model}:{model_exc}')
                    logger.warning('STT model %s failed for %s: %s', model, name, model_exc)
    except Exception as exc:
        errors.append(str(exc))
        logger.warning('STT failed for %s: %s', name, exc)

    if not ALLOW_DEMO_FALLBACK:
        detail = '; '.join(errors)[:400] if errors else 'unknown'
        return _rich_result(
            'metadata_only',
            'none',
            f'STT failed for {name}: {detail}',
            quality=0.05,
            warnings=[f'STT API недоступен: {detail}'],
        )

    lowered = name.lower()
    if 'wifi' in lowered or 'voice' in lowered or 'голос' in lowered:
        return _rich_result(
            'voice_transcript',
            'demo_fallback',
            (
                'Транскрипт голосового: в переговорной на четвёртом этаже рвётся Wi-Fi, '
                'нужна помощь перед звонком клиенту. Сидорова М. К., отдел продаж.'
            ),
            quality=0.5,
            warnings=['Демо-fallback STT (Whisper/API недоступен)'],
        )
    return _rich_result(
        'voice_transcript',
        'demo_fallback',
        f'Транскрипт голосового ({name}): сотруднику нужна помощь IT-службы, детали уточните у заявителя.',
        quality=0.35,
        warnings=['Демо-fallback STT: общий шаблон'],
    )

