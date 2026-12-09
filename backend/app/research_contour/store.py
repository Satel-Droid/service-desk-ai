"""Журнал прогонов исследовательского контура: каталоги прогонов, экспорт CSV/JSON/ZIP.

Хранилище: ``RC_DATA_DIR`` (по умолчанию ``<каталог БД>/research_contour``; если БД лежит
прямо в ``backend/``, то ``backend/data/research_contour`` — чтобы прогон никогда не попадал
в отслеживаемые git-файлы). Все пути проверяются: ничего не читается и не пишется за пределами
``RC_DATA_DIR``.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import os
import re
import secrets
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo

from . import RC_VERSION

SCHEMA_VERSION = 1
RUN_ID_RE = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{6}(?:-\d{1,3})?$')
BACKUP_ID_RE = re.compile(r'^bk-\d{8}-\d{6}-[0-9a-f]{6}$')
PNG_NAME_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,48}$')
MSK = ZoneInfo('Europe/Moscow')


class StoreError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


def env_int(name: str, default: int) -> int:
    raw = os.getenv(name, '').strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def data_dir() -> Path:
    raw = os.getenv('RC_DATA_DIR', '').strip()
    if raw:
        path = Path(raw)
    else:
        from app.config import resolve_sqlite_path, settings
        db_dir = resolve_sqlite_path(settings.database_url).parent
        backend_dir = Path(__file__).resolve().parents[2]
        if db_dir.resolve() == backend_dir.resolve():
            path = backend_dir / 'data' / 'research_contour'
        else:
            path = db_dir / 'research_contour'
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def runs_dir() -> Path:
    p = data_dir() / 'runs'
    p.mkdir(parents=True, exist_ok=True)
    return p


def applied_dir() -> Path:
    p = data_dir() / 'applied'
    p.mkdir(parents=True, exist_ok=True)
    return p


def _inside(base: Path, target: Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def run_path(run_id: str) -> Path:
    if not isinstance(run_id, str) or not RUN_ID_RE.match(run_id):
        raise StoreError(400, 'Некорректный идентификатор прогона.')
    base = runs_dir()
    path = base / run_id
    if not _inside(base, path):
        raise StoreError(400, 'Некорректный идентификатор прогона.')
    if not path.is_dir():
        raise StoreError(404, 'Прогон не найден.')
    return path


def now_pair() -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    return now.isoformat(timespec='seconds').replace('+00:00', 'Z'), now.astimezone(MSK).isoformat(timespec='seconds')


def write_json_atomic(path: Path, payload: Any) -> None:
    tmp = path.with_name(f'.{path.name}.{secrets.token_hex(4)}.tmp')
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1, default=_default), encoding='utf-8')
    # Windows: os.replace может получить PermissionError, если целевой файл в этот момент
    # открыт читателем (опрос progress.json) или антивирусом. Повторяем несколько раз.
    for attempt in range(20):
        try:
            os.replace(tmp, path)
            break
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05 * (attempt + 1))


def _default(o: Any) -> Any:
    try:
        import numpy as np
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
    except Exception:  # pragma: no cover
        pass
    raise TypeError(type(o))


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default


def new_run_id(cfg_hash: str) -> str:
    base = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S') + '-' + cfg_hash[:6]
    root = runs_dir()
    run_id, k = base, 1
    while (root / run_id).exists():
        run_id = f'{base}-{k}'
        k += 1
    return run_id


def create_run(request: dict[str, Any], cfg_hash: str, config: dict[str, Any], *, user: str,
               est_evals: int, est_seconds: float, reference_setup: bool, environment: dict[str, Any]) -> dict[str, Any]:
    run_id = new_run_id(cfg_hash)
    path = runs_dir() / run_id
    path.mkdir(parents=True)
    (path / 'exports').mkdir()
    created, created_local = now_pair()
    record = {
        'schema_version': SCHEMA_VERSION,
        'run_id': run_id,
        'created_at': created,
        'created_at_local': created_local,
        'created_by': user,
        'status': 'queued',
        'request': request,
        'config': config,
        'config_hash': cfg_hash,
        'seeds': request['seeds'],
        'strategies': request['strategies'],
        'reference_setup': reference_setup,
        'is_reference': bool(reference_setup and request.get('mode') == 'table12'),
        'est_evals': est_evals,
        'est_seconds': est_seconds,
        'environment': environment,
        'rc_version': RC_VERSION,
        'timing': None,
        'results': None,
        'matches_reference': None,
        'applied': [],
        'error': None,
    }
    write_json_atomic(path / 'run.json', record)
    return record


def read_run(run_id: str) -> dict[str, Any]:
    record = read_json(run_path(run_id) / 'run.json')
    if record is None:
        raise StoreError(404, 'Запись прогона повреждена или отсутствует.')
    return record


def update_run(run_id: str, **fields: Any) -> dict[str, Any]:
    path = run_path(run_id) / 'run.json'
    record = read_json(path) or {}
    record.update(fields)
    write_json_atomic(path, record)
    return record


def read_progress(run_id: str) -> dict[str, Any] | None:
    return read_json(run_path(run_id) / 'progress.json')


def read_frames(run_id: str, after: int = -1, limit: int = 5000) -> dict[str, Any]:
    path = run_path(run_id) / 'frames.jsonl'
    frames = []
    if path.exists():
        with path.open('r', encoding='utf-8') as fh:
            for line in fh:
                if not line.endswith('\n'):
                    break  # строка ещё дописывается воркером
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                if item.get('k', -1) > after:
                    frames.append(item)
                    if len(frames) >= limit:
                        break
    last = frames[-1]['k'] if frames else after
    return {'frames': frames, 'last': last}


def read_analysis(run_id: str) -> dict[str, Any] | None:
    return read_json(run_path(run_id) / 'analysis.json')


def read_vectors(run_id: str) -> dict[str, Any] | None:
    return read_json(run_path(run_id) / 'vectors.json')


def iter_runs() -> Iterable[dict[str, Any]]:
    for p in sorted(runs_dir().iterdir(), reverse=True):
        if p.is_dir() and RUN_ID_RE.match(p.name):
            rec = read_json(p / 'run.json')
            if rec:
                yield rec


def run_brief(rec: dict[str, Any]) -> dict[str, Any]:
    key = {}
    results = rec.get('results') or {}
    for strategy, entry in results.items():
        s = entry.get('summary') or {}
        rep = s.get('objective_total') or {}
        g = s.get('gbest') or {}
        key[strategy] = {'reported_mean': rep.get('mean'), 'reported_sd': rep.get('sd'), 'n': rep.get('n'),
                         'gbest_mean': g.get('mean'), 'gbest_sd': g.get('sd')}
    m = rec.get('matches_reference') or {}
    return {
        'run_id': rec['run_id'],
        'created_at': rec.get('created_at'),
        'created_at_local': rec.get('created_at_local'),
        'created_by': rec.get('created_by'),
        'status': rec.get('status'),
        'strategies': rec.get('strategies'),
        'seeds': rec.get('seeds'),
        'config_hash': rec.get('config_hash'),
        'is_reference': rec.get('is_reference'),
        'matches_table12': bool(m.get('table12')) if m.get('applicable') else None,
        'key': key,
        'applied': bool(rec.get('applied')),
        'error': rec.get('error'),
        'timing': rec.get('timing'),
    }


def list_runs(*, status: str | None = None, strategy: str | None = None, matches: bool | None = None,
              date_from: str | None = None, date_to: str | None = None, offset: int = 0, limit: int = 50) -> dict[str, Any]:
    items = []
    for rec in iter_runs():
        b = run_brief(rec)
        if status and b['status'] != status:
            continue
        if strategy and strategy not in (b['strategies'] or []):
            continue
        if matches is not None and bool(b['matches_table12']) != matches:
            continue
        day = (b['created_at_local'] or '')[:10]
        if date_from and day < date_from:
            continue
        if date_to and day > date_to:
            continue
        items.append(b)
    total = len(items)
    return {'total': total, 'offset': offset, 'limit': limit, 'items': items[offset: offset + limit],
            'max_runs': env_int('RC_MAX_RUNS', 200), 'over_limit': total > env_int('RC_MAX_RUNS', 200)}


def count_runs() -> int:
    return sum(1 for p in runs_dir().iterdir() if p.is_dir() and RUN_ID_RE.match(p.name))


def find_by_hash(cfg_hash: str) -> dict[str, Any] | None:
    for rec in iter_runs():
        if rec.get('config_hash') == cfg_hash and rec.get('status') in ('queued', 'running', 'done'):
            return rec
    return None


def delete_run(run_id: str) -> None:
    path = run_path(run_id)
    if not _inside(runs_dir(), path):  # pragma: no cover - run_path уже проверил
        raise StoreError(400, 'Путь вне хранилища.')
    shutil.rmtree(path)


# ---------------------------------------------------------------- экспорт

SUMMARY_HEADER = [('strategy', 'Стратегия'), ('metric', 'Метрика'), ('n', 'n'), ('mean', 'Среднее'), ('sd', 'СКО'),
                  ('sem', 'SEM'), ('ci95_low', 'ДИ95 нижн.'), ('ci95_high', 'ДИ95 верхн.'), ('median', 'Медиана'),
                  ('q1', 'Q1'), ('q3', 'Q3'), ('min', 'Мин'), ('max', 'Макс')]


def _num(v: Any) -> str:
    if v is None:
        return ''
    if isinstance(v, float):
        return repr(round(v, 10))
    return str(v)


def _csv_bytes(header: list[tuple[str, str]], rows: list[list[Any]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=';', lineterminator='\r\n')
    w.writerow([f'{ru} ({en})' for en, ru in header])
    for r in rows:
        w.writerow([_num(v) for v in r])
    return ('\ufeff' + buf.getvalue()).encode('utf-8')


def csv_summary(rec: dict[str, Any]) -> bytes:
    rows = []
    for strategy, entry in (rec.get('results') or {}).items():
        for metric, d in (entry.get('summary') or {}).items():
            ci = d.get('ci95') or [None, None]
            rows.append([strategy, metric, d.get('n'), d.get('mean'), d.get('sd'), d.get('sem'), ci[0], ci[1],
                         d.get('median'), d.get('q1'), d.get('q3'), d.get('min'), d.get('max')])
        nz = entry.get('noise')
        if nz:
            ci = nz.get('ci95') or [None, None]
            rows.append([strategy, 'noise_reeval', nz.get('n'), nz.get('mean'), nz.get('sd'), nz.get('sem'), ci[0], ci[1],
                         nz.get('median'), nz.get('q1'), nz.get('q3'), nz.get('min'), nz.get('max')])
    return _csv_bytes(SUMMARY_HEADER, rows)


PER_SEED_HEADER = [('strategy', 'Стратегия'), ('seed', 'seed'), ('gbest', 'F(gbest)'), ('reported', 'F_total отчётное'),
                   ('objective_mean', 'E[F]'), ('objective_cvar', 'CVaR'), ('cost', 'Затраты'),
                   ('sla_viol_rate_pct', 'Нарушения SLA, %'), ('avg_wait', 'Среднее ожидание, слот'),
                   ('backlog', 'Хвост очереди'), ('evals', 'Вычислений F'), ('improvements', 'Улучшений gbest'),
                   ('last_improvement_iter', 'Итерация последнего улучшения')]


def csv_per_seed(rec: dict[str, Any]) -> bytes:
    rows = []
    for strategy, entry in (rec.get('results') or {}).items():
        for r in entry.get('per_seed') or []:
            m = r['metrics']
            rows.append([strategy, r['seed'], r.get('gbest'), m['objective_total'], m['objective_mean'], m['objective_cvar'],
                         m['cost'], m['sla_viol_rate_pct'], m['avg_wait'], m['backlog'], r.get('evals'),
                         r.get('improvements'), r.get('last_improvement_iter')])
    return _csv_bytes(PER_SEED_HEADER, rows)


CONV_HEADER = [('strategy', 'Стратегия'), ('iteration', 'Итерация'), ('gbest', 'gbest'), ('pbest_mean', 'Среднее pbest'),
               ('cur_mean', 'Среднее текущих F'), ('D_H', 'D_H'), ('D_g', 'D_g'), ('H', 'H, бит'), ('vabs', '|v|'),
               ('evals', 'Вычислений F')]


def csv_convergence(analysis: dict[str, Any] | None) -> bytes:
    rows = []
    for strategy, hist in ((analysis or {}).get('history') or {}).items():
        for h in hist:
            rows.append([strategy, h['iteration'], h['gbest'], h['pbest_mean'], h['cur_mean'], h['D_H'], h['D_g'],
                         h['H'], h['vabs'], h['evals']])
    return _csv_bytes(CONV_HEADER, rows)


def export_json(rec: dict[str, Any]) -> bytes:
    return json.dumps(rec, ensure_ascii=False, indent=1).encode('utf-8')


def reproduce_command(rec: dict[str, Any]) -> str:
    req = rec.get('request') or {}
    if rec.get('is_reference'):
        return 'cd backend && python -m app.research_contour.cli table12'
    seeds = ','.join(str(s) for s in rec.get('seeds') or [])
    strategies = ','.join(rec.get('strategies') or [])
    p = req.get('params') or {}
    parts = [f'--strategies {strategies}', f'--seeds {seeds}']
    for key in ('lambda_cvar', 'risk_alpha', 'particles', 'iterations', 'inertia', 'c1', 'c2', 'local_search_steps'):
        if key in p:
            parts.append(f'--{key.replace("_", "-")} {p[key]}')
    if req.get('workload'):
        parts.append("--workload '" + json.dumps(req['workload'], ensure_ascii=False) + "'")
    parts.append(f"--noise-reevals {req.get('noise_reevals', 100)}")
    return 'cd backend && python -m app.research_contour.cli run ' + ' '.join(parts)


def build_zip(run_id: str, pngs: dict[str, bytes] | None, console_text: str) -> tuple[str, bytes]:
    rec = read_run(run_id)
    analysis = read_analysis(run_id)
    files: dict[str, bytes] = {}
    files['run.json'] = export_json(rec)
    files['summary.csv'] = csv_summary(rec)
    files['per_seed.csv'] = csv_per_seed(rec)
    files['convergence.csv'] = csv_convergence(analysis)
    files['console.txt'] = console_text.encode('utf-8')
    for name, data in (pngs or {}).items():
        if not PNG_NAME_RE.match(name):
            raise StoreError(400, f'Недопустимое имя рисунка: {name!r}.')
        if not data.startswith(b'\x89PNG'):
            raise StoreError(400, f'Рисунок {name} не является PNG.')
        files[f'fig_{name}.png'] = data
    readme = (
        'Исследовательский контур MetaPlanner - пакет для приложения к записке\n'
        f'Прогон: {run_id}\nСоздан: {rec.get("created_at_local")} (Europe/Moscow)\n'
        f'Стратегии: {", ".join(rec.get("strategies") or [])}\nSeed: {rec.get("seeds")}\n'
        f'config_hash: {rec.get("config_hash")}\n'
        f'Окружение: python {rec.get("environment", {}).get("python")}, numpy {rec.get("environment", {}).get("numpy")}\n\n'
        'Файлы: run.json - полная запись прогона; summary.csv / per_seed.csv / convergence.csv - таблицы '
        '(UTF-8 с BOM, разделитель ";", десятичная точка); fig_*.png - рисунки открытых графиков; '
        'console.txt - вывод CLI-эквивалента; manifest.json - sha256 файлов и команда воспроизведения.\n'
    )
    files['README.txt'] = readme.encode('utf-8')
    manifest = {
        'run_id': run_id,
        'created_at': now_pair()[0],
        'reproduce': reproduce_command(rec),
        'files': {name: {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)} for name, data in sorted(files.items())},
    }
    files['manifest.json'] = json.dumps(manifest, ensure_ascii=False, indent=1).encode('utf-8')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(files):
            zf.writestr(name, files[name])
    data = buf.getvalue()
    name = f'research_contour_{run_id}.zip'
    out = run_path(run_id) / 'exports'
    out.mkdir(exist_ok=True)
    (out / name).write_bytes(data)
    return name, data
