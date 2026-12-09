"""Qwen3-TTS VoiceDesign provider (1.7B) via a local Qwen3-TTS checkout (QWEN3_TTS_ROOT, по умолчанию ~/Qwen3-TTS).

Uses generate_voice_design with per-persona speech prompts (instruct).
**Instruct / voice design prompts are English** (better model control).
**Spoken text is Russian** (language=Russian).

Inference runs in the dedicated Qwen3-TTS venv Python to avoid polluting
the service-desk app environment.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

# Default install root (user machine)
DEFAULT_QWEN3_ROOT = Path.home() / 'Qwen3-TTS'  # переопределяется QWEN3_TTS_ROOT
DEFAULT_MODEL_ID = 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
DEFAULT_LANGUAGE = 'Russian'
# Prefer SageAttention (SDPA patch) over flash; set QWEN3_TTS_ATTN=sdpa|eager to disable
# Install: wheel from SageAttention-windows (woct0rdho releases) (torch2.6)

# VoiceDesign *instruct* prompts are in **English** (Qwen understands EN control better).
# Spoken content (`text`) stays Russian; only the style/timbre description is English.
# Keys match personas.short / style / name fragments.
SPEAKER_VOICE_PROMPTS: dict[str, str] = {
    # formal accountant — calm middle-aged female
    'Иванова А. А.': (
        'A woman in her late 30s, calm professional accountant tone, clear diction, '
        'medium pace, slightly tired but polite office manner, natural phone call quality, '
        'no accent exaggeration, speak Russian fluently.'
    ),
    'formal': (
        'A woman aged 30–40, formal polite office employee tone, even pace, '
        'clear diction, restrained emotion, professional phone manner, speak Russian fluently.'
    ),
    # urgent branch manager — assertive male
    'Петров И. С.': (
        'A man aged 45–50, branch manager voice, confident and slightly irritated, '
        'faster pace, firm business intonation, lower pitch, sense of urgency without shouting, '
        'speak Russian fluently.'
    ),
    'urgent': (
        'A man aged 40–50, tense urgent tone, faster pace, confident speech, '
        'mild impatience, business phone call, speak Russian fluently.'
    ),
    # colloquial sales — young female lively
    'Сидорова М. К.': (
        'A woman aged 28–32, sales manager, lively conversational tone, light emotion, '
        'natural pauses, warm mid pitch, friendly human helpdesk call style, speak Russian fluently.'
    ),
    'colloquial': (
        'A young woman, friendly conversational style, medium pace, warm tone, speak Russian fluently.'
    ),
    # brief warehouse worker — low male curt
    'Козлов Д. П.': (
        'A man aged 35–40, warehouse worker, short clipped phrases, slightly lower pitch, '
        'plain speech without corporate jargon, like speaking near a warehouse, speak Russian fluently.'
    ),
    'brief': (
        'A man aged 30–40, brief business tone, mid-low pitch, concise delivery, speak Russian fluently.'
    ),
    # formal assistant — soft female polite
    'Морозова Е. В.': (
        'A woman aged 30–35, executive assistant, soft polite tone, calm pace, '
        'careful diction, slightly soft pitch, office courtesy, speak Russian fluently.'
    ),
    # technical engineer — male analytical
    'Ахметов Р. И.': (
        'A man aged 30–35, engineer, calm technical tone, steady pace, precise wording, '
        'neutral emotion, mid pitch, like explaining an IT issue to helpdesk, speak Russian fluently.'
    ),
    'technical': (
        'A man aged 30–40, technical specialist, calm and matter-of-fact, speak Russian fluently.'
    ),
}

DEFAULT_INSTRUCT = (
    'A neutral adult voice, natural clear phone speech, medium pace, '
    'intelligible and realistic, speak Russian fluently like a support call.'
)


def qwen3_root() -> Path:
    return Path(os.environ.get('QWEN3_TTS_ROOT', str(DEFAULT_QWEN3_ROOT)))


def qwen3_python() -> Path | None:
    env = os.environ.get('QWEN3_TTS_PYTHON')
    if env and Path(env).exists():
        return Path(env)
    candidate = qwen3_root() / '.venv' / 'Scripts' / 'python.exe'
    if candidate.exists():
        return candidate
    candidate2 = qwen3_root() / '.venv' / 'bin' / 'python'
    if candidate2.exists():
        return candidate2
    return None


def qwen3_model_id() -> str:
    # Strip trailing slash — HF rejects 'namespace/name/'
    raw = os.environ.get('QWEN3_TTS_MODEL', DEFAULT_MODEL_ID)
    return (raw or DEFAULT_MODEL_ID).strip().rstrip('/\\')


def qwen3_model_local_dir() -> Path | None:
    """Prefer local snapshot if present under Qwen3-TTS root."""
    env = os.environ.get('QWEN3_TTS_MODEL_DIR')
    if env:
        p = Path(env.strip().rstrip('/\\'))
        if p.exists():
            return p
    root = qwen3_root()
    candidates = [
        root / 'Qwen3-TTS-12Hz-1.7B-VoiceDesign',
        root / 'models' / 'Qwen3-TTS-12Hz-1.7B-VoiceDesign',
        root / 'models--Qwen--Qwen3-TTS-12Hz-1.7B-VoiceDesign',
    ]
    for c in candidates:
        if not c.exists():
            continue
        # HF hub style: snapshots/<hash>/
        snaps = c / 'snapshots'
        if snaps.is_dir():
            subs = [p for p in snaps.iterdir() if p.is_dir()]
            for s in sorted(subs, key=lambda p: p.stat().st_mtime, reverse=True):
                weights = s / 'model.safetensors'
                if (s / 'config.json').exists() and weights.exists() and weights.stat().st_size > 1_000_000_000:
                    return s
        weights = c / 'model.safetensors'
        if (c / 'config.json').exists() and weights.exists() and weights.stat().st_size > 1_000_000_000:
            return c
        # config-only incomplete download — skip
        if (c / 'config.json').exists() and not weights.exists():
            continue
    return None


def resolve_voice_instruct(
    *,
    persona: dict[str, Any] | None = None,
    style: str | None = None,
    instruct: str | None = None,
) -> str:
    if instruct and instruct.strip():
        return instruct.strip()
    env = os.environ.get('QWEN3_TTS_INSTRUCT')
    if env and env.strip():
        return env.strip()
    persona = persona or {}
    # Prefer explicit field on persona
    if persona.get('voice_instruct'):
        return str(persona['voice_instruct']).strip()
    for key in (
        persona.get('short'),
        persona.get('name'),
        style or persona.get('style'),
        persona.get('role'),
    ):
        if not key:
            continue
        if key in SPEAKER_VOICE_PROMPTS:
            return SPEAKER_VOICE_PROMPTS[key]
        # partial match on short name
        for k, v in SPEAKER_VOICE_PROMPTS.items():
            if k in str(key) or str(key) in k:
                return v
    return DEFAULT_INSTRUCT

def qwen3_available() -> bool:
    if os.environ.get('QWEN3_TTS_DISABLED', '').lower() in {'1', 'true', 'yes'}:
        return False
    py = qwen3_python()
    if not py:
        return False
    # package import check is expensive; just ensure python + script exist
    return py.exists() and (qwen3_root() / 'qwen_tts').is_dir()


def _worker_script() -> Path:
    """Path to standalone infer worker (lives next to this package or tools/)."""
    here = Path(__file__).resolve()
    candidates = [
        here.parents[5] / 'tools' / 'qwen3_tts_voice_design_infer.py',  # repo/tools
        here.parents[4] / 'tools' / 'qwen3_tts_voice_design_infer.py',  # backend/tools
        Path(__file__).resolve().parents[5] / 'tools' / 'qwen3_tts_voice_design_infer.py',
        qwen3_root() / 'tools_lifelike' / 'qwen3_tts_voice_design_infer.py',
    ]
    for c in candidates:
        if c.exists():
            return c
    return here.parents[5] / 'tools' / 'qwen3_tts_voice_design_infer.py'


def synthesize_qwen3_voice_design(
    text: str,
    dest: Path,
    *,
    persona: dict[str, Any] | None = None,
    style: str | None = None,
    instruct: str | None = None,
    language: str | None = None,
    timeout_sec: float | None = None,
) -> dict[str, Any] | None:
    """Run VoiceDesign inference; write WAV to dest. Returns meta or None."""
    if not (text or '').strip():
        return None
    py = qwen3_python()
    if not py:
        return None
    worker = _worker_script()
    if not worker.exists():
        return None

    dest = dest.with_suffix('.wav')
    dest.parent.mkdir(parents=True, exist_ok=True)
    instruct_final = resolve_voice_instruct(persona=persona, style=style, instruct=instruct)
    language = language or os.environ.get('QWEN3_TTS_LANGUAGE', DEFAULT_LANGUAGE)
    timeout_sec = timeout_sec or float(os.environ.get('QWEN3_TTS_TIMEOUT_SEC', '300'))

    model_ref = str(qwen3_model_local_dir() or qwen3_model_id())
    payload = {
        'text': text.strip(),
        'instruct': instruct_final,
        'language': language,
        'out': str(dest),
        'model': model_ref,
        'device': os.environ.get('QWEN3_TTS_DEVICE', 'cuda:0'),
        'dtype': os.environ.get('QWEN3_TTS_DTYPE', 'bfloat16'),
    }
    cmd = [str(py), str(worker), '--json', json.dumps(payload, ensure_ascii=False)]
    # SoX / torch console noise is often cp1251 / latin-1 — never use text=True alone
    # (causes UnicodeDecodeError in subprocess reader threads on Windows).
    child_env = {
        **os.environ,
        'PYTHONUTF8': '1',
        'PYTHONIOENCODING': 'utf-8',
        'QWEN3_TTS_ROOT': str(qwen3_root()),
    }
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=False,
            timeout=timeout_sec,
            cwd=str(qwen3_root()),
            env=child_env,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        return None if not os.environ.get('QWEN3_TTS_DEBUG') else {'_error': str(exc)}

    def _dec(b: bytes | None) -> str:
        if not b:
            return ''
        return b.decode('utf-8', errors='replace')

    stdout = _dec(proc.stdout)
    stderr = _dec(proc.stderr)

    if proc.returncode != 0 or not dest.exists() or dest.stat().st_size < 500:
        if os.environ.get('QWEN3_TTS_DEBUG'):
            print(
                f'[qwen3_tts] rc={proc.returncode}\nstdout={stdout[-1500:]}\nstderr={stderr[-1500:]}',
                flush=True,
            )
        return None

    meta_out: dict[str, Any] = {
        'provider': 'qwen3-tts-voice-design',
        'path': str(dest),
        'format': 'wav',
        'model': model_ref,
        'language': language,
        'instruct': instruct_final[:500],
        'persona': (persona or {}).get('short') or (persona or {}).get('name'),
    }
    # worker may print JSON meta on last line
    try:
        for line in reversed(stdout.strip().splitlines()):
            if line.startswith('{'):
                meta_out['worker'] = json.loads(line)
                break
    except Exception:
        pass
    return meta_out
