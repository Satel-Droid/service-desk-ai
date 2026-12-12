"""Слой доступа к данным (SQL поверх sqlite3) — единственное место с запросами к БД.

Пароли хранятся как PBKDF2-SHA256 (``hash_password`` / ``_verify_password``),
сессии — случайные токены с TTL (``SESSION_TTL_HOURS``). Здесь же CRUD заявок,
комментариев, вложений, событий, AI-подсказок, политики триажа и пользователей,
а также агрегаты для дашбордов.
"""
from __future__ import annotations

import json
import re
import secrets
import hashlib
import hmac
from datetime import timedelta
from typing import Any

from app.agents.orchestrator import run as run_ai_orchestrator
from app.agents.sla_risk import score_ticket_risk
from app.config import settings
from app.db import get_connection, utc_now, utc_now_iso
from app.knowledge.service import search_knowledge, ticket_knowledge_pack
from app.policy import normalize_policy


def _boolify(value: Any) -> bool:
    return bool(value) if value is not None else False


def _normalize_ticket_row(row: dict[str, Any]) -> dict[str, Any]:
    ticket = dict(row)
    ticket['needs_human_review'] = _boolify(ticket.get('needs_human_review'))
    return ticket


def _deserialize_citations(value: Any) -> list[dict[str, Any]]:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        payload = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    return payload if isinstance(payload, list) else []


def _deserialize_string_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    try:
        payload = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    return [str(item) for item in payload] if isinstance(payload, list) else []


def _text_excerpt(value: Any, limit: int = 240) -> str:
    text = re.sub(r'\s+', ' ', str(value or '')).strip()
    return text[:limit]


def _serialize_policy_row(row: Any) -> dict[str, Any]:
    payload = normalize_policy(
        {
            'auto_accept_threshold': row['auto_accept_threshold'],
            'low_data_min_description_chars': row['low_data_min_description_chars'],
            'mandatory_review_categories': _deserialize_string_list(row['mandatory_review_categories_json']),
            'mandatory_review_priorities': _deserialize_string_list(row['mandatory_review_priorities_json']),
        }
    )
    payload['updated_at'] = row['updated_at'] if 'updated_at' in row.keys() else row['created_at']
    payload['updated_by_user_id'] = row['updated_by_user_id'] if 'updated_by_user_id' in row.keys() else row['created_by_user_id']
    if 'updated_by_name' in row.keys():
        payload['updated_by_name'] = row['updated_by_name']
    if 'revision_id' in row.keys():
        payload['current_revision_id'] = row['revision_id']
    if 'id' in row.keys() and 'created_at' in row.keys():
        payload['revision_id'] = row['id']
        payload['action'] = row['action']
        payload['rollback_from_revision_id'] = row['rollback_from_revision_id']
        payload['created_at'] = row['created_at']
        payload['created_by_name'] = row['created_by_name']
    return payload


_POLICY_FIELD_LABELS = {
    'auto_accept_threshold': 'Порог auto-accept',
    'low_data_min_description_chars': 'Low-data trigger',
    'mandatory_review_categories': 'Категории review',
    'mandatory_review_priorities': 'Приоритеты review',
}


def _format_policy_value(field: str, value: Any) -> str:
    if field == 'auto_accept_threshold':
        return f"{float(value):.2f}"
    if field == 'low_data_min_description_chars':
        return str(int(value))
    if isinstance(value, list):
        return ', '.join(str(item) for item in value) or 'нет'
    return str(value or '—')


def _build_policy_changes(current: dict[str, Any], previous: dict[str, Any] | None) -> list[dict[str, Any]]:
    if previous is None:
        return [
            {
                'field': 'baseline',
                'label': 'Базовая ревизия',
                'before': None,
                'after': 'baseline',
                'before_display': '—',
                'after_display': 'Начальное состояние policy',
            }
        ]

    changes: list[dict[str, Any]] = []
    for field in (
        'auto_accept_threshold',
        'low_data_min_description_chars',
        'mandatory_review_categories',
        'mandatory_review_priorities',
    ):
        before = previous.get(field)
        after = current.get(field)
        if isinstance(before, list) or isinstance(after, list):
            before_list = list(before or [])
            after_list = list(after or [])
            if before_list == after_list:
                continue
            changes.append(
                {
                    'field': field,
                    'label': _POLICY_FIELD_LABELS[field],
                    'before': before_list,
                    'after': after_list,
                    'before_display': _format_policy_value(field, before_list),
                    'after_display': _format_policy_value(field, after_list),
                    'added': [item for item in after_list if item not in before_list],
                    'removed': [item for item in before_list if item not in after_list],
                }
            )
            continue

        if before == after:
            continue
        changes.append(
            {
                'field': field,
                'label': _POLICY_FIELD_LABELS[field],
                'before': before,
                'after': after,
                'before_display': _format_policy_value(field, before),
                'after_display': _format_policy_value(field, after),
            }
        )
    return changes


def _build_policy_change_summary(item: dict[str, Any]) -> str:
    changes = item.get('changes') or []
    if not changes:
        summary = 'Изменений относительно предыдущей ревизии нет.'
    elif changes[0]['field'] == 'baseline':
        summary = 'Начальная baseline policy для операционного контура.'
    else:
        parts: list[str] = []
        for change in changes:
            if 'added' in change or 'removed' in change:
                deltas: list[str] = []
                if change.get('added'):
                    deltas.append(f"+ {', '.join(change['added'])}")
                if change.get('removed'):
                    deltas.append(f"- {', '.join(change['removed'])}")
                parts.append(f"{change['label']}: {'; '.join(deltas) or change['after_display']}")
            else:
                parts.append(f"{change['label']}: {change['before_display']} -> {change['after_display']}")
        summary = ' | '.join(parts)
    if item.get('action') == 'rollback' and item.get('rollback_from_revision_id'):
        summary = f"Rollback from #{item['rollback_from_revision_id']} | {summary}"
    return summary


def _ticket_terms(value: str) -> set[str]:
    words = re.findall(r'[\w-]+', (value or '').lower(), flags=re.UNICODE)
    return {word for word in words if len(word) >= 3}


def _row_value(row: Any, key: str, default: Any = None) -> Any:
    keys = row.keys() if hasattr(row, 'keys') else ()
    return row[key] if key in keys else default


def _serialize_user(row: Any) -> dict[str, Any]:
    role = row['role']
    return {
        'id': row['id'],
        'username': row['username'],
        'full_name': row['full_name'],
        'role': role,
        'is_total_operator': bool(role == 'operator' and _row_value(row, 'is_total_operator', 0)),
    }


STAFF_ROLES = {'operator', 'admin'}
PUBLIC_EVENT_TYPES = {'ticket_created', 'status_changed'}
ROLE_LABELS = {'admin': 'Администратор', 'operator': 'Оператор', 'requester': 'Заявитель'}


class ContourError(ValueError):
    """Нарушение правил контуров сервисных служб (выбор оператора при создании заявки и т.п.)."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _is_staff(user: dict[str, Any] | None) -> bool:
    return bool(user and str(user.get('role') or '') in STAFF_ROLES)


def is_total_operator(user: dict[str, Any] | None) -> bool:
    return bool(user and user.get('role') == 'operator' and user.get('is_total_operator'))


def sees_all_tickets(viewer: dict[str, Any] | None) -> bool:
    """None = системный вызов; admin и Total operator видят все контуры."""
    if viewer is None:
        return True
    return viewer.get('role') == 'admin' or is_total_operator(viewer)


def ticket_scope_clause(viewer: dict[str, Any] | None, alias: str = 't') -> tuple[str | None, list[Any]]:
    """SQL-ограничение видимости заявок для пользователя (единая точка для всех списков/выгрузок).

    admin / Total operator — без ограничений; оператор сервисной службы — только свой контур;
    заявитель (и любая иная роль) — только свои заявки.
    """
    if sees_all_tickets(viewer):
        return None, []
    if viewer.get('role') == 'operator':
        return f'{alias}.service_operator_id = ?', [viewer['id']]
    return f'{alias}.requester_id = ?', [viewer['id']]


def _ticket_is_visible_to_user(ticket_row: Any, viewer: dict[str, Any] | None) -> bool:
    if not ticket_row:
        return False
    if sees_all_tickets(viewer):
        return True
    if viewer.get('role') == 'operator':
        return _row_value(ticket_row, 'service_operator_id') == viewer['id']
    return ticket_row['requester_id'] == viewer['id']


def _sanitize_attachment_payload(item: dict[str, Any], viewer: dict[str, Any] | None) -> dict[str, Any]:
    if viewer is None or _is_staff(viewer):
        return item
    return {
        'id': item['id'],
        'ticket_id': item['ticket_id'],
        'original_name': item['original_name'],
        'mime_type': item['mime_type'],
        'size_bytes': item['size_bytes'],
        'created_at': item['created_at'],
        'uploaded_by_name': item.get('uploaded_by_name'),
        'uploaded_by_role': item.get('uploaded_by_role'),
    }


def _sanitize_ticket_summary(ticket: dict[str, Any], viewer: dict[str, Any] | None) -> dict[str, Any]:
    if viewer is None or _is_staff(viewer):
        return ticket
    return {
        'id': ticket['id'],
        'title': ticket['title'],
        'description': ticket['description'],
        'reporter': ticket.get('reporter'),
        'department': ticket.get('department'),
        'impacted_users': ticket.get('impacted_users'),
        'asset_id': ticket.get('asset_id'),
        'location': ticket.get('location'),
        'source_channel': ticket.get('source_channel'),
        'status': ticket.get('status'),
        'category': ticket.get('category'),
        'priority': ticket.get('priority'),
        'service_operator_id': ticket.get('service_operator_id'),
        'service_operator_name': ticket.get('service_operator_name'),
        'created_at': ticket.get('created_at'),
        'updated_at': ticket.get('updated_at'),
    }


def _sanitize_ticket_detail(ticket: dict[str, Any], viewer: dict[str, Any] | None) -> dict[str, Any]:
    if viewer is None or _is_staff(viewer):
        return ticket

    public_ticket = _sanitize_ticket_summary(ticket, viewer)
    public_ticket['requester_name'] = ticket.get('requester_name')
    public_ticket['requester_role'] = ticket.get('requester_role')
    public_ticket['comments'] = [
        comment for comment in ticket.get('comments', [])
        if comment.get('visibility') == 'public'
    ]
    public_ticket['events'] = [
        {
            'id': event['id'],
            'event_type': event['event_type'],
            'title': event['title'],
            'created_at': event['created_at'],
        }
        for event in ticket.get('events', [])
        if event.get('event_type') in PUBLIC_EVENT_TYPES
    ]
    public_ticket['attachments'] = [
        _sanitize_attachment_payload(attachment, viewer)
        for attachment in ticket.get('attachments', [])
    ]
    public_ticket['suggestions'] = []
    public_ticket['latest_suggestion'] = None
    return public_ticket


_PASSWORD_SCHEME = 'pbkdf2_sha256'
_PASSWORD_ITERATIONS = 120_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        _PASSWORD_ITERATIONS,
    )
    return f'{_PASSWORD_SCHEME}${_PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}'


def _verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False

    if stored_hash.startswith(f'{_PASSWORD_SCHEME}$'):
        parts = stored_hash.split('$')
        if len(parts) != 4:
            return False
        _, raw_iterations, raw_salt, raw_digest = parts
        try:
            iterations = int(raw_iterations)
            salt = bytes.fromhex(raw_salt)
            expected_digest = bytes.fromhex(raw_digest)
        except (TypeError, ValueError):
            return False

        candidate = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            iterations,
        )
        return hmac.compare_digest(candidate, expected_digest)

    # Legacy fallback for old plaintext rows. They are re-hashed on successful login.
    return hmac.compare_digest(password, stored_hash)


def _log_event(
    conn,
    ticket_id: int,
    *,
    event_type: str,
    title: str,
    description: str,
    actor_name: str,
    actor_role: str,
    created_at: str | None = None,
) -> None:
    conn.execute(
        """
        INSERT INTO ticket_events (
            ticket_id, event_type, title, description, actor_name, actor_role, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ticket_id,
            event_type,
            title,
            description,
            actor_name,
            actor_role,
            created_at or utc_now_iso(),
        ),
    )


def list_demo_accounts() -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        'SELECT id, username, full_name, role FROM users ORDER BY id'
    ).fetchall()
    conn.close()

    # Пароли берутся из окружения (DEMO_*_PASSWORD), в коде их нет.
    from app.config import demo_account_passwords

    passwords = demo_account_passwords()
    return [
        {
            **_serialize_user(row),
            'password': passwords.get(row['username']),
        }
        for row in rows
    ]


def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT id, username, full_name, role, is_total_operator, password
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()
    if not row:
        conn.close()
        return None

    if not _verify_password(password, row['password']):
        conn.close()
        return None

    if not str(row['password']).startswith(f'{_PASSWORD_SCHEME}$'):
        conn.execute(
            'UPDATE users SET password = ? WHERE id = ?',
            (hash_password(password), row['id']),
        )
        conn.commit()
    conn.close()
    return _serialize_user(row)


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = (utc_now() + timedelta(hours=settings.session_ttl_hours)).isoformat()
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO sessions (token, user_id, expires_at, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (token, user_id, expires_at, utc_now_iso()),
    )
    conn.commit()
    conn.close()
    return token


def get_user_by_token(token: str) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT u.id, u.username, u.full_name, u.role, u.is_total_operator
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ? AND s.expires_at > ?
        """,
        (token, utc_now_iso()),
    ).fetchone()
    conn.close()
    return _serialize_user(row) if row else None


def delete_session(token: str) -> None:
    conn = get_connection()
    conn.execute('DELETE FROM sessions WHERE token = ?', (token,))
    conn.commit()
    conn.close()


def get_active_policy() -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT
            s.auto_accept_threshold,
            s.low_data_min_description_chars,
            s.mandatory_review_categories_json,
            s.mandatory_review_priorities_json,
            s.updated_at,
            s.updated_by_user_id,
            u.full_name AS updated_by_name,
            (
                SELECT h.id
                FROM triage_policy_history h
                ORDER BY h.id DESC
                LIMIT 1
            ) AS revision_id
        FROM triage_policy_settings s
        LEFT JOIN users u ON u.id = s.updated_by_user_id
        WHERE s.id = 1
        """
    ).fetchone()
    conn.close()

    if not row:
        return normalize_policy()

    return _serialize_policy_row(row)


def _insert_policy_history(
    conn,
    policy: dict[str, Any],
    *,
    action: str,
    actor_id: int | None,
    created_at: str,
    rollback_from_revision_id: int | None = None,
) -> int:
    return conn.execute(
        """
        INSERT INTO triage_policy_history (
            action,
            rollback_from_revision_id,
            auto_accept_threshold,
            low_data_min_description_chars,
            mandatory_review_categories_json,
            mandatory_review_priorities_json,
            created_at,
            created_by_user_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            action,
            rollback_from_revision_id,
            policy['auto_accept_threshold'],
            policy['low_data_min_description_chars'],
            json.dumps(policy['mandatory_review_categories'], ensure_ascii=False),
            json.dumps(policy['mandatory_review_priorities'], ensure_ascii=False),
            created_at,
            actor_id,
        ),
    ).lastrowid


def list_policy_history(*, limit: int = 12) -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT
            h.id,
            h.action,
            h.rollback_from_revision_id,
            h.auto_accept_threshold,
            h.low_data_min_description_chars,
            h.mandatory_review_categories_json,
            h.mandatory_review_priorities_json,
            h.created_at,
            h.created_by_user_id,
            u.full_name AS created_by_name
        FROM triage_policy_history h
        LEFT JOIN users u ON u.id = h.created_by_user_id
        ORDER BY h.id DESC
        LIMIT ?
        """,
        (limit + 1,),
    ).fetchall()
    conn.close()

    items = [_serialize_policy_row(row) for row in rows]
    current_revision_id = items[0]['revision_id'] if items else None
    for index, item in enumerate(items):
        previous = items[index + 1] if index + 1 < len(items) else None
        item['changes'] = _build_policy_changes(item, previous)
        item['changed_fields'] = [change['field'] for change in item['changes'] if change['field'] != 'baseline']
        item['change_summary'] = _build_policy_change_summary(item)
        item['is_current'] = item['revision_id'] == current_revision_id
    return items[:limit]


def update_active_policy(payload: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    policy = normalize_policy(payload)
    now_iso = utc_now_iso()
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO triage_policy_settings (
            id,
            auto_accept_threshold,
            low_data_min_description_chars,
            mandatory_review_categories_json,
            mandatory_review_priorities_json,
            updated_at,
            updated_by_user_id
        ) VALUES (1, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            auto_accept_threshold = excluded.auto_accept_threshold,
            low_data_min_description_chars = excluded.low_data_min_description_chars,
            mandatory_review_categories_json = excluded.mandatory_review_categories_json,
            mandatory_review_priorities_json = excluded.mandatory_review_priorities_json,
            updated_at = excluded.updated_at,
            updated_by_user_id = excluded.updated_by_user_id
        """,
        (
            policy['auto_accept_threshold'],
            policy['low_data_min_description_chars'],
            json.dumps(policy['mandatory_review_categories'], ensure_ascii=False),
            json.dumps(policy['mandatory_review_priorities'], ensure_ascii=False),
            now_iso,
            actor['id'],
        ),
    )
    revision_id = _insert_policy_history(
        conn,
        policy,
        action='update',
        actor_id=actor['id'],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()
    updated = get_active_policy()
    updated['updated_at'] = now_iso
    updated['updated_by_user_id'] = actor['id']
    updated['current_revision_id'] = revision_id
    return updated


def rollback_active_policy(revision_id: int, actor: dict[str, Any]) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT
            h.id AS id,
            h.action,
            h.rollback_from_revision_id,
            h.auto_accept_threshold,
            h.low_data_min_description_chars,
            h.mandatory_review_categories_json,
            h.mandatory_review_priorities_json,
            h.created_at,
            h.created_by_user_id,
            u.full_name AS created_by_name
        FROM triage_policy_history h
        LEFT JOIN users u ON u.id = h.created_by_user_id
        WHERE h.id = ?
        """,
        (revision_id,),
    ).fetchone()
    if not row:
        conn.close()
        return None

    try:
        policy = _serialize_policy_row(row)
        now_iso = utc_now_iso()
        conn.execute(
            """
            INSERT INTO triage_policy_settings (
                id,
                auto_accept_threshold,
                low_data_min_description_chars,
                mandatory_review_categories_json,
                mandatory_review_priorities_json,
                updated_at,
                updated_by_user_id
            ) VALUES (1, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                auto_accept_threshold = excluded.auto_accept_threshold,
                low_data_min_description_chars = excluded.low_data_min_description_chars,
                mandatory_review_categories_json = excluded.mandatory_review_categories_json,
                mandatory_review_priorities_json = excluded.mandatory_review_priorities_json,
                updated_at = excluded.updated_at,
                updated_by_user_id = excluded.updated_by_user_id
            """,
            (
                policy['auto_accept_threshold'],
                policy['low_data_min_description_chars'],
                json.dumps(policy['mandatory_review_categories'], ensure_ascii=False),
                json.dumps(policy['mandatory_review_priorities'], ensure_ascii=False),
                now_iso,
                actor['id'],
            ),
        )
        current_revision_id = _insert_policy_history(
            conn,
            policy,
            action='rollback',
            actor_id=actor['id'],
            created_at=now_iso,
            rollback_from_revision_id=revision_id,
        )
        conn.commit()
    finally:
        conn.close()

    updated = get_active_policy()
    updated['updated_at'] = now_iso
    updated['updated_by_user_id'] = actor['id']
    updated['current_revision_id'] = current_revision_id
    updated['rolled_back_from_revision_id'] = revision_id
    return updated


def _query_ticket_summary(where: list[str], params: list[Any]) -> list[dict[str, Any]]:
    conn = get_connection()
    query = """
        SELECT
            t.id,
            t.title,
            t.description,
            t.reporter,
            t.department,
            t.impacted_users,
            t.asset_id,
            t.location,
            t.source_channel,
            t.status,
            t.category,
            t.priority,
            t.assigned_group,
            t.assignee,
            t.ai_confidence,
            t.ai_explanation,
            t.next_step,
            t.needs_human_review,
            t.sla_due_at,
            t.sla_risk_level,
            t.sla_risk_reason,
            t.operator_decision,
            t.last_ai_run_at,
            t.service_operator_id,
            so.full_name AS service_operator_name,
            so.username AS service_operator_username,
            t.created_at,
            t.updated_at
        FROM tickets t
        LEFT JOIN users so ON so.id = t.service_operator_id
    """
    if where:
        query += ' WHERE ' + ' AND '.join(where)
    query += """
        ORDER BY
            CASE t.sla_risk_level
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                ELSE 4
            END,
            t.updated_at DESC,
            t.id DESC
    """
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [_normalize_ticket_row(dict(row)) for row in rows]


def _ticket_row_by_id(conn, ticket_id: int) -> Any:
    return conn.execute(
        """
        SELECT
            t.*,
            u.full_name AS requester_name,
            u.role AS requester_role,
            so.full_name AS service_operator_name,
            so.username AS service_operator_username
        FROM tickets t
        LEFT JOIN users u ON u.id = t.requester_id
        LEFT JOIN users so ON so.id = t.service_operator_id
        WHERE t.id = ?
        """,
        (ticket_id,),
    ).fetchone()


def list_tickets(
    *,
    status: str | None = None,
    q: str | None = None,
    assigned_group: str | None = None,
    sla_risk: str | None = None,
    needs_review: bool | None = None,
    priority: str | None = None,
    category: str | None = None,
    department: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    reporter: str | None = None,
    extraction: str | None = None,
    viewer: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    where: list[str] = []
    params: list[Any] = []

    scope_sql, scope_params = ticket_scope_clause(viewer)
    if scope_sql:
        where.append(scope_sql)
        params.extend(scope_params)
    if status:
        where.append('t.status = ?')
        params.append(status)
    if q:
        where.append(
            '(t.title LIKE ? OR t.description LIKE ? OR t.department LIKE ? OR t.asset_id LIKE ? '
            'OR t.location LIKE ? OR t.category LIKE ? OR t.reporter LIKE ? OR t.priority LIKE ?)'
        )
        like_value = f'%{q}%'
        params.extend([like_value] * 8)
    if assigned_group:
        where.append('t.assigned_group = ?')
        params.append(assigned_group)
    if sla_risk:
        where.append('t.sla_risk_level = ?')
        params.append(sla_risk)
    if needs_review is not None:
        where.append('t.needs_human_review = ?')
        params.append(1 if needs_review else 0)
    if priority:
        where.append('t.priority = ?')
        params.append(priority)
    if category:
        where.append('t.category = ?')
        params.append(category)
    if department:
        where.append('t.department LIKE ?')
        params.append(f'%{department}%')
    if date_from:
        where.append('t.created_at >= ?')
        params.append(date_from)
    if date_to:
        # inclusive end-of-day if date-only
        end = date_to if 'T' in date_to or ' ' in date_to else f'{date_to}T23:59:59'
        where.append('t.created_at <= ?')
        params.append(end)
    if reporter:
        where.append('t.reporter LIKE ?')
        params.append(f'%{reporter}%')
    if extraction:
        key = extraction.strip().lower()
        if key in {'ocr', 'ocr_text'}:
            where.append(
                'EXISTS (SELECT 1 FROM ticket_attachments a WHERE a.ticket_id = t.id AND a.extraction_status = ?)'
            )
            params.append('ocr_text')
        elif key in {'voice', 'voice_transcript'}:
            where.append(
                'EXISTS (SELECT 1 FROM ticket_attachments a WHERE a.ticket_id = t.id AND a.extraction_status = ?)'
            )
            params.append('voice_transcript')
        elif key in {'any', 'media'}:
            where.append(
                'EXISTS (SELECT 1 FROM ticket_attachments a WHERE a.ticket_id = t.id '
                "AND a.extraction_status IN ('ocr_text', 'voice_transcript'))"
            )

    return [_sanitize_ticket_summary(item, viewer) for item in _query_ticket_summary(where, params)]


def get_ticket(ticket_id: int, viewer: dict[str, Any] | None = None) -> dict[str, Any] | None:
    conn = get_connection()
    ticket_row = _ticket_row_by_id(conn, ticket_id)
    if not ticket_row:
        conn.close()
        return None
    if not _ticket_is_visible_to_user(ticket_row, viewer):
        conn.close()
        return None

    comments = conn.execute(
        """
        SELECT
            c.id,
            c.body,
            c.visibility,
            c.created_at,
            u.full_name AS author_name,
            u.role AS author_role
        FROM comments c
        LEFT JOIN users u ON u.id = c.user_id
        WHERE c.ticket_id = ?
        ORDER BY c.created_at DESC, c.id DESC
        """,
        (ticket_id,),
    ).fetchall()

    events = conn.execute(
        """
        SELECT id, event_type, title, description, actor_name, actor_role, created_at
        FROM ticket_events
        WHERE ticket_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (ticket_id,),
    ).fetchall()

    suggestions = conn.execute(
        """
        SELECT
            s.id,
            s.source,
            s.version,
            s.category,
            s.priority,
            s.assigned_group,
            s.confidence,
            s.explanation,
            s.next_step,
            s.needs_human_review,
            s.grounding_status,
            s.retrieval_query,
            s.citations_json,
            s.status,
            s.decision_reason,
            s.created_at,
            s.decided_at,
            u.full_name AS decided_by_name
        FROM ai_suggestions s
        LEFT JOIN users u ON u.id = s.decided_by_user_id
        WHERE s.ticket_id = ?
        ORDER BY s.created_at DESC, s.id DESC
        """,
        (ticket_id,),
    ).fetchall()

    attachments = conn.execute(
        """
        SELECT
            a.id,
            a.ticket_id,
            a.original_name,
            a.stored_name,
            a.mime_type,
            a.size_bytes,
            a.storage_path,
            a.extraction_status,
            a.extracted_text,
            a.extracted_at,
            a.created_at,
            u.full_name AS uploaded_by_name,
            u.role AS uploaded_by_role
        FROM ticket_attachments a
        LEFT JOIN users u ON u.id = a.uploaded_by_user_id
        WHERE a.ticket_id = ?
        ORDER BY a.created_at DESC, a.id DESC
        """,
        (ticket_id,),
    ).fetchall()
    conn.close()

    ticket = _normalize_ticket_row(dict(ticket_row))
    suggestion_rows = []
    for row in suggestions:
        item = dict(row)
        item['needs_human_review'] = _boolify(item.get('needs_human_review'))
        item['citations'] = _deserialize_citations(item.pop('citations_json', None))
        suggestion_rows.append(item)

    ticket['comments'] = [dict(row) for row in comments]
    ticket['events'] = [dict(row) for row in events]
    ticket['attachments'] = [
        {
            **dict(row),
            'extracted_excerpt': _text_excerpt(row['extracted_text']),
        }
        for row in attachments
    ]
    ticket['suggestions'] = suggestion_rows
    ticket['latest_suggestion'] = suggestion_rows[0] if suggestion_rows else None
    return _sanitize_ticket_detail(ticket, viewer)


def find_similar_tickets(
    ticket_id: int,
    *,
    limit: int = 3,
    viewer: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    anchor = get_ticket(ticket_id, viewer=viewer)
    if not anchor:
        return []
    scope_sql, scope_params = ticket_scope_clause(viewer, alias='tickets')

    anchor_terms = _ticket_terms(f"{anchor.get('title', '')} {anchor.get('description', '')}")
    anchor_category = anchor.get('category')
    anchor_department = anchor.get('department')
    anchor_group = anchor.get('assigned_group')
    anchor_priority = anchor.get('priority')

    conn = get_connection()
    rows = conn.execute(
        """
        SELECT
            id,
            title,
            description,
            department,
            status,
            category,
            priority,
            assigned_group,
            impacted_users,
            created_at,
            updated_at
        FROM tickets
        WHERE id != ?
        """ + (f' AND {scope_sql}' if scope_sql else '') + """
        ORDER BY updated_at DESC, id DESC
        """,
        (ticket_id, *scope_params),
    ).fetchall()
    conn.close()

    ranked: list[dict[str, Any]] = []
    for row in rows:
        candidate = _normalize_ticket_row(dict(row))
        candidate_terms = _ticket_terms(f"{candidate.get('title', '')} {candidate.get('description', '')}")
        overlap = sorted(anchor_terms.intersection(candidate_terms))
        score = min(len(overlap), 6) * 0.8
        if anchor_category and candidate.get('category') == anchor_category:
            score += 2.4
        if anchor_department and candidate.get('department') == anchor_department:
            score += 1.4
        if anchor_group and candidate.get('assigned_group') == anchor_group:
            score += 1.0
        if anchor_priority and candidate.get('priority') == anchor_priority:
            score += 0.6

        if score < 2.0:
            continue

        similarity_reason_parts = []
        if overlap:
            similarity_reason_parts.append(f"общие термины: {', '.join(overlap[:4])}")
        if anchor_category and candidate.get('category') == anchor_category:
            similarity_reason_parts.append('совпадает категория')
        if anchor_department and candidate.get('department') == anchor_department:
            similarity_reason_parts.append('совпадает подразделение')

        ranked.append(
            {
                **candidate,
                'similarity_score': round(score, 2),
                'matched_terms': overlap[:4],
                'similarity_reason': '; '.join(similarity_reason_parts) if similarity_reason_parts else 'релевантный operational match',
            }
        )

    ranked.sort(key=lambda item: (item['similarity_score'], item.get('updated_at', '')), reverse=True)
    return ranked[:limit]


def preview_ticket(data: dict[str, Any]) -> dict[str, Any]:
    preview_ticket_payload = {
        'id': None,
        'title': data['title'],
        'description': data['description'],
        'reporter': data['reporter'],
        'department': data['department'],
        'impacted_users': data['impacted_users'],
        'asset_id': data.get('asset_id') or None,
        'location': data.get('location') or None,
        'source_channel': data.get('source_channel') or 'portal',
        'status': 'new',
        'created_at': utc_now_iso(),
    }
    policy = get_active_policy()
    knowledge_context = ticket_knowledge_pack(preview_ticket_payload) if settings.rag_enabled else search_knowledge(ticket=preview_ticket_payload)
    assessment = run_ai_orchestrator(
        preview_ticket_payload,
        knowledge_context=knowledge_context,
        policy_settings=policy,
    )
    risk = score_ticket_risk(
        preview_ticket_payload,
        priority=assessment['priority'],
        status='new',
        needs_human_review=assessment['needs_human_review'],
    )
    return {
        **preview_ticket_payload,
        **assessment,
        **risk,
        'policy': policy,
        'preview_generated_at': utc_now_iso(),
    }


def create_ticket(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    service_operator = resolve_ticket_service_operator(actor, data.get('service_operator_id'))
    service_operator_id = service_operator['id'] if service_operator else None
    created_at = utc_now_iso()
    base_risk = score_ticket_risk(
        {
            'created_at': created_at,
            'impacted_users': data['impacted_users'],
            'status': 'new',
        },
        priority='Средний',
        status='new',
        needs_human_review=True,
    )

    conn = get_connection()
    ticket_id = conn.execute(
        """
        INSERT INTO tickets (
            requester_id, title, description, reporter, department, impacted_users, status,
            asset_id, location, source_channel,
            needs_human_review, sla_due_at, sla_risk_level, sla_risk_reason,
            operator_decision, created_at, updated_at, service_operator_id
        ) VALUES (?, ?, ?, ?, ?, ?, 'new', ?, ?, ?, 1, ?, ?, ?, 'pending', ?, ?, ?)
        """,
        (
            actor['id'],
            data['title'],
            data['description'],
            data['reporter'],
            data['department'],
            data['impacted_users'],
            data.get('asset_id') or None,
            data.get('location') or None,
            data.get('source_channel') or 'portal',
            base_risk['sla_due_at'],
            base_risk['sla_risk_level'],
            base_risk['sla_risk_reason'],
            created_at,
            created_at,
            service_operator_id,
        ),
    ).lastrowid

    _log_event(
        conn,
        ticket_id,
        event_type='ticket_created',
        title='Заявка зарегистрирована',
        description=(
            f"Новая заявка направлена в контур сервисной поддержки «{service_operator['full_name']}»"
            if service_operator
            else 'Новая заявка поступила в общую очередь (Total operator / admin)'
        ),
        actor_name=actor['full_name'],
        actor_role=actor['role'],
        created_at=created_at,
    )
    conn.commit()
    conn.close()
    return get_ticket(ticket_id, viewer=actor)


def update_ticket_fields(
    ticket_id: int,
    fields: dict[str, Any],
    actor: dict[str, Any],
    *,
    source: str = 'media_convert',
) -> dict[str, Any] | None:
    """Apply operator-edited intake fields (e.g. after OCR/voice convert)."""
    current = get_ticket(ticket_id, viewer=actor)
    if not current:
        return None

    allowed = {
        'title',
        'description',
        'reporter',
        'department',
        'impacted_users',
        'asset_id',
        'location',
        'source_channel',
    }
    updates: dict[str, Any] = {}
    for key in allowed:
        if key not in fields or fields[key] is None:
            continue
        value = fields[key]
        if key == 'impacted_users':
            try:
                value = max(1, min(10000, int(value)))
            except (TypeError, ValueError):
                continue
        elif isinstance(value, str):
            value = value.strip()
            if key in {'title', 'description', 'reporter', 'department'} and not value:
                continue
        updates[key] = value

    if not updates:
        return current

    now_iso = utc_now_iso()
    conn = get_connection()
    set_parts = [f'{column} = ?' for column in updates]
    set_parts.append('updated_at = ?')
    params = list(updates.values()) + [now_iso, ticket_id]
    conn.execute(f"UPDATE tickets SET {', '.join(set_parts)} WHERE id = ?", params)
    changed = ', '.join(sorted(updates.keys()))
    _log_event(
        conn,
        ticket_id,
        event_type='fields_updated',
        title='Поля заявки обновлены из медиа',
        description=f'Источник: {source}. Поля: {changed}',
        actor_name=actor['full_name'],
        actor_role=actor['role'],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()
    return get_ticket(ticket_id, viewer=actor)


def update_ticket_status(ticket_id: int, status: str, actor: dict[str, Any]) -> dict[str, Any] | None:
    current = get_ticket(ticket_id, viewer=actor)
    if not current:
        return None

    risk = score_ticket_risk(
        current,
        priority=current.get('priority'),
        status=status,
        needs_human_review=current.get('needs_human_review', True),
    )
    now_iso = utc_now_iso()

    conn = get_connection()
    conn.execute(
        """
        UPDATE tickets
        SET status = ?, sla_due_at = ?, sla_risk_level = ?, sla_risk_reason = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            status,
            risk['sla_due_at'],
            risk['sla_risk_level'],
            risk['sla_risk_reason'],
            now_iso,
            ticket_id,
        ),
    )
    _log_event(
        conn,
        ticket_id,
        event_type='status_changed',
        title=f'Статус изменён на {status}',
        description='Оператор обновил текущую стадию заявки',
        actor_name=actor['full_name'],
        actor_role=actor['role'],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()
    return get_ticket(ticket_id, viewer=actor)


def add_comment(ticket_id: int, body: str, visibility: str, actor: dict[str, Any]) -> dict[str, Any] | None:
    current = get_ticket(ticket_id, viewer=actor)
    if not current:
        return None
    if not _is_staff(actor):
        visibility = 'public'

    now_iso = utc_now_iso()
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO comments (ticket_id, user_id, body, visibility, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (ticket_id, actor['id'], body, visibility, now_iso),
    )
    _log_event(
        conn,
        ticket_id,
        event_type='comment_added',
        title='Добавлен комментарий',
        description=body,
        actor_name=actor['full_name'],
        actor_role=actor['role'],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()
    return get_ticket(ticket_id, viewer=actor)


def list_attachments(ticket_id: int, viewer: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    ticket = get_ticket(ticket_id, viewer=viewer)
    if not ticket:
        return []
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT
            a.id,
            a.ticket_id,
            a.original_name,
            a.stored_name,
            a.mime_type,
            a.size_bytes,
            a.storage_path,
            a.extraction_status,
            a.extracted_text,
            a.extracted_at,
            a.created_at,
            u.full_name AS uploaded_by_name,
            u.role AS uploaded_by_role
        FROM ticket_attachments a
        LEFT JOIN users u ON u.id = a.uploaded_by_user_id
        WHERE a.ticket_id = ?
        ORDER BY a.created_at DESC, a.id DESC
        """,
        (ticket_id,),
    ).fetchall()
    conn.close()
    return [
        _sanitize_attachment_payload({
            **dict(row),
            'extracted_excerpt': _text_excerpt(row['extracted_text']),
        }, viewer)
        for row in rows
    ]


def get_attachment(
    attachment_id: int,
    viewer: dict[str, Any] | None = None,
    *,
    raw: bool = False,
) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT
            a.id,
            a.ticket_id,
            a.original_name,
            a.stored_name,
            a.mime_type,
            a.size_bytes,
            a.storage_path,
            a.extraction_status,
            a.extracted_text,
            a.extracted_at,
            a.created_at,
            u.full_name AS uploaded_by_name,
            u.role AS uploaded_by_role,
            t.requester_id,
            t.service_operator_id
        FROM ticket_attachments a
        JOIN tickets t ON t.id = a.ticket_id
        LEFT JOIN users u ON u.id = a.uploaded_by_user_id
        WHERE a.id = ?
        """,
        (attachment_id,),
    ).fetchone()
    conn.close()
    if not row:
        return None
    if viewer and not _ticket_is_visible_to_user(row, viewer):
        return None
    item = {
        **dict(row),
        'extracted_excerpt': _text_excerpt(row['extracted_text']),
    }
    if raw:
        return item
    return _sanitize_attachment_payload(item, viewer)


def create_attachment_record(
    ticket_id: int,
    *,
    original_name: str,
    stored_name: str,
    mime_type: str,
    size_bytes: int,
    storage_path: str,
    extraction_status: str,
    extracted_text: str | None,
    actor: dict[str, Any],
) -> dict[str, Any] | None:
    current = get_ticket(ticket_id, viewer=actor)
    if not current:
        return None

    now_iso = utc_now_iso()
    conn = get_connection()
    attachment_id = conn.execute(
        """
        INSERT INTO ticket_attachments (
            ticket_id, original_name, stored_name, mime_type, size_bytes, storage_path,
            extraction_status, extracted_text, extracted_at, uploaded_by_user_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ticket_id,
            original_name,
            stored_name,
            mime_type,
            size_bytes,
            storage_path,
            extraction_status,
            extracted_text,
            now_iso if extracted_text else None,
            actor['id'],
            now_iso,
        ),
    ).lastrowid
    conn.execute('UPDATE tickets SET updated_at = ? WHERE id = ?', (now_iso, ticket_id))
    _log_event(
        conn,
        ticket_id,
        event_type='attachment_added',
        title='Добавлено вложение',
        description=f'{original_name} · {size_bytes} байт',
        actor_name=actor['full_name'],
        actor_role=actor['role'],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()
    return get_attachment(attachment_id, viewer=actor)


def update_attachment_extraction(
    attachment_id: int,
    *,
    extraction_status: str,
    extracted_text: str | None,
    actor: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Persist OCR/STT (or other) extraction after operator convert request."""
    del actor  # reserved for future audit trail
    now_iso = utc_now_iso()
    conn = get_connection()
    row = conn.execute(
        'SELECT id, ticket_id FROM ticket_attachments WHERE id = ?',
        (attachment_id,),
    ).fetchone()
    if not row:
        conn.close()
        return None
    conn.execute(
        """
        UPDATE ticket_attachments
        SET extraction_status = ?, extracted_text = ?, extracted_at = ?
        WHERE id = ?
        """,
        (extraction_status, extracted_text, now_iso if extracted_text else None, attachment_id),
    )
    conn.execute('UPDATE tickets SET updated_at = ? WHERE id = ?', (now_iso, row['ticket_id']))
    conn.commit()
    conn.close()
    return get_attachment(attachment_id, raw=True)


def save_ai_analysis(ticket_id: int, payload: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any] | None:
    current = get_ticket(ticket_id, viewer=actor)
    if not current:
        return None

    now_iso = utc_now_iso()
    risk = score_ticket_risk(
        current,
        priority=payload['priority'],
        status=current['status'],
        needs_human_review=payload['needs_human_review'],
    )

    conn = get_connection()
    conn.execute(
        """
        UPDATE ai_suggestions
        SET status = 'superseded'
        WHERE ticket_id = ? AND status = 'pending'
        """,
        (ticket_id,),
    )
    conn.execute(
        """
        INSERT INTO ai_suggestions (
            ticket_id, source, version, category, priority, assigned_group, confidence,
            explanation, next_step, needs_human_review, grounding_status, retrieval_query,
            citations_json, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (
            ticket_id,
            payload['source'],
            payload['version'],
            payload['category'],
            payload['priority'],
            payload['assigned_group'],
            payload['confidence'],
            payload['explanation'],
            payload['next_step'],
            1 if payload['needs_human_review'] else 0,
            payload.get('grounding_status'),
            payload.get('retrieval_query'),
            json.dumps(payload.get('citations', []), ensure_ascii=False),
            now_iso,
        ),
    )
    conn.execute(
        """
        UPDATE tickets
        SET category = ?, priority = ?, assigned_group = ?, ai_confidence = ?, ai_explanation = ?,
            ai_source = ?, ai_version = ?, next_step = ?, needs_human_review = ?, sla_due_at = ?,
            sla_risk_level = ?, sla_risk_reason = ?, operator_decision = 'pending',
            operator_decision_reason = NULL, last_ai_run_at = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            payload['category'],
            payload['priority'],
            payload['assigned_group'],
            payload['confidence'],
            payload['explanation'],
            payload['source'],
            payload['version'],
            payload['next_step'],
            1 if payload['needs_human_review'] else 0,
            risk['sla_due_at'],
            risk['sla_risk_level'],
            risk['sla_risk_reason'],
            now_iso,
            now_iso,
            ticket_id,
        ),
    )
    _log_event(
        conn,
        ticket_id,
        event_type='ai_analysis',
        title='AI-анализ подготовлен',
        description=payload['next_step'],
        actor_name=actor['full_name'],
        actor_role=actor['role'],
        created_at=now_iso,
    )
    conn.commit()
    conn.close()
    return get_ticket(ticket_id, viewer=actor)


def apply_ai_decision(ticket_id: int, payload: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any] | None:
    current = get_ticket(ticket_id, viewer=actor)
    if not current:
        return None

    latest = current.get('latest_suggestion')

    # Root cause of "save error": when no AI suggestion exists yet, latest is None
    # and all field lookups below would raise KeyError. We now allow decision without
    # a suggestion only for 'reject' (manual override), but require a suggestion for
    # 'accept'/'edit' since those fields come from the AI output.
    if not latest and payload.get('decision') in {'accept', 'edit'}:
        return None

    decision = payload['decision']

    # Prefer operator-provided values; fall back to AI suggestion values if present
    final_category = payload.get('category') or (latest['category'] if latest else current.get('category'))
    final_priority = payload.get('priority') or (latest['priority'] if latest else current.get('priority'))
    final_group = payload.get('assigned_group') or (latest['assigned_group'] if latest else current.get('assigned_group'))
    final_next_step = payload.get('next_step') or (latest['next_step'] if latest else current.get('next_step'))
    final_assignee = payload.get('assignee') or current.get('assignee')
    final_status = payload.get('status') or current['status']
    reason = payload.get('reason') or ''

    # needs_human_review stays True on reject; otherwise inherit current value
    needs_human_review = decision == 'reject' or bool(current.get('needs_human_review'))

    if decision in {'accept', 'edit'} and final_status == 'new':
        final_status = 'triaged'
    if decision == 'accept' and not final_assignee:
        final_assignee = final_group
    if decision == 'reject':
        final_next_step = payload.get('next_step') or 'Провести ручной триаж и назначить исполнителя.'

    risk = score_ticket_risk(
        current,
        priority=final_priority,
        status=final_status,
        needs_human_review=needs_human_review,
    )
    now_iso = utc_now_iso()
    decision_status = {
        'accept': 'accepted',
        'edit': 'edited',
        'reject': 'rejected',
    }[decision]

    conn = get_connection()
    try:
        # Update the AI suggestion record only if one exists
        if latest:
            conn.execute(
                """
                UPDATE ai_suggestions
                SET status = ?, decision_reason = ?, decided_at = ?, decided_by_user_id = ?
                WHERE id = ?
                """,
                (decision_status, reason or None, now_iso, actor['id'], latest['id']),
            )
        conn.execute(
            """
            UPDATE tickets
            SET category = ?, priority = ?, assigned_group = ?, assignee = ?, next_step = ?,
                needs_human_review = ?, operator_decision = ?, operator_decision_reason = ?,
                status = ?, sla_due_at = ?, sla_risk_level = ?, sla_risk_reason = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                final_category,
                final_priority,
                final_group,
                final_assignee,
                final_next_step,
                1 if needs_human_review else 0,
                decision_status,
                reason or None,
                final_status,
                risk['sla_due_at'],
                risk['sla_risk_level'],
                risk['sla_risk_reason'],
                now_iso,
                ticket_id,
            ),
        )
        _log_event(
            conn,
            ticket_id,
            event_type='ai_decision',
            title=f'Решение оператора: {decision_status}',
            description=reason or 'Оператор подтвердил или скорректировал AI-рекомендацию',
            actor_name=actor['full_name'],
            actor_role=actor['role'],
            created_at=now_iso,
        )
        conn.commit()
    except Exception:
        conn.close()
        raise
    conn.close()
    return get_ticket(ticket_id, viewer=actor)


def get_dashboard_queue(
    *,
    status: str | None = None,
    q: str | None = None,
    assigned_group: str | None = None,
    sla_risk: str | None = None,
    needs_review: bool | None = None,
    priority: str | None = None,
    category: str | None = None,
    department: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    reporter: str | None = None,
    extraction: str | None = None,
    viewer: dict[str, Any] | None = None,
) -> dict[str, Any]:
    items = list_tickets(
        status=status,
        q=q,
        assigned_group=assigned_group,
        sla_risk=sla_risk,
        needs_review=needs_review,
        priority=priority,
        category=category,
        department=department,
        date_from=date_from,
        date_to=date_to,
        reporter=reporter,
        extraction=extraction,
        viewer=viewer,
    )
    return {'items': items, 'total': len(items)}


def get_dashboard_stats(viewer: dict[str, Any] | None = None) -> dict[str, Any]:
    scope_sql, scope_params = ticket_scope_clause(viewer, alias='t')
    conditions = {
        'total': None,
        'new': "t.status = 'new'",
        'triaged': "t.status = 'triaged'",
        'in_progress': "t.status = 'in_progress'",
        'resolved': "t.status = 'resolved'",
        'needs_review': 't.needs_human_review = 1',
        'high_risk': "t.sla_risk_level IN ('high', 'critical')",
        'accepted_ai': "t.operator_decision = 'accepted'",
    }
    conn = get_connection()
    stats: dict[str, Any] = {}
    for key, condition in conditions.items():
        where = [c for c in (scope_sql, condition) if c]
        query = 'SELECT COUNT(*) FROM tickets t' + (' WHERE ' + ' AND '.join(where) if where else '')
        stats[key] = conn.execute(query, scope_params).fetchone()[0]
    conn.close()
    return stats




# ── User management (admin CRUD) ─────────────────────────────────────────────
# These functions are intentionally separate from authenticate_user / create_session
# to keep auth logic isolated from admin management operations.

USER_SORT_FIELDS = ('username', 'full_name', 'role', 'created_at')


def _sort_text(value: Any) -> str:
    return str(value or '').casefold().replace('ё', 'е')


def _user_sort_key(field: str):
    if field == 'role':
        return lambda u: (_sort_text(ROLE_LABELS.get(u['role'], u['role'])), _sort_text(u['username']))
    if field == 'created_at':
        return lambda u: (str(u.get('created_at') or ''), u['id'])
    return lambda u: (_sort_text(u.get(field)), _sort_text(u['username']))


def _user_payload(row: Any, bindings: dict[int, list[int]]) -> dict[str, Any]:
    item = dict(row)
    item['is_total_operator'] = bool(item.get('role') == 'operator' and item.get('is_total_operator'))
    item['operator_ids'] = bindings.get(item['id'], []) if item.get('role') == 'requester' else []
    return item


def _load_bindings(conn, requester_id: int | None = None) -> dict[int, list[int]]:
    query = (
        'SELECT b.requester_id, b.operator_id FROM requester_operator_bindings b '
        'JOIN users o ON o.id = b.operator_id '
        "WHERE o.role = 'operator' AND o.is_total_operator = 0"
    )
    params: list[Any] = []
    if requester_id is not None:
        query += ' AND b.requester_id = ?'
        params.append(requester_id)
    result: dict[int, list[int]] = {}
    for row in conn.execute(query + ' ORDER BY b.operator_id', params).fetchall():
        result.setdefault(row['requester_id'], []).append(row['operator_id'])
    return result


def list_users(sort: str | None = None, order: str = 'asc') -> list[dict[str, Any]]:
    """Return all users without password hashes (+ контурные привязки), с сортировкой по колонке."""
    conn = get_connection()
    rows = conn.execute(
        'SELECT id, username, full_name, role, is_total_operator, created_at FROM users ORDER BY id'
    ).fetchall()
    bindings = _load_bindings(conn)
    conn.close()
    items = [_user_payload(row, bindings) for row in rows]
    if sort:
        if sort not in USER_SORT_FIELDS:
            raise ValueError(f'Недопустимое поле сортировки: {sort}')
        items.sort(key=_user_sort_key(sort), reverse=(str(order).lower() == 'desc'))
    return items


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    row = conn.execute(
        'SELECT id, username, full_name, role, is_total_operator, created_at FROM users WHERE id = ?',
        (user_id,),
    ).fetchone()
    bindings = _load_bindings(conn, requester_id=user_id) if row else {}
    conn.close()
    return _user_payload(row, bindings) if row else None


# ── Контуры сервисных служб ──────────────────────────────────────────────────

def list_service_operators() -> list[dict[str, Any]]:
    """Учётки «Оператор» сервисных служб (без Total operator) — кандидаты в «Сервисная поддержка»."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, username, full_name FROM users WHERE role = 'operator' AND is_total_operator = 0"
    ).fetchall()
    conn.close()
    items = [dict(row) for row in rows]
    items.sort(key=lambda u: (_sort_text(u['full_name']), _sort_text(u['username'])))
    return items


def available_service_operators(viewer: dict[str, Any]) -> dict[str, Any]:
    """Список для выпадающего «Сервисная поддержка».

    Заявитель: назначенные админом операторы; если привязок нет — все операторы сервисных служб.
    Оператор сервисной службы: только свой контур. admin / Total operator: все сервисные службы.
    """
    operators = list_service_operators()
    role = viewer.get('role')
    if role == 'operator' and not is_total_operator(viewer):
        own = [op for op in operators if op['id'] == viewer['id']]
        return {'items': own, 'bound': True, 'required': True}
    if role in STAFF_ROLES:
        return {'items': operators, 'bound': False, 'required': False}
    conn = get_connection()
    bound_ids = set(_load_bindings(conn, requester_id=viewer['id']).get(viewer['id'], []))
    conn.close()
    if bound_ids:
        return {'items': [op for op in operators if op['id'] in bound_ids], 'bound': True, 'required': True}
    return {'items': operators, 'bound': False, 'required': bool(operators)}


def resolve_ticket_service_operator(actor: dict[str, Any], requested_id: int | None) -> dict[str, Any] | None:
    """Определяет контур новой заявки и проверяет, что выбор разрешён пользователю."""
    available = available_service_operators(actor)
    allowed = {op['id']: op for op in available['items']}
    if actor.get('role') == 'operator' and not is_total_operator(actor):
        # оператор сервисной службы регистрирует заявки только в своём контуре
        if requested_id not in (None, actor['id']):
            raise ContourError('Оператор может регистрировать заявки только в своём контуре.', 403)
        return allowed.get(actor['id']) or {'id': actor['id'], 'full_name': actor['full_name']}
    if requested_id is None:
        if available['required']:
            raise ContourError('Выберите сервисную поддержку, в которую направляется заявка.', 422)
        return None
    if requested_id not in allowed:
        raise ContourError('Выбранная сервисная поддержка недоступна для этой учётной записи.', 403)
    return allowed[requested_id]


def set_requester_operator_bindings(requester_id: int, operator_ids: list[int]) -> dict[str, Any] | None:
    """Полностью заменяет список назначенных заявителю операторов сервисной поддержки."""
    user = get_user_by_id(requester_id)
    if not user:
        return None
    if user['role'] != 'requester':
        raise ContourError('Привязка к операторам доступна только для учёток с ролью «Заявитель».', 400)
    wanted = sorted({int(op_id) for op_id in operator_ids})
    valid = {op['id'] for op in list_service_operators()}
    invalid = [op_id for op_id in wanted if op_id not in valid]
    if invalid:
        raise ContourError(f'Не являются операторами сервисных служб: {invalid}', 400)
    now = utc_now_iso()
    conn = get_connection()
    conn.execute('DELETE FROM requester_operator_bindings WHERE requester_id = ?', (requester_id,))
    conn.executemany(
        'INSERT INTO requester_operator_bindings (requester_id, operator_id, created_at) VALUES (?, ?, ?)',
        [(requester_id, op_id, now) for op_id in wanted],
    )
    conn.commit()
    conn.close()
    return get_user_by_id(requester_id)


def _cleanup_bindings_for_role(conn, user_id: int, role: str, total: bool) -> None:
    if role != 'requester':
        conn.execute('DELETE FROM requester_operator_bindings WHERE requester_id = ?', (user_id,))
    if role != 'operator' or total:
        conn.execute('DELETE FROM requester_operator_bindings WHERE operator_id = ?', (user_id,))


def create_user(
    username: str,
    password: str,
    full_name: str,
    role: str,
    is_total_operator: bool = False,
) -> dict[str, Any]:
    """Create a new user. Raises ValueError on duplicate username."""
    hashed = hash_password(password)
    total_flag = 1 if (role == 'operator' and is_total_operator) else 0
    conn = get_connection()
    try:
        cursor = conn.execute(
            'INSERT INTO users (username, password, full_name, role, is_total_operator, created_at) '
            'VALUES (?, ?, ?, ?, ?, ?)',
            (username, hashed, full_name, role, total_flag, utc_now_iso()),
        )
        user_id = cursor.lastrowid
        conn.commit()
    except Exception as exc:
        conn.close()
        if 'UNIQUE' in str(exc).upper():
            raise ValueError(f'Пользователь с логином «{username}» уже существует.') from exc
        raise
    conn.close()
    return get_user_by_id(user_id)


def update_user(
    user_id: int,
    *,
    full_name: str | None = None,
    role: str | None = None,
    password: str | None = None,
    username: str | None = None,
    is_total_operator: bool | None = None,
) -> dict[str, Any] | None:
    """Partial update of a user record. Only provided fields are changed."""
    existing = get_user_by_id(user_id)
    if not existing:
        return None

    new_role = role if role is not None else existing['role']
    if new_role != 'operator':
        total_flag = 0
    elif is_total_operator is not None:
        total_flag = int(bool(is_total_operator))
    else:
        total_flag = int(bool(existing['is_total_operator']))
    role_changes_total = total_flag != int(bool(existing['is_total_operator']))

    fields: list[str] = []
    params: list[Any] = []

    if username is not None:
        fields.append('username = ?')
        params.append(username)
    if full_name is not None:
        fields.append('full_name = ?')
        params.append(full_name)
    if role is not None:
        fields.append('role = ?')
        params.append(role)
    if password is not None:
        fields.append('password = ?')
        params.append(hash_password(password))
    if role_changes_total:
        fields.append('is_total_operator = ?')
        params.append(total_flag)

    if not fields:
        return existing

    params.append(user_id)
    conn = get_connection()
    try:
        conn.execute(
            f'UPDATE users SET {", ".join(fields)} WHERE id = ?',
            params,
        )
        _cleanup_bindings_for_role(conn, user_id, new_role, bool(total_flag))
        conn.commit()
    except Exception as exc:
        conn.close()
        if 'UNIQUE' in str(exc).upper():
            raise ValueError(f'Логин «{username}» уже занят другим пользователем.') from exc
        raise
    conn.close()
    return get_user_by_id(user_id)


def delete_user(user_id: int) -> bool:
    """Delete user and cascade-invalidate their sessions. Returns False if not found."""
    existing = get_user_by_id(user_id)
    if not existing:
        return False
    conn = get_connection()
    # Sessions are cascade-deleted via FK ON DELETE CASCADE
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return True
