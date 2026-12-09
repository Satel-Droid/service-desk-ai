"""ComfyUI HTTP API client for realistic document / note images.

Expects a running ComfyUI at COMFYUI_URL (default http://127.0.0.1:8188).
Uses a simple text-to-image workflow if COMFYUI_WORKFLOW_JSON is set,
otherwise tries a minimal API-format workflow with a checkpoint name.

When ComfyUI is offline, callers should fall back to Pillow renderers.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

import httpx


def comfy_base_url() -> str:
    return os.environ.get('COMFYUI_URL', 'http://127.0.0.1:8188').rstrip('/')


def comfy_enabled() -> bool:
    if os.environ.get('COMFYUI_DISABLED', '').lower() in {'1', 'true', 'yes'}:
        return False
    return True


def is_comfy_available(timeout: float = 1.5) -> bool:
    if not comfy_enabled():
        return False
    try:
        with httpx.Client(timeout=timeout, trust_env=False) as client:
            r = client.get(f'{comfy_base_url()}/system_stats')
            return r.status_code == 200
    except Exception:
        return False


def _default_workflow(prompt: str, *, seed: int, width: int = 768, height: int = 1024) -> dict[str, Any]:
    """Minimal API workflow — override with COMFYUI_WORKFLOW_JSON for production quality."""
    checkpoint = os.environ.get('COMFYUI_CHECKPOINT', 'sd_xl_base_1.0.safetensors')
    return {
        '3': {
            'class_type': 'KSampler',
            'inputs': {
                'seed': seed % (2**31),
                'steps': int(os.environ.get('COMFYUI_STEPS', '20')),
                'cfg': float(os.environ.get('COMFYUI_CFG', '7')),
                'sampler_name': 'euler',
                'scheduler': 'normal',
                'denoise': 1,
                'model': ['4', 0],
                'positive': ['6', 0],
                'negative': ['7', 0],
                'latent_image': ['5', 0],
            },
        },
        '4': {
            'class_type': 'CheckpointLoaderSimple',
            'inputs': {'ckpt_name': checkpoint},
        },
        '5': {
            'class_type': 'EmptyLatentImage',
            'inputs': {'width': width, 'height': height, 'batch_size': 1},
        },
        '6': {
            'class_type': 'CLIPTextEncode',
            'inputs': {'text': prompt, 'clip': ['4', 1]},
        },
        '7': {
            'class_type': 'CLIPTextEncode',
            'inputs': {
                'text': 'blurry, low quality, watermark, english only, cartoon, abstract',
                'clip': ['4', 1],
            },
        },
        '8': {
            'class_type': 'VAEDecode',
            'inputs': {'samples': ['3', 0], 'vae': ['4', 2]},
        },
        '9': {
            'class_type': 'SaveImage',
            'inputs': {'filename_prefix': 'sd_lifelike', 'images': ['8', 0]},
        },
    }


def _default_flux2_klein_workflow_path() -> Path:
    return (
        Path(__file__).resolve().parents[1]
        / 'workflows'
        / 'flux2_klein_doc_scan_api.json'
    )


def _load_workflow_template(prompt: str, seed: int) -> dict[str, Any]:
    path = os.environ.get('COMFYUI_WORKFLOW_JSON')
    candidates = []
    if path:
        candidates.append(Path(path))
    candidates.append(_default_flux2_klein_workflow_path())

    for candidate in candidates:
        if candidate.exists():
            raw = json.loads(candidate.read_text(encoding='utf-8'))
            # Inject checkpoint override into CheckpointLoaderSimple if present
            ckpt = os.environ.get('COMFYUI_CHECKPOINT')
            if ckpt:
                for node in raw.values():
                    if isinstance(node, dict) and node.get('class_type') == 'CheckpointLoaderSimple':
                        node.setdefault('inputs', {})['ckpt_name'] = ckpt
            # CLIP override for Qwen TE
            clip_name = os.environ.get('COMFYUI_CLIP_NAME')
            if clip_name:
                for node in raw.values():
                    if isinstance(node, dict) and node.get('class_type') == 'CLIPLoader':
                        node.setdefault('inputs', {})['clip_name'] = clip_name
            vae_name = os.environ.get('COMFYUI_VAE_NAME')
            if vae_name:
                for node in raw.values():
                    if isinstance(node, dict) and node.get('class_type') == 'VAELoader':
                        node.setdefault('inputs', {})['vae_name'] = vae_name
            steps = os.environ.get('COMFYUI_STEPS')
            if steps:
                for node in raw.values():
                    if isinstance(node, dict) and node.get('class_type') == 'Flux2Scheduler':
                        node.setdefault('inputs', {})['steps'] = int(steps)
            cfg = os.environ.get('COMFYUI_CFG')
            if cfg:
                for node in raw.values():
                    if isinstance(node, dict) and node.get('class_type') == 'CFGGuider':
                        node.setdefault('inputs', {})['cfg'] = float(cfg)

            # JSON-safe placeholder substitution
            def _escape(s: str) -> str:
                return json.dumps(s)[1:-1]

            seed_i = int(seed) % (2**31)
            text = json.dumps(raw)
            text = text.replace('{{PROMPT}}', _escape(prompt))
            # quoted and bare seed placeholders
            text = text.replace('"{{SEED}}"', str(seed_i))
            text = text.replace('{{SEED}}', str(seed_i))
            loaded = json.loads(text)
            # ensure seed fields are int
            for node in loaded.values():
                if not isinstance(node, dict):
                    continue
                inputs = node.get('inputs') or {}
                if 'noise_seed' in inputs:
                    try:
                        inputs['noise_seed'] = int(inputs['noise_seed'])
                    except (TypeError, ValueError):
                        inputs['noise_seed'] = seed_i
                if 'seed' in inputs:
                    try:
                        inputs['seed'] = int(inputs['seed'])
                    except (TypeError, ValueError):
                        inputs['seed'] = seed_i
            return loaded

    return _default_workflow(prompt, seed=seed)


def render_image_comfy(
    prompt: str,
    dest: Path,
    *,
    seed: int = 42,
    timeout_sec: float = float(os.environ.get('COMFYUI_TIMEOUT_SEC', '900')),
) -> dict[str, Any] | None:
    """Queue prompt on ComfyUI and save first output image to dest. Returns meta or None."""
    if not is_comfy_available():
        return None

    client_id = str(uuid.uuid4())
    workflow = _load_workflow_template(prompt, seed)
    base = comfy_base_url()

    try:
        with httpx.Client(timeout=timeout_sec, trust_env=False) as client:
            queued = client.post(
                f'{base}/prompt',
                json={'prompt': workflow, 'client_id': client_id},
            )
            if queued.status_code >= 400:
                # keep body in stderr for operators debugging workflow/models
                try:
                    print(f'[comfyui] queue HTTP {queued.status_code}: {queued.text[:800]}', flush=True)
                except Exception:
                    pass
                return None
            payload = queued.json()
            if payload.get('node_errors'):
                try:
                    print(f'[comfyui] node_errors: {payload.get("node_errors")}', flush=True)
                except Exception:
                    pass
                return None
            prompt_id = payload.get('prompt_id')
            if not prompt_id:
                return None

            # Poll history
            deadline = time.time() + timeout_sec
            outputs = None
            while time.time() < deadline:
                hist = client.get(f'{base}/history/{prompt_id}')
                if hist.status_code == 200:
                    data = hist.json()
                    if prompt_id in data:
                        entry = data[prompt_id]
                        status = entry.get('status') or {}
                        if entry.get('outputs'):
                            outputs = entry['outputs']
                            break
                        if status.get('status_str') == 'error':
                            try:
                                print(f'[comfyui] execution error: {status}', flush=True)
                            except Exception:
                                pass
                            return None
                time.sleep(2.0)
            if not outputs:
                try:
                    print(f'[comfyui] timeout after {timeout_sec}s prompt_id={prompt_id}', flush=True)
                except Exception:
                    pass
                return None

            # Find first image in outputs
            image_meta = None
            for node_out in outputs.values():
                images = node_out.get('images') or []
                if images:
                    image_meta = images[0]
                    break
            if not image_meta:
                return None

            params = {
                'filename': image_meta['filename'],
                'subfolder': image_meta.get('subfolder', ''),
                'type': image_meta.get('type', 'output'),
            }
            img_resp = client.get(f'{base}/view', params=params)
            if img_resp.status_code != 200:
                return None

            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(img_resp.content)
            return {
                'provider': 'comfyui',
                'path': str(dest),
                'prompt': prompt[:500],
                'checkpoint': os.environ.get('COMFYUI_CHECKPOINT'),
                'filename': image_meta['filename'],
            }
    except Exception:
        return None
