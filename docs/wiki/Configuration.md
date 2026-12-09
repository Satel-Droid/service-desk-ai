# Конфигурация

Все настройки задаются **переменными окружения**; для локальной работы их удобно хранить в `backend/.env`
(файл читается при старте и не перезаписывает уже заданные переменные окружения). Шаблон — `backend/.env.example`.
Файл `.env` в git не попадает (см. `.gitignore`).

## Приложение

| Переменная | По умолчанию | Описание |
|---|---|---|
| `APP_TITLE` | Proactive Service Desk AI | заголовок приложения в OpenAPI |
| `APP_HOST` / `APP_PORT` | 127.0.0.1 / 8000 | адрес и порт (в Docker — 0.0.0.0:8000) |
| `DATABASE_URL` | `sqlite:///./service_desk.db` | путь к SQLite (относительно `backend/`); другие СУБД не поддерживаются |
| `DEMO_SEED` | false | наполнить пустую БД демо-заявками |
| `SESSION_TTL_HOURS` | 12 | срок жизни токена сессии |
| `AI_PROMPT_VERSION` | triage-v1 | метка версии подсказки, сохраняется с AI-ответом |

## Демо-учётки (секреты!)

| Переменная | Описание |
|---|---|
| `DEMO_REQUESTER_PASSWORD` | пароль учётки `requester` |
| `DEMO_OPERATOR_PASSWORD` | пароль учётки `operator` |
| `DEMO_ADMIN_PASSWORD` | пароль учётки `admin` |

Пустой пароль → учётка не создаётся. Пароли хранятся в БД как PBKDF2-SHA256. В тестах значения подставляет
`tests/conftest.py`. Для публичного стенда задавайте длинные случайные пароли или отключите демо-учётки и заведите
собственных пользователей через API администратора.

## LLM (OpenAI-совместимый API)

| Переменная | По умолчанию | Описание |
|---|---|---|
| `LLM_API_KEY` (или `OPENAI_API_KEY`) | пусто | ключ; **секрет** |
| `LLM_API_BASE` (или `OPENAI_BASE_URL`) | https://api.openai.com/v1 | базовый URL |
| `LLM_MODEL` (или `OPENAI_MODEL`) | gpt-4o-mini | модель для объяснений |
| `LLM_ACCESS_DAT_PATH` (или `ACCESS_DAT_PATH`) | пусто | путь к файлу `access.dat` (альтернатива переменным; по умолчанию `backend/access.dat`) |
| `LLM_TEMPERATURE`, `LLM_TOP_P`, `LLM_FREQUENCY_PENALTY`, `LLM_PRESENCE_PENALTY` | 0.2 / 0.9 / 0 / 0 | параметры генерации |
| `LLM_MAX_TOKENS` | 250 | лимит ответа |
| `LLM_TIMEOUT_SECONDS` | 15 | таймаут запроса |

Формат `access.dat` — JSON `{"apiKey": "...", "baseURL": "...", "model": "..."}` (пример — `backend/access.dat.example`).
Файл содержит секрет и исключён из git и из Docker-образа.

## RAG и база знаний

| Переменная | По умолчанию | Описание |
|---|---|---|
| `RAG_ENABLED` | true | использовать контекст из БЗ в AI-анализе |
| `RAG_TOP_K` | 3 | сколько фрагментов отдавать |
| `RAG_CANDIDATE_LIMIT` | 12 | сколько кандидатов брать из FTS5 до переранжирования |
| `RAG_CHUNK_SIZE` / `RAG_CHUNK_OVERLAP` | 900 / 120 | размер и перекрытие чанков (символы) |
| `RAG_EMBEDDING_MODEL` | text-embedding-3-small | модель эмбеддингов |
| `EXTERNAL_FETCH_ENABLED` | true | разрешить загрузку публичных правовых источников по allowlist |
| `EXTERNAL_FETCH_TIMEOUT_SECONDS` | 12 | таймаут |
| `EXTERNAL_FETCH_CACHE_TTL_SECONDS` | 86400 | срок кеша |
| `EXTERNAL_FETCH_MAX_CHARS` | 1800 | максимальный размер сниппета |

## Вложения: OCR и речь

| Переменная | По умолчанию | Описание |
|---|---|---|
| `MEDIA_DEMO_FALLBACK` | false | при недоступных OCR/STT возвращать демо-текст |
| `OCR_VISION_TIMEOUT_SECONDS` | 120 | таймаут vision-OCR |
| `STT_MODELS` | whisper-1,gpt-4o-mini-transcribe,gpt-4o-transcribe | список моделей распознавания речи по порядку |
| `STT_TIMEOUT_SECONDS` | 240 | таймаут распознавания |

## Публикация

| Переменная | По умолчанию | Описание |
|---|---|---|
| `PUBLIC_DOMAIN` | пусто | домен стенда, только для отображения в `/ready` |
| `PROXY_PORT` | 18081 | порт на 127.0.0.1, который публикует docker-compose для nginx |

## Исследовательский контур

| Переменная | По умолчанию | Описание |
|---|---|---|
| `RC_DATA_DIR` | каталог БД + `/research_contour` | журнал прогонов и резервные копии применений |
| `RC_MAX_WORKERS` | 1 | одновременных расчётов |
| `RC_MAX_EVALS` | 300000 | верхняя граница числа вычислений F на прогон |
| `RC_JOB_TIMEOUT_S` | 900 | таймаут задания, с |
| `RC_MAX_RUNS` | 200 | порог предупреждения о размере журнала |

## Синтетические медиа (только для исследований)

`TTS_PROVIDER`, `TTS_VOICE`, `TTS_HTTP_URL`, `TTS_DISABLED`, `TTS_STRICT_QWEN3`, `QWEN3_TTS_ROOT`, `QWEN3_TTS_DEVICE`,
`QWEN3_TTS_DISABLED`, `COMFYUI_URL`, `COMFYUI_DISABLED`, `COMFYUI_CHECKPOINT`, `COMFYUI_WORKFLOW_JSON`,
`LIFELIKE_DOC_MODE`, `LIFELIKE_FONT_DIRS` (каталоги шрифтов с кириллицей, разделитель — как у PATH), `ARTIFACTS_ROOT`,
`SYNTHETIC_CORPUS_ROOT`, `IMAGEMAGICK_BIN`. Образец настроек ComfyUI — `backend/app/research/lifelike/comfy_portable.env.example`.
Эти переменные нужны только для генерации синтетических сканов и голосов; сервис работает без них.

## Скрипт live-smoke

`SMOKE_BASE_URL`, `SMOKE_USERNAME`, `SMOKE_PASSWORD` — для `backend/tools/live_smoke.py` (проверка запущенного сервиса).
