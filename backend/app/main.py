"""Точка входа FastAPI-приложения Proactive Service Desk AI.

Что здесь собрано:
* жизненный цикл (``lifespan``): создание/миграция схемы SQLite, засев базы знаний
  (RAG) и докачка эмбеддингов, если доступен LLM-провайдер;
* раздача статических страниц: заставка ``/``, портал ``/portal``, операторский
  кабинет ``/ops``, экраны MetaPlanner ``/metaplanner*``;
* REST API (префикс ``/api``), сгруппированный по разделам: аутентификация, заявки и
  вложения, база знаний, политика триажа, исследовательский корпус, имитационное
  моделирование (DES), MetaPlanner/BPSO, экспорт, дашборды, администрирование;
* подключение роутера исследовательского контура (``app.research_contour.api``).

Права доступа проверяются зависимостями ``get_current_user`` / ``require_roles`` из
``app.auth``; роли: ``requester`` (заявитель), ``operator`` (оператор), ``admin``.
Бизнес-логика вынесена в ``app.repository`` (SQL), ``app.agents`` (AI-анализ),
``app.knowledge`` (RAG), ``app.metaplanner`` (BPSO) — здесь только HTTP-слой.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import secrets
import re

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app import repository
from app.agents.llm_client import llm_status
from app.agents.orchestrator import run as run_ai_orchestrator
from app.attachment_extractor import (
    convert_attachment_to_ticket_fields,
    extract_on_upload,
)
from app.auth import get_bearer_token, get_current_user, require_roles
from app.config import resolve_sqlite_path, settings, uploads_root
from app.db import init_db
from app.knowledge.service import (
    ingest_uploaded_document,
    ingest_url_document,
    knowledge_dialog,
    knowledge_status,
    list_knowledge_categories,
    list_knowledge_documents,
    list_knowledge_sources,
    reindex_knowledge_embeddings,
    search_knowledge,
    sync_knowledge_source,
    ticket_knowledge_pack,
    upsert_knowledge_source,
)
from app.metaplanner_service import default_config_payload, get_latest_or_run, run_metaplanner
from app.knowledge.external_fetch import live_fetch_status
from app.research.artifacts import build_research_artifact_bundle
from app.research.export import export_dataset_bundle, export_research_run_bundle, export_tickets_csv, export_tickets_json
from app.research.generator import load_manifest, write_dataset
from app.research.media_generator import build_synthetic_live_bundle
from app.research.service import load_latest_research_run, run_research_suite
from app.research.synthetic_browser import list_synthetic_cases, resolve_media_path
from app.research.lifelike.pipeline import build_lifelike_bundle
from app.simulation.calibrate import calibrate_from_research
from app.simulation.io import export_latest_bundle as export_simulation_bundle, load_latest_run as load_latest_simulation
from app.simulation.service import run_simulation, run_sweep
from app.schemas import (
    LoginRequest,
    KnowledgeDialogRequest,
    KnowledgeSourceSyncRequest,
    KnowledgeSourceUpsertRequest,
    KnowledgeUrlIngestRequest,
    MetaPlannerRunRequest,
    RequesterOperatorBindingsUpdate,
    TicketCommentCreate,
    TicketCreate,
    TicketDecision,
    TicketPreviewRequest,
    TriagePolicySettingsUpdate,
    TicketFieldsApply,
    TicketUpdateStatus,
    SimulationRunRequest,
    UserCreate,
    UserUpdate,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    # Guarantee a visible knowledge corpus for demo/defense: seed playbooks if empty,
    # then fill missing RAG embeddings when the embedding API is available.
    try:
        from app.knowledge import ensure_seed_corpus

        ensure_seed_corpus()
        status = knowledge_status()
        missing = int(status.get('missing_embedding_chunks') or 0)
        chunks = int(status.get('chunk_count') or 0)
        if chunks == 0:
            # Second pass after registry init edge-cases
            ensure_seed_corpus()
            status = knowledge_status()
            missing = int(status.get('missing_embedding_chunks') or 0)
        if missing > 0:
            reindex_knowledge_embeddings(force=False)
    except Exception:
        pass
    yield


app = FastAPI(title=settings.app_title, version='0.6.2', lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

STATIC_DIR = Path(__file__).resolve().parent / 'static'
STATIC_INDEX = STATIC_DIR / 'index.html'
STATIC_PORTAL = STATIC_DIR / 'portal.html'
STATIC_SPLASH = STATIC_DIR / 'splash.html'
METAPLANNER_DIR = STATIC_DIR / 'metaplanner'
METAPLANNER_INDEX = METAPLANNER_DIR / 'index.html'
METAPLANNER_DESIGNER = METAPLANNER_DIR / 'plan-designer.html'
METAPLANNER_SCENARIO_LAB = METAPLANNER_DIR / 'scenario-lab.html'
app.mount('/assets', StaticFiles(directory=STATIC_DIR), name='assets')

MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
ALLOWED_ATTACHMENT_SUFFIXES = {
    '.png', '.jpg', '.jpeg', '.webp', '.pdf', '.txt', '.log',
    '.docx', '.xlsx', '.pptx', '.md', '.csv', '.json',
    '.wav', '.mp3', '.ogg', '.m4a', '.webm',
}
ALLOWED_ATTACHMENT_MIME_TYPES = {
    'image/png',
    'image/jpeg',
    'image/webp',
    'audio/wav',
    'audio/mpeg',
    'audio/ogg',
    'audio/webm',
    'audio/mp4',
    'application/pdf',
    'text/plain',
    'text/x-log',
    'text/markdown',
    'text/csv',
    'application/json',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'application/zip',
    'application/octet-stream',
}


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r'[^A-Za-z0-9._-]+', '_', Path(name or 'attachment').name)
    return cleaned or 'attachment'


def _extract_on_upload(name: str, mime_type: str, content: bytes) -> tuple[str, str | None]:
    """Store light text on upload; OCR/STT only when operator requests convert."""
    return extract_on_upload(name, mime_type, content)


def _ticket_or_404(ticket_id: int, user: dict) -> dict:
    """Единая проверка доступа к заявке с учётом контуров сервисных служб.

    Чужой контур отдаётся как 404, чтобы не раскрывать существование заявки.
    """
    ticket = repository.get_ticket(ticket_id, viewer=user)
    if not ticket:
        raise HTTPException(status_code=404, detail='Ticket not found')
    return ticket


def _contour_http_error(exc: repository.ContourError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=str(exc))


def _knowledge_http_error(exc: Exception) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))



# ── Статические страницы: заставка, портал, кабинет оператора, экраны MetaPlanner ──
@app.get('/')
def root() -> FileResponse:
    # Стартовая страница — заставка «Service Request Log» с кнопкой Sign in → /portal
    return FileResponse(STATIC_SPLASH)


@app.get('/splash')
def splash_root() -> FileResponse:
    return FileResponse(STATIC_SPLASH)


@app.get('/ops')
def ops_root() -> FileResponse:
    return FileResponse(STATIC_INDEX)


@app.get('/portal')
def portal_root() -> FileResponse:
    return FileResponse(STATIC_PORTAL)


@app.get('/metaplanner')
def metaplanner_dashboard() -> FileResponse:
    return FileResponse(METAPLANNER_INDEX)


@app.get('/metaplanner/plan-designer')
def metaplanner_plan_designer() -> FileResponse:
    return FileResponse(METAPLANNER_DESIGNER)


@app.get('/metaplanner/scenario-lab')
def metaplanner_scenario_lab() -> FileResponse:
    return FileResponse(METAPLANNER_SCENARIO_LAB)



# ── Служебные проверки: /health (жив ли процесс), /ready (готовность, статус LLM/RAG) ──
@app.get('/health')
def health() -> dict:
    return {'status': 'ok', 'app': settings.app_title}


@app.get('/ready')
def readiness() -> dict:
    db_path = resolve_sqlite_path(settings.database_url)
    db_ready = db_path.parent.exists()
    llm = llm_status()
    knowledge = knowledge_status(probe_runtime=False)
    return {
        'status': 'ready' if db_ready else 'degraded',
        'app': settings.app_title,
        'database': {
            'ready': db_ready,
            'driver': 'sqlite',
            'path': str(db_path),
        },
        'llm': llm,
        'knowledge': knowledge,
        'public_domain': settings.public_domain or None,
    }



# ── MetaPlanner / BPSO: конфиг сценариев, последний план, запуск оптимизации ──
@app.get('/api/metaplanner/config')
def metaplanner_config(
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return default_config_payload()


@app.get('/api/metaplanner/latest')
def metaplanner_latest(
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    return get_latest_or_run(viewer=user)


@app.post('/api/metaplanner/run')
def metaplanner_run_endpoint(
    payload: MetaPlannerRunRequest,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    return run_metaplanner(raw_config=payload.config, persist=payload.persist, viewer=user)



# ── База знаний (RAG): поиск, статус, переиндексация, администрирование источников ──
@app.get('/api/knowledge/search')
def knowledge_search_endpoint(
    q: str | None = None,
    ticket_id: int | None = Query(default=None, alias='ticketId'),
    limit: int = Query(default=6, ge=1, le=20),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    ticket = None
    if ticket_id is not None:
        ticket = repository.get_ticket(ticket_id, viewer=user)
        if not ticket:
            raise HTTPException(status_code=404, detail='Ticket not found')
    return search_knowledge(q=q, ticket=ticket, limit=limit)


@app.get('/api/knowledge/status')
def knowledge_status_endpoint(
    probe_runtime: bool = Query(default=False, alias='probeRuntime'),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    payload = knowledge_status(probe_runtime=probe_runtime)
    payload['external_fetch'] = live_fetch_status()
    return payload


@app.get('/api/knowledge/external/status')
def knowledge_external_status(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return live_fetch_status()


@app.post('/api/knowledge/reindex')
def knowledge_reindex_endpoint(
    force: bool = Query(default=False),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return reindex_knowledge_embeddings(force=force)


@app.get('/api/admin/knowledge/sources')
def knowledge_sources_endpoint(
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return list_knowledge_sources()


@app.get('/api/admin/knowledge/categories')
def knowledge_categories_endpoint(
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return list_knowledge_categories()


@app.get('/api/admin/knowledge/documents')
def knowledge_documents_endpoint(
    q: str | None = None,
    source_slug: str | None = Query(default=None, alias='sourceSlug'),
    category_slug: str | None = Query(default=None, alias='categorySlug'),
    visibility: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return list_knowledge_documents(
        q=q,
        source_slug=source_slug,
        category_slug=category_slug,
        visibility=visibility,
        limit=limit,
    )


@app.post('/api/admin/knowledge/sources')
def knowledge_source_upsert_endpoint(
    payload: KnowledgeSourceUpsertRequest,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    try:
        return upsert_knowledge_source(payload.model_dump(exclude_none=True), user)
    except ValueError as exc:
        raise _knowledge_http_error(exc) from exc


@app.post('/api/admin/knowledge/ingest/url')
def knowledge_url_ingest_endpoint(
    payload: KnowledgeUrlIngestRequest,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    try:
        return ingest_url_document(
            url=payload.url,
            actor=user,
            category_slug=payload.category_slug,
            visibility=payload.visibility,
            source_slug=payload.source_slug,
            tags=payload.tags,
        )
    except ValueError as exc:
        raise _knowledge_http_error(exc) from exc


@app.post('/api/admin/knowledge/ingest/upload')
async def knowledge_upload_ingest_endpoint(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    summary: str | None = Form(default=None),
    category_slug: str | None = Form(default=None),
    visibility: str = Form(default='internal'),
    source_slug: str = Form(default='manual-upload'),
    tags: str | None = Form(default=None),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    content = await file.read()
    await file.close()
    tag_list = [item.strip() for item in (tags or '').split(',') if item.strip()]
    try:
        return ingest_uploaded_document(
            name=file.filename or 'knowledge-upload',
            mime_type=(file.content_type or 'application/octet-stream').lower(),
            content=content,
            actor=user,
            title=title,
            summary=summary,
            category_slug=category_slug,
            visibility=visibility,
            source_slug=source_slug,
            tags=tag_list,
        )
    except ValueError as exc:
        raise _knowledge_http_error(exc) from exc


@app.post('/api/admin/knowledge/sources/{source_id}/sync')
def knowledge_source_sync_endpoint(
    source_id: int,
    payload: KnowledgeSourceSyncRequest,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    try:
        return sync_knowledge_source(
            source_id,
            actor=user,
            discover_limit=payload.discover_limit,
            max_documents=payload.max_documents,
        )
    except ValueError as exc:
        raise _knowledge_http_error(exc) from exc


@app.post('/api/admin/knowledge/dialog')
def knowledge_dialog_endpoint(
    payload: KnowledgeDialogRequest,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    ticket = None
    if payload.ticket_id is not None:
        ticket = repository.get_ticket(payload.ticket_id, viewer=user)
        if not ticket:
            raise HTTPException(status_code=404, detail='Ticket not found')
    try:
        return knowledge_dialog(
            question=payload.question,
            ticket=ticket,
            visibility=payload.visibility,
            source_slug=payload.source_slug,
            category_slug=payload.category_slug,
            limit=payload.limit,
        )
    except ValueError as exc:
        raise _knowledge_http_error(exc) from exc



# ── Аутентификация: вход по логину/паролю → токен сессии; профиль; выход ──
@app.post('/api/auth/login')
def login(payload: LoginRequest) -> dict:
    user = repository.authenticate_user(payload.username, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    token = repository.create_session(user['id'])
    return {'token': token, 'user': user}


@app.get('/api/auth/me')
def me(user: dict = Depends(get_current_user)) -> dict:
    return {'user': user}


@app.post('/api/auth/logout')
def logout(
    token: str = Depends(get_bearer_token),
    user: dict = Depends(get_current_user),
) -> dict:
    repository.delete_session(token)
    return {'status': 'logged_out', 'user': user}



# ── Заявки: список/фильтры, создание, предпросмотр AI, карточка, AI-анализ, решение оператора,
#    статусы, комментарии, вложения ──
@app.get('/api/tickets')
def list_tickets(
    status: str | None = None,
    q: str | None = None,
    assigned_group: str | None = None,
    sla_risk: str | None = Query(default=None, alias='slaRisk'),
    needs_review: bool | None = Query(default=None, alias='needsReview'),
    priority: str | None = None,
    category: str | None = None,
    department: str | None = None,
    date_from: str | None = Query(default=None, alias='dateFrom'),
    date_to: str | None = Query(default=None, alias='dateTo'),
    reporter: str | None = None,
    extraction: str | None = None,
    user: dict = Depends(get_current_user),
) -> list[dict]:
    return repository.list_tickets(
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
        viewer=user,
    )


@app.post('/api/tickets')
def create_ticket(payload: TicketCreate, user: dict = Depends(get_current_user)) -> dict:
    try:
        return repository.create_ticket(payload.model_dump(), user)
    except repository.ContourError as exc:
        raise _contour_http_error(exc) from exc


@app.get('/api/service-operators')
def service_operators(user: dict = Depends(get_current_user)) -> dict:
    """Выпадающий список «Сервисная поддержка» для формы новой заявки."""
    return repository.available_service_operators(user)


@app.post('/api/tickets/preview')
def preview_ticket(payload: TicketPreviewRequest, user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return repository.preview_ticket(payload.model_dump())


@app.get('/api/tickets/{ticket_id}')
def get_ticket(ticket_id: int, user: dict = Depends(get_current_user)) -> dict:
    ticket = repository.get_ticket(ticket_id, viewer=user)
    if not ticket:
        raise HTTPException(status_code=404, detail='Ticket not found')
    return ticket


@app.get('/api/tickets/{ticket_id}/knowledge')
def get_ticket_knowledge(ticket_id: int, user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    ticket = _ticket_or_404(ticket_id, user)
    return ticket_knowledge_pack(ticket, allow_external=True)


@app.get('/api/tickets/{ticket_id}/similar')
def get_similar_tickets(
    ticket_id: int,
    limit: int = Query(default=3, ge=1, le=10),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    _ticket_or_404(ticket_id, user)
    items = repository.find_similar_tickets(ticket_id, limit=limit, viewer=user)
    return {
        'ticket_id': ticket_id,
        'items': items,
        'total': len(items),
    }


@app.post('/api/tickets/{ticket_id}/analyze')
def analyze_ticket(
    ticket_id: int,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    ticket = _ticket_or_404(ticket_id, user)

    assessment = run_ai_orchestrator(
        ticket,
        knowledge_context=ticket_knowledge_pack(ticket, allow_external=True),
        policy_settings=repository.get_active_policy(),
    )
    updated = repository.save_ai_analysis(ticket_id, assessment, user)
    if not updated:
        raise HTTPException(status_code=500, detail='Failed to save AI analysis')
    return updated


@app.post('/api/tickets/{ticket_id}/ai-suggest')
def ai_suggest_alias(
    ticket_id: int,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    return analyze_ticket(ticket_id, user)


@app.post('/api/tickets/{ticket_id}/decision')
def ticket_decision(
    ticket_id: int,
    payload: TicketDecision,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    _ticket_or_404(ticket_id, user)
    updated = repository.apply_ai_decision(ticket_id, payload.model_dump(exclude_none=True), user)
    if not updated:
        raise HTTPException(status_code=404, detail='AI suggestion or ticket not found')
    return updated


@app.post('/api/tickets/{ticket_id}/status')
def update_status(
    ticket_id: int,
    payload: TicketUpdateStatus,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    _ticket_or_404(ticket_id, user)
    updated = repository.update_ticket_status(ticket_id, payload.status, user)
    if not updated:
        raise HTTPException(status_code=404, detail='Ticket not found')
    return updated


@app.post('/api/tickets/{ticket_id}/comments')
def add_comment(
    ticket_id: int,
    payload: TicketCommentCreate,
    user: dict = Depends(get_current_user),
) -> dict:
    _ticket_or_404(ticket_id, user)
    updated = repository.add_comment(ticket_id, payload.body, payload.visibility, user)
    if not updated:
        raise HTTPException(status_code=404, detail='Ticket not found')
    return updated


@app.get('/api/tickets/{ticket_id}/attachments')
def ticket_attachments(ticket_id: int, user: dict = Depends(get_current_user)) -> dict:
    ticket = repository.get_ticket(ticket_id, viewer=user)
    if not ticket:
        raise HTTPException(status_code=404, detail='Ticket not found')
    return {'items': repository.list_attachments(ticket_id, viewer=user)}


@app.post('/api/tickets/{ticket_id}/attachments')
async def upload_attachment(
    ticket_id: int,
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
) -> dict:
    ticket = repository.get_ticket(ticket_id, viewer=user)
    if not ticket:
        raise HTTPException(status_code=404, detail='Ticket not found')

    original_name = _safe_filename(file.filename or 'attachment')
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_ATTACHMENT_SUFFIXES:
        raise HTTPException(status_code=400, detail='Unsupported file type')

    mime_type = (file.content_type or 'application/octet-stream').lower()
    if mime_type not in ALLOWED_ATTACHMENT_MIME_TYPES:
        raise HTTPException(status_code=400, detail='Unsupported media type')

    content = await file.read()
    await file.close()
    size_bytes = len(content)
    if size_bytes <= 0:
        raise HTTPException(status_code=400, detail='Empty files are not allowed')
    if size_bytes > MAX_ATTACHMENT_BYTES:
        raise HTTPException(status_code=413, detail='Attachment is too large')

    target_dir = uploads_root() / str(ticket_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{secrets.token_hex(8)}{suffix}"
    target_path = target_dir / stored_name
    target_path.write_bytes(content)
    extraction_status, extracted_text = _extract_on_upload(original_name, mime_type, content)

    attachment = repository.create_attachment_record(
        ticket_id,
        original_name=original_name,
        stored_name=stored_name,
        mime_type=mime_type,
        size_bytes=size_bytes,
        storage_path=str(target_path),
        extraction_status=extraction_status,
        extracted_text=extracted_text,
        actor=user,
    )
    if not attachment:
        if target_path.exists():
            target_path.unlink()
        raise HTTPException(status_code=404, detail='Ticket not found')
    return attachment


@app.get('/api/attachments/{attachment_id}')
def download_attachment(attachment_id: int, user: dict = Depends(get_current_user)) -> FileResponse:
    attachment = repository.get_attachment(attachment_id, viewer=user, raw=True)
    if not attachment:
        raise HTTPException(status_code=404, detail='Attachment not found')
    path = Path(attachment['storage_path'])
    if not path.exists():
        raise HTTPException(status_code=404, detail='Attachment file is missing')
    mime = attachment['mime_type'] or 'application/octet-stream'
    # Inline so ticket/corpus <img> previews render in-browser (not forced download)
    inline = mime.startswith('image/') or mime.startswith('audio/')
    return FileResponse(
        path,
        media_type=mime,
        filename=attachment['original_name'],
        content_disposition_type='inline' if inline else 'attachment',
    )



# ── Политика триажа: текущие пороги, история ревизий, изменение и откат ──
@app.get('/api/settings/triage-policy')
def get_triage_policy(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return repository.get_active_policy()


@app.get('/api/settings/triage-policy/history')
def get_triage_policy_history(
    limit: int = Query(default=12, ge=1, le=50),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return {'items': repository.list_policy_history(limit=limit)}


@app.put('/api/settings/triage-policy')
def update_triage_policy(
    payload: TriagePolicySettingsUpdate,
    user: dict = Depends(require_roles('admin')),
) -> dict:
    return repository.update_active_policy(payload.model_dump(), user)


@app.post('/api/settings/triage-policy/rollback/{revision_id}')
def rollback_triage_policy(
    revision_id: int,
    user: dict = Depends(require_roles('admin')),
) -> dict:
    updated = repository.rollback_active_policy(revision_id, user)
    if not updated:
        raise HTTPException(status_code=404, detail='Policy revision not found')
    return updated



# ── Исследовательский корпус: прогон сравнения режимов AI, датасет, синтетические медиа ──
@app.get('/api/research/latest')
def research_latest(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    latest = load_latest_research_run()
    if not latest:
        raise HTTPException(status_code=404, detail='Research artifacts not found')
    return latest


@app.post('/api/research/run')
def research_run(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return run_research_suite()


@app.get('/api/research/dataset')
def research_dataset(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return export_dataset_bundle()


@app.get('/api/research/dataset/manifest')
def research_dataset_manifest(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return load_manifest()


@app.post('/api/research/dataset/regenerate')
def research_dataset_regenerate(
    seed: int = Query(default=42),
    user: dict = Depends(require_roles('admin')),
) -> dict:
    del user
    return write_dataset(seed=seed, variants_per_perturbation=2)


@app.post('/api/research/artifacts/build')
def research_artifacts_build(user: dict = Depends(require_roles('admin'))) -> dict:
    del user
    return build_research_artifact_bundle()


@app.post('/api/research/synthetic-live/build')
def research_synthetic_live_build(
    seed: int = Query(default=42),
    user: dict = Depends(require_roles('admin')),
) -> dict:
    del user
    return build_synthetic_live_bundle(seed=seed)


@app.post('/api/research/lifelike/build')
def research_lifelike_build(
    seed: int = Query(default=42),
    mode: str = Query(default='generate', pattern='^(enrich|generate)$'),
    variants: int = Query(default=1, ge=1, le=3),
    max_cases: int | None = Query(default=None, ge=1, le=2000),
    prefer_comfy: bool = Query(default=True, alias='preferComfy'),
    user: dict = Depends(require_roles('admin')),
) -> dict:
    """Build multi-channel lifelike dataset (ComfyUI/TTS when available)."""
    del user
    return build_lifelike_bundle(
        seed=seed,
        mode=mode,
        variants_per_flow=variants,
        prefer_comfy=prefer_comfy,
        max_cases=max_cases,
    )


@app.get('/api/research/synthetic-live')
def research_synthetic_live_list(
    media_only: bool = Query(default=True, alias='mediaOnly'),
    perturbation: str | None = None,
    kind: str | None = None,
    q: str | None = None,
    limit: int = Query(default=36, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    return list_synthetic_cases(
        media_only=media_only,
        perturbation=perturbation,
        kind=kind,
        q=q,
        limit=limit,
        offset=offset,
    )


@app.get('/api/research/synthetic-live/media/{media_path:path}')
def research_synthetic_live_media(
    media_path: str,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> FileResponse:
    del user
    target = resolve_media_path(media_path)
    if not target:
        raise HTTPException(status_code=404, detail='Media file not found')
    suffix = target.suffix.lower()
    media_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.webp': 'image/webp',
        '.pdf': 'application/pdf',
        '.wav': 'audio/wav',
        '.ogg': 'audio/ogg',
        '.mp3': 'audio/mpeg',
    }
    return FileResponse(target, media_type=media_types.get(suffix, 'application/octet-stream'), filename=target.name)



# ── Simulation Lab (DES): калибровка, прогон, sweep ──
@app.post('/api/simulation/calibrate')
def simulation_calibrate(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    return calibrate_from_research()


@app.post('/api/simulation/run')
def simulation_run(
    payload: SimulationRunRequest | None = None,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    data = payload.model_dump() if payload else {}
    return run_simulation(data)


@app.post('/api/simulation/sweep')
def simulation_sweep(
    payload: SimulationRunRequest | None = None,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    del user
    data = payload.model_dump() if payload else {}
    # keep defense grid snappy for UI
    if data.get('defense_grid', True):
        data['replications'] = min(int(data.get('replications') or 12), 12)
    return run_sweep(data)


@app.get('/api/simulation/latest')
def simulation_latest(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    latest = load_latest_simulation()
    if not latest:
        raise HTTPException(status_code=404, detail='Simulation artifacts not found')
    return latest



# ── Экспорт результатов (JSON/CSV) ──
@app.get('/api/export/simulation/latest')
def export_simulation_latest(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    try:
        return export_simulation_bundle()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get('/api/export/tickets')
def export_tickets(
    format: str = Query(default='json', pattern='^(json|csv)$'),
    user: dict = Depends(require_roles('operator', 'admin')),
):
    scope_sql, scope_params = repository.ticket_scope_clause(user, alias='t')
    if format == 'csv':
        payload = export_tickets_csv(scope_sql=scope_sql, scope_params=scope_params)
        return PlainTextResponse(payload, media_type='text/csv; charset=utf-8')
    return JSONResponse(export_tickets_json(scope_sql=scope_sql, scope_params=scope_params))


@app.get('/api/export/research/latest')
def export_research_latest(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    del user
    try:
        return export_research_run_bundle()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post('/api/tickets/{ticket_id}/attachments/{attachment_id}/convert')
def convert_attachment_to_template(
    ticket_id: int,
    attachment_id: int,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    """Run OCR/STT on operator request and map result into editable ticket fields."""
    ticket = repository.get_ticket(ticket_id, viewer=user)
    if not ticket:
        raise HTTPException(status_code=404, detail='Ticket not found')
    attachment = repository.get_attachment(attachment_id, viewer=user, raw=True)
    if not attachment or attachment['ticket_id'] != ticket_id:
        raise HTTPException(status_code=404, detail='Attachment not found')

    path = Path(attachment['storage_path'])
    content = path.read_bytes() if path.exists() else b''
    payload = convert_attachment_to_ticket_fields(
        attachment['original_name'],
        attachment['mime_type'],
        content,
        existing_text=attachment.get('extracted_text'),
        force_media=True,
    )
    # Persist OCR/STT result so filters/badges reflect operator-triggered extraction
    status = payload.get('extraction_status') or 'metadata_only'
    if status == 'cached_text':
        status = attachment.get('extraction_status') or 'text_extracted'
    repository.update_attachment_extraction(
        attachment_id,
        extraction_status=status,
        extracted_text=payload.get('raw_text'),
        actor=user,
    )
    # Prefer ticket defaults for empty reporter/department
    fields = payload['fields']
    if not fields.get('reporter'):
        fields['reporter'] = ticket.get('reporter') or user.get('full_name') or 'Оператор'
    if not fields.get('department'):
        fields['department'] = ticket.get('department') or 'Не указано'
    payload['fields'] = fields
    payload['ticket_id'] = ticket_id
    payload['attachment_id'] = attachment_id
    payload['attachment_name'] = attachment['original_name']
    payload['mime_type'] = attachment['mime_type']
    return payload


@app.post('/api/tickets/{ticket_id}/apply-fields')
def apply_ticket_fields(
    ticket_id: int,
    payload: TicketFieldsApply,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    """Apply operator-reviewed fields from convert panel; optionally re-run AI analyze."""
    _ticket_or_404(ticket_id, user)
    data = {k: v for k, v in payload.model_dump().items() if k != 'run_analyze' and v is not None}
    updated = repository.update_ticket_fields(ticket_id, data, user, source='media_convert')
    if not updated:
        raise HTTPException(status_code=404, detail='Ticket not found')

    analysis = None
    if payload.run_analyze:
        try:
            analysis = run_ai_orchestrator(updated)
            repository.save_ai_analysis(ticket_id, analysis, user)
            updated = repository.get_ticket(ticket_id, viewer=user) or updated
        except Exception as exc:  # pragma: no cover - defensive offline path
            analysis = {
                'error': str(exc),
                'fallback': True,
                'fallback_reason': 'analyze_failed_after_apply',
            }

    return {'ticket': updated, 'analysis': analysis}



# ── Дашборды и статистика очереди ──
@app.get('/api/dashboard/queue')
def dashboard_queue(
    status: str | None = None,
    q: str | None = None,
    assigned_group: str | None = None,
    sla_risk: str | None = Query(default=None, alias='slaRisk'),
    needs_review: bool | None = Query(default=None, alias='needsReview'),
    priority: str | None = None,
    category: str | None = None,
    department: str | None = None,
    date_from: str | None = Query(default=None, alias='dateFrom'),
    date_to: str | None = Query(default=None, alias='dateTo'),
    reporter: str | None = None,
    extraction: str | None = None,
    user: dict = Depends(require_roles('operator', 'admin')),
) -> dict:
    return repository.get_dashboard_queue(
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
        viewer=user,
    )


@app.get('/api/dashboard/stats')
def dashboard_stats(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    return repository.get_dashboard_stats(viewer=user)


@app.get('/api/stats')
def stats_alias(user: dict = Depends(require_roles('operator', 'admin'))) -> dict:
    return repository.get_dashboard_stats(viewer=user)


# ── User management (admin only) ─────────────────────────────────────────────


# ── Администрирование пользователей (только admin) ──
@app.get('/api/admin/users')
def list_users(
    sort: str | None = Query(default=None, pattern='^(username|full_name|role|created_at)$'),
    order: str = Query(default='asc', pattern='^(asc|desc)$'),
    user: dict = Depends(require_roles('admin')),
) -> dict:
    del user
    return {
        'items': repository.list_users(sort=sort, order=order),
        'service_operators': repository.list_service_operators(),
        'sort': sort,
        'order': order,
    }


@app.post('/api/admin/users')
def create_user(payload: UserCreate, user: dict = Depends(require_roles('admin'))) -> dict:
    del user
    if payload.operator_ids and payload.role != 'requester':
        raise HTTPException(status_code=400, detail='Привязка к операторам доступна только для роли «Заявитель».')
    if payload.operator_ids:
        # проверяем привязки до создания учётки, чтобы не оставлять «полусозданного» пользователя
        valid = {op['id'] for op in repository.list_service_operators()}
        invalid = sorted(set(payload.operator_ids) - valid)
        if invalid:
            raise HTTPException(status_code=400, detail=f'Не являются операторами сервисных служб: {invalid}')
    try:
        created = repository.create_user(
            username=payload.username,
            password=payload.password,
            full_name=payload.full_name,
            role=payload.role,
            is_total_operator=payload.is_total_operator,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if payload.operator_ids:
        created = repository.set_requester_operator_bindings(created['id'], payload.operator_ids)
    return created


@app.put('/api/admin/users/{user_id}/operators')
def set_user_operator_bindings(
    user_id: int,
    payload: RequesterOperatorBindingsUpdate,
    actor: dict = Depends(require_roles('admin')),
) -> dict:
    """Назначить заявителю операторов сервисной поддержки (контуры)."""
    del actor
    try:
        updated = repository.set_requester_operator_bindings(user_id, payload.operator_ids)
    except repository.ContourError as exc:
        raise _contour_http_error(exc) from exc
    if not updated:
        raise HTTPException(status_code=404, detail='Пользователь не найден.')
    return updated


@app.patch('/api/admin/users/{user_id}')
def update_user(
    user_id: int,
    payload: UserUpdate,
    actor: dict = Depends(require_roles('admin')),
) -> dict:
    # Prevent admin from accidentally removing their own admin role
    if actor['id'] == user_id and payload.role and payload.role != 'admin':
        raise HTTPException(status_code=400, detail='Нельзя изменить роль собственной учётной записи.')
    try:
        updated = repository.update_user(
            user_id,
            username=payload.username,
            full_name=payload.full_name,
            role=payload.role,
            password=payload.password,
            is_total_operator=payload.is_total_operator,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail='Пользователь не найден.')
    if payload.operator_ids is not None and updated['role'] == 'requester':
        try:
            updated = repository.set_requester_operator_bindings(user_id, payload.operator_ids)
        except repository.ContourError as exc:
            raise _contour_http_error(exc) from exc
    return updated


@app.delete('/api/admin/users/{user_id}')
def delete_user(
    user_id: int,
    actor: dict = Depends(require_roles('admin')),
) -> dict:
    if actor['id'] == user_id:
        raise HTTPException(status_code=400, detail='Нельзя удалить собственную учётную запись.')
    deleted = repository.delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail='Пользователь не найден.')
    return {'status': 'deleted', 'user_id': user_id}



from app.research_contour.api import router as research_contour_router  # noqa: E402  (исследовательский контур)
app.include_router(research_contour_router)
