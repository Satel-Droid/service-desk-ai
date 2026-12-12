"""Схема SQLite и её «мягкие» миграции.

``init_db()`` вызывается при старте приложения и в тестах: создаёт таблицы
(пользователи, сессии, заявки, комментарии, события, AI-подсказки, вложения,
реестр базы знаний и т.д.), добавляет недостающие столбцы (``ensure_column``),
создаёт демо-учётки (только если в окружении заданы их пароли) и, при
``DEMO_SEED=true``, наполняет базу демонстрационными заявками.
Схема спроектирована так, чтобы перенос на PostgreSQL был механическим.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from app.config import resolve_sqlite_path, settings
from app.policy import DEFAULT_POLICY


DB_PATH = resolve_sqlite_path(settings.database_url)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    return utc_now().isoformat()


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def ensure_column(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    rows = conn.execute(f'PRAGMA table_info({table})').fetchall()
    known_columns = {row['name'] for row in rows}
    if column not in known_columns:
        conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} {ddl}')


def _create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester_id INTEGER,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            reporter TEXT NOT NULL,
            department TEXT NOT NULL,
            impacted_users INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'new',
            category TEXT,
            priority TEXT,
            assigned_group TEXT,
            assignee TEXT,
            ai_confidence REAL,
            ai_explanation TEXT,
            ai_source TEXT,
            ai_version TEXT,
            next_step TEXT,
            needs_human_review INTEGER NOT NULL DEFAULT 1,
            sla_due_at TEXT,
            sla_risk_level TEXT,
            sla_risk_reason TEXT,
            operator_decision TEXT NOT NULL DEFAULT 'pending',
            operator_decision_reason TEXT,
            last_ai_run_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(requester_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS ai_suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            source TEXT NOT NULL,
            version TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            assigned_group TEXT NOT NULL,
            confidence REAL NOT NULL,
            explanation TEXT NOT NULL,
            next_step TEXT NOT NULL,
            needs_human_review INTEGER NOT NULL,
            grounding_status TEXT,
            retrieval_query TEXT,
            citations_json TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            decision_reason TEXT,
            created_at TEXT NOT NULL,
            decided_at TEXT,
            decided_by_user_id INTEGER,
            FOREIGN KEY(ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
            FOREIGN KEY(decided_by_user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS ticket_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            actor_name TEXT NOT NULL,
            actor_role TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(ticket_id) REFERENCES tickets(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            user_id INTEGER,
            body TEXT NOT NULL,
            visibility TEXT NOT NULL DEFAULT 'internal',
            created_at TEXT NOT NULL,
            FOREIGN KEY(ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS ticket_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            storage_path TEXT NOT NULL,
            extraction_status TEXT NOT NULL DEFAULT 'pending',
            extracted_text TEXT,
            extracted_at TEXT,
            uploaded_by_user_id INTEGER,
            created_at TEXT NOT NULL,
            FOREIGN KEY(ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
            FOREIGN KEY(uploaded_by_user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS triage_policy_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            auto_accept_threshold REAL NOT NULL,
            low_data_min_description_chars INTEGER NOT NULL,
            mandatory_review_categories_json TEXT NOT NULL,
            mandatory_review_priorities_json TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            updated_by_user_id INTEGER,
            FOREIGN KEY(updated_by_user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS triage_policy_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            rollback_from_revision_id INTEGER,
            auto_accept_threshold REAL NOT NULL,
            low_data_min_description_chars INTEGER NOT NULL,
            mandatory_review_categories_json TEXT NOT NULL,
            mandatory_review_priorities_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            created_by_user_id INTEGER,
            FOREIGN KEY(created_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
            FOREIGN KEY(rollback_from_revision_id) REFERENCES triage_policy_history(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            source_kind TEXT NOT NULL,
            base_url TEXT,
            domain TEXT,
            trust_level TEXT NOT NULL DEFAULT 'standard',
            allowed_path_prefixes_json TEXT NOT NULL DEFAULT '[]',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            is_enabled INTEGER NOT NULL DEFAULT 1,
            is_public INTEGER NOT NULL DEFAULT 0,
            last_synced_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            description TEXT,
            parent_id INTEGER,
            visibility TEXT NOT NULL DEFAULT 'internal',
            keywords_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(parent_id) REFERENCES knowledge_categories(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_ingestion_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER,
            triggered_by_user_id INTEGER,
            mode TEXT NOT NULL,
            status TEXT NOT NULL,
            documents_total INTEGER NOT NULL DEFAULT 0,
            documents_changed INTEGER NOT NULL DEFAULT 0,
            chunks_total INTEGER NOT NULL DEFAULT 0,
            error_text TEXT,
            stats_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            FOREIGN KEY(source_id) REFERENCES knowledge_sources(id) ON DELETE SET NULL,
            FOREIGN KEY(triggered_by_user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_id INTEGER,
            category_id INTEGER,
            visibility TEXT NOT NULL DEFAULT 'internal',
            tags_json TEXT NOT NULL,
            keywords_json TEXT NOT NULL DEFAULT '[]',
            body_markdown TEXT NOT NULL,
            external_url TEXT,
            external_doc_id TEXT,
            checksum TEXT,
            language TEXT NOT NULL DEFAULT 'ru',
            status TEXT NOT NULL DEFAULT 'active',
            published_at TEXT,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(source_id) REFERENCES knowledge_sources(id) ON DELETE SET NULL,
            FOREIGN KEY(category_id) REFERENCES knowledge_categories(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            heading TEXT NOT NULL,
            body TEXT NOT NULL,
            excerpt TEXT NOT NULL,
            token_count INTEGER NOT NULL DEFAULT 0,
            keywords_json TEXT NOT NULL DEFAULT '[]',
            embedding_model TEXT,
            embedding_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS knowledge_document_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_document_id INTEGER NOT NULL,
            to_document_id INTEGER NOT NULL,
            link_type TEXT NOT NULL,
            score REAL NOT NULL DEFAULT 0,
            evidence_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(from_document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE,
            FOREIGN KEY(to_document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE,
            UNIQUE(from_document_id, to_document_id, link_type)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_chunks_fts USING fts5(
            chunk_id UNINDEXED,
            title,
            heading,
            body,
            tags,
            source_type,
            tokenize = 'unicode61'
        );

        CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
        CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority);
        CREATE INDEX IF NOT EXISTS idx_tickets_sla_risk ON tickets(sla_risk_level);
        CREATE INDEX IF NOT EXISTS idx_ai_suggestions_ticket_id ON ai_suggestions(ticket_id);
        CREATE INDEX IF NOT EXISTS idx_ticket_events_ticket_id ON ticket_events(ticket_id);
        CREATE INDEX IF NOT EXISTS idx_comments_ticket_id ON comments(ticket_id);
        CREATE INDEX IF NOT EXISTS idx_ticket_attachments_ticket_id ON ticket_attachments(ticket_id);
        CREATE INDEX IF NOT EXISTS idx_triage_policy_history_created_at ON triage_policy_history(created_at);
        CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_document_id ON knowledge_chunks(document_id);
        """
    )


def _migrate_legacy_tickets(conn: sqlite3.Connection) -> None:
    ensure_column(conn, 'tickets', 'requester_id', 'INTEGER')
    ensure_column(conn, 'tickets', 'assignee', 'TEXT')
    ensure_column(conn, 'tickets', 'ai_source', 'TEXT')
    ensure_column(conn, 'tickets', 'ai_version', 'TEXT')
    ensure_column(conn, 'tickets', 'next_step', 'TEXT')
    ensure_column(conn, 'tickets', 'sla_due_at', 'TEXT')
    ensure_column(conn, 'tickets', 'sla_risk_level', 'TEXT')
    ensure_column(conn, 'tickets', 'sla_risk_reason', 'TEXT')
    ensure_column(conn, 'tickets', 'operator_decision', "TEXT NOT NULL DEFAULT 'pending'")
    ensure_column(conn, 'tickets', 'operator_decision_reason', 'TEXT')
    ensure_column(conn, 'tickets', 'last_ai_run_at', 'TEXT')
    ensure_column(conn, 'tickets', 'updated_at', 'TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP')
    ensure_column(conn, 'tickets', 'asset_id', 'TEXT')
    ensure_column(conn, 'tickets', 'location', 'TEXT')
    ensure_column(conn, 'tickets', 'source_channel', 'TEXT')
    ensure_column(conn, 'ticket_attachments', 'extraction_status', "TEXT NOT NULL DEFAULT 'pending'")
    ensure_column(conn, 'ticket_attachments', 'extracted_text', 'TEXT')
    ensure_column(conn, 'ticket_attachments', 'extracted_at', 'TEXT')
    ensure_column(conn, 'ai_suggestions', 'grounding_status', 'TEXT')
    ensure_column(conn, 'ai_suggestions', 'retrieval_query', 'TEXT')
    ensure_column(conn, 'ai_suggestions', 'citations_json', 'TEXT')


def _migrate_knowledge_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS knowledge_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            source_kind TEXT NOT NULL,
            base_url TEXT,
            domain TEXT,
            trust_level TEXT NOT NULL DEFAULT 'standard',
            allowed_path_prefixes_json TEXT NOT NULL DEFAULT '[]',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            is_enabled INTEGER NOT NULL DEFAULT 1,
            is_public INTEGER NOT NULL DEFAULT 0,
            last_synced_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            description TEXT,
            parent_id INTEGER,
            visibility TEXT NOT NULL DEFAULT 'internal',
            keywords_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(parent_id) REFERENCES knowledge_categories(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_ingestion_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER,
            triggered_by_user_id INTEGER,
            mode TEXT NOT NULL,
            status TEXT NOT NULL,
            documents_total INTEGER NOT NULL DEFAULT 0,
            documents_changed INTEGER NOT NULL DEFAULT 0,
            chunks_total INTEGER NOT NULL DEFAULT 0,
            error_text TEXT,
            stats_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            FOREIGN KEY(source_id) REFERENCES knowledge_sources(id) ON DELETE SET NULL,
            FOREIGN KEY(triggered_by_user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS knowledge_document_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_document_id INTEGER NOT NULL,
            to_document_id INTEGER NOT NULL,
            link_type TEXT NOT NULL,
            score REAL NOT NULL DEFAULT 0,
            evidence_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(from_document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE,
            FOREIGN KEY(to_document_id) REFERENCES knowledge_documents(id) ON DELETE CASCADE,
            UNIQUE(from_document_id, to_document_id, link_type)
        );
        """
    )
    ensure_column(conn, 'knowledge_documents', 'source_id', 'INTEGER')
    ensure_column(conn, 'knowledge_documents', 'category_id', 'INTEGER')
    ensure_column(conn, 'knowledge_documents', 'visibility', "TEXT NOT NULL DEFAULT 'internal'")
    ensure_column(conn, 'knowledge_documents', 'keywords_json', "TEXT NOT NULL DEFAULT '[]'")
    ensure_column(conn, 'knowledge_documents', 'external_url', 'TEXT')
    ensure_column(conn, 'knowledge_documents', 'external_doc_id', 'TEXT')
    ensure_column(conn, 'knowledge_documents', 'checksum', 'TEXT')
    ensure_column(conn, 'knowledge_documents', 'language', "TEXT NOT NULL DEFAULT 'ru'")
    ensure_column(conn, 'knowledge_documents', 'status', "TEXT NOT NULL DEFAULT 'active'")
    ensure_column(conn, 'knowledge_documents', 'published_at', 'TEXT')
    ensure_column(conn, 'knowledge_documents', 'metadata_json', "TEXT NOT NULL DEFAULT '{}'")
    ensure_column(conn, 'knowledge_chunks', 'token_count', 'INTEGER NOT NULL DEFAULT 0')
    ensure_column(conn, 'knowledge_chunks', 'keywords_json', "TEXT NOT NULL DEFAULT '[]'")
    ensure_column(conn, 'knowledge_chunks', 'embedding_model', 'TEXT')
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_knowledge_sources_slug ON knowledge_sources(slug);
        CREATE INDEX IF NOT EXISTS idx_knowledge_categories_slug ON knowledge_categories(slug);
        CREATE INDEX IF NOT EXISTS idx_knowledge_ingestion_runs_source_id ON knowledge_ingestion_runs(source_id);
        CREATE INDEX IF NOT EXISTS idx_knowledge_documents_source_id ON knowledge_documents(source_id);
        CREATE INDEX IF NOT EXISTS idx_knowledge_documents_category_id ON knowledge_documents(category_id);
        CREATE INDEX IF NOT EXISTS idx_knowledge_documents_visibility ON knowledge_documents(visibility);
        CREATE INDEX IF NOT EXISTS idx_knowledge_documents_external_doc_id ON knowledge_documents(external_doc_id);
        CREATE INDEX IF NOT EXISTS idx_knowledge_document_links_from_document_id ON knowledge_document_links(from_document_id);
        CREATE INDEX IF NOT EXISTS idx_knowledge_document_links_to_document_id ON knowledge_document_links(to_document_id);
        """
    )


def _seed_users(conn: sqlite3.Connection) -> None:
    """Создаёт демо-учётки (requester/operator/admin), если для них задан пароль.

    Пароли НЕ хранятся в коде: они берутся из переменных окружения
    DEMO_REQUESTER_PASSWORD, DEMO_OPERATOR_PASSWORD, DEMO_ADMIN_PASSWORD.
    Учётка без пароля пропускается. Уже существующие пользователи не меняются
    (INSERT OR IGNORE), поэтому смена пароля в .env не перезаписывает БД.
    """
    from app.config import demo_account_passwords
    from app.repository import hash_password

    passwords = demo_account_passwords()
    demo_users = [
        ('requester', 'Наталья Миронова', 'requester'),
        ('operator', 'Марина Климова', 'operator'),
        ('admin', 'Алексей Воронцов', 'admin'),
    ]

    for username, full_name, role in demo_users:
        password = passwords.get(username)
        if not password:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO users (username, password, full_name, role, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (username, hash_password(password), full_name, role, utc_now_iso()),
        )


def _migrate_user_passwords(conn: sqlite3.Connection) -> None:
    from app.repository import hash_password

    rows = conn.execute('SELECT id, password FROM users').fetchall()
    for row in rows:
        password = str(row['password'] or '')
        if password.startswith('pbkdf2_sha256$'):
            continue
        conn.execute(
            'UPDATE users SET password = ? WHERE id = ?',
            (hash_password(password), row['id']),
        )


def _seed_policy(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO triage_policy_settings (
            id,
            auto_accept_threshold,
            low_data_min_description_chars,
            mandatory_review_categories_json,
            mandatory_review_priorities_json,
            updated_at,
            updated_by_user_id
        ) VALUES (1, ?, ?, ?, ?, ?, NULL)
        """,
        (
            DEFAULT_POLICY['auto_accept_threshold'],
            DEFAULT_POLICY['low_data_min_description_chars'],
            json.dumps(DEFAULT_POLICY['mandatory_review_categories'], ensure_ascii=False),
            json.dumps(DEFAULT_POLICY['mandatory_review_priorities'], ensure_ascii=False),
            utc_now_iso(),
        ),
    )


def _seed_policy_history(conn: sqlite3.Connection) -> None:
    has_history = conn.execute('SELECT COUNT(*) FROM triage_policy_history').fetchone()[0]
    if has_history:
        return

    current = conn.execute(
        """
        SELECT
            auto_accept_threshold,
            low_data_min_description_chars,
            mandatory_review_categories_json,
            mandatory_review_priorities_json,
            updated_at,
            updated_by_user_id
        FROM triage_policy_settings
        WHERE id = 1
        """
    ).fetchone()
    if not current:
        return

    conn.execute(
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
        ) VALUES ('seed', NULL, ?, ?, ?, ?, ?, ?)
        """,
        (
            current['auto_accept_threshold'],
            current['low_data_min_description_chars'],
            current['mandatory_review_categories_json'],
            current['mandatory_review_priorities_json'],
            current['updated_at'],
            current['updated_by_user_id'],
        ),
    )


def _seed_tickets(conn: sqlite3.Connection) -> None:
    if not settings.demo_seed:
        return

    has_tickets = conn.execute('SELECT COUNT(*) FROM tickets').fetchone()[0]
    if has_tickets:
        return

    requester_id = conn.execute(
        "SELECT id FROM users WHERE username = 'requester'"
    ).fetchone()[0]
    operator = conn.execute(
        "SELECT id, full_name, role FROM users WHERE username = 'operator'"
    ).fetchone()

    base_tickets = [
        ('Не работает VPN у бухгалтерии', 'С утра сотрудники бухгалтерии не могут подключиться к VPN, работа с 1С остановлена.', 'Бухгалтерия', 12, 'triaged'),
        ('Сбросить пароль в CRM', 'Новый сотрудник отдела продаж не может войти в CRM после первого входа.', 'Продажи', 1, 'new'),
        ('Принтер не печатает отчёты', 'В отделе закупок принтер выдаёт ошибку картриджа и не печатает документы.', 'Закупки', 4, 'in_progress'),
        ('Медленно работает Wi-Fi в переговорной', 'Во время демонстрации клиенту сеть периодически пропадает.', 'Коммерческий отдел', 8, 'new'),
        ('Не открывается Outlook у директора', 'Почтовый клиент зависает при запуске, нужна срочная проверка.', 'Приёмная', 1, 'triaged'),
        ('Запрос на доступ к 1С', 'Нужно выдать доступ новому бухгалтеру к модулю расчёта заработной платы.', 'Бухгалтерия', 1, 'resolved'),
        ('Не загружается ноутбук инженера', 'После обновления Windows ноутбук зависает на логотипе.', 'Сервисная служба', 1, 'in_progress'),
        ('Сбой печати на складе', 'Маркировка не печатается на терминале, отгрузка задерживается.', 'Склад', 15, 'triaged'),
        ('Массовая недоступность интернет-шлюза', 'В центральном офисе почти все сотрудники остались без интернета.', 'Офис', 65, 'new'),
        ('Нужно настроить общий доступ к папке', 'Команде проекта нужен доступ к общей сетевой папке для обмена файлами.', 'Проектный офис', 6, 'new'),
    ]

    from app.agents.orchestrator import run as run_ai_orchestrator
    from app.agents.sla_risk import score_ticket_risk
    from app.knowledge import ticket_knowledge_pack

    for index, (title, description, department, impacted_users, status) in enumerate(base_tickets, start=1):
        created_at = (utc_now() - timedelta(hours=index * 3)).isoformat()
        ticket_id = conn.execute(
            """
            INSERT INTO tickets (
                requester_id, title, description, reporter, department, impacted_users, status,
                created_at, updated_at, needs_human_review, operator_decision
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'pending')
            """,
            (
                requester_id,
                title,
                description,
                'Наталья Миронова',
                department,
                impacted_users,
                status,
                created_at,
                created_at,
            ),
        ).lastrowid

        conn.execute(
            """
            INSERT INTO ticket_events (
                ticket_id, event_type, title, description, actor_name, actor_role, created_at
            ) VALUES (?, 'ticket_created', 'Заявка зарегистрирована', ?, 'Наталья Миронова', 'requester', ?)
            """,
            (ticket_id, 'Заявка создана в демонстрационном наборе', created_at),
        )

        ticket_row = conn.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,)).fetchone()
        ticket = dict(ticket_row)
        if status in {'triaged', 'in_progress', 'resolved'} or impacted_users >= 8:
            knowledge_context = ticket_knowledge_pack(ticket) if settings.rag_enabled else None
            analysis = run_ai_orchestrator(ticket, knowledge_context=knowledge_context)
            risk = score_ticket_risk(
                ticket,
                priority=analysis['priority'],
                status=status,
                needs_human_review=analysis['needs_human_review'],
            )
            decision = 'accepted' if status != 'new' else 'pending'
            decision_reason = 'Принято оператором в демо-наборе' if decision == 'accepted' else None

            conn.execute(
                """
                INSERT INTO ai_suggestions (
                    ticket_id, source, version, category, priority, assigned_group, confidence,
                    explanation, next_step, needs_human_review, grounding_status, retrieval_query,
                    citations_json, status, decision_reason, created_at, decided_at, decided_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ticket_id,
                    analysis['source'],
                    analysis['version'],
                    analysis['category'],
                    analysis['priority'],
                    analysis['assigned_group'],
                    analysis['confidence'],
                    analysis['explanation'],
                    analysis['next_step'],
                    1 if analysis['needs_human_review'] else 0,
                    analysis.get('grounding_status'),
                    analysis.get('retrieval_query'),
                    json.dumps(analysis.get('citations', []), ensure_ascii=False),
                    decision,
                    decision_reason,
                    created_at,
                    created_at if decision == 'accepted' else None,
                    operator['id'] if decision == 'accepted' else None,
                ),
            )

            conn.execute(
                """
                UPDATE tickets
                SET category = ?, priority = ?, assigned_group = ?, assignee = ?, ai_confidence = ?,
                    ai_explanation = ?, ai_source = ?, ai_version = ?, next_step = ?, needs_human_review = ?,
                    sla_due_at = ?, sla_risk_level = ?, sla_risk_reason = ?, operator_decision = ?,
                    operator_decision_reason = ?, last_ai_run_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    analysis['category'],
                    analysis['priority'],
                    analysis['assigned_group'],
                    analysis['assigned_group'] if decision == 'accepted' else None,
                    analysis['confidence'],
                    analysis['explanation'],
                    analysis['source'],
                    analysis['version'],
                    analysis['next_step'],
                    1 if analysis['needs_human_review'] else 0,
                    risk['sla_due_at'],
                    risk['sla_risk_level'],
                    risk['sla_risk_reason'],
                    decision,
                    decision_reason,
                    created_at,
                    created_at,
                    ticket_id,
                ),
            )

            conn.execute(
                """
                INSERT INTO ticket_events (
                    ticket_id, event_type, title, description, actor_name, actor_role, created_at
                ) VALUES (?, 'ai_analysis', 'AI-анализ подготовлен', ?, ?, ?, ?)
                """,
                (
                    ticket_id,
                    analysis['next_step'],
                    operator['full_name'],
                    operator['role'],
                    created_at,
                ),
            )

        if status == 'resolved':
            resolved_at = (utc_now() - timedelta(hours=2)).isoformat()
            conn.execute(
                """
                INSERT INTO comments (ticket_id, user_id, body, visibility, created_at)
                VALUES (?, ?, ?, 'internal', ?)
                """,
                (ticket_id, operator['id'], 'Доступ выдан, заявитель подтвердил работоспособность.', resolved_at),
            )
            conn.execute(
                """
                INSERT INTO ticket_events (
                    ticket_id, event_type, title, description, actor_name, actor_role, created_at
                ) VALUES (?, 'status_changed', 'Заявка переведена в resolved', ?, ?, ?, ?)
                """,
                (
                    ticket_id,
                    'Инцидент устранён в демонстрационном сценарии',
                    operator['full_name'],
                    operator['role'],
                    resolved_at,
                ),
            )


def _migrate_service_contours(conn: sqlite3.Connection) -> None:
    """Контуры разграничения сервисных служб (идемпотентная миграция).

    * users.is_total_operator — оператор «Total operator» видит заявки всех контуров;
    * tickets.service_operator_id — контур заявки (учётка «Оператор» выбранной сервисной поддержки);
    * requester_operator_bindings — назначенные администратором операторы для заявителя.

    Существующие данные не меняются: у старых заявок контур остаётся пустым (общий пул,
    видимый Total operator и admin). Флаг Total operator ставится учётке «operator» один раз —
    дальше им управляет администратор.
    """
    ensure_column(conn, 'users', 'is_total_operator', 'INTEGER NOT NULL DEFAULT 0')
    ensure_column(conn, 'tickets', 'service_operator_id', 'INTEGER REFERENCES users(id) ON DELETE SET NULL')
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS requester_operator_bindings (
            requester_id INTEGER NOT NULL,
            operator_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (requester_id, operator_id),
            FOREIGN KEY(requester_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(operator_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_requester_operator_bindings_operator ON requester_operator_bindings(operator_id);
        CREATE INDEX IF NOT EXISTS idx_tickets_service_operator_id ON tickets(service_operator_id);

        CREATE TABLE IF NOT EXISTS schema_migrations (
            key TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL
        );
        """
    )
    applied = conn.execute(
        "SELECT 1 FROM schema_migrations WHERE key = 'service_contours_v1'"
    ).fetchone()
    if not applied:
        conn.execute(
            "UPDATE users SET is_total_operator = 1 WHERE username = 'operator' AND role = 'operator'"
        )
        conn.execute(
            "INSERT INTO schema_migrations (key, applied_at) VALUES ('service_contours_v1', ?)",
            (utc_now_iso(),),
        )


def init_db() -> None:
    conn = get_connection()
    _create_tables(conn)
    _migrate_legacy_tickets(conn)
    _migrate_knowledge_schema(conn)
    _seed_users(conn)
    _migrate_user_passwords(conn)
    _migrate_service_contours(conn)
    _seed_policy(conn)
    _seed_policy_history(conn)
    conn.commit()
    conn.close()

    from app.knowledge import ensure_seed_corpus

    ensure_seed_corpus()

    conn = get_connection()
    _seed_tickets(conn)
    conn.commit()
    conn.close()
