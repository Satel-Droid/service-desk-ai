const navItems = [
  { key: 'dashboard', title: 'Обзор', subtitle: 'Оперативная сводка и KPI', icon: 'dashboard' },
  { key: 'queue', title: 'Очередь', subtitle: 'Доска, верификация и быстрые действия', icon: 'queue' },
  { key: 'create', title: 'Новый тикет', subtitle: 'Управляемый intake с AI-предпросмотром', icon: 'spark' },
  { key: 'knowledge', title: 'База знаний', subtitle: 'Плейбуки, кейсы и RAG с цитированием', icon: 'book' },
  { key: 'lab', title: 'AI-лаборатория', subtitle: 'Экран метрик и экспериментов', icon: 'lab' },
  { key: 'corpus', title: 'Synthetic Corpus', subtitle: 'Браузер медиа-выборки OCR/голос', icon: 'database' },
  { key: 'analytics', title: 'Аналитика', subtitle: 'Нагрузка сервиса и SLA-риски', icon: 'chart' },
  { key: 'settings', title: 'Настройки', subtitle: 'Политики, маршрутизация и аудит', icon: 'settings' },
  { key: 'metaplanner', title: 'Метапланнер', subtitle: 'BPSO и менеджерский контур', icon: 'flow', externalUrl: '/metaplanner' },
  { key:'research', title:'Исследовательский контур', subtitle:'Эксперимент BPSO, графики, журнал', icon:'lab', externalUrl:'/research-contour' },
];

const icons = {
  dashboard: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12.5C3 8.76 3 6.89 4.17 5.72C5.34 4.55 7.21 4.55 10.95 4.55H13.05C16.79 4.55 18.66 4.55 19.83 5.72C21 6.89 21 8.76 21 12.5C21 16.24 21 18.11 19.83 19.28C18.66 20.45 16.79 20.45 13.05 20.45H10.95C7.21 20.45 5.34 20.45 4.17 19.28C3 18.11 3 16.24 3 12.5Z"/><path d="M8 9h3"/><path d="M13 9h3"/><path d="M8 15h3"/><path d="M13 15h3"/></svg>`,
  queue: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="5" height="14" rx="1.5"/><rect x="10" y="5" width="5" height="14" rx="1.5"/><rect x="17" y="5" width="4" height="14" rx="1.5"/></svg>`,
  spark: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2L4 14h6l-1 8 9-12h-6l1-8Z"/></svg>`,
  book: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 6.5A2.5 2.5 0 0 1 6.5 4H20v16H6.5A2.5 2.5 0 0 0 4 22V6.5Z"/><path d="M8 7h8"/><path d="M8 11h8"/></svg>`,
  lab: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2v5.5L4.5 17a3 3 0 0 0 2.6 4.5h9.8A3 3 0 0 0 19.5 17L14 7.5V2"/><path d="M8 2h8"/><path d="M7.5 15h9"/></svg>`,
  chart: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20v-11"/></svg>`,
  settings: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v4"/><path d="M12 17v4"/><path d="M4 12h4"/><path d="M16 12h4"/><path d="M6.5 6.5l2.8 2.8"/><path d="M14.7 14.7l2.8 2.8"/><path d="M17.5 6.5l-2.8 2.8"/><path d="M9.3 14.7l-2.8 2.8"/><circle cx="12" cy="12" r="3.5"/></svg>`,
  search: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="6"/><path d="m20 20-4.2-4.2"/></svg>`,
  alert: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 2.5 19h19L12 3Z"/><path d="M12 9v4.5"/><path d="M12 17h.01"/></svg>`,
  check: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m5 13 4 4L19 7"/></svg>`,
  human: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="7" r="3.5"/><path d="M5 20a7 7 0 0 1 14 0"/></svg>`,
  shield: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v5c0 4.3 2.7 8.3 7 10 4.3-1.7 7-5.7 7-10V6l-7-3Z"/><path d="m9.5 12 1.8 1.8L15 10"/></svg>`,
  arrow: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg>`,
  refresh: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a8 8 0 1 1-2.34-5.66"/><path d="M20 4v6h-6"/></svg>`,
  upload: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 16V4"/><path d="m7 9 5-5 5 5"/><path d="M4 20h16"/></svg>`,
  comment: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 15a4 4 0 0 1-4 4H8l-4 3V7a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4v8Z"/></svg>`,
  time: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>`,
  database: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="7" ry="3"/><path d="M5 5v6c0 1.7 3.1 3 7 3s7-1.3 7-3V5"/><path d="M5 11v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6"/></svg>`,
  flow: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8 7.5 10.5 16"/><path d="M16 7.5 13.5 16"/><path d="M8.5 6h7"/></svg>`,
  list: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 6h12"/><path d="M8 12h12"/><path d="M8 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/></svg>`,
  board: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="6" height="16" rx="1.5"/><rect x="10.5" y="4" width="4.5" height="10" rx="1.5"/><rect x="16.5" y="4" width="4.5" height="13" rx="1.5"/></svg>`,
};

const sampleSeedDataset = [
  {
    title: 'Сбой VPN блокирует бухгалтерию',
    description: 'С 08:15 сотрудники бухгалтерии не могут подключиться к VPN. Доступ к 1С недоступен, закрытие месяца остановлено. Нужна срочная восстановительная работа.',
    reporter: 'Иван Петров',
    department: 'Бухгалтерия',
    impacted_users: 12,
    status: 'new',
  },
  {
    title: 'Термопринтер склада печатает пустые этикетки',
    description: 'После обслуживания термопринтер на линии 2 печатает пустые наклейки. Подготовка отгрузок замедлена, затронуто около 6 операторов.',
    reporter: 'Наталья Сидорова',
    department: 'Склад',
    impacted_users: 6,
    status: 'triaged',
  },
  {
    title: 'CRM сильно тормозит у отдела продаж после обновления',
    description: 'После ночного релиза CRM открывается по 25-30 секунд, карточки лидов открываются нестабильно.',
    reporter: 'Артём Волк',
    department: 'Продажи',
    impacted_users: 18,
    status: 'in_progress',
  },
  {
    title: 'Сброс пароля в портале подрядчиков',
    description: 'Новый подрядчик не может войти в портал поставщиков после первого входа. Доступ нужно восстановить до сегодняшнего онбординга.',
    reporter: 'Ольга Фролова',
    department: 'Закупки',
    impacted_users: 1,
    status: 'resolved',
  },
  {
    title: 'Подозрительное письмо пришло в финансовый блок',
    description: 'Несколько сотрудников получили письмо с просьбой подтвердить банковские реквизиты зарплатного проекта. Нужна проверка ИБ.',
    reporter: 'Дмитрий Леонов',
    department: 'Финансы',
    impacted_users: 4,
    status: 'new',
  },
  {
    title: 'Ноутбук у инженера уходит в BSOD после обновления BIOS',
    description: 'Рабочая станция инженера падает в синий экран после обновления BIOS. На устройстве CAD-инструменты, работа по чертежам остановлена.',
    reporter: 'Сергей Иванченко',
    department: 'Инженерный отдел',
    impacted_users: 1,
    status: 'triaged',
  },
  {
    title: 'Нестабильный Wi-Fi в переговорных на 4 этаже',
    description: 'В переговорных на 4 этаже звонки Teams обрываются каждые несколько минут. Проблема затрагивает несколько комнат со вчерашнего дня.',
    reporter: 'Анна К.',
    department: 'Операционный блок',
    impacted_users: 20,
    status: 'in_progress',
  },
  {
    title: 'Нужен доступ к архивным документам 1С для аудита',
    description: 'Внутренний аудит запрашивает доступ к архивным документам 1С. У аудиторов отсутствуют необходимые права.',
    reporter: 'Марина С.',
    department: 'Внутренний аудит',
    impacted_users: 3,
    status: 'closed',
  },
];

const knowledgeCatalog = {
  network: [
    { title: 'Чек-лист триажа при сбое VPN', tags: ['network', 'critical'], summary: 'Проверка доступности шлюза, сервиса авторизации, split-tunnel-политик и геоограничений.' },
    { title: 'Плейбук по потере пакетов Wi‑Fi в переговорных', tags: ['wireless', 'operations'], summary: 'Диагностика радиосреды, проверка AP и стандартная последовательность восстановления.' },
    { title: 'Маршрут эскалации для филиальной сети', tags: ['SLA', 'routing'], summary: 'Используется, когда затронуто более 10 пользователей или критичная бизнес-функция.' },
  ],
  hardware: [
    { title: 'Диагностика пустой печати термопринтера', tags: ['hardware', 'warehouse'], summary: 'Проверка режима драйвера, плотности печати, ленты и ошибок спулера.' },
    { title: 'Чек-лист отката BIOS после неудачного обновления', tags: ['workstation', 'engineering'], summary: 'Безопасные шаги восстановления до замены устройства или полной переустановки.' },
    { title: 'Матрица решения: ремонт, замена, вендор', tags: ['asset', 'support'], summary: 'Определяет, когда чинить на месте, когда менять и когда эскалировать поставщику.' },
  ],
  access: [
    { title: 'Поток разблокировки учётной записи и сброса пароля', tags: ['access', 'identity'], summary: 'Сценарий верификации личности и SLA по типу пользователя.' },
    { title: 'Шаблон выдачи временных прав', tags: ['audit', 'governance'], summary: 'Как оформить ограниченный по времени доступ с аудиторским следом.' },
    { title: 'Чек-лист онбординга подрядчика в портал', tags: ['portal', 'vendor'], summary: 'Первый вход, активация MFA и проверка ролей доступа.' },
  ],
  applications: [
    { title: 'Плейбук инцидента доступности 1С', tags: ['1C', 'ERP'], summary: 'Восстановление доступа без потери целостности транзакций и с управляемой коммуникацией.' },
    { title: 'Runbook деградации производительности CRM', tags: ['crm', 'release'], summary: 'Проверка влияния релиза, нагрузки БД, кеша и условий отката.' },
    { title: 'Рубрикатор критичности бизнес-приложений', tags: ['priority', 'impact'], summary: 'Преобразует число затронутых пользователей и блокировку функций в приоритет.' },
  ],
  security: [
    { title: 'Протокол триажа фишингового инцидента', tags: ['security', 'email'], summary: 'Локализация, анализ почтовых ящиков, шаблон коммуникации и фиксация доказательств.' },
    { title: 'Маршрут эскалации подозрительных вложений', tags: ['SOC', 'incident'], summary: 'Что собрать до передачи в команду security operations.' },
    { title: 'Триггеры ручной проверки для событий ИБ', tags: ['verifier', 'governance'], summary: 'Правила уверенности и полноты данных для критических инцидентов.' },
  ],
};

const researchTemplate = [
  { name: 'Ручной триаж', speed: 9.8, accuracy: 74, routing: 68, note: 'Текущий базовый сценарий, где классификацию делает только оператор.' },
  { name: 'Правила (baseline)', speed: 4.6, accuracy: 81, routing: 79, note: 'Правила ускоряют обработку, но теряют устойчивость на пограничных кейсах.' },
  { name: 'Гибридный мультиагентный', speed: 2.7, accuracy: 91, routing: 89, note: 'Целевая архитектура для пилота и исследовательской части.' },
];

const DARK_THEMES = new Set(['slate-teal', 'forest-glass', 'oxide-copper', 'mono-blue']);
// Versioned key so old light demos (paper-sky in helix-theme) do not stick forever.
const THEME_STORAGE_KEY = 'helix-theme-v2';
const THEME_LEGACY_KEY = 'helix-theme';
const THEME_DEFAULT = 'slate-teal';

function isKnownTheme(themeKey) {
  return (
    DARK_THEMES.has(themeKey)
    || themeKey === 'paper-sky'
    || themeKey === 'sand-amber'
    || themeKey === 'mist-sage'
    || themeKey === 'ice-lilac'
  );
}

/** Session-wide theme: sessionStorage is source of truth for this browser session. */
function readStoredTheme() {
  try {
    const sessionTheme = sessionStorage.getItem(THEME_STORAGE_KEY);
    if (sessionTheme && isKnownTheme(sessionTheme)) return sessionTheme;
  } catch (_) {
    /* private mode / blocked storage */
  }
  try {
    const stored = localStorage.getItem(THEME_STORAGE_KEY);
    if (stored && isKnownTheme(stored)) return stored;
  } catch (_) {
    /* ignore */
  }
  // Do not inherit legacy light-demo preference; default product skin is dark.
  return THEME_DEFAULT;
}

function writeStoredTheme(themeKey) {
  try {
    sessionStorage.setItem(THEME_STORAGE_KEY, themeKey);
  } catch (_) {
    /* ignore */
  }
  try {
    localStorage.setItem(THEME_STORAGE_KEY, themeKey);
    localStorage.removeItem(THEME_LEGACY_KEY);
  } catch (_) {
    /* ignore */
  }
}

function syncThemeControls(themeKey = state.theme) {
  const themeSelect = document.getElementById('theme-quick-select');
  if (themeSelect && themeSelect.value !== themeKey) {
    themeSelect.value = themeKey;
  }
  const modeBtn = document.getElementById('theme-mode-toggle');
  if (modeBtn) {
    const dark = DARK_THEMES.has(themeKey);
    modeBtn.setAttribute('aria-pressed', dark ? 'true' : 'false');
    modeBtn.title = dark ? 'Сейчас тёмная тема (нажмите для светлой)' : 'Сейчас светлая тема (нажмите для тёмной)';
    modeBtn.textContent = dark ? 'Тёмная' : 'Светлая';
  }
  document.querySelectorAll('[data-theme-select]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.themeSelect === themeKey);
  });
}

function toggleThemeMode() {
  const dark = DARK_THEMES.has(state.theme);
  applyTheme(dark ? 'paper-sky' : THEME_DEFAULT);
}

const themeOptions = [
  {
    key: 'slate-teal',
    label: 'Тёмная · Slate Teal',
    description: 'Тёмный графитовый cockpit по умолчанию: спокойный teal и amber для приоритетов.',
    swatches: ['#0d1117', '#1a202a', '#7dc2bb', '#c8a56b'],
  },
  {
    key: 'forest-glass',
    label: 'Тёмная · Forest Glass',
    description: 'Тёмный хвойный фон с мятными акцентами для длительной операторской смены.',
    swatches: ['#0b1311', '#17211d', '#79c79d', '#9eb8c7'],
  },
  {
    key: 'oxide-copper',
    label: 'Тёмная · Oxide Copper',
    description: 'Инженерная тёмная схема: уголь, сталь и медный акцент.',
    swatches: ['#12110f', '#25201b', '#d4a06d', '#8bb2ba'],
  },
  {
    key: 'mono-blue',
    label: 'Тёмная · Mono Blue',
    description: 'Сдержанный bluesteel без неона, ближе к enterprise-интерфейсу.',
    swatches: ['#0c1016', '#1b2230', '#8ba8c8', '#b7c3d2'],
  },
  {
    key: 'paper-sky',
    label: 'Светлая · Paper Sky',
    description: 'Нейтральная светлая тема для ежедневной операторской работы и презентаций.',
    swatches: ['#f5f8fc', '#e9eff8', '#3f6ec2', '#2f8f8a'],
  },
  {
    key: 'sand-amber',
    label: 'Светлая · Sand Amber',
    description: 'Тёплая светлая схема для управленческих встреч и аналитических экранов.',
    swatches: ['#fbf7ef', '#f3e9d7', '#a66328', '#2c6f6f'],
  },
  {
    key: 'mist-sage',
    label: 'Светлая · Mist Sage',
    description: 'Спокойная светло-зелёная тема с мягким контрастом и акцентом на читаемость.',
    swatches: ['#f2f8f5', '#e3efe9', '#2e7a62', '#355f98'],
  },
  {
    key: 'ice-lilac',
    label: 'Светлая · Ice Lilac',
    description: 'Холодная офисная тема с мягким фиолетовым акцентом без неона и перегруза.',
    swatches: ['#f6f5fb', '#e9e7f6', '#5967b1', '#3f8791'],
  },
];

const AUTH_STORAGE_KEY = 'helix-auth-token';
const CATEGORY_TO_KNOWLEDGE_KEY = {
  network: 'network',
  hardware: 'hardware',
  access: 'access',
  applications: 'applications',
  security: 'security',
  'Сетевая инфраструктура': 'network',
  'Периферийное оборудование': 'hardware',
  'Рабочее место пользователя': 'hardware',
  'Управление доступом': 'access',
  'Корпоративные коммуникации': 'applications',
  'Инцидент ИБ': 'security',
  'Общие вопросы': 'applications',
};
const PRIORITY_TO_CLASS = {
  p1: 'p1',
  p2: 'p2',
  p3: 'p3',
  p4: 'p4',
  critical: 'p1',
  high: 'p2',
  medium: 'p3',
  low: 'p4',
  'критический': 'p1',
  'высокий': 'p2',
  'средний': 'p3',
  'низкий': 'p4',
};
const CATEGORY_LABELS = {
  network: 'Сеть',
  hardware: 'Оборудование',
  access: 'Доступ',
  applications: 'Бизнес-системы',
  security: 'Безопасность',
  'Сетевая инфраструктура': 'Сеть',
  'Периферийное оборудование': 'Оборудование',
  'Рабочее место пользователя': 'Рабочее место',
  'Управление доступом': 'Доступ',
  'Корпоративные коммуникации': 'Бизнес-системы',
  'Инцидент ИБ': 'Безопасность',
  'Общие вопросы': 'Общие вопросы',
};
const GROUP_LABELS = {
  'Network Операционный блок': 'Сетевая эксплуатация',
  'Field Support': 'Полевой саппорт',
  'Identity & Access': 'Управление доступом',
  'Business Applications': 'Бизнес-приложения',
  'Security Операционный блок': 'ИБ и мониторинг',
  'ИБ и мониторинг': 'ИБ и мониторинг',
  'Бизнес-приложения': 'Бизнес-приложения',
};
const DECISION_LABELS = {
  pending: 'Ожидает оператора',
  accepted: 'Принято',
  edited: 'Исправлено оператором',
  rejected: 'Отклонено оператором',
};
const RISK_LEVEL_META = {
  critical: { score: 9, pct: 94, label: 'Критический риск SLA', tone: 'danger' },
  high: { score: 7, pct: 82, label: 'Высокий риск SLA', tone: 'danger' },
  medium: { score: 5, pct: 64, label: 'Нужен контроль', tone: 'warn' },
  low: { score: 2, pct: 36, label: 'В допуске', tone: 'success' },
};

const state = {
  mode: 'checking',
  queueView: localStorage.getItem('helix-queue-view') || 'board',
  tickets: [],
  stats: {},
  selectedTicketId: null,
  commandQuery: '',
  quickSearch: '',
  queueFilter: 'all',
  advancedFilters: {
    priority: '',
    category: '',
    department: '',
    dateFrom: '',
    dateTo: '',
    assignedGroup: '',
    slaRisk: '',
    extraction: '',
    needsReview: '',
  },
  convert: {
    open: false,
    loading: false,
    applying: false,
    error: '',
    ticketId: null,
    attachmentId: null,
    data: null,
    fields: null,
  },
  llmStatus: {
    configured: null,
    label: 'LLM: …',
    tone: 'soft',
  },
  paletteOpen: false,
  lastUpdatedAt: null,
  authToken: localStorage.getItem(AUTH_STORAGE_KEY) || '',
  user: null,
  auth: {
    required: false,
    loading: false,
    error: '',
  },
  theme: readStoredTheme(),
  draft: loadDraft(),
  draftFiles: [],
  preview: {
    loading: false,
    error: '',
    data: null,
    debounceId: 0,
    requestId: 0,
  },
  knowledge: {
    query: '',
    fetchedQuery: '',
    items: [],
    total: 0,
    ticketId: null,
    grounding_status: 'catalog',
    loading: false,
    debounceId: 0,
  },
  knowledgeAdmin: {
    loaded: false,
    loading: false,
    query: '',
    fetchedQuery: '',
    sources: [],
    categories: [],
    documents: [],
    total: 0,
    sourceSlug: '',
    categorySlug: '',
    visibility: '',
    useTicketContext: true,
    syncSourceId: '',
    uploadBusy: false,
    urlBusy: false,
    syncBusy: false,
    debounceId: 0,
  },
  knowledgeDialog: {
    question: 'Какие ключевые правила и ограничения есть в загруженных материалах по этой теме?',
    answer: '',
    answer_source: '',
    citations: [],
    items: [],
    total: 0,
    grounding_status: 'catalog',
    loading: false,
    submittedQuestion: '',
  },
  knowledgeStatus: {
    loaded: false,
    busy: false,
    enabled: true,
    grounding_mode: 'empty',
    chunk_count: 0,
    embedded_chunk_count: 0,
    embedding_coverage_pct: 0,
    runtime_embedding_available: null,
  },
  similar: {
    ticketId: null,
    items: [],
    loading: false,
  },
  policy: {
    loaded: false,
    saving: false,
    auto_accept_threshold: 0.86,
    low_data_min_description_chars: 30,
    mandatory_review_categories: ['Инцидент ИБ'],
    mandatory_review_priorities: ['Критический'],
  },
  policyHistory: {
    loaded: false,
    loading: false,
    items: [],
  },
  users: {
    loaded: false,
    loading: false,
    items: [],
    error: '',
    editingId: null,   // user id being edited, null = create mode
    formVisible: false,
    sortField: '',     // username | full_name | role | created_at
    sortOrder: 'asc',
    serviceOperators: [],
  },
  serviceOperators: {  // «Сервисная поддержка» (контуры сервисных служб) для формы создания тикета
    loaded: false,
    items: [],
    required: false,
  },
  simulation: {
    loaded: false,
    loading: false,
    available: false,
    error: '',
    data: null,
  },
  corpus: {
    loaded: false,
    loading: false,
    available: false,
    error: '',
    items: [],
    total: 0,
    summary: null,
    mediaOnly: true,
    perturbation: '',
    kind: '',
    q: '',
  },
  research: {
    loaded: false,
    loading: false,
    available: false,
    summary: null,
    metrics: {},
    cases: [],
    report_markdown: '',
  },
};

function storeAuthToken(token) {
  state.authToken = token || '';
  if (token) {
    localStorage.setItem(AUTH_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(AUTH_STORAGE_KEY);
  }
}

/** Append access_token so <img>/<audio> can load protected media without Authorization headers. */
function authMediaUrl(url) {
  if (!url) return '';
  const token = state.authToken || localStorage.getItem(AUTH_STORAGE_KEY) || '';
  if (!token) return url;
  const sep = String(url).includes('?') ? '&' : '?';
  return `${url}${sep}access_token=${encodeURIComponent(token)}`;
}

function isImageAttachment(att) {
  const mime = String(att?.mime_type || '').toLowerCase();
  const name = String(att?.original_name || '').toLowerCase();
  return mime.startsWith('image/') || /\.(png|jpe?g|webp|gif)$/i.test(name);
}

function isAudioAttachment(att) {
  const mime = String(att?.mime_type || '').toLowerCase();
  const name = String(att?.original_name || '').toLowerCase();
  return mime.startsWith('audio/') || /\.(wav|mp3|ogg|m4a|webm)$/i.test(name);
}

function userRoleLabel(role) {
  const mapping = {
    admin: 'администратор',
    operator: 'оператор',
    requester: 'заявитель',
  };
  return mapping[String(role || '').toLowerCase()] || (role || 'пользователь');
}

function setAuthError(message = '') {
  state.auth.error = message;
  const errorNode = document.getElementById('auth-error');
  if (!errorNode) return;
  if (!message) {
    errorNode.hidden = true;
    errorNode.textContent = '';
    return;
  }
  errorNode.hidden = false;
  errorNode.textContent = message;
}

function setAuthOverlayVisible(visible) {
  state.auth.required = visible;
  const backdrop = document.getElementById('auth-backdrop');
  if (!backdrop) return;
  backdrop.hidden = !visible;
  document.body.classList.toggle('modal-open', visible);
}

function setAuthLoading(loading) {
  state.auth.loading = loading;
  const submit = document.getElementById('auth-submit');
  if (!submit) return;
  submit.disabled = loading;
  submit.textContent = loading ? 'Проверяю...' : 'Войти';
}

function emptyDraft() {
  return {
    title: '',
    description: '',
    reporter: '',
    department: '',
    impacted_users: 1,
    asset_id: '',
    location: '',
    source_channel: 'portal',
  };
}

function loadDraft() {
  try {
    const raw = localStorage.getItem('helix-draft');
    if (!raw) {
      // Empty form by default (do not seed previous/demo English ticket text).
      return emptyDraft();
    }
    const parsed = JSON.parse(raw);
    // Ignore legacy demo seed drafts so create form never sticks on old VPN sample.
    if (
      parsed
      && String(parsed.title || '') === 'VPN access unavailable for accounting'
      && String(parsed.description || '').includes('Users from accounting cannot connect to VPN')
    ) {
      localStorage.removeItem('helix-draft');
      return emptyDraft();
    }
    return {
      ...emptyDraft(),
      ...parsed,
    };
  } catch (_) {
    return emptyDraft();
  }
}

const api = {
  async request(path, options = {}, { retry = true } = {}) {
    const headers = new Headers(options.headers || {});
    if (state.authToken) {
      headers.set('Authorization', `Bearer ${state.authToken}`);
    }

    const response = await fetch(path, { ...options, headers });
    if (response.status === 401 && retry) {
      const recovered = await this.ensureSession();
      if (recovered) return this.request(path, options, { retry: false });
      setAuthOverlayVisible(true);
      setAuthError('Сессия завершилась. Войдите повторно.');
      throw new Error('Сессия завершилась. Требуется повторный вход.');
    }
    return response;
  },
  async readJson(response, fallbackMessage) {
    let payload = null;
    try {
      payload = await response.json();
    } catch (_) {
      payload = null;
    }
    if (!response.ok) {
      const detail = payload && typeof payload === 'object' ? payload.detail : '';
      throw new Error(detail || fallbackMessage);
    }
    return payload;
  },
  async login(credentials) {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(credentials),
    });
    const payload = await this.readJson(response, 'Failed to log in');
    storeAuthToken(payload.token);
    state.user = payload.user;
    return payload;
  },
  async me() {
    const response = await this.request('/api/auth/me', { method: 'GET' }, { retry: false });
    const payload = await this.readJson(response, 'Failed to load current user');
    state.user = payload.user;
    return payload.user;
  },
  async ensureSession() {
    if (!state.authToken) {
      state.user = null;
      return false;
    }
    try {
      await this.me();
      return true;
    } catch (_) {
      state.user = null;
      storeAuthToken('');
      return false;
    }
  },
  async logout() {
    if (!state.authToken) return;
    try {
      await this.request('/api/auth/logout', { method: 'POST' }, { retry: false });
    } catch (_) {}
    state.user = null;
    storeAuthToken('');
  },
  async check() {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 1800);
    try {
      const response = await fetch('/health', { signal: controller.signal });
      clearTimeout(timeout);
      return response.ok;
    } catch (_) {
      clearTimeout(timeout);
      return false;
    }
  },
  async getTickets(filters = {}) {
    const params = new URLSearchParams();
    Object.entries(filters || {}).forEach(([key, value]) => {
      if (value === undefined || value === null || value === '') return;
      params.set(key, String(value));
    });
    const suffix = params.toString() ? `?${params.toString()}` : '';
    const response = await this.request(`/api/tickets${suffix}`);
    return this.readJson(response, 'Failed to fetch tickets');
  },
  async convertAttachment(ticketId, attachmentId) {
    const response = await this.request(`/api/tickets/${ticketId}/attachments/${attachmentId}/convert`, {
      method: 'POST',
    });
    return this.readJson(response, 'Failed to convert attachment');
  },
  async applyTicketFields(ticketId, payload) {
    const response = await this.request(`/api/tickets/${ticketId}/apply-fields`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to apply ticket fields');
  },
  async getReadyStatus() {
    const response = await fetch('/ready');
    if (!response.ok) throw new Error('Failed to load readiness');
    return response.json();
  },
  async getStats() {
    const response = await this.request('/api/stats');
    return this.readJson(response, 'Failed to fetch stats');
  },
  async getTicket(id) {
    const response = await this.request(`/api/tickets/${id}`);
    return this.readJson(response, 'Failed to fetch ticket');
  },
  async createTicket(payload) {
    const response = await this.request('/api/tickets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to create ticket');
  },
  async previewTicket(payload) {
    const response = await this.request('/api/tickets/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to build draft preview');
  },
  async runAI(id) {
    const response = await this.request(`/api/tickets/${id}/ai-suggest`, { method: 'POST' });
    return this.readJson(response, 'Failed to run AI triage');
  },
  async applyDecision(id, payload) {
    const response = await this.request(`/api/tickets/${id}/decision`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to save operator decision');
  },
  async addComment(id, payload) {
    const response = await this.request(`/api/tickets/${id}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to add comment');
  },
  async searchKnowledge(query = '', ticketId = null) {
    const params = new URLSearchParams();
    if (query?.trim()) params.set('q', query.trim());
    if (ticketId) params.set('ticketId', ticketId);
    const suffix = params.toString() ? `?${params}` : '';
    const response = await this.request(`/api/knowledge/search${suffix}`);
    return this.readJson(response, 'Failed to search knowledge base');
  },
  async getTicketKnowledge(id) {
    const response = await this.request(`/api/tickets/${id}/knowledge`);
    return this.readJson(response, 'Failed to load ticket knowledge');
  },
  async getKnowledgeStatus(probeRuntime = false) {
    const params = new URLSearchParams();
    if (probeRuntime) params.set('probeRuntime', 'true');
    const suffix = params.toString() ? `?${params}` : '';
    const response = await this.request(`/api/knowledge/status${suffix}`);
    return this.readJson(response, 'Failed to load knowledge status');
  },
  async reindexKnowledge(force = false) {
    const suffix = force ? '?force=true' : '';
    const response = await this.request(`/api/knowledge/reindex${suffix}`, { method: 'POST' });
    return this.readJson(response, 'Failed to reindex knowledge embeddings');
  },
  async getKnowledgeSources() {
    const response = await this.request('/api/admin/knowledge/sources');
    return this.readJson(response, 'Failed to load knowledge sources');
  },
  async getKnowledgeCategories() {
    const response = await this.request('/api/admin/knowledge/categories');
    return this.readJson(response, 'Failed to load knowledge categories');
  },
  async getKnowledgeDocuments(filters = {}) {
    const params = new URLSearchParams();
    if (filters.q?.trim()) params.set('q', filters.q.trim());
    if (filters.sourceSlug) params.set('sourceSlug', filters.sourceSlug);
    if (filters.categorySlug) params.set('categorySlug', filters.categorySlug);
    if (filters.visibility) params.set('visibility', filters.visibility);
    if (filters.limit) params.set('limit', String(filters.limit));
    const suffix = params.toString() ? `?${params}` : '';
    const response = await this.request(`/api/admin/knowledge/documents${suffix}`);
    return this.readJson(response, 'Failed to load knowledge documents');
  },
  async uploadKnowledgeDocument(payload) {
    const formData = new FormData();
    formData.append('file', payload.file);
    if (payload.title) formData.append('title', payload.title);
    if (payload.summary) formData.append('summary', payload.summary);
    if (payload.category_slug) formData.append('category_slug', payload.category_slug);
    if (payload.visibility) formData.append('visibility', payload.visibility);
    if (payload.source_slug) formData.append('source_slug', payload.source_slug);
    if (payload.tags?.length) formData.append('tags', payload.tags.join(', '));
    const response = await this.request('/api/admin/knowledge/ingest/upload', {
      method: 'POST',
      body: formData,
    });
    return this.readJson(response, 'Failed to upload knowledge document');
  },
  async ingestKnowledgeUrl(payload) {
    const response = await this.request('/api/admin/knowledge/ingest/url', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to ingest knowledge URL');
  },
  async syncKnowledgeSource(sourceId, payload) {
    const response = await this.request(`/api/admin/knowledge/sources/${sourceId}/sync`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to sync knowledge source');
  },
  async knowledgeDialog(payload) {
    const response = await this.request('/api/admin/knowledge/dialog', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to run grounded knowledge dialog');
  },
  async getSimilarTickets(id, limit = 3) {
    const response = await this.request(`/api/tickets/${id}/similar?limit=${limit}`);
    return this.readJson(response, 'Failed to load similar tickets');
  },
  async uploadAttachment(id, file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await this.request(`/api/tickets/${id}/attachments`, {
      method: 'POST',
      body: formData,
    });
    return this.readJson(response, 'Failed to upload attachment');
  },
  async getTriagePolicy() {
    const response = await this.request('/api/settings/triage-policy');
    return this.readJson(response, 'Failed to load triage policy');
  },
  async getTriagePolicyHistory(limit = 12) {
    const response = await this.request(`/api/settings/triage-policy/history?limit=${limit}`);
    return this.readJson(response, 'Failed to load triage policy history');
  },
  async updateTriagePolicy(payload) {
    const response = await this.request('/api/settings/triage-policy', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to save triage policy');
  },
  async rollbackTriagePolicy(revisionId) {
    const response = await this.request(`/api/settings/triage-policy/rollback/${revisionId}`, {
      method: 'POST',
    });
    return this.readJson(response, 'Failed to rollback triage policy');
  },
  async getResearchLatest() {
    const response = await this.request('/api/research/latest');
    return this.readJson(response, 'Failed to load research artifacts');
  },
  async runResearchSuite() {
    const response = await this.request('/api/research/run', { method: 'POST' });
    return this.readJson(response, 'Failed to run research suite');
  },
  async getSimulationLatest() {
    const response = await this.request('/api/simulation/latest');
    return this.readJson(response, 'Failed to load simulation artifacts');
  },
  async runSimulationSweep(payload = {}) {
    const response = await this.request('/api/simulation/sweep', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Failed to run simulation sweep');
  },
  async calibrateSimulation() {
    const response = await this.request('/api/simulation/calibrate', { method: 'POST' });
    return this.readJson(response, 'Failed to calibrate simulation');
  },
  exportTicketsUrl(format = 'csv') {
    return `/api/export/tickets?format=${format}`;
  },
  exportResearchUrl() {
    return '/api/export/research/latest';
  },
  exportDatasetUrl() {
    return '/api/research/dataset';
  },
  exportSimulationUrl() {
    return '/api/export/simulation/latest';
  },
  async getSyntheticLive(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v === undefined || v === null || v === '') return;
      qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    const response = await this.request(`/api/research/synthetic-live${suffix}`);
    return this.readJson(response, 'Failed to load synthetic live dataset');
  },
  async setStatus(id, status) {
    const response = await this.request(`/api/tickets/${id}/status`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    });
    return this.readJson(response, 'Failed to update status');
  },
  // ── User management (admin only) ──────────────────────────────────────────
  async listUsers() {
    const response = await this.request('/api/admin/users');
    return this.readJson(response, 'Не удалось загрузить список пользователей');
  },
  async listServiceOperators() {
    const response = await this.request('/api/service-operators');
    return this.readJson(response, 'Не удалось загрузить список сервисных служб');
  },
  async createUser(payload) {
    const response = await this.request('/api/admin/users', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Не удалось создать пользователя');
  },
  async updateUser(userId, payload) {
    const response = await this.request(`/api/admin/users/${userId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return this.readJson(response, 'Не удалось обновить пользователя');
  },
  async deleteUser(userId) {
    const response = await this.request(`/api/admin/users/${userId}`, { method: 'DELETE' });
    return this.readJson(response, 'Не удалось удалить пользователя');
  },
};

function icon(name, className = 'nav-icon') {
  return `<span class="${className}">${icons[name] || icons.spark}</span>`;
}

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function normalizeExternalUrl(value) {
  if (!value) return '#';
  const candidate = String(value).trim();
  if (!candidate) return '#';
  if (/^[a-zA-Z][a-zA-Z\d+\-.]*:/.test(candidate) || candidate.startsWith('//')) {
    return candidate;
  }
  return `https://${candidate}`;
}

function formatDate(iso, options = { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) {
  try {
    return new Date(iso).toLocaleString('ru-RU', options);
  } catch (_) {
    return iso || '—';
  }
}

function formatBytes(value) {
  const size = Number(value || 0);
  if (!Number.isFinite(size) || size <= 0) return '—';
  if (size < 1024) return `${size} Б`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} КБ`;
  return `${(size / (1024 * 1024)).toFixed(1)} МБ`;
}

function routeTitle(status) {
  const map = {
    new: 'Новый',
    triaged: 'Триаж выполнен',
    in_progress: 'В работе',
    resolved: 'Решён',
    closed: 'Закрыт',
  };
  return map[status] || status;
}

function categoryLabel(category) {
  return CATEGORY_LABELS[category] || category || 'Не определено';
}

function groupLabel(group) {
  return GROUP_LABELS[group] || group || 'Не назначено';
}

function sourceChannelLabel(channel) {
  const map = {
    portal: 'Портал',
    phone: 'Телефон',
    email: 'Электронная почта',
    chat: 'Чат',
    'walk-in': 'Личное обращение',
  };
  return map[channel] || channel || 'Портал';
}

function priorityLabel(priority) {
  return priority || 'Ожидает';
}

function priorityClass(priority) {
  const value = String(priority || 'p4').trim().toLowerCase();
  return PRIORITY_TO_CLASS[value] || 'p4';
}

function statusClass(status) {
  return `status-${status || 'new'}`;
}

function confidencePercent(value) {
  const numeric = Number(value || 0);
  if (Number.isNaN(numeric)) return 0;
  return Math.round(numeric <= 1 ? numeric * 100 : numeric);
}

function normalizeTicket(raw, index = 0) {
  const created = raw.created_at || new Date(Date.now() - index * 1000 * 60 * 90).toISOString();
  const predicted = localIntelligence(raw);
  const latestSuggestion = raw.latest_suggestion
    || (Array.isArray(raw.suggestions) ? raw.suggestions[0] : null)
    || null;
  return {
    ...raw,
    id: Number(raw.id),
    impacted_users: Number(raw.impacted_users || 1),
    status: raw.status || 'new',
    created_at: created,
    updated_at: raw.updated_at || created,
    needs_human_review: Boolean(raw.needs_human_review),
    category: raw.category || latestSuggestion?.category || null,
    priority: raw.priority || latestSuggestion?.priority || null,
    assigned_group: raw.assigned_group || latestSuggestion?.assigned_group || null,
    ai_confidence: raw.ai_confidence ?? latestSuggestion?.confidence ?? null,
    ai_explanation: raw.ai_explanation || latestSuggestion?.explanation || '',
    next_step: raw.next_step || latestSuggestion?.next_step || '',
    latest_suggestion: latestSuggestion
      ? {
          ...latestSuggestion,
          needs_human_review: Boolean(latestSuggestion.needs_human_review),
          citations: Array.isArray(latestSuggestion.citations) ? latestSuggestion.citations : [],
        }
      : null,
    details_loaded: Boolean(raw.latest_suggestion)
      || Array.isArray(raw.suggestions)
      || Array.isArray(raw.events)
      || Array.isArray(raw.comments),
    suggestions: Array.isArray(raw.suggestions)
      ? raw.suggestions.map((item) => ({
          ...item,
          needs_human_review: Boolean(item.needs_human_review),
          citations: Array.isArray(item.citations) ? item.citations : [],
        }))
      : [],
    events: Array.isArray(raw.events) ? raw.events : [],
    comments: Array.isArray(raw.comments) ? raw.comments : Array.isArray(raw.комментариев) ? raw.комментариев : [],
    attachments: Array.isArray(raw.attachments) ? raw.attachments : [],
    similar_tickets: Array.isArray(raw.similar_tickets) ? raw.similar_tickets : [],
    predicted,
  };
}

function localIntelligence(ticket) {
  const haystack = `${ticket.title || ''} ${ticket.description || ''}`.toLowerCase();
  const impacted = Number(ticket.impacted_users || 1);
  let category = 'applications';
  let priority = 'P3';
  let assigned_group = 'Бизнес-приложения';
  let confidence = 0.79;
  let reasons = [];

  const has = (...terms) => terms.some((term) => haystack.includes(term));

  if (has('vpn', 'network', 'wi-fi', 'wifi', 'internet', 'switch', 'router', 'сеть', 'интернет')) {
    category = 'network';
    assigned_group = 'Сетевая эксплуатация';
    confidence = 0.91;
    reasons.push('обнаружены признаки сетевой проблемы');
  }
  if (has('printer', 'label', 'laptop', 'bios', 'monitor', 'workstation', 'bsod', 'принтер', 'ноутбук', 'синий экран')) {
    category = 'hardware';
    assigned_group = 'Полевой саппорт';
    confidence = Math.max(confidence, 0.87);
    reasons.push('найдены признаки аппаратной неисправности');
  }
  if (has('password', 'login', 'access', 'rights', 'permission', 'portal', 'mfa', 'пароль', 'доступ', 'учетная запись')) {
    category = 'access';
    assigned_group = 'Управление доступом';
    confidence = Math.max(confidence, 0.85);
    reasons.push('обнаружены признаки проблемы с доступом');
  }
  if (has('1c', '1с', 'crm', 'erp', 'email', 'outlook', 'sap', 'finance system', 'почта', 'портал')) {
    category = 'applications';
    assigned_group = 'Бизнес-приложения';
    confidence = Math.max(confidence, 0.88);
    reasons.push('обнаружены сигналы прикладной бизнес-системы');
  }
  if (has('phishing', 'malware', 'suspicious', 'security', 'virus', 'фишинг', 'подозрительное письмо', 'вирус')) {
    category = 'security';
    assigned_group = 'ИБ и мониторинг';
    confidence = Math.max(confidence, 0.93);
    reasons.push('распознан чувствительный инцидент ИБ');
  }

  if (impacted >= 15 || has('urgent', 'blocked', 'outage', 'month-end', 'critical', 'stopped')) {
    priority = 'P1';
    reasons.push('подтверждён критический масштаб или срочность');
  } else if (impacted >= 8 || has('slow', 'degraded', 'before onboarding', 'today')) {
    priority = 'P2';
    reasons.push('подтверждён высокий масштаб или ограничение по времени');
  } else if (impacted >= 3) {
    priority = 'P3';
  } else {
    priority = 'P4';
  }

  if ((ticket.description || '').trim().length < 30) {
    confidence -= 0.18;
    reasons.push('описание слишком короткое для безопасной автоматизации');
  }

  const needs_human_review = confidence < 0.82 || priority === 'P1' || category === 'security';
  const explanation = reasons.length
    ? `AI-сигналы: ${reasons.join(', ')}.`
    : 'AI нашёл слабые семантические сигналы, рекомендуется ручная проверка.';

  return {
    category,
    priority,
    assigned_group,
    confidence: Math.max(0.45, Math.min(0.97, confidence)),
    explanation,
    needs_human_review,
  };
}

function aiState(ticket) {
  const suggestion = ticket.latest_suggestion;
  const committed = Boolean(ticket.category || suggestion);
  return committed
    ? {
        category: ticket.category || suggestion?.category || ticket.predicted.category,
        priority: ticket.priority || suggestion?.priority || ticket.predicted.priority,
        assigned_group: ticket.assigned_group || suggestion?.assigned_group || ticket.predicted.assigned_group,
        confidence: Number(ticket.ai_confidence ?? suggestion?.confidence ?? ticket.predicted.confidence),
        explanation: ticket.ai_explanation || suggestion?.explanation || ticket.predicted.explanation,
        needs_human_review: Boolean(ticket.needs_human_review || suggestion?.needs_human_review),
        next_step: ticket.next_step || suggestion?.next_step || 'Проверить тикет и назначить исполнение.',
        source: ticket.ai_source || suggestion?.source || 'hybrid',
        version: ticket.ai_version || suggestion?.version || 'draft',
        grounding_status: suggestion?.grounding_status || 'no_context',
        retrieval_query: suggestion?.retrieval_query || '',
        citations: Array.isArray(suggestion?.citations) ? suggestion.citations : [],
        committed: true,
      }
    : {
        ...ticket.predicted,
        next_step: 'Собрать больше контекста перед триажем.',
        source: 'preview',
        version: 'draft',
        grounding_status: 'no_context',
        retrieval_query: '',
        citations: [],
        committed: false,
      };
}

function getRisk(ticket) {
  if (ticket.sla_risk_level && RISK_LEVEL_META[ticket.sla_risk_level]) {
    const meta = RISK_LEVEL_META[ticket.sla_risk_level];
    return {
      score: meta.score,
      level: ticket.sla_risk_level,
      pct: meta.pct,
      label: meta.label,
      tone: meta.tone,
      reason: ticket.sla_risk_reason || 'Риск рассчитан backend-скорером SLA.',
    };
  }

  const ai = aiState(ticket);
  const ageHours = Math.max(1, (Date.now() - new Date(ticket.created_at).getTime()) / 36e5);
  let score = 0;
  const aiPriorityClass = priorityClass(ai.priority);
  if (aiPriorityClass === 'p1') score += 4;
  if (aiPriorityClass === 'p2') score += 2;
  if (ticket.needs_human_review || ai.needs_human_review) score += 2;
  if (Number(ticket.impacted_users) >= 10) score += 2;
  if (ticket.status === 'new' && ageHours > 4) score += 2;
  if (ticket.status === 'in_progress' && ageHours > 10) score += 1;
  const level = score >= 6 ? 'high' : score >= 4 ? 'medium' : 'low';
  return {
    score,
    level,
    pct: Math.min(96, 28 + score * 10),
    label: level === 'high' ? 'Высокий риск SLA' : level === 'medium' ? 'Нужен контроль' : 'В допуске',
    tone: level === 'high' ? 'danger' : level === 'medium' ? 'warn' : 'success',
    reason: 'Резервная оценка риска рассчитана на фронтенде.',
  };
}

function deriveStats(tickets) {
  const total = tickets.length;
  const counts = tickets.reduce(
    (acc, ticket) => {
      acc[ticket.status] = (acc[ticket.status] || 0) + 1;
      if (aiState(ticket).committed) acc.aiSuggested += 1;
      if (ticket.needs_human_review || aiState(ticket).needs_human_review) acc.needsReview += 1;
      if (['high', 'critical'].includes(getRisk(ticket).level) && !['resolved', 'closed'].includes(ticket.status)) acc.atRisk += 1;
      if (['triaged', 'in_progress', 'resolved', 'closed'].includes(ticket.status) && aiState(ticket).committed) acc.aiAccepted += 1;
      acc.totalImpact += Number(ticket.impacted_users || 1);
      return acc;
    },
    { new: 0, triaged: 0, in_progress: 0, resolved: 0, closed: 0, aiSuggested: 0, needsReview: 0, atRisk: 0, aiAccepted: 0, totalImpact: 0 }
  );

  return {
    total,
    new: counts.new,
    triaged: counts.triaged,
    in_progress: counts.in_progress,
    resolved: counts.resolved,
    closed: counts.closed,
    needs_human_review: counts.needsReview,
    at_risk: counts.atRisk,
    ai_coverage: total ? Math.round((counts.aiSuggested / total) * 100) : 0,
    ai_acceptance: counts.aiSuggested ? Math.round((counts.aiAccepted / counts.aiSuggested) * 100) : 0,
    avg_impact: total ? Math.round(counts.totalImpact / total) : 0,
  };
}

function getDepartmentMatrix(tickets) {
  const map = new Map();
  tickets.forEach((ticket) => {
    const key = ticket.department || 'Без подразделения';
    const risk = getRisk(ticket);
    const current = map.get(key) || { department: key, count: 0, high: 0, p1: 0, new: 0 };
    current.count += 1;
    if (['high', 'critical'].includes(risk.level)) current.high += 1;
    if (priorityClass(aiState(ticket).priority) === 'p1') current.p1 += 1;
    if (ticket.status === 'new') current.new += 1;
    map.set(key, current);
  });
  return [...map.values()].sort((a, b) => b.count - a.count);
}

function getInsights(tickets) {
  return tickets
    .slice()
    .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
    .slice(0, 5)
    .map((ticket) => {
      const ai = aiState(ticket);
      return {
        id: ticket.id,
        title: ticket.title,
        department: ticket.department,
        priority: ai.priority,
        category: ai.category,
        group: ai.assigned_group,
        confidence: confidencePercent(ai.confidence),
        needsReview: ai.needs_human_review,
        committed: ai.committed,
      };
    });
}

function similarTickets(ticket, tickets) {
  const ai = aiState(ticket);
  const hay = `${ticket.title} ${ticket.description}`.toLowerCase();
  return tickets
    .filter((candidate) => candidate.id !== ticket.id)
    .map((candidate) => {
      let score = 0;
      const other = aiState(candidate);
      if (other.category === ai.category) score += 3;
      if (candidate.department === ticket.department) score += 2;
      if ((candidate.title || '').toLowerCase().split(' ').some((word) => hay.includes(word))) score += 1;
      return { candidate, score };
    })
    .filter((entry) => entry.score > 2)
    .sort((a, b) => b.score - a.score)
    .slice(0, 3)
    .map((entry) => entry.candidate);
}

function knowledgeFor(ticket) {
  const category = aiState(ticket).category;
  const key = CATEGORY_TO_KNOWLEDGE_KEY[category] || 'applications';
  return knowledgeCatalog[key] || knowledgeCatalog.applications;
}

function groundingMeta(status) {
  const map = {
    grounded: { label: 'RAG с подтверждённой опорой', tone: 'success' },
    grounded_ready: { label: 'Embeddings готовы', tone: 'success' },
    lexical_only: { label: 'Только FTS (резервный режим)', tone: 'warn' },
    partial_embeddings: { label: 'Частично проиндексировано', tone: 'warn' },
    catalog: { label: 'Каталог знаний', tone: 'soft' },
    no_context: { label: 'Без контекста', tone: 'danger' },
    disabled: { label: 'RAG отключён', tone: 'soft' },
    empty: { label: 'Корпус пуст', tone: 'soft' },
    internal: { label: 'INTERNAL', tone: 'success' },
    external_live: { label: 'EXTERNAL LIVE', tone: 'warn' },
    external_supplement: { label: 'EXTERNAL', tone: 'warn' },
  };
  return map[status] || { label: status || 'Неизвестно', tone: 'soft' };
}

function evidenceBadges(ticket, ai) {
  const badges = [];
  const grounding = String(ai.grounding_status || '');
  if (grounding === 'external_live' || grounding === 'external_supplement') {
    badges.push(statusPill(grounding === 'external_live' ? 'EXTERNAL LIVE' : 'EXTERNAL', 'warn'));
  } else if (['grounded', 'internal', 'grounded_ready', 'lexical_only'].includes(grounding)) {
    badges.push(statusPill('INTERNAL', 'success'));
  }
  const attachments = ticket.attachments || [];
  if (attachments.some((a) => a.extraction_status === 'ocr_text')) badges.push(statusPill('OCR', 'accent'));
  if (attachments.some((a) => a.extraction_status === 'voice_transcript')) badges.push(statusPill('VOICE', 'soft'));
  if (String(ai.source || '').startsWith('fallback') || state.llmStatus?.configured === false) {
    badges.push(statusPill('LLM OFFLINE', 'warn'));
  } else if (state.llmStatus?.configured) {
    badges.push(statusPill('LLM ONLINE', 'success'));
  }
  if (ai.needs_human_review) badges.push(statusPill('NEEDS REVIEW', 'warn'));
  return badges.join('');
}

function renderPerturbationHeatmap(metrics) {
  const breakdown = (metrics && metrics.perturbation_breakdown) || {};
  const modeKey = breakdown.hybrid_grounded
    ? 'hybrid_grounded'
    : Object.keys(breakdown).find((k) => k !== 'perturbation_breakdown') || null;
  const table = modeKey ? breakdown[modeKey] : null;
  if (!table || typeof table !== 'object') {
    return `<div class="small-copy">Heatmap появится после research run (perturbation_breakdown).</div>`;
  }
  const rows = Object.entries(table);
  if (!rows.length) return `<div class="small-copy">Нет строк perturbation.</div>`;
  return `
    <div class="heatmap-wrap">
      <div class="small-copy" style="margin-bottom:8px;">Режим: <strong>${escapeHtml(modeKey)}</strong> · category accuracy по типу возмущения</div>
      <div class="heatmap-grid">
        ${rows.map(([name, metric]) => {
          const acc = Number(metric.category_accuracy || metric.accuracy || 0);
          const pct = Math.round(acc * 100);
          const alpha = Math.max(0.15, Math.min(0.95, acc));
          return `
            <div class="heatmap-cell" style="background: rgba(120, 182, 175, ${alpha});" title="${escapeHtml(name)}: ${pct}%">
              <div class="heatmap-label">${escapeHtml(name)}</div>
              <div class="heatmap-value">${pct}%</div>
            </div>
          `;
        }).join('')}
      </div>
    </div>
  `;
}

function getRouteObject() {
  const raw = window.location.hash.replace(/^#\/?/, '') || 'dashboard';
  const parts = raw.split('/');
  if (parts[0] === 'ticket' && parts[1]) {
    return { name: 'ticket', id: Number(parts[1]) };
  }
  const allowed = new Set(navItems.map((item) => item.key));
  return { name: allowed.has(parts[0]) ? parts[0] : 'dashboard' };
}

function navigate(route) {
  window.location.hash = `#/${route}`;
}

function persistDraft() {
  localStorage.setItem('helix-draft', JSON.stringify(state.draft));
}

function decisionLabel(value) {
  return DECISION_LABELS[value] || value || 'Ожидает';
}

function recomputeStats() {
  state.stats = deriveStats(state.tickets);
  updateHeroConfidence();
}

/**
 * Live hero orb metric: mean AI confidence over tickets that already have triage AI.
 * Falls back to 0 when queue is empty / no AI yet (never hardcode 91%).
 */
function computeTriageAccuracyPercent(tickets = state.tickets) {
  const confidences = (tickets || [])
    .map((ticket) => {
      const ai = aiState(ticket);
      const raw = ticket.ai_confidence ?? ai?.confidence ?? ticket.latest_suggestion?.confidence;
      if (raw === null || raw === undefined || raw === '') return null;
      const n = Number(raw);
      if (Number.isNaN(n)) return null;
      return n <= 1 ? n * 100 : n;
    })
    .filter((n) => n !== null && n >= 0);

  if (!confidences.length) return null;
  const avg = confidences.reduce((a, b) => a + b, 0) / confidences.length;
  return Math.round(Math.max(0, Math.min(100, avg)));
}

function updateHeroConfidence(tickets = state.tickets) {
  const valueEl = document.getElementById('hero-confidence');
  const labelEl = document.querySelector('.orb-label');
  const ringEl = document.querySelector('.orb-ring');
  if (!valueEl) return;

  const pct = computeTriageAccuracyPercent(tickets);
  const stats = deriveStats(tickets || []);
  // Secondary signal: share of AI-covered tickets that moved past "new"
  const acceptance = Number(stats.ai_acceptance || 0);

  if (pct === null) {
    valueEl.textContent = '—';
    if (labelEl) labelEl.textContent = 'нет AI-оценок';
    if (ringEl) {
      ringEl.style.background =
        'conic-gradient(from 10deg, rgba(255,255,255,0.12) 0 100%)';
    }
    valueEl.title = 'Средняя уверенность AI появится после triage-рекомендаций по заявкам.';
    return;
  }

  valueEl.textContent = `${pct}%`;
  if (labelEl) {
    // Operational label: live mean confidence (was wrongly hard-coded "target 91%")
    labelEl.textContent = 'средняя уверенность AI';
  }
  if (ringEl) {
    const fill = Math.max(0, Math.min(100, pct));
    ringEl.style.background = `conic-gradient(from 10deg, var(--accent) 0 ${fill}%, rgba(255,255,255,0.10) ${fill}% 100%)`;
  }
  valueEl.title =
    `Средняя уверенность AI по ${stats.ai_coverage || 0}% заявок с triage` +
    (acceptance ? ` · принятие AI ${acceptance}%` : '') +
    ` · обновляется при новых обращениях`;
}

function applyTheme(themeKey = state.theme) {
  const exists = themeOptions.some((theme) => theme.key === themeKey);
  state.theme = exists ? themeKey : THEME_DEFAULT;
  writeStoredTheme(state.theme);
  document.documentElement.setAttribute('data-theme', state.theme);
  document.documentElement.style.colorScheme = DARK_THEMES.has(state.theme) ? 'dark' : 'light';
  syncThemeControls(state.theme);
  // Notify same-tab listeners (settings grid, future shells) for session-wide sync.
  try {
    window.dispatchEvent(new CustomEvent('helix:theme', { detail: { theme: state.theme } }));
  } catch (_) {
    /* ignore */
  }
}

function applyKnowledgeStatusPayload(payload = {}, { markLoaded = true } = {}) {
  if (!payload || typeof payload !== 'object') return;
  state.knowledgeStatus = {
    ...state.knowledgeStatus,
    ...payload,
    loaded: markLoaded ? true : Boolean(state.knowledgeStatus.loaded || payload.loaded),
    busy: false,
  };
}

async function refreshLlmStatus() {
  const pill = document.getElementById('llm-pill');
  if (!pill) return;
  try {
    const ready = await api.getReadyStatus();
    const llm = ready.llm || {};
    const configured = Boolean(llm.configured ?? llm.api_key_present ?? llm.ready);
    state.llmStatus = {
      configured,
      label: configured ? 'LLM: online' : 'LLM: offline · playbook',
      tone: configured ? 'success' : 'warn',
    };
    // /ready is public and already exposes corpus stats — keep Settings/Dashboard honest
    // even before operator opens the Knowledge screen or finishes auth.
    if (ready.knowledge) {
      applyKnowledgeStatusPayload(ready.knowledge, { markLoaded: true });
    }
  } catch (_) {
    state.llmStatus = {
      configured: false,
      label: 'LLM: offline · playbook',
      tone: 'warn',
    };
  }
  pill.textContent = state.llmStatus.label;
  pill.className = `status-pill ${state.llmStatus.tone}`;
}

function setMode(isLive) {
  state.mode = isLive ? 'live' : 'mock';
  const userLabel = state.user ? `${state.user.full_name} · ${userRoleLabel(state.user.role)}` : 'не авторизован';
  document.getElementById('mode-label').textContent = isLive ? `Подключено к FastAPI · ${userLabel}` : 'Локальный автономный контур';
  document.getElementById('api-pill').textContent = isLive ? 'Рабочий API' : 'Локальные данные';
  document.getElementById('verifier-pill').textContent = isLive ? `Верификатор активен · ${userLabel}` : 'Верификатор · локальный режим';
  const userPill = document.getElementById('user-pill');
  if (userPill) {
    userPill.textContent = userLabel;
  }
  const logoutButton = document.getElementById('logout-button');
  if (logoutButton) {
    logoutButton.hidden = !(isLive && state.user);
  }
  updateHeroConfidence();
}

async function loadData() {
  if (state.mode === 'live') {
    const [tickets, stats, ready] = await Promise.all([
      api.getTickets(),
      api.getStats(),
      api.getReadyStatus().catch(() => null),
    ]);
    state.tickets = tickets.map(normalizeTicket);
    state.stats = { ...deriveStats(state.tickets), ...stats };
    if (ready?.knowledge) {
      applyKnowledgeStatusPayload(ready.knowledge, { markLoaded: true });
    }
    updateHeroConfidence(state.tickets);
  } else {
    state.tickets = buildMockTickets();
    recomputeStats();
  }
  state.lastUpdatedAt = new Date().toISOString();
  updateHeroConfidence(state.tickets);
  if (!state.selectedTicketId && state.tickets[0]) {
    state.selectedTicketId = state.tickets[0].id;
  }
  if (!state.tickets.some((ticket) => ticket.id === state.selectedTicketId)) {
    state.selectedTicketId = state.tickets[0]?.id || null;
  }
  state.knowledge = {
    ...state.knowledge,
    items: [],
    total: 0,
    ticketId: null,
    fetchedQuery: '',
    grounding_status: 'catalog',
    loading: false,
  };
  state.knowledgeAdmin = {
    ...state.knowledgeAdmin,
    loaded: false,
    loading: false,
    sources: [],
    categories: [],
    documents: [],
    total: 0,
    fetchedQuery: '',
  };
  state.knowledgeDialog = {
    ...state.knowledgeDialog,
    answer: '',
    answer_source: '',
    citations: [],
    items: [],
    total: 0,
    grounding_status: 'catalog',
    loading: false,
    submittedQuestion: '',
  };
  state.similar = {
    ticketId: null,
    items: [],
    loading: false,
  };
}

async function ensureRouteTicketLoaded() {
  const route = getRouteObject();
  updateSelectedFromRoute(route);
  if (route.name !== 'ticket' || state.mode !== 'live' || !route.id) return;

  const current = state.tickets.find((ticket) => ticket.id === Number(route.id));
  if (current?.details_loaded) return;

  const detailed = normalizeTicket(await api.getTicket(route.id));
  replaceTicket(detailed);
}

async function ensureKnowledgeLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || !['knowledge', 'ticket'].includes(route.name)) return;

  const selected = getSelectedTicket();
  const ticketId = route.name === 'ticket'
    ? selected?.id || null
    : (state.knowledgeAdmin.useTicketContext ? selected?.id || null : null);
  if (route.name === 'ticket' && !ticketId) return;

  const query = route.name === 'knowledge' ? state.knowledge.query.trim() : '';
  if (
    !force
    && state.knowledge.ticketId === ticketId
    && state.knowledge.fetchedQuery === query
    && state.knowledge.items.length
  ) {
    return;
  }

  state.knowledge.loading = true;
  const payload = route.name === 'knowledge'
    ? await api.searchKnowledge(query, ticketId)
    : await api.getTicketKnowledge(ticketId);
  state.knowledge = {
    ...state.knowledge,
    loading: false,
    items: payload.items || [],
    total: Number(payload.total || 0),
    ticketId,
    fetchedQuery: payload.query || query,
    grounding_status: payload.grounding_status || 'catalog',
  };
}

async function ensureKnowledgeAdminLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || route.name !== 'knowledge') return;

  const query = state.knowledgeAdmin.query.trim();
  const sourceSlug = state.knowledgeAdmin.sourceSlug || '';
  const categorySlug = state.knowledgeAdmin.categorySlug || '';
  const visibility = state.knowledgeAdmin.visibility || '';

  if (
    !force
    && state.knowledgeAdmin.loaded
    && state.knowledgeAdmin.fetchedQuery === query
    && state.knowledgeAdmin.documents.length
  ) {
    return;
  }

  state.knowledgeAdmin = {
    ...state.knowledgeAdmin,
    loading: true,
  };

  const requests = [
    api.getKnowledgeDocuments({
      q: query,
      sourceSlug,
      categorySlug,
      visibility,
      limit: 24,
    }),
  ];
  if (!state.knowledgeAdmin.loaded || force) {
    requests.unshift(api.getKnowledgeSources(), api.getKnowledgeCategories());
  }

  const payloads = await Promise.all(requests);
  const hasLookupPayloads = payloads.length === 3;
  const sourcesPayload = hasLookupPayloads ? payloads[0] : null;
  const categoriesPayload = hasLookupPayloads ? payloads[1] : null;
  const documentsPayload = hasLookupPayloads ? payloads[2] : payloads[0];

  const nextSources = sourcesPayload?.items || state.knowledgeAdmin.sources;
  const nextSyncSourceId = state.knowledgeAdmin.syncSourceId
    || String(
      nextSources.find((item) => item.source_kind === 'rf_law_registry')?.id
      || nextSources[0]?.id
      || ''
    );

  state.knowledgeAdmin = {
    ...state.knowledgeAdmin,
    loading: false,
    loaded: true,
    fetchedQuery: query,
    sources: nextSources,
    categories: categoriesPayload?.items || state.knowledgeAdmin.categories,
    documents: documentsPayload.items || [],
    total: Number(documentsPayload.total || 0),
    syncSourceId: nextSyncSourceId,
  };
}

async function ensureKnowledgeStatusLoaded(force = false) {
  if (state.mode !== 'live') return;
  const route = getRouteObject();
  // Knowledge + Settings (and any audit panel) need real corpus stats.
  const needsStatus = ['knowledge', 'settings', 'dashboard', 'lab'].includes(route.name);
  if (!needsStatus) return;
  if (!force && state.knowledgeStatus.loaded && Number(state.knowledgeStatus.chunk_count || 0) > 0) return;

  state.knowledgeStatus = { ...state.knowledgeStatus, busy: true };
  try {
    // Prefer authenticated status when session exists; fall back to public /ready.
    if (state.authToken || state.user) {
      const payload = await api.getKnowledgeStatus(true);
      applyKnowledgeStatusPayload(payload, { markLoaded: true });
    } else {
      const ready = await api.getReadyStatus();
      applyKnowledgeStatusPayload(ready.knowledge || {}, { markLoaded: true });
    }
  } catch (_) {
    try {
      const ready = await api.getReadyStatus();
      applyKnowledgeStatusPayload(ready.knowledge || {}, { markLoaded: true });
    } catch (err) {
      state.knowledgeStatus = { ...state.knowledgeStatus, busy: false, error: err?.message || 'status failed' };
    }
  }
}

async function ensurePolicyLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || route.name !== 'settings') return;
  if (!force && state.policy.loaded) return;
  const payload = await api.getTriagePolicy();
  state.policy = {
    ...state.policy,
    ...payload,
    loaded: true,
    saving: false,
  };
}

async function ensurePolicyHistoryLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || route.name !== 'settings') return;
  if (!force && state.policyHistory.loaded) return;
  state.policyHistory = { ...state.policyHistory, loading: true };
  const payload = await api.getTriagePolicyHistory(12);
  state.policyHistory = {
    loaded: true,
    loading: false,
    items: payload.items || [],
  };
}

async function ensureResearchLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || !['lab', 'analytics'].includes(route.name)) return;
  if (!force && state.research.loaded) return;
  state.research = { ...state.research, loading: true };
  try {
    const payload = await api.getResearchLatest();
    state.research = {
      loading: false,
      loaded: true,
      available: Boolean(payload.available),
      summary: payload.summary || null,
      metrics: payload.metrics || {},
      cases: payload.cases || [],
      report_markdown: payload.report_markdown || '',
    };
  } catch (error) {
    state.research = {
      ...state.research,
      loading: false,
      loaded: true,
      available: false,
      summary: null,
      metrics: {},
      cases: [],
      report_markdown: '',
    };
  }
  await ensureSimulationLoaded(force);
}

async function ensureUsersLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || route.name !== 'settings') return;
  if (state.user?.role !== 'admin') return;
  if (!force && state.users.loaded) return;
  state.users = { ...state.users, loading: true, error: '' };
  try {
    const payload = await api.listUsers();
    state.users = {
      ...state.users,
      loaded: true,
      loading: false,
      items: payload.items || [],
      serviceOperators: payload.service_operators || [],
    };
  } catch (error) {
    state.users = { ...state.users, loading: false, error: error.message || 'Ошибка загрузки пользователей' };
  }
}

async function ensureServiceOperatorsLoaded(force = false) {
  if (state.mode !== 'live' || !state.user) return;
  if (getRouteObject().name !== 'create') return;
  if (!force && state.serviceOperators.loaded) return;
  try {
    const payload = await api.listServiceOperators();
    state.serviceOperators = { loaded: true, items: payload.items || [], required: Boolean(payload.required) };
  } catch (error) {
    console.error(error);
    state.serviceOperators = { loaded: true, items: [], required: false };
  }
}

function isServiceContourOperator(user = state.user) {
  return Boolean(user && user.role === 'operator' && !user.is_total_operator);
}

function renderServiceOperatorSelect() {
  const items = state.serviceOperators.items || [];
  if (state.mode !== 'live') return '';
  if (isServiceContourOperator()) {
    const own = items[0];
    return `
            <div class="field">
              <label for="draft-service-operator">Сервисная поддержка</label>
              <div class="select-shell">
                <select id="draft-service-operator" disabled>
                  <option selected>${escapeHtml(own?.full_name || state.user.full_name)}</option>
                </select>
              </div>
              <div class="form-hint">Тикет регистрируется в вашем контуре сервисной службы.</div>
            </div>`;
  }
  const current = String(state.draft.service_operator_id || '');
  return `
            <div class="field">
              <label for="draft-service-operator">Сервисная поддержка</label>
              <div class="select-shell">
                <select id="draft-service-operator" data-draft-field="service_operator_id">
                  <option value="" ${current ? '' : 'selected'}>Общая очередь (Total operator / admin)</option>
                  ${items.map((op) => `<option value="${op.id}" ${String(op.id) === current ? 'selected' : ''}>${escapeHtml(op.full_name)}</option>`).join('')}
                </select>
              </div>
              <div class="form-hint">Тикет увидит только оператор выбранной службы, а также Total operator и admin.</div>
            </div>`;
}

async function ensureSimilarLoaded(force = false) {
  const route = getRouteObject();
  if (state.mode !== 'live' || route.name !== 'ticket' || !route.id) return;
  if (!force && state.similar.ticketId === Number(route.id) && state.similar.items.length) return;

  state.similar = {
    ...state.similar,
    ticketId: Number(route.id),
    loading: true,
  };
  const payload = await api.getSimilarTickets(route.id);
  state.similar = {
    ticketId: Number(route.id),
    items: Array.isArray(payload.items) ? payload.items.map((item) => normalizeTicket(item)) : [],
    loading: false,
  };
}

async function openTicket(ticketId) {
  state.selectedTicketId = Number(ticketId);
  if (state.mode === 'live') {
    try {
      const detailed = normalizeTicket(await api.getTicket(ticketId));
      replaceTicket(detailed);
    } catch (error) {
      console.error(error);
      toast('Предупреждение предпросмотра', 'Не удалось заранее подгрузить полную карточку тикета, открываю кэшированную версию.');
    }
  }
  const targetHash = `#/ticket/${ticketId}`;
  if (window.location.hash === targetHash) {
    await handleRouteChange();
  } else {
    navigate(`ticket/${ticketId}`);
  }
}

function buildMockTickets() {
  return sampleSeedDataset.map((sample, index) => {
    const createdAt = new Date(Date.now() - (index + 1) * 1000 * 60 * 100).toISOString();
    const prediction = localIntelligence(sample);
    const committed = index !== 0 && index !== 4;
    return normalizeTicket({
      id: index + 1,
      created_at: createdAt,
      ...sample,
      category: committed ? prediction.category : null,
      priority: committed ? prediction.priority : null,
      assigned_group: committed ? prediction.assigned_group : null,
      ai_confidence: committed ? prediction.confidence : null,
      ai_explanation: committed ? prediction.explanation : null,
      needs_human_review: committed ? prediction.needs_human_review : true,
    }, index);
  });
}

function updateSelectedFromRoute(route) {
  if (route.name === 'ticket') {
    state.selectedTicketId = Number(route.id);
  }
}

function getSelectedTicket() {
  const route = getRouteObject();
  updateSelectedFromRoute(route);
  const selected = state.tickets.find((ticket) => ticket.id === state.selectedTicketId) || state.tickets[0] || null;
  if (selected) state.selectedTicketId = selected.id;
  return selected;
}

function renderNav() {
  document.querySelectorAll('.nav-link').forEach((button, index) => {
    const item = navItems[index];
    button.dataset.route = item.key;
    button.dataset.externalUrl = item.externalUrl || '';
    button.innerHTML = `
      ${icon(item.icon)}
      <span class="nav-copy">
        <span class="nav-title">${item.title}</span>
        <span class="nav-subtitle">${item.subtitle}</span>
      </span>
    `;
  });
}

function setActiveNav(routeName) {
  document.querySelectorAll('.nav-link').forEach((button) => {
    button.classList.toggle('active', button.dataset.route && button.dataset.route === routeName);
  });
}

function metricCard({ label, value, caption, trend, trendTone, iconName }) {
  return `
    <article class="metric-card">
      <div class="metric-top">
        <div>
          <div class="metric-label">${label}</div>
          <div class="metric-value">${value}</div>
        </div>
        <div class="metric-icon-badge">${icons[iconName] || icons.spark}</div>
      </div>
      <div class="metric-trend ${trendTone}">${trend}</div>
      <div class="metric-note">${caption}</div>
    </article>
  `;
}

function statusPill(text, extra = '') {
  return `<span class="status-pill ${extra}">${text}</span>`;
}

function softChip(text) {
  return `<span class="soft-chip">${escapeHtml(text)}</span>`;
}

function knowledgeVisibilityLabel(value) {
  return value === 'public' ? 'Публичный' : 'Внутренний';
}

function knowledgeSourceKindLabel(value) {
  const map = {
    seed: 'seed',
    upload: 'upload',
    url: 'url',
    rf_law_registry: 'rf-law',
  };
  return map[value] || value || 'source';
}

function optionList(items, valueKey, labelKey, emptyLabel, currentValue = '') {
  return [
    `<option value="" ${currentValue === '' ? 'selected' : ''}>${escapeHtml(emptyLabel)}</option>`,
    ...items.map((item) => {
      const value = String(item[valueKey] || '');
      const selected = value === String(currentValue || '') ? 'selected' : '';
      return `<option value="${escapeHtml(value)}" ${selected}>${escapeHtml(item[labelKey] || item[valueKey] || '')}</option>`;
    }),
  ].join('');
}

function renderDashboard() {
  const stats = deriveStats(state.tickets);
  const insights = getInsights(state.tickets);
  const deptMatrix = getDepartmentMatrix(state.tickets).slice(0, 4);
  const needsReview = state.tickets.filter((ticket) => aiState(ticket).needs_human_review).slice(0, 3);
  const atRisk = state.tickets.filter((ticket) => ['high', 'critical'].includes(getRisk(ticket).level) && !['resolved', 'closed'].includes(ticket.status)).slice(0, 3);
  const resolved = state.tickets.filter((ticket) => ['resolved', 'closed'].includes(ticket.status)).slice(0, 3);

  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Оперативная сводка</div>
          <h2 class="section-title">Центр управления сервисным триажем</h2>
          <p class="section-subtitle">Главный экран совмещает операционный контроль, объяснимость AI и метрики для отчётности и исследования.</p>
        </div>
        <div class="section-actions">
          ${statusPill(`${stats.ai_coverage}% AI-покрытие`, 'accent')}
          ${statusPill(`${stats.needs_human_review} нуждаются в проверке`, stats.needs_human_review ? 'warn' : 'success')}
          <button class="secondary-button" data-action="refresh-data">${icon('refresh', 'status-icon')} Обновить данные</button>
        </div>
      </div>

      <div class="metric-row">
        ${metricCard({ label: 'Тикетов в потоке', value: stats.total, caption: 'Текущий активный рабочий набор.', trend: `${stats.new} ждут первого касания`, trendTone: stats.new ? 'warn' : 'good', iconName: 'list' })}
        ${metricCard({ label: 'Принятие AI', value: `${stats.ai_acceptance}%`, caption: 'Приняты или продвинуты после AI-триажа.', trend: `${stats.ai_coverage}% покрытие`, trendTone: 'good', iconName: 'spark' })}
        ${metricCard({ label: 'Под риском SLA', value: stats.at_risk, caption: 'Тикеты с высоким риском требуют внимания оператора.', trend: stats.at_risk ? 'Линия эскалации активна' : 'Срочных угроз не обнаружено', trendTone: stats.at_risk ? 'bad' : 'good', iconName: 'alert' })}
        ${metricCard({ label: 'Средний масштаб', value: stats.avg_impact, caption: 'Среднее число затронутых пользователей на тикет.', trend: 'Полезно для обоснования приоритетов', trendTone: 'info', iconName: 'database' })}
      </div>

      <div class="dashboard-grid">
        <div class="surface-panel">
          <div class="card-title-row">
            <div>
              <div class="card-title">Операционный пульс</div>
              <div class="card-subtitle">Нагрузка по подразделениям, эскалации и зоны, где triage-движок даёт наибольший эффект.</div>
            </div>
            ${statusPill('Рабочий контур', 'soft')}
          </div>
          <div class="signal-grid">
            ${deptMatrix.map((row) => `
              <div class="signal-card">
                <div class="caption-row">
                  <div>
                    <div class="item-title">${escapeHtml(row.department)}</div>
                    <div class="small-copy">${row.count} тикетов в текущем наборе</div>
                  </div>
                  ${statusPill(row.high ? `${row.high} высокий риск` : 'Стабильно', row.high ? 'danger' : 'success')}
                </div>
                <div class="signal-value">${row.p1}</div>
                <div class="small-copy">критических / P1 инцидентов</div>
                <div class="progress-track large" style="margin-top:12px;">
                  <div class="progress-fill ${row.high ? 'danger' : row.new ? 'warning' : 'success'}" style="width:${Math.min(100, row.count * 20 + row.high * 18)}%"></div>
                </div>
              </div>
            `).join('')}
          </div>
          <div class="note-box" style="margin-top:18px;">Этот блок показывает изменения в сервисе: где помогает AI и где остаётся обязательный контроль человека.</div>
        </div>

        <div class="data-card">
          <div class="card-title-row">
            <div>
              <div class="card-title">Лента AI-решений</div>
              <div class="card-subtitle">Последние рекомендации триажа с явной уверенностью и флагами ручной проверки.</div>
            </div>
            <button class="ghost-button small" data-route-jump="lab">Открыть AI-лабораторию</button>
          </div>
          <div class="feed-stack">
            ${insights.map((item) => `
              <div class="feed-item">
                <div class="feed-header">
                  <div>
                    <div class="item-title">#${item.id} · ${escapeHtml(item.title)}</div>
                    <div class="feed-meta">${escapeHtml(item.department)} · ${escapeHtml(groupLabel(item.group))}</div>
                  </div>
                  ${statusPill(item.priority, priorityClass(item.priority))}
                </div>
                <div class="feed-badges">
                  ${softChip(categoryLabel(item.category))}
                  ${statusPill(`${item.confidence}% уверенность`, item.confidence >= 85 ? 'success' : item.confidence >= 75 ? 'warn' : 'danger')}
                  ${item.needsReview ? statusPill('Нужна проверка человека', 'warn') : statusPill(item.committed ? 'Сохранено в тикете' : 'Черновой прогноз', 'accent')}
                </div>
                <button class="action-chip small" data-ticket-open="${item.id}">Открыть тикет ${icon('arrow', 'status-icon')}</button>
              </div>
            `).join('')}
          </div>
        </div>
      </div>

      <div class="surface-panel">
        <div class="card-title-row">
          <div>
            <div class="card-title">Фокус-панель</div>
            <div class="card-subtitle">Три дорожки для быстрого контроля приоритетов и состояния очереди.</div>
          </div>
          <div class="kpi-strip">
            <div class="kpi-pill"><span class="kpi-caption">Доля ручной проверки</span><span class="kpi-value">${stats.total ? Math.round((stats.needs_human_review / stats.total) * 100) : 0}%</span></div>
            <div class="kpi-pill"><span class="kpi-caption">Решено / закрыто</span><span class="kpi-value">${stats.resolved + stats.closed}</span></div>
            <div class="kpi-pill"><span class="kpi-caption">Последняя синхронизация</span><span class="kpi-value">${formatDate(state.lastUpdatedAt)}</span></div>
          </div>
        </div>
        <div class="focus-board">
          ${renderFocusColumn('Требуют проверки', needsReview, 'warn')}
          ${renderFocusColumn('Под риском', atRisk, 'danger')}
          ${renderFocusColumn('Недавно стабилизированы', resolved, 'success')}
        </div>
      </div>
    </section>
  `;
}

function renderFocusColumn(title, items, tone) {
  return `
    <div class="focus-column">
      <div class="column-title-row">
        <div class="column-title">${title}</div>
        <div class="focus-count">${items.length}</div>
      </div>
      <div class="focus-stack">
        ${items.length ? items.map((ticket) => {
          const ai = aiState(ticket);
          return `
            <div class="focus-item">
              <div class="focus-header">
                <div>
                  <div class="item-title">#${ticket.id} · ${escapeHtml(ticket.title)}</div>
                  <div class="item-meta">${escapeHtml(ticket.department)} · ${routeTitle(ticket.status)}</div>
                </div>
                ${statusPill(ai.priority, priorityClass(ai.priority))}
              </div>
              <div class="inline-badges">
                ${statusPill(categoryLabel(ai.category), 'soft')}
                ${statusPill(getRisk(ticket).label, tone)}
              </div>
              <button class="action-chip small" data-ticket-open="${ticket.id}">Открыть тикет</button>
            </div>
          `;
        }).join('') : `<div class="empty-state"><div class="empty-icon">${icons.check}</div><div><strong>Сейчас здесь пусто</strong><div class="small-copy">Полоса пуста, и это хороший знак.</div></div></div>`}
      </div>
    </div>
  `;
}

function filteredTickets() {
  const term = state.quickSearch.trim().toLowerCase();
  const f = state.advancedFilters || {};
  return state.tickets.filter((ticket) => {
    if (state.queueFilter !== 'all' && ticket.status !== state.queueFilter && !(state.queueFilter === 'review' && aiState(ticket).needs_human_review)) {
      return false;
    }
    if (f.priority && ticket.priority !== f.priority && aiState(ticket).priority !== f.priority) return false;
    if (f.category && ticket.category !== f.category && aiState(ticket).category !== f.category) return false;
    if (f.department && !(ticket.department || '').toLowerCase().includes(f.department.toLowerCase())) return false;
    if (f.assignedGroup && ticket.assigned_group !== f.assignedGroup && aiState(ticket).assigned_group !== f.assignedGroup) return false;
    if (f.slaRisk && (ticket.sla_risk_level || getRisk(ticket).level) !== f.slaRisk) return false;
    if (f.needsReview === 'true' && !aiState(ticket).needs_human_review) return false;
    if (f.needsReview === 'false' && aiState(ticket).needs_human_review) return false;
    if (f.dateFrom && String(ticket.created_at || '') < f.dateFrom) return false;
    if (f.dateTo && String(ticket.created_at || '').slice(0, 10) > f.dateTo) return false;
    if (f.extraction === 'ocr' && !(ticket.attachments || []).some((a) => a.extraction_status === 'ocr_text')) return false;
    if (f.extraction === 'voice' && !(ticket.attachments || []).some((a) => a.extraction_status === 'voice_transcript')) return false;
    if (f.extraction === 'any' && !(ticket.attachments || []).some((a) => ['ocr_text', 'voice_transcript'].includes(a.extraction_status))) return false;
    if (!term) return true;
    const text = `${ticket.title} ${ticket.description} ${ticket.department} ${ticket.reporter} ${ticket.category || ''} ${ticket.priority || ''}`.toLowerCase();
    return text.includes(term);
  });
}

function buildTicketQueryFilters() {
  const f = state.advancedFilters || {};
  const params = {};
  if (state.quickSearch.trim()) params.q = state.quickSearch.trim();
  if (state.queueFilter && state.queueFilter !== 'all' && state.queueFilter !== 'review') params.status = state.queueFilter;
  if (state.queueFilter === 'review') params.needsReview = true;
  if (f.priority) params.priority = f.priority;
  if (f.category) params.category = f.category;
  if (f.department) params.department = f.department;
  if (f.assignedGroup) params.assigned_group = f.assignedGroup;
  if (f.slaRisk) params.slaRisk = f.slaRisk;
  if (f.needsReview === 'true') params.needsReview = true;
  if (f.needsReview === 'false') params.needsReview = false;
  if (f.dateFrom) params.dateFrom = f.dateFrom;
  if (f.dateTo) params.dateTo = f.dateTo;
  if (f.extraction) params.extraction = f.extraction;
  return params;
}

function resetAdvancedFilters() {
  state.advancedFilters = {
    priority: '',
    category: '',
    department: '',
    dateFrom: '',
    dateTo: '',
    assignedGroup: '',
    slaRisk: '',
    extraction: '',
    needsReview: '',
  };
  state.quickSearch = '';
  state.queueFilter = 'all';
}

function extractionBadge(status) {
  if (status === 'ocr_text') return statusPill('OCR', 'accent');
  if (status === 'voice_transcript') return statusPill('VOICE', 'soft');
  if (status === 'text_extracted' || status === 'partial_text') return statusPill('TEXT', 'success');
  if (status === 'pending') return statusPill('OCR/STT по запросу', 'warn');
  if (status === 'metadata_only') return statusPill('без текста', 'soft');
  return statusPill(status || 'ожидает', 'soft');
}

function qualityBar(score) {
  const pct = Math.round(Math.max(0, Math.min(1, Number(score) || 0)) * 100);
  const tone = pct >= 75 ? 'success' : pct >= 50 ? 'warn' : 'danger';
  return `
    <div class="quality-bar-wrap">
      <div class="quality-bar-label">Качество распознавания: ${pct}%</div>
      <div class="quality-bar"><span class="${tone}" style="width:${pct}%"></span></div>
    </div>
  `;
}

function renderConvertModal() {
  if (!state.convert.open) return '';
  const fields = state.convert.fields || {};
  const data = state.convert.data || {};
  const warnings = data.warnings || [];
  return `
    <div class="modal-backdrop" data-action="close-convert">
      <div class="modal-panel glass" data-stop-propagation="true" role="dialog" aria-modal="true" aria-label="Преобразование вложения в шаблон заявки">
        <div class="card-title-row">
          <div>
            <div class="card-title">Преобразовать вложение → шаблон заявки</div>
            <div class="card-subtitle">OCR/голос → редактируемые поля → триаж. Проверьте качество и поправьте форму до применения.</div>
          </div>
          <button class="ghost-button small" data-action="close-convert">Закрыть</button>
        </div>
        ${state.convert.loading ? `<div class="small-copy" style="margin-top:12px;">Распознаю содержимое вложения…</div>` : ''}
        ${state.convert.error ? `<div class="status-pill danger" style="margin-top:12px;">${escapeHtml(state.convert.error)}</div>` : ''}
        ${data.raw_text ? `
          <div class="info-card" style="margin-top:14px;">
            <div class="card-title-row">
              <div class="card-title">Распознанный текст</div>
              ${statusPill(data.extraction_method || 'method', data.extraction_method === 'demo_fallback' ? 'warn' : 'success')}
            </div>
            ${qualityBar(data.quality_score)}
            <div class="article-meta" style="margin-top:10px; white-space:pre-wrap;">${escapeHtml(data.raw_text)}</div>
            ${warnings.length ? `<div class="list-stack" style="margin-top:10px;">${warnings.map((w) => statusPill(escapeHtml(w), 'warn')).join(' ')}</div>` : ''}
          </div>
        ` : ''}
        <form id="convert-fields-form" class="form-grid" style="margin-top:16px;">
          <label class="field-block full">
            <span>Заголовок</span>
            <input name="title" required minlength="3" value="${escapeHtml(fields.title || '')}" />
          </label>
          <label class="field-block full">
            <span>Описание</span>
            <textarea name="description" required minlength="10" rows="4">${escapeHtml(fields.description || '')}</textarea>
          </label>
          <label class="field-block">
            <span>Заявитель</span>
            <input name="reporter" required minlength="2" value="${escapeHtml(fields.reporter || '')}" />
          </label>
          <label class="field-block">
            <span>Подразделение</span>
            <input name="department" required minlength="2" value="${escapeHtml(fields.department || '')}" />
          </label>
          <label class="field-block">
            <span>Затронуто пользователей</span>
            <input name="impacted_users" type="number" min="1" max="10000" value="${escapeHtml(String(fields.impacted_users || 1))}" />
          </label>
          <label class="field-block">
            <span>Локация</span>
            <input name="location" value="${escapeHtml(fields.location || '')}" />
          </label>
          <div class="section-actions full" style="margin-top:8px;">
            <button type="submit" class="primary-button" ${state.convert.applying ? 'disabled' : ''}>
              ${state.convert.applying ? 'Применяю…' : 'Применить к заявке + AI'}
            </button>
            <button type="button" class="ghost-button" data-action="apply-convert-only" ${state.convert.applying ? 'disabled' : ''}>Только поля (без AI)</button>
          </div>
        </form>
      </div>
    </div>
  `;
}

function renderQueue() {
  const tickets = filteredTickets();
  const columns = ['new', 'triaged', 'in_progress', 'resolved'];
  const f = state.advancedFilters || {};
  const categories = [...new Set(state.tickets.map((t) => t.category || aiState(t).category).filter(Boolean))].sort();
  const groups = [...new Set(state.tickets.map((t) => t.assigned_group || aiState(t).assigned_group).filter(Boolean))].sort();
  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Рабочая зона оператора</div>
          <h2 class="section-title">Управление очередью и быстрый триаж</h2>
          <p class="section-subtitle">Рабочий экран для повседневной эксплуатации: таблица для аудита, доска для контроля потока и отдельная линия верификации.</p>
        </div>
        <div class="section-actions">
          <button class="secondary-button" data-action="run-ai-all">${icon('spark', 'status-icon')} Запустить AI по всем ожидающим</button>
          <button class="ghost-button" data-action="seed-demo">${icon('upload', 'status-icon')} Сгенерировать тестовый набор</button>
        </div>
      </div>

      <div class="surface-panel">
        <div class="queue-toolbar">
          <div class="queue-controls">
            <div class="segmented-control" id="queue-view-switch">
              ${['board', 'table', 'review'].map((view) => `<button data-queue-view="${view}" class="${state.queueView === view ? 'active' : ''}">${view === 'board' ? 'Доска' : view === 'table' ? 'Таблица' : 'Линия проверки'}</button>`).join('')}
            </div>
            <div class="segmented-control" id="queue-filter-switch">
              ${['all', 'new', 'triaged', 'in_progress', 'review'].map((filter) => `<button data-queue-filter="${filter}" class="${state.queueFilter === filter ? 'active' : ''}">${filter === 'all' ? 'Все' : filter === 'review' ? 'Требуют проверки' : routeTitle(filter)}</button>`).join('')}
            </div>
          </div>
          <label class="input-shell" style="min-width:min(360px, 100%);">
            ${icon('search', 'search-icon')}
            <input id="queue-search" type="search" value="${escapeHtml(state.quickSearch)}" placeholder="Искать по заголовку, описанию, подразделению или категории..." />
          </label>
        </div>

        <div class="advanced-filters" style="margin-top:14px;">
          <div class="form-grid compact-grid">
            <label class="field-block">
              <span>Приоритет</span>
              <select data-adv-filter="priority">
                <option value="">Любой</option>
                ${['Критический', 'Высокий', 'Средний', 'Низкий'].map((p) => `<option value="${p}" ${f.priority === p ? 'selected' : ''}>${p}</option>`).join('')}
              </select>
            </label>
            <label class="field-block">
              <span>Категория</span>
              <select data-adv-filter="category">
                <option value="">Любая</option>
                ${categories.map((c) => `<option value="${escapeHtml(c)}" ${f.category === c ? 'selected' : ''}>${escapeHtml(c)}</option>`).join('')}
              </select>
            </label>
            <label class="field-block">
              <span>Подразделение</span>
              <input data-adv-filter="department" type="text" value="${escapeHtml(f.department || '')}" placeholder="Бухгалтерия, филиал…" />
            </label>
            <label class="field-block">
              <span>Группа</span>
              <select data-adv-filter="assignedGroup">
                <option value="">Любая</option>
                ${groups.map((g) => `<option value="${escapeHtml(g)}" ${f.assignedGroup === g ? 'selected' : ''}>${escapeHtml(g)}</option>`).join('')}
              </select>
            </label>
            <label class="field-block">
              <span>SLA risk</span>
              <select data-adv-filter="slaRisk">
                <option value="">Любой</option>
                ${['low', 'medium', 'high', 'critical'].map((r) => `<option value="${r}" ${f.slaRisk === r ? 'selected' : ''}>${r}</option>`).join('')}
              </select>
            </label>
            <label class="field-block">
              <span>Медиа</span>
              <select data-adv-filter="extraction">
                <option value="">Любые</option>
                <option value="ocr" ${f.extraction === 'ocr' ? 'selected' : ''}>OCR</option>
                <option value="voice" ${f.extraction === 'voice' ? 'selected' : ''}>Голос</option>
                <option value="any" ${f.extraction === 'any' ? 'selected' : ''}>OCR или голос</option>
              </select>
            </label>
            <label class="field-block">
              <span>С даты</span>
              <input data-adv-filter="dateFrom" type="date" value="${escapeHtml(f.dateFrom || '')}" />
            </label>
            <label class="field-block">
              <span>По дату</span>
              <input data-adv-filter="dateTo" type="date" value="${escapeHtml(f.dateTo || '')}" />
            </label>
          </div>
          <div class="caption-row" style="margin-top:10px;">
            <div class="small-copy">Найдено: <strong>${tickets.length}</strong> из ${state.tickets.length}</div>
            <div class="section-actions">
              <button class="ghost-button small" data-action="apply-server-filters">Поиск на сервере</button>
              <button class="ghost-button small" data-action="reset-filters">Сбросить</button>
            </div>
          </div>
        </div>

        ${state.queueView === 'table' ? renderQueueTable(tickets) : state.queueView === 'review' ? renderReviewLane(tickets.filter((ticket) => aiState(ticket).needs_human_review)) : `
          <div class="queue-board" style="margin-top:18px;">
            ${columns.map((status) => renderBoardColumn(status, tickets.filter((ticket) => ticket.status === status))).join('')}
          </div>
        `}
      </div>
      ${renderConvertModal()}
    </section>
  `;
}

function renderBoardColumn(status, tickets) {
  return `
    <div class="board-column">
      <div class="column-title-row">
        <div class="column-title">${routeTitle(status)}</div>
        <div class="badge-count">${tickets.length}</div>
      </div>
      <div class="column-stack">
        ${tickets.length ? tickets.map(renderQueueCard).join('') : `<div class="empty-state" style="padding:18px;"><div class="small-copy">Здесь пока нет тикетов.</div></div>`}
      </div>
    </div>
  `;
}

function renderQueueCard(ticket) {
  const ai = aiState(ticket);
  const risk = getRisk(ticket);
  return `
    <article class="queue-card" data-ticket-open="${ticket.id}">
      <div class="queue-header">
        <div>
          <div class="queue-title">#${ticket.id} · ${escapeHtml(ticket.title)}</div>
          <div class="queue-meta">${escapeHtml(ticket.department)} · ${Number(ticket.impacted_users)} затронуто${ticket.service_operator_name ? ` · ${escapeHtml(ticket.service_operator_name)}` : ''}</div>
        </div>
        ${statusPill(ai.priority, priorityClass(ai.priority))}
      </div>
      <div class="inline-badges">
        ${statusPill(ai.category || 'AI ещё не запускался', ai.category ? 'soft' : 'warn')}
        ${risk.level === 'high' || risk.level === 'critical' ? statusPill('Риск SLA', 'danger') : statusPill(risk.label, 'accent')}
        ${ai.needs_human_review ? statusPill('Проверка', 'warn') : statusPill(ai.committed ? 'AI готов' : 'Предпросмотр', 'success')}
      </div>
      <div class="queue-actions">
        <button class="soft-button small" data-stop-propagation="true" data-ticket-ai="${ticket.id}">Запустить AI</button>
        <button class="ghost-button small" data-stop-propagation="true" data-ticket-status="${ticket.id}:triaged">В триаж</button>
      </div>
    </article>
  `;
}

function renderQueueTable(tickets) {
  return `
    <div class="table-shell" style="margin-top:18px;">
      <table class="table">
        <thead>
          <tr>
            <th>Тикет</th>
            <th>AI-решение</th>
            <th>Риск</th>
            <th>Статус</th>
            <th>Действия</th>
          </tr>
        </thead>
        <tbody>
          ${tickets.length ? tickets.map((ticket) => {
            const ai = aiState(ticket);
            const risk = getRisk(ticket);
            return `
              <tr class="table-row clickable" data-ticket-open="${ticket.id}">
                <td>
                  <div class="item-title">#${ticket.id} · ${escapeHtml(ticket.title)}</div>
                    <div class="table-meta">${escapeHtml(ticket.department)} · ${escapeHtml(ticket.reporter)} · ${Number(ticket.impacted_users)} пользователей</div>
                </td>
                <td>
                  <div class="inline-badges">
                    ${statusPill(ai.category || 'AI ещё не запускался', ai.category ? 'soft' : 'warn')}
                    ${statusPill(ai.priority, priorityClass(ai.priority))}
                    ${statusPill(`${confidencePercent(ai.confidence)}%`, confidencePercent(ai.confidence) >= 85 ? 'success' : 'warn')}
                  </div>
                  <div class="table-meta">${escapeHtml(groupLabel(ai.assigned_group))}</div>
                </td>
                <td>
                  ${statusPill(risk.label, risk.tone)}
                </td>
                <td>
                  ${statusPill(routeTitle(ticket.status), statusClass(ticket.status))}
                </td>
                <td>
                  <div class="queue-actions">
                    <button class="action-chip small" data-stop-propagation="true" data-ticket-ai="${ticket.id}">AI</button>
                    <button class="ghost-button small" data-stop-propagation="true" data-ticket-status="${ticket.id}:resolved">Решить</button>
                  </div>
                </td>
              </tr>
            `;
          }).join('') : renderEmptyRow('Нет тикетов, подходящих под текущий поиск или фильтр.')}
        </tbody>
      </table>
    </div>
  `;
}

function renderReviewLane(tickets) {
  return `
    <div class="surface-panel" style="margin-top:18px; padding:0; background:transparent; border:none; box-shadow:none;">
      <div class="focus-board">
        <div class="focus-column">
          <div class="column-title-row"><div class="column-title">Очередь верификатора</div><div class="badge-count">${tickets.length}</div></div>
          <div class="focus-stack">
            ${tickets.length ? tickets.map((ticket) => {
              const ai = aiState(ticket);
              return `
                <div class="focus-item">
                  <div class="focus-header">
                    <div>
                      <div class="item-title">#${ticket.id} · ${escapeHtml(ticket.title)}</div>
                      <div class="item-meta">${escapeHtml(ticket.department)} · ${routeTitle(ticket.status)}</div>
                    </div>
                    ${statusPill(ai.priority, priorityClass(ai.priority))}
                  </div>
                  <div class="note-box">${escapeHtml(ai.explanation)}</div>
                  <div class="queue-actions">
                    <button class="soft-button small" data-ticket-open="${ticket.id}">Открыть тикет</button>
                    <button class="ghost-button small" data-ticket-ai="${ticket.id}">Перезапустить AI</button>
                    <button class="secondary-button small" data-ticket-quick-accept="${ticket.id}">Принять и отправить в триаж</button>
                  </div>
                </div>
              `;
            }).join('') : `<div class="empty-state"><div class="empty-icon">${icons.check}</div><strong>Очередь проверки пуста</strong><div class="small-copy">Сейчас верификатор не видит рискованных тикетов.</div></div>`}
          </div>
        </div>
        <div class="data-card">
          <div class="card-title">Зачем нужна эта линия</div>
          <div class="card-subtitle">Этот экран отвечает на вопрос «как контролируется AI?»</div>
          <div class="list-stack" style="margin-top:16px;">
            <div class="research-row"><strong>Аудируемость</strong><div class="small-copy">Каждый помеченный тикет собирается здесь для контроля и ревью.</div></div>
            <div class="research-row"><strong>Безопасность</strong><div class="small-copy">P1 и ИБ-инциденты остаются на виду даже при высокой уверенности AI.</div></div>
            <div class="research-row"><strong>Валидация</strong><div class="small-copy">Принятые и исправленные рекомендации превращаются в экспериментальные данные.</div></div>
          </div>
        </div>
        <div class="data-card">
          <div class="card-title">Протокол подтверждения</div>
          <div class="list-stack" style="margin-top:16px;">
            <div class="setting-row"><strong>1.</strong><div>Проверьте влияние, число затронутых пользователей и критичность бизнес-функции.</div></div>
            <div class="setting-row"><strong>2.</strong><div>Сверьте предложенную категорию и ответственную группу.</div></div>
            <div class="setting-row"><strong>3.</strong><div>Примите AI-триаж или скорректируйте его вручную до перевода статуса.</div></div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderEmptyRow(message) {
  return `<tr class="table-row"><td colspan="5"><div class="empty-state"><div class="empty-icon">${icons.list}</div><div><strong>Подходящих тикетов нет</strong><div class="small-copy">${escapeHtml(message)}</div></div></div></td></tr>`;
}

function createPreviewPayload() {
  return {
    title: state.draft.title.trim(),
    description: state.draft.description.trim(),
    reporter: state.draft.reporter.trim(),
    department: state.draft.department.trim(),
    impacted_users: Number(state.draft.impacted_users || 1),
    asset_id: state.draft.asset_id?.trim() || null,
    location: state.draft.location?.trim() || null,
    source_channel: state.draft.source_channel?.trim() || 'portal',
    ...(Number(state.draft.service_operator_id) > 0 && !isServiceContourOperator()
      ? { service_operator_id: Number(state.draft.service_operator_id) }
      : {}),
  };
}

function getCreatePreviewModel() {
  if (state.mode === 'live' && state.preview.data) {
    return state.preview.data;
  }
  return localIntelligence(state.draft);
}

function getCreatePreviewArticles(preview) {
  if (state.mode === 'live' && Array.isArray(preview?.citations) && preview.citations.length) {
    return preview.citations;
  }
  return (knowledgeCatalog[preview.category] || []).slice(0, 3);
}

function renderCreatePreviewContent(preview, articles) {
  const grounding = groundingMeta(preview.grounding_status || 'no_context');
  const risk = preview.sla_risk_level
    ? getRisk(preview)
    : {
        label: 'Риск будет уточнён после preview',
        pct: 36,
        tone: 'soft',
        reason: 'Нужны валидные данные intake для backend-скоринга.',
      };
  const isLivePreview = state.mode === 'live' && state.preview.data;
  return `
    <div class="data-card">
      <div class="card-title-row">
        <div>
          <div class="card-title">Предварительный AI-триаж</div>
          <div class="card-subtitle">Предпросмотр и анализ используют один и тот же backend-контур с политиками, SLA и RAG-контекстом.</div>
        </div>
        ${state.preview.loading ? statusPill('Обновляю preview', 'accent') : statusPill(preview.needs_human_review ? 'Вероятна ручная проверка' : 'Хорошо подходит для автоматизации', preview.needs_human_review ? 'warn' : 'success')}
      </div>
      <div class="preview-stack">
        <div class="preview-tile"><strong>Предсказанная категория</strong><div class="inline-badges">${statusPill(categoryLabel(preview.category), 'soft')}</div></div>
        <div class="preview-tile"><strong>Рекомендованный приоритет</strong><div class="inline-badges">${statusPill(preview.priority, priorityClass(preview.priority))}</div></div>
        <div class="preview-tile"><strong>Рекомендуемая группа</strong><div>${escapeHtml(groupLabel(preview.assigned_group))}</div></div>
        <div class="preview-tile"><strong>Уверенность</strong><div class="progress-track large" style="margin:10px 0;"><div class="progress-fill ${confidencePercent(preview.confidence) >= 85 ? 'success' : preview.needs_human_review ? 'warning' : ''}" style="width:${confidencePercent(preview.confidence)}%"></div></div><div class="small-copy">${confidencePercent(preview.confidence)}% · ${escapeHtml(preview.explanation || 'Локальная эвристика готовит безопасный резервный предпросмотр.')}</div></div>
        <div class="preview-tile"><strong>SLA-риск</strong><div class="inline-badges">${statusPill(risk.label, risk.tone)}</div><div class="small-copy">${escapeHtml(preview.sla_risk_reason || risk.reason)}</div></div>
        <div class="preview-tile"><strong>Опора на знания</strong><div class="inline-badges">${statusPill(grounding.label, grounding.tone)}${preview.retrieval_query ? statusPill('Есть поисковый запрос', 'soft') : ''}</div><div class="small-copy">${isLivePreview ? 'Основано на реальном backend-предпросмотре.' : 'Локальный резервный режим без backend-контекста.'}</div></div>
      </div>
    </div>

    <div class="data-card">
      <div class="card-title-row">
        <div>
          <div class="card-title">Подсказки базы знаний</div>
          <div class="card-subtitle">До сохранения тикета оператор видит, какие плейбуки уже подтягиваются под текущий контекст.</div>
        </div>
      </div>
      <div class="list-stack">
        ${articles.length ? articles.map((article) => `
          <div class="playbook-item">
            <div class="article-title">${escapeHtml(article.title)}</div>
            <div class="article-tags">${(article.tags || [article.source_type || 'плейбук']).map(softChip).join('')}</div>
            <div class="article-meta">${escapeHtml(article.summary || article.excerpt || '')}</div>
          </div>
        `).join('') : `<div class="small-copy">Пока нет результатов retrieval. Добавьте более конкретное описание инцидента.</div>`}
      </div>
    </div>
  `;
}

function updateCreatePreviewRegion() {
  const previewPanel = document.getElementById('create-preview-panel');
  if (!previewPanel) return;
  const preview = getCreatePreviewModel();
  const articles = getCreatePreviewArticles(preview);
  previewPanel.innerHTML = renderCreatePreviewContent(preview, articles);
}

async function requestDraftPreview() {
  if (state.mode !== 'live') return;
  const payload = createPreviewPayload();
  const requestId = state.preview.requestId + 1;
  if (!payload.title || payload.title.length < 3 || !payload.description || payload.description.length < 10 || !payload.reporter || !payload.department) {
    state.preview = { ...state.preview, loading: false, error: '', data: null, requestId };
    updateCreatePreviewRegion();
    return;
  }

  state.preview = { ...state.preview, loading: true, error: '', requestId };
  updateCreatePreviewRegion();
  try {
    const preview = await api.previewTicket(payload);
    if (requestId !== state.preview.requestId) return;
    state.preview = { ...state.preview, loading: false, error: '', data: preview, requestId };
  } catch (error) {
    console.error(error);
    if (requestId !== state.preview.requestId) return;
    state.preview = { ...state.preview, loading: false, error: error.message || 'preview_failed', data: null, requestId };
  }
  updateCreatePreviewRegion();
}

function scheduleDraftPreview() {
  window.clearTimeout(state.preview.debounceId);
  state.preview.debounceId = window.setTimeout(() => {
    requestDraftPreview();
  }, 320);
}

function renderCreate() {
  const preview = getCreatePreviewModel();
  const articles = getCreatePreviewArticles(preview);
  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Управляемый intake</div>
          <h2 class="section-title">Создание тикета с AI-предпросмотром</h2>
          <p class="section-subtitle">Этот экран превращает обычную форму в сильный UX-аргумент: оператор видит структуру, интерпретацию AI и следующий шаг ещё до создания записи.</p>
        </div>
        <div class="section-actions">
          ${statusPill('Черновик сохраняется локально', 'accent')}
          ${statusPill(state.mode === 'live' ? 'Предпросмотр работает через backend' : 'Локальный резервный предпросмотр', state.mode === 'live' ? 'success' : 'soft')}
        </div>
      </div>

      <div class="form-grid">
        <form class="form-card glass" id="create-form">
          <div class="form-toolbar">
            <div>
              <div class="card-title">Новая заявка</div>
              <div class="card-subtitle">Расширенный intake теперь реально уходит в backend, а вложения догружаются сразу после создания тикета.</div>
            </div>
            <div class="inline-badges">
              ${softChip('Заявитель')}
              ${softChip('Подразделение')}
              ${softChip('Затронутые пользователи')}
              ${softChip('Актив / локация / канал')}
            </div>
          </div>

          <div class="field-grid">
            <div class="field full">
              <label for="draft-title">Заголовок инцидента</label>
              <div class="input-shell"><input id="draft-title" data-draft-field="title" value="${escapeHtml(state.draft.title)}" placeholder="Короткое описание проблемы" required /></div>
            </div>
            <div class="field full">
              <label for="draft-description">Описание</label>
              <div class="textarea-shell"><textarea id="draft-description" data-draft-field="description" placeholder="Что произошло, кого затронуло и что сейчас заблокировано?" required>${escapeHtml(state.draft.description)}</textarea></div>
              <div class="form-hint">Уточняйте бизнес-эффект, масштаб, затронутые системы и срочность. Эти детали заметно повышают качество AI-рекомендации.</div>
            </div>
            <div class="field">
              <label for="draft-reporter">Заявитель</label>
              <div class="input-shell"><input id="draft-reporter" data-draft-field="reporter" value="${escapeHtml(state.draft.reporter)}" placeholder="ФИО" required /></div>
            </div>
            <div class="field">
              <label for="draft-department">Подразделение</label>
              <div class="input-shell"><input id="draft-department" data-draft-field="department" value="${escapeHtml(state.draft.department)}" placeholder="Подразделение или филиал" required /></div>
            </div>
            <div class="field">
              <label for="draft-impacted">Затронутые пользователи</label>
              <div class="input-shell"><input id="draft-impacted" data-draft-field="impacted_users" value="${escapeHtml(state.draft.impacted_users)}" type="number" min="1" max="10000" required /></div>
            </div>
            <div class="field">
              <label for="draft-asset">ID актива</label>
              <div class="input-shell"><input id="draft-asset" data-draft-field="asset_id" value="${escapeHtml(state.draft.asset_id || '')}" placeholder="Например, NB-ACCT-014" /></div>
            </div>
            <div class="field">
              <label for="draft-location">Площадка / локация</label>
              <div class="input-shell"><input id="draft-location" data-draft-field="location" value="${escapeHtml(state.draft.location || '')}" placeholder="Офис, этаж, зона или филиал" /></div>
            </div>
            ${renderServiceOperatorSelect()}
            <div class="field">
              <label for="draft-source-channel">Источник обращения</label>
              <div class="select-shell">
                <select id="draft-source-channel" data-draft-field="source_channel">
                  ${[
                    ['portal', 'Портал'],
                    ['phone', 'Телефон'],
                    ['email', 'Электронная почта'],
                    ['chat', 'Чат'],
                    ['walk-in', 'Личное обращение'],
                  ].map(([value, label]) => `<option value="${value}" ${state.draft.source_channel === value ? 'selected' : ''}>${label}</option>`).join('')}
                </select>
              </div>
            </div>
          </div>

          <div class="form-section">
            <div class="form-section-title">Зона вложений и доказательств</div>
            <input id="draft-attachments" type="file" multiple accept=".png,.jpg,.jpeg,.webp,.pdf,.txt,.log,.docx,.xlsx,.pptx,.md,.csv,.json,.wav,.mp3,.ogg,.m4a,.webm" hidden />
            <div class="dropzone" data-action="pick-attachments">
              <div class="caption-row">
                <div>
                  <strong>Перетащите сюда скриншоты, логи, скан, рукопись или голосовое обращение</strong>
                  <div class="small-copy">Файлы загружаются после создания тикета. До 10 MB: png/jpg/pdf/txt/log, office, wav/mp3/ogg. Затем кнопка «Преобразовать» заполняет шаблон заявки.</div>
                </div>
                ${icon('upload', 'status-icon')}
              </div>
              ${state.draftFiles.length ? `<div class="small-copy" style="margin-top:10px;">Выбрано файлов: ${state.draftFiles.map((file) => escapeHtml(file.name)).join(', ')}</div>` : `<div class="small-copy" style="margin-top:10px;">Пока файлов нет. Это не блокирует preview, но поможет карточке тикета сразу получить evidence.</div>`}
            </div>
          </div>

          <div class="form-toolbar">
            <button class="primary-button" type="submit">Создать тикет и открыть карточку</button>
            <button class="ghost-button" type="button" data-action="reset-draft">Сбросить пример</button>
          </div>
        </form>

        <aside class="preview-panel" id="create-preview-panel">
          ${renderCreatePreviewContent(preview, articles)}
        </aside>
      </div>
    </section>
  `;
}

function renderTicketDetail(ticket) {
  if (!ticket) {
    return `
      <section>
        <div class="empty-state">
          <div class="empty-icon">${icons.list}</div>
          <strong>Тикет не выбран</strong>
          <div class="small-copy">Создайте тикет или откройте его из очереди.</div>
          <button class="primary-button" data-route-jump="queue">Открыть очередь</button>
        </div>
      </section>
    `;
  }
  const ai = aiState(ticket);
  const risk = getRisk(ticket);
  const timeline = buildTimeline(ticket);
  const similar = state.mode === 'live' && state.similar.ticketId === ticket.id
    ? state.similar.items
    : similarTickets(ticket, state.tickets);
  const articles = knowledgeFor(ticket);
  const confidence = confidencePercent(ai.confidence);
  const confidenceTrack = Math.max(10, Math.min(100, confidence));
  const evidence = Array.isArray(ai.citations) ? ai.citations : [];
  const grounding = groundingMeta(ai.grounding_status);
  return `
    <section>
      <div class="ticket-toolbar">
        <div class="breadcrumbs">
          <button class="ghost-button small" data-route-jump="queue">Очередь</button>
          <span>/</span>
          <span>Тикет #${ticket.id}</span>
        </div>
        <div class="inline-badges">
          ${statusPill(routeTitle(ticket.status), statusClass(ticket.status))}
          ${statusPill(ai.priority, priorityClass(ai.priority))}
          ${statusPill(risk.label, risk.tone)}
        </div>
      </div>

      <div class="ticket-layout">
        <div class="surface-panel">
          <div class="ticket-detail-header">
            <div class="eyebrow">Карточка тикета</div>
            <h2 class="ticket-title">${escapeHtml(ticket.title)}</h2>
            <div class="ticket-badges">
              ${statusPill(ticket.department || 'Подразделение не указано', 'soft')}
              ${statusPill(`${ticket.impacted_users} затронутых пользователей`, 'accent')}
              ${statusPill(ai.committed ? 'AI сохранён' : 'Только предпросмотр AI', ai.committed ? 'success' : 'warn')}
              ${ai.needs_human_review ? statusPill('Нужна проверка человека', 'warn') : statusPill('Можно принять автоматически', 'success')}
              ${statusPill(decisionLabel(ticket.operator_decision), ticket.operator_decision === 'rejected' ? 'danger' : ticket.operator_decision === 'edited' ? 'warn' : 'soft')}
              ${evidenceBadges(ticket, ai)}
            </div>
            <p class="section-subtitle">${escapeHtml(ticket.description)}</p>
          </div>

          <div class="ticket-meta-grid" style="margin-top:18px;">
            <div class="meta-tile"><div class="meta-label">Заявитель</div><div class="meta-value">${escapeHtml(ticket.reporter)}</div></div>
            <div class="meta-tile"><div class="meta-label">Сервисная поддержка</div><div class="meta-value">${escapeHtml(ticket.service_operator_name || 'Общая очередь')}</div></div>
            <div class="meta-tile"><div class="meta-label">Создан</div><div class="meta-value">${formatDate(ticket.created_at)}</div></div>
            <div class="meta-tile"><div class="meta-label">Ответственная группа</div><div class="meta-value">${escapeHtml(groupLabel(ai.assigned_group))}</div></div>
            <div class="meta-tile"><div class="meta-label">Категория</div><div class="meta-value">${escapeHtml(categoryLabel(ai.category))}</div></div>
            <div class="meta-tile"><div class="meta-label">Исполнитель</div><div class="meta-value">${escapeHtml(ticket.assignee || 'Назначение ожидается')}</div></div>
            <div class="meta-tile"><div class="meta-label">SLA до</div><div class="meta-value">${ticket.sla_due_at ? formatDate(ticket.sla_due_at) : 'Рассчитывается после триажа'}</div></div>
            <div class="meta-tile"><div class="meta-label">ID актива</div><div class="meta-value">${escapeHtml(ticket.asset_id || 'Не указан')}</div></div>
            <div class="meta-tile"><div class="meta-label">Локация</div><div class="meta-value">${escapeHtml(ticket.location || 'Не указана')}</div></div>
            <div class="meta-tile"><div class="meta-label">Канал</div><div class="meta-value">${escapeHtml(sourceChannelLabel(ticket.source_channel))}</div></div>
            <div class="meta-tile"><div class="meta-label">Вложения</div><div class="meta-value">${ticket.attachments?.length || 0}</div></div>
          </div>

          <div class="data-card" style="margin-top:20px; padding:18px;">
            <div class="card-title-row">
              <div>
                <div class="card-title">Объяснимая AI-рекомендация</div>
                <div class="card-subtitle">Рекомендация AI видима, измерима и допускает ручное вмешательство оператора.</div>
              </div>
            </div>
            <div class="confidence-card">
              <div class="confidence-ring" style="background:conic-gradient(var(--accent) 0 ${confidenceTrack}%, rgba(255,255,255,0.08) ${confidenceTrack}% 100%);">
                <div class="confidence-inner">
                  <div class="confidence-value">${confidence}%</div>
                  <div class="confidence-caption">уверенность</div>
                </div>
              </div>
              <div class="preview-stack">
                <div class="trace-tile"><strong>Пакет решения</strong><div class="inline-badges">${statusPill(categoryLabel(ai.category), 'soft')}${statusPill(ai.priority, priorityClass(ai.priority))}${statusPill(groupLabel(ai.assigned_group), 'accent')}${evidenceBadges(ticket, ai)}</div></div>
                <div class="trace-tile"><strong>Почему AI выбрал это</strong><div class="small-copy">${escapeHtml(ai.explanation)}</div></div>
                <div class="trace-tile"><strong>Следующий шаг</strong><div class="small-copy">${escapeHtml(ai.next_step)}</div></div>
                <div class="trace-tile"><strong>Evidence / grounding</strong><div class="inline-badges">${statusPill(grounding.label, grounding.tone)}${evidenceBadges(ticket, ai)}</div><div class="small-copy" style="margin-top:6px;">Источник: ${escapeHtml(ai.source || '—')} · версия ${escapeHtml(ai.version || '—')}</div></div>
                <div class="trace-tile"><strong>Результат верификатора</strong><div class="inline-badges">${ai.needs_human_review ? statusPill('Нужно подтверждение оператора', 'warn') : statusPill('Можно принимать', 'success')}${statusPill(ai.committed ? 'Сохранено в тикете' : 'Только предпросмотр', ai.committed ? 'soft' : 'accent')}</div></div>
              </div>
            </div>
          </div>

          <div class="timeline-card" style="margin-top:20px;">
            <div class="card-title-row">
              <div>
                <div class="card-title">Таймлайн инцидента</div>
                <div class="card-subtitle">${state.mode === 'live' ? 'Живые события аудита и комментарии из текущей backend-сессии.' : 'Локальный таймлайн для резервного режима без API.'}</div>
              </div>
            </div>
            <div class="timeline-list">
              ${timeline.map((event) => `
                <div class="timeline-item">
                  <div class="timeline-header">
                    <div>
                      <div class="timeline-title">${escapeHtml(event.title)}</div>
                      <div class="timeline-meta">${escapeHtml(event.copy)}</div>
                    </div>
                    <div class="timeline-meta">${event.time}</div>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>
        </div>

        <aside class="preview-panel">
          <div class="ai-card">
            <div class="card-title-row">
              <div>
                <div class="card-title">Действия оператора</div>
                <div class="card-subtitle">Быстрые действия согласованы с текущими backend-методами.</div>
              </div>
            </div>
            <div class="preview-stack">
              <button class="primary-button full" data-ticket-ai="${ticket.id}">${icon('spark', 'status-icon')} Запустить / обновить AI-триаж</button>
              <button class="secondary-button full" data-ticket-status="${ticket.id}:triaged">Пометить как протриаженный</button>
              <button class="soft-button full" data-ticket-status="${ticket.id}:in_progress">Перевести в работу</button>
              <button class="ghost-button full" data-ticket-status="${ticket.id}:resolved">Отметить как решённый</button>
            </div>
          </div>

          <div class="info-card">
            <div class="card-title-row">
              <div>
                <div class="card-title">Решение человека в контуре</div>
                <div class="card-subtitle">Текущий релизный процесс сохранён внутри новой визуальной оболочки.</div>
              </div>
              ${statusPill(decisionLabel(ticket.operator_decision), ticket.operator_decision === 'accepted' ? 'success' : ticket.operator_decision === 'pending' ? 'warn' : 'soft')}
            </div>
            <form id="decision-form" class="preview-stack">
              <div class="field">
                <label for="decision-mode">Режим решения</label>
                <div class="select-shell">
                  <select id="decision-mode">
                    <option value="accept">Принять AI</option>
                    <option value="edit">Исправить и подтвердить</option>
                    <option value="reject">Отклонить рекомендацию</option>
                  </select>
                </div>
              </div>
              <div class="field-grid">
                <div class="field">
                  <label for="decision-category">Переопределение категории</label>
                  <div class="input-shell"><input id="decision-category" placeholder="${escapeHtml(categoryLabel(ai.category))}" /></div>
                </div>
                <div class="field">
                  <label for="decision-priority">Коррекция приоритета</label>
                  <div class="input-shell"><input id="decision-priority" placeholder="${escapeHtml(ai.priority)}" /></div>
                </div>
                <div class="field">
                  <label for="decision-group">Переопределение группы</label>
                  <div class="input-shell"><input id="decision-group" placeholder="${escapeHtml(groupLabel(ai.assigned_group))}" /></div>
                </div>
                <div class="field">
                  <label for="decision-assignee">Исполнитель</label>
                  <div class="input-shell"><input id="decision-assignee" value="${escapeHtml(ticket.assignee || '')}" placeholder="ФИО исполнителя или команда" /></div>
                </div>
              </div>
              <div class="field">
                <label for="decision-next-step">Следующий шаг</label>
                <div class="input-shell"><input id="decision-next-step" value="${escapeHtml(ai.next_step || '')}" placeholder="Что должно произойти после триажа" /></div>
              </div>
              <div class="field">
                <label for="decision-status">Статус после решения</label>
                <div class="select-shell">
                  <select id="decision-status">
                    <option value="">Оставить текущий статус</option>
                    <option value="new">Новый</option>
                    <option value="triaged">Триаж выполнен</option>
                    <option value="in_progress">В работе</option>
                    <option value="resolved">Решён</option>
                    <option value="closed">Закрыт</option>
                  </select>
                </div>
              </div>
              <div class="field">
                <label for="decision-reason">Комментарий оператора</label>
                <div class="textarea-shell"><textarea id="decision-reason" rows="4" placeholder="Почему рекомендация принята, скорректирована или отклонена"></textarea></div>
              </div>
              <button class="primary-button full" type="submit">Зафиксировать решение оператора</button>
            </form>
          </div>

          <div class="info-card">
            <div class="card-title-row">
              <div>
                <div class="card-title">Внутренний комментарий</div>
                <div class="card-subtitle">Добавляет аудируемую заметку в историю тикета.</div>
              </div>
              ${statusPill(`${ticket.comments?.length || 0} комментариев`, 'soft')}
            </div>
            <form id="comment-form" class="preview-stack">
              <div class="field">
                <label for="comment-body">Текст комментария</label>
                <div class="textarea-shell"><textarea id="comment-body" rows="4" placeholder="Что проверили, что блокирует и какой следующий шаг ожидается"></textarea></div>
              </div>
              <button class="secondary-button full" type="submit">Добавить внутреннюю заметку</button>
            </form>
          </div>

          <div class="info-card">
            <div class="card-title">Радар SLA-риска</div>
            <div class="card-subtitle">Проактивный слой здесь показан как раннее предупреждение и контроль, а не как недостоверная магия предсказаний.</div>
            <div class="preview-tile" style="margin-top:14px;">
              <strong>${risk.label}</strong>
              <div class="progress-track large" style="margin:10px 0;"><div class="progress-fill ${risk.tone === 'warn' ? 'warning' : risk.tone}" style="width:${risk.pct}%"></div></div>
              <div class="small-copy">Оценка риска ${risk.score}/10. ${escapeHtml(risk.reason)}</div>
            </div>
          </div>

          <div class="info-card">
            <div class="card-title-row">
              <div>
                <div class="card-title">Доказательства AI</div>
                <div class="card-subtitle">Основания, которые были использованы в последней AI-рекомендации.</div>
              </div>
              ${statusPill(grounding.label, grounding.tone)}
            </div>
            <div class="list-stack" style="margin-top:14px;">
              ${ai.retrieval_query ? `<div class="small-copy">Поисковый запрос: ${escapeHtml(ai.retrieval_query)}</div>` : ''}
              ${evidence.length ? evidence.map((item) => `
                <div class="playbook-item">
                  <div class="article-title">${escapeHtml(item.title)}</div>
                  <div class="article-meta">${escapeHtml(item.source_type)} · релевантность ${escapeHtml((Number(item.score || 0)).toFixed(2))}</div>
                  <div class="article-meta">${escapeHtml(item.excerpt)}</div>
                </div>
              `).join('') : `<div class="small-copy">AI не сохранил цитаты. Это допустимо только в резервном сценарии без retrieval-контекста.</div>`}
            </div>
            <button class="ghost-button full" data-route-jump="knowledge" style="margin-top:14px;">Открыть базу знаний</button>
          </div>

          <div class="info-card">
            <div class="card-title-row">
              <div>
                <div class="card-title">Вложения</div>
                <div class="card-subtitle">Файлы, загруженные после регистрации тикета, и пригодные для аудита/эскалации.</div>
              </div>
              ${statusPill(`${ticket.attachments?.length || 0} файлов`, 'soft')}
            </div>
            <div class="list-stack" style="margin-top:14px;">
              ${ticket.attachments?.length ? ticket.attachments.map((attachment) => `
                <div class="playbook-item attachment-card">
                  <div class="article-title">${escapeHtml(attachment.original_name)}</div>
                  <div class="article-meta">${escapeHtml(attachment.mime_type)} · ${escapeHtml(String(attachment.size_bytes))} байт · ${formatDate(attachment.created_at)}</div>
                  <div class="article-tags">${extractionBadge(attachment.extraction_status)}${attachment.extracted_excerpt ? softChip('контекст извлечён') : (attachment.extraction_status === 'pending' ? softChip('нажмите «Преобразовать»') : '')}</div>
                  ${isImageAttachment(attachment) ? `
                    <div class="attachment-preview">
                      <img src="${escapeHtml(authMediaUrl(`/api/attachments/${attachment.id}`))}" alt="${escapeHtml(attachment.original_name)}" loading="lazy" />
                    </div>
                  ` : ''}
                  ${isAudioAttachment(attachment) ? `
                    <div class="attachment-preview audio">
                      <audio controls preload="metadata" src="${escapeHtml(authMediaUrl(`/api/attachments/${attachment.id}`))}"></audio>
                    </div>
                  ` : ''}
                  ${attachment.extracted_excerpt ? `<div class="article-meta">${escapeHtml(attachment.extracted_excerpt)}</div>` : ''}
                  <div class="queue-actions" style="margin-top:10px;">
                    <button class="primary-button small" data-stop-propagation="true" data-convert-attachment="${ticket.id}:${attachment.id}" title="Запустить OCR или распознавание речи">${attachment.extraction_status === 'pending' ? 'OCR / STT' : 'Преобразовать'}</button>
                    <a class="ghost-button small" href="${escapeHtml(authMediaUrl(`/api/attachments/${attachment.id}`))}" target="_blank" rel="noreferrer">Открыть</a>
                  </div>
                </div>
              `).join('') : `<div class="small-copy">К этому тикету пока не прикреплены файлы.</div>`}
            </div>
          </div>

          <div class="info-card">
            <div class="card-title">Похожие тикеты</div>
            <div class="list-stack" style="margin-top:14px;">
              ${state.mode === 'live' && state.similar.loading ? `<div class="small-copy">Подбираю похожие тикеты по текущему operational context...</div>` : ''}
              ${similar.length ? similar.map((candidate) => `
                <div class="playbook-item">
                  <div class="article-title">#${candidate.id} · ${escapeHtml(candidate.title)}</div>
                  <div class="article-meta">${escapeHtml(candidate.department)} · ${routeTitle(candidate.status)}${candidate.similarity_score ? ` · score ${escapeHtml(Number(candidate.similarity_score).toFixed(2))}` : ''}</div>
                  ${candidate.similarity_reason ? `<div class="article-meta">${escapeHtml(candidate.similarity_reason)}</div>` : ''}
                  <button class="ghost-button small" data-ticket-open="${candidate.id}" style="margin-top:10px;">Открыть для сравнения</button>
                </div>
              `).join('') : `<div class="small-copy">Пока сильных аналогов нет. Следующий этап здесь: поиск похожих тикетов поверх текущего retrieval-контура.</div>`}
            </div>
          </div>

          <div class="info-card">
            <div class="card-title">Релевантные статьи базы знаний</div>
            <div class="list-stack" style="margin-top:14px;">
              ${(state.mode === 'live' ? (state.knowledge.items.length ? state.knowledge.items : evidence) : articles.slice(0, 3)).slice(0, 3).map((article) => `
                <div class="playbook-item">
                  <div class="article-title">${escapeHtml(article.title)}</div>
                  <div class="article-tags">${(article.tags || [article.source_type || 'плейбук']).map(softChip).join('')}</div>
                  <div class="article-meta">${escapeHtml(article.summary || article.excerpt || '')}</div>
                </div>
              `).join('')}
            </div>
          </div>
        </aside>
      </div>
    </section>
  `;
}

function buildTimeline(ticket) {
  if (ticket.events?.length) {
    return ticket.events.map((event) => ({
      title: event.title,
      copy: [event.description, event.actor_name ? `${event.actor_name} · ${event.actor_role}` : '']
        .filter(Boolean)
        .join(' | '),
      time: formatDate(event.created_at),
    }));
  }

  const ai = aiState(ticket);
  const created = new Date(ticket.created_at);
  const events = [
    { title: 'Тикет создан', copy: `${ticket.reporter} зарегистрировал инцидент, затронуто пользователей: ${ticket.impacted_users}.`, time: formatDate(created.toISOString()) },
  ];
  events.push({
    title: ai.committed ? 'AI-триаж сохранён в тикете' : 'Для оператора доступен AI-предпросмотр',
    copy: `${ai.category} · ${ai.priority} · ${ai.assigned_group}. ${ai.needs_human_review ? 'Верификатор требует подтверждения оператора.' : 'Рекомендацию можно быстро принять.'}`,
    time: formatDate(new Date(created.getTime() + 18 * 60 * 1000).toISOString()),
  });
  if (ticket.status === 'triaged' || ticket.status === 'in_progress' || ticket.status === 'resolved' || ticket.status === 'closed') {
    events.push({
      title: 'Тикет переведён в триаж',
      copy: 'Оператор принял или скорректировал первичное решение по маршрутизации.',
      time: formatDate(new Date(created.getTime() + 42 * 60 * 1000).toISOString()),
    });
  }
  if (ticket.status === 'in_progress' || ticket.status === 'resolved' || ticket.status === 'closed') {
    events.push({
      title: 'Команда начала работу',
      copy: `${groupLabel(ai.assigned_group)} взяла тикет в работу.`,
      time: formatDate(new Date(created.getTime() + 110 * 60 * 1000).toISOString()),
    });
  }
  if (ticket.status === 'resolved' || ticket.status === 'closed') {
    events.push({
      title: ticket.status === 'closed' ? 'Тикет закрыт' : 'Решение предоставлено',
      copy: 'Сервис восстановлен или доступ выдан; тикет готов к подтверждению или закрытию.',
      time: formatDate(new Date(created.getTime() + 190 * 60 * 1000).toISOString()),
    });
  }
  return events;
}

function renderKnowledge() {
  const selected = getSelectedTicket() || state.tickets[0];
  const articles = state.mode === 'live'
    ? state.knowledge.items
    : (selected ? knowledgeFor(selected) : Object.values(knowledgeCatalog).flat().slice(0, 6));
  const sources = state.mode === 'live' ? state.knowledgeAdmin.sources : [];
  const categories = state.mode === 'live' ? state.knowledgeAdmin.categories : [];
  const documents = state.mode === 'live' ? state.knowledgeAdmin.documents : [];
  const syncSources = sources.filter((item) => item.source_kind === 'rf_law_registry');
  const urlSources = syncSources.length ? syncSources : sources;
  const defaultUrlSource = urlSources.find((item) => item.slug === 'rf-law-open')?.slug || urlSources[0]?.slug || '';
  const grounding = groundingMeta(state.knowledge.grounding_status);
  const dialogGrounding = groundingMeta(state.knowledgeDialog.grounding_status);
  const corpusState = groundingMeta(state.knowledgeStatus.grounding_mode);
  const runtimeState = state.knowledgeStatus.runtime_embedding_available === null
    ? { label: 'Проверка runtime не выполнена', tone: 'soft' }
    : state.knowledgeStatus.runtime_embedding_available
      ? { label: 'Сервис embeddings доступен', tone: 'success' }
      : { label: 'Сервис embeddings недоступен', tone: 'warn' };
  const visibilityOptions = [
    { value: '', label: 'Все уровни доступа' },
    { value: 'internal', label: 'Только внутренние' },
    { value: 'public', label: 'Только публичные' },
  ];
  const renderVisibilityOptions = (currentValue, emptyLabel = 'Автовыбор') => [
    `<option value="" ${currentValue === '' ? 'selected' : ''}>${escapeHtml(emptyLabel)}</option>`,
    ...visibilityOptions.slice(1).map((item) => `<option value="${item.value}" ${item.value === currentValue ? 'selected' : ''}>${escapeHtml(item.label)}</option>`),
  ].join('');
  const ticketContextEnabled = Boolean(state.knowledgeAdmin.useTicketContext && selected);
  const ticketContextLabel = ticketContextEnabled
    ? `Контекст тикета #${selected.id}`
    : 'Контекст тикета выключен';
  const answerSourceLabel = state.knowledgeDialog.answer_source
    ? state.knowledgeDialog.answer_source.replace(/^fallback:/, 'fallback · ').replace(/^llm:/, 'llm · ')
    : '';
  const dialogVisibilityLabel = state.knowledgeAdmin.visibility
    ? knowledgeVisibilityLabel(state.knowledgeAdmin.visibility)
    : 'Все доступные';
  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Контур знаний оператора</div>
          <h2 class="section-title">База знаний, ingest и grounded-диалог</h2>
          <p class="section-subtitle">Экран объединяет пополнение корпуса, каталог материалов и диалоговую проверку поверх тех же retrieval-механик, которые участвуют в AI-триаже.</p>
        </div>
        <div class="section-actions">
          ${statusPill(ticketContextLabel, ticketContextEnabled ? 'accent' : 'soft')}
          ${statusPill(grounding.label, grounding.tone)}
          ${state.mode === 'live' ? statusPill(corpusState.label, corpusState.tone) : ''}
          <button class="ghost-button" data-action="toggle-knowledge-ticket-context">${ticketContextEnabled ? 'Отключить контекст тикета' : 'Подключить контекст тикета'}</button>
          ${selected ? '<button class="ghost-button" data-knowledge-context="selected">Вернуться к текущему тикету</button>' : ''}
          ${state.mode === 'live' ? `<button class="secondary-button" data-action="reindex-knowledge">${icon('refresh', 'status-icon')} Переиндексировать embeddings</button>` : ''}
        </div>
      </div>

      <div class="surface-panel kb-search-panel">
        <div class="queue-toolbar">
          <div>
            <div class="card-title">Retrieval-проверка и corpus health</div>
            <div class="card-subtitle">Поиск по плейбукам, загруженным документам и evidence-источникам, которые участвуют в ответах и AI-рекомендациях.</div>
          </div>
          <label class="input-shell" style="min-width:min(380px, 100%);">
            ${icon('search', 'search-icon')}
            <input
              id="knowledge-search"
              type="search"
              value="${escapeHtml(state.knowledge.query)}"
              placeholder="Поиск по статьям, симптомам, маршрутам и сценариям"
              ${state.mode === 'live' ? '' : 'disabled'}
            />
          </label>
        </div>
        <div class="helper-grid">
          <div class="preview-tile">
            <strong>Текущий retrieval-запрос</strong>
            <div class="small-copy">${state.mode === 'live'
              ? `Текущий запрос: ${escapeHtml(state.knowledge.fetchedQuery || 'каталог')} · найдено результатов: ${state.knowledge.total}.`
              : 'В локальном режиме используется встроенный каталог плейбуков.'}</div>
          </div>
          <div class="preview-tile">
            <strong>Что получает оператор</strong>
            <div class="small-copy">Новые материалы сразу попадают в каталог, retrieval-пробу и диалоговый тест. Это тот же контур, который потом используется в triage и evidence.</div>
          </div>
          <div class="preview-tile">
            <strong>Состояние корпуса</strong>
            <div class="small-copy">${state.mode === 'live'
              ? `Документов: ${state.knowledgeStatus.document_count || 0} · чанков: ${state.knowledgeStatus.chunk_count || 0} · embeddings: ${state.knowledgeStatus.embedded_chunk_count || 0}/${state.knowledgeStatus.chunk_count || 0} (${state.knowledgeStatus.embedding_coverage_pct || 0}%).`
              : 'В локальном режиме этот блок не подключён к backend health.'}</div>
          </div>
          <div class="preview-tile">
            <strong>Состояние embeddings</strong>
            <div class="small-copy">${state.mode === 'live'
              ? `${runtimeState.label}. Модель: ${escapeHtml(state.knowledgeStatus.embedding_model || '—')}.`
              : 'В локальном режиме runtime-проверка embeddings не выполняется.'}</div>
          </div>
        </div>
      </div>

      ${state.mode === 'live' ? `
        <div class="form-grid">
          <section class="surface-panel">
            <div class="card-title-row">
              <div>
                <div class="card-title">Пополнение корпуса знаний</div>
                <div class="card-subtitle">Загрузка файлов, URL ingest и sync разрешённых открытых источников РФ без выхода из операторской консоли.</div>
              </div>
            </div>
            <div class="kb-grid">
              <form class="kb-card" id="knowledge-upload-form">
                <div class="article-header">
                  <div>
                    <div class="article-title">Загрузка файла</div>
                    <div class="article-meta">DOCX/PDF/TXT/MD и другие извлекаемые материалы</div>
                  </div>
                  ${statusPill('manual-upload', 'soft')}
                </div>
                <div class="field-grid" style="margin-top:16px;">
                  <div class="field full">
                    <label for="knowledge-upload-file">Файл</label>
                    <input id="knowledge-upload-file" type="file" required />
                  </div>
                  <div class="field">
                    <label for="knowledge-upload-title">Заголовок</label>
                    <div class="input-shell"><input id="knowledge-upload-title" type="text" placeholder="Если пусто, будет взято имя файла" /></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-upload-category">Категория</label>
                    <div class="select-shell"><select id="knowledge-upload-category">${optionList(categories, 'slug', 'title', 'Автокатегоризация')}</select></div>
                  </div>
                  <div class="field full">
                    <label for="knowledge-upload-summary">Краткое описание</label>
                    <div class="textarea-shell"><textarea id="knowledge-upload-summary" placeholder="Короткий контекст или назначение материала"></textarea></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-upload-tags">Теги</label>
                    <div class="input-shell"><input id="knowledge-upload-tags" type="text" placeholder="vpn, регламент, обучение" /></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-upload-visibility">Видимость</label>
                    <div class="select-shell"><select id="knowledge-upload-visibility">${renderVisibilityOptions('internal', 'Автовыбор')}</select></div>
                  </div>
                </div>
                <div class="section-actions" style="margin-top:16px;">
                  <button class="primary-button" type="submit" ${state.knowledgeAdmin.uploadBusy ? 'disabled' : ''}>${state.knowledgeAdmin.uploadBusy ? 'Индексирую...' : 'Загрузить и проиндексировать'}</button>
                </div>
              </form>

              <form class="kb-card" id="knowledge-url-form">
                <div class="article-header">
                  <div>
                    <div class="article-title">URL ingest</div>
                    <div class="article-meta">Открытые разрешённые источники правовых материалов</div>
                  </div>
                  ${statusPill('rf-law', 'accent')}
                </div>
                <div class="field-grid" style="margin-top:16px;">
                  <div class="field full">
                    <label for="knowledge-url">URL документа</label>
                    <div class="input-shell"><input id="knowledge-url" type="url" placeholder="https://publication.pravo.gov.ru/..." /></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-url-source">Источник</label>
                    <div class="select-shell"><select id="knowledge-url-source">${optionList(urlSources, 'slug', 'title', 'Автовыбор', defaultUrlSource)}</select></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-url-category">Категория</label>
                    <div class="select-shell"><select id="knowledge-url-category">${optionList(categories, 'slug', 'title', 'Автокатегоризация', 'rf-legal')}</select></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-url-visibility">Видимость</label>
                    <div class="select-shell"><select id="knowledge-url-visibility">${renderVisibilityOptions('public', 'Автовыбор')}</select></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-url-tags">Теги</label>
                    <div class="input-shell"><input id="knowledge-url-tags" type="text" placeholder="закон, фз, нормативка" /></div>
                  </div>
                </div>
                <div class="section-actions" style="margin-top:16px;">
                  <button class="primary-button" type="submit" ${state.knowledgeAdmin.urlBusy ? 'disabled' : ''}>${state.knowledgeAdmin.urlBusy ? 'Извлекаю...' : 'Загрузить по URL'}</button>
                </div>
              </form>

              <form class="kb-card" id="knowledge-sync-form">
                <div class="article-header">
                  <div>
                    <div class="article-title">Синхронизация источника</div>
                    <div class="article-meta">Batch discovery и обновление whitelisted источников</div>
                  </div>
                  ${statusPill(`${syncSources.length} источн.`, 'soft')}
                </div>
                <div class="field-grid" style="margin-top:16px;">
                  <div class="field full">
                    <label for="knowledge-sync-source">Источник</label>
                    <div class="select-shell"><select id="knowledge-sync-source">${optionList(syncSources, 'id', 'title', 'Выберите источник', state.knowledgeAdmin.syncSourceId)}</select></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-sync-discover-limit">Глубина discovery</label>
                    <div class="input-shell"><input id="knowledge-sync-discover-limit" type="number" min="1" max="20" value="6" /></div>
                  </div>
                  <div class="field">
                    <label for="knowledge-sync-max-documents">Лимит документов</label>
                    <div class="input-shell"><input id="knowledge-sync-max-documents" type="number" min="1" max="30" value="10" /></div>
                  </div>
                </div>
                <div class="section-actions" style="margin-top:16px;">
                  <button class="primary-button" type="submit" ${state.knowledgeAdmin.syncBusy ? 'disabled' : ''}>${state.knowledgeAdmin.syncBusy ? 'Синхронизирую...' : 'Запустить sync'}</button>
                </div>
              </form>
            </div>
          </section>

          <section class="surface-panel">
            <div class="card-title-row">
              <div>
                <div class="card-title">Диалоговый тест по материалам</div>
                <div class="card-subtitle">Проверка того, как загруженные документы будут участвовать в grounded-ответах. Использует те же source/category/visibility фильтры, что и каталог ниже.</div>
              </div>
              ${statusPill(dialogGrounding.label, dialogGrounding.tone)}
            </div>
            <form id="knowledge-dialog-form" class="preview-panel">
              <div class="field">
                <label for="knowledge-dialog-question">Вопрос оператора</label>
                <div class="textarea-shell"><textarea id="knowledge-dialog-question" placeholder="Например: какие шаги восстановления описаны в загруженном регламенте?">${escapeHtml(state.knowledgeDialog.question)}</textarea></div>
              </div>
              <div class="inline-badges">
                ${statusPill(ticketContextLabel, ticketContextEnabled ? 'accent' : 'soft')}
                ${state.knowledgeAdmin.sourceSlug ? statusPill(`source: ${escapeHtml(state.knowledgeAdmin.sourceSlug)}`, 'soft') : statusPill('source: все', 'soft')}
                ${state.knowledgeAdmin.categorySlug ? statusPill(`category: ${escapeHtml(state.knowledgeAdmin.categorySlug)}`, 'soft') : statusPill('category: все', 'soft')}
                ${statusPill(`visibility: ${escapeHtml(dialogVisibilityLabel)}`, 'soft')}
              </div>
              <div class="section-actions">
                <button class="primary-button" type="submit" ${state.knowledgeDialog.loading ? 'disabled' : ''}>${state.knowledgeDialog.loading ? 'Строю ответ...' : 'Проверить ответ'}</button>
              </div>
            </form>
            <div style="margin-top:18px;">
              ${state.knowledgeDialog.loading ? `
                <div class="empty-state">
                  <strong>Строю grounded-ответ...</strong>
                  <div class="small-copy">Подбираю фрагменты и собираю ответ по загруженным материалам.</div>
                </div>
              ` : state.knowledgeDialog.answer ? `
                <article class="kb-card">
                  <div class="article-header">
                    <div>
                      <div class="article-title">Ответ по knowledge-корпусу</div>
                      <div class="article-meta">Вопрос: ${escapeHtml(state.knowledgeDialog.submittedQuestion || state.knowledgeDialog.question)}</div>
                    </div>
                    ${answerSourceLabel ? statusPill(answerSourceLabel, 'soft') : ''}
                  </div>
                  <div class="card-subtitle" style="margin-top:14px;">${escapeHtml(state.knowledgeDialog.answer)}</div>
                  <div class="inline-badges" style="margin-top:14px;">
                    ${statusPill(`цитат: ${state.knowledgeDialog.citations.length}`, 'accent')}
                    ${statusPill(`retrieval: ${state.knowledgeDialog.total}`, 'soft')}
                  </div>
                  ${state.knowledgeDialog.citations.length ? `
                    <div class="preview-stack" style="margin-top:16px;">
                      ${state.knowledgeDialog.citations.map((item) => `
                        <div class="preview-tile">
                          <strong>${escapeHtml(item.title)}</strong>
                          <div class="small-copy">${escapeHtml(item.excerpt || '')}</div>
                        </div>
                      `).join('')}
                    </div>
                  ` : ''}
                </article>
              ` : `
                <div class="empty-state">
                  <strong>Тестер готов</strong>
                  <div class="small-copy">Задайте вопрос выше. Ответ будет собран по тем же материалам и фильтрам, которые видит retrieval.</div>
                </div>
              `}
            </div>
          </section>
        </div>

        <section class="surface-panel">
          <div class="queue-toolbar">
            <div>
              <div class="card-title">Каталог загруженных и синхронизированных материалов</div>
              <div class="card-subtitle">Понятное представление корпуса: источник, категория, видимость, объём индекса и ассоциативные связи.</div>
            </div>
            <div class="section-actions">
              ${statusPill(`Материалов: ${state.knowledgeAdmin.total}`, 'accent')}
              <button class="secondary-button small" data-action="refresh-knowledge-catalog">Обновить каталог</button>
            </div>
          </div>
          <div class="field-grid" style="margin-top:16px;">
            <div class="field">
              <label for="knowledge-doc-search">Поиск по каталогу</label>
              <div class="input-shell"><input id="knowledge-doc-search" type="search" value="${escapeHtml(state.knowledgeAdmin.query)}" placeholder="Заголовок, summary, doc id, текст" /></div>
            </div>
            <div class="field">
              <label for="knowledge-doc-source">Источник</label>
              <div class="select-shell"><select id="knowledge-doc-source">${optionList(sources, 'slug', 'title', 'Все источники', state.knowledgeAdmin.sourceSlug)}</select></div>
            </div>
            <div class="field">
              <label for="knowledge-doc-category">Категория</label>
              <div class="select-shell"><select id="knowledge-doc-category">${optionList(categories, 'slug', 'title', 'Все категории', state.knowledgeAdmin.categorySlug)}</select></div>
            </div>
            <div class="field">
              <label for="knowledge-doc-visibility">Видимость</label>
              <div class="select-shell"><select id="knowledge-doc-visibility">${renderVisibilityOptions(state.knowledgeAdmin.visibility, 'Все уровни доступа')}</select></div>
            </div>
          </div>
          <div class="kb-grid" style="margin-top:20px;">
            ${state.knowledgeAdmin.loading ? `<div class="empty-state"><strong>Обновляю каталог...</strong><div class="small-copy">Подтягиваю список документов и метаданные индекса.</div></div>` : ''}
            ${!state.knowledgeAdmin.loading && !documents.length ? `<div class="empty-state"><strong>Каталог пуст или фильтр слишком узкий</strong><div class="small-copy">Загрузите файл, выполните ingest по URL или ослабьте фильтры источника и категории.</div></div>` : ''}
            ${documents.map((doc) => `
              <article class="kb-card">
                <div class="article-header">
                  <div>
                    <div class="article-title">${escapeHtml(doc.title)}</div>
                    <div class="article-meta">${escapeHtml(doc.source_title || doc.source_slug || 'source')} · ${escapeHtml(doc.category_title || doc.category_slug || 'без категории')}</div>
                  </div>
                  ${statusPill(knowledgeVisibilityLabel(doc.visibility), doc.visibility === 'public' ? 'success' : 'soft')}
                </div>
                <div class="inline-badges" style="margin-top:12px;">
                  ${statusPill(knowledgeSourceKindLabel(doc.source_type), 'soft')}
                  ${statusPill(`чанков: ${doc.chunk_count || 0}`, 'accent')}
                  ${statusPill(`связей: ${doc.association_count || 0}`, 'soft')}
                </div>
                <div class="card-subtitle" style="margin-top:12px;">${escapeHtml(doc.summary || 'Краткое описание не задано.')}</div>
                <div class="article-tags" style="margin-top:12px;">
                  ${(doc.tags || []).slice(0, 4).map(softChip).join('')}
                  ${(doc.keywords || []).slice(0, 4).map(softChip).join('')}
                </div>
                <div class="small-copy" style="margin-top:12px;">Обновлён: ${escapeHtml(formatDate(doc.updated_at))}${doc.external_doc_id ? ` · doc id: ${escapeHtml(doc.external_doc_id)}` : ''}${doc.published_at ? ` · опубликован: ${escapeHtml(formatDate(doc.published_at, { year: 'numeric', month: 'short', day: 'numeric' }))}` : ''}</div>
                <div class="section-actions" style="margin-top:16px;">
                  <button
                    class="secondary-button small"
                    data-action="knowledge-document-test"
                    data-document-title="${escapeHtml(doc.title)}"
                    data-source-slug="${escapeHtml(doc.source_slug || '')}"
                    data-category-slug="${escapeHtml(doc.category_slug || '')}"
                  >
                    Проверить в диалоге
                  </button>
                  ${doc.external_url ? `<a class="ghost-button small" href="${escapeHtml(normalizeExternalUrl(doc.external_url))}" target="_blank" rel="noreferrer">Открыть источник</a>` : ''}
                </div>
              </article>
            `).join('')}
          </div>
        </section>
      ` : `
        <div class="empty-state">
          <strong>Live knowledge-admin недоступен</strong>
          <div class="small-copy">Пополнение корпуса, каталог материалов и диалоговый тест доступны только при подключённом backend.</div>
        </div>
      `}

      <div class="kb-grid">
        ${state.knowledge.loading ? `<div class="empty-state"><strong>Загружаю RAG-результаты...</strong><div class="small-copy">Подтягиваю playbook и citations для текущего контекста.</div></div>` : ''}
        ${!state.knowledge.loading && !articles.length ? `<div class="empty-state"><strong>Ничего не найдено</strong><div class="small-copy">Попробуйте уточнить запрос или вернуться к контексту текущего тикета.</div></div>` : ''}
        ${articles.slice(0, 6).map((article) => `
          <article class="kb-card">
            <div class="article-header">
              <div>
                <div class="article-title">${escapeHtml(article.title)}</div>
                <div class="article-meta">${state.mode === 'live' ? `${escapeHtml(article.source_type || 'плейбук')} · релевантность ${escapeHtml((Number(article.score || 0)).toFixed(2))}` : 'Карточка знаний для рабочего потока поддержки.'}</div>
              </div>
              ${statusPill(state.mode === 'live' ? grounding.label : 'Плейбук', state.mode === 'live' ? grounding.tone : 'soft')}
            </div>
            <div class="article-tags">${(article.tags || [article.source_type || 'плейбук']).map(softChip).join('')}</div>
            <div class="card-subtitle">${escapeHtml(article.summary || article.excerpt || '')}</div>
            <div class="inline-badges">
              ${statusPill(selected ? `тикет #${selected.id}` : 'каталог', 'accent')}
              ${statusPill(article.chunk_id ? `чанк #${article.chunk_id}` : 'seed-документ', 'success')}
            </div>
            ${article.excerpt ? `<div class="small-copy" style="margin-top:10px;">${escapeHtml(article.excerpt)}</div>` : ''}
          </article>
        `).join('')}
      </div>
    </section>
  `;
}

function renderTornadoChart(rank, title = 'Tornado — влияние параметров на SLA') {
  const items = (rank || []).slice(0, 8);
  if (!items.length) {
    return `<div class="small-copy">Tornado chart появится после sweep (sensitivity_rank с level_means).</div>`;
  }
  const maxDelta = Math.max(0.0001, ...items.map((i) => Number(i.delta || 0)));
  return `
    <div class="tornado-wrap">
      <div class="card-title">${escapeHtml(title)}</div>
      <div class="card-subtitle">Длина полосы = Δ метрики между уровнями параметра (worst ↔ best).</div>
      <div class="tornado-list" style="margin-top:12px;">
        ${items.map((item) => {
          const delta = Number(item.delta || 0);
          const width = Math.max(6, Math.round((delta / maxDelta) * 100));
          const low = item.low || (item.level_means || [])[0] || {};
          const high = item.high || (item.level_means || [])[(item.level_means || []).length - 1] || {};
          return `
            <div class="tornado-row">
              <div class="tornado-label">
                <strong>${escapeHtml(String(item.parameter))}</strong>
                <div class="small-copy">Δ=${delta.toFixed(4)} · low: ${escapeHtml(String(low.level ?? '—'))} · high: ${escapeHtml(String(high.level ?? '—'))}</div>
              </div>
              <div class="tornado-track"><div class="tornado-fill" style="width:${width}%"></div></div>
              <div class="tornado-value">${delta.toFixed(3)}</div>
            </div>
          `;
        }).join('')}
      </div>
    </div>
  `;
}

function renderDesTimeline(timeline) {
  const slots = timeline || [];
  if (!slots.length) {
    return `<div class="small-copy">DES timeline появится после sweep/run.</div>`;
  }
  const maxVal = Math.max(1, ...slots.flatMap((s) => [s.arrivals || 0, s.backlog || 0, (s.served_ai || 0) + (s.served_human || 0)]));
  return `
    <div class="des-timeline">
      <div class="card-title">DES timeline (слоты смены)</div>
      <div class="card-subtitle">Поступления · обслуживание (AI+human) · backlog — как на Scenario Lab mockup.</div>
      <div class="des-bars" style="margin-top:12px;">
        ${slots.map((s) => {
          const arrH = Math.round(((s.arrivals || 0) / maxVal) * 100);
          const srv = (s.served_ai || 0) + (s.served_human || 0);
          const srvH = Math.round((srv / maxVal) * 100);
          const bH = Math.round(((s.backlog || 0) / maxVal) * 100);
          return `
            <div class="des-slot" title="slot ${s.slot}: arr=${s.arrivals}, served=${srv}, backlog=${s.backlog}">
              <div class="des-col">
                <span class="des-bar arrivals" style="height:${arrH}%"></span>
                <span class="des-bar served" style="height:${srvH}%"></span>
                <span class="des-bar backlog" style="height:${bH}%"></span>
              </div>
              <div class="des-slot-label">t${s.slot}</div>
            </div>
          `;
        }).join('')}
      </div>
      <div class="legend" style="margin-top:10px;">
        <div class="legend-item"><span class="legend-swatch a"></span><span>Arrivals</span></div>
        <div class="legend-item"><span class="legend-swatch c"></span><span>Served</span></div>
        <div class="legend-item"><span class="legend-swatch d"></span><span>Backlog</span></div>
      </div>
    </div>
  `;
}

function renderSimulationPanel() {
  const sim = state.simulation || {};
  const data = sim.data || {};
  const rank = data.sensitivity_rank || [];
  const cells = (data.cells || []).slice(0, 12);
  return `
    <div class="surface-panel" style="margin-top:18px;">
      <div class="card-title-row">
        <div>
          <div class="card-title">Simulation Lab — имитационная модель потока заявок (DES)</div>
          <div class="card-subtitle">
            Макро-симуляция калибруется микро-экспериментом triage. Defense-grid: λ × triage_mode × planner_policy × perturbation → mean SLA ± CI95.
            Tornado chart + DES timeline — как в upgrade_spec (рис. 10–12).
          </div>
        </div>
        <div class="section-actions">
          ${sim.loading ? statusPill('Считаю…', 'accent') : sim.available ? statusPill(data.run_id || 'готово', 'success') : statusPill('Ещё не запускали', 'warn')}
          <button class="ghost-button" data-action="calibrate-simulation">Калибровать</button>
          <button class="primary-button" data-action="run-simulation-sweep">Запустить sweep</button>
          <a class="ghost-button" href="${api.exportSimulationUrl()}" target="_blank" rel="noopener">Export bundle</a>
        </div>
      </div>
      ${sim.error ? `<div class="status-pill danger" style="margin-top:10px;">${escapeHtml(sim.error)}</div>` : ''}
      <div class="lab-grid" style="margin-top:14px;">
        <div>${renderTornadoChart(rank)}</div>
        <div>${renderDesTimeline(data.timeline)}</div>
      </div>
      <div class="lab-grid" style="margin-top:14px;">
        <div>
          <div class="card-title">Sensitivity rank (влияние на SLA)</div>
          <div class="list-stack" style="margin-top:10px;">
            ${rank.length ? rank.map((item) => `
              <div class="research-row">
                <strong>${escapeHtml(item.parameter)}</strong>
                <div class="small-copy">ΔSLA ≈ ${Number(item.delta || 0).toFixed(4)} · уровней: ${item.levels || '—'}</div>
              </div>
            `).join('') : `<div class="small-copy">После sweep здесь появится ранжирование параметров.</div>`}
          </div>
        </div>
        <div>
          <div class="card-title">Ячейки сетки (фрагмент)</div>
          <div class="table-shell" style="margin-top:10px;">
            <table class="research-table">
              <thead>
                <tr>
                  <th>λ</th>
                  <th>Mode</th>
                  <th>Policy</th>
                  <th>Pert</th>
                  <th>SLA mean</th>
                  <th>CI95</th>
                  <th>Accuracy</th>
                </tr>
              </thead>
              <tbody>
                ${cells.length ? cells.map((cell) => {
                  const p = cell.params || {};
                  const sla = (cell.metrics || {}).sla_violation_rate || {};
                  const acc = (cell.metrics || {}).triage_accuracy || {};
                  return `
                    <tr>
                      <td>${p.arrival_multiplier ?? '—'}</td>
                      <td class="table-meta">${escapeHtml(String(p.triage_mode || ''))}</td>
                      <td class="table-meta">${escapeHtml(String(p.planner_policy || ''))}</td>
                      <td>${escapeHtml(String(p.perturbation_profile || ''))}</td>
                      <td>${Number(sla.mean || 0).toFixed(3)}</td>
                      <td class="table-meta">[${Number(sla.ci95_low || 0).toFixed(3)}; ${Number(sla.ci95_high || 0).toFixed(3)}]</td>
                      <td>${Math.round(Number(acc.mean || 0) * 100)}%</td>
                    </tr>
                  `;
                }).join('') : `<tr><td colspan="7" class="table-meta">Нет данных. Нажмите «Запустить sweep».</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderCorpusBrowser() {
  const c = state.corpus || {};
  const items = c.items || [];
  const summary = c.summary || {};
  const kinds = summary.kinds || {};
  const perts = summary.perturbations || {};
  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Synthetic Live Dataset</div>
          <h2 class="section-title">Браузер медиа-корпуса</h2>
          <p class="section-subtitle">Превью печатных сканов, рукописи, BSOD и голосовых WAV — как в upgrade_spec (рис. 13). Не абстрактный JSON, а ощущение реального потока.</p>
        </div>
        <div class="section-actions">
          ${c.loading ? statusPill('Загрузка…', 'accent') : c.available ? statusPill(`медиа: ${summary.total_media_files || 0}`, 'success') : statusPill('Корпус не найден', 'warn')}
          <button class="ghost-button" data-action="refresh-corpus">Обновить</button>
          <button class="ghost-button" data-route-jump="lab">AI Lab</button>
        </div>
      </div>

      <div class="surface-panel">
        <div class="form-grid compact-grid">
          <label class="field-block">
            <span>Поиск</span>
            <input id="corpus-q" type="search" value="${escapeHtml(c.q || '')}" placeholder="case_id, archetype, OCR…" />
          </label>
          <label class="field-block">
            <span>Perturbation</span>
            <select id="corpus-pert">
              <option value="">Все</option>
              ${Object.keys(perts).sort().map((p) => `<option value="${escapeHtml(p)}" ${c.perturbation === p ? 'selected' : ''}>${escapeHtml(p)} (${perts[p]})</option>`).join('')}
            </select>
          </label>
          <label class="field-block">
            <span>Media kind</span>
            <select id="corpus-kind">
              <option value="">Все</option>
              ${Object.keys(kinds).sort().map((k) => `<option value="${escapeHtml(k)}" ${c.kind === k ? 'selected' : ''}>${escapeHtml(k)} (${kinds[k]})</option>`).join('')}
            </select>
          </label>
          <label class="field-block">
            <span>Только с медиа</span>
            <select id="corpus-media-only">
              <option value="true" ${c.mediaOnly !== false ? 'selected' : ''}>Да</option>
              <option value="false" ${c.mediaOnly === false ? 'selected' : ''}>Нет</option>
            </select>
          </label>
        </div>
        <div class="caption-row" style="margin-top:12px;">
          <div class="small-copy">Показано: <strong>${items.length}</strong> из ${c.total || 0} · seed=${summary.seed ?? '—'} · coverage=${summary.media_coverage_pct ?? '—'}%</div>
          <button class="primary-button small" data-action="apply-corpus-filters">Применить фильтры</button>
        </div>
        ${c.error ? `<div class="status-pill danger" style="margin-top:10px;">${escapeHtml(c.error)}</div>` : ''}
      </div>

      <div class="corpus-grid" style="margin-top:18px;">
        ${!items.length ? `<div class="empty-state"><strong>Нет кейсов</strong><div class="small-copy">Соберите корпус: POST /api/research/synthetic-live/build (admin) или проверьте artifacts/synthetic_live_dataset.</div></div>` : ''}
        ${items.map((item) => {
          const files = item.media_files || [];
          const first = files[0] || {};
          const isAudio = String(first.kind || '').includes('voice') || String(first.mime || '').startsWith('audio');
          const isImage = String(first.mime || '').startsWith('image') || String(first.kind || '').includes('image') || String(first.kind || '').includes('screenshot') || String(first.kind || '').includes('receipt');
          return `
            <article class="corpus-card glass">
              <div class="corpus-preview">
                ${isImage && first.url ? `<img src="${escapeHtml(authMediaUrl(first.url))}" alt="${escapeHtml(item.case_id)}" loading="eager" />` : ''}
                ${isAudio && first.url ? `<audio controls preload="metadata" src="${escapeHtml(authMediaUrl(first.url))}"></audio>` : ''}
                ${!isImage && !isAudio ? `<div class="small-copy">${escapeHtml(first.kind || 'file')}</div>` : ''}
              </div>
              <div class="corpus-body">
                <div class="article-title">${escapeHtml(item.case_id)}</div>
                <div class="inline-badges" style="margin-top:8px;">
                  ${statusPill(item.perturbation_type || '—', 'soft')}
                  ${statusPill(item.archetype_key || '—', 'accent')}
                  ${files.map((f) => statusPill(f.kind || 'media', 'soft')).join('')}
                </div>
                <div class="article-meta" style="margin-top:8px;">${escapeHtml(item.period_date || '')} · ${escapeHtml((item.expected_triage || {}).category || '')} / ${escapeHtml((item.expected_triage || {}).priority || '')}</div>
                ${first.expected_ocr ? `<div class="small-copy" style="margin-top:8px;">OCR: ${escapeHtml(String(first.expected_ocr).slice(0, 160))}${String(first.expected_ocr).length > 160 ? '…' : ''}</div>` : ''}
              </div>
            </article>
          `;
        }).join('')}
      </div>
    </section>
  `;
}

function renderLab() {
  const research = state.research;
  const experimentRows = research.available
    ? Object.entries(research.metrics || {})
      .filter(([key, value]) => key !== 'perturbation_breakdown' && value && value.mode)
      .map(([, row]) => ({
        name: row.mode,
        speed: Number(row.time_to_triage_ms || 0),
        accuracy: Math.round(Number(row.category_accuracy || 0) * 100),
        routing: Math.round(Number(row.routing_accuracy || 0) * 100),
        note: `приоритет=${Math.round(Number(row.priority_accuracy || 0) * 100)}% · grounded=${Math.round(Number(row.grounded_coverage || 0) * 100)}% · external=${Math.round(Number(row.external_knowledge_rate || 0) * 100)}% · review=${Math.round(Number(row.review_rate || 0) * 100)}%`,
      }))
    : researchTemplate;
  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Исследовательский контур</div>
          <h2 class="section-title">AI-лаборатория: экран для экспериментальной части</h2>
          <p class="section-subtitle">Экран читает последний запуск исследования и показывает реальные сравнительные результаты baseline и гибридного режима.</p>
        </div>
        <div class="section-actions" style="display:flex;gap:8px;flex-wrap:wrap;">
          ${research.loading ? statusPill('Загружаю артефакты', 'accent') : research.available ? statusPill(`Датасет: ${research.summary?.dataset_size || 0}`, 'success') : statusPill('Артефакты ещё не созданы', 'warn')}
          <button class="ghost-button" data-action="run-research">${icon('spark', 'status-icon')} Запустить эксперимент</button>
          <a class="ghost-button" href="${api.exportDatasetUrl()}" target="_blank" rel="noopener">${icon('download', 'status-icon')} Выгрузить датасет</a>
          <a class="ghost-button" href="${api.exportTicketsUrl('csv')}" target="_blank" rel="noopener">${icon('download', 'status-icon')} Тикеты CSV</a>
          <a class="ghost-button" href="${api.exportResearchUrl()}" target="_blank" rel="noopener">${icon('download', 'status-icon')} Результаты JSON</a>
        </div>
      </div>

      <div class="lab-grid">
        <div class="surface-panel">
          <div class="card-title-row">
            <div>
              <div class="card-title">Результаты сравнительного эксперимента</div>
              <div class="card-subtitle">Четыре режима (rules, single-agent, multi-agent+verifier, hybrid+grounded) на синтетическом корпусе с perturbation-разрезом.</div>
            </div>
          </div>
          <div class="table-shell">
            <table class="research-table">
              <thead>
                <tr>
                  <th>Подход</th>
                  <th>Среднее время триажа</th>
                  <th>Точность категории</th>
                  <th>Точность маршрутизации</th>
                  <th>Примечание</th>
                </tr>
              </thead>
              <tbody>
                ${experimentRows.map((row) => `
                  <tr>
                    <td><strong>${row.name}</strong></td>
                    <td>${row.speed} мс</td>
                    <td>${row.accuracy}%</td>
                    <td>${row.routing}%</td>
                    <td class="table-meta">${row.note}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
          <div class="comparison-chart" style="margin-top:18px;">
            ${experimentRows.map((row) => `
              <div class="compare-row">
                <div><strong>${row.name}</strong></div>
                <div class="compare-track"><div class="compare-fill" style="width:${row.accuracy}%"></div></div>
                <div>${row.accuracy}%</div>
              </div>
            `).join('')}
          </div>
          <div style="margin-top:20px;">
            <div class="card-title">Heatmap perturbation × accuracy</div>
            <div class="card-subtitle">Устойчивость hybrid-режима к «грязным» входам (грамматика, RU/EN, OCR, голос, out-of-KB).</div>
            <div style="margin-top:12px;">${renderPerturbationHeatmap(research.metrics)}</div>
          </div>
        </div>

        <aside class="preview-panel">
          <div class="info-card">
            <div class="card-title">Параметры запуска</div>
            <div class="trace-stack" style="margin-top:14px;">
              ${research.available ? [
                ['Идентификатор запуска', research.summary?.run_id || '—'],
                ['Сформирован', research.summary?.generated_at || '—'],
                ['Снимок policy', `порог=${research.summary?.policy?.auto_accept_threshold ?? '—'} · мин.симв=${research.summary?.policy?.low_data_min_description_chars ?? '—'}`],
                ['Режимы', (research.summary?.modes || []).join(', ') || '—'],
              ].map(([title, copy], index) => `
                <div class="ai-trace-item">
                  <div class="caption-row">
                    <strong>${index + 1}. ${title}</strong>
                    ${statusPill(index === 2 ? 'Политика' : 'Артефакт', index === 2 ? 'warn' : 'accent')}
                  </div>
                  <div class="small-copy">${copy}</div>
                </div>
              `).join('') : `<div class="small-copy">После запуска \`python -m app.research.runner\` здесь появятся идентификатор запуска, снимок policy и режимы сравнения.</div>`}
            </div>
          </div>

          <div class="info-card">
            <div class="card-title">Как это помогает исследованию</div>
            <div class="list-stack" style="margin-top:14px;">
              <div class="research-row"><strong>Валидность</strong><div class="small-copy">Обе модели считаются на одном размеченном synthetic corpus и с одним снимком policy.</div></div>
              <div class="research-row"><strong>Новизна</strong><div class="small-copy">Grounded hybrid режим показывает не только триаж, но и покрытие knowledge evidence.</div></div>
              <div class="research-row"><strong>Внедрение</strong><div class="small-copy">Метрики и экран AI Lab можно приложить к акту опытной эксплуатации и научной главе.</div></div>
            </div>
          </div>
        </aside>
      </div>

      ${renderSimulationPanel()}

      <div class="surface-panel">
        <div class="card-title-row">
          <div>
            <div class="card-title">Последние кейсы из запуска исследования</div>
            <div class="card-subtitle">Срез последних строк из cases.csv для быстрой валидации результатов.</div>
          </div>
        </div>
        <div class="table-shell">
          <table class="research-table">
            <thead>
              <tr>
                <th>Кейс</th>
                <th>Режим</th>
                <th>Категория</th>
                <th>Приоритет</th>
                <th>Маршрутизация</th>
                <th>Опора</th>
              </tr>
            </thead>
            <tbody>
              ${(research.cases || []).slice(0, 8).map((row) => `
                <tr>
                  <td><strong>${escapeHtml(row.case_id || row.title || 'кейс')}</strong></td>
                  <td>${escapeHtml(row.mode || '—')}</td>
                  <td>${escapeHtml(row.predicted_category || '—')}</td>
                  <td>${escapeHtml(row.predicted_priority || '—')}</td>
                  <td>${escapeHtml(row.predicted_assigned_group || '—')}</td>
                  <td>${row.grounded === 'True' || row.grounded === true ? 'да' : 'нет'}</td>
                </tr>
              `).join('') || `<tr><td colspan="6"><div class="small-copy">Артефакты пока не найдены.</div></td></tr>`}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  `;
}

function renderAnalytics() {
  const stats = deriveStats(state.tickets);
  const deptMatrix = getDepartmentMatrix(state.tickets);
  const statusBars = [
    { label: 'Новый', value: stats.new },
    { label: 'Триаж выполнен', value: stats.triaged },
    { label: 'В работе', value: stats.in_progress },
    { label: 'Решён', value: stats.resolved + stats.closed },
  ];
  const maxStatus = Math.max(1, ...statusBars.map((row) => row.value));
  const researchModes = state.research?.available
    ? Object.entries(state.research.metrics || {})
      .filter(([key, value]) => key !== 'perturbation_breakdown' && value && value.mode)
      .map(([, row]) => ({
        name: row.mode,
        accuracy: Math.round(Number(row.category_accuracy || 0) * 100),
        routing: Math.round(Number(row.routing_accuracy || 0) * 100),
      }))
    : [];
  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Аналитика сервиса</div>
          <h2 class="section-title">Операционная и исследовательская аналитика</h2>
          <p class="section-subtitle">Этот экран подходит и для управленческой отчётности, и для экономической/научной части записки.</p>
        </div>
        <div class="section-actions" style="display:flex;gap:8px;flex-wrap:wrap;">
          ${statusPill(`Обновлено ${formatDate(state.lastUpdatedAt)}`, 'accent')}
          <a class="ghost-button" href="${api.exportTicketsUrl('csv')}" target="_blank" rel="noopener">Тикеты CSV</a>
          <a class="ghost-button" href="${api.exportResearchUrl()}" target="_blank" rel="noopener">Research JSON</a>
          <a class="ghost-button" href="${api.exportSimulationUrl()}" target="_blank" rel="noopener">Simulation export</a>
        </div>
      </div>

      <div class="analytics-grid">
        <div class="chart-card">
          <div class="card-title-row">
            <div>
              <div class="card-title">Распределение потока</div>
              <div class="card-subtitle">Быстрый график для операционного отчёта и материалов записки.</div>
            </div>
          </div>
          <div class="bar-chart">
            ${statusBars.map((row) => `
              <div class="bar-row">
                <div>${row.label}</div>
                <div class="bar-track"><div class="bar-fill" style="width:${Math.round((row.value / maxStatus) * 100)}%"></div></div>
                <div>${row.value}</div>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="chart-card">
          <div class="card-title-row">
            <div>
              <div class="card-title">Покрытие AI</div>
              <div class="card-subtitle">Подходит для обсуждения эффекта «до / после» с заказчиком и менеджерами.</div>
            </div>
          </div>
          <div class="donut-wrap">
              <div class="donut-chart" style="background:conic-gradient(var(--accent) 0 ${stats.ai_coverage}%, rgba(255,255,255,0.08) ${stats.ai_coverage}% 100%);">
              <div class="donut-inner">
                <div class="donut-value">${stats.ai_coverage}%</div>
                <div class="small-copy">покрытие</div>
              </div>
            </div>
            <div class="legend">
              <div class="legend-item"><span class="legend-swatch a"></span><span>Тикеты с сохранённым AI-триажем</span></div>
              <div class="legend-item"><span class="legend-swatch d"></span><span>Ручной / ожидающий триаж</span></div>
              <div class="legend-item"><span class="legend-swatch c"></span><span>Доля ручной проверки: ${stats.total ? Math.round((stats.needs_human_review / stats.total) * 100) : 0}%</span></div>
            </div>
          </div>
        </div>

        <div class="chart-card">
          <div class="card-title-row">
            <div>
              <div class="card-title">Матрица нагрузки подразделений</div>
              <div class="card-subtitle">Подходит как управленческий блок или скриншот-приложение к акту внедрения.</div>
            </div>
          </div>
          <div class="table-shell">
            <table class="matrix-table">
              <thead>
                <tr><th>Подразделение</th><th>Всего</th><th>Высокий риск</th><th>Новый</th><th>P1</th></tr>
              </thead>
              <tbody>
                ${deptMatrix.map((row) => `
                  <tr>
                    <td><strong>${escapeHtml(row.department)}</strong></td>
                    <td>${row.count}</td>
                    <td>${row.high}</td>
                    <td>${row.new}</td>
                    <td>${row.p1}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>

        <div class="chart-card">
          <div class="card-title-row">
            <div>
              <div class="card-title">Капсула исследовательских выводов</div>
              <div class="card-subtitle">Живые метрики research + simulation для научной главы.</div>
            </div>
          </div>
          <div class="preview-stack">
            <div class="preview-tile"><strong>Целевой эффект</strong><div class="small-copy">Снизить время до первого касания, поднять точность маршрутизации и удержать доверие оператора через контур верификатора.</div></div>
            <div class="preview-tile"><strong>Метрики research</strong><div class="small-copy">${researchModes.length ? researchModes.map((r) => `${r.name}: cat ${r.accuracy}% / route ${r.routing}%`).join(' · ') : 'Запустите AI Lab → «Запустить эксперимент».'}</div></div>
            <div class="preview-tile"><strong>Simulation</strong><div class="small-copy">${state.simulation?.available ? `run ${state.simulation.data?.run_id || '—'}; sensitivity: ${(state.simulation.data?.sensitivity_rank || []).slice(0, 2).map((s) => s.parameter).join(', ') || '—'}` : 'Запустите Simulation Lab sweep для CI95 по SLA.'}</div></div>
            <div class="preview-tile"><strong>Экономический эффект</strong><div class="small-copy">Снижение времени обработки первой линией и уменьшение повторных переадресаций — см. thesis_supplements/02_tables_12_17.</div></div>
          </div>
          ${researchModes.length ? `
            <div class="comparison-chart" style="margin-top:14px;">
              ${researchModes.map((row) => `
                <div class="compare-row">
                  <div><strong>${escapeHtml(row.name)}</strong></div>
                  <div class="compare-track"><div class="compare-fill" style="width:${row.accuracy}%"></div></div>
                  <div>${row.accuracy}%</div>
                </div>
              `).join('')}
            </div>
          ` : ''}
          <div style="margin-top:14px;">${renderPerturbationHeatmap(state.research?.metrics)}</div>
        </div>
      </div>
    </section>
  `;
}

function renderPolicyHistoryChanges(item) {
  const changes = Array.isArray(item.changes) ? item.changes : [];
  if (!changes.length) {
    return `<div class="small-copy">Изменений относительно предыдущей ревизии не зафиксировано.</div>`;
  }
  return changes.map((change) => {
    if (change.field === 'baseline') {
      return `<div class="small-copy"><strong>${escapeHtml(change.label || 'Базовая ревизия')}</strong>: ${escapeHtml(change.after_display || 'Начальное состояние policy')}</div>`;
    }
    if (Array.isArray(change.added) || Array.isArray(change.removed)) {
      const parts = [];
      if (Array.isArray(change.added) && change.added.length) parts.push(`+ ${escapeHtml(change.added.join(', '))}`);
      if (Array.isArray(change.removed) && change.removed.length) parts.push(`- ${escapeHtml(change.removed.join(', '))}`);
      return `<div class="small-copy"><strong>${escapeHtml(change.label || change.field || 'Изменение')}</strong>: ${parts.join(' · ') || escapeHtml(change.after_display || 'обновлено')}</div>`;
    }
    return `<div class="small-copy"><strong>${escapeHtml(change.label || change.field || 'Изменение')}</strong>: ${escapeHtml(String(change.before_display || '—'))} -> ${escapeHtml(String(change.after_display || '—'))}</div>`;
  }).join('');
}

function renderSettings() {
  const themeMarkup = themeOptions.map((theme) => `
    <button class="theme-option ${state.theme === theme.key ? 'active' : ''}" data-theme-select="${theme.key}">
      <div>
        <div class="theme-label">${theme.label}</div>
        <div class="theme-copy">${theme.description}</div>
      </div>
      <div class="theme-preview">
        ${theme.swatches.map((color) => `<span class="theme-swatch" style="background:${color};"></span>`).join('')}
      </div>
    </button>
  `).join('');
  const canEditPolicy = state.user?.role === 'admin';
  const policy = state.policy;
  const historyItems = state.policyHistory.items || [];

  return `
    <section>
      <div class="section-header">
        <div>
          <div class="eyebrow">Политики и параметры</div>
          <h2 class="section-title">Настройки операционного контура</h2>
          <p class="section-subtitle">Управление порогами уверенности, маршрутами эскалации и аудиторскими правилами в одном месте.</p>
        </div>
        <div class="section-actions">
          ${statusPill(canEditPolicy ? 'Изменение политики разрешено' : 'Только чтение для оператора', canEditPolicy ? 'success' : 'warn')}
        </div>
      </div>

      <div class="settings-grid">
        <div class="surface-panel">
          <div class="card-title-row">
            <div>
              <div class="card-title">Пороги и правила</div>
              <div class="card-subtitle">Предпросмотр и анализ используют эти значения как единую активную policy-запись.</div>
            </div>
          </div>
          <form id="policy-form" class="settings-stack">
            <div class="field">
              <label for="policy-threshold">Порог авто-принятия</label>
              <div class="input-shell"><input id="policy-threshold" data-policy-field="auto_accept_threshold" type="number" min="0.5" max="0.99" step="0.01" value="${escapeHtml(policy.auto_accept_threshold)}" ${canEditPolicy ? '' : 'disabled'} /></div>
              <div class="settings-copy">Если уверенность ниже, верификатор требует ручную проверку.</div>
            </div>
            <div class="field">
              <label for="policy-min-chars">Порог неполных данных</label>
              <div class="input-shell"><input id="policy-min-chars" data-policy-field="low_data_min_description_chars" type="number" min="10" max="500" step="1" value="${escapeHtml(policy.low_data_min_description_chars)}" ${canEditPolicy ? '' : 'disabled'} /></div>
              <div class="settings-copy">Если описание короче этого порога, предпросмотр и анализ поднимут флаг ручной проверки.</div>
            </div>
            <div class="field">
              <label for="policy-categories">Категории обязательной проверки</label>
              <div class="textarea-shell"><textarea id="policy-categories" data-policy-field="mandatory_review_categories" rows="3" ${canEditPolicy ? '' : 'disabled'}>${escapeHtml((policy.mandatory_review_categories || []).join(', '))}</textarea></div>
              <div class="settings-copy">Список через запятую. Например: Инцидент ИБ, Сетевая инфраструктура.</div>
            </div>
            <div class="field">
              <label for="policy-priorities">Приоритеты обязательной проверки</label>
              <div class="textarea-shell"><textarea id="policy-priorities" data-policy-field="mandatory_review_priorities" rows="3" ${canEditPolicy ? '' : 'disabled'}>${escapeHtml((policy.mandatory_review_priorities || []).join(', '))}</textarea></div>
              <div class="settings-copy">Список через запятую. Например: Критический, Высокий.</div>
            </div>
            ${canEditPolicy ? `<button class="primary-button" type="submit">${policy.saving ? 'Сохраняю...' : 'Сохранить политику'}</button>` : ''}
          </form>
          <div class="note-box" style="margin-top:18px;">Политика хранится в БД как единая активная запись и используется и в предпросмотре, и в анализе без расхождения правил.</div>
        </div>

        <div class="preview-panel">
          <div class="settings-card">
            <div class="card-title">Статус ИИ-контура</div>
            <div class="card-subtitle" style="margin-top:6px;">Для защиты: API OpenAI может быть недоступен — система работает в offline playbook-режиме.</div>
            <div class="list-stack" style="margin-top:14px;">
              <div class="audit-item"><strong>LLM</strong><div class="small-copy">${escapeHtml(state.llmStatus?.label || 'неизвестно')}</div></div>
              <div class="audit-item"><strong>RAG / knowledge</strong><div class="small-copy">${escapeHtml(String(state.knowledgeStatus?.grounding_mode || state.knowledgeStatus?.mode || '—'))} · chunks ${state.knowledgeStatus?.chunk_count ?? '—'}</div></div>
              <div class="audit-item"><strong>Пользовательские настройки</strong><div class="small-copy">Тема: ${escapeHtml(state.theme)} · вид очереди: ${escapeHtml(state.queueView)} · policy threshold: ${escapeHtml(String(policy.auto_accept_threshold))}</div></div>
            </div>
          </div>
          <div class="settings-card">
            <div class="card-title">Темы интерфейса (включая тёмные)</div>
            <div class="card-subtitle" style="margin-top:6px;">Slate Teal по умолчанию; тема сохраняется в localStorage — аргумент «есть пользовательские настройки».</div>
            <div class="theme-grid" style="margin-top:14px;">
              ${themeMarkup}
            </div>
          </div>
          <div class="settings-card">
            <div class="card-title">Внедрение и акт эксплуатации</div>
            <div class="list-stack" style="margin-top:14px;">
              <div class="audit-item"><strong>Площадка пилота</strong><div class="small-copy">Укажите подразделение или базу практики, где проходит пилот.</div></div>
              <div class="audit-item"><strong>Используемые функции</strong><div class="small-copy">Приём, триаж, подтверждение оператором, дашборд и аналитика уже достаточны для реального акта эксплуатации.</div></div>
              <div class="audit-item"><strong>Наблюдаемый эффект</strong><div class="small-copy">Фиксируйте экономию времени, прозрачность очереди и снижение повторной маршрутизации.</div></div>
            </div>
          </div>
          <div class="settings-card">
            <div class="card-title-row">
              <div>
                <div class="card-title">История политики и откаты</div>
                <div class="card-subtitle">Версии активной политики фиксируются в backend и могут быть откатены без ручного редактирования SQLite.</div>
              </div>
              ${statusPill(state.policyHistory.loading ? 'Обновляю' : `${historyItems.length} ревизий`, state.policyHistory.loading ? 'accent' : 'soft')}
            </div>
            <div class="list-stack" style="margin-top:14px;">
              ${historyItems.length ? historyItems.map((item) => `
                <div class="audit-item">
                  <div class="caption-row">
                    <strong>#${item.revision_id} · ${escapeHtml(item.action || 'обновление')}</strong>
                    <span class="inline-badges">
                      ${item.is_current ? statusPill('текущая', 'success') : ''}
                      ${statusPill(`порог ${item.auto_accept_threshold}`, 'accent')}
                      ${statusPill(`симв. ${item.low_data_min_description_chars}`, 'soft')}
                    </span>
                  </div>
                  <div class="small-copy">${escapeHtml(item.created_at || item.updated_at || '—')} · ${escapeHtml(item.created_by_name || item.updated_by_name || 'system')}</div>
                  <div class="small-copy">${escapeHtml(item.change_summary || 'Изменения не определены.')}</div>
                  <div class="list-stack" style="margin-top:10px;">
                    ${renderPolicyHistoryChanges(item)}
                  </div>
                  <div class="small-copy">Категории проверки: ${escapeHtml((item.mandatory_review_categories || []).join(', ') || 'нет')} · Приоритеты проверки: ${escapeHtml((item.mandatory_review_priorities || []).join(', ') || 'нет')}</div>
                  ${canEditPolicy && !item.is_current ? `<button class="ghost-button small" data-policy-rollback="${item.revision_id}" style="margin-top:10px;">Откат к этой ревизии</button>` : ''}
                </div>
              `).join('') : `<div class="small-copy">История политики ещё не загружена или пуста.</div>`}
            </div>
          </div>
          <div class="settings-card">
            <div class="card-title">Подсказка по плану развития</div>
            <div class="list-stack" style="margin-top:14px;">
              <div class="audit-item"><strong>Фаза 1</strong><div class="small-copy">Закрепить операторский контур, live-предпросмотр, вложения и активную политику как стабильный рабочий сценарий.</div></div>
              <div class="audit-item"><strong>Фаза 2</strong><div class="small-copy">Доработать UX отката, diff по политике и извлечение из PDF/office-вложений до полностью стабильного контура.</div></div>
              <div class="audit-item"><strong>Фаза 3</strong><div class="small-copy">Расширить RAG внешними источниками, управляемым reindex-процессом и эксплуатационной телеметрией качества.</div></div>
            </div>
          </div>
        </div>
      </div>

      ${canEditPolicy ? renderUserManagement() : ''}
    </section>
  `;
}

const USER_SORT_COLUMNS = [
  ['username', 'Логин'],
  ['full_name', 'Имя'],
  ['role', 'Роль'],
  ['created_at', 'Создан'],
];
const USER_ROLE_LABELS = { admin: 'Администратор', operator: 'Оператор', requester: 'Заявитель' };

function sortUsers(items, field, order) {
  if (!field) return items;
  const dir = order === 'desc' ? -1 : 1;
  const text = (value) => String(value || '').toLocaleLowerCase('ru').replaceAll('ё', 'е');
  const keyOf = (u) => {
    if (field === 'role') return text(USER_ROLE_LABELS[u.role] || u.role);
    if (field === 'created_at') return String(u.created_at || '');
    return text(u[field]);
  };
  return [...items].sort((a, b) => {
    const ka = keyOf(a);
    const kb = keyOf(b);
    const primary = field === 'created_at'
      ? (ka < kb ? -1 : ka > kb ? 1 : 0)
      : ka.localeCompare(kb, 'ru', { sensitivity: 'base', numeric: true });
    if (primary) return primary * dir;
    return text(a.username).localeCompare(text(b.username), 'ru', { numeric: true }) * dir;
  });
}

function renderUserSortHeader(field, label) {
  const users = state.users;
  const active = users.sortField === field;
  const arrow = active ? (users.sortOrder === 'desc' ? '▼' : '▲') : '↕';
  const ariaSort = active ? (users.sortOrder === 'desc' ? 'descending' : 'ascending') : 'none';
  const title = active && users.sortOrder === 'asc' ? 'Сортировать по убыванию' : 'Сортировать по возрастанию';
  return `<th aria-sort="${ariaSort}" style="text-align:left;padding:6px 8px;font-weight:600;white-space:nowrap;">
    <button type="button" data-user-sort="${field}" title="${title}"
      style="all:unset;cursor:pointer;display:inline-flex;align-items:center;gap:6px;${active ? 'color:var(--accent, inherit);' : ''}">
      ${label}<span aria-hidden="true" style="font-size:11px;${active ? '' : 'opacity:.45;'}">${arrow}</span>
    </button>
  </th>`;
}

function renderUserContour(u, operatorsById) {
  if (u.role === 'admin') return '<span style="color:var(--muted);">все контуры</span>';
  if (u.role === 'operator') {
    return u.is_total_operator
      ? '<span style="color:var(--muted);">все контуры (Total operator)</span>'
      : '<span style="color:var(--muted);">свой контур</span>';
  }
  const names = (u.operator_ids || []).map((id) => operatorsById.get(id)?.full_name).filter(Boolean);
  if (!names.length) return '<span style="color:var(--muted);">не назначены — доступны все службы</span>';
  return names.map((name) => statusPill(name, 'soft')).join(' ');
}

function renderUserManagement() {
  const users = state.users;
  const roleLabel = USER_ROLE_LABELS;
  const editingUser = users.editingId ? users.items.find((u) => u.id === users.editingId) : null;
  const operatorsById = new Map((users.serviceOperators || []).map((op) => [op.id, op]));
  const sortedUsers = sortUsers(users.items, users.sortField, users.sortOrder);

  const userRows = users.loading
    ? '<div class="small-copy">Загрузка...</div>'
    : users.error
      ? `<div class="small-copy" style="color:var(--danger)">${escapeHtml(users.error)}</div>`
      : users.items.length
        ? `<table id="users-table" style="width:100%;border-collapse:collapse;font-size:13px;">
            <thead>
              <tr style="border-bottom:1px solid var(--line);">
                ${USER_SORT_COLUMNS.map(([field, label]) => renderUserSortHeader(field, label)).join('')}
                <th style="text-align:left;padding:6px 8px;font-weight:600;">Сервисная поддержка</th>
                <th style="padding:6px 8px;"></th>
              </tr>
            </thead>
            <tbody>
              ${sortedUsers.map((u) => `
                <tr style="border-bottom:1px solid var(--line);">
                  <td style="padding:8px;">${escapeHtml(u.username)}</td>
                  <td style="padding:8px;">${escapeHtml(u.full_name)}</td>
                  <td style="padding:8px;">${escapeHtml(roleLabel[u.role] || u.role)}${u.is_total_operator ? ' ' + statusPill('Total', 'accent') : ''}</td>
                  <td style="padding:8px;color:var(--muted);">${escapeHtml((u.created_at || '').slice(0, 10))}</td>
                  <td style="padding:8px;max-width:340px;">${renderUserContour(u, operatorsById)}</td>
                  <td style="padding:8px;white-space:nowrap;">
                    <button class="ghost-button small" data-user-edit="${u.id}" style="margin-right:6px;">Изменить</button>
                    ${u.id !== state.user?.id ? `<button class="ghost-button small" data-user-delete="${u.id}" style="color:var(--danger);">Удалить</button>` : ''}
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>`
        : '<div class="small-copy">Пользователей пока нет.</div>';

  const formRole = editingUser?.role || 'requester';
  const boundIds = new Set(editingUser?.operator_ids || []);
  const operatorChoices = (users.serviceOperators || []).map((op) => `
          <label style="display:flex;align-items:center;gap:8px;font-weight:400;">
            <input type="checkbox" name="operator_ids" value="${op.id}" ${boundIds.has(op.id) ? 'checked' : ''} />
            <span>${escapeHtml(op.full_name)} <span style="color:var(--muted);">(${escapeHtml(op.username)})</span></span>
          </label>`).join('');

  const formTitle = editingUser ? `Редактировать: ${escapeHtml(editingUser.username)}` : 'Новый пользователь';
  const formHtml = users.formVisible ? `
    <form id="user-form" class="settings-stack" style="margin-top:16px;padding-top:16px;border-top:1px solid var(--line);">
      <div style="font-weight:700;margin-bottom:10px;">${formTitle}</div>
      <div class="field">
        <label for="user-username">Логин</label>
        <div class="input-shell"><input id="user-username" name="username" required minlength="3" maxlength="50" value="${escapeHtml(editingUser?.username || '')}" /></div>
      </div>
      <div class="field">
        <label for="user-fullname">Полное имя</label>
        <div class="input-shell"><input id="user-fullname" name="full_name" required minlength="2" maxlength="120" value="${escapeHtml(editingUser?.full_name || '')}" /></div>
      </div>
      <div class="field">
        <label for="user-role">Роль</label>
        <div class="input-shell">
          <select id="user-role" name="role">
            <option value="requester" ${formRole === 'requester' ? 'selected' : ''}>Заявитель</option>
            <option value="operator" ${formRole === 'operator' ? 'selected' : ''}>Оператор</option>
            <option value="admin" ${formRole === 'admin' ? 'selected' : ''}>Администратор</option>
          </select>
        </div>
      </div>
      <div class="field" id="user-total-wrap" style="${formRole === 'operator' ? '' : 'display:none;'}">
        <label style="display:flex;align-items:center;gap:8px;">
          <input type="checkbox" name="is_total_operator" ${editingUser?.is_total_operator ? 'checked' : ''} />
          <span>Total operator — видит заявки всех контуров</span>
        </label>
      </div>
      <div class="field" id="user-bindings-wrap" style="${formRole === 'requester' ? '' : 'display:none;'}">
        <label>Сервисная поддержка (назначенные операторы)</label>
        <div class="small-copy" style="margin-bottom:6px;">В кабинете заявителя в списке «Сервисная поддержка» будут только отмеченные службы. Если ничего не отмечено — доступны все службы.</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:6px 16px;">
          ${operatorChoices || '<div class="small-copy">Операторов сервисных служб пока нет.</div>'}
        </div>
      </div>
      <div class="field">
        <label for="user-password">${editingUser ? 'Новый пароль (оставьте пустым, чтобы не менять)' : 'Пароль'}</label>
        <div class="input-shell"><input id="user-password" name="password" type="password" ${editingUser ? '' : 'required'} minlength="6" maxlength="120" autocomplete="new-password" /></div>
      </div>
      <div id="user-form-error" style="color:var(--danger);font-size:13px;display:none;"></div>
      <div style="display:flex;gap:10px;margin-top:4px;">
        <button class="primary-button" type="submit">${editingUser ? 'Сохранить' : 'Создать'}</button>
        <button class="ghost-button" type="button" id="user-form-cancel">Отмена</button>
      </div>
    </form>
  ` : '';

  return `
    <div class="surface-panel" id="user-management" style="margin-top:24px;">
      <div class="card-title-row">
        <div>
          <div class="card-title">Управление пользователями</div>
          <div class="card-subtitle">Учётные записи, контуры сервисных служб и привязка заявителей к операторам. Нажмите на заголовок колонки для сортировки.</div>
        </div>
        <button class="primary-button small" id="user-add-btn" style="white-space:nowrap;">+ Добавить</button>
      </div>
      <div style="margin-top:14px;overflow-x:auto;">${userRows}</div>
      ${formHtml}
    </div>
  `;
}

function renderAuthRequired() {
  return `
    <section>
      <div class="surface-panel">
        <div class="section-header">
          <div>
            <div class="eyebrow">Требуется авторизация</div>
            <h2 class="section-title">Войдите в систему</h2>
            <p class="section-subtitle">Для работы с операторским контуром нужна активная сессия пользователя с ролью operator или admin.</p>
          </div>
        </div>
      </div>
    </section>
  `;
}

function renderApp() {
  const route = getRouteObject();
  setActiveNav(route.name === 'ticket' ? 'queue' : route.name);
  const container = document.getElementById('view-container');
  if (state.mode === 'live' && !state.user) {
    container.innerHTML = renderAuthRequired();
    return;
  }
  const selected = getSelectedTicket();
  let html = '';

  if (route.name === 'dashboard') html = renderDashboard();
  else if (route.name === 'queue') html = renderQueue();
  else if (route.name === 'create') html = renderCreate();
  else if (route.name === 'knowledge') html = renderKnowledge();
  else if (route.name === 'lab') html = renderLab();
  else if (route.name === 'corpus') html = renderCorpusBrowser();
  else if (route.name === 'analytics') html = renderAnalytics();
  else if (route.name === 'settings') html = renderSettings();
  else if (route.name === 'ticket') html = renderTicketDetail(selected);
  else html = renderDashboard();

  if (route.name !== 'queue') {
    html += renderConvertModal();
  }
  container.innerHTML = html;
  bindViewEvents();
  // Keep session theme on controls after every route re-render.
  syncThemeControls(state.theme || THEME_DEFAULT);
  // Hero orb lives outside #view-container — refresh live triage confidence always.
  updateHeroConfidence(state.tickets);
}

function bindViewEvents() {
  const queueSearch = document.getElementById('queue-search');
  if (queueSearch) {
    queueSearch.addEventListener('input', (event) => {
      const value = event.target.value;
      const cursor = event.target.selectionStart || value.length;
      state.quickSearch = value;
      renderApp();
      const next = document.getElementById('queue-search');
      if (next) {
        next.focus();
        next.setSelectionRange(cursor, cursor);
      }
    });
  }

  document.querySelectorAll('[data-adv-filter]').forEach((el) => {
    const key = el.dataset.advFilter;
    const handler = () => {
      state.advancedFilters[key] = el.value;
      renderApp();
    };
    el.addEventListener('change', handler);
    if (el.tagName === 'INPUT' && el.type === 'text') {
      el.addEventListener('input', handler);
    }
  });

  const convertForm = document.getElementById('convert-fields-form');
  if (convertForm) {
    convertForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      await applyConvertFields(true);
    });
  }

  const createForm = document.getElementById('create-form');
  if (createForm) {
    createForm.addEventListener('submit', handleCreateTicket);
  }

  const decisionForm = document.getElementById('decision-form');
  if (decisionForm) {
    decisionForm.addEventListener('submit', handleDecisionSubmit);
  }

  const commentForm = document.getElementById('comment-form');
  if (commentForm) {
    commentForm.addEventListener('submit', handleCommentSubmit);
  }

  const policyForm = document.getElementById('policy-form');
  if (policyForm) {
    policyForm.addEventListener('submit', handlePolicySubmit);
  }

  const userForm = document.getElementById('user-form');
  if (userForm) {
    userForm.addEventListener('submit', handleUserFormSubmit);
  }
  const userFormCancel = document.getElementById('user-form-cancel');
  if (userFormCancel) {
    userFormCancel.addEventListener('click', () => {
      state.users.formVisible = false;
      state.users.editingId = null;
      renderApp();
    });
  }

  const draftAttachments = document.getElementById('draft-attachments');
  if (draftAttachments) {
    draftAttachments.addEventListener('change', (event) => {
      state.draftFiles = Array.from(event.target.files || []);
      renderApp();
    });
  }

  const knowledgeSearch = document.getElementById('knowledge-search');
  if (knowledgeSearch) {
    knowledgeSearch.addEventListener('input', (event) => {
      const value = event.target.value;
      const cursor = event.target.selectionStart || value.length;
      state.knowledge.query = value;
      window.clearTimeout(state.knowledge.debounceId);
      state.knowledge.debounceId = window.setTimeout(async () => {
        try {
          await ensureKnowledgeLoaded(true);
        } catch (error) {
          console.error(error);
          toast('Knowledge search failed', 'Не удалось выполнить поиск по базе знаний.');
        }
        renderApp();
        const next = document.getElementById('knowledge-search');
        if (next) {
          next.focus();
          next.setSelectionRange(cursor, cursor);
        }
      }, 260);
    });
  }

  const knowledgeUploadForm = document.getElementById('knowledge-upload-form');
  if (knowledgeUploadForm) {
    knowledgeUploadForm.addEventListener('submit', handleKnowledgeUploadSubmit);
  }

  const knowledgeUrlForm = document.getElementById('knowledge-url-form');
  if (knowledgeUrlForm) {
    knowledgeUrlForm.addEventListener('submit', handleKnowledgeUrlSubmit);
  }

  const knowledgeSyncForm = document.getElementById('knowledge-sync-form');
  if (knowledgeSyncForm) {
    knowledgeSyncForm.addEventListener('submit', handleKnowledgeSyncSubmit);
  }

  const knowledgeDialogForm = document.getElementById('knowledge-dialog-form');
  if (knowledgeDialogForm) {
    knowledgeDialogForm.addEventListener('submit', handleKnowledgeDialogSubmit);
  }

  const knowledgeDialogQuestion = document.getElementById('knowledge-dialog-question');
  if (knowledgeDialogQuestion) {
    knowledgeDialogQuestion.addEventListener('input', (event) => {
      state.knowledgeDialog.question = event.target.value;
    });
  }

  const knowledgeDocSearch = document.getElementById('knowledge-doc-search');
  if (knowledgeDocSearch) {
    knowledgeDocSearch.addEventListener('input', (event) => {
      state.knowledgeAdmin.query = event.target.value;
      window.clearTimeout(state.knowledgeAdmin.debounceId);
      state.knowledgeAdmin.debounceId = window.setTimeout(async () => {
        try {
          await ensureKnowledgeAdminLoaded(true);
        } catch (error) {
          console.error(error);
          toast('Каталог не обновлён', 'Не удалось обновить список материалов.');
        }
        renderApp();
      }, 260);
    });
  }

  ['knowledge-doc-source', 'knowledge-doc-category', 'knowledge-doc-visibility'].forEach((id) => {
    const element = document.getElementById(id);
    if (!element) return;
    element.addEventListener('change', async (event) => {
      if (id === 'knowledge-doc-source') state.knowledgeAdmin.sourceSlug = event.target.value;
      if (id === 'knowledge-doc-category') state.knowledgeAdmin.categorySlug = event.target.value;
      if (id === 'knowledge-doc-visibility') state.knowledgeAdmin.visibility = event.target.value;
      try {
        await ensureKnowledgeAdminLoaded(true);
        await ensureKnowledgeLoaded(true);
      } catch (error) {
        console.error(error);
        toast('Фильтр не применён', 'Не удалось обновить knowledge-контур с новыми фильтрами.');
      }
      renderApp();
    });
  });
}

async function handleCreateTicket(event) {
  event.preventDefault();
  const payload = createPreviewPayload();

  if (!payload.title || payload.title.length < 3 || !payload.description || payload.description.length < 10 || !payload.reporter || !payload.department) {
    toast('Форма заполнена не полностью', 'Добавьте достаточно деталей для текущей backend-схемы и AI-предпросмотра.');
    return;
  }

  try {
    let created;
    if (state.mode === 'live') {
      created = normalizeTicket(await api.createTicket(payload));
      if (state.draftFiles.length) {
        let uploaded = 0;
        for (const file of state.draftFiles) {
          try {
            // eslint-disable-next-line no-await-in-loop
            await api.uploadAttachment(created.id, file);
            uploaded += 1;
          } catch (uploadError) {
            console.error(uploadError);
            toast('Часть вложений не загружена', `Файл ${file.name} не удалось прикрепить к тикету #${created.id}.`);
          }
        }
        if (uploaded) {
          toast('Вложения загружены', `К тикету #${created.id} прикреплено файлов: ${uploaded}.`);
        }
      }
      created = normalizeTicket(await api.getTicket(created.id));
      state.tickets.unshift(created);
    } else {
      created = normalizeTicket({
        id: state.tickets.length ? Math.max(...state.tickets.map((ticket) => ticket.id)) + 1 : 1,
        created_at: new Date().toISOString(),
        status: 'new',
        ...payload,
        attachments: state.draftFiles.map((file, index) => ({
          id: Date.now() + index,
          original_name: file.name,
          mime_type: file.type || 'application/octet-stream',
          size_bytes: file.size,
          created_at: new Date().toISOString(),
        })),
      });
      state.tickets.unshift(created);
    }
    state.draftFiles = [];
    localStorage.removeItem('helix-draft');
    state.draft = emptyDraft();
    state.preview = { ...state.preview, data: null, error: '', loading: false };
    state.selectedTicketId = created.id;
    recomputeStats();
    toast('Тикет создан', 'Инцидент зарегистрирован и открыт в детальной карточке.');
    if (state.mode === 'live') {
      await openTicket(created.id);
    } else {
      navigate(`ticket/${created.id}`);
    }
  } catch (error) {
    console.error(error);
    toast('Ошибка создания', 'Backend отклонил запрос. Проверьте доступность API и корректность полей.');
  }
}

async function handlePolicySubmit(event) {
  event.preventDefault();
  if (state.mode !== 'live' || state.user?.role !== 'admin') {
    toast('Недостаточно прав', 'Изменять активную политику может только администратор.');
    return;
  }

  try {
    state.policy = { ...state.policy, saving: true };
    renderApp();
    const payload = {
      auto_accept_threshold: Number(state.policy.auto_accept_threshold || 0.86),
      low_data_min_description_chars: Number(state.policy.low_data_min_description_chars || 30),
      mandatory_review_categories: state.policy.mandatory_review_categories || [],
      mandatory_review_priorities: state.policy.mandatory_review_priorities || [],
    };
    state.policy = {
      ...state.policy,
      ...await api.updateTriagePolicy(payload),
      saving: false,
      loaded: true,
    };
    await ensurePolicyHistoryLoaded(true);
    await requestDraftPreview();
    renderApp();
    toast('Политика сохранена', 'Предпросмотр и анализ используют обновлённые пороги и правила обязательной проверки.');
  } catch (error) {
    console.error(error);
    state.policy = { ...state.policy, saving: false };
    toast('Ошибка сохранения политики', error.message || 'Не удалось сохранить настройки triage-политики.');
  }
}

async function handlePolicyRollback(revisionId) {
  if (state.mode !== 'live' || state.user?.role !== 'admin') {
    toast('Недостаточно прав', 'Откат политики доступен только администратору.');
    return;
  }

  try {
    state.policy = { ...state.policy, saving: true };
    renderApp();
    state.policy = {
      ...state.policy,
      ...await api.rollbackTriagePolicy(revisionId),
      saving: false,
      loaded: true,
    };
    await ensurePolicyHistoryLoaded(true);
    await requestDraftPreview();
    renderApp();
    toast('Политика откатена', `Активная политика возвращена к ревизии #${revisionId}.`);
  } catch (error) {
    console.error(error);
    state.policy = { ...state.policy, saving: false };
    toast('Откат не удался', error.message || 'Не удалось откатить активную политику.');
  }
}

async function handleUserFormSubmit(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const errorEl = document.getElementById('user-form-error');

  const payload = {
    username: String(form.get('username') || '').trim(),
    full_name: String(form.get('full_name') || '').trim(),
    role: String(form.get('role') || 'requester'),
  };
  const password = String(form.get('password') || '').trim();
  if (password) payload.password = password;
  if (payload.role === 'operator') payload.is_total_operator = form.get('is_total_operator') === 'on';
  if (payload.role === 'requester') payload.operator_ids = form.getAll('operator_ids').map(Number).filter(Boolean);

  try {
    if (state.users.editingId) {
      const updated = await api.updateUser(state.users.editingId, payload);
      state.users.items = state.users.items.map((u) => u.id === updated.id ? updated : u);
      toast('Пользователь обновлён', `Учётная запись «${updated.username}» сохранена.`);
    } else {
      if (!password) {
        if (errorEl) { errorEl.textContent = 'Пароль обязателен при создании пользователя.'; errorEl.style.display = ''; }
        return;
      }
      const created = await api.createUser(payload);
      state.users.items = [...state.users.items, created];
      toast('Пользователь создан', `Учётная запись «${created.username}» добавлена.`);
    }
    state.users.formVisible = false;
    state.users.editingId = null;
    await ensureUsersLoaded(true);  // обновить привязки/флаги и список операторов сервисных служб
    state.serviceOperators.loaded = false;
    renderApp();
  } catch (error) {
    if (errorEl) { errorEl.textContent = error.message || 'Ошибка сохранения.'; errorEl.style.display = ''; }
  }
}

async function handleUserDelete(userId) {
  const user = state.users.items.find((u) => u.id === userId);
  if (!user) return;
  if (!window.confirm(`Удалить пользователя «${user.username}»? Это действие необратимо.`)) return;
  try {
    await api.deleteUser(userId);
    state.users.items = state.users.items.filter((u) => u.id !== userId);
    toast('Пользователь удалён', `Учётная запись «${user.username}» удалена.`);
    renderApp();
  } catch (error) {
    toast('Ошибка удаления', error.message || 'Не удалось удалить пользователя.');
  }
}

async function openConvertPanel(ticketId, attachmentId) {
  state.convert = {
    open: true,
    loading: true,
    applying: false,
    error: '',
    ticketId,
    attachmentId,
    data: null,
    fields: null,
  };
  renderApp();
  try {
    const data = await api.convertAttachment(ticketId, attachmentId);
    state.convert = {
      ...state.convert,
      loading: false,
      data,
      fields: { ...(data.fields || {}) },
    };
    // Refresh ticket so OCR/STT badge reflects operator-triggered extraction
    try {
      replaceTicket(normalizeTicket(await api.getTicket(ticketId)));
    } catch (_) {
      /* non-fatal: convert modal still usable */
    }
  } catch (error) {
    state.convert = {
      ...state.convert,
      loading: false,
      error: error.message || 'Не удалось преобразовать вложение',
    };
  }
  renderApp();
}

function readConvertFormFields() {
  const form = document.getElementById('convert-fields-form');
  if (!form) return { ...(state.convert.fields || {}) };
  const formData = new FormData(form);
  return {
    title: String(formData.get('title') || '').trim(),
    description: String(formData.get('description') || '').trim(),
    reporter: String(formData.get('reporter') || '').trim(),
    department: String(formData.get('department') || '').trim(),
    impacted_users: Number(formData.get('impacted_users') || 1),
    location: String(formData.get('location') || '').trim(),
    source_channel: state.convert.data?.fields?.source_channel || 'attachment',
  };
}

async function applyConvertFields(runAnalyze = true) {
  if (!state.convert.ticketId) return;
  state.convert.applying = true;
  state.convert.error = '';
  renderApp();
  try {
    const fields = readConvertFormFields();
    const result = await api.applyTicketFields(state.convert.ticketId, {
      ...fields,
      run_analyze: Boolean(runAnalyze),
    });
    if (result.ticket) {
      replaceTicket(normalizeTicket(result.ticket));
    } else {
      const detailed = normalizeTicket(await api.getTicket(state.convert.ticketId));
      replaceTicket(detailed);
    }
    state.convert = {
      open: false,
      loading: false,
      applying: false,
      error: '',
      ticketId: null,
      attachmentId: null,
      data: null,
      fields: null,
    };
    toast(
      runAnalyze ? 'Поля применены, AI запущен' : 'Поля заявки обновлены',
      'Шаблон из OCR/голоса сохранён. Проверьте рекомендацию и подтвердите решение.',
    );
    await openTicket(String(state.selectedTicketId || result.ticket?.id));
  } catch (error) {
    state.convert.applying = false;
    state.convert.error = error.message || 'Не удалось применить поля';
    renderApp();
    toast('Ошибка преобразования', state.convert.error);
  }
}

async function applyServerTicketFilters() {
  if (state.mode !== 'live') {
    renderApp();
    return;
  }
  try {
    const items = await api.getTickets(buildTicketQueryFilters());
    state.tickets = (items || []).map(normalizeTicket);
    recomputeStats();
    toast('Фильтры применены', `Сервер вернул ${state.tickets.length} заявок.`);
    renderApp();
  } catch (error) {
    toast('Ошибка фильтрации', error.message || 'Не удалось запросить /api/tickets');
  }
}

async function refreshLiveData() {
  try {
    await loadData();
    await ensureRouteTicketLoaded();
    await ensureKnowledgeLoaded(true);
    await ensureKnowledgeAdminLoaded(true);
    await ensureKnowledgeStatusLoaded(true);
    await ensurePolicyLoaded(true);
    await ensurePolicyHistoryLoaded(true);
    await ensureResearchLoaded(true);
    await ensureSimulationLoaded(true);
    await ensureUsersLoaded(true);
    await ensureServiceOperatorsLoaded(true);
    await ensureSimilarLoaded(true);
    await refreshLlmStatus();
    renderApp();
    toast('Данные обновлены', state.mode === 'live' ? 'Загружен актуальный срез API и базы знаний.' : 'Восстановлен локальный тестовый набор.');
  } catch (error) {
    console.error(error);
    toast('Обновление не выполнено', 'Не удалось перезагрузить набор данных.');
  }
}

async function handleKnowledgeReindex() {
  if (state.mode !== 'live') return;
  try {
    state.knowledgeStatus = { ...state.knowledgeStatus, busy: true };
    renderApp();
    const payload = await api.reindexKnowledge(false);
    state.knowledgeStatus = {
      ...state.knowledgeStatus,
      ...payload,
      loaded: true,
      busy: false,
    };
    await ensureKnowledgeLoaded(true);
    await ensureSimilarLoaded(true);
    renderApp();
    const updated = Number(payload.updated_count || 0);
    const runtimeAvailable = payload.runtime_embedding_available;
    toast(
      'Переиндексация завершена',
      runtimeAvailable === false
        ? `Сервис embeddings недоступен, контур продолжает работу в лексическом резервном режиме. Обновлено чанков: ${updated}.`
        : `Индекс знаний обновлён. Обновлено чанков: ${updated}.`
    );
  } catch (error) {
    console.error(error);
    state.knowledgeStatus = { ...state.knowledgeStatus, busy: false };
    toast('Переиндексация не удалась', 'Не удалось обновить embeddings базы знаний.');
  }
}

async function refreshKnowledgeWorkspace() {
  await Promise.all([
    ensureKnowledgeLoaded(true),
    ensureKnowledgeAdminLoaded(true),
    ensureKnowledgeStatusLoaded(true),
  ]);
  renderApp();
}

async function handleKnowledgeUploadSubmit(event) {
  event.preventDefault();
  if (state.mode !== 'live') return;

  const form = event.currentTarget;
  const file = form.querySelector('#knowledge-upload-file')?.files?.[0];
  if (!file) {
    toast('Нет файла', 'Выберите файл с извлекаемым текстом для пополнения базы знаний.');
    return;
  }

  const payload = {
    file,
    title: form.querySelector('#knowledge-upload-title')?.value?.trim() || undefined,
    summary: form.querySelector('#knowledge-upload-summary')?.value?.trim() || undefined,
    category_slug: form.querySelector('#knowledge-upload-category')?.value || undefined,
    visibility: form.querySelector('#knowledge-upload-visibility')?.value || 'internal',
    source_slug: 'manual-upload',
    tags: String(form.querySelector('#knowledge-upload-tags')?.value || '')
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean),
  };

  try {
    state.knowledgeAdmin = { ...state.knowledgeAdmin, uploadBusy: true };
    renderApp();
    const result = await api.uploadKnowledgeDocument(payload);
    form.reset();
    state.knowledgeAdmin = {
      ...state.knowledgeAdmin,
      uploadBusy: false,
      query: result.document?.title || state.knowledgeAdmin.query,
      sourceSlug: result.document?.source_slug || state.knowledgeAdmin.sourceSlug,
      categorySlug: result.document?.category_slug || state.knowledgeAdmin.categorySlug,
      visibility: result.document?.visibility || state.knowledgeAdmin.visibility,
    };
    await refreshKnowledgeWorkspace();
    toast(
      'Материал загружен',
      `Документ «${result.document?.title || file.name}» добавлен в корпус и готов к retrieval/диалогу.`
    );
  } catch (error) {
    console.error(error);
    state.knowledgeAdmin = { ...state.knowledgeAdmin, uploadBusy: false };
    renderApp();
    toast('Загрузка не выполнена', error.message || 'Не удалось проиндексировать загруженный материал.');
  }
}

async function handleKnowledgeUrlSubmit(event) {
  event.preventDefault();
  if (state.mode !== 'live') return;

  const form = event.currentTarget;
  const payload = {
    url: form.querySelector('#knowledge-url')?.value?.trim() || '',
    source_slug: form.querySelector('#knowledge-url-source')?.value || undefined,
    category_slug: form.querySelector('#knowledge-url-category')?.value || undefined,
    visibility: form.querySelector('#knowledge-url-visibility')?.value || 'public',
    tags: String(form.querySelector('#knowledge-url-tags')?.value || '')
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean),
  };
  if (!payload.url) {
    toast('URL не указан', 'Введите адрес разрешённого открытого источника для ingest.');
    return;
  }

  try {
    state.knowledgeAdmin = { ...state.knowledgeAdmin, urlBusy: true };
    renderApp();
    const result = await api.ingestKnowledgeUrl(payload);
    state.knowledgeAdmin = {
      ...state.knowledgeAdmin,
      urlBusy: false,
      query: result.document?.title || state.knowledgeAdmin.query,
      sourceSlug: result.document?.source_slug || state.knowledgeAdmin.sourceSlug,
      categorySlug: result.document?.category_slug || state.knowledgeAdmin.categorySlug,
      visibility: result.document?.visibility || state.knowledgeAdmin.visibility,
    };
    await refreshKnowledgeWorkspace();
    toast(
      'URL проиндексирован',
      `Материал из открытого источника добавлен: ${result.document?.title || payload.url}.`
    );
  } catch (error) {
    console.error(error);
    state.knowledgeAdmin = { ...state.knowledgeAdmin, urlBusy: false };
    renderApp();
    toast('URL ingest не выполнен', error.message || 'Не удалось извлечь и проиндексировать материал по URL.');
  }
}

async function handleKnowledgeSyncSubmit(event) {
  event.preventDefault();
  if (state.mode !== 'live') return;

  const form = event.currentTarget;
  const sourceId = form.querySelector('#knowledge-sync-source')?.value || state.knowledgeAdmin.syncSourceId;
  if (!sourceId) {
    toast('Источник не выбран', 'Выберите источник, который нужно синхронизировать.');
    return;
  }

  const payload = {
    discover_limit: Number(form.querySelector('#knowledge-sync-discover-limit')?.value || 6),
    max_documents: Number(form.querySelector('#knowledge-sync-max-documents')?.value || 10),
  };

  try {
    state.knowledgeAdmin = { ...state.knowledgeAdmin, syncBusy: true, syncSourceId: String(sourceId) };
    renderApp();
    const result = await api.syncKnowledgeSource(sourceId, payload);
    state.knowledgeAdmin = {
      ...state.knowledgeAdmin,
      syncBusy: false,
      sourceSlug: result.source?.slug || state.knowledgeAdmin.sourceSlug,
    };
    await refreshKnowledgeWorkspace();
    toast(
      'Источник синхронизирован',
      `Обработано URL: ${result.processed_urls?.length || 0}, изменено документов: ${result.documents_changed || 0}.`
    );
  } catch (error) {
    console.error(error);
    state.knowledgeAdmin = { ...state.knowledgeAdmin, syncBusy: false };
    renderApp();
    toast('Синхронизация не выполнена', error.message || 'Не удалось выполнить sync источника знаний.');
  }
}

async function handleKnowledgeDialogSubmit(event) {
  if (event) event.preventDefault();
  if (state.mode !== 'live') return;

  const selected = getSelectedTicket();
  const question = String(document.getElementById('knowledge-dialog-question')?.value || state.knowledgeDialog.question || '').trim();
  if (!question) {
    toast('Вопрос не указан', 'Введите вопрос для проверки загруженных материалов.');
    return;
  }

  state.knowledgeDialog = {
    ...state.knowledgeDialog,
    question,
    loading: true,
  };
  renderApp();

  try {
    const payload = await api.knowledgeDialog({
      question,
      ticket_id: state.knowledgeAdmin.useTicketContext ? selected?.id || undefined : undefined,
      source_slug: state.knowledgeAdmin.sourceSlug || undefined,
      category_slug: state.knowledgeAdmin.categorySlug || undefined,
      visibility: state.knowledgeAdmin.visibility || 'internal',
      limit: 6,
    });
    state.knowledgeDialog = {
      ...state.knowledgeDialog,
      loading: false,
      question,
      submittedQuestion: payload.question || question,
      answer: payload.answer || '',
      answer_source: payload.answer_source || '',
      citations: payload.citations || [],
      items: payload.items || [],
      total: Number(payload.total || 0),
      grounding_status: payload.grounding_status || 'no_context',
    };
    renderApp();
    toast('Диалоговый тест выполнен', `Подобрано фрагментов: ${payload.total || 0}.`);
  } catch (error) {
    console.error(error);
    state.knowledgeDialog = {
      ...state.knowledgeDialog,
      loading: false,
    };
    renderApp();
    toast('Диалоговый тест не выполнен', error.message || 'Не удалось построить grounded-ответ по базе знаний.');
  }
}

async function handleKnowledgeDocumentTest({ title, sourceSlug, categorySlug }) {
  state.knowledgeAdmin = {
    ...state.knowledgeAdmin,
    sourceSlug: sourceSlug || state.knowledgeAdmin.sourceSlug,
    categorySlug: categorySlug || state.knowledgeAdmin.categorySlug,
  };
  state.knowledgeDialog = {
    ...state.knowledgeDialog,
    question: `Что важно знать оператору по материалу «${title}»?`,
  };
  renderApp();
  await handleKnowledgeDialogSubmit();
}

async function handleRunAI(ticketId) {
  const ticket = state.tickets.find((item) => item.id === Number(ticketId));
  if (!ticket) return;

  try {
    if (state.mode === 'live') {
      const updated = normalizeTicket(await api.runAI(ticket.id));
      replaceTicket(updated);
    } else {
      const prediction = localIntelligence(ticket);
      replaceTicket(normalizeTicket({
        ...ticket,
        category: prediction.category,
        priority: prediction.priority,
        assigned_group: prediction.assigned_group,
        ai_confidence: prediction.confidence,
        ai_explanation: prediction.explanation,
        needs_human_review: prediction.needs_human_review,
      }));
    }
    recomputeStats();
    renderApp();
    toast('AI-триаж обновлён', 'Пакет рекомендации и grounded evidence пересчитан для выбранного тикета.');
  } catch (error) {
    console.error(error);
    toast('Ошибка AI-триажа', 'AI-endpoint недоступен или текущий тикет нельзя обновить.');
  }
}

async function handleRunAIAll() {
  const targets = state.tickets.filter((ticket) => !ticket.category || ticket.status === 'new');
  if (!targets.length) {
    toast('Пакетный триаж не требуется', 'У всех видимых тикетов уже есть сохранённые AI-рекомендации.');
    return;
  }
  for (const ticket of targets) {
    // eslint-disable-next-line no-await-in-loop
    await handleRunAI(ticket.id);
  }
  toast('Пакетный триаж завершён', `${targets.length} тикетов получили AI-рекомендации.`);
}

async function handleStatusChange(ticketId, status) {
  try {
    if (state.mode === 'live') {
      const updated = normalizeTicket(await api.setStatus(Number(ticketId), status));
      replaceTicket(updated);
    } else {
      const ticket = state.tickets.find((item) => item.id === Number(ticketId));
      if (!ticket) return;
      replaceTicket(normalizeTicket({ ...ticket, status }));
    }
    recomputeStats();
    renderApp();
    toast('Статус обновлён', `Тикет #${ticketId} переведён в состояние: ${routeTitle(status)}.`);
  } catch (error) {
    console.error(error);
    toast('Ошибка обновления статуса', 'Backend отклонил изменение статуса.');
  }
}

async function handleQuickAccept(ticketId) {
  const ticket = state.tickets.find((item) => item.id === Number(ticketId));
  if (!ticket) return;

  try {
    if (state.mode === 'live') {
      const updated = normalizeTicket(await api.applyDecision(ticket.id, {
        decision: 'accept',
        status: 'triaged',
        reason: 'Принято из линии верификатора',
      }));
      replaceTicket(updated);
    } else {
      const ai = aiState(ticket);
      replaceTicket(normalizeTicket({
        ...ticket,
        category: ai.category,
        priority: ai.priority,
        assigned_group: ai.assigned_group,
        next_step: ai.next_step,
        operator_decision: 'accepted',
        status: ticket.status === 'new' ? 'triaged' : ticket.status,
        updated_at: new Date().toISOString(),
      }));
    }
    recomputeStats();
    renderApp();
    toast('AI принят', 'Линия верификатора перевела тикет в подтверждённый триаж.');
  } catch (error) {
    console.error(error);
    toast('Не удалось принять AI', error.message || 'Не удалось принять AI-рекомендацию.');
  }
}

async function handleDecisionSubmit(event) {
  event.preventDefault();
  const ticketId = state.selectedTicketId;
  const ticket = state.tickets.find((item) => item.id === Number(ticketId));
  if (!ticket) return;

  const payload = {
    decision: document.getElementById('decision-mode').value,
    category: document.getElementById('decision-category').value.trim() || undefined,
    priority: document.getElementById('decision-priority').value.trim() || undefined,
    assigned_group: document.getElementById('decision-group').value.trim() || undefined,
    assignee: document.getElementById('decision-assignee').value.trim() || undefined,
    next_step: document.getElementById('decision-next-step').value.trim() || undefined,
    reason: document.getElementById('decision-reason').value.trim() || undefined,
    status: document.getElementById('decision-status').value || undefined,
  };

  try {
    if (state.mode === 'live') {
      const updated = normalizeTicket(await api.applyDecision(ticket.id, payload));
      replaceTicket(updated);
    } else {
      const decisionStatus = { accept: 'accepted', edit: 'edited', reject: 'rejected' }[payload.decision];
      const ai = aiState(ticket);
      const nextStatus = payload.status || (payload.decision !== 'reject' && ticket.status === 'new' ? 'triaged' : ticket.status);
      replaceTicket(normalizeTicket({
        ...ticket,
        status: nextStatus,
        category: payload.category || ai.category,
        priority: payload.priority || ai.priority,
        assigned_group: payload.assigned_group || ai.assigned_group,
        assignee: payload.assignee || ticket.assignee,
        next_step: payload.next_step || ai.next_step,
        operator_decision: decisionStatus,
        operator_decision_reason: payload.reason || null,
        updated_at: new Date().toISOString(),
      }));
    }
    recomputeStats();
    renderApp();
    toast('Решение сохранено', 'Подтверждение оператора зафиксировано в аудиторском следе тикета.');
  } catch (error) {
    console.error(error);
    toast('Ошибка сохранения решения', error.message || 'Не удалось сохранить решение оператора.');
  }
}

async function handleCommentSubmit(event) {
  event.preventDefault();
  const ticketId = state.selectedTicketId;
  const ticket = state.tickets.find((item) => item.id === Number(ticketId));
  const body = document.getElementById('comment-body').value.trim();
  if (!ticket || !body) {
    toast('Comment required', 'Write a short internal note before submitting.');
    return;
  }

  try {
    if (state.mode === 'live') {
      const updated = normalizeTicket(await api.addComment(ticket.id, { body, visibility: 'internal' }));
      replaceTicket(updated);
    } else {
      const now = new Date().toISOString();
      replaceTicket(normalizeTicket({
        ...ticket,
        comments: [
          {
            id: Date.now(),
            body,
            visibility: 'internal',
            created_at: now,
            author_name: 'Оператор',
            author_role: 'operator',
          },
          ...(ticket.comments || []),
        ],
        events: [
          {
            id: Date.now(),
            title: 'Добавлен внутренний комментарий',
            description: body,
            actor_name: 'Оператор',
            actor_role: 'operator',
            created_at: now,
          },
          ...(ticket.events || []),
        ],
      }));
    }
    renderApp();
    toast('Комментарий добавлен', 'Новая заметка оператора добавлена в историю тикета.');
  } catch (error) {
    console.error(error);
    toast('Comment failed', error.message || 'Could not add the internal comment.');
  }
}

function replaceTicket(updatedTicket) {
  const nextTicket = normalizeTicket(updatedTicket);
  const hasExisting = state.tickets.some((ticket) => ticket.id === nextTicket.id);
  state.tickets = hasExisting
    ? state.tickets.map((ticket) => ticket.id === nextTicket.id ? nextTicket : ticket)
    : [nextTicket, ...state.tickets];
}

async function ensureSimulationLoaded(force = false) {
  if (state.mode !== 'live') return;
  if (!force && state.simulation.loaded) return;
  try {
    const data = await api.getSimulationLatest();
    state.simulation = {
      loaded: true,
      loading: false,
      available: true,
      error: '',
      data,
    };
  } catch (_) {
    state.simulation = {
      ...state.simulation,
      loaded: true,
      loading: false,
      available: Boolean(state.simulation.data),
      error: '',
    };
  }
}

async function ensureCorpusLoaded(force = false) {
  if (state.mode !== 'live') return;
  const route = getRouteObject();
  if (route.name !== 'corpus' && !force) return;
  if (!force && state.corpus.loaded) return;
  state.corpus = { ...state.corpus, loading: true, error: '' };
  try {
    const payload = await api.getSyntheticLive({
      mediaOnly: state.corpus.mediaOnly !== false,
      perturbation: state.corpus.perturbation || undefined,
      kind: state.corpus.kind || undefined,
      q: state.corpus.q || undefined,
      limit: 36,
      offset: 0,
    });
    state.corpus = {
      ...state.corpus,
      loaded: true,
      loading: false,
      available: Boolean(payload.available),
      items: payload.items || [],
      total: payload.total || 0,
      summary: payload.summary || null,
      error: '',
    };
  } catch (error) {
    state.corpus = {
      ...state.corpus,
      loaded: true,
      loading: false,
      available: false,
      error: error.message || 'Не удалось загрузить synthetic corpus',
    };
  }
}

async function runSimulationSweepFromUi() {
  if (state.mode !== 'live') {
    toast('Нужен live API', 'Simulation Lab работает только с FastAPI.');
    return;
  }
  state.simulation = { ...state.simulation, loading: true, error: '' };
  renderApp();
  try {
    await api.calibrateSimulation().catch(() => null);
    const data = await api.runSimulationSweep({
      replications: 8,
      seed: 42,
      defense_grid: true,
    });
    state.simulation = {
      loaded: true,
      loading: false,
      available: true,
      error: '',
      data,
    };
    toast('Sweep завершён', `run_id=${data.run_id || '—'} · ячеек: ${data.grid_size || (data.cells || []).length}`);
  } catch (error) {
    state.simulation = {
      ...state.simulation,
      loading: false,
      error: error.message || 'Ошибка sweep',
    };
    toast('Simulation failed', state.simulation.error);
  }
  renderApp();
}

async function runResearchSuiteFromUi() {
  if (state.mode !== 'live') {
    toast('Только live-режим', 'Запуск эксперимента доступен при подключении к backend.');
    return;
  }
  try {
    toast('Эксперимент', 'Запускаю пакетное сравнение режимов на синтетическом датасете…');
    await api.runResearchSuite();
    await ensureResearchLoaded(true);
    renderApp();
    toast('Готово', 'Исследовательский прогон завершён. Метрики и выгрузки доступны на этой странице.');
  } catch (error) {
    toast('Ошибка эксперимента', error.message || 'Не удалось выполнить research run.');
  }
}

async function seedDemoDataset() {
  if (state.mode !== 'live') {
    state.tickets = buildMockTickets();
    recomputeStats();
    renderApp();
    toast('Тестовый набор загружен', 'Локальный режим заполнен рабочими примерами тикетов.');
    return;
  }

  try {
    const created = [];
    for (const sample of sampleSeedDataset) {
      // eslint-disable-next-line no-await-in-loop
      const ticket = await api.createTicket({
        title: sample.title,
        description: sample.description,
        reporter: sample.reporter,
        department: sample.department,
        impacted_users: sample.impacted_users,
      });
      created.push(normalizeTicket(ticket));
    }

    for (let index = 0; index < created.length; index += 1) {
      const sample = sampleSeedDataset[index];
      // eslint-disable-next-line no-await-in-loop
      const triaged = normalizeTicket(await api.runAI(created[index].id));
      replaceTicket(triaged);
      if (sample.status !== 'new') {
        // eslint-disable-next-line no-await-in-loop
        const updated = normalizeTicket(await api.setStatus(created[index].id, sample.status));
        replaceTicket(updated);
      }
    }

    await refreshLiveData();
    toast('Тестовый набор сформирован', 'Backend заполнен данными для полноценной проверки интерфейса.');
  } catch (error) {
    console.error(error);
    toast('Заполнение не выполнено', 'Часть endpoint может быть недоступна или в базе уже есть конфликтующие данные.');
  }
}

function toast(title, copy) {
  const layer = document.getElementById('toast-layer');
  const element = document.createElement('div');
  element.className = 'toast';
  element.innerHTML = `<div class="toast-title">${escapeHtml(title)}</div><div class="toast-copy">${escapeHtml(copy)}</div>`;
  layer.appendChild(element);
  setTimeout(() => {
    element.style.opacity = '0';
    element.style.transform = 'translateY(10px)';
  }, 3200);
  setTimeout(() => element.remove(), 3600);
}

function paletteCommands() {
  const routeCommands = navItems.map((item) => ({
    group: 'Экраны',
    title: item.title,
    copy: item.subtitle,
    icon: item.icon,
    run: item.externalUrl ? () => { window.location.href = item.externalUrl; } : () => navigate(item.key),
  }));
  const actionCommands = [
    { group: 'Действия', title: 'Сгенерировать тестовый набор', copy: 'Заполнить рабочую область базовыми тикетами для проверки сценариев.', icon: 'upload', run: seedDemoDataset },
    { group: 'Действия', title: 'Запустить AI по ожидающим тикетам', copy: 'Пакетный триаж для тикетов без сохранённого AI.', icon: 'spark', run: handleRunAIAll },
    { group: 'Действия', title: 'Открыть линию верификации', copy: 'Сразу перейти в очередь, которую контролирует верификатор.', icon: 'shield', run: () => { state.queueView = 'review'; state.queueFilter = 'review'; navigate('queue'); } },
    { group: 'Действия', title: 'Обновить данные', copy: 'Перезагрузить рабочий API или вернуть локальный тестовый набор.', icon: 'refresh', run: refreshLiveData },
  ];
  const ticketCommands = state.tickets.slice(0, 5).map((ticket) => ({
    group: 'Последние тикеты',
    title: `#${ticket.id} · ${ticket.title}`,
    copy: `${ticket.department} · ${routeTitle(ticket.status)}`,
    icon: 'queue',
    run: () => openTicket(ticket.id),
  }));
  return [...routeCommands, ...actionCommands, ...ticketCommands];
}

function renderPalette() {
  const query = state.commandQuery.trim().toLowerCase();
  const commands = paletteCommands().filter((cmd) => !query || `${cmd.title} ${cmd.copy}`.toLowerCase().includes(query));
  const groups = new Map();
  commands.forEach((cmd) => {
    const existing = groups.get(cmd.group) || [];
    existing.push(cmd);
    groups.set(cmd.group, existing);
  });
  const results = document.getElementById('palette-results');
  results.innerHTML = [...groups.entries()].map(([group, items]) => `
    <div>
      <div class="command-group-title">${group}</div>
      <div class="command-stack">
        ${items.map((item, index) => `
          <button class="command-item" data-command-index="${index}" data-command-group="${escapeHtml(group)}">
            <span class="command-item-main">
              <span class="command-icon-wrap">${icons[item.icon] || icons.spark}</span>
              <span>
                <strong>${escapeHtml(item.title)}</strong>
                <div class="command-item-copy">${escapeHtml(item.copy)}</div>
              </span>
            </span>
            ${icon('arrow', 'status-icon')}
          </button>
        `).join('')}
      </div>
    </div>
  `).join('');

  results.querySelectorAll('[data-command-index]').forEach((button) => {
    button.addEventListener('click', () => {
      const group = button.dataset.commandGroup;
      const index = Number(button.dataset.commandIndex);
      const command = groups.get(group)?.[index];
      if (command) {
        closePalette();
        command.run();
      }
    });
  });
}

function openPalette() {
  state.paletteOpen = true;
  document.body.classList.add('modal-open');
  document.getElementById('palette-backdrop').hidden = false;
  renderPalette();
  const input = document.getElementById('palette-input');
  input.value = state.commandQuery;
  setTimeout(() => input.focus(), 20);
}

function closePalette() {
  state.paletteOpen = false;
  state.commandQuery = '';
  document.body.classList.remove('modal-open');
  document.getElementById('palette-backdrop').hidden = true;
}

function toggleSidebar(open) {
  const sidebar = document.querySelector('.sidebar');
  const backdrop = document.getElementById('drawer-backdrop');
  sidebar.classList.toggle('open', open);
  backdrop.classList.toggle('active', open);
}

async function handleRouteChange() {
  try {
    await ensureRouteTicketLoaded();
    await ensureKnowledgeLoaded();
    await ensureKnowledgeAdminLoaded();
    await ensureKnowledgeStatusLoaded();
    await ensurePolicyLoaded();
    await ensurePolicyHistoryLoaded();
    await ensureResearchLoaded();
    await ensureCorpusLoaded();
    await ensureUsersLoaded();
    await ensureServiceOperatorsLoaded();
    await ensureSimilarLoaded();
    if (getRouteObject().name === 'create') {
      updateCreatePreviewRegion();
      scheduleDraftPreview();
    }
  } catch (error) {
    console.error(error);
    state.knowledge.loading = false;
    state.knowledgeAdmin.loading = false;
    state.knowledgeDialog.loading = false;
    state.similar.loading = false;
    state.corpus.loading = false;
    state.knowledgeStatus = { ...state.knowledgeStatus, busy: false };
    toast('Предупреждение синхронизации маршрута', 'Не удалось гидратировать карточку тикета или knowledge-контекст из backend.');
  }
  renderApp();
}

async function bootstrapLiveSession() {
  await loadData();
  await refreshLlmStatus();
  if (!window.location.hash) {
    window.location.hash = '#/dashboard';
  }
  await handleRouteChange();
}

async function handleAuthSubmit(event) {
  event.preventDefault();
  const username = String(document.getElementById('auth-username')?.value || '').trim();
  const password = String(document.getElementById('auth-password')?.value || '');
  if (!username || !password) {
    setAuthError('Введите логин и пароль.');
    return;
  }

  setAuthLoading(true);
  setAuthError('');
  try {
    await api.login({ username, password });
    if (!['operator', 'admin'].includes(String(state.user?.role || '').toLowerCase())) {
      await api.logout();
      setAuthOverlayVisible(true);
      setAuthError('Для операторской консоли требуется роль operator или admin.');
      setMode(true);
      renderApp();
      return;
    }
    setAuthOverlayVisible(false);
    setMode(true);
    await bootstrapLiveSession();
    toast('Вход выполнен', `Сессия активна: ${state.user.full_name} (${userRoleLabel(state.user.role)}).`);
  } catch (error) {
    console.error(error);
    setAuthOverlayVisible(true);
    setAuthError(error.message || 'Не удалось выполнить вход.');
  } finally {
    setAuthLoading(false);
  }
}

function setupStaticListeners() {
  document.getElementById('open-palette-button').addEventListener('click', openPalette);
  document.getElementById('command-trigger').addEventListener('click', openPalette);
  document.getElementById('close-palette-button').addEventListener('click', closePalette);
  document.getElementById('palette-backdrop').addEventListener('click', (event) => {
    if (event.target.id === 'palette-backdrop') closePalette();
  });
  const authForm = document.getElementById('auth-form');
  if (authForm) {
    authForm.addEventListener('submit', handleAuthSubmit);
  }
  const logoutButton = document.getElementById('logout-button');
  if (logoutButton) {
    logoutButton.addEventListener('click', async () => {
      await api.logout();
      setMode(state.mode === 'live');
      setAuthOverlayVisible(true);
      setAuthError('Сессия завершена. Выполните вход снова.');
      renderApp();
    });
  }
  document.getElementById('palette-input').addEventListener('input', (event) => {
    state.commandQuery = event.target.value;
    renderPalette();
  });
  document.getElementById('mobile-menu-toggle').addEventListener('click', () => toggleSidebar(true));
  document.getElementById('drawer-backdrop').addEventListener('click', () => toggleSidebar(false));

  const themeQuick = document.getElementById('theme-quick-select');
  if (themeQuick) {
    themeQuick.value = state.theme || THEME_DEFAULT;
    themeQuick.addEventListener('change', () => {
      applyTheme(themeQuick.value);
      syncThemeControls(state.theme);
    });
  }
  const themeMode = document.getElementById('theme-mode-toggle');
  if (themeMode) {
    themeMode.addEventListener('click', () => {
      toggleThemeMode();
    });
  }

  // Cross-tab: if another tab updates session preference, adopt it.
  window.addEventListener('storage', (event) => {
    if (event.key !== THEME_STORAGE_KEY || !event.newValue) return;
    if (event.newValue === state.theme) return;
    applyTheme(event.newValue);
  });

  document.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      openPalette();
    }
    if (event.key === 'Escape') {
      closePalette();
      toggleSidebar(false);
    }
  });

  document.addEventListener('click', async (event) => {
    const stop = event.target.closest('[data-stop-propagation="true"]');
    if (stop) event.stopPropagation();

    const navButton = event.target.closest('.nav-link');
    if (navButton) {
      if (navButton.dataset.externalUrl) {
        setActiveNav(navButton.dataset.route);
        window.location.href = navButton.dataset.externalUrl;
      } else {
        navigate(navButton.dataset.route);
      }
      toggleSidebar(false);
      return;
    }

    const routeJump = event.target.closest('[data-route-jump]');
    if (routeJump) {
      navigate(routeJump.dataset.routeJump);
      return;
    }

    const aiButton = event.target.closest('[data-ticket-ai]');
    if (aiButton) {
      const id = aiButton.dataset.ticketAi;
      await handleRunAI(id);
      return;
    }

    const statusButton = event.target.closest('[data-ticket-status]');
    if (statusButton) {
      const [id, status] = statusButton.dataset.ticketStatus.split(':');
      await handleStatusChange(id, status);
      return;
    }

    const quickAcceptButton = event.target.closest('[data-ticket-quick-accept]');
    if (quickAcceptButton) {
      await handleQuickAccept(quickAcceptButton.dataset.ticketQuickAccept);
      return;
    }

    const themeButton = event.target.closest('[data-theme-select]');
    if (themeButton) {
      applyTheme(themeButton.dataset.themeSelect);
      syncThemeControls(state.theme);
      return;
    }

    const rollbackButton = event.target.closest('[data-policy-rollback]');
    if (rollbackButton) {
      await handlePolicyRollback(Number(rollbackButton.dataset.policyRollback));
      return;
    }

    // User management buttons (admin only)
    const userSortButton = event.target.closest('[data-user-sort]');
    if (userSortButton) {
      const field = userSortButton.dataset.userSort;
      if (state.users.sortField === field) {
        state.users.sortOrder = state.users.sortOrder === 'asc' ? 'desc' : 'asc';
      } else {
        state.users.sortField = field;
        state.users.sortOrder = 'asc';
      }
      renderApp();
      return;
    }

    const userEditButton = event.target.closest('[data-user-edit]');
    if (userEditButton) {
      state.users.editingId = Number(userEditButton.dataset.userEdit);
      state.users.formVisible = true;
      renderApp();
      return;
    }

    const userDeleteButton = event.target.closest('[data-user-delete]');
    if (userDeleteButton) {
      await handleUserDelete(Number(userDeleteButton.dataset.userDelete));
      return;
    }

    const userAddBtn = event.target.closest('#user-add-btn');
    if (userAddBtn) {
      state.users.editingId = null;
      state.users.formVisible = true;
      renderApp();
      return;
    }

    const queueView = event.target.closest('[data-queue-view]');
    if (queueView) {
      state.queueView = queueView.dataset.queueView;
      localStorage.setItem('helix-queue-view', state.queueView);
      renderApp();
      return;
    }

    const queueFilter = event.target.closest('[data-queue-filter]');
    if (queueFilter) {
      state.queueFilter = queueFilter.dataset.queueFilter;
      renderApp();
      return;
    }

    const action = event.target.closest('[data-action]');
    if (action) {
      const type = action.dataset.action;
      if (type === 'refresh-data') await refreshLiveData();
      if (type === 'run-ai-all') await handleRunAIAll();
      if (type === 'seed-demo') await seedDemoDataset();
      if (type === 'run-research') await runResearchSuiteFromUi();
      if (type === 'run-simulation-sweep') await runSimulationSweepFromUi();
      if (type === 'calibrate-simulation') {
        try {
          const payload = await api.calibrateSimulation();
          toast('Калибровка готова', payload.source || 'calibration.json обновлён');
        } catch (error) {
          toast('Ошибка калибровки', error.message || 'calibrate failed');
        }
      }
      if (type === 'refresh-corpus') {
        await ensureCorpusLoaded(true);
        renderApp();
      }
      if (type === 'apply-corpus-filters') {
        state.corpus.q = document.getElementById('corpus-q')?.value || '';
        state.corpus.perturbation = document.getElementById('corpus-pert')?.value || '';
        state.corpus.kind = document.getElementById('corpus-kind')?.value || '';
        state.corpus.mediaOnly = (document.getElementById('corpus-media-only')?.value || 'true') === 'true';
        state.corpus.loaded = false;
        await ensureCorpusLoaded(true);
        renderApp();
      }
      if (type === 'reindex-knowledge') await handleKnowledgeReindex();
      if (type === 'toggle-knowledge-ticket-context') {
        state.knowledgeAdmin.useTicketContext = !state.knowledgeAdmin.useTicketContext;
        await ensureKnowledgeLoaded(true);
        renderApp();
      }
      if (type === 'refresh-knowledge-catalog') {
        await ensureKnowledgeAdminLoaded(true);
        renderApp();
      }
      if (type === 'knowledge-document-test') {
        await handleKnowledgeDocumentTest({
          title: action.dataset.documentTitle || 'Без названия',
          sourceSlug: action.dataset.sourceSlug || '',
          categorySlug: action.dataset.categorySlug || '',
        });
      }
      if (type === 'pick-attachments') {
        document.getElementById('draft-attachments')?.click();
      }
      if (type === 'reset-draft') {
        localStorage.removeItem('helix-draft');
        state.draft = emptyDraft();
        state.draftFiles = [];
        state.preview = { ...state.preview, data: null, error: '', loading: false };
        renderApp();
      }
      if (type === 'close-convert') {
        state.convert = { open: false, loading: false, applying: false, error: '', ticketId: null, attachmentId: null, data: null, fields: null };
        renderApp();
      }
      if (type === 'reset-filters') {
        resetAdvancedFilters();
        renderApp();
      }
      if (type === 'apply-server-filters') {
        await applyServerTicketFilters();
      }
      if (type === 'apply-convert-only') {
        await applyConvertFields(false);
      }
      return;
    }

    const convertBtn = event.target.closest('[data-convert-attachment]');
    if (convertBtn) {
      const [ticketId, attachmentId] = String(convertBtn.dataset.convertAttachment || '').split(':');
      await openConvertPanel(Number(ticketId), Number(attachmentId));
      return;
    }

    if (!stop) {
      const ticketOpen = event.target.closest('[data-ticket-open]');
      if (ticketOpen) {
        const id = ticketOpen.dataset.ticketOpen;
        await openTicket(id);
        return;
      }

      const knowledgeContext = event.target.closest('[data-knowledge-context]');
      if (knowledgeContext) {
        state.knowledge.query = '';
        state.knowledgeAdmin.useTicketContext = true;
        await ensureKnowledgeLoaded(true);
        renderApp();
      }
    }
  });

  document.addEventListener('input', (event) => {
    const field = event.target.closest('[data-draft-field]');
    if (field) {
      const key = field.dataset.draftField;
      state.draft[key] = key === 'impacted_users' ? Number(field.value || 1) : field.value;
      persistDraft();
      updateCreatePreviewRegion();
      scheduleDraftPreview();
    }

    const policyField = event.target.closest('[data-policy-field]');
    if (policyField) {
      const key = policyField.dataset.policyField;
      if (key === 'auto_accept_threshold') {
        state.policy.auto_accept_threshold = Number(policyField.value || 0.86);
      } else if (key === 'low_data_min_description_chars') {
        state.policy.low_data_min_description_chars = Number(policyField.value || 30);
      } else {
        state.policy[key] = String(policyField.value || '')
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean);
      }
    }
  });

  document.addEventListener('change', (event) => {
    if (event.target.id === 'user-role') {
      const role = event.target.value;
      const totalWrap = document.getElementById('user-total-wrap');
      const bindingsWrap = document.getElementById('user-bindings-wrap');
      if (totalWrap) totalWrap.style.display = role === 'operator' ? '' : 'none';
      if (bindingsWrap) bindingsWrap.style.display = role === 'requester' ? '' : 'none';
    }
    const field = event.target.closest('[data-draft-field]');
    if (field && event.target.tagName === 'SELECT') {
      const key = field.dataset.draftField;
      state.draft[key] = field.value;
      persistDraft();
      updateCreatePreviewRegion();
      scheduleDraftPreview();
    }
  });

  window.addEventListener('hashchange', () => {
    handleRouteChange();
  });
}

async function init() {
  // Seed session theme once (from sessionStorage or last preference), then keep for whole session.
  state.theme = readStoredTheme();
  applyTheme(state.theme);
  renderNav();
  setupStaticListeners();
  const live = await api.check();
  setMode(live);
  if (!live) {
    await loadData();
    if (!window.location.hash) {
      navigate('dashboard');
      return;
    }
    await handleRouteChange();
    return;
  }

  const hasSession = await api.ensureSession();
  if (!hasSession) {
    setAuthOverlayVisible(true);
    setAuthError('');
    renderApp();
    return;
  }
  await bootstrapLiveSession();
}

init().catch((error) => {
  console.error(error);
  setMode(false);
  loadData().then(() => {
    if (!window.location.hash) {
      navigate('dashboard');
      return;
    }
    handleRouteChange();
  });
  toast('Резервный режим', 'Система переключилась на локальные данные без подключения к API.');
});
















