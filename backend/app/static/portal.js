/* Portal smoke: theme toggle + audio/image attachment accept; keep login/create flows intact. */
const PORTAL_AUTH_KEY = 'helix-portal-token';
const PORTAL_THEME_KEY = 'helix-portal-theme';
const PORTAL_FILE_ACCEPT = '.png,.jpg,.jpeg,.webp,.pdf,.wav,.mp3,.ogg,.m4a,.webm,.txt,image/*,audio/*,application/pdf,text/plain';

const state = {
  token: localStorage.getItem(PORTAL_AUTH_KEY) || '',
  user: null,
  tickets: [],
  selectedTicketId: null,
  loading: false,
  error: '',
  createSuccess: false,
  newTicketDraft: null,  // null = не сбрасывать, {} = очистить поля формы
  serviceOperators: [],  // «Сервисная поддержка»: операторы, доступные заявителю (контуры)
  serviceOperatorsRequired: false,
};

const app = document.getElementById('portal-app');

function getPortalTheme() {
  try {
    const theme = localStorage.getItem(PORTAL_THEME_KEY);
    return theme === 'dark' || theme === 'light' ? theme : 'light';
  } catch (_) {
    return 'light';
  }
}

function applyPortalTheme(theme) {
  const next = theme === 'dark' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-theme', next);
  try {
    localStorage.setItem(PORTAL_THEME_KEY, next);
  } catch (_) {}
  const label = document.getElementById('portal-theme-toggle-label');
  if (label) {
    label.textContent = next === 'dark' ? 'Светлая тема' : 'Тёмная тема';
  }
  const button = document.getElementById('portal-theme-toggle');
  if (button) {
    button.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
    button.setAttribute('aria-label', next === 'dark' ? 'Включить светлую тему' : 'Включить тёмную тему');
  }
}

function initPortalThemeToggle() {
  applyPortalTheme(getPortalTheme());
  const button = document.getElementById('portal-theme-toggle');
  if (!button || button.dataset.bound === '1') return;
  button.dataset.bound = '1';
  button.addEventListener('click', () => {
    applyPortalTheme(getPortalTheme() === 'dark' ? 'light' : 'dark');
  });
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function statusLabel(status) {
  const map = {
    new: 'Новая',
    triaged: 'В очереди',
    in_progress: 'В работе',
    resolved: 'Решена',
    closed: 'Закрыта',
  };
  return map[String(status || '').toLowerCase()] || 'Неизвестно';
}

function statusClass(status) {
  return ['resolved', 'closed'].includes(String(status || '').toLowerCase()) ? 'done' : 'open';
}

async function api(path, options = {}) {
  const headers = {
    ...(options.headers || {}),
  };
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  if (state.token) {
    headers.Authorization = `Bearer ${state.token}`;
  }
  const response = await fetch(path, {
    ...options,
    headers,
    body: options.body instanceof FormData ? options.body : options.body ? JSON.stringify(options.body) : undefined,
  });
  if (response.status === 401) {
    state.token = '';
    state.user = null;
    localStorage.removeItem(PORTAL_AUTH_KEY);
    render();
    throw new Error('Сессия истекла. Выполните вход снова.');
  }
  if (!response.ok) {
    let detail = 'Ошибка запроса';
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return response.json();
  }
  return response.blob();
}

async function bootstrap() {
  if (!state.token) {
    render();
    return;
  }
  try {
    const me = await api('/api/auth/me');
    state.user = me.user;
    await Promise.all([loadServiceOperators(), loadTickets()]);
  } catch (error) {
    state.error = error.message;
  }
  render();
}

async function loadServiceOperators() {
  try {
    const payload = await api('/api/service-operators');
    state.serviceOperators = Array.isArray(payload?.items) ? payload.items : [];
    state.serviceOperatorsRequired = Boolean(payload?.required);
  } catch (_) {
    state.serviceOperators = [];
    state.serviceOperatorsRequired = false;
  }
}

function renderServiceOperatorField() {
  const items = state.serviceOperators || [];
  const selected = String(state.newTicketDraft?.service_operator_id ?? (items.length === 1 ? items[0].id : ''));
  const options = items.map((op) => `<option value="${op.id}" ${String(op.id) === selected ? 'selected' : ''}>${escapeHtml(op.full_name)}</option>`).join('');
  const required = state.serviceOperatorsRequired && items.length;
  return `
    <div class="field">
      <label for="service-operator-select">Сервисная поддержка</label>
      <select id="service-operator-select" name="service_operator_id" ${required ? 'required' : ''} ${items.length ? '' : 'disabled'}>
        <option value="" ${selected ? '' : 'selected'} ${required ? 'disabled' : ''}>${items.length ? 'Выберите сервисную поддержку' : 'Сервисные службы не назначены'}</option>
        ${options}
      </select>
      <div class="muted" style="margin-top:6px;font-size:12px;">Заявка поступит только оператору выбранной сервисной поддержки.</div>
    </div>`;
}

async function loadTickets() {
  state.loading = true;
  render();
  try {
    const tickets = await api('/api/tickets');
    state.tickets = Array.isArray(tickets) ? tickets : [];
    if (!state.selectedTicketId && state.tickets[0]) {
      state.selectedTicketId = state.tickets[0].id;
    }
    if (state.selectedTicketId) {
      await loadTicketDetail(state.selectedTicketId);
    }
    state.error = '';
  } finally {
    state.loading = false;
  }
}

async function loadTicketDetail(ticketId) {
  const ticket = await api(`/api/tickets/${ticketId}`);
  state.tickets = state.tickets.map((item) => item.id === ticket.id ? ticket : item);
  state.selectedTicketId = ticket.id;
  return ticket;
}

function selectedTicket() {
  return state.tickets.find((item) => item.id === state.selectedTicketId) || null;
}

function renderLogin() {
  app.innerHTML = `
    <div class="layout">
      <aside class="panel sidebar">
        <div class="section-title">Вход в кабинет</div>
        <div class="card">
          <form id="login-form">
            <div class="field">
              <label for="login-username">Логин</label>
              <input id="login-username" name="username" autocomplete="username" required />
            </div>
            <div class="field">
              <label for="login-password">Пароль</label>
              <input id="login-password" name="password" type="password" autocomplete="current-password" required />
            </div>
            <div class="button-row">
              <button class="primary" type="submit">Войти</button>
            </div>
            ${state.error ? `<div class="error">${escapeHtml(state.error)}</div>` : ''}
          </form>
        </div>
        <div class="card">
          <div class="muted">Для получения учётных данных обратитесь к администратору системы.</div>
          <div class="muted" style="margin-top: 8px;">Если нужен операторский контур, откройте <a href="/ops"><strong>/ops</strong></a>.</div>
        </div>
      </aside>
      <section class="panel workspace">
        <div class="section-title">Что здесь доступно</div>
        <div class="grid">
          <div class="card"><strong>Создание тикетов</strong><div class="muted" style="margin-top:8px;">Регистрация новых обращений с базовыми полями и вложениями.</div></div>
          <div class="card"><strong>Контроль статуса</strong><div class="muted" style="margin-top:8px;">Просмотр только собственных заявок без внутренней маршрутизации.</div></div>
          <div class="card"><strong>Публичный диалог</strong><div class="muted" style="margin-top:8px;">Видны только публичные комментарии, без внутренних заметок техников.</div></div>
          <div class="card"><strong>Предложения (рекомендации) AI, полезные нагрузки извлечения данных и внутренние процессы не предоставляются</strong><div class="muted" style="margin-top:8px;">Служебные данные, AI-подсказки и внутренние события здесь не отображаются.</div></div>
        </div>
      </section>
    </div>
  `;

  document.getElementById('login-form')?.addEventListener('submit', handleLogin);
}

function renderWorkspace() {
  const ticket = selectedTicket();
  app.innerHTML = `
    <div class="layout">
      <aside class="panel sidebar">
        <div class="topbar">
          <div>
            <div class="eyebrow">Кабинет заявителя</div>
            <div class="section-title" style="margin:4px 0 0;">${escapeHtml(state.user?.full_name || '')}</div>
          </div>
          <div class="topbar-actions">
            ${['operator', 'admin'].includes(String(state.user?.role || '').toLowerCase()) ? '<a href="/ops"><button class="outline" type="button">Открыть /ops</button></a><a href="/research-contour"><button class="outline" type="button">Имитационный эксперимент</button></a>' : ''}
            <button class="outline" id="logout-button" type="button">Выход</button>
          </div>
        </div>

        <div class="card-stack">
          <div class="card">
            <div class="section-title" style="font-size:16px;">Новая заявка</div>
            <form id="ticket-form">
              ${renderServiceOperatorField()}
              <div class="field"><label>Заголовок</label><input name="title" required minlength="3" value="${escapeHtml(state.newTicketDraft?.title ?? '')}" /></div>
              <div class="field"><label>Описание</label><textarea name="description" required minlength="10">${escapeHtml(state.newTicketDraft?.description ?? '')}</textarea></div>
              <div class="field"><label>Заявитель</label><input name="reporter" value="${escapeHtml(state.user?.full_name || '')}" required /></div>
              <div class="field"><label>Подразделение</label><input name="department" required value="${escapeHtml(state.newTicketDraft?.department ?? '')}" /></div>
              <div class="field"><label>Затронуто пользователей</label><input name="impacted_users" type="number" value="1" min="1" max="10000" required /></div>
              <div class="field"><label>Asset ID</label><input name="asset_id" value="${escapeHtml(state.newTicketDraft?.asset_id ?? '')}" /></div>
              <div class="field"><label>Локация</label><input name="location" value="${escapeHtml(state.newTicketDraft?.location ?? '')}" /></div>
              <div class="button-row"><button class="primary" type="submit">Создать заявку</button></div>
              ${state.error ? `<div class="error" style="margin-top:10px;">${escapeHtml(state.error)}</div>` : ''}
              ${state.createSuccess ? `<div style="margin-top:10px;padding:10px 14px;border-radius:12px;background:var(--success-bg);color:var(--success-ink);font-weight:600;">✓ Заявка успешно зарегистрирована</div>` : ''}
            </form>
          </div>

          <div class="card">
            <div class="section-title" style="font-size:16px;">Мои заявки</div>
            ${state.loading ? '<div class="muted">Обновление...</div>' : ''}
            <div class="tickets">
              ${state.tickets.length ? state.tickets.map((item) => `
                <button class="ticket" type="button" data-ticket-open="${item.id}" style="text-align:left;">
                  <div class="ticket-head">
                    <div>
                      <div class="ticket-title">#${item.id} · ${escapeHtml(item.title)}</div>
                      <div class="muted" style="margin-top:6px;">${escapeHtml(item.department || '')}${item.service_operator_name ? ` · ${escapeHtml(item.service_operator_name)}` : ''}</div>
                    </div>
                    <span class="badge ${statusClass(item.status)}">${escapeHtml(statusLabel(item.status))}</span>
                  </div>
                  <div class="muted">${escapeHtml(String(item.description || '').slice(0, 120))}</div>
                </button>
              `).join('') : '<div class="empty">Пока нет заявок.</div>'}
            </div>
          </div>
        </div>
      </aside>

      <section class="panel workspace">
        ${ticket ? renderTicketDetail(ticket) : '<div class="empty">Выберите заявку слева или создайте новую.</div>'}
      </section>
    </div>
  `;

  document.getElementById('logout-button')?.addEventListener('click', handleLogout);
  document.getElementById('ticket-form')?.addEventListener('submit', handleTicketCreate);
  document.querySelectorAll('[data-ticket-open]').forEach((element) => {
    element.addEventListener('click', async () => {
      await loadTicketDetail(Number(element.getAttribute('data-ticket-open')));
      render();
    });
  });
  document.getElementById('comment-form')?.addEventListener('submit', handleCommentCreate);
  document.getElementById('attachment-form')?.addEventListener('submit', handleAttachmentUpload);
  document.querySelectorAll('[data-download-attachment]').forEach((button) => {
    button.addEventListener('click', () => downloadAttachment(Number(button.getAttribute('data-download-attachment'))));
  });
}

function renderTicketDetail(ticket) {
  return `
    <div class="topbar">
      <div>
        <div class="eyebrow">Ticket Detail</div>
        <h2 style="margin:4px 0 0;">#${ticket.id} · ${escapeHtml(ticket.title)}</h2>
      </div>
      <div class="topbar-actions">
        <span class="badge ${statusClass(ticket.status)}">${escapeHtml(statusLabel(ticket.status))}</span>
        ${ticket.category ? `<span class="badge">${escapeHtml(ticket.category)}</span>` : ''}
        ${ticket.priority ? `<span class="badge">${escapeHtml(ticket.priority)}</span>` : ''}
      </div>
    </div>
    <div class="card">
      <div class="grid">
        <div><strong>Сервисная поддержка</strong><div class="muted" style="margin-top:6px;">${escapeHtml(ticket.service_operator_name || 'Общая очередь')}</div></div>
        <div><strong>Подразделение</strong><div class="muted" style="margin-top:6px;">${escapeHtml(ticket.department || '—')}</div></div>
        <div><strong>Заявитель</strong><div class="muted" style="margin-top:6px;">${escapeHtml(ticket.reporter || ticket.requester_name || '—')}</div></div>
        <div><strong>Затронуто</strong><div class="muted" style="margin-top:6px;">${escapeHtml(ticket.impacted_users || '1')}</div></div>
        <div><strong>Обновлено</strong><div class="muted" style="margin-top:6px;">${escapeHtml(ticket.updated_at || ticket.created_at || '—')}</div></div>
      </div>
      <div class="detail-block">
        <h3>Описание</h3>
        <div class="muted">${escapeHtml(ticket.description || '')}</div>
      </div>
    </div>

    <div class="grid" style="margin-top:14px;">
      <div class="card">
        <h3 style="margin-top:0;">Публичные комментарии</h3>
        ${ticket.comments?.length ? `
          <ul class="list">
            ${ticket.comments.map((comment) => `
              <li class="list-item">
                <strong>${escapeHtml(comment.author_name || 'Сотрудник')}</strong>
                <div class="muted" style="margin:6px 0 8px;">${escapeHtml(comment.created_at || '')}</div>
                <div>${escapeHtml(comment.body || '')}</div>
              </li>
            `).join('')}
          </ul>
        ` : '<div class="empty">Публичных комментариев пока нет.</div>'}
        <form id="comment-form" class="detail-block">
          <h3>Добавить комментарий</h3>
          <div class="field"><label>Сообщение</label><textarea name="body" required minlength="2"></textarea></div>
          <div class="button-row"><button class="secondary" type="submit">Отправить</button></div>
        </form>
      </div>

      <div class="card">
        <h3 style="margin-top:0;">Вложения</h3>
        ${ticket.attachments?.length ? `
          <ul class="list">
            ${ticket.attachments.map((attachment) => `
              <li class="list-item">
                <strong>${escapeHtml(attachment.original_name)}</strong>
                <div class="muted" style="margin:6px 0 8px;">${escapeHtml(attachment.mime_type || 'file')} · ${escapeHtml(attachment.created_at || '')}</div>
                <button class="outline" type="button" data-download-attachment="${attachment.id}">Скачать</button>
              </li>
            `).join('')}
          </ul>
        ` : '<div class="empty">Вложений пока нет.</div>'}
        <form id="attachment-form" class="detail-block">
          <h3>Загрузить файл</h3>
          <div class="field"><label>Файл (изображения, PDF, аудио, текст)</label><input name="file" type="file" accept="${PORTAL_FILE_ACCEPT}" required /></div>
          <div class="button-row"><button class="secondary" type="submit">Загрузить</button></div>
        </form>
      </div>
    </div>
  `;
}

function render() {
  if (!state.user) {
    renderLogin();
    return;
  }
  renderWorkspace();
}

async function handleLogin(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    const payload = await api('/api/auth/login', {
      method: 'POST',
      body: {
        username: String(form.get('username') || '').trim(),
        password: String(form.get('password') || ''),
      },
    });
    state.token = payload.token;
    state.user = payload.user;
    localStorage.setItem(PORTAL_AUTH_KEY, state.token);
    await loadServiceOperators();
    // операторам/админам: общий токен для перехода в /ops и /research-contour без повторного входа
    if (['operator', 'admin'].includes(String(state.user?.role || '').toLowerCase())) {
      try { localStorage.setItem('helix-auth-token', state.token); } catch (_) { /* ignore */ }
    }
    await loadTickets();
    render();
  } catch (error) {
    state.error = error.message;
    render();
  }
}

function handleLogout() {
  state.token = '';
  state.user = null;
  state.tickets = [];
  state.selectedTicketId = null;
  state.serviceOperators = [];
  state.newTicketDraft = null;
  localStorage.removeItem(PORTAL_AUTH_KEY);
  render();
}

async function handleTicketCreate(event) {
  event.preventDefault();
  const formEl = event.currentTarget;
  const form = new FormData(formEl);
  const payload = {
    title: String(form.get('title') || '').trim(),
    description: String(form.get('description') || '').trim(),
    reporter: String(form.get('reporter') || '').trim(),
    department: String(form.get('department') || '').trim(),
    impacted_users: Number(form.get('impacted_users') || 1),
    asset_id: String(form.get('asset_id') || '').trim() || null,
    location: String(form.get('location') || '').trim() || null,
    source_channel: 'portal',
  };
  const serviceOperatorId = Number(form.get('service_operator_id') || 0);
  if (serviceOperatorId) payload.service_operator_id = serviceOperatorId;
  // сохраняем введённое, чтобы при ошибке перерисовка формы не стёрла поля
  state.newTicketDraft = {
    title: payload.title, description: payload.description, department: payload.department,
    asset_id: payload.asset_id || '', location: payload.location || '', service_operator_id: serviceOperatorId || '',
  };
  try {
    const ticket = await api('/api/tickets', { method: 'POST', body: payload });
    state.tickets = [ticket, ...state.tickets.filter((item) => item.id !== ticket.id)];
    state.selectedTicketId = ticket.id;
    // Root cause: formEl.reset() before render() was useless because render()
    // recreates the entire DOM. Fix: store cleared values in state so the
    // newly rendered form template picks them up as empty defaults.
    state.newTicketDraft = { title: '', description: '', department: '', asset_id: '', location: '', service_operator_id: serviceOperatorId || '' };
    state.createSuccess = true;
    state.error = '';
    await loadTicketDetail(ticket.id);
    render();
    setTimeout(() => { state.createSuccess = false; render(); }, 4000);
  } catch (error) {
    state.error = error.message;
    render();
  }
}

async function handleCommentCreate(event) {
  event.preventDefault();
  const ticket = selectedTicket();
  if (!ticket) return;
  const form = new FormData(event.currentTarget);
  await api(`/api/tickets/${ticket.id}/comments`, {
    method: 'POST',
    body: { body: String(form.get('body') || '').trim(), visibility: 'public' },
  });
  await loadTicketDetail(ticket.id);
  render();
}

async function handleAttachmentUpload(event) {
  event.preventDefault();
  const ticket = selectedTicket();
  if (!ticket) return;
  const form = new FormData(event.currentTarget);
  const file = form.get('file');
  if (!(file instanceof File) || !file.size) return;
  const payload = new FormData();
  payload.append('file', file);
  await api(`/api/tickets/${ticket.id}/attachments`, { method: 'POST', body: payload });
  await loadTicketDetail(ticket.id);
  render();
}

async function downloadAttachment(attachmentId) {
  const blob = await api(`/api/attachments/${attachmentId}`);
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = '';
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

initPortalThemeToggle();
bootstrap();
