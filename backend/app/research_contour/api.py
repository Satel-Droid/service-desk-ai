"""HTTP API исследовательского контура: ``/api/research-contour/*`` и страница ``GET /research-contour``.

Подключается в ``app/main.py`` одной строкой ``app.include_router(research_contour_router)``.
Роли: просмотр и запуск — operator/admin; применение, откат и удаление — только admin.
"""
from __future__ import annotations

import base64
import binascii
import time
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse, JSONResponse

from app.auth import require_roles

from . import apply as rc_apply
from . import engine, jobs, store
from . import workload as rc_workload
from .schemas import ApplyRequest, LandscapeRequest, RunRequest, ZipRequest

router = APIRouter(tags=['research-contour'])
PREFIX = '/api/research-contour'
PAGE = Path(__file__).resolve().parents[1] / 'static' / 'research_contour' / 'index.html'
viewer = require_roles('operator', 'admin')
admin_only = require_roles('admin')

DES_NOTE = ('В Simulation Lab (DES, вкладка «AI-лаборатория») политика hybrid_bpso — упрощённая модель: '
            'константный масштаб пропускной способности 0,9 (simulation/engine.py, POLICY_CAPACITY), а не запуск роя. '
            'Здесь запускается настоящий BPSO модуля MetaPlanner.')


def _err(exc: store.StoreError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=exc.detail)


@router.get('/research-contour', include_in_schema=False)
def research_contour_page() -> FileResponse:
    return FileResponse(PAGE)


@router.get(PREFIX + '/meta')
def meta(user: dict = Depends(viewer)) -> dict:
    return {
        'defaults': engine.default_request(),
        'yaml_params': engine.default_params(),
        'limits': {k: list(v) for k, v in engine.LIMITS.items()},
        'strategies': [{'id': s, **engine.STRATEGIES[s]} for s in engine.STRATEGY_ORDER],
        'preset_seeds': engine.PRESET_SEEDS,
        'reference': engine.REFERENCE,
        'environment': engine.environment(),
        'settings': {
            'max_workers': jobs.MANAGER.max_workers,
            'max_evals': store.env_int('RC_MAX_EVALS', engine.DEFAULT_MAX_EVALS),
            'job_timeout_s': jobs.MANAGER.timeout_s,
            'max_runs': store.env_int('RC_MAX_RUNS', 200),
            'sec_per_eval': engine.SEC_PER_EVAL,
        },
        'user': {'username': user.get('username'), 'role': user.get('role')},
        'des_note': DES_NOTE,
        'table12_columns': [{'key': k, 'label': v} for k, v in engine.TABLE12_COLUMNS],
        'metric_labels': engine.METRIC_LABELS,
    }


@router.get(PREFIX + '/workload')
def workload(preset: str = Query('chapter4'), scale: float = Query(1.0, ge=0.5, le=2.0),
             user: dict = Depends(viewer)) -> dict:
    if preset != rc_workload.PRESET_ID:
        raise HTTPException(status_code=404, detail='Неизвестный пресет нагрузки (доступен только «chapter4» — гл. 4).')
    wl = {'scale': scale} if abs(scale - 1.0) > 1e-12 else None
    return rc_workload.preset_payload(engine.default_config_dict(), wl)


@router.post(PREFIX + '/runs', status_code=202)
def create_run(payload: RunRequest, user: dict = Depends(viewer)):
    try:
        req = payload.normalized()
        config = engine.build_config_dict(req['params'], req.get('workload'))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    est = engine.estimate_evals(req)
    bound = engine.bound_evals(req)
    max_evals = store.env_int('RC_MAX_EVALS', engine.DEFAULT_MAX_EVALS)
    if bound > max_evals:
        raise HTTPException(status_code=422, detail=(
            f'Верхняя граница числа вычислений F = {bound} больше лимита RC_MAX_EVALS = {max_evals}. '
            'Уменьшите число seed, частиц, итераций или шагов локального поиска.'))
    cfg_hash = engine.config_hash(req)
    est_seconds = round(est * engine.SEC_PER_EVAL, 1)
    if not payload.force:
        existing = store.find_by_hash(cfg_hash)
        if existing is not None:
            existing = jobs.reconcile(existing)
            if existing.get('status') in ('queued', 'running', 'done'):
                return JSONResponse(status_code=200, content={
                    'run_id': existing['run_id'], 'status': existing['status'], 'existing': True,
                    'est_evals': existing.get('est_evals'), 'est_seconds': existing.get('est_seconds'),
                    'config_hash': cfg_hash})
    rec = store.create_run(req, cfg_hash, config, user=user.get('username') or '?', est_evals=est,
                           est_seconds=est_seconds, reference_setup=engine.is_reference_setup(req),
                           environment=engine.environment())
    try:
        jobs.MANAGER.submit(rec['run_id'])
    except jobs.QueueFull:
        store.update_run(rec['run_id'], status='failed', error='Очередь заданий заполнена.')
        raise HTTPException(status_code=429, detail=f'В очереди уже {jobs.MAX_QUEUE} заданий — дождитесь завершения.')
    return {'run_id': rec['run_id'], 'status': 'queued', 'existing': False, 'est_evals': est,
            'bound_evals': bound, 'est_seconds': est_seconds, 'config_hash': cfg_hash,
            'queue_position': jobs.MANAGER.queue_position(rec['run_id'])}


@router.get(PREFIX + '/runs')
def list_runs(status: Optional[str] = None, strategy: Optional[str] = None, matches: Optional[bool] = None,
              date_from: Optional[str] = None, date_to: Optional[str] = None,
              offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
              user: dict = Depends(viewer)) -> dict:
    return store.list_runs(status=status, strategy=strategy, matches=matches, date_from=date_from, date_to=date_to,
                           offset=offset, limit=limit)


@router.get(PREFIX + '/runs/{run_id}')
def get_run(run_id: str, user: dict = Depends(viewer)) -> dict:
    try:
        rec = jobs.reconcile(store.read_run(run_id))
        rec['progress'] = store.read_progress(run_id) if rec.get('status') in ('queued', 'running') else None
        rec['queue_position'] = jobs.MANAGER.queue_position(run_id)
        rec.pop('traceback', None)
        rec['reproduce'] = store.reproduce_command(rec)
        rec['artifacts'] = {
            'frames': f'{PREFIX}/runs/{run_id}/frames',
            'analysis': f'{PREFIX}/runs/{run_id}/analysis',
            'export_json': f'{PREFIX}/runs/{run_id}/export?format=json',
            'export_csv': f'{PREFIX}/runs/{run_id}/export?format=csv',
            'export_zip': f'{PREFIX}/runs/{run_id}/export?format=zip',
        }
        return rec
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.get(PREFIX + '/runs/{run_id}/frames')
def frames(run_id: str, after: int = Query(-1, ge=-1), user: dict = Depends(viewer)) -> dict:
    try:
        out = store.read_frames(run_id, after)
        rec = store.read_run(run_id)
        out['status'] = rec.get('status')
        out['progress'] = store.read_progress(run_id)
        return out
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.get(PREFIX + '/runs/{run_id}/analysis')
def analysis(run_id: str, user: dict = Depends(viewer)) -> dict:
    try:
        data = store.read_analysis(run_id)
    except store.StoreError as exc:
        raise _err(exc) from exc
    if data is None:
        raise HTTPException(status_code=404, detail='Данные графиков появятся после завершения прогона.')
    return data


@router.post(PREFIX + '/runs/{run_id}/cancel')
def cancel(run_id: str, user: dict = Depends(viewer)) -> dict:
    try:
        rec = store.read_run(run_id)
    except store.StoreError as exc:
        raise _err(exc) from exc
    if rec.get('status') not in ('queued', 'running'):
        raise HTTPException(status_code=409, detail=f"Прогон уже завершён (статус {rec.get('status')}).")
    state = jobs.MANAGER.cancel(run_id)
    if state != 'cancelled':
        rec = jobs.reconcile(store.read_run(run_id))
        if rec.get('status') in ('queued', 'running'):
            store.update_run(run_id, status='cancelled', error='Отменено пользователем.')
    return {'run_id': run_id, 'status': 'cancelled'}


@router.get(PREFIX + '/runs/{run_id}/export')
def export(run_id: str, format: str = Query('json', pattern='^(json|csv|zip)$'),
           table: str = Query('summary', pattern='^(summary|per_seed|convergence)$'),
           user: dict = Depends(viewer)) -> Response:
    try:
        rec = store.read_run(run_id)
        if rec.get('status') != 'done':
            raise store.StoreError(409, 'Экспорт доступен после завершения прогона.')
        if format == 'json':
            return Response(store.export_json(rec), media_type='application/json',
                            headers={'Content-Disposition': f'attachment; filename="run_{run_id}.json"'})
        if format == 'csv':
            if table == 'summary':
                data = store.csv_summary(rec)
            elif table == 'per_seed':
                data = store.csv_per_seed(rec)
            else:
                data = store.csv_convergence(store.read_analysis(run_id))
            return Response(data, media_type='text/csv; charset=utf-8',
                            headers={'Content-Disposition': f'attachment; filename="{table}_{run_id}.csv"'})
        name, data = store.build_zip(run_id, None, _console(run_id))
        return Response(data, media_type='application/zip', headers={'Content-Disposition': f'attachment; filename="{name}"'})
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.post(PREFIX + '/runs/{run_id}/export/zip')
def export_zip(run_id: str, payload: ZipRequest, user: dict = Depends(viewer)) -> Response:
    pngs = {}
    for name, url in payload.pngs.items():
        raw = url.split(',', 1)[1] if url.startswith('data:') else url
        try:
            pngs[name] = base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(status_code=400, detail=f'Рисунок {name}: некорректный base64.') from exc
        if len(pngs[name]) > 8 * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f'Рисунок {name} больше 8 МБ.')
    try:
        rec = store.read_run(run_id)
        if rec.get('status') != 'done':
            raise store.StoreError(409, 'Экспорт доступен после завершения прогона.')
        name, data = store.build_zip(run_id, pngs, _console(run_id))
    except store.StoreError as exc:
        raise _err(exc) from exc
    return Response(data, media_type='application/zip', headers={'Content-Disposition': f'attachment; filename="{name}"'})


def _console(run_id: str) -> str:
    path = store.run_path(run_id) / 'console.txt'
    head = f'$ {store.reproduce_command(store.read_run(run_id))}\n'
    return head + (path.read_text(encoding='utf-8') if path.exists() else '')


@router.get(PREFIX + '/runs/{run_id}/figure/{name}.png')
def figure(run_id: str, name: str, user: dict = Depends(viewer)) -> Response:
    if not store.PNG_NAME_RE.match(name):
        raise HTTPException(status_code=400, detail='Некорректное имя рисунка.')
    try:
        store.run_path(run_id)
    except store.StoreError as exc:
        raise _err(exc) from exc
    from . import figures
    if not figures.available():
        raise HTTPException(status_code=501, detail=(
            'Серверная отрисовка PNG не установлена (необязательный extra: pip install -r requirements-research.txt). '
            'Используйте кнопку «PNG» у графика — клиентский снимок 1600×900.'))
    try:
        data = figures.render(run_id, name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f'Рисунок {name} не поддерживается.') from exc
    except store.StoreError as exc:
        raise _err(exc) from exc
    return Response(data, media_type='image/png')


@router.post(PREFIX + '/landscape')
def landscape(payload: LandscapeRequest, user: dict = Depends(viewer)) -> dict:
    try:
        rec = store.read_run(payload.run_id)
        if rec.get('status') != 'done':
            raise store.StoreError(409, 'Срез строится по завершённому прогону.')
        vectors = store.read_vectors(payload.run_id) or {}
        strategy = payload.strategy or next((s for s in ('hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search', 'greedy', 'conservative')
                                             if s in vectors), None)
        if strategy is None or strategy not in vectors:
            raise store.StoreError(422, 'В прогоне нет плана выбранной стратегии.')
        seed = int(rec['seeds'][0])
        cfg = engine.make_cfg(rec['config'], seed=seed)
        t0 = time.perf_counter()
        out = engine.landscape(cfg, vectors[strategy][str(seed)], K=payload.K, direction_seed=payload.direction_seed)
        out.update(strategy=strategy, seed=seed, elapsed_s=time.perf_counter() - t0)
        store.write_json_atomic(store.run_path(payload.run_id) / f'landscape_K{payload.K}_d{payload.direction_seed}.json', out)
        return out
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.get(PREFIX + '/table12')
def table12(run_id: Optional[str] = None, user: dict = Depends(viewer)) -> dict:
    try:
        if run_id:
            rec = store.read_run(run_id)
        else:
            rec = next((r for r in store.iter_runs() if r.get('status') == 'done' and r.get('deterministic_table12')), None)
            if rec is None:
                raise store.StoreError(404, 'Нет прогона с таблицей 13 — нажмите «Воспроизвести таблицу 13».')
    except store.StoreError as exc:
        raise _err(exc) from exc
    if not rec.get('deterministic_table12'):
        raise HTTPException(status_code=404, detail='В этом прогоне таблица 13 не считалась (нужны три стратегии таблицы 13).')
    return {'run_id': rec['run_id'], 'columns': [{'key': k, 'label': v} for k, v in engine.TABLE12_COLUMNS],
            'rows': rec['deterministic_table12'], 'matches_reference': rec.get('matches_reference'),
            'reference': engine.REFERENCE['table12'], 'tolerance': engine.REFERENCE['tolerance']}


@router.get(PREFIX + '/runs/{run_id}/apply-preview')
def apply_preview(run_id: str, strategy: str = 'hybrid_bpso', seed: Optional[int] = None,
                  noise_n: int = Query(100, ge=0, le=300),
                  user: dict = Depends(admin_only)) -> dict:
    if strategy not in engine.STRATEGIES:
        raise HTTPException(status_code=422, detail='Неизвестная стратегия.')
    try:
        return rc_apply.preview(run_id, strategy, seed, noise_n)
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.post(PREFIX + '/runs/{run_id}/apply')
def apply_run(run_id: str, payload: ApplyRequest, user: dict = Depends(admin_only)) -> dict:
    try:
        return rc_apply.apply_plan(run_id, payload.strategy, payload.seed, user.get('username') or '?')
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.get(PREFIX + '/applied')
def applied(user: dict = Depends(admin_only)) -> dict:
    return {'items': rc_apply.applications()}


@router.post(PREFIX + '/applied/{backup_id}/rollback')
def rollback(backup_id: str, user: dict = Depends(admin_only)) -> dict:
    try:
        return rc_apply.rollback(backup_id, user.get('username') or '?')
    except store.StoreError as exc:
        raise _err(exc) from exc


@router.delete(PREFIX + '/runs/{run_id}')
def delete_run(run_id: str, user: dict = Depends(admin_only)) -> dict:
    try:
        rec = store.read_run(run_id)
        if rec.get('status') in ('queued', 'running') and jobs.MANAGER.tracked(run_id):
            raise store.StoreError(409, 'Прогон ещё выполняется — сначала остановите его.')
        if rec.get('applied') or run_id in rc_apply.referenced_runs():
            raise store.StoreError(409, 'Прогон применялся к планировщику — удалять его нельзя (журнал применений ссылается на него).')
        store.delete_run(run_id)
    except store.StoreError as exc:
        raise _err(exc) from exc
    return {'run_id': run_id, 'status': 'deleted'}
