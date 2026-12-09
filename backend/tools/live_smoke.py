"""Живой smoke-тест уже запущенного сервиса (по умолчанию http://127.0.0.1:8000).

Не входит в pytest: обращается к работающему серверу по HTTP.
Параметры берутся из окружения:
  SMOKE_BASE_URL   — адрес сервиса (по умолчанию http://127.0.0.1:8000);
  SMOKE_USERNAME   — логин оператора (по умолчанию operator);
  SMOKE_PASSWORD   — пароль (по умолчанию значение DEMO_OPERATOR_PASSWORD).
Запуск: python tools/live_smoke.py
"""
from __future__ import annotations

import os

import httpx

BASE = os.getenv('SMOKE_BASE_URL', 'http://127.0.0.1:8000').rstrip('/')
SMOKE_USERNAME = os.getenv('SMOKE_USERNAME', 'operator')
SMOKE_PASSWORD = os.getenv('SMOKE_PASSWORD', os.getenv('DEMO_OPERATOR_PASSWORD', ''))
ok: list[str] = []
fail: list[tuple[str, str]] = []


def check(name: str, cond: bool, detail: str = '') -> None:
    if cond:
        ok.append(name)
        print(f'  OK  {name}' + (f' — {detail}' if detail else ''))
    else:
        fail.append((name, detail))
        print(f' FAIL {name}' + (f' — {detail}' if detail else ''))


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=90.0, trust_env=False) as c:
        for path in ['/', '/ops', '/portal', '/health', '/ready', '/docs']:
            r = c.get(path)
            check(f'GET {path}', r.status_code == 200, f'status={r.status_code}')

        ready = c.get('/ready').json()
        check('ready.llm', 'llm' in ready and 'configured' in ready['llm'], str(ready.get('llm')))

        r = c.post('/api/auth/login', json={'username': SMOKE_USERNAME, 'password': SMOKE_PASSWORD})
        check('login operator', r.status_code == 200, r.text[:120])
        token = r.json().get('token') if r.status_code == 200 else None
        headers = {'Authorization': f'Bearer {token}'} if token else {}

        r = c.get('/api/auth/me', headers=headers)
        check(
            'auth/me',
            r.status_code == 200 and r.json().get('user', {}).get('role') == 'operator',
        )

        r = c.post(
            '/api/tickets',
            headers=headers,
            json={
                'title': 'Локальный тест: принтер бухгалтерии',
                'description': (
                    'Прошу наладить работоспособность принтера в кабинете бухгалтерии '
                    'для локального smoke-теста.'
                ),
                'reporter': 'Тестов Т. Т.',
                'department': 'Бухгалтерия',
                'impacted_users': 3,
            },
        )
        check(
            'create ticket',
            r.status_code == 200,
            f"id={r.json().get('id') if r.status_code == 200 else r.text[:80]}",
        )
        tid = r.json()['id'] if r.status_code == 200 else None

        if tid:
            r = c.post(f'/api/tickets/{tid}/analyze', headers=headers)
            suggestion = r.json().get('latest_suggestion') if r.status_code == 200 else None
            cat = (suggestion or {}).get('category') or r.json().get('category')
            check('analyze', r.status_code == 200 and bool(suggestion), f'cat={cat}')

            png = b'\x89PNG\r\n\x1a\n' + b'\x00' * 128
            r = c.post(
                f'/api/tickets/{tid}/attachments',
                headers=headers,
                files={'file': ('printer_scan.png', png, 'image/png')},
            )
            check(
                'upload attachment',
                r.status_code == 200,
                f"status={r.json().get('extraction_status') if r.status_code == 200 else r.text[:80]}",
            )
            aid = r.json().get('id') if r.status_code == 200 else None

            if aid:
                r = c.post(f'/api/tickets/{tid}/attachments/{aid}/convert', headers=headers)
                body = r.json() if r.status_code == 200 else {}
                check(
                    'convert OCR',
                    r.status_code == 200 and body.get('editable') and body.get('fields', {}).get('title'),
                    f"quality={body.get('quality_score')} method={body.get('extraction_method')}",
                )

                fields = body.get('fields') or {}
                desc = fields.get('description') or 'OCR smoke description text for ticket apply'
                if len(desc) < 10:
                    desc = desc + ' — дополнение для smoke'
                r = c.post(
                    f'/api/tickets/{tid}/apply-fields',
                    headers=headers,
                    json={
                        'title': fields.get('title') or 'Прошу наладить принтер',
                        'description': desc[:5000],
                        'reporter': fields.get('reporter') or 'Тестов Т. Т.',
                        'department': fields.get('department') or 'Бухгалтерия',
                        'impacted_users': int(fields.get('impacted_users') or 3),
                        'run_analyze': True,
                    },
                )
                ticket = r.json().get('ticket') if r.status_code == 200 else None
                check(
                    'apply-fields + AI',
                    r.status_code == 200 and bool(ticket),
                    f"title={(ticket or {}).get('title', '')[:40]}",
                )

        # After convert, title/department may change; filter still works if we use applied department
        detail = c.get(f'/api/tickets/{tid}', headers=headers)
        applied_dept = (detail.json() or {}).get('department') if detail.status_code == 200 else 'Бухгалтерия'
        r = c.get('/api/tickets', headers=headers, params={'department': applied_dept or 'Бухгалтерия'})
        found = r.status_code == 200 and any(item.get('id') == tid for item in (r.json() or []))
        check(
            'multi search',
            found,
            f'dept={applied_dept} n={len(r.json()) if r.status_code == 200 else 0}',
        )

        r = c.get('/api/export/tickets', headers=headers, params={'format': 'csv'})
        check('export tickets csv', r.status_code == 200 and len(r.content) > 20, f'bytes={len(r.content)}')

        r = c.get('/api/research/dataset/manifest', headers=headers)
        check(
            'research manifest',
            r.status_code == 200,
            f"keys={list(r.json().keys())[:6] if r.status_code == 200 else r.text[:60]}",
        )

        r = c.post('/api/simulation/calibrate', headers=headers)
        check('simulation calibrate', r.status_code == 200 and 'modes' in r.json())

        r = c.post(
            '/api/simulation/run',
            headers=headers,
            json={'replications': 3, 'seed': 7, 'defense_grid': True},
        )
        check(
            'simulation run',
            r.status_code == 200 and 'metrics' in r.json(),
            f"run_id={r.json().get('run_id') if r.status_code == 200 else ''}",
        )

        r = c.post(
            '/api/simulation/sweep',
            headers=headers,
            json={'replications': 3, 'seed': 3, 'defense_grid': True},
        )
        check(
            'simulation sweep',
            r.status_code == 200 and bool(r.json().get('cells')),
            f"grid={r.json().get('grid_size') if r.status_code == 200 else 0}",
        )

        r = c.get('/api/simulation/latest', headers=headers)
        check('simulation latest', r.status_code == 200)

        r = c.get('/api/export/simulation/latest', headers=headers)
        check('export simulation', r.status_code == 200 and bool(r.json().get('files')))

        for path in ['/assets/app.js', '/assets/styles.css', '/assets/portal.js']:
            r = c.get(path)
            check(f'static {path}', r.status_code == 200, f'bytes={len(r.content)}')

    print()
    print(f'SUMMARY: {len(ok)} ok, {len(fail)} fail')
    if fail:
        print('FAILURES:')
        for name, detail in fail:
            print(f'  - {name}: {detail}')
        raise SystemExit(1)
    print('ALL LIVE SMOKE CHECKS PASSED')
    print(f'Open: {BASE}/ops  ({SMOKE_USERNAME} / пароль из SMOKE_PASSWORD или DEMO_OPERATOR_PASSWORD)')
    print('      http://127.0.0.1:8000/     (portal requester)')


if __name__ == '__main__':
    main()
