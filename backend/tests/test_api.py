import os
import io
import zipfile

from fastapi.testclient import TestClient

from app.main import app
from app.research.service import run_research_suite


client = TestClient(app)

def build_minimal_docx(text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('[Content_Types].xml', '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>''')
        archive.writestr('_rels/.rels', '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>''')
        archive.writestr('word/document.xml', f'''<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>{text}</w:t></w:r></w:p>
  </w:body>
</w:document>''')
    return buffer.getvalue()


def build_minimal_pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
    return f"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R >> endobj
4 0 obj << /Length {len(stream)} >>
stream
{stream}
endstream
endobj
xref
0 5
0000000000 65535 f 
trailer << /Root 1 0 R /Size 5 >>
startxref
0
%%EOF""".encode('latin-1')


def login_as_operator() -> dict:
    response = client.post(
        '/api/auth/login',
        json={'username': 'operator', 'password': os.environ['DEMO_OPERATOR_PASSWORD']},
    )
    assert response.status_code == 200
    return response.json()


def auth_headers(token: str) -> dict:
    return {'Authorization': f'Bearer {token}'}


def create_sample_ticket(token: str) -> int:
    response = client.post(
        '/api/tickets',
        json={
            'title': 'Проблема с доступом к общему ресурсу',
            'description': 'Сотрудники отдела не могут открыть сетевую папку, нужна проверка прав доступа.',
            'reporter': 'Мария Соколова',
            'department': 'Операционный отдел',
            'impacted_users': 5,
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 200
    return response.json()['id']


def test_login_me_logout_flow():
    logged_in = login_as_operator()
    token = logged_in['token']

    me = client.get('/api/auth/me', headers=auth_headers(token))
    assert me.status_code == 200
    assert me.json()['user']['role'] == 'operator'

    logout = client.post('/api/auth/logout', headers=auth_headers(token))
    assert logout.status_code == 200

    me_after = client.get('/api/auth/me', headers=auth_headers(token))
    assert me_after.status_code == 401


def test_ticket_analysis_and_decision_flow():
    logged_in = login_as_operator()
    token = logged_in['token']

    create_response = client.post(
        '/api/tickets',
        json={
            'title': 'Не работает VPN на филиале',
            'description': 'С утра филиал не подключается к VPN, сотрудники не могут открыть 1С.',
            'reporter': 'Мария Егорова',
            'department': 'Филиал',
            'impacted_users': 18,
        },
        headers=auth_headers(token),
    )
    assert create_response.status_code == 200
    ticket = create_response.json()
    ticket_id = ticket['id']

    analyze = client.post(
        f'/api/tickets/{ticket_id}/analyze',
        headers=auth_headers(token),
    )
    assert analyze.status_code == 200
    analyzed = analyze.json()
    assert analyzed['latest_suggestion']['category'] == 'Сетевая инфраструктура'

    decision = client.post(
        f'/api/tickets/{ticket_id}/decision',
        json={
            'decision': 'accept',
            'reason': 'Маршрутизация подтверждена оператором',
            'status': 'triaged',
        },
        headers=auth_headers(token),
    )
    assert decision.status_code == 200
    decided = decision.json()
    assert decided['operator_decision'] == 'accepted'
    assert decided['status'] == 'triaged'

    stats = client.get('/api/dashboard/stats', headers=auth_headers(token))
    assert stats.status_code == 200
    assert stats.json()['accepted_ai'] >= 1


def test_legacy_ai_suggest_alias():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = create_sample_ticket(token)

    suggest = client.post(
        f'/api/tickets/{ticket_id}/ai-suggest',
        headers=auth_headers(token),
    )
    assert suggest.status_code == 200
    payload = suggest.json()
    assert payload['latest_suggestion'] is not None
    assert payload['last_ai_run_at'] is not None


def test_queue_filters_and_comments():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = create_sample_ticket(token)

    queue = client.get(
        '/api/dashboard/queue?needsReview=true',
        headers=auth_headers(token),
    )
    assert queue.status_code == 200
    assert 'items' in queue.json()
    assert any(item['id'] == ticket_id for item in queue.json()['items'])

    comment = client.post(
        f'/api/tickets/{ticket_id}/comments',
        json={'body': 'Проверяю контакт с пользователем', 'visibility': 'internal'},
        headers=auth_headers(token),
    )
    assert comment.status_code == 200
    assert any(item['title'] == 'Добавлен комментарий' for item in comment.json()['events'])


def test_knowledge_status_reindex_and_similar_tickets(monkeypatch):
    logged_in = login_as_operator()
    token = logged_in['token']

    monkeypatch.setattr(
        'app.knowledge.service.embed_texts',
        lambda texts, model=None: [[0.14, 0.28, 0.42] for _ in texts],
    )

    status = client.get(
        '/api/knowledge/status?probeRuntime=true',
        headers=auth_headers(token),
    )
    assert status.status_code == 200
    status_payload = status.json()
    assert 'chunk_count' in status_payload
    assert status_payload['runtime_embedding_available'] is True

    reindex = client.post(
        '/api/knowledge/reindex',
        headers=auth_headers(token),
    )
    assert reindex.status_code == 200
    assert reindex.json()['embedded_chunk_count'] >= 0

    anchor_id = client.post(
        '/api/tickets',
        json={
            'title': 'Филиал не может подключиться к VPN',
            'description': 'Филиал потерял VPN, 1С и сетевые папки недоступны.',
            'reporter': 'Елена',
            'department': 'Филиал',
            'impacted_users': 8,
        },
        headers=auth_headers(token),
    ).json()['id']

    client.post(
        '/api/tickets',
        json={
            'title': 'VPN в филиале недоступен после ночной смены',
            'description': 'Пользователи филиала не могут открыть 1С по VPN.',
            'reporter': 'Олег',
            'department': 'Филиал',
            'impacted_users': 6,
        },
        headers=auth_headers(token),
    )

    similar = client.get(
        f'/api/tickets/{anchor_id}/similar',
        headers=auth_headers(token),
    )
    assert similar.status_code == 200
    payload = similar.json()
    assert payload['items']
    assert payload['items'][0]['similarity_score'] >= 2


def test_admin_knowledge_catalog_and_dialog(monkeypatch):
    logged_in = login_as_operator()
    token = logged_in['token']

    monkeypatch.setattr(
        'app.knowledge.service.answer_with_citations',
        lambda question, citations, context=None: {
            'answer': f"Подтверждено материалом: {citations[0]['title']}" if citations else 'Ничего не найдено',
            'source': 'fallback:test',
            'citations': citations,
        },
    )

    upload = client.post(
        '/api/admin/knowledge/ingest/upload',
        headers=auth_headers(token),
        files={'file': ('knowledge.txt', 'Регламент восстановления VPN: проверить шлюз, MFA и маршрутизацию.'.encode('utf-8'), 'text/plain')},
        data={
            'title': 'Регламент восстановления VPN',
            'summary': 'Тестовый материал для knowledge dialog.',
            'category_slug': 'network-infrastructure',
            'visibility': 'internal',
            'source_slug': 'manual-upload',
            'tags': 'vpn,reglament',
        },
    )
    assert upload.status_code == 200
    uploaded_doc = upload.json()['document']
    assert uploaded_doc['title'] == 'Регламент восстановления VPN'

    documents = client.get(
        '/api/admin/knowledge/documents?sourceSlug=manual-upload&q=VPN',
        headers=auth_headers(token),
    )
    assert documents.status_code == 200
    items = documents.json()['items']
    assert any(item['id'] == uploaded_doc['id'] for item in items)

    dialog = client.post(
        '/api/admin/knowledge/dialog',
        headers=auth_headers(token),
        json={
            'question': 'Какие шаги указаны для восстановления VPN?',
            'source_slug': 'manual-upload',
            'category_slug': 'network-infrastructure',
            'visibility': 'internal',
            'limit': 4,
        },
    )
    assert dialog.status_code == 200
    payload = dialog.json()
    assert payload['answer'] == 'Подтверждено материалом: Регламент восстановления VPN'
    assert payload['citations']
    assert payload['citations'][0]['title'] == 'Регламент восстановления VPN'


def test_preview_settings_and_analyze_share_policy():
    operator = login_as_operator()
    operator_token = operator['token']

    admin = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': os.environ['DEMO_ADMIN_PASSWORD']},
    ).json()
    admin_token = admin['token']

    before = client.get('/api/tickets', headers=auth_headers(operator_token))
    preview = client.post(
        '/api/tickets/preview',
        json={
            'title': 'Сбросить пароль в портале подрядчиков',
            'description': 'Подрядчик не может войти в портал после первого входа, требуется сброс пароля и проверка MFA.',
            'reporter': 'Ольга Фролова',
            'department': 'Закупки',
            'impacted_users': 1,
            'asset_id': 'NB-44',
            'location': 'Удаленно',
            'source_channel': 'email',
        },
        headers=auth_headers(operator_token),
    )
    assert preview.status_code == 200
    assert preview.json()['needs_human_review'] is True
    assert preview.json()['citations']

    update_policy = client.put(
        '/api/settings/triage-policy',
        json={
            'auto_accept_threshold': 0.7,
            'low_data_min_description_chars': 20,
            'mandatory_review_categories': [],
            'mandatory_review_priorities': [],
        },
        headers=auth_headers(admin_token),
    )
    assert update_policy.status_code == 200

    preview_after = client.post(
        '/api/tickets/preview',
        json={
            'title': 'Сбросить пароль в портале подрядчиков',
            'description': 'Подрядчик не может войти в портал после первого входа, требуется сброс пароля и проверка MFA.',
            'reporter': 'Ольга Фролова',
            'department': 'Закупки',
            'impacted_users': 1,
            'asset_id': 'NB-44',
            'location': 'Удаленно',
            'source_channel': 'email',
        },
        headers=auth_headers(operator_token),
    )
    assert preview_after.status_code == 200
    assert preview_after.json()['needs_human_review'] is False

    ticket_id = client.post(
        '/api/tickets',
        json={
            'title': 'Сбросить пароль в портале подрядчиков',
            'description': 'Подрядчик не может войти в портал после первого входа, требуется сброс пароля и проверка MFA.',
            'reporter': 'Ольга Фролова',
            'department': 'Закупки',
            'impacted_users': 1,
            'asset_id': 'NB-44',
            'location': 'Удаленно',
            'source_channel': 'email',
        },
        headers=auth_headers(operator_token),
    ).json()['id']
    analyze = client.post(
        f'/api/tickets/{ticket_id}/analyze',
        headers=auth_headers(operator_token),
    )
    assert analyze.status_code == 200
    assert analyze.json()['latest_suggestion']['needs_human_review'] is False

    after = client.get('/api/tickets', headers=auth_headers(operator_token))
    assert len(after.json()) == len(before.json()) + 1


def test_attachment_upload_list_and_download():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = create_sample_ticket(token)

    upload = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
        files={'file': ('incident.txt', b'vpn logs and screenshot notes', 'text/plain')},
    )
    assert upload.status_code == 200
    attachment = upload.json()
    assert attachment['original_name'] == 'incident.txt'

    rejected = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
        files={'file': ('malware.exe', b'boom', 'application/octet-stream')},
    )
    assert rejected.status_code == 400

    listed = client.get(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
    )
    assert listed.status_code == 200
    assert len(listed.json()['items']) == 1

    downloaded = client.get(
        f"/api/attachments/{attachment['id']}",
        headers=auth_headers(token),
    )
    assert downloaded.status_code == 200
    assert downloaded.content == b'vpn logs and screenshot notes'

    detailed = client.get(f'/api/tickets/{ticket_id}', headers=auth_headers(token))
    assert any(item['title'] == 'Добавлено вложение' for item in detailed.json()['events'])
    assert detailed.json()['attachments'][0]['extraction_status'] in {'text_extracted', 'partial_text', 'metadata_only'}



def test_docx_attachment_text_extraction_and_retrieval_context():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = client.post(
        '/api/tickets',
        json={
            'title': 'После обновления пропал доступ к рабочему контуру',
            'description': 'Описание короткое, подробная диагностика приложена отдельным файлом.',
            'reporter': 'Наталья Романова',
            'department': 'Коммерческий отдел',
            'impacted_users': 2,
        },
        headers=auth_headers(token),
    ).json()['id']

    upload = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
        files={'file': ('vpn_recovery.docx', build_minimal_docx('VPN AUTH_FAILED после обновления клиента и зацикливания MFA'), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')},
    )
    assert upload.status_code == 200
    payload = upload.json()
    assert payload['extraction_status'] == 'text_extracted'
    assert 'AUTH_FAILED' in payload['extracted_excerpt']

    knowledge = client.get(f'/api/tickets/{ticket_id}/knowledge', headers=auth_headers(token))
    assert knowledge.status_code == 200
    assert any(item['source_type'] == 'attachment' for item in knowledge.json()['items'])


def test_pdf_attachment_text_extraction():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = create_sample_ticket(token)

    upload = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
        files={'file': ('vpn_diagnostics.pdf', build_minimal_pdf('VPN AUTH_FAILED after client update'), 'application/pdf')},
    )
    assert upload.status_code == 200
    payload = upload.json()
    assert payload['extraction_status'] in {'partial_text', 'text_extracted'}
    assert 'AUTH_FAILED' in payload['extracted_excerpt']

def test_attachment_is_used_in_ticket_knowledge_and_ai_evidence():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = client.post(
        '/api/tickets',
        json={
            'title': 'Нужна проверка инцидента по приложенному логу',
            'description': 'Проблема описана кратко, подробности в лог-файле.',
            'reporter': 'Мария Соколова',
            'department': 'Операционный отдел',
            'impacted_users': 3,
        },
        headers=auth_headers(token),
    ).json()['id']

    upload = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
        files={'file': ('vpn.log', b'vpn gateway unreachable users cannot access 1c over vpn', 'text/plain')},
    )
    assert upload.status_code == 200

    knowledge = client.get(f'/api/tickets/{ticket_id}/knowledge', headers=auth_headers(token))
    assert knowledge.status_code == 200
    assert any(item['source_type'] == 'attachment' for item in knowledge.json()['items'])

    analyze = client.post(f'/api/tickets/{ticket_id}/analyze', headers=auth_headers(token))
    assert analyze.status_code == 200
    citations = analyze.json()['latest_suggestion']['citations']
    assert any(item['source_type'] == 'attachment' for item in citations)


def test_policy_history_and_rollback():
    admin = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': os.environ['DEMO_ADMIN_PASSWORD']},
    ).json()
    admin_token = admin['token']

    updated = client.put(
        '/api/settings/triage-policy',
        json={
            'auto_accept_threshold': 0.72,
            'low_data_min_description_chars': 18,
            'mandatory_review_categories': ['Инцидент ИБ'],
            'mandatory_review_priorities': [],
        },
        headers=auth_headers(admin_token),
    )
    assert updated.status_code == 200

    history = client.get('/api/settings/triage-policy/history', headers=auth_headers(admin_token))
    assert history.status_code == 200
    items = history.json()['items']
    assert len(items) >= 2
    assert items[0]['change_summary']
    assert any(change['field'] == 'auto_accept_threshold' for change in items[0]['changes'])
    target_revision_id = items[-1]['revision_id']

    rollback = client.post(
        f'/api/settings/triage-policy/rollback/{target_revision_id}',
        headers=auth_headers(admin_token),
    )
    assert rollback.status_code == 200
    payload = rollback.json()
    assert payload['rolled_back_from_revision_id'] == target_revision_id

    history_after = client.get('/api/settings/triage-policy/history', headers=auth_headers(admin_token))
    assert history_after.status_code == 200
    assert history_after.json()['items'][0]['action'] == 'rollback'

    active = client.get('/api/settings/triage-policy', headers=auth_headers(admin_token))
    assert active.status_code == 200
    assert active.json()['auto_accept_threshold'] == items[-1]['auto_accept_threshold']


def test_attachment_convert_and_apply_fields():
    logged_in = login_as_operator()
    token = logged_in['token']
    ticket_id = create_sample_ticket(token)

    upload = client.post(
        f'/api/tickets/{ticket_id}/attachments',
        headers=auth_headers(token),
        files={
            'file': (
                'printer_scan.png',
                b'\x89PNG\r\n\x1a\n' + b'\x00' * 64,
                'image/png',
            )
        },
    )
    assert upload.status_code == 200
    attachment = upload.json()
    # OCR/STT must not run on upload — only on operator convert
    assert attachment['extraction_status'] == 'pending'
    assert not attachment.get('extracted_excerpt')

    convert = client.post(
        f"/api/tickets/{ticket_id}/attachments/{attachment['id']}/convert",
        headers=auth_headers(token),
    )
    assert convert.status_code == 200
    payload = convert.json()
    assert payload['editable'] is True
    assert 'fields' in payload
    assert payload['fields']['title']
    assert payload['fields']['description']
    assert payload['quality_score'] is not None
    assert payload['extraction_status'] in {'ocr_text', 'metadata_only', 'voice_transcript'}

    # Convert persists extraction for filters/badges
    detailed = client.get(f'/api/tickets/{ticket_id}', headers=auth_headers(token))
    assert detailed.status_code == 200
    stored = next(a for a in detailed.json()['attachments'] if a['id'] == attachment['id'])
    assert stored['extraction_status'] in {'ocr_text', 'metadata_only', 'voice_transcript'}

    apply_resp = client.post(
        f'/api/tickets/{ticket_id}/apply-fields',
        headers=auth_headers(token),
        json={
            'title': 'Прошу наладить принтер в бухгалтерии',
            'description': 'Прошу наладить работоспособность принтера в кабинете бухгалтерии. Иванова А. А.',
            'reporter': 'Иванова А. А.',
            'department': 'Бухгалтерия',
            'impacted_users': 2,
            'location': 'кабинет бухгалтерии',
            'run_analyze': True,
        },
    )
    assert apply_resp.status_code == 200
    body = apply_resp.json()
    assert body['ticket']['title'].startswith('Прошу наладить')
    assert body['ticket']['department'] == 'Бухгалтерия'
    assert body['ticket']['latest_suggestion'] is not None or body.get('analysis') is not None


def test_multi_criteria_ticket_filters():
    logged_in = login_as_operator()
    token = logged_in['token']

    create = client.post(
        '/api/tickets',
        json={
            'title': 'Фильтр-тест: VPN филиала недоступен',
            'description': 'Сотрудники филиала не могут подключиться к VPN, нужен срочный разбор.',
            'reporter': 'Тестов Т. Т.',
            'department': 'Филиал Север',
            'impacted_users': 12,
        },
        headers=auth_headers(token),
    )
    assert create.status_code == 200
    ticket_id = create.json()['id']

    analyze = client.post(f'/api/tickets/{ticket_id}/analyze', headers=auth_headers(token))
    assert analyze.status_code == 200
    analyzed = analyze.json()
    priority = analyzed.get('priority') or analyzed.get('latest_suggestion', {}).get('priority')
    category = analyzed.get('category') or analyzed.get('latest_suggestion', {}).get('category')

    by_q = client.get('/api/tickets?q=VPN%20филиала', headers=auth_headers(token))
    assert by_q.status_code == 200
    assert any(item['id'] == ticket_id for item in by_q.json())

    by_dept = client.get('/api/tickets?department=Филиал', headers=auth_headers(token))
    assert by_dept.status_code == 200
    assert any(item['id'] == ticket_id for item in by_dept.json())

    if priority:
        by_priority = client.get(f'/api/tickets?priority={priority}', headers=auth_headers(token))
        assert by_priority.status_code == 200
        assert any(item['id'] == ticket_id for item in by_priority.json())

    if category:
        by_cat = client.get(f'/api/tickets?category={category}', headers=auth_headers(token))
        assert by_cat.status_code == 200
        assert any(item['id'] == ticket_id for item in by_cat.json())


def test_parse_ticket_fields_from_text_unit():
    from app.attachment_extractor import parse_ticket_fields_from_text

    fields = parse_ticket_fields_from_text(
        'Прошу наладить работоспособность принтера в кабинете бухгалтерии. Иванова А. А. Отдел: Бухгалтерия.'
    )
    assert 'принтер' in fields['title'].lower() or 'прошу' in fields['title'].lower()
    assert 'принтер' in fields['description'].lower()
    assert fields['reporter']
    assert fields['department']


def test_simulation_calibrate_run_sweep_export():
    logged_in = login_as_operator()
    token = logged_in['token']
    headers = auth_headers(token)

    cal = client.post('/api/simulation/calibrate', headers=headers)
    assert cal.status_code == 200
    assert 'modes' in cal.json()

    run = client.post(
        '/api/simulation/run',
        headers=headers,
        json={
            'replications': 3,
            'seed': 11,
            'horizon_slots': 8,
            'defense_grid': True,
        },
    )
    assert run.status_code == 200
    run_body = run.json()
    assert run_body['kind'] == 'single_run'
    assert 'sla_violation_rate' in run_body['metrics']
    assert 'ci95_low' in run_body['metrics']['sla_violation_rate']

    sweep = client.post(
        '/api/simulation/sweep',
        headers=headers,
        json={
            'replications': 4,
            'seed': 5,
            'defense_grid': True,
        },
    )
    assert sweep.status_code == 200
    sweep_body = sweep.json()
    assert sweep_body['kind'] == 'sweep'
    assert sweep_body['grid_size'] >= 8
    assert sweep_body['sensitivity_rank']
    assert sweep_body['cells']

    latest = client.get('/api/simulation/latest', headers=headers)
    assert latest.status_code == 200
    assert latest.json().get('run_id')

    exported = client.get('/api/export/simulation/latest', headers=headers)
    assert exported.status_code == 200
    assert exported.json().get('files')


def test_export_tickets_csv_and_json():
    logged_in = login_as_operator()
    token = logged_in['token']
    create_sample_ticket(token)

    csv_resp = client.get('/api/export/tickets?format=csv', headers=auth_headers(token))
    assert csv_resp.status_code == 200
    assert 'title' in csv_resp.text.lower() or 'id' in csv_resp.text.lower() or len(csv_resp.text) > 10

    json_resp = client.get('/api/export/tickets?format=json', headers=auth_headers(token))
    assert json_resp.status_code == 200
    payload = json_resp.json()
    assert 'items' in payload or isinstance(payload, list) or 'tickets' in payload or 'exported_at' in payload


def test_ready_exposes_llm_status():
    ready = client.get('/ready')
    assert ready.status_code == 200
    body = ready.json()
    assert 'llm' in body
    assert 'configured' in body['llm']


def test_synthetic_live_browser_api():
    logged_in = login_as_operator()
    token = logged_in['token']
    headers = auth_headers(token)

    listing = client.get('/api/research/synthetic-live?mediaOnly=true&limit=5', headers=headers)
    assert listing.status_code == 200
    payload = listing.json()
    assert 'items' in payload
    assert 'summary' in payload
    if payload.get('available') and payload['items']:
        media = payload['items'][0].get('media_files') or []
        assert media
        rel = media[0].get('path')
        assert rel
        media_resp = client.get(f'/api/research/synthetic-live/media/{rel}', headers=headers)
        assert media_resp.status_code == 200
        assert len(media_resp.content) > 100


def test_research_latest_endpoint():
    logged_in = login_as_operator()
    token = logged_in['token']

    run_research_suite()

    latest = client.get('/api/research/latest', headers=auth_headers(token))
    assert latest.status_code == 200
    payload = latest.json()
    assert payload['available'] is True
    assert 'rules_baseline' in payload['metrics']
    assert 'hybrid_grounded' in payload['metrics']






