"""Настройки приложения из переменных окружения (и необязательного ``backend/.env``).

``load_env_file`` читает ``backend/.env`` (если он есть) и НЕ перезаписывает уже
заданные переменные окружения. Все параметры собраны в dataclass ``Settings``;
единственный экземпляр — ``settings``. Полный список переменных с описанием —
``backend/.env.example`` и ``docs/wiki/Configuration.md``.

Секретов в коде нет: ключ LLM (``LLM_API_KEY``) и пароли демо-учёток
(``DEMO_*_PASSWORD``) задаются только через окружение.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / '.env'


def load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue

        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env_file(ENV_PATH)


def _as_bool(value: str, *, default: bool) -> bool:
    if not value:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


def _as_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    return float(raw) if raw else default


def _as_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw else default


@dataclass(slots=True)
class Settings:
    app_title: str = os.getenv('APP_TITLE', 'Proactive Service Desk AI')
    app_host: str = os.getenv('APP_HOST', '127.0.0.1')
    app_port: int = int(os.getenv('APP_PORT', '8000'))
    database_url: str = os.getenv('DATABASE_URL', 'sqlite:///./service_desk.db')
    demo_seed: bool = _as_bool(os.getenv('DEMO_SEED', 'false'), default=False)
    # Пароли демо-учёток задаются ТОЛЬКО через окружение (.env). Если пароль пуст,
    # соответствующая учётная запись не создаётся (см. app.db._seed_users).
    demo_requester_password: str = os.getenv('DEMO_REQUESTER_PASSWORD', '').strip()
    demo_operator_password: str = os.getenv('DEMO_OPERATOR_PASSWORD', '').strip()
    demo_admin_password: str = os.getenv('DEMO_ADMIN_PASSWORD', '').strip()
    session_ttl_hours: int = int(os.getenv('SESSION_TTL_HOURS', '12'))
    ai_prompt_version: str = os.getenv('AI_PROMPT_VERSION', 'triage-v1')
    llm_api_key: str = os.getenv('LLM_API_KEY', os.getenv('OPENAI_API_KEY', '')).strip()
    llm_api_base: str = os.getenv(
        'LLM_API_BASE',
        os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
    ).strip()
    llm_model: str = os.getenv('LLM_MODEL', os.getenv('OPENAI_MODEL', 'gpt-4o-mini')).strip()
    llm_timeout_seconds: float = float(os.getenv('LLM_TIMEOUT_SECONDS', '15'))
    llm_access_dat_path: str = os.getenv('LLM_ACCESS_DAT_PATH', os.getenv('ACCESS_DAT_PATH', '')).strip()
    llm_temperature: float = _as_float('LLM_TEMPERATURE', 0.2)
    llm_top_p: float = _as_float('LLM_TOP_P', 0.9)
    llm_frequency_penalty: float = _as_float('LLM_FREQUENCY_PENALTY', 0.0)
    llm_presence_penalty: float = _as_float('LLM_PRESENCE_PENALTY', 0.0)
    llm_max_tokens: int = _as_int('LLM_MAX_TOKENS', 250)
    rag_enabled: bool = _as_bool(os.getenv('RAG_ENABLED', 'true'), default=True)
    rag_top_k: int = _as_int('RAG_TOP_K', 3)
    rag_candidate_limit: int = _as_int('RAG_CANDIDATE_LIMIT', 12)
    rag_chunk_size: int = _as_int('RAG_CHUNK_SIZE', 900)
    rag_chunk_overlap: int = _as_int('RAG_CHUNK_OVERLAP', 120)
    rag_embedding_model: str = os.getenv('RAG_EMBEDDING_MODEL', 'text-embedding-3-small').strip()
    public_domain: str = os.getenv('PUBLIC_DOMAIN', '').strip()
    proxy_port: int = _as_int('PROXY_PORT', 18081)
    external_fetch_enabled: bool = _as_bool(os.getenv('EXTERNAL_FETCH_ENABLED', 'true'), default=True)
    external_fetch_timeout_seconds: float = float(os.getenv('EXTERNAL_FETCH_TIMEOUT_SECONDS', '12'))
    external_fetch_cache_ttl_seconds: int = _as_int('EXTERNAL_FETCH_CACHE_TTL_SECONDS', 86400)
    external_fetch_max_chars: int = _as_int('EXTERNAL_FETCH_MAX_CHARS', 1800)


def resolve_sqlite_path(database_url: str) -> Path:
    prefix = 'sqlite:///'
    if not database_url.startswith(prefix):
        raise ValueError('Only sqlite:/// URLs are supported in the starter')

    raw_path = database_url[len(prefix):]
    path = Path(raw_path)
    if not path.is_absolute():
        path = BASE_DIR / raw_path.removeprefix('./')
    return path


settings = Settings()


def demo_account_passwords() -> dict[str, str]:
    """Пароли демо-учёток из окружения: {username: password}; пустые значения отброшены."""
    pairs = {
        'requester': settings.demo_requester_password,
        'operator': settings.demo_operator_password,
        'admin': settings.demo_admin_password,
    }
    return {name: pwd for name, pwd in pairs.items() if pwd}


def uploads_root() -> Path:
    return BASE_DIR / 'data' / 'uploads'


def research_runs_root() -> Path:
    return BASE_DIR / 'research_runs'
