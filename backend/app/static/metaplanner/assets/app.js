const AUTH_STORAGE_KEY = 'helix-auth-token';
const page = document.body.dataset.page || 'dashboard';

const state = {
  token: localStorage.getItem(AUTH_STORAGE_KEY) || '',
  user: null,
  config: null,
  configOverview: null,
  latest: null,
  preview: null,
  formConfig: null,
};

const pageRoot = document.getElementById('page-root');
const userChip = document.getElementById('user-chip');
const engineChip = document.getElementById('engine-chip');
const statusNode = document.getElementById('global-status');

const pageLabels = {
  dashboard: 'Обзор',
  designer: 'Конструктор',
  lab: 'Сценарная лаборатория',
};

function deepClone(value) {
  return JSON.parse(JSON.stringify(value));
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function formatNumber(value, digits = 1) {
  const number = Number(value ?? 0);
  return new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(number);
}

function formatCompact(value, digits = 0) {
  const number = Number(value ?? 0);
  return new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(number);
}

function formatDate(value) {
  if (!value) return 'не обновлялось';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

function riskTone(value) {
  return ['critical', 'high', 'medium', 'low'].includes(value) ? value : 'low';
}

function setStoredToken(token) {
  state.token = token || '';
  if (token) {
    localStorage.setItem(AUTH_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(AUTH_STORAGE_KEY);
  }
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
  const node = document.getElementById('auth-error');
  if (!node) return;
  if (!message) {
    node.hidden = true;
    node.textContent = '';
    return;
  }
  node.hidden = false;
  node.textContent = message;
}

function setAuthOverlayVisible(visible) {
  const backdrop = document.getElementById('auth-backdrop');
  if (!backdrop) return;
  backdrop.hidden = !visible;
  document.body.classList.toggle('modal-open', visible);
}

function setAuthLoading(loading) {
  const submit = document.getElementById('auth-submit');
  if (!submit) return;
  submit.disabled = loading;
  submit.textContent = loading ? 'Проверяю...' : 'Войти';
}


async function api(path, options = {}, attempt = 0) {
  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (state.token) {
    headers.set('Authorization', `Bearer ${state.token}`);
  }

  const response = await fetch(path, { ...options, headers });
  if (response.status === 401 && attempt === 0) {
    setAuthOverlayVisible(true);
    setAuthError('Сессия завершилась. Войдите повторно.');
    throw new Error('Сессия завершилась. Требуется повторный вход.');
  }

  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const payload = await response.json();
      if (payload.detail) {
        message = typeof payload.detail === 'string' ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch (_) {
      const text = await response.text();
      if (text) message = text;
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}

async function login(credentials) {
  const payload = await api('/api/auth/login', {
    method: 'POST',
    headers: { Authorization: '' },
    body: JSON.stringify(credentials),
  }, 1);
  setStoredToken(payload.token);
  state.user = payload.user;
  return payload.user;
}

async function logout() {
  if (!state.token) return;
  try {
    await api('/api/auth/logout', { method: 'POST' }, 1);
  } catch (_) {}
  state.user = null;
  setStoredToken('');
}

async function ensureAuth() {
  if (!state.token) {
    state.user = null;
    return false;
  }
  try {
    const payload = await api('/api/auth/me', { headers: {} }, 1);
    state.user = payload.user;
    return true;
  } catch (_) {
    setStoredToken('');
    state.user = null;
    return false;
  }
}

function showStatus(message, tone = 'info', sticky = false) {
  if (!statusNode) return;
  statusNode.hidden = false;
  statusNode.className = `global-status ${tone}`;
  statusNode.textContent = message;
  if (sticky) return;
  window.clearTimeout(showStatus.timer);
  showStatus.timer = window.setTimeout(() => {
    statusNode.hidden = true;
  }, 3600);
}
showStatus.timer = 0;

function highlightNav() {
  document.querySelectorAll('.nav-link').forEach((node) => {
    node.classList.toggle('active', node.dataset.nav === page);
  });
}

function refreshHeader() {
  if (userChip) {
    userChip.textContent = state.user ? `${state.user.full_name} · ${userRoleLabel(state.user.role)}` : 'не авторизован';
  }
  const logoutButton = document.getElementById('logout-button');
  if (logoutButton) {
    logoutButton.hidden = !state.user;
  }
  if (engineChip) {
    const overview = state.latest?.config_overview || state.configOverview;
    engineChip.textContent = overview
      ? `Hybrid BPSO · ${overview.particles}×${overview.iterations}`
      : 'Hybrid BPSO';
  }
}

function renderLoading(message = 'Загружаю MetaPlanner...') {
  pageRoot.innerHTML = `<section class="surface"><div class="loading-block">${escapeHtml(message)}</div></section>`;
}

function renderFatal(error) {
  pageRoot.innerHTML = `
    <section class="surface">
      <div class="error-state">
        <h2>MetaPlanner недоступен</h2>
        <p>${escapeHtml(error.message || 'Не удалось загрузить данные.')}</p>
      </div>
    </section>
  `;
}

function summaryCards(summary, operations, policy) {
  const cards = [
    {
      label: 'Риск SLA',
      value: `${formatNumber(summary.sla_viol_rate_pct, 2)}%`,
      meta: `уровень риска: ${summary.risk_level}`,
      tone: riskTone(summary.risk_level),
    },
    {
      label: 'Покрытие сервиса',
      value: `${formatNumber(summary.service_coverage_pct, 1)}%`,
      meta: `среднее ожидание ${formatNumber(summary.avg_wait, 1)} слота`,
      tone: 'low',
    },
    {
      label: 'Стоимость смены',
      value: formatNumber(summary.cost, 1),
      meta: `давление очереди ${formatNumber(summary.queue_pressure_index, 1)}`,
      tone: 'medium',
    },
    {
      label: 'Резервные слоты',
      value: formatCompact(policy.summary.reserve_slots, 0),
      meta: `${operations.stats.high_risk} заявок высокого/критического риска в живой очереди`,
      tone: operations.stats.high_risk ? 'high' : 'low',
    },
  ];

  return `
    <section class="stat-strip">
      ${cards.map((item) => `
        <article class="stat-card">
          <div class="metric-label">${escapeHtml(item.label)}</div>
          <span class="metric-tone ${escapeHtml(item.tone)}">${escapeHtml(item.meta)}</span>
          <div class="metric-value">${escapeHtml(item.value)}</div>
        </article>
      `).join('')}
    </section>
  `;
}

function renderPolicyMatrix(policy) {
  const template = `grid-template-columns: 180px repeat(${policy.slot_headers.length}, minmax(104px, 1fr));`;
  const toneClass = {
    ai: 'is-ai',
    human: 'is-human',
    risk: 'is-risk',
  };

  return `
    <div class="table-wrap">
      <div class="slot-matrix" style="${template}">
        <div class="slot-head"></div>
        ${policy.slot_headers.map((label) => `<div class="slot-head">${escapeHtml(label)}</div>`).join('')}
        ${policy.slot_rows.map((row) => `
          <div class="slot-row-label">${escapeHtml(row.label)}</div>
          ${row.cells.map((cell) => {
            const className = cell.active ? toneClass[row.tone] : 'is-muted';
            return `<div class="slot-cell ${className}">${escapeHtml(cell.label)}</div>`;
          }).join('')}
        `).join('')}
      </div>
    </div>
  `;
}

function renderScenarioTable(scenarios) {
  return `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>Сценарий</th>
            <th>Риск</th>
            <th>SLA</th>
            <th>Целевая функция</th>
          </tr>
        </thead>
        <tbody>
          ${scenarios.map((item) => `
            <tr>
              <td>${escapeHtml(item.scenario_id)}</td>
              <td><span class="pill ${escapeHtml(riskTone(item.risk_level))}">${escapeHtml(item.risk_level)}</span></td>
              <td>${escapeHtml(formatNumber(item.sla_viol_rate_pct, 2))}%</td>
              <td>${escapeHtml(formatNumber(item.objective, 1))}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function renderRiskList(operations) {
  if (!operations.top_risks.length) {
    return '<div class="empty-state">В очереди нет high/critical тикетов.</div>';
  }
  return `
    <div class="risk-list">
      ${operations.top_risks.map((item) => `
        <article class="risk-item">
          <header class="section-head">
            <h4>#${escapeHtml(item.id)} · ${escapeHtml(item.title)}</h4>
            <span class="pill ${escapeHtml(riskTone(item.risk_level))}">${escapeHtml(item.risk_level)}</span>
          </header>
          <p>${escapeHtml(item.next_step)}</p>
          <footer>
            <span class="pill">${escapeHtml(item.assigned_group)}</span>
            <span class="pill">${escapeHtml(item.status)}</span>
            <span class="pill">${escapeHtml(formatDate(item.updated_at))}</span>
          </footer>
        </article>
      `).join('')}
    </div>
  `;
}

function renderActions(actions) {
  return `
    <div class="action-list">
      ${actions.map((item) => `
        <article class="action-card ${escapeHtml(item.severity)}">
          <header class="section-head">
            <h4>${escapeHtml(item.title)}</h4>
            <span class="pill ${escapeHtml(riskTone(item.severity))}">${escapeHtml(item.severity)}</span>
          </header>
          <p>${escapeHtml(item.detail)}</p>
        </article>
      `).join('')}
    </div>
  `;
}

function renderNotes(payload) {
  const snippet = (payload.readable_plan || '').split('\n').slice(0, 16).join('\n');
  return `
    <section class="surface">
      <div class="section-head">
        <h3>Объяснимость и план</h3>
        <span class="pill">${escapeHtml(formatDate(payload.generated_at))}</span>
      </div>
      <div class="note-list">
        ${payload.explanations.map((item) => `<div class="insight-card">${escapeHtml(item)}</div>`).join('')}
      </div>
      <pre class="plan-snippet">${escapeHtml(snippet)}</pre>
    </section>
  `;
}

function renderDashboard() {
  const payload = state.latest;
  const { summary, operations, policy, scenario_metrics, actions, comparison } = payload;
  const hybrid = comparison.methods.find((item) => item.id === 'hybrid');
  const greedy = comparison.methods.find((item) => item.id === 'greedy');

  pageRoot.innerHTML = `
    <section class="hero-surface">
      <div class="hero-copy">
        <span class="eyebrow">Управляющий контур</span>
        <h1>Управление сменой и SLA в реальном времени.</h1>
        <p>MetaPlanner объединяет текущую очередь, robust BPSO и ручное подтверждение решений в одном управленческом контуре. Последний расчёт: ${escapeHtml(formatDate(payload.generated_at))}.</p>
        <div class="hero-meta">
          <span class="pill ${escapeHtml(riskTone(summary.risk_level))}">риск ${escapeHtml(summary.risk_level)}</span>
          <span class="pill">очередь ${escapeHtml(String(operations.stats.total))}</span>
          <span class="pill">источник ${escapeHtml(payload.source)}</span>
        </div>
        <div class="inline-actions">
          <button class="button" type="button" data-action="rerun-live">Пересчитать план</button>
          <a class="button secondary" href="/metaplanner/plan-designer">Открыть конструктор</a>
          <a class="button secondary" href="/metaplanner/scenario-lab">Открыть сценарную лабораторию</a>
        </div>
      </div>
      <div class="hero-metrics">
        <article class="metric-card">
          <div class="metric-label">Итоговая цель</div>
          <strong>${escapeHtml(formatNumber(summary.objective_total, 2))}</strong>
          <div class="metric-meta">баланс между SLA, стоимостью и риском</div>
        </article>
        <article class="metric-card">
          <div class="metric-label">Текущая очередь</div>
          <strong>${escapeHtml(String(operations.stats.total))}</strong>
          <div class="metric-meta">${escapeHtml(String(operations.stats.high_risk))} заявок высокого/критического риска</div>
        </article>
        <article class="metric-card">
          <div class="metric-label">Разница с Greedy</div>
          <strong>${escapeHtml(formatNumber(greedy.summary.objective_total - summary.objective_total, 2))}</strong>
          <div class="metric-meta">улучшение целевой функции относительно greedy</div>
        </article>
      </div>
    </section>

    ${summaryCards(summary, operations, policy)}

    <section class="content-grid">
      <article class="surface">
        <div class="section-head">
          <h2>Управляющая политика по слотам</h2>
          <span class="pill">AI-слоты ${escapeHtml(String(policy.summary.ai_slots))}</span>
        </div>
        <p class="section-note">Это не покадровое назначение тикетов, а policy-level каркас: где включается AI, куда ставится human allocation и когда поднимается reserve/overflow.</p>
        ${renderPolicyMatrix(policy)}
      </article>

      <div class="side-stack">
        <article class="surface">
          <div class="section-head">
            <h3>Сценарный риск</h3>
            <span class="pill">CVaR ${escapeHtml(formatNumber(summary.objective_cvar, 2))}</span>
          </div>
          ${renderScenarioTable(scenario_metrics)}
        </article>
        <article class="surface">
          <div class="section-head">
            <h3>Действия руководителя смены</h3>
          </div>
          ${renderActions(actions)}
        </article>
        <article class="surface">
          <div class="section-head">
            <h3>Живая очередь</h3>
            <span class="pill">нужно ревью ${escapeHtml(String(operations.stats.needs_review))}</span>
          </div>
          ${renderRiskList(operations)}
        </article>
      </div>
    </section>

    ${renderNotes(payload)}
  `;
}

function renderResourceCards(resourceRows) {
  return `
    <div class="resource-grid">
      ${resourceRows.map((row) => `
        <article class="resource-card">
          <header>
            <div>
              <h4>${escapeHtml(row.resource_name)}</h4>
              <div class="resource-meta">ёмкость ${escapeHtml(String(row.slot_capacity))} · стоимость ${escapeHtml(String(row.slot_cost))} · активных слотов ${escapeHtml(String(row.active_slots))}</div>
            </div>
            <span class="pill ${row.reserve_only ? 'medium' : 'low'}">${row.reserve_only ? 'резерв' : 'основа'}</span>
          </header>
          <div class="resource-slots">
            ${row.slots.map((slot) => `
              <span class="slot-chip ${slot.active ? 'active' : 'muted'}">
                ${escapeHtml(slot.slot_label)} · ${escapeHtml(slot.assigned_class_ids.join(', ') || 'выкл')}
              </span>
            `).join('')}
          </div>
        </article>
      `).join('')}
    </div>
  `;
}

function renderAIPolicyTable(aiPolicy) {
  return `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>Класс</th>
            <th>Режим</th>
            <th>Качество AI</th>
            <th>Ревью</th>
          </tr>
        </thead>
        <tbody>
          ${aiPolicy.map((item) => `
            <tr>
              <td>${escapeHtml(item.class_name)}</td>
              <td><span class="pill ${escapeHtml(item.mode === 'enabled' ? 'low' : item.mode === 'manual' ? 'high' : 'medium')}">${escapeHtml(item.mode_label)}</span></td>
              <td>${escapeHtml(formatNumber(item.ai_quality, 2))}</td>
              <td>${escapeHtml(String(item.review_share_pct))}%</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function renderPreviewPanel() {
  if (!state.preview) {
    return '<div class="empty-state">Запусти предварительный расчёт из конструктора. Здесь появятся дельты относительно текущего live-плана без сохранения.</div>';
  }

  const latest = state.latest.summary;
  const preview = state.preview.summary;
  const delta = {
    objective: preview.objective_total - latest.objective_total,
    sla: preview.sla_viol_rate_pct - latest.sla_viol_rate_pct,
    cost: preview.cost - latest.cost,
  };

  return `
    <div class="preview-grid">
      <article class="preview-card">
        <div class="preview-meta">Дельта цели</div>
        <strong>${escapeHtml(formatNumber(delta.objective, 2))}</strong>
      </article>
      <article class="preview-card">
        <div class="preview-meta">Дельта SLA</div>
        <strong>${escapeHtml(formatNumber(delta.sla, 2))} п.п.</strong>
      </article>
      <article class="preview-card">
        <div class="preview-meta">Дельта стоимости</div>
        <strong>${escapeHtml(formatNumber(delta.cost, 2))}</strong>
      </article>
      <div class="insight-card">Предварительный расчёт не сохранён. Для фиксации плана используй «Применить как действующую политику».</div>
    </div>
  `;
}

function formValue(name, fallback) {
  const form = document.getElementById('designer-form');
  if (!form) return fallback;
  const input = form.elements.namedItem(name);
  if (!input || input.value === '') return fallback;
  const number = Number(input.value);
  return Number.isFinite(number) ? number : fallback;
}

function buildConfigFromForm() {
  const current = deepClone(state.formConfig || state.latest?.config || state.config);
  current.weights.sla_viol = formValue('sla_viol', current.weights.sla_viol);
  current.weights.cost = formValue('cost', current.weights.cost);
  current.lambda_cvar = formValue('lambda_cvar', current.lambda_cvar);
  current.risk_alpha = formValue('risk_alpha', current.risk_alpha);
  current.reserve_capacity_bonus = formValue('reserve_capacity_bonus', current.reserve_capacity_bonus);
  current.overflow_capacity = formValue('overflow_capacity', current.overflow_capacity);
  current.bpso.particles = formValue('particles', current.bpso.particles);
  current.bpso.iterations = formValue('iterations', current.bpso.iterations);
  state.formConfig = deepClone(current);
  return current;
}

function setFormValues(config) {
  const form = document.getElementById('designer-form');
  if (!form) return;
  const mapping = {
    sla_viol: config.weights.sla_viol,
    cost: config.weights.cost,
    lambda_cvar: config.lambda_cvar,
    risk_alpha: config.risk_alpha,
    reserve_capacity_bonus: config.reserve_capacity_bonus,
    overflow_capacity: config.overflow_capacity,
    particles: config.bpso.particles,
    iterations: config.bpso.iterations,
  };
  Object.entries(mapping).forEach(([name, value]) => {
    const input = form.elements.namedItem(name);
    if (input) input.value = value;
  });
}

function applyPreset(name) {
  const next = buildConfigFromForm();
  if (name === 'balanced') {
    state.formConfig = deepClone(state.latest?.config || state.config);
  }
  if (name === 'sla-guard') {
    next.weights.sla_viol = Math.max(next.weights.sla_viol, 16);
    next.lambda_cvar = Math.max(next.lambda_cvar, 0.55);
    next.risk_alpha = Math.max(next.risk_alpha, 0.94);
    next.reserve_capacity_bonus = Math.max(next.reserve_capacity_bonus, 6);
    next.bpso.particles = Math.max(next.bpso.particles, 24);
    next.bpso.iterations = Math.max(next.bpso.iterations, 45);
    state.formConfig = next;
  }
  if (name === 'cost-saver') {
    next.weights.cost = Math.max(next.weights.cost, 1.4);
    next.weights.sla_viol = Math.min(next.weights.sla_viol, 10);
    next.lambda_cvar = Math.min(next.lambda_cvar, 0.28);
    next.risk_alpha = Math.min(next.risk_alpha, 0.88);
    next.reserve_capacity_bonus = Math.min(next.reserve_capacity_bonus, 2);
    next.bpso.particles = Math.max(14, Math.min(next.bpso.particles, 18));
    next.bpso.iterations = Math.max(20, Math.min(next.bpso.iterations, 28));
    state.formConfig = next;
  }
  setFormValues(state.formConfig);
}

function renderDesigner() {
  const activePayload = state.preview || state.latest;
  const summary = activePayload.summary;
  const config = state.formConfig || state.latest.config || state.config;

  pageRoot.innerHTML = `
    <section class="hero-surface">
      <div class="hero-copy">
        <span class="eyebrow">Ручное управление политикой</span>
        <h1>Конструктор policy-level плана.</h1>
        <p>Меняем только управленческие веса и риск-параметры. Руководитель остаётся в контуре и может объяснимо корректировать план без ручного микроменеджмента каждой заявки.</p>
        <div class="hero-meta">
          <span class="pill">слоты ${escapeHtml(String(activePayload.config_overview.slots))}</span>
          <span class="pill">ресурсы ${escapeHtml(String(activePayload.config_overview.resources))}</span>
          <span class="pill">сценарии ${escapeHtml(String(activePayload.config_overview.scenarios))}</span>
        </div>
      </div>
      <div class="hero-metrics">
        <article class="metric-card">
          <div class="metric-label">Текущая цель</div>
          <strong>${escapeHtml(formatNumber(state.latest.summary.objective_total, 2))}</strong>
          <div class="metric-meta">текущий базовый расчёт</div>
        </article>
        <article class="metric-card">
          <div class="metric-label">Состояние конструктора</div>
          <strong>${escapeHtml(state.preview ? 'preview' : 'live')}</strong>
          <div class="metric-meta">${state.preview ? 'изменения пока не сохранены' : 'редактируется последний сохранённый конфиг'}</div>
        </article>
      </div>
    </section>

    <section class="designer-grid">
      <article class="surface">
        <div class="section-head">
          <h2>Управляющие параметры</h2>
          <span class="pill">seed ${escapeHtml(String(config.bpso.seed))}</span>
        </div>
        <div class="preset-row">
          <button class="button secondary" type="button" data-preset="balanced">Баланс</button>
          <button class="button secondary" type="button" data-preset="sla-guard">SLA приоритет</button>
          <button class="button secondary" type="button" data-preset="cost-saver">Экономия затрат</button>
        </div>
        <div class="inline-actions">
          <button class="button" type="button" data-action="preview-plan">Предварительный расчёт</button>
          <button class="button secondary" type="button" data-action="apply-plan">Применить как действующую политику</button>
        </div>
        <form id="designer-form" class="form-grid">
          <label class="field"><span>Вес SLA</span><input type="number" step="0.1" name="sla_viol" value="${escapeHtml(String(config.weights.sla_viol))}"></label>
          <label class="field"><span>Вес стоимости</span><input type="number" step="0.1" name="cost" value="${escapeHtml(String(config.weights.cost))}"></label>
          <label class="field"><span>Лямбда CVaR</span><input type="number" step="0.01" name="lambda_cvar" value="${escapeHtml(String(config.lambda_cvar))}"></label>
          <label class="field"><span>Альфа риска</span><input type="number" step="0.01" name="risk_alpha" value="${escapeHtml(String(config.risk_alpha))}"></label>
          <label class="field"><span>Резервный бонус</span><input type="number" step="1" name="reserve_capacity_bonus" value="${escapeHtml(String(config.reserve_capacity_bonus))}"></label>
          <label class="field"><span>Лимит overflow</span><input type="number" step="1" name="overflow_capacity" value="${escapeHtml(String(config.overflow_capacity))}"></label>
          <label class="field"><span>Частицы</span><input type="number" step="1" name="particles" value="${escapeHtml(String(config.bpso.particles))}"></label>
          <label class="field"><span>Итерации</span><input type="number" step="1" name="iterations" value="${escapeHtml(String(config.bpso.iterations))}"></label>
        </form>
      </article>

      <article class="surface">
        <div class="section-head">
          <h2>Матрица ресурсов</h2>
          <span class="pill ${escapeHtml(riskTone(summary.risk_level))}">${escapeHtml(summary.risk_level)}</span>
        </div>
        <p class="section-note">Показывается активный сейчас вариант: либо preview, либо последний live-план.</p>
        ${renderResourceCards(activePayload.policy.resource_rows)}
      </article>
    </section>

    <section class="designer-grid">
      <article class="surface">
        <div class="section-head">
          <h3>Дельта предварительного расчёта</h3>
        </div>
        ${renderPreviewPanel()}
      </article>
      <article class="surface">
        <div class="section-head">
          <h3>Матрица AI-политики</h3>
        </div>
        ${renderAIPolicyTable(activePayload.policy.ai_policy)}
      </article>
    </section>
  `;
}

function renderMethodTable(methods) {
  return `
    <div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>Метод</th>
            <th>Целевая функция</th>
            <th>SLA</th>
            <th>Стоимость</th>
            <th>Когда полезен</th>
          </tr>
        </thead>
        <tbody>
          ${methods.map((item) => `
            <tr class="${item.id === 'hybrid' ? 'is-featured' : ''}">
              <td>${escapeHtml(item.label)}</td>
              <td>${escapeHtml(formatNumber(item.summary.objective_total, 2))}</td>
              <td>${escapeHtml(formatNumber(item.summary.sla_viol_rate_pct, 2))}%</td>
              <td>${escapeHtml(formatNumber(item.summary.cost, 1))}</td>
              <td>${escapeHtml(item.preferred_for)}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function renderScenarioGrid(rows) {
  return `
    <div class="scenario-grid">
      ${rows.map((scenario) => `
        <article class="scenario-card">
          <header>
            <div>
              <h4>${escapeHtml(scenario.scenario_id)}</h4>
              <div class="resource-meta">вероятность ${escapeHtml(formatNumber(scenario.probability, 2))}</div>
            </div>
            <span class="pill ${escapeHtml(riskTone(scenario.methods[0].risk_level))}">${escapeHtml(scenario.winner_method_label)}</span>
          </header>
          <div class="table-wrap">
            <table class="table">
              <thead>
                <tr>
                  <th>Метод</th>
                  <th>SLA</th>
                  <th>Стоимость</th>
                  <th>Obj</th>
                </tr>
              </thead>
              <tbody>
                ${scenario.methods.map((item) => `
                  <tr class="${item.method_id === 'hybrid' ? 'is-featured' : ''}">
                    <td>${escapeHtml(item.method_label)}</td>
                    <td>${escapeHtml(formatNumber(item.sla_viol_rate_pct, 2))}%</td>
                    <td>${escapeHtml(formatNumber(item.cost, 1))}</td>
                    <td>${escapeHtml(formatNumber(item.objective, 1))}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </article>
      `).join('')}
    </div>
  `;
}

function renderLab() {
  const comparison = state.latest.comparison;
  const hybrid = comparison.methods.find((item) => item.id === 'hybrid');
  const greedy = comparison.methods.find((item) => item.id === 'greedy');
  pageRoot.innerHTML = `
    <section class="hero-surface">
      <div class="hero-copy">
        <span class="eyebrow">Сравнение baseline и hybrid</span>
        <h1>Сценарная лаборатория для продуктового обоснования.</h1>
        <p>Здесь видно не просто лучший метод, а trade-off между SLA, стоимостью и хвостовым риском. Это рабочая точка для НИР и для разговора с заказчиком о ценности управляющего слоя.</p>
        <div class="hero-meta">
          <span class="pill ${escapeHtml(riskTone(hybrid.summary.risk_level))}">${escapeHtml(hybrid.label)}</span>
          <span class="pill">сгенерировано ${escapeHtml(formatDate(state.latest.generated_at))}</span>
        </div>
      </div>
      <div class="hero-metrics">
        <article class="metric-card">
          <div class="metric-label">Hybrid цель</div>
          <strong>${escapeHtml(formatNumber(hybrid.summary.objective_total, 2))}</strong>
          <div class="metric-meta">опорная точка для всех дельт</div>
        </article>
        <article class="metric-card">
          <div class="metric-label">Hybrid SLA</div>
          <strong>${escapeHtml(formatNumber(hybrid.summary.sla_viol_rate_pct, 2))}%</strong>
          <div class="metric-meta">взвешено по вероятностям сценариев</div>
        </article>
      </div>
    </section>

    <section class="lab-grid">
      <article class="surface">
        <div class="section-head">
          <h2>Сравнение методов</h2>
        </div>
        ${renderMethodTable(comparison.methods)}
      </article>
      <article class="surface">
        <div class="section-head">
          <h3>Выводы</h3>
        </div>
        <div class="note-list">
          ${comparison.insights.map((item) => `<div class="insight-card">${escapeHtml(item)}</div>`).join('')}
        </div>
      </article>
    </section>

    <section class="surface">
      <div class="section-head">
        <h3>Сценарный разбор</h3>
        <span class="pill">${escapeHtml(String(comparison.scenarios.length))} сценария</span>
      </div>
      ${renderScenarioGrid(comparison.scenarios)}
    </section>
  `;
}

function renderPage() {
  if (!state.latest) {
    renderLoading();
    return;
  }
  if (page === 'dashboard') renderDashboard();
  if (page === 'designer') renderDesigner();
  if (page === 'lab') renderLab();
}

async function refreshLatest(showMessage = true) {
  state.latest = await api('/api/metaplanner/latest');
  state.formConfig = deepClone(state.latest.config || state.config);
  refreshHeader();
  renderPage();
  if (showMessage) showStatus('MetaPlanner обновлён.', 'success');
}

async function rerunLive() {
  showStatus('Пересчитываю live-политику...', 'info', true);
  state.latest = await api('/api/metaplanner/run', {
    method: 'POST',
    body: JSON.stringify({ persist: true, config: state.latest?.config || state.config }),
  });
  state.preview = null;
  state.formConfig = deepClone(state.latest.config || state.config);
  refreshHeader();
  renderPage();
  showStatus('Live-план пересчитан и сохранён.', 'success');
}

async function previewPlan() {
  const config = buildConfigFromForm();
  showStatus('Собираю предварительный расчёт...', 'info', true);
  state.preview = await api('/api/metaplanner/run', {
    method: 'POST',
    body: JSON.stringify({ persist: false, config }),
  });
  renderDesigner();
  showStatus('Предварительный расчёт готов. Изменения пока не применены.', 'success');
}

async function applyPlan() {
  const config = buildConfigFromForm();
  showStatus('Применяю новую действующую политику...', 'info', true);
  state.latest = await api('/api/metaplanner/run', {
    method: 'POST',
    body: JSON.stringify({ persist: true, config }),
  });
  state.preview = null;
  state.formConfig = deepClone(state.latest.config);
  refreshHeader();
  renderDesigner();
  showStatus('Действующая политика обновлена.', 'success');
}

function bindInteractions() {
  document.addEventListener('click', async (event) => {
    const actionNode = event.target.closest('[data-action]');
    const presetNode = event.target.closest('[data-preset]');

    if (presetNode) {
      applyPreset(presetNode.dataset.preset);
      showStatus(`Профиль: ${presetNode.dataset.preset}`, 'info');
      return;
    }

    if (!actionNode) return;
    try {
      if (actionNode.dataset.action === 'rerun-live') {
        await rerunLive();
      }
      if (actionNode.dataset.action === 'preview-plan') {
        await previewPlan();
      }
      if (actionNode.dataset.action === 'apply-plan') {
        await applyPlan();
      }
    } catch (error) {
      showStatus(error.message || 'Операция не выполнена.', 'error', true);
    }
  });
}

async function init() {
  highlightNav();
  bindInteractions();
  const authForm = document.getElementById('auth-form');
  if (authForm) {
    authForm.addEventListener('submit', async (event) => {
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
        await login({ username, password });
        if (!['operator', 'admin'].includes(String(state.user?.role || '').toLowerCase())) {
          await logout();
          setAuthOverlayVisible(true);
          setAuthError('Требуется роль operator или admin.');
          refreshHeader();
          return;
        }
        setAuthOverlayVisible(false);
        refreshHeader();
        renderLoading('Загружаю управляющий контур...');
        const configPayload = await api('/api/metaplanner/config');
        state.config = configPayload.config;
        state.configOverview = configPayload.config_overview;
        state.latest = await api('/api/metaplanner/latest');
        state.formConfig = deepClone(state.latest.config || state.config);
        refreshHeader();
        renderPage();
        showStatus('Вход выполнен.', 'success');
      } catch (error) {
        setAuthOverlayVisible(true);
        setAuthError(error.message || 'Не удалось выполнить вход.');
      } finally {
        setAuthLoading(false);
      }
    });
  }
  const logoutButton = document.getElementById('logout-button');
  if (logoutButton) {
    logoutButton.addEventListener('click', async () => {
      await logout();
      refreshHeader();
      setAuthOverlayVisible(true);
      setAuthError('Сессия завершена. Войдите снова.');
    });
  }
  renderLoading('Загружаю управляющий контур...');
  try {
    const ok = await ensureAuth();
    if (!ok) {
      setAuthOverlayVisible(true);
      setAuthError('');
      refreshHeader();
      return;
    }
    const configPayload = await api('/api/metaplanner/config');
    state.config = configPayload.config;
    state.configOverview = configPayload.config_overview;
    state.latest = await api('/api/metaplanner/latest');
    state.formConfig = deepClone(state.latest.config || state.config);
    refreshHeader();
    renderPage();
  } catch (error) {
    renderFatal(error);
    showStatus(error.message || 'MetaPlanner недоступен.', 'error', true);
  }
}

void init();

