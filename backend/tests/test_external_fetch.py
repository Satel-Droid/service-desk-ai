from app.knowledge.external_fetch import _domain_allowed, _strip_html, fetch_allowlisted_url
from app.knowledge.service import search_external_snippets


def test_domain_allowlist():
    assert _domain_allowed('https://support.atlassian.com/jira/docs/')
    assert not _domain_allowed('https://evil.example.com/page')


def test_strip_html_removes_tags():
    text = _strip_html('<p>VPN <strong>down</strong> for branch</p>')
    assert 'VPN down for branch' in text


def test_search_external_snippets_static_fallback(monkeypatch):
    monkeypatch.setattr(
        'app.knowledge.external_fetch.fetch_allowlisted_url',
        lambda *args, **kwargs: None,
    )
    results = search_external_snippets('servicenow jira integration oauth', live_fetch=True)
    assert results
    assert 'servicenow' in results[0]['title'].lower() or 'jira' in results[0]['title'].lower()


def test_fetch_allowlisted_url_uses_cache(monkeypatch, tmp_path):
    cache_file = tmp_path / 'cache.json'
    monkeypatch.setattr('app.knowledge.external_fetch.CACHE_PATH', cache_file)
    monkeypatch.setattr(
        'app.knowledge.external_fetch._cache_get',
        lambda url: {
            'title': 'Cached VPN guide',
            'excerpt': 'Check tunnel and routes.',
            'status': 'cache_hit',
            'fetched_at': 9999999999,
        },
    )
    payload = fetch_allowlisted_url('https://learn.microsoft.com/en-us/windows-server/remote/remote-access/remote-access')
    assert payload
    assert payload['fetch_status'] == 'cache_hit'
    assert 'tunnel' in payload['excerpt']