"""Экспорт заявок (JSON/CSV), датасета и последнего исследовательского прогона."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from app.db import get_connection
from app.research.generator import load_dataset, load_manifest
from app.research.service import load_latest_research_run


def export_tickets_json(scope_sql: str | None = None, scope_params: list[Any] | tuple = ()) -> dict[str, Any]:
    """scope_sql — ограничение контура (alias t), см. repository.ticket_scope_clause."""
    where = f' WHERE {scope_sql}' if scope_sql else ''
    sub_scope = f' WHERE ticket_id IN (SELECT t.id FROM tickets t{where})' if scope_sql else ''
    params = list(scope_params)
    conn = get_connection()
    try:
        tickets = [dict(row) for row in conn.execute(f'SELECT t.* FROM tickets t{where} ORDER BY t.id ASC', params).fetchall()]
        suggestions = [dict(row) for row in conn.execute(f'SELECT * FROM ai_suggestions{sub_scope} ORDER BY id ASC', params).fetchall()]
        events = [dict(row) for row in conn.execute(f'SELECT * FROM ticket_events{sub_scope} ORDER BY id ASC', params).fetchall()]
    finally:
        conn.close()
    return {
        'exported_at': _utc_now(),
        'tickets': tickets,
        'ai_suggestions': suggestions,
        'ticket_events': events,
        'counts': {
            'tickets': len(tickets),
            'ai_suggestions': len(suggestions),
            'ticket_events': len(events),
        },
    }


def export_tickets_csv(scope_sql: str | None = None, scope_params: list[Any] | tuple = ()) -> str:
    where = f' WHERE {scope_sql}' if scope_sql else ''
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                t.id, t.title, t.description, t.reporter, t.department, t.impacted_users,
                t.status, t.category, t.priority, t.assigned_group, t.ai_confidence,
                t.needs_human_review, t.operator_decision, t.created_at, t.updated_at
            FROM tickets t
            """ + where + """
            ORDER BY t.id ASC
            """,
            list(scope_params),
        ).fetchall()
    finally:
        conn.close()

    buffer = io.StringIO()
    fieldnames = [
        'id',
        'title',
        'description',
        'reporter',
        'department',
        'impacted_users',
        'status',
        'category',
        'priority',
        'assigned_group',
        'ai_confidence',
        'needs_human_review',
        'operator_decision',
        'created_at',
        'updated_at',
    ]
    if rows:
        # keep DB column order when available
        fieldnames = list(rows[0].keys())
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, extrasaction='ignore')
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(row))
    return buffer.getvalue()


def export_dataset_bundle() -> dict[str, Any]:
    return {
        'exported_at': _utc_now(),
        'manifest': load_manifest(),
        'dataset': load_dataset(),
    }


def export_research_run_bundle() -> dict[str, Any]:
    latest = load_latest_research_run()
    if not latest:
        raise FileNotFoundError('Research artifacts not found')
    run_id = latest['summary']['run_id']
    root = Path(__file__).resolve().parents[2] / 'research_runs' / run_id
    bundle = {
        'exported_at': _utc_now(),
        'summary': latest['summary'],
        'metrics': latest['metrics'],
        'cases': latest.get('cases', []),
        'report_markdown': latest.get('report_markdown', ''),
    }
    for name in ('cases.csv', 'metrics.json', 'summary.json'):
        path = root / name
        if path.exists():
            bundle[name.replace('.', '_')] = path.read_text(encoding='utf-8')
    return bundle


def _utc_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()