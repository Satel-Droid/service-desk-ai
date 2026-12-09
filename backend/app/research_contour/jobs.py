"""Очередь заданий исследовательского контура: отдельный процесс-воркер (spawn), FIFO, отмена, таймаут.

CPU-bound расчёт не блокирует uvicorn: каждый прогон идёт в отдельном процессе
``multiprocessing`` (контекст ``spawn``). ``RC_MAX_WORKERS`` (по умолчанию 1) —
одновременных прогонов, в очереди ≤ 5 заданий, ``RC_JOB_TIMEOUT_S`` = 900.
Воркер пишет ``progress.json`` и ``frames.jsonl`` по итерациям и итог в ``run.json``.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import threading
import time
import traceback
from collections import deque
from pathlib import Path
from typing import Any

from . import store

MAX_QUEUE = 5


class QueueFull(Exception):
    pass


def worker_main(run_dir: str) -> None:
    """Точка входа процесса-воркера (верхнего уровня — для spawn)."""
    path = Path(run_dir)
    run_file = path / 'run.json'
    record = json.loads(run_file.read_text(encoding='utf-8'))
    record['status'] = 'running'
    record['started_at'] = store.now_pair()[0]
    store.write_json_atomic(run_file, record)
    frames_fh = (path / 'frames.jsonl').open('a', encoding='utf-8')
    counter = {'k': 0, 'last_progress': 0.0}

    def on_frame(frame: dict[str, Any]) -> None:
        frame = {'k': counter['k'], **frame}
        counter['k'] += 1
        frames_fh.write(json.dumps(frame, ensure_ascii=False) + '\n')
        frames_fh.flush()

    def on_progress(progress: dict[str, Any]) -> None:
        now = time.monotonic()
        if now - counter['last_progress'] < 0.2 and progress.get('iteration') not in (0, None):
            return
        counter['last_progress'] = now
        store.write_json_atomic(path / 'progress.json', progress)

    try:
        from . import engine
        import numpy as np

        result = engine.run_experiment(record['request'], on_frame=on_frame, on_progress=on_progress)
        positions = result.pop('_positions', {})
        if positions:
            np.savez_compressed(path / 'positions.npz', **positions)
        analysis = result.pop('analysis')
        store.write_json_atomic(path / 'analysis.json', analysis)
        store.write_json_atomic(path / 'vectors.json', result.pop('vectors'))
        try:
            import resource
            rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        except Exception:  # pragma: no cover - не Linux
            rss_mb = None
        timing = result.pop('timing')
        timing['max_rss_mb'] = rss_mb
        console = engine.format_console(result)
        (path / 'console.txt').write_text(console, encoding='utf-8')
        record = json.loads(run_file.read_text(encoding='utf-8'))
        record.update(
            status='done',
            finished_at=store.now_pair()[0],
            config=result['config'],
            results=result['results'],
            comparisons=result['comparisons'],
            deterministic_table12=result['deterministic_table12'],
            matches_reference=result['matches_reference'],
            timing=timing,
        )
        store.write_json_atomic(run_file, record)
    except Exception as exc:  # pragma: no cover - проверяется через статус failed
        record = json.loads(run_file.read_text(encoding='utf-8'))
        record.update(status='failed', finished_at=store.now_pair()[0],
                      error=f'{type(exc).__name__}: {exc}', traceback=traceback.format_exc()[-4000:])
        store.write_json_atomic(run_file, record)
    finally:
        frames_fh.close()


class JobManager:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._queue: deque[str] = deque()
        self._running: dict[str, tuple[Any, float]] = {}
        self._thread: threading.Thread | None = None
        self._ctx = mp.get_context('spawn')

    @property
    def max_workers(self) -> int:
        return max(1, store.env_int('RC_MAX_WORKERS', 1))

    @property
    def timeout_s(self) -> int:
        return max(1, store.env_int('RC_JOB_TIMEOUT_S', 900))

    def tracked(self, run_id: str) -> bool:
        with self._lock:
            return run_id in self._running or run_id in self._queue

    def queue_position(self, run_id: str) -> int | None:
        with self._lock:
            try:
                return list(self._queue).index(run_id) + 1
            except ValueError:
                return None

    def submit(self, run_id: str) -> None:
        with self._lock:
            if len(self._queue) >= MAX_QUEUE:
                raise QueueFull()
            self._queue.append(run_id)
            self._ensure_thread()
        self._tick()

    def cancel(self, run_id: str) -> str:
        with self._lock:
            if run_id in self._queue:
                self._queue.remove(run_id)
                store.update_run(run_id, status='cancelled', finished_at=store.now_pair()[0], error='Отменено до запуска.')
                return 'cancelled'
            item = self._running.pop(run_id, None)
        if item is None:
            return 'not_running'
        proc, _ = item
        proc.terminate()
        proc.join(5)
        if proc.is_alive():  # pragma: no cover
            proc.kill()
            proc.join(2)
        store.update_run(run_id, status='cancelled', finished_at=store.now_pair()[0], error='Отменено пользователем.')
        self._tick()
        return 'cancelled'

    def _ensure_thread(self) -> None:
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._loop, name='rc-jobs', daemon=True)
            self._thread.start()

    def _loop(self) -> None:
        while True:
            time.sleep(0.2)
            self._tick()
            with self._lock:
                if not self._queue and not self._running:
                    self._thread = None
                    return

    def _tick(self) -> None:
        with self._lock:
            for run_id, (proc, started) in list(self._running.items()):
                if not proc.is_alive():
                    proc.join(0.1)
                    self._running.pop(run_id, None)
                    rec = _safe_read(run_id)
                    if rec and rec.get('status') not in ('done', 'failed', 'cancelled'):
                        store.update_run(run_id, status='failed', finished_at=store.now_pair()[0],
                                         error=f'Процесс расчёта завершился с кодом {proc.exitcode}.')
                elif time.monotonic() - started > self.timeout_s:
                    proc.terminate()
                    proc.join(5)
                    self._running.pop(run_id, None)
                    store.update_run(run_id, status='failed', finished_at=store.now_pair()[0],
                                     error=f'Превышен таймаут задания ({self.timeout_s} с).')
            while self._queue and len(self._running) < self.max_workers:
                run_id = self._queue.popleft()
                try:
                    path = store.run_path(run_id)
                except store.StoreError:
                    continue
                proc = self._ctx.Process(target=worker_main, args=(str(path),), name=f'rc-{run_id}', daemon=True)
                proc.start()
                self._running[run_id] = (proc, time.monotonic())

    def shutdown(self) -> None:  # для тестов
        with self._lock:
            for run_id in list(self._queue):
                self._queue.remove(run_id)
            items = list(self._running.items())
            self._running.clear()
        for _, (proc, _) in items:
            proc.terminate()
            proc.join(5)


def _safe_read(run_id: str) -> dict[str, Any] | None:
    try:
        return store.read_run(run_id)
    except store.StoreError:
        return None


MANAGER = JobManager()


def reconcile(rec: dict[str, Any]) -> dict[str, Any]:
    """Записи queued/running, которых нет в очереди этого процесса (сервер перезапускался) → failed."""
    if rec.get('status') in ('queued', 'running') and not MANAGER.tracked(rec['run_id']):
        # даём воркеру мгновение на запись финального статуса
        time.sleep(0.05)
        fresh = _safe_read(rec['run_id']) or rec
        if fresh.get('status') in ('queued', 'running') and not MANAGER.tracked(rec['run_id']):
            return store.update_run(rec['run_id'], status='failed', finished_at=store.now_pair()[0],
                                    error='Прогон прерван: сервер был перезапущен.')
        return fresh
    return rec

