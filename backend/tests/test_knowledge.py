import os
from fastapi.testclient import TestClient

from app.config import settings
from app.db import get_connection
from app.knowledge import (
    ensure_seed_corpus,
    ingest_uploaded_document,
    knowledge_dialog,
    knowledge_status,
    list_knowledge_documents,
    reindex_knowledge_embeddings,
    search_knowledge,
    ticket_knowledge_pack,
)
from app.main import app


client = TestClient(app)


def login_as_operator() -> dict:
    response = client.post(
        '/api/auth/login',
        json={'username': 'operator', 'password': os.environ['DEMO_OPERATOR_PASSWORD']},
    )
    assert response.status_code == 200
    return response.json()


def auth_headers(token: str) -> dict:
    return {'Authorization': f'Bearer {token}'}


def test_seed_corpus_is_indexed_and_searchable(monkeypatch):
    monkeypatch.setattr(settings, 'demo_seed', True)
    ensure_seed_corpus()

    conn = get_connection()
    try:
        doc_count = conn.execute('SELECT COUNT(*) FROM knowledge_documents').fetchone()[0]
        chunk_count = conn.execute('SELECT COUNT(*) FROM knowledge_chunks').fetchone()[0]
    finally:
        conn.close()

    result = search_knowledge(q='vpn филиал', limit=3)

    assert doc_count >= 8
    assert chunk_count >= 8
    assert result['items']
    assert 'VPN' in result['items'][0]['title']
    assert result['grounding_status'] in {'lexical_only', 'grounded'}


def test_ticket_knowledge_pack_returns_compact_citations(monkeypatch):
    monkeypatch.setattr(settings, 'demo_seed', True)
    ensure_seed_corpus()

    payload = ticket_knowledge_pack(
        {
            'id': 42,
            'title': 'Филиал не подключается к VPN',
            'description': 'Сотрудники не могут открыть 1С и сетевые ресурсы через VPN.',
            'department': 'Филиал',
            'category': 'Сетевая инфраструктура',
            'priority': 'Высокий',
        }
    )

    assert payload['items']
    assert payload['citations']
    citation = payload['citations'][0]
    assert citation['title']
    assert citation['source_type'] in {'playbook', 'runbook'}
    assert citation['score'] >= 0
    assert citation['excerpt']


def test_knowledge_status_and_reindex_flow(monkeypatch):
    monkeypatch.setattr(settings, 'demo_seed', True)
    monkeypatch.setattr('app.knowledge.service.embed_texts', lambda texts, model=None: None)
    ensure_seed_corpus()

    status_before = knowledge_status(probe_runtime=False)
    assert status_before['chunk_count'] >= 8
    assert status_before['embedded_chunk_count'] == 0
    assert status_before['grounding_mode'] == 'lexical_only'

    monkeypatch.setattr(
        'app.knowledge.service.embed_texts',
        lambda texts, model=None: [[0.11, 0.22, 0.33] for _ in texts],
    )
    reindexed = reindex_knowledge_embeddings(force=False)

    assert reindexed['updated_count'] == status_before['chunk_count']
    assert reindexed['embedded_chunk_count'] == status_before['chunk_count']
    assert reindexed['grounding_mode'] == 'grounded_ready'


def test_knowledge_api_and_grounded_analyze_flow(monkeypatch):
    monkeypatch.setattr(settings, 'demo_seed', True)
    ensure_seed_corpus()

    token = login_as_operator()['token']
    create_response = client.post(
        '/api/tickets',
        json={
            'title': 'Филиал потерял VPN и не может открыть 1С',
            'description': 'С утра филиал не подключается к VPN, работа в 1С и сетевых папках остановлена.',
            'reporter': 'Мария Егорова',
            'department': 'Филиал',
            'impacted_users': 18,
        },
        headers=auth_headers(token),
    )
    assert create_response.status_code == 200
    ticket_id = create_response.json()['id']

    search_response = client.get(
        '/api/knowledge/search?q=vpn%20филиал&ticketId={}'.format(ticket_id),
        headers=auth_headers(token),
    )
    assert search_response.status_code == 200
    search_payload = search_response.json()
    assert search_payload['items']

    analyze_response = client.post(
        f'/api/tickets/{ticket_id}/analyze',
        headers=auth_headers(token),
    )
    assert analyze_response.status_code == 200
    analyzed = analyze_response.json()
    latest = analyzed['latest_suggestion']
    assert latest['citations']
    assert latest['grounding_status'] in {'lexical_only', 'grounded'}
    assert latest['retrieval_query']

    knowledge_response = client.get(
        f'/api/tickets/{ticket_id}/knowledge',
        headers=auth_headers(token),
    )
    assert knowledge_response.status_code == 200
    assert knowledge_response.json()['items']

    detail_response = client.get(
        f'/api/tickets/{ticket_id}',
        headers=auth_headers(token),
    )
    assert detail_response.status_code == 200
    assert detail_response.json()['latest_suggestion']['citations']


def test_analyze_survives_when_retrieval_is_empty(monkeypatch):
    monkeypatch.setattr(settings, 'demo_seed', True)
    ensure_seed_corpus()

    token = login_as_operator()['token']
    create_response = client.post(
        '/api/tickets',
        json={
            'title': 'ZXQJ pipeline anomaly',
            'description': 'Qwxz kplm nvtr yzqj. Unknown subsystem and no matched operational runbook.',
            'reporter': 'Тестовый оператор',
            'department': 'RND',
            'impacted_users': 1,
        },
        headers=auth_headers(token),
    )
    assert create_response.status_code == 200
    ticket_id = create_response.json()['id']

    analyze_response = client.post(
        f'/api/tickets/{ticket_id}/analyze',
        headers=auth_headers(token),
    )
    assert analyze_response.status_code == 200
    latest = analyze_response.json()['latest_suggestion']
    assert latest['grounding_status'] == 'no_context'
    assert latest['citations'] == []


def test_knowledge_dialog_and_catalog_cover_uploaded_material(monkeypatch):
    monkeypatch.setattr(settings, 'demo_seed', True)
    monkeypatch.setattr(
        'app.knowledge.service.answer_with_citations',
        lambda question, citations, context=None: {
            'answer': f"Найден материал: {citations[0]['title']}" if citations else 'Ничего не найдено',
            'source': 'fallback:test',
            'citations': citations,
        },
    )

    ensure_seed_corpus()
    ingest_uploaded_document(
        name='vpn_policy.txt',
        mime_type='text/plain',
        content='VPN recovery checklist: проверить шлюз, MFA и политику split tunnel.'.encode('utf-8'),
        actor={'id': 2, 'username': 'operator'},
        title='VPN Recovery Checklist',
        summary='Краткий регламент восстановления VPN.',
        category_slug='network-infrastructure',
        visibility='internal',
        tags=['vpn', 'checklist'],
    )

    catalog = list_knowledge_documents(q='VPN Recovery Checklist', source_slug='manual-upload', limit=10)
    assert catalog['items']
    assert catalog['items'][0]['chunk_count'] >= 1
    assert catalog['items'][0]['source_slug'] == 'manual-upload'

    dialog = knowledge_dialog(
        question='Что делать при сбое VPN?',
        visibility='internal',
        source_slug='manual-upload',
        category_slug='network-infrastructure',
        limit=4,
    )
    assert dialog['answer'] == 'Найден материал: VPN Recovery Checklist'
    assert dialog['citations']
    assert dialog['citations'][0]['title'] == 'VPN Recovery Checklist'
