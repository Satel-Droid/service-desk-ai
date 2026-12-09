"""TTS providers for lifelike voice tickets.

Order:
1. Qwen3-TTS VoiceDesign 1.7B (локальная копия, QWEN3_TTS_ROOT) — per-speaker instruct prompts
2. edge-tts (if installed) — neural RU voices fallback
3. COMFYUI / external HTTP TTS (optional TTS_HTTP_URL)
4. eSpeak/ffmpeg tone fallback
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any


def tts_voice() -> str:
    return os.environ.get('TTS_VOICE', 'ru-RU-SvetlanaNeural')


def tts_enabled() -> bool:
    return os.environ.get('TTS_DISABLED', '').lower() not in {'1', 'true', 'yes'}


def synthesize_voice(
    text: str,
    dest: Path,
    *,
    voice: str | None = None,
    persona: dict[str, Any] | None = None,
    style: str | None = None,
    instruct: str | None = None,
) -> dict[str, Any] | None:
    if not tts_enabled() or not (text or '').strip():
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    voice = voice or tts_voice()

    # 1) Qwen3-TTS VoiceDesign (preferred — realistic multi-speaker)
    prefer = (os.environ.get('TTS_PROVIDER') or 'qwen3').strip().lower()
    if prefer in {'qwen3', 'qwen3-tts', 'auto', ''}:
        try:
            from app.research.lifelike.providers.qwen3_tts import (
                qwen3_available,
                synthesize_qwen3_voice_design,
            )

            if qwen3_available():
                meta = synthesize_qwen3_voice_design(
                    text,
                    dest,
                    persona=persona,
                    style=style,
                    instruct=instruct,
                )
                if meta:
                    return meta
        except Exception:
            pass

    if prefer in {'qwen3', 'qwen3-tts'}:
        # explicit preference but failed — still try edge as soft fallback unless forced
        if os.environ.get('TTS_STRICT_QWEN3', '').lower() in {'1', 'true', 'yes'}:
            return None

    # 2) edge-tts
    meta = _edge_tts(text, dest, voice=voice)
    if meta:
        return meta

    # 3) HTTP TTS
    meta = _http_tts(text, dest)
    if meta:
        return meta

    # 4) espeak-ng + ffmpeg if present
    meta = _espeak_tts(text, dest)
    if meta:
        return meta

    return None

def _edge_tts(text: str, dest: Path, *, voice: str) -> dict[str, Any] | None:
    try:
        import edge_tts  # type: ignore
    except ImportError:
        return None

    mp3_path = dest.with_suffix('.mp3')

    async def _run() -> None:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(mp3_path))

    try:
        try:
            asyncio.get_running_loop()
            # Nested event loop (e.g. notebooks): use thread
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(lambda: asyncio.run(_run())).result(timeout=120)
        except RuntimeError:
            asyncio.run(_run())
    except Exception:
        return None

    if not mp3_path.exists() or mp3_path.stat().st_size < 100:
        return None

    # Prefer wav for corpus consistency
    wav_dest = dest if dest.suffix.lower() == '.wav' else dest.with_suffix('.wav')
    if _ffmpeg_to_wav(mp3_path, wav_dest):
        if dest.suffix.lower() == '.mp3':
            return {'provider': 'edge-tts', 'path': str(mp3_path), 'voice': voice, 'format': 'mp3'}
        try:
            mp3_path.unlink(missing_ok=True)
        except Exception:
            pass
        return {'provider': 'edge-tts', 'path': str(wav_dest), 'voice': voice, 'format': 'wav'}

    # keep mp3 if ffmpeg missing
    if dest.suffix.lower() != '.mp3':
        dest.write_bytes(mp3_path.read_bytes())
        mp3_path.unlink(missing_ok=True)
    return {'provider': 'edge-tts', 'path': str(dest), 'voice': voice, 'format': dest.suffix.lstrip('.')}


def _http_tts(text: str, dest: Path) -> dict[str, Any] | None:
    url = os.environ.get('TTS_HTTP_URL')
    if not url:
        return None
    try:
        import httpx

        with httpx.Client(timeout=60.0, trust_env=False) as client:
            response = client.post(url, json={'text': text, 'voice': tts_voice()})
            if response.status_code >= 400:
                return None
            dest.write_bytes(response.content)
            return {'provider': 'http-tts', 'path': str(dest), 'url': url}
    except Exception:
        return None


def _espeak_tts(text: str, dest: Path) -> dict[str, Any] | None:
    espeak = shutil.which('espeak-ng') or shutil.which('espeak')
    if not espeak:
        return None
    wav = dest.with_suffix('.wav')
    try:
        subprocess.run(
            [espeak, '-v', 'ru', '-w', str(wav), text[:800]],
            check=True,
            capture_output=True,
            timeout=60,
        )
        if wav.exists() and wav.stat().st_size > 100:
            if dest != wav:
                dest.write_bytes(wav.read_bytes())
            return {'provider': 'espeak', 'path': str(dest)}
    except Exception:
        return None
    return None


def _ffmpeg_to_wav(src: Path, dest: Path) -> bool:
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        return False
    try:
        subprocess.run(
            [ffmpeg, '-y', '-i', str(src), '-ar', '16000', '-ac', '1', str(dest)],
            check=True,
            capture_output=True,
            timeout=60,
        )
        return dest.exists() and dest.stat().st_size > 100
    except Exception:
        return False


def write_silence_wav(dest: Path, *, seconds: float = 1.0, sample_rate: int = 16000) -> None:
    """Tiny placeholder if all TTS fail (should rarely be used — pipeline has better fallback)."""
    import struct

    n = int(seconds * sample_rate)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dest), 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack('<' + 'h' * n, *([0] * n)))
