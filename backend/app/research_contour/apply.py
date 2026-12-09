"""Применение найденного плана к рабочему контуру MetaPlanner с резервной копией и побайтовым откатом.

Не вызывает ``optimize()`` повторно и не меняет ``metaplanner_service.py``:
(a) копирует все файлы каталога ``metaplanner_service._artifacts_dir()`` в
``RC_DATA_DIR/applied/<backup_id>/files`` + ``manifest.json`` (sha256, время, кто);
(b) собирает ``PlannerResult`` из сохранённого вектора плана и одной оценки
``evaluate_vector`` с ``default_rng(seed)``; (c) строит payload существующей функцией
``metaplanner_service._build_payload(..., source='research_contour:<run_id>')`` и пишет его
теми же функциями, что и ``run_metaplanner(persist=True)``.
Журнал применений ``applied/history.jsonl`` — только дописывается.
"""
from __future__ import annotations

import copy
import hashlib
import json
import secrets
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from app import metaplanner_service
from app.metaplanner.config import load_config_data
from app.metaplanner.encoding import PlanCodec
from app.metaplanner.io import save_result
from app.metaplanner.models import PlannerResult
from app.metaplanner.readable import to_markdown_plan

from . import engine, store

_LOCK = threading.Lock()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def artifacts_dir() -> Path:
    return Path(metaplanner_service._artifacts_dir())


def history_path() -> Path:
    return store.applied_dir() / 'history.jsonl'


def history() -> list[dict[str, Any]]:
    path = history_path()
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _append_history(event: dict[str, Any]) -> None:
    with history_path().open('a', encoding='utf-8') as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + '\n')


def applications() -> list[dict[str, Any]]:
    """История применений (последние сверху) с отметкой отката."""
    events = history()
    rolled = {e['backup_id']: e for e in events if e.get('event') == 'rollback'}
    items = []
    for e in events:
        if e.get('event') != 'apply':
            continue
        item = dict(e)
        rb = rolled.get(e['backup_id'])
        item['rolled_back'] = rb is not None
        item['rolled_back_at'] = rb.get('at') if rb else None
        item['rolled_back_by'] = rb.get('user') if rb else None
        items.append(item)
    return list(reversed(items))


def referenced_runs() -> set[str]:
    return {e.get('run_id') for e in history() if e.get('run_id')}


def _structure(cfg) -> dict[str, int]:
    return {'resources': cfg.num_resources, 'classes': cfg.num_classes, 'slots': cfg.num_slots}


def check_compatible(config_dict: dict[str, Any]) -> dict[str, Any]:
    cfg = load_config_data(copy.deepcopy(config_dict))
    current_yaml = artifacts_dir() / 'config_used.yaml'
    if not current_yaml.exists():
        return {'compatible': True, 'current': None, 'plan': _structure(cfg)}
    current_cfg = load_config_data(yaml.safe_load(current_yaml.read_text(encoding='utf-8')))
    cur, new = _structure(current_cfg), _structure(cfg)
    if cur != new:
        raise store.StoreError(
            422,
            'План несовместим с действующей структурой планировщика: '
            f"ресурсов/классов/слотов в плане {new['resources']}/{new['classes']}/{new['slots']}, "
            f"в действующем config_used.yaml {cur['resources']}/{cur['classes']}/{cur['slots']}.",
        )
    return {'compatible': True, 'current': cur, 'plan': new}


def preview(run_id: str, strategy: str, seed: int | None, noise_n: int = 100) -> dict[str, Any]:
    rec, vec, seed, config_dict = _resolve(run_id, strategy, seed)
    compat = check_compatible(config_dict)
    cfg = engine.make_cfg(config_dict, seed=seed)
    bundle, scen, _ = engine.evaluate_plan(cfg, vec, seed)
    reported = None
    for r in (rec.get('results') or {}).get(strategy, {}).get('per_seed', []):
        if int(r['seed']) == int(seed):
            reported = r['metrics']['objective_total']
    files = sorted(p.name for p in artifacts_dir().glob('*') if p.is_file()) if artifacts_dir().exists() else []
    # разброс повторных оценок этого же плана (default_rng(0…N−1), как noise_check.py): показывает, что отчётное F — одна реализация шума
    noise = None
    if noise_n > 0:
        nz = engine.noise_reevals(cfg, vec, noise_n)
        noise = {k: nz[k] for k in ('n', 'mean', 'sd', 'min', 'max', 'median')}
    return {'noise': noise, 'run_id': run_id, 'strategy': strategy, 'seed': seed, 'compatibility': compat,
            'objective_total_single_eval': bundle.objective_total, 'objective_total_reported': reported,
            'files_to_backup': files, 'created_at_local': rec.get('created_at_local')}


def _resolve(run_id: str, strategy: str, seed: int | None):
    rec = store.read_run(run_id)
    if rec.get('status') != 'done':
        raise store.StoreError(409, 'Применять можно только завершённый прогон (статус done).')
    if strategy not in (rec.get('strategies') or []):
        raise store.StoreError(422, f'В прогоне нет стратегии {strategy}.')
    vectors = store.read_vectors(run_id) or {}
    seed = int(seed if seed is not None else rec['seeds'][0])
    vec = (vectors.get(strategy) or {}).get(str(seed))
    if vec is None:
        raise store.StoreError(422, f'Для seed {seed} план не сохранён.')
    config_dict = copy.deepcopy(rec['config'])
    config_dict.setdefault('bpso', {})['seed'] = seed
    if strategy in ('bpso_pure', 'bpso_pure_eq'):
        config_dict['bpso']['local_search_steps'] = 0
    cfg = load_config_data(copy.deepcopy(config_dict))
    if len(vec) != PlanCodec(cfg).total_size:
        raise store.StoreError(422, 'Размер вектора плана не совпадает со структурой конфигурации.')
    return rec, vec, seed, config_dict


def apply_plan(run_id: str, strategy: str, seed: int | None, user: str) -> dict[str, Any]:
    with _LOCK:
        rec, vec, seed, config_dict = _resolve(run_id, strategy, seed)
        check_compatible(config_dict)
        art = artifacts_dir()
        existed = art.exists()
        stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
        backup_id = f'bk-{stamp}-{secrets.token_hex(3)}'
        applied_id = f'ap-{stamp}-{backup_id[-6:]}'
        bdir = store.applied_dir() / backup_id
        (bdir / 'files').mkdir(parents=True)
        before = []
        if existed:
            for p in sorted(art.iterdir()):
                if p.is_file():
                    shutil.copy2(p, bdir / 'files' / p.name)
                    before.append({'name': p.name, 'sha256': _sha(p), 'size': p.stat().st_size})
        at, at_local = store.now_pair()
        manifest = {'backup_id': backup_id, 'applied_id': applied_id, 'run_id': run_id, 'strategy': strategy,
                    'seed': seed, 'user': user, 'at': at, 'at_local': at_local, 'artifacts_dir_existed': existed,
                    'files': before}
        store.write_json_atomic(bdir / 'manifest.json', manifest)

        cfg = engine.make_cfg(config_dict, seed=seed)
        bundle, scen, tensors = engine.evaluate_plan(cfg, vec, seed)
        source = f'research_contour:{run_id}'
        readable = (f'> Источник плана: {source} (стратегия {strategy}, seed {seed}); '
                    f'применён {at_local} пользователем {user}.\n\n') + to_markdown_plan(cfg, tensors)
        result = PlannerResult(
            best_vector=[int(v) for v in vec],
            best_metrics=bundle,
            scenario_metrics=scen,
            readable_plan=readable,
            metadata={'num_dimensions': len(vec), 'particles': cfg.bpso.particles, 'iterations': cfg.bpso.iterations,
                      'seed': seed, 'source': source, 'run_id': run_id, 'strategy': strategy,
                      'applied_id': applied_id, 'backup_id': backup_id},
        )
        payload = metaplanner_service._build_payload(config_dict, result, source=source)
        out_dir = artifacts_dir()
        save_result(result, out_dir)
        metaplanner_service.save_latest_payload(payload)
        (out_dir / 'config_used.yaml').write_text(
            yaml.safe_dump(config_dict, allow_unicode=True, sort_keys=False), encoding='utf-8')
        after = [{'name': p.name, 'sha256': _sha(p)} for p in sorted(out_dir.iterdir()) if p.is_file()]
        manifest['after'] = after
        store.write_json_atomic(bdir / 'manifest.json', manifest)
        event = {'event': 'apply', 'applied_id': applied_id, 'backup_id': backup_id, 'run_id': run_id,
                 'strategy': strategy, 'seed': seed, 'user': user, 'at': at, 'at_local': at_local,
                 'objective_total': bundle.objective_total, 'source': source}
        _append_history(event)
        applied = list(rec.get('applied') or [])
        applied.append({k: event[k] for k in ('applied_id', 'backup_id', 'strategy', 'seed', 'user', 'at', 'at_local')})
        store.update_run(run_id, applied=applied)
        return {'applied_id': applied_id, 'backup_id': backup_id, 'source': source,
                'objective_total': bundle.objective_total, 'at_local': at_local}


def rollback(backup_id: str, user: str) -> dict[str, Any]:
    if not store.BACKUP_ID_RE.match(backup_id or ''):
        raise store.StoreError(400, 'Некорректный идентификатор резервной копии.')
    with _LOCK:
        bdir = store.applied_dir() / backup_id
        manifest = store.read_json(bdir / 'manifest.json')
        if manifest is None:
            raise store.StoreError(404, 'Резервная копия не найдена.')
        if any(e.get('event') == 'rollback' and e.get('backup_id') == backup_id for e in history()):
            raise store.StoreError(409, 'Это применение уже откатано.')
        for f in manifest['files']:
            src = bdir / 'files' / f['name']
            if not src.exists() or _sha(src) != f['sha256']:
                raise store.StoreError(409, f"Резервная копия повреждена: {f['name']} (sha256 не совпадает).")
        art = artifacts_dir()
        backed = {f['name'] for f in manifest['files']}
        created = {f['name'] for f in manifest.get('after', [])} - backed
        removed = []
        for name in sorted(created):
            p = art / name
            if p.is_file():
                p.unlink()
                removed.append(name)
        if manifest['files']:
            art.mkdir(parents=True, exist_ok=True)
        for f in manifest['files']:
            shutil.copy2(bdir / 'files' / f['name'], art / f['name'])
        for f in manifest['files']:
            if _sha(art / f['name']) != f['sha256']:  # pragma: no cover
                raise store.StoreError(500, f"Откат не удался: {f['name']}.")
        if not manifest.get('artifacts_dir_existed') and art.exists() and not any(art.iterdir()):
            art.rmdir()
        at, at_local = store.now_pair()
        event = {'event': 'rollback', 'backup_id': backup_id, 'applied_id': manifest['applied_id'],
                 'run_id': manifest['run_id'], 'user': user, 'at': at, 'at_local': at_local,
                 'restored': sorted(backed), 'removed': removed}
        _append_history(event)
        try:
            rec = store.read_run(manifest['run_id'])
            applied = rec.get('applied') or []
            for a in applied:
                if a.get('backup_id') == backup_id:
                    a['rolled_back_at'] = at
                    a['rolled_back_at_local'] = at_local
            store.update_run(manifest['run_id'], applied=applied)
        except store.StoreError:
            pass
        return {'backup_id': backup_id, 'applied_id': manifest['applied_id'], 'restored': sorted(backed),
                'removed': removed, 'at_local': at_local}
