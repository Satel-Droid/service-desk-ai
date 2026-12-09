/* Исследовательский контур MetaPlanner — клиент без сборки и без внешних библиотек.
   Графики — самописный SVG и canvas (3D), как в остальном приложении; данные приходят готовыми с сервера (numpy). */
'use strict';

const AUTH_STORAGE_KEY = 'helix-auth-token';
const API = '/api/research-contour';
const DEFAULT_MAX_EVALS = 300000;  // совпадает с engine.DEFAULT_MAX_EVALS; переопределяется settings.max_evals из /meta (env RC_MAX_EVALS)
const STRATEGY_COLORS = {
  greedy: '#8b6a11', conservative: '#6b4fa8', hybrid_bpso: '#1f6fd6', bpso_pure: '#b4432b', bpso_pure_eq: '#c0762a', random_search: '#2c7a4b',
};
const STRATEGY_DASH = { greedy: '2 3', conservative: '8 3 2 3', hybrid_bpso: '', bpso_pure: '6 4', bpso_pure_eq: '10 3', random_search: '1 2' };
const STRATEGY_SHORT = {
  greedy: 'Жадная', conservative: 'Консервативная', hybrid_bpso: 'Гибридная BPSO', bpso_pure: 'BPSO без ЛП (P·(1+T))', bpso_pure_eq: 'BPSO без ЛП (= бюджет)', random_search: 'Случайный поиск',
};
const VIRIDIS = ['#440154', '#482878', '#3e4989', '#31688e', '#26828e', '#1f9e89', '#35b779', '#6ece58', '#b5de2b', '#fde725'];
const SHOW_PARTICLES = [2, 5, 9, 14, 18];

const state = {
  token: localStorage.getItem(AUTH_STORAGE_KEY) || '',
  user: null,
  meta: null,
  workload: null,
  form: null,
  run: null,
  runId: null,
  analysis: null,
  frames: [],
  lastFrame: -1,
  poll: 0,
  tab: 'conv',
  charts: {},
  pcaIter: null,
  pcaTimer: 0,
  cmpMode: 'table12',
  convStrategy: 'hybrid_bpso',
  journal: { status: '', strategy: '', matches: '', offset: 0, items: [], total: 0 },
  lastPost: null,
};

/* ------------------------------------------------------------------ утилиты */
const $ = (sel, root = document) => root.querySelector(sel);
function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function fmt(v, d = 2) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return '—';
  return Number(v).toLocaleString('ru-RU', { minimumFractionDigits: d, maximumFractionDigits: d });
}
function fmtInt(v) { return v === null || v === undefined ? '—' : Number(v).toLocaleString('ru-RU', { maximumFractionDigits: 0 }); }
function fmtSig(v, s = 3) {
  if (v === null || v === undefined) return '—';
  const n = Number(v);
  if (n === 0) return '0';
  const d = Math.max(0, s - 1 - Math.floor(Math.log10(Math.abs(n))));
  return fmt(n, Math.min(d, 6));
}
function fmtTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return new Intl.DateTimeFormat('ru-RU', { timeZone: 'Europe/Moscow', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' }).format(d) + ' МСК';
}
function stratLabel(id) { return STRATEGY_SHORT[id] || id; }
function isAdmin() { return state.user && state.user.role === 'admin'; }
function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

function showStatus(message, tone = 'info', sticky = false) {
  const node = $('#global-status');
  if (!node) return;
  node.hidden = false;
  node.className = `global-status ${tone}`;
  node.textContent = message;
  window.clearTimeout(showStatus.timer);
  if (!sticky) showStatus.timer = window.setTimeout(() => { node.hidden = true; }, 4200);
}

async function api(path, options = {}, attempt = 0) {
  const headers = new Headers(options.headers || {});
  if (!headers.has('Content-Type') && options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  if (state.token) headers.set('Authorization', `Bearer ${state.token}`);
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401 && attempt === 0) {
    setAuthVisible(true, 'Сессия завершилась. Войдите повторно.');
    throw new Error('Требуется вход.');
  }
  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const payload = await response.json();
      if (payload.detail) {
        message = typeof payload.detail === 'string' ? payload.detail
          : payload.detail.map((d) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ');
      }
    } catch (_) { /* ignore */ }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }
  if (options.raw) return response;
  return response.json();
}

async function download(path, filename, options = {}) {
  const res = await api(path, { ...options, raw: true });
  const blob = await res.blob();
  const cd = res.headers.get('Content-Disposition') || '';
  const m = cd.match(/filename="([^"]+)"/);
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = (m && m[1]) || filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}

/* ------------------------------------------------------------------ авторизация */
function setStoredToken(token) {
  state.token = token || '';
  if (token) localStorage.setItem(AUTH_STORAGE_KEY, token); else localStorage.removeItem(AUTH_STORAGE_KEY);
}
function setAuthVisible(visible, message = '') {
  $('#auth-backdrop').hidden = !visible;
  const err = $('#auth-error');
  err.hidden = !message;
  err.textContent = message;
  document.body.classList.toggle('modal-open', visible);
  if (visible) setTimeout(() => $('#auth-username')?.focus(), 50);
}
async function ensureAuth() {
  if (!state.token) return false;
  try {
    const payload = await api('/api/auth/me', {}, 1);
    state.user = payload.user || payload;
    return true;
  } catch (_) {
    setStoredToken('');
    return false;
  }
}
function roleLabel(role) { return { admin: 'администратор', operator: 'оператор', requester: 'заявитель' }[role] || role || '—'; }
function renderUser() {
  $('#user-chip').textContent = state.user ? `${state.user.username} · ${roleLabel(state.user.role)}` : 'не выполнен вход';
  $('#logout-button').hidden = !state.user;
}

/* ------------------------------------------------------------------ SVG-графики */
function niceTicks(min, max, count = 5) {
  if (!Number.isFinite(min) || !Number.isFinite(max)) return [0, 1];
  if (min === max) { min -= 1; max += 1; }
  const span = max - min;
  const step0 = span / Math.max(1, count);
  const mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const norm = step0 / mag;
  const step = (norm < 1.5 ? 1 : norm < 3 ? 2 : norm < 7 ? 5 : 10) * mag;
  const ticks = [];
  for (let v = Math.ceil(min / step - 1e-9) * step; v <= max + step * 1e-9; v += step) ticks.push(Number(v.toFixed(10)));
  return ticks;
}
function tickLabel(v) {
  const a = Math.abs(v);
  if (a >= 1000) return fmt(v, 0);
  if (a >= 10) return fmt(v, a % 1 === 0 ? 0 : 1);
  if (a >= 1 || a === 0) return fmt(v, a % 1 === 0 ? 0 : 2);
  return fmtSig(v, 2);
}
function lerpColor(stops, t) {
  t = Math.max(0, Math.min(1, Number.isFinite(t) ? t : 0));
  const pos = t * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(pos));
  const f = pos - i;
  const a = hex(stops[i]); const b = hex(stops[i + 1]);
  return `rgb(${Math.round(a[0] + (b[0] - a[0]) * f)},${Math.round(a[1] + (b[1] - a[1]) * f)},${Math.round(a[2] + (b[2] - a[2]) * f)})`;
}
function hex(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function viridis(t) { return lerpColor(VIRIDIS, t); }

function markerSvg(shape, x, y, r, color, stroke = '#182848') {
  if (shape === 'square') return `<rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" fill="${color}" stroke="${stroke}" stroke-width="1"/>`;
  if (shape === 'diamond') return `<path d="M${x} ${y - r * 1.3}L${x + r * 1.3} ${y}L${x} ${y + r * 1.3}L${x - r * 1.3} ${y}Z" fill="${color}" stroke="${stroke}" stroke-width="1"/>`;
  if (shape === 'star') {
    let d = '';
    for (let k = 0; k < 10; k += 1) {
      const rr = k % 2 ? r * 0.45 : r * 1.25;
      const ang = -Math.PI / 2 + (k * Math.PI) / 5;
      d += `${k ? 'L' : 'M'}${(x + rr * Math.cos(ang)).toFixed(1)} ${(y + rr * Math.sin(ang)).toFixed(1)}`;
    }
    return `<path d="${d}Z" fill="${color}" stroke="${stroke}" stroke-width="1"/>`;
  }
  if (shape === 'triangle') return `<path d="M${x} ${y - r * 1.2}L${x + r * 1.1} ${y + r * 0.8}L${x - r * 1.1} ${y + r * 0.8}Z" fill="${color}" stroke="${stroke}" stroke-width="0.8"/>`;
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}" stroke="${stroke}" stroke-width="0.8"/>`;
}

function legendSvg(items, x0, y0, width) {
  // items: {label, color, dash, kind:'line'|'band'|'marker', shape}
  let x = x0; let y = y0; let out = '';
  const rowH = 18;
  items.forEach((it) => {
    const w = 34 + it.label.length * 6.6;
    if (x + w > x0 + width && x > x0) { x = x0; y += rowH; }
    if (it.kind === 'band') out += `<rect x="${x}" y="${y - 6}" width="24" height="10" fill="${it.color}" opacity="0.25" stroke="${it.color}"/>`;
    else if (it.kind === 'marker') out += markerSvg(it.shape || 'circle', x + 12, y - 1, 5, it.color);
    else out += `<line x1="${x}" y1="${y - 1}" x2="${x + 24}" y2="${y - 1}" stroke="${it.color}" stroke-width="2.4" ${it.dash ? `stroke-dasharray="${it.dash}"` : ''}/>`
      + (it.shape ? markerSvg(it.shape, x + 12, y - 1, 3.2, it.color) : '');
    out += `<text x="${x + 30}" y="${y + 3}" font-size="12" fill="#182848">${esc(it.label)}</text>`;
    x += w + 10;
  });
  return { svg: out, height: y - y0 + rowH };
}
function legendRows(items, width) {
  let x = 0; let rows = 1;
  items.forEach((it) => { const w = 44 + it.label.length * 6.6; if (x + w > width && x > 0) { x = 0; rows += 1; } x += w; });
  return rows;
}

function frame(opts) {
  const W = opts.width || 760;
  const legendItems = opts.legend || [];
  const legendH = legendItems.length ? legendRows(legendItems, W - 80) * 18 + 8 : 0;
  const H = (opts.height || 360) + legendH;
  const m = { l: 66, r: opts.rightPad ?? (opts.y2 ? 64 : 22), t: 14, b: 50 + legendH };
  const pw = W - m.l - m.r; const ph = H - m.t - m.b;
  const [x0, x1] = opts.xRange; const [y0, y1] = opts.yRange;
  const ly = opts.logY;
  const ty = (v) => (ly ? Math.log10(Math.max(v, 1e-12)) : v);
  const Y0 = ty(y0); const Y1 = ty(y1);
  const sx = (v) => m.l + ((v - x0) / (x1 - x0 || 1)) * pw;
  const sy = (v) => m.t + ph - ((ty(v) - Y0) / (Y1 - Y0 || 1)) * ph;
  let sy2 = null;
  if (opts.y2) {
    const [a, b] = opts.y2.range;
    sy2 = (v) => m.t + ph - ((v - a) / (b - a || 1)) * ph;
  }
  let axes = `<rect x="${m.l}" y="${m.t}" width="${pw}" height="${ph}" fill="#fff" stroke="#c9d3e3"/>`;
  const xt = opts.xTicks || niceTicks(x0, x1, opts.xTickCount || 7);
  xt.forEach((v) => {
    if (v < x0 - 1e-9 || v > x1 + 1e-9) return;
    const X = sx(v);
    axes += `<line x1="${X}" y1="${m.t}" x2="${X}" y2="${m.t + ph}" stroke="#e8edf5"/>`
      + `<text x="${X}" y="${m.t + ph + 18}" text-anchor="middle" font-size="12" fill="#3d4d6a">${esc(opts.xFormat ? opts.xFormat(v) : tickLabel(v))}</text>`;
  });
  let yt;
  if (ly) {
    yt = [];
    for (let e = Math.floor(Y0); e <= Math.ceil(Y1); e += 1) yt.push(Math.pow(10, e));
  } else yt = niceTicks(y0, y1, 6);
  yt.forEach((v) => {
    if (ty(v) < Y0 - 1e-9 || ty(v) > Y1 + 1e-9) return;
    const Yp = sy(v);
    axes += `<line x1="${m.l}" y1="${Yp}" x2="${m.l + pw}" y2="${Yp}" stroke="#e8edf5"/>`
      + `<text x="${m.l - 8}" y="${Yp + 4}" text-anchor="end" font-size="12" fill="#3d4d6a">${esc(ly ? (v >= 1 ? fmt(v, 0) : String(v).replace('.', ',')) : tickLabel(v))}</text>`;
  });
  if (opts.y2) {
    niceTicks(opts.y2.range[0], opts.y2.range[1], 5).forEach((v) => {
      if (v < opts.y2.range[0] - 1e-9 || v > opts.y2.range[1] + 1e-9) return;
      axes += `<text x="${m.l + pw + 8}" y="${sy2(v) + 4}" font-size="12" fill="#3d4d6a">${esc(tickLabel(v))}</text>`;
    });
    axes += `<text transform="translate(${W - 12},${m.t + ph / 2}) rotate(90)" text-anchor="middle" font-size="12.5" fill="#182848">${esc(opts.y2.label)}</text>`;
  }
  axes += `<text x="${m.l + pw / 2}" y="${m.t + ph + 38}" text-anchor="middle" font-size="12.5" fill="#182848">${esc(opts.xLabel || '')}</text>`
    + `<text transform="translate(16,${m.t + ph / 2}) rotate(-90)" text-anchor="middle" font-size="12.5" fill="#182848">${esc(opts.yLabel || '')}</text>`;
  const leg = legendItems.length ? legendSvg(legendItems, m.l, m.t + ph + 60, pw).svg : '';
  return { W, H, m, pw, ph, sx, sy, sy2, axes, leg, clip: `<clipPath id="${opts.id}-clip"><rect x="${m.l}" y="${m.t}" width="${pw}" height="${ph}"/></clipPath>` };
}

function svgWrap(f, body, title, id) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${f.W} ${f.H}" role="img" aria-label="${esc(title)}" data-chart="${esc(id)}" font-family="Segoe UI, Inter, system-ui, sans-serif"><title>${esc(title)}</title><rect width="${f.W}" height="${f.H}" fill="#fff"/><defs>${f.clip}</defs>${f.axes}<g clip-path="url(#${id}-clip)">${body}</g>${f.leg}</svg>`;
}

function pathFrom(points, sx, sy, step = false) {
  let d = '';
  let prev = null;
  points.forEach(([x, y]) => {
    if (y === null || y === undefined || !Number.isFinite(y)) { prev = null; return; }
    const X = sx(x).toFixed(1); const Y = sy(y).toFixed(1);
    if (prev === null) d += `M${X} ${Y}`;
    else if (step) d += `H${X}V${Y}`;
    else d += `L${X} ${Y}`;
    prev = [X, Y];
  });
  return d;
}

function lineChart(opts) {
  const all = [];
  (opts.series || []).filter((s) => (s.axis || 'left') === 'left').forEach((s) => s.points.forEach((p) => all.push(p)));
  (opts.bands || []).forEach((b) => { b.lo.forEach((p) => all.push(p)); b.hi.forEach((p) => all.push(p)); });
  (opts.hlines || []).forEach((h) => all.push([null, h.y]));
  const xs = all.map((p) => p[0]).filter((v) => v !== null && Number.isFinite(v));
  const ys = all.map((p) => p[1]).filter((v) => v !== null && Number.isFinite(v) && (!opts.logY || v > 0));
  let xr = opts.xRange || [Math.min(...xs), Math.max(...xs)];
  if (!xs.length) xr = [0, 1];
  let yr = opts.yRange;
  if (!yr) {
    let lo = ys.length ? Math.min(...ys) : 0; let hi = ys.length ? Math.max(...ys) : 1;
    if (opts.logY) { lo = Math.pow(10, Math.floor(Math.log10(lo))); hi = Math.pow(10, Math.ceil(Math.log10(hi))); } else {
      const pad = (hi - lo) * 0.06 || Math.abs(hi) * 0.05 || 1; lo -= pad; hi += pad;
      if (opts.yZero) lo = Math.min(0, lo);
    }
    yr = [lo, hi];
  }
  const legend = [];
  (opts.series || []).forEach((s) => { if (s.name) legend.push({ label: s.name, color: s.color, dash: s.dash, shape: s.marker }); });
  (opts.bands || []).forEach((b) => { if (b.name) legend.push({ label: b.name, color: b.color, kind: 'band' }); });
  (opts.hlines || []).forEach((h) => { if (h.label) legend.push({ label: h.label, color: h.color || '#182848', dash: h.dash || '3 3' }); });
  const f = frame({ ...opts, xRange: xr, yRange: yr, legend });
  let body = '';
  (opts.bands || []).forEach((b) => {
    const top = b.hi.map(([x, y]) => `${f.sx(x).toFixed(1)},${f.sy(y).toFixed(1)}`);
    const bot = b.lo.slice().reverse().map(([x, y]) => `${f.sx(x).toFixed(1)},${f.sy(y).toFixed(1)}`);
    body += `<polygon points="${top.concat(bot).join(' ')}" fill="${b.color}" opacity="0.16" stroke="none"/>`;
  });
  (opts.hlines || []).forEach((h) => {
    const Y = f.sy(h.y);
    body += `<line x1="${f.m.l}" y1="${Y}" x2="${f.m.l + f.pw}" y2="${Y}" stroke="${h.color || '#182848'}" stroke-dasharray="${h.dash || '3 3'}" stroke-width="1.3"/>`;
  });
  (opts.series || []).forEach((s) => {
    const sy = s.axis === 'right' ? f.sy2 : f.sy;
    const d = pathFrom(s.points, f.sx, sy, s.step);
    body += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ''} opacity="${s.opacity ?? 1}"/>`;
    if (s.marker) s.points.forEach(([x, y]) => { if (Number.isFinite(y)) body += markerSvg(s.marker, f.sx(x), sy(y), 2.6, s.color, s.color); });
  });
  return svgWrap(f, body, opts.title, opts.id);
}

function heatmap(opts) {
  // Z[row][col]; row -> y, col -> x; extents in data coords
  const Z = opts.Z; const R = Z.length; const C = Z[0].length;
  const flat = Z.flat().filter(Number.isFinite);
  const zmin = opts.zmin ?? Math.min(...flat); const zmax = opts.zmax ?? Math.max(...flat);
  const legend = (opts.legend || []).slice();
  const f = frame({ ...opts, height: opts.height || 420, xRange: [opts.x0, opts.x1], yRange: [opts.y0, opts.y1], legend, y2: null, rightPad: 74 });
  const cw = f.pw / C; const ch = f.ph / R;
  let body = '';
  for (let r = 0; r < R; r += 1) {
    for (let c = 0; c < C; c += 1) {
      const t = (Z[r][c] - zmin) / (zmax - zmin || 1);
      body += `<rect x="${(f.m.l + c * cw).toFixed(2)}" y="${(f.m.t + f.ph - (r + 1) * ch).toFixed(2)}" width="${(cw + 0.6).toFixed(2)}" height="${(ch + 0.6).toFixed(2)}" fill="${viridis(t)}"/>`;
    }
  }
  if (opts.overlay) body += opts.overlay(f);
  // цветовая шкала
  const bx = f.m.l + f.pw + 10; const bw = 12;
  let bar = '';
  for (let k = 0; k < 40; k += 1) {
    bar += `<rect x="${bx}" y="${(f.m.t + f.ph - ((k + 1) / 40) * f.ph).toFixed(1)}" width="${bw}" height="${(f.ph / 40 + 0.6).toFixed(1)}" fill="${viridis(k / 39)}"/>`;
  }
  bar += `<text x="${bx + bw + 4}" y="${f.m.t + 10}" font-size="11" fill="#3d4d6a">${esc(tickLabel(zmax))}</text><text x="${bx + bw + 4}" y="${f.m.t + f.ph}" font-size="11" fill="#3d4d6a">${esc(tickLabel(zmin))}</text>`;
  if (opts.colorLabel) bar += `<text transform="translate(${bx + bw + 40},${f.m.t + f.ph / 2}) rotate(90)" text-anchor="middle" font-size="12" fill="#182848">${esc(opts.colorLabel)}</text>`;
  const svg = svgWrap(f, body, opts.title, opts.id);
  return svg.replace('</svg>', `${bar}</svg>`);
}

function scatterChart(opts) {
  const pts = opts.points || [];
  const xs = []; const ys = [];
  pts.forEach((p) => { xs.push(p.x); ys.push(p.y); });
  (opts.lines || []).forEach((l) => l.pts.forEach(([x, y]) => { xs.push(x); ys.push(y); }));
  (opts.marks || []).forEach((mk) => { xs.push(mk.x); ys.push(mk.y); });
  const px = (Math.max(...xs) - Math.min(...xs)) * 0.05 || 1; const py = (Math.max(...ys) - Math.min(...ys)) * 0.05 || 1;
  const legend = opts.legend || [];
  const f = frame({ ...opts, xRange: [Math.min(...xs) - px, Math.max(...xs) + px], yRange: [Math.min(...ys) - py, Math.max(...ys) + py], legend });
  let body = '';
  pts.forEach((p) => { body += `<circle cx="${f.sx(p.x).toFixed(1)}" cy="${f.sy(p.y).toFixed(1)}" r="${p.r || 3}" fill="${p.color}" opacity="${p.opacity ?? 0.85}"/>`; });
  (opts.lines || []).forEach((l) => {
    body += `<path d="${pathFrom(l.pts, f.sx, f.sy)}" fill="none" stroke="${l.color}" stroke-width="${l.width || 1.2}" ${l.dash ? `stroke-dasharray="${l.dash}"` : ''} opacity="${l.opacity ?? 0.85}"/>`;
  });
  (opts.marks || []).forEach((mk) => { body += markerSvg(mk.shape, f.sx(mk.x), f.sy(mk.y), mk.r || 6, mk.color); });
  let svg = svgWrap(f, body, opts.title, opts.id);
  if (opts.colorbar) {
    const { min, max, label } = opts.colorbar;
    const bx = f.m.l + f.pw - 150; const by = f.m.t + 10;
    let bar = `<rect x="${bx - 6}" y="${by - 4}" width="160" height="34" fill="#fff" opacity="0.9" stroke="#c9d3e3"/>`;
    for (let k = 0; k < 30; k += 1) bar += `<rect x="${bx + k * 4.6}" y="${by}" width="5" height="9" fill="${viridis(k / 29)}"/>`;
    bar += `<text x="${bx}" y="${by + 23}" font-size="10.5" fill="#182848">${esc(tickLabel(min))}</text><text x="${bx + 140}" y="${by + 23}" font-size="10.5" text-anchor="end" fill="#182848">${esc(tickLabel(max))}</text><text x="${bx + 70}" y="${by + 23}" font-size="10.5" text-anchor="middle" fill="#182848">${esc(label)}</text>`;
    svg = svg.replace('</svg>', `${bar}</svg>`);
  }
  return svg;
}

function boxPlot(opts) {
  const groups = opts.groups; // [{label, values, color}]
  const all = groups.flatMap((g) => g.values);
  const lo = Math.min(...all); const hi = Math.max(...all); const pad = (hi - lo) * 0.08 || 1;
  const n = groups.length;
  const f = frame({ ...opts, height: opts.height || 380, xRange: [0, n], yRange: [lo - pad, hi + pad], xTicks: [], legend: [] });
  let body = '';
  const q = (arr, p) => { const s = arr.slice().sort((a, b) => a - b); const pos = (s.length - 1) * p; const b = Math.floor(pos); return s[b] + (s[Math.min(b + 1, s.length - 1)] - s[b]) * (pos - b); };
  let labels = '';
  groups.forEach((g, i) => {
    const cx = f.sx(i + 0.5); const w = Math.min(70, f.pw / n * 0.42);
    const v = g.values;
    if (!v.length) return;
    const q1 = q(v, 0.25); const q3 = q(v, 0.75); const med = q(v, 0.5);
    const mn = Math.min(...v); const mx = Math.max(...v);
    body += `<line x1="${cx}" y1="${f.sy(mn)}" x2="${cx}" y2="${f.sy(mx)}" stroke="#3d4d6a"/>`
      + `<line x1="${cx - w / 3}" y1="${f.sy(mn)}" x2="${cx + w / 3}" y2="${f.sy(mn)}" stroke="#3d4d6a"/>`
      + `<line x1="${cx - w / 3}" y1="${f.sy(mx)}" x2="${cx + w / 3}" y2="${f.sy(mx)}" stroke="#3d4d6a"/>`
      + `<rect x="${cx - w / 2}" y="${f.sy(q3)}" width="${w}" height="${Math.max(1, f.sy(q1) - f.sy(q3))}" fill="${g.color}" fill-opacity="0.18" stroke="${g.color}" stroke-width="1.6"/>`
      + `<line x1="${cx - w / 2}" y1="${f.sy(med)}" x2="${cx + w / 2}" y2="${f.sy(med)}" stroke="${g.color}" stroke-width="2.6"/>`;
    v.forEach((val, k) => { body += `<circle cx="${cx + ((k % 5) - 2) * (w / 12)}" cy="${f.sy(val)}" r="2.6" fill="${g.color}" opacity="0.75"/>`; });
    const words = g.label.split(' ');
    labels += `<text x="${cx}" y="${f.m.t + f.ph + 18}" text-anchor="middle" font-size="12" fill="#182848">${esc(words.slice(0, 2).join(' '))}</text>`;
    if (words.length > 2) labels += `<text x="${cx}" y="${f.m.t + f.ph + 32}" text-anchor="middle" font-size="12" fill="#182848">${esc(words.slice(2).join(' '))}</text>`;
  });
  const svg = svgWrap(f, body, opts.title, opts.id);
  return svg.replace('</svg>', `${labels}</svg>`);
}

/* ------------------------------------------------------------------ 3D (canvas) */
function draw3D(canvas, scene, view, W, H, ctxIn) {
  const ctx = ctxIn || canvas.getContext('2d');
  ctx.save();
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, W, H);
  const rx = scene.ranges.x; const ry = scene.ranges.y; const rz = scene.ranges.z;
  const nx = (v) => ((v - rx[0]) / (rx[1] - rx[0] || 1)) * 2 - 1;
  const ny = (v) => ((v - ry[0]) / (ry[1] - ry[0] || 1)) * 2 - 1;
  const nz = (v) => ((Math.min(Math.max(v, rz[0]), rz[1]) - rz[0]) / (rz[1] - rz[0] || 1)) * 1.4 - 0.7;
  const ca = Math.cos(view.az); const sa = Math.sin(view.az); const ce = Math.cos(view.el); const se = Math.sin(view.el);
  const legendH = scene.legend ? 26 : 0;
  const scale = Math.min(W, H - legendH) * 0.34;
  const cx = W / 2; const cy = (H - legendH) / 2 + 10;
  const proj = (X, Y, Z) => {
    const u = X * ca - Y * sa; const v = X * sa + Y * ca;
    const syv = Z * ce + v * se; const depth = v * ce - Z * se;
    return [cx + u * scale, cy - syv * scale, depth];
  };
  // рамка: нижний квадрат и вертикальная ось
  ctx.strokeStyle = '#b8c3d6'; ctx.lineWidth = 1;
  const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  ctx.beginPath();
  corners.forEach(([X, Y], k) => { const p = proj(X, Y, -0.7); if (k) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); });
  ctx.closePath(); ctx.stroke();
  const back = corners.map(([X, Y]) => ({ X, Y, d: proj(X, Y, -0.7)[2] })).sort((a, b) => b.d - a.d)[0];
  const pb0 = proj(back.X, back.Y, -0.7); const pb1 = proj(back.X, back.Y, 0.7);
  ctx.beginPath(); ctx.moveTo(pb0[0], pb0[1]); ctx.lineTo(pb1[0], pb1[1]); ctx.stroke();
  const items = [];
  if (scene.surface) {
    const { xs, ys, Z } = scene.surface;
    for (let i = 0; i < ys.length - 1; i += 1) {
      for (let j = 0; j < xs.length - 1; j += 1) {
        const pts = [[i, j], [i, j + 1], [i + 1, j + 1], [i + 1, j]].map(([a, b]) => proj(nx(xs[b]), ny(ys[a]), nz(Z[a][b])));
        const zavg = (Z[i][j] + Z[i][j + 1] + Z[i + 1][j + 1] + Z[i + 1][j]) / 4;
        items.push({ kind: 'quad', pts, d: (pts[0][2] + pts[1][2] + pts[2][2] + pts[3][2]) / 4, color: viridis((zavg - rz[0]) / (rz[1] - rz[0] || 1)) });
      }
    }
  }
  (scene.lines || []).forEach((l) => {
    for (let k = 0; k < l.pts.length - 1; k += 1) {
      const a = proj(nx(l.pts[k][0]), ny(l.pts[k][1]), nz(l.pts[k][2]));
      const b = proj(nx(l.pts[k + 1][0]), ny(l.pts[k + 1][1]), nz(l.pts[k + 1][2]));
      items.push({ kind: 'seg', a, b, d: (a[2] + b[2]) / 2 - 0.02, color: l.color, width: l.width || 1.5 });
    }
  });
  (scene.points || []).forEach((p) => {
    const a = proj(nx(p.p[0]), ny(p.p[1]), nz(p.p[2]));
    items.push({ kind: 'pt', a, d: a[2] - 0.03, color: p.color, r: p.r || 2.5, shape: p.shape });
  });
  items.sort((a, b) => b.d - a.d);
  const ratio = W / 760;
  items.forEach((it) => {
    if (it.kind === 'quad') {
      ctx.beginPath(); it.pts.forEach((p, k) => (k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.closePath();
      ctx.fillStyle = it.color; ctx.globalAlpha = scene.surfaceAlpha ?? 0.92; ctx.fill(); ctx.globalAlpha = 1;
      ctx.strokeStyle = 'rgba(255,255,255,0.25)'; ctx.lineWidth = 0.5; ctx.stroke();
    } else if (it.kind === 'seg') {
      ctx.beginPath(); ctx.moveTo(it.a[0], it.a[1]); ctx.lineTo(it.b[0], it.b[1]);
      ctx.strokeStyle = it.color; ctx.lineWidth = it.width * ratio; ctx.stroke();
    } else {
      ctx.beginPath();
      const r = it.r * ratio;
      if (it.shape === 'star') {
        for (let k = 0; k < 10; k += 1) { const rr = k % 2 ? r * 0.45 : r * 1.25; const ang = -Math.PI / 2 + (k * Math.PI) / 5; const x = it.a[0] + rr * Math.cos(ang); const y = it.a[1] + rr * Math.sin(ang); if (k) ctx.lineTo(x, y); else ctx.moveTo(x, y); }
        ctx.closePath();
      } else ctx.arc(it.a[0], it.a[1], r, 0, Math.PI * 2);
      ctx.fillStyle = it.color; ctx.fill(); ctx.strokeStyle = '#182848'; ctx.lineWidth = 0.6 * ratio; ctx.stroke();
    }
  });
  // подписи осей
  ctx.fillStyle = '#182848'; ctx.font = `${Math.round(12.5 * ratio)}px Segoe UI, Inter, sans-serif`;
  const lx = proj(1.15, -1, -0.7); const lyy = proj(-1, 1.15, -0.7); const lz = proj(back.X, back.Y, 0.82);
  ctx.textAlign = 'center';
  ctx.fillText(scene.axes.x, lx[0], lx[1] + 14 * ratio);
  ctx.fillText(scene.axes.y, lyy[0], lyy[1] + 14 * ratio);
  ctx.fillText(`${scene.axes.z} (${tickLabel(rz[0])}…${tickLabel(rz[1])})`, lz[0], lz[1] - 4 * ratio);
  if (scene.legend) {
    let x = 20 * ratio; const y = H - 10 * ratio;
    ctx.textAlign = 'left';
    scene.legend.forEach((it) => {
      ctx.fillStyle = it.color; ctx.strokeStyle = it.color; ctx.lineWidth = 2.4 * ratio;
      if (it.kind === 'line') { ctx.beginPath(); ctx.moveTo(x, y - 4 * ratio); ctx.lineTo(x + 22 * ratio, y - 4 * ratio); ctx.stroke(); } else { ctx.beginPath(); ctx.arc(x + 11 * ratio, y - 4 * ratio, 4 * ratio, 0, Math.PI * 2); ctx.fill(); }
      ctx.fillStyle = '#182848';
      ctx.fillText(it.label, x + 28 * ratio, y);
      x += (40 + it.label.length * 6.8) * ratio;
    });
  }
  ctx.restore();
}

function mount3D(id) {
  const chart = state.charts[id];
  const canvas = document.querySelector(`canvas[data-chart="${id}"]`);
  if (!chart || !canvas) return;
  const redraw = () => {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(rect.width * dpr); canvas.height = Math.round(rect.height * dpr);
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw3D(canvas, chart.scene(), chart.view, rect.width, rect.height, ctx);
  };
  chart.redraw = redraw;
  let drag = null;
  canvas.addEventListener('pointerdown', (e) => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', (e) => {
    if (!drag) return;
    chart.view.az += (e.clientX - drag[0]) * 0.01;
    chart.view.el = Math.max(-0.1, Math.min(1.45, chart.view.el + (e.clientY - drag[1]) * 0.01));
    drag = [e.clientX, e.clientY];
    redraw();
  });
  canvas.addEventListener('pointerup', () => { drag = null; });
  redraw();
}

/* ------------------------------------------------------------------ PNG-экспорт графиков */
async function chartPng(id) {
  const chart = state.charts[id];
  if (!chart) throw new Error('График не найден');
  const W = 1600; const H = 900;
  const canvas = document.createElement('canvas');
  canvas.width = W; canvas.height = H;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = '#182848'; ctx.font = '600 28px Segoe UI, Inter, sans-serif';
  ctx.fillText(chart.title, 40, 52);
  if (chart.type === '3d') {
    const sub = document.createElement('canvas'); sub.width = W; sub.height = H - 80;
    draw3D(sub, chart.scene(), chart.view, W, H - 80);
    ctx.drawImage(sub, 0, 80);
  } else {
    const svg = chart.svg();
    const img = new Image();
    const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml;charset=utf-8' }));
    await new Promise((resolve, reject) => { img.onload = resolve; img.onerror = reject; img.src = url; });
    const vb = svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/);
    const sw = Number(vb[1]); const sh = Number(vb[2]);
    const k = Math.min((W - 60) / sw, (H - 100) / sh);
    ctx.drawImage(img, (W - sw * k) / 2, 80 + (H - 90 - sh * k) / 2, sw * k, sh * k);
    URL.revokeObjectURL(url);
  }
  return canvas.toDataURL('image/png');
}
async function savePng(id) {
  try {
    const url = await chartPng(id);
    const a = document.createElement('a');
    a.href = url; a.download = `rc_${state.runId || 'chart'}_${id}.png`;
    document.body.appendChild(a); a.click(); a.remove();
  } catch (err) { showStatus(`PNG: ${err.message}`, 'error'); }
}
function chartCsv(id) {
  const chart = state.charts[id];
  if (!chart || !chart.csv) return;
  const blob = new Blob(['\ufeff' + chart.csv()], { type: 'text/csv;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = `rc_${state.runId || 'chart'}_${id}.csv`;
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}

function chartBox(id, title, inner, caption = '', extraHead = '') {
  const hasCsv = state.charts[id] && state.charts[id].csv;
  return `<figure class="rc-chart" style="margin:0" data-chart-box="${id}">
    <div class="rc-chart-head"><h4>${esc(title)}</h4><div class="rc-actions">${extraHead}
      <button class="button small" type="button" data-png="${id}" aria-label="Сохранить «${esc(title)}» в PNG">PNG</button>
      ${hasCsv ? `<button class="button small" type="button" data-csv="${id}" aria-label="Данные графика в CSV">CSV данных</button>` : ''}
    </div></div>
    <div data-chart-body="${id}">${inner}</div>
    ${caption ? `<figcaption class="rc-caption">${caption}</figcaption>` : ''}
  </figure>`;
}
function registerSvg(id, title, svgFn, csvFn) {
  state.charts[id] = { type: 'svg', title, svg: svgFn, csv: csvFn };
  return svgFn();
}
function register3D(id, title, sceneFn, view) {
  state.charts[id] = { type: '3d', title, scene: sceneFn, view: { ...view } };
  return `<canvas data-chart="${id}" role="img" aria-label="${esc(title)} (поворот — перетаскиванием)"></canvas>`;
}
function rerender(id) {
  const chart = state.charts[id];
  const body = document.querySelector(`[data-chart-body="${id}"]`);
  if (chart && body && chart.type === 'svg') body.innerHTML = chart.svg();
}

/* ------------------------------------------------------------------ форма */
function defaultForm() {
  const m = state.meta;
  const p = m.yaml_params;
  return {
    strategies: new Set(m.defaults.strategies),
    params: { lambda_cvar: p.lambda_cvar, risk_alpha: p.risk_alpha, particles: p.particles, iterations: p.iterations, inertia: p.inertia, c1: p.c1, c2: p.c2, local_search_steps: p.local_search_steps },
    seedsMode: 'single', seed: p.seed, repeats: 11, seedsList: '42, 1, 2, 3',
    noise_reevals: m.defaults.noise_reevals, landscape_K: m.defaults.landscape_K, trace: true,
    workload: { scale: 1, probabilities: {}, enabled: {} }, scenarioView: null,
  };
}

const PARAM_FIELDS = [
  ['lambda_cvar', 'λ (вес CVaR в F = E + λ·CVaR)', 0.01], ['risk_alpha', 'α (уровень CVaR)', 0.01],
  ['particles', 'Частиц P', 1], ['iterations', 'Итераций T', 1],
  ['inertia', 'Инерция w', 0.01], ['c1', 'c1 (когнитивный)', 0.01], ['c2', 'c2 (социальный)', 0.01],
  ['local_search_steps', 'Шагов локального поиска', 1],
];

function renderStrategies() {
  const f = state.form;
  $('#strategies-body').innerHTML = state.meta.strategies.map((s) => `
    <label class="rc-check"><input type="checkbox" data-strategy="${s.id}" ${f.strategies.has(s.id) ? 'checked' : ''}>
      <span><span style="display:inline-flex;gap:6px;align-items:center;flex-wrap:wrap">${esc(s.label)}
        ${s.extra ? '<span class="rc-badge extra">доп. · не входит в таблицу 13</span>' : ''}</span>
        <small>${s.id === 'hybrid_bpso' ? 'BPSO + локальный поиск, как optimize() — строка таблицы 13'
          : s.id === 'bpso_pure_eq' ? 'тот же рой без ЛП; итераций столько, чтобы вычислений F было не меньше, чем у гибрида на том же seed (T = ⌈N/P⌉ − 1). Основная пара «гибрид − BPSO»'
          : s.id === 'bpso_pure' ? 'тот же рой, local_search_steps = 0, T итераций: P·(1+T) вычислений F — меньше, чем у гибрида. Дополнительная пара с неравным бюджетом'
            : s.id === 'random_search' ? 'N случайных планов, N = числу вычислений F гибридного прогона с тем же seed'
              : 'базовая стратегия таблицы 13'}</small></span></label>`).join('')
    + '<p class="rc-hint">Таблица, воспроизводящая табл. 13, всегда содержит ровно три первые строки.</p>';
}

function renderParams() {
  const f = state.form; const lim = state.meta.limits;
  const fields = PARAM_FIELDS.map(([k, label, step]) => `
    <div class="rc-field"><label for="p-${k}">${esc(label)}</label>
      <input id="p-${k}" type="number" data-param="${k}" step="${step}" min="${lim[k][0]}" max="${lim[k][1]}" value="${f.params[k]}">
    </div>`).join('');
  $('#params-body').innerHTML = `
    <div class="rc-grid2">${fields}</div>
    <div class="rc-field"><label for="seeds-mode">Набор seed</label>
      <select id="seeds-mode">
        <option value="single" ${f.seedsMode === 'single' ? 'selected' : ''}>Один seed</option>
        <option value="preset" ${f.seedsMode === 'preset' ? 'selected' : ''}>Как в записке: 42, 1…10 (11 запусков)</option>
        <option value="offset" ${f.seedsMode === 'offset' ? 'selected' : ''}>seed₀ + i, i = 0…n−1</option>
        <option value="list" ${f.seedsMode === 'list' ? 'selected' : ''}>Явный список</option>
      </select></div>
    <div class="rc-grid2">
      <div class="rc-field" ${f.seedsMode === 'preset' || f.seedsMode === 'list' ? 'hidden' : ''}><label for="p-seed">seed₀</label><input id="p-seed" type="number" min="0" max="10000000" value="${f.seed}"></div>
      <div class="rc-field" ${f.seedsMode === 'offset' ? '' : 'hidden'}><label for="p-repeats">Повторов n</label><input id="p-repeats" type="number" min="1" max="30" value="${f.repeats}"></div>
    </div>
    <div class="rc-field" ${f.seedsMode === 'list' ? '' : 'hidden'}><label for="p-seeds">Список seed через запятую</label><input id="p-seeds" type="text" value="${esc(f.seedsList)}"></div>
    <div class="rc-grid2">
      <div class="rc-field"><label for="p-noise">Повторных оценок плана</label><input id="p-noise" type="number" min="0" max="300" value="${f.noise_reevals}"></div>
      <div class="rc-field"><label for="p-K">Срез ландшафта K</label><input id="p-K" type="number" min="5" max="30" value="${f.landscape_K}"></div>
    </div>
    <label class="rc-check"><input type="checkbox" id="p-trace" ${f.trace ? 'checked' : ''}><span>Сохранять кадры по итерациям<small>нужны для графиков сходимости, PCA и среза</small></span></label>
    <div class="rc-actions"><button class="button small" type="button" id="btn-reset">Сбросить к значениям из записки</button></div>`;
}

function seedsFromForm() {
  const f = state.form;
  if (f.seedsMode === 'preset') return state.meta.preset_seeds.slice();
  if (f.seedsMode === 'offset') return Array.from({ length: Number(f.repeats) || 1 }, (_, i) => Number(f.seed) + i);
  if (f.seedsMode === 'list') return f.seedsList.split(/[,;\s]+/).filter(Boolean).map(Number);
  return [Number(f.seed)];
}

function buildRequest() {
  const f = state.form;
  const wl = f.workload;
  const workload = { scale: Number(wl.scale) };
  const probs = Object.fromEntries(Object.entries(wl.probabilities).filter(([, v]) => v !== '' && v !== null && v !== undefined).map(([k, v]) => [k, Number(v)]));
  if (Object.keys(probs).length) workload.probabilities = probs;
  const enabled = Object.fromEntries(Object.entries(wl.enabled).filter(([, v]) => v === false));
  if (Object.keys(enabled).length) workload.enabled = enabled;
  const body = {
    mode: 'custom', strategies: state.meta.strategies.map((s) => s.id).filter((id) => f.strategies.has(id)),
    params: Object.fromEntries(Object.entries(f.params).map(([k, v]) => [k, Number(v)])),
    seeds_mode: f.seedsMode, seed: Number(f.seed), repeats: Number(f.repeats),
    noise_reevals: Number(f.noise_reevals), landscape_K: Number(f.landscape_K), trace: f.trace, rastrigin: f.trace,
  };
  if (f.seedsMode === 'list') body.seeds = seedsFromForm();
  if (workload.scale !== 1 || workload.probabilities || workload.enabled) body.workload = workload;
  return body;
}

function estimate(body) {
  const p = body.params; const reps = body.seeds_mode === 'preset' ? 11 : body.seeds_mode === 'offset' ? body.repeats : body.seeds_mode === 'list' ? (body.seeds || []).length : 1;
  const s = new Set(body.strategies);
  const fromHybrid = ['bpso_pure_eq', 'random_search'].filter((x) => s.has(x)).length;
  const totalOf = (hybrid) => {
    let total = 0;
    if (s.has('hybrid_bpso') || fromHybrid) total += hybrid * reps;
    total += hybrid * reps * fromHybrid;
    if (s.has('bpso_pure')) total += p.particles * (1 + p.iterations) * reps;
    total += 2 * reps * ['greedy', 'conservative'].filter((x) => s.has(x)).length;
    total += body.noise_reevals * s.size;
    if ((s.has('hybrid_bpso') || s.has('bpso_pure')) && body.trace) total += (body.landscape_K + 1) ** 2;
    return Math.ceil(total);
  };
  const timeEvals = totalOf(p.particles * (1 + p.iterations * (1 + p.local_search_steps * 0.1)));
  const bound = totalOf(p.particles * (1 + p.iterations * (1 + p.local_search_steps)));
  return { evals: timeEvals, bound, seconds: timeEvals * state.meta.settings.sec_per_eval, reps };
}

function isReferenceForm() {
  const f = state.form; const p = state.meta.yaml_params;
  const same = Object.keys(f.params).every((k) => Math.abs(Number(f.params[k]) - Number(p[k])) < 1e-12);
  return same && !workloadModified() && seedsFromForm()[0] === 42;
}

function updateEstimate() {
  const body = buildRequest();
  const est = estimate(body);
  const max = (state.meta && state.meta.settings && state.meta.settings.max_evals) || DEFAULT_MAX_EVALS;
  $('#est-text').textContent = `Оценка времени: ≈ ${fmt(est.seconds, 0)} с (${est.reps} seed). Верхняя граница вычислений F: ${fmtInt(est.bound)} (лимит RC_MAX_EVALS = ${fmtInt(max)}).`;
  const danger = $('#danger-text');
  if (est.bound > max) { danger.hidden = false; danger.textContent = 'Верхняя граница вычислений F превышает лимит — сервер отклонит запрос. Уменьшите число seed, частиц, итераций или шагов локального поиска.'; } else if (est.seconds > 60) { danger.hidden = false; danger.textContent = `Долгий прогон: ≈ ${fmt(est.seconds / 60, 1)} мин. Форма будет заблокирована до окончания расчёта; его можно остановить кнопкой «Стоп».`; } else danger.hidden = true;
  const ref = isReferenceForm();
  $('#cli-cmd').textContent = ref && body.strategies.join(',') === 'greedy,conservative,hybrid_bpso' && body.seeds_mode === 'single'
    ? 'cd backend && python -m app.research_contour.cli table12'
    : `cd backend && python -m app.research_contour.cli run --strategies ${body.strategies.join(',')} --seeds ${body.seeds_mode === 'preset' ? 'preset' : seedsFromForm().join(',')}`;
}

/* ------------------------------------------------------------------ нагрузка */
function workloadModified() {
  const wl = state.form.workload;
  return Number(wl.scale) !== 1 || Object.values(wl.probabilities).some((v) => v !== '' && v !== undefined) || Object.values(wl.enabled).some((v) => v === false);
}
function renderWorkload() {
  const W = state.workload; const f = state.form; const wl = f.workload;
  if (!W) { $('#workload-body').innerHTML = '<p class="rc-hint">Загрузка…</p>'; return; }
  const scView = f.scenarioView || W.scenarios[0].id;
  const sc = W.scenarios.find((s) => s.id === scView) || W.scenarios[0];
  const scale = Number(wl.scale);
  const matrix = sc.matrix.map((row) => row.map((v) => Math.round(v * scale)));
  const maxV = Math.max(...W.scenarios.flatMap((s) => s.matrix.flat())) * 2;
  const cellW = 34; const cellH = 26; const lw = 120;
  let svg = `<svg viewBox="0 0 ${lw + cellW * W.slot_labels.length + 4} ${cellH * W.class_ids.length + 34}" role="img" aria-label="Теплокарта поступлений заявок: сценарий ${esc(sc.id)}" style="min-height:0;width:100%">`;
  W.class_ids.forEach((cid, r) => {
    svg += `<text x="${lw - 6}" y="${r * cellH + 17}" text-anchor="end" font-size="11" fill="#182848">${esc(W.class_names[cid] || cid)}</text>`;
    matrix[r].forEach((v, c) => {
      const t = v / maxV;
      svg += `<rect x="${lw + c * cellW}" y="${r * cellH}" width="${cellW - 2}" height="${cellH - 2}" rx="3" fill="${lerpColor(['#eef4ff', '#9cc0f5', '#2f6fd0', '#173d7a'], t)}"/>`
        + `<text x="${lw + c * cellW + cellW / 2 - 1}" y="${r * cellH + 17}" text-anchor="middle" font-size="11" fill="${t > 0.33 ? '#fff' : '#182848'}">${v}</text>`;
    });
  });
  W.slot_labels.forEach((lab, c) => { svg += `<text x="${lw + c * cellW + cellW / 2}" y="${W.class_ids.length * cellH + 14}" text-anchor="middle" font-size="10" fill="#3d4d6a">${esc(lab.slice(0, 2))}</text>`; });
  svg += `<text x="${lw + (cellW * W.slot_labels.length) / 2}" y="${W.class_ids.length * cellH + 30}" text-anchor="middle" font-size="10.5" fill="#3d4d6a">слот (час начала)</text></svg>`;
  const total = W.scenarios.reduce((acc, s) => acc, 0);
  const rows = W.scenarios.map((s) => {
    const enabled = wl.enabled[s.id] !== false;
    return `<tr><td class="left"><label class="rc-check" style="padding:0;min-height:0"><input type="checkbox" data-wl-enable="${s.id}" ${enabled ? 'checked' : ''} aria-label="Включить сценарий ${esc(s.id)}"> ${esc(s.id)}</label></td>
      <td><input type="number" step="0.01" min="0" max="1" data-wl-prob="${s.id}" value="${wl.probabilities[s.id] ?? s.probability}" style="width:76px;min-height:34px" aria-label="Вероятность ${esc(s.id)}"></td>
      <td>${fmtInt(Math.round(s.total * scale))}</td></tr>`;
  }).join('');
  const eN = W.expected_per_slot.map((v) => v * scale);
  $('#workload-body').innerHTML = `
    <div class="rc-row">${workloadModified() ? '<span class="rc-badge warn">изменено относительно гл. 4</span>' : '<span class="rc-badge ok">пресет «Гл. 4» (только чтение)</span>'}</div>
    <div class="rc-field"><label for="wl-scenario">Сценарий для теплокарты</label><select id="wl-scenario">${W.scenarios.map((s) => `<option value="${s.id}" ${s.id === sc.id ? 'selected' : ''}>${esc(s.id)} · p = ${fmt(s.probability, 2)}</option>`).join('')}</select></div>
    <div>${svg}</div>
    <p class="rc-hint">Поступления заявок по классам × 8 слотов (детерминированные матрицы arrivals_by_class из default_config.yaml; это и есть поток заявок гл. 4).</p>
    <div class="rc-table-wrap"><table class="rc-table"><thead><tr><th class="left">Сценарий</th><th>p</th><th>Заявок</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p class="rc-hint">E[N] по слотам: ${eN.map((v) => fmt(v, 1)).join(' · ')} (итого ${fmt(eN.reduce((a, b) => a + b, 0), 1)}). Вероятности нормируются на 1 по включённым сценариям.</p>
    <div class="rc-field"><label for="wl-scale">Множитель интенсивности ×${fmt(scale, 2)}</label>
      <div class="rc-slider"><input id="wl-scale" type="range" min="0.5" max="2" step="0.05" value="${scale}"><button class="button small" type="button" id="wl-reset">Вернуть гл. 4</button></div></div>`;
  void total;
}

function bindForm() {
  const aside = $('#rc-aside');
  aside.addEventListener('change', (e) => {
    const t = e.target; const f = state.form;
    if (t.dataset.strategy) { if (t.checked) f.strategies.add(t.dataset.strategy); else f.strategies.delete(t.dataset.strategy); }
    else if (t.dataset.param) f.params[t.dataset.param] = t.value;
    else if (t.id === 'seeds-mode') { f.seedsMode = t.value; renderParams(); }
    else if (t.id === 'p-seed') f.seed = t.value;
    else if (t.id === 'p-repeats') f.repeats = t.value;
    else if (t.id === 'p-seeds') f.seedsList = t.value;
    else if (t.id === 'p-noise') f.noise_reevals = t.value;
    else if (t.id === 'p-K') f.landscape_K = t.value;
    else if (t.id === 'p-trace') f.trace = t.checked;
    else if (t.id === 'wl-scenario') { f.scenarioView = t.value; renderWorkload(); }
    else if (t.dataset.wlEnable) { f.workload.enabled[t.dataset.wlEnable] = t.checked; renderWorkload(); }
    else if (t.dataset.wlProb) { f.workload.probabilities[t.dataset.wlProb] = t.value; renderWorkload(); }
    else if (t.id === 'wl-scale') { f.workload.scale = Number(t.value); renderWorkload(); }
    updateEstimate();
  });
  aside.addEventListener('input', (e) => {
    if (e.target.id === 'wl-scale') { state.form.workload.scale = Number(e.target.value); const l = $('label[for="wl-scale"]'); if (l) l.textContent = `Множитель интенсивности ×${fmt(e.target.value, 2)}`; }
  });
  aside.addEventListener('click', (e) => {
    if (e.target.id === 'btn-reset') { const keep = state.form.scenarioView; state.form = defaultForm(); state.form.scenarioView = keep; renderForm(); }
    if (e.target.id === 'wl-reset') { state.form.workload = { scale: 1, probabilities: {}, enabled: {} }; renderWorkload(); updateEstimate(); }
  });
  $('#btn-run').addEventListener('click', () => startRun(buildRequest()));
  $('#btn-table12').addEventListener('click', () => startRun({ mode: 'table12' }));
  $('#btn-stop').addEventListener('click', stopRun);
}

function renderForm() {
  renderStrategies(); renderParams(); renderWorkload(); updateEstimate(); lockForm(isRunning());
}
function isRunning() { return state.run && ['queued', 'running'].includes(state.run.status); }
function lockForm(lock) {
  $('#rc-aside').querySelectorAll('input, select, #btn-reset, #wl-reset').forEach((el) => { el.disabled = lock; });
  $('#btn-run').disabled = lock; $('#btn-table12').disabled = lock; $('#btn-stop').disabled = !lock;
}

function renderEnv() {
  const e = state.meta.environment;
  $('#env-body').innerHTML = `<div>python <code>${esc(e.python)}</code> · numpy <code>${esc(e.numpy)}</code></div>
    <div>эталон получен на python ${esc(e.tested.python)} / numpy ${esc(e.tested.numpy)}${e.numpy !== e.tested.numpy ? ' — <strong style="color:#6f540b">версии отличаются, 298,67 не гарантировано</strong>' : ''}</div>
    <div>приложение ${esc(e.app_version)} · контур ${esc(e.rc_version)} · коммит <code>${esc(e.git_commit || '—')}</code></div>
    <div>optimize.py ${e.optimize_sha256_ok ? 'совпадает с проверенной версией (sha256)' : '<strong>изменён — реплика требует сверки</strong>'}</div>`;
}

/* ------------------------------------------------------------------ прогон */
async function startRun(body, force = false) {
  try {
    const payload = await api(`${API}/runs`, { method: 'POST', body: JSON.stringify({ ...body, force }) });
    state.lastPost = { body, existing: payload.existing };
    if (payload.existing) showStatus('Такой прогон уже есть в журнале (тот же config_hash) — открываю его. Кнопка «Пересчитать» запустит заново.', 'info');
    else showStatus(`Задание поставлено в очередь: ≈ ${fmtInt(payload.est_evals)} вычислений F, ≈ ${fmt(payload.est_seconds, 0)} с.`, 'success');
    await openRun(payload.run_id, true);
  } catch (err) {
    showStatus(err.message, 'error', true);
  }
}

async function stopRun() {
  if (!state.runId) return;
  try {
    await api(`${API}/runs/${state.runId}/cancel`, { method: 'POST' });
    showStatus('Прогон остановлен.', 'info');
    await openRun(state.runId);
  } catch (err) { showStatus(err.message, 'error'); }
}

async function openRun(runId, fresh = false) {
  window.clearTimeout(state.poll);
  if (runId !== state.runId || fresh) { state.frames = []; state.lastFrame = -1; state.analysis = null; state.pcaIter = null; }
  state.runId = runId;
  if (!fresh && state.lastPost && state.lastPost.runId !== runId) state.lastPost = null;
  if (state.lastPost) state.lastPost.runId = runId;
  history.replaceState(null, '', `/research-contour#run=${runId}`);
  state.run = await api(`${API}/runs/${runId}`);
  if (state.run.status === 'done') {
    state.analysis = await api(`${API}/runs/${runId}/analysis`).catch(() => null);
    const r = state.run.results || {};
    if (!r[state.convStrategy]) state.convStrategy = r.hybrid_bpso ? 'hybrid_bpso' : (r.bpso_pure ? 'bpso_pure' : 'hybrid_bpso');
  }
  renderAll();
  if (isRunning()) pollRun();
}

async function pollRun() {
  window.clearTimeout(state.poll);
  try {
    const fr = await api(`${API}/runs/${state.runId}/frames?after=${state.lastFrame}`);
    if (fr.frames.length) { state.frames.push(...fr.frames); state.lastFrame = fr.last; }
    state.run.status = fr.status;
    state.run.progress = fr.progress;
    if (['done', 'failed', 'cancelled'].includes(fr.status)) {
      await openRun(state.runId);
      if (fr.status === 'done') showStatus('Прогон завершён.', 'success');
      if (state.tab === 'journal') loadJournal();
      return;
    }
    renderStatus();
    renderLive();
  } catch (err) {
    showStatus(err.message, 'error');
  }
  state.poll = window.setTimeout(pollRun, 500);
}

function primaryStrategy() {
  const r = (state.run && state.run.results) || {};
  return ['hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search', 'greedy', 'conservative'].find((s) => r[s]) || null;
}

function badgeHtml() {
  const run = state.run;
  if (!run || run.status !== 'done') return '';
  const m = run.matches_reference || {};
  if (m.applicable && m.table12) {
    const h = (run.deterministic_table12 || []).find((r) => r.strategy === 'hybrid_bpso');
    return `<span class="rc-badge ok" id="match-badge">✓ Совпадает с запиской: F = ${fmt(h ? h.objective_total : 298.67, 2)} (табл. 13)</span>`;
  }
  if (m.applicable) return `<span class="rc-badge err" id="match-badge">Не совпадает с запиской: ${m.deviations.map((d) => `${stratLabel(d.strategy)}.${d.metric} ${fmt(d.got)} ≠ ${fmt(d.expected)}`).join('; ')} — проверьте версии numpy/python (блок «Окружение»)</span>`;
  return '<span class="rc-badge grey" id="match-badge">параметры изменены — сравнение с запиской не применимо</span>';
}

function statusLabel(s) { return { queued: 'в очереди', running: 'идёт расчёт', done: 'готово', failed: 'ошибка', cancelled: 'отменён' }[s] || s; }
function statusTone(s) { return { done: 'ok', failed: 'err', cancelled: 'grey', running: 'ref', queued: 'grey' }[s] || 'grey'; }

function renderStatus() {
  const run = state.run; const bar = $('#statusbar');
  if (!run) {
    bar.innerHTML = '<span class="rc-badge grey">прогон не выбран</span>';
    return;
  }
  let progress = '';
  if (isRunning()) {
    const p = run.progress || {};
    const frac = p.steps ? Math.min(1, ((p.step || 0) + (p.iterations ? (p.iteration || 0) / p.iterations : 0)) / p.steps) : 0;
    progress = `<div class="rc-progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(frac * 100)}" aria-label="Прогресс расчёта"><span style="width:${(frac * 100).toFixed(1)}%"></span></div>
      <span class="rc-hint" style="margin:0">${run.status === 'queued' ? `в очереди${run.queue_position ? ` (позиция ${run.queue_position})` : ''}` : `${esc(stratLabel(p.strategy))} · seed ${esc(p.seed ?? '—')} (${(p.seed_index ?? 0) + 1}/${p.seed_total || '—'}) · итерация ${p.iteration ?? 0}/${p.iterations ?? '—'} · ${fmt(p.elapsed_s || 0, 1)} с${p.phase ? ` · ${p.phase === 'noise' ? 'повторные оценки' : 'срез ландшафта'}` : ''}`}</span>`;
  }
  bar.innerHTML = `<span class="rc-badge ${statusTone(run.status)}">${statusLabel(run.status)}</span>
    <span class="rc-hint" style="margin:0">Прогон <code>${esc(run.run_id)}</code> · ${esc(fmtTime(run.created_at))} · seed: ${esc((run.seeds || []).join(', '))}${run.is_reference ? ' · <span class="rc-badge ref">эталон табл. 13</span>' : ''}</span>
    ${badgeHtml()} ${progress}
    ${run.status === 'failed' ? `<div class="rc-error" style="flex-basis:100%">Задание завершилось с ошибкой: ${esc(run.error || '')}</div>` : ''}
    ${run.status === 'cancelled' ? `<div class="rc-hint" style="flex-basis:100%">${esc(run.error || 'Отменено.')}</div>` : ''}`;
}

function renderSummary() {
  const run = state.run; const node = $('#summary');
  if (!run || run.status !== 'done') {
    if (isRunning()) {
      const last = state.frames[state.frames.length - 1];
      node.innerHTML = last ? kpi('gbest (текущий)', fmt(last.gbest), `${stratLabel(last.strategy)}, seed ${last.seed}`) + kpi('итерация', `${last.iteration}`, `кадров получено: ${state.frames.length}`) + kpi('вычислений F', fmtInt(last.evals), 'в текущем запуске') : kpi('ожидание', '—', 'первый кадр появится через ≈ 1 с');
    } else node.innerHTML = '';
    return;
  }
  const s = primaryStrategy();
  const entry = run.results[s]; const ps = entry.per_seed[0]; const sum = entry.summary;
  const multi = entry.per_seed.length > 1;
  const sub = (d) => (multi && d && d.sd !== null && d.sd !== undefined ? `среднее ${fmt(d.mean)} ± ${fmt(d.sd)} (n = ${d.n})` : `seed ${ps.seed}`);
  node.innerHTML = [
    kpi('gbest — лучшее значение роя', ps.gbest !== null && ps.gbest !== undefined ? fmt(ps.gbest) : '—', sum.gbest ? sub(sum.gbest) : 'не рой'),
    kpi('отчётное F_total', fmt(ps.metrics.objective_total), sub(sum.objective_total)),
    kpi('E[F]', fmt(ps.metrics.objective_mean), sub(sum.objective_mean)),
    kpi('CVaR₀,₉', fmt(ps.metrics.objective_cvar), sub(sum.objective_cvar)),
    kpi('вычислений F', fmtInt(ps.evals), multi ? `среднее ${fmtInt(sum.evals.mean)}` : stratLabel(s)),
    kpi('итерация посл. улучшения', ps.last_improvement_iter ?? '—', ps.improvements !== undefined ? `улучшений gbest: ${ps.improvements}` : ''),
    kpi('время', `${fmt(run.timing.total_s, 1)} с`, run.timing.max_rss_mb ? `память воркера ${fmt(run.timing.max_rss_mb, 0)} МБ` : ''),
  ].join('');
  node.insertAdjacentHTML('afterbegin', `<div class="rc-hint" style="grid-column:1/-1;margin:0">Сводка — ${esc(stratLabel(s))}, первый seed прогона (${ps.seed}). Целевая функция стохастична (repair_plan использует ГСЧ), поэтому повторная оценка плана gbest даёт отчётное F, отличное от gbest.</div>`);
}
function kpi(k, v, s) { return `<div class="rc-kpi"><div class="k">${esc(k)}</div><div class="v">${esc(String(v))}</div><div class="s">${esc(s || '')}</div></div>`; }

function renderActions() {
  const run = state.run; const node = $('#result-actions');
  if (!run) { node.innerHTML = ''; return; }
  const done = run.status === 'done';
  node.innerHTML = `
    ${done ? `<button class="button small" type="button" data-act="export-json">JSON</button>
      <button class="button small" type="button" data-act="export-csv">CSV (сводка)</button>
      <button class="button small" type="button" data-act="export-zip">ZIP для приложения к записке</button>` : ''}
    ${done && isAdmin() ? '<button class="button small primary" type="button" data-act="apply">Применить к планировщику</button>' : ''}
    <button class="button small" type="button" data-act="repeat">Повторить с этими параметрами</button>
    ${state.lastPost && state.lastPost.existing ? '<button class="button small" type="button" data-act="force">Пересчитать</button>' : ''}
    <a class="button small" href="/metaplanner">Открыть в MetaPlanner</a>
    ${run.reproduce ? `<div class="rc-hint" style="flex-basis:100%;margin:4px 0 0">Воспроизвести из консоли: <code class="rc-mono" style="white-space:pre-wrap;word-break:break-all">${esc(run.reproduce)}</code></div>` : ''}`;
}

function onAction(act) {
  const run = state.run;
  if (act === 'export-json') download(`${API}/runs/${run.run_id}/export?format=json`, `run_${run.run_id}.json`).catch((e) => showStatus(e.message, 'error'));
  if (act === 'export-csv') download(`${API}/runs/${run.run_id}/export?format=csv&table=summary`, 'summary.csv').catch((e) => showStatus(e.message, 'error'));
  if (act === 'export-zip') openZipModal();
  if (act === 'apply') openApplyModal();
  if (act === 'repeat') loadRequestIntoForm(run.request);
  if (act === 'force' && state.lastPost) startRun(state.lastPost.body, true);
}

function loadRequestIntoForm(req) {
  if (!req) return;
  const f = defaultForm();
  f.strategies = new Set(req.strategies);
  Object.keys(f.params).forEach((k) => { if (req.params && req.params[k] !== undefined) f.params[k] = req.params[k]; });
  const seeds = req.seeds || [42];
  const preset = state.meta.preset_seeds;
  if (seeds.length === preset.length && seeds.every((s, i) => s === preset[i])) f.seedsMode = 'preset';
  else if (seeds.length === 1) { f.seedsMode = 'single'; f.seed = seeds[0]; } else { f.seedsMode = 'list'; f.seedsList = seeds.join(', '); }
  f.noise_reevals = req.noise_reevals ?? f.noise_reevals; f.landscape_K = req.landscape_K ?? f.landscape_K; f.trace = req.trace !== false;
  if (req.workload) f.workload = { scale: req.workload.scale ?? 1, probabilities: { ...(req.workload.probabilities || {}) }, enabled: { ...(req.workload.enabled || {}) } };
  state.form = f;
  renderForm();
  showStatus('Параметры прогона загружены в форму — проверьте и нажмите «Запустить».', 'info');
  document.getElementById('panel-params').open = true;
}

/* ------------------------------------------------------------------ вкладки */
const TABS = [
  ['conv', 'Сходимость'], ['div', 'Разнообразие'], ['traj', 'Траектории 2D/3D'], ['land', 'Ландшафт'],
  ['rast', 'Растригин'], ['cmp', 'Сравнение стратегий'], ['journal', 'Журнал'], ['applied', 'Применения'],
];
function renderTabs() {
  const tabs = TABS.filter(([id]) => id !== 'applied' || isAdmin());
  $('#tabs').innerHTML = tabs.map(([id, label]) => `<button class="rc-tab" role="tab" type="button" id="tab-${id}" aria-controls="panel-${id}" aria-selected="${state.tab === id}" data-tab="${id}">${esc(label)}</button>`).join('');
  $('#tabpanels').innerHTML = tabs.map(([id]) => `<section class="rc-tabpanel rc-card" role="tabpanel" id="panel-${id}" aria-labelledby="tab-${id}" ${state.tab === id ? '' : 'hidden'}></section>`).join('');
}
function selectTab(id) {
  state.tab = id;
  document.querySelectorAll('.rc-tab').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.tab === id)));
  document.querySelectorAll('.rc-tabpanel').forEach((p) => { p.hidden = p.id !== `panel-${id}`; });
  if (id === 'journal') loadJournal();
  if (id === 'applied') loadApplied();
  Object.values(state.charts).forEach((c) => { if (c.type === '3d' && c.redraw) c.redraw(); });
  document.querySelectorAll(`#panel-${id} canvas[data-chart]`).forEach((cv) => { const c = state.charts[cv.dataset.chart]; if (c && !c.redraw) mount3D(cv.dataset.chart); else if (c) c.redraw(); });
}

function emptyState(text) {
  return `<div class="rc-empty">${text}</div>`;
}
const NO_RUN = '<strong>Прогонов пока нет.</strong> Нажмите «Воспроизвести таблицу 13» — запустятся три стратегии таблицы 13 с параметрами из default_config.yaml (≈ 5 с), графики появятся здесь по мере расчёта. Журнал прошлых прогонов — на вкладке «Журнал».';

function renderAll() {
  renderStatus(); renderSummary(); renderActions(); lockForm(isRunning());
  state.charts = {};
  ['conv', 'div', 'traj', 'land', 'rast', 'cmp'].forEach((id) => {
    const panel = $(`#panel-${id}`);
    if (!panel) return;
    try {
      panel.innerHTML = ({ conv: renderConv, div: renderDiv, traj: renderTraj, land: renderLand, rast: renderRast, cmp: renderCmp })[id]();
    } catch (err) {
      panel.innerHTML = `<div class="rc-error">Не удалось построить вкладку: ${esc(err.message)}</div>`;
      console.warn(err); // eslint-disable-line no-console
    }
  });
  if (state.tab === 'journal') loadJournal();
  if (state.tab === 'applied') loadApplied();
  document.querySelectorAll('.rc-tabpanel:not([hidden]) canvas[data-chart]').forEach((cv) => mount3D(cv.dataset.chart));
}

function renderLive() {
  renderSummary();
  if (state.tab === 'conv' || state.tab === 'div') {
    const panel = $(`#panel-${state.tab}`);
    panel.innerHTML = state.tab === 'conv' ? renderConv() : renderDiv();
  }
}

/* ---------- сходимость */
function swarmChoices() {
  const r = (state.run && state.run.results) || {};
  const req = (state.run && state.run.strategies) || [];
  return ['hybrid_bpso', 'bpso_pure'].filter((s) => r[s] || req.includes(s));
}
function historyFor(strategy) {
  if (state.analysis && state.analysis.history && state.analysis.history[strategy]) return state.analysis.history[strategy];
  return state.frames.filter((f) => f.strategy === strategy && f.seed_index === 0);
}
function perSeedHistories(strategy) {
  const r = state.run && state.run.results && state.run.results[strategy];
  if (r) return r.per_seed.map((p) => ({ seed: p.seed, gbest: p.gbest_history }));
  const by = {};
  state.frames.filter((f) => f.strategy === strategy).forEach((f) => { (by[f.seed] = by[f.seed] || []).push(f.gbest); });
  return Object.entries(by).map(([seed, g]) => ({ seed: Number(seed), gbest: g }));
}
function strategySelect() {
  const ch = swarmChoices();
  if (ch.length < 2) return '';
  return `<label class="rc-field" style="max-width:260px"><span class="rc-hint">Стратегия роя</span><select data-conv-strategy>${ch.map((s) => `<option value="${s}" ${state.convStrategy === s ? 'selected' : ''}>${esc(stratLabel(s))}</option>`).join('')}</select></label>`;
}
function renderConv() {
  if (!state.run) return emptyState(NO_RUN);
  const ch = swarmChoices();
  if (!ch.length) return emptyState('В этом прогоне нет стратегий роя (гибридная BPSO или BPSO без ЛП) — графики сходимости не строятся.');
  const strategy = ch.includes(state.convStrategy) ? state.convStrategy : ch[0];
  const hist = historyFor(strategy);
  if (!hist.length) return emptyState(isRunning() ? 'Ждём первые кадры расчёта…' : 'Кадры по итерациям не сохранялись (опция «Сохранять кадры» выключена).');
  const run = state.run;
  const reported = run.results && run.results[strategy] ? run.results[strategy].per_seed[0].metrics.objective_total : null;
  const seed0 = (run.seeds || [42])[0];
  const left = registerSvg('conv-seed', `Сходимость, seed ${seed0} (${stratLabel(strategy)})`, () => lineChart({
    id: 'conv-seed', title: `Сходимость BPSO, seed ${seed0}`, xLabel: 'итерация', yLabel: 'F_total',
    series: [
      { name: 'лучшее значение роя gbest', color: '#b63d3d', points: hist.map((h) => [h.iteration, h.gbest]), step: true, width: 2.4, marker: 'circle' },
      { name: 'среднее pbest по частицам', color: '#1f6fd6', points: hist.map((h) => [h.iteration, h.pbest_mean]) },
      { name: 'среднее текущих значений', color: '#5f7396', dash: '6 4', points: hist.map((h) => [h.iteration, h.cur_mean]) },
    ],
    hlines: reported !== null ? [{ y: reported, label: `повторная оценка gbest = ${fmt(reported)}`, color: '#182848', dash: '2 3' }] : [],
  }), () => 'iteration;gbest;pbest_mean;cur_mean\r\n' + hist.map((h) => [h.iteration, h.gbest, h.pbest_mean, h.cur_mean].join(';')).join('\r\n'));
  const seeds = perSeedHistories(strategy).filter((s) => s.gbest && s.gbest.length);
  let right = '';
  if (seeds.length > 1) {
    const T = Math.max(...seeds.map((s) => s.gbest.length));
    const full = seeds.filter((s) => s.gbest.length === T);
    const mean = []; const lo = []; const hi = [];
    for (let t = 0; t < T; t += 1) {
      const vals = full.map((s) => s.gbest[t]);
      if (!vals.length) continue;
      mean.push([t, vals.reduce((a, b) => a + b, 0) / vals.length]); lo.push([t, Math.min(...vals)]); hi.push([t, Math.max(...vals)]);
    }
    right = registerSvg('conv-seeds', `gbest по всем seed (${stratLabel(strategy)})`, () => lineChart({
      id: 'conv-seeds', title: `gbest по ${seeds.length} запускам`, xLabel: 'итерация', yLabel: 'F_total (gbest)',
      series: seeds.map((s) => ({ points: s.gbest.map((v, t) => [t, v]), color: STRATEGY_COLORS[strategy], width: 1, opacity: 0.3 }))
        .concat(full.length > 1 ? [{ name: `среднее gbest по ${full.length} запускам`, color: STRATEGY_COLORS[strategy], width: 2.6, points: mean }] : []),
      bands: full.length > 1 ? [{ name: 'min–max по запускам', color: STRATEGY_COLORS[strategy], lo, hi }] : [],
    }), () => 'iteration;' + seeds.map((s) => `seed_${s.seed}`).join(';') + '\r\n' + Array.from({ length: T }, (_, t) => [t, ...seeds.map((s) => s.gbest[t] ?? '')].join(';')).join('\r\n'));
  }
  return `${strategySelect()}<div class="rc-chart-grid">${chartBox('conv-seed', 'а) прогон первого seed', left, 'Ступенчатая линия — gbest; пунктир — отчётное значение F (повторная оценка итогового плана, как возвращает optimize()). Аналог рис. Ж.3 а.')}
    ${right ? chartBox('conv-seeds', `б) ${seeds.length} запусков`, right, 'Тонкие линии — отдельные seed; толстая — среднее; полоса — min–max. Аналог рис. Ж.3 б.') : `<div class="rc-chart">${emptyState('б) Разброс по запускам строится, когда в прогоне больше одного seed: выберите «11 предустановленных seed» в блоке «Параметры».')}</div>`}</div>`;
}

/* ---------- разнообразие */
function renderDiv() {
  if (!state.run) return emptyState(NO_RUN);
  const ch = swarmChoices();
  if (!ch.length) return emptyState('В этом прогоне нет стратегий роя — меры разнообразия не считаются.');
  const strategy = ch.includes(state.convStrategy) ? state.convStrategy : ch[0];
  const hist = historyFor(strategy);
  if (!hist.length) return emptyState(isRunning() ? 'Ждём первые кадры расчёта…' : 'Кадры по итерациям не сохранялись.');
  const vmax = Math.max(...hist.map((h) => h.vabs)) * 1.1;
  const svg = registerSvg('diversity', `Разнообразие роя (${stratLabel(strategy)})`, () => lineChart({
    id: 'diversity', title: 'Разнообразие роя BPSO', xLabel: 'итерация', yLabel: 'мера разнообразия (D_H, D_g — доля бит; H — бит)', yRange: [0, 1.05],
    y2: { label: 'средний |v|', range: [0, vmax] },
    series: [
      { name: 'D_H — среднее попарное расстояние Хэмминга / 272', color: '#1f6fd6', marker: 'circle', points: hist.map((h) => [h.iteration, h.D_H]) },
      { name: 'D_g — среднее расстояние до gbest / 272', color: '#b4432b', marker: 'square', dash: '6 3', points: hist.map((h) => [h.iteration, h.D_g]) },
      { name: 'H — средняя энтропия бита, бит', color: '#2c7a4b', marker: 'triangle', points: hist.map((h) => [h.iteration, h.H]) },
      { name: '|v| — средний модуль скорости (правая ось)', color: '#182848', dash: '2 3', axis: 'right', points: hist.map((h) => [h.iteration, h.vabs]) },
    ],
  }), () => 'iteration;D_H;D_g;H;vabs\r\n' + hist.map((h) => [h.iteration, h.D_H, h.D_g, h.H, h.vabs].join(';')).join('\r\n'));
  const h0 = hist[0]; const hT = hist[hist.length - 1];
  return `${strategySelect()}${chartBox('diversity', 'Разнообразие и скорость роя', svg,
    `Первый seed прогона. D_H ${fmt(h0.D_H, 3)} → ${fmt(hT.D_H, 3)}; D_g ${fmt(h0.D_g, 3)} → ${fmt(hT.D_g, 3)}; H ${fmt(h0.H, 3)} → ${fmt(hT.H, 3)}; |v| ${fmt(h0.vabs, 3)} → ${fmt(hT.vabs, 3)}. Аналог рис. Ж.4.`)}`;
}

/* ---------- траектории PCA */
function renderTraj() {
  if (!state.run) return emptyState(NO_RUN);
  const pca = state.analysis && state.analysis.pca;
  if (!pca) return emptyState(isRunning() ? 'Проекция PCA строится по завершении прогона (нужны позиции всех частиц на всех итерациях).' : 'В этом прогоне нет данных PCA (нужна стратегия роя и включённые кадры).');
  const T = pca.iterations;
  if (state.pcaIter === null || state.pcaIter > T) state.pcaIter = T;
  const allF = pca.F.flat();
  const sorted = allF.slice().sort((a, b) => a - b);
  const vmax = sorted[Math.floor(0.95 * (sorted.length - 1))]; const vmin = sorted[0];
  const ev = pca.explained.map((v) => fmt(v * 100, 1));
  const svg2d = () => {
    const t = state.pcaIter;
    const pts = [];
    for (let it = 0; it <= t; it += 1) {
      pca.Y[it].forEach((y, i) => pts.push({ x: y[0], y: y[1], color: viridis((Math.min(pca.F[it][i], vmax) - vmin) / (vmax - vmin || 1)), r: it === t ? 3.6 : 2.2, opacity: it === t ? 0.95 : 0.45 }));
    }
    const lines = SHOW_PARTICLES.filter((k) => k < pca.particles).map((k) => ({ pts: pca.Y.slice(0, t + 1).map((y) => y[k]), color: '#3d4d6a', width: 1 }));
    lines.push({ pts: pca.gbest.slice(0, t + 1), color: '#b63d3d', width: 2.2 });
    const marks = SHOW_PARTICLES.filter((k) => k < pca.particles).map((k) => ({ x: pca.Y[0][k][0], y: pca.Y[0][k][1], shape: 'square', color: '#f2a33a', r: 4.5 }));
    marks.push({ x: pca.Y[0][0][0], y: pca.Y[0][0][1], shape: 'diamond', color: '#3fd0e0', r: 6 });
    marks.push({ x: pca.Y[0][1][0], y: pca.Y[0][1][1], shape: 'diamond', color: '#d04fc4', r: 6 });
    marks.push({ x: pca.gbest[t][0], y: pca.gbest[t][1], shape: 'star', color: '#e03a3a', r: 8 });
    return scatterChart({
      id: 'pca2d', title: `PCA-проекция позиций частиц, итерация ${t}`, xLabel: `ГК1 (${ev[0]} % дисперсии)`, yLabel: `ГК2 (${ev[1]} % дисперсии)`, height: 400,
      points: pts, lines, marks, colorbar: { min: vmin, max: vmax, label: 'F_total' },
      legend: [{ label: 'траектории 5 частиц', color: '#3d4d6a' }, { label: 'траектория gbest', color: '#b63d3d' }, { label: 'старт частиц', kind: 'marker', shape: 'square', color: '#f2a33a' },
        { label: 'стартовый жадный план', kind: 'marker', shape: 'diamond', color: '#3fd0e0' }, { label: 'стартовый консервативный', kind: 'marker', shape: 'diamond', color: '#d04fc4' }, { label: 'gbest', kind: 'marker', shape: 'star', color: '#e03a3a' }],
    });
  };
  const s2 = registerSvg('pca2d', 'Траектории частиц в проекции PCA (2D)', svg2d);
  const s3 = register3D('pca3d', 'Траектории в пространстве PC1 × PC2 × F', () => {
    const t = state.pcaIter;
    const points = [];
    for (let it = 0; it <= t; it += 1) pca.Y[it].forEach((y, i) => points.push({ p: [y[0], y[1], Math.min(pca.F[it][i], vmax)], color: viridis((Math.min(pca.F[it][i], vmax) - vmin) / (vmax - vmin || 1)), r: 2.2 }));
    const hist = historyFor(pca.strategy || 'hybrid_bpso');
    const gline = pca.gbest.slice(0, t + 1).map((g, it) => [g[0], g[1], hist[it] ? hist[it].gbest : vmin]);
    const xs = pca.Y.flat().map((y) => y[0]); const ys = pca.Y.flat().map((y) => y[1]);
    return { ranges: { x: [Math.min(...xs), Math.max(...xs)], y: [Math.min(...ys), Math.max(...ys)], z: [vmin, vmax] }, points, lines: [{ pts: gline, color: '#e03a3a', width: 2.4 }], axes: { x: 'ГК1', y: 'ГК2', z: 'F_total' },
      legend: [{ label: 'позиции частиц (цвет — F_total)', color: '#26828e' }, { label: 'траектория gbest', color: '#e03a3a', kind: 'line' }] };
  }, { az: -0.9, el: 0.55 });
  return `<div class="rc-row" style="margin-bottom:10px">
      <label class="rc-field" style="flex:1 1 260px"><span class="rc-hint">Итерация: <strong id="pca-it-label">${state.pcaIter}</strong> из ${T}</span><input type="range" min="0" max="${T}" step="1" value="${state.pcaIter}" data-pca-iter aria-label="Итерация"></label>
      <button class="button small" type="button" data-pca-play>${state.pcaTimer ? 'Пауза' : '▶ Воспроизвести'}</button></div>
    <div class="rc-chart-grid">${chartBox('pca2d', 'Проекция на ГК1 × ГК2', s2, `Первые две компоненты объясняют ${ev[0]} % + ${ev[1]} % дисперсии — проекция иллюстративна. Цвет — F_total (значения выше 95-го перцентиля срезаны). Аналог рис. Ж.5.`)}
    ${chartBox('pca3d', '3D: ГК1 × ГК2 × F_total', s3, 'Поворот — перетаскиванием мышью или пальцем. Красная линия — значение gbest по итерациям.')}</div>`;
}
function setPcaIter(v) {
  state.pcaIter = Number(v);
  const lab = $('#pca-it-label'); if (lab) lab.textContent = String(v);
  const sl = document.querySelector('[data-pca-iter]'); if (sl) sl.value = v;
  rerender('pca2d');
  const c = state.charts.pca3d; if (c && c.redraw) c.redraw();
}
function togglePcaPlay() {
  if (state.pcaTimer) { window.clearInterval(state.pcaTimer); state.pcaTimer = 0; } else {
    const T = state.analysis.pca.iterations;
    if (state.pcaIter >= T) setPcaIter(0);
    state.pcaTimer = window.setInterval(() => {
      if (state.pcaIter >= T) { window.clearInterval(state.pcaTimer); state.pcaTimer = 0; const b = document.querySelector('[data-pca-play]'); if (b) b.textContent = '▶ Воспроизвести'; return; }
      setPcaIter(state.pcaIter + 1);
    }, 220);
  }
  const b = document.querySelector('[data-pca-play]'); if (b) b.textContent = state.pcaTimer ? 'Пауза' : '▶ Воспроизвести';
}

/* ---------- ландшафт */
function renderLand() {
  if (!state.run) return emptyState(NO_RUN);
  const land = state.analysis && state.analysis.landscape;
  if (!land) return emptyState(isRunning() ? 'Срез ландшафта считается в конце прогона.' : 'В этом прогоне срез не считался (нужна стратегия роя и включённые кадры).');
  const K = land.K; const Z = land.Z;
  const [ia, ib] = land.argmin;
  const s2 = registerSvg('land2d', 'Срез ландшафта около gbest (2D)', () => heatmap({
    id: 'land2d', title: 'Срез ландшафта F_total около gbest', Z, x0: -0.5, x1: K + 0.5, y0: -0.5, y1: K + 0.5, colorLabel: 'F_total',
    xLabel: 'β — число инвертированных бит по направлению D2', yLabel: 'α — по направлению D1', height: 420,
    overlay: (f) => markerSvg('star', f.sx(0), f.sy(0), 9, '#e03a3a') + markerSvg('circle', f.sx(ib), f.sy(ia), 6, '#fff'),
    legend: [{ label: `план gbest (0; 0): ${fmt(land.z00)}`, kind: 'marker', shape: 'star', color: '#e03a3a' }, { label: `минимум на срезе (${ia}; ${ib}): ${fmt(land.zmin)}`, kind: 'marker', shape: 'circle', color: '#fff' }],
  }), () => 'alpha\\beta;' + Z[0].map((_, b) => b).join(';') + '\r\n' + Z.map((row, a) => [a, ...row].join(';')).join('\r\n'));
  const idx = Array.from({ length: K + 1 }, (_, i) => i);
  const s3 = register3D('land3d', 'Срез ландшафта около gbest (3D)', () => ({
    ranges: { x: [0, K], y: [0, K], z: [land.zmin, land.zmax] }, surface: { xs: idx, ys: idx, Z },
    points: [{ p: [0, 0, land.z00], color: '#e03a3a', r: 6, shape: 'star' }], axes: { x: 'β (D2)', y: 'α (D1)', z: 'F_total' },
    legend: [{ label: 'план gbest', color: '#e03a3a' }],
  }), { az: 2.3, el: 0.5 });
  return `<div class="rc-chart-grid">${chartBox('land2d', 'а) 2D-карта', s2, `(K+1)² = ${(K + 1) ** 2} точек, в каждой фиксированный ГСЧ seed ${land.eval_seed} (как landscape_slice.py); направления — перестановка с seed ${land.direction_seed}. z₀₀ = ${fmt(land.z00)}, минимум ${fmt(land.zmin)} в (${ia}; ${ib}), максимум ${fmt(land.zmax)}. Аналог рис. Ж.6.`)}
    ${chartBox('land3d', 'б) 3D-поверхность', s3, 'Поворот — перетаскиванием.')}</div>
    <div class="rc-row" style="margin-top:12px"><label class="rc-field" style="max-width:160px"><span class="rc-hint">K (бит по направлению)</span><input type="number" min="5" max="30" value="${K}" id="land-K"></label>
      <label class="rc-field" style="max-width:180px"><span class="rc-hint">seed направлений</span><input type="number" min="0" value="${land.direction_seed}" id="land-dseed"></label>
      <button class="button small" type="button" data-land-recompute>Пересчитать срез</button></div>`;
}
async function recomputeLandscape() {
  try {
    const K = Number($('#land-K').value); const d = Number($('#land-dseed').value);
    showStatus('Считаю срез ландшафта…', 'info', true);
    const out = await api(`${API}/landscape`, { method: 'POST', body: JSON.stringify({ run_id: state.runId, K, direction_seed: d }) });
    state.analysis.landscape = out;
    $('#panel-land').innerHTML = renderLand();
    mount3D('land3d');
    showStatus(`Срез готов за ${fmt(out.elapsed_s, 1)} с.`, 'success');
  } catch (err) { showStatus(err.message, 'error'); }
}

/* ---------- Растригин */
function renderRast() {
  if (!state.run) return emptyState(NO_RUN);
  const r = state.analysis && state.analysis.rastrigin;
  if (!r) return emptyState(isRunning() ? 'Иллюстрация на функции Растригина строится в конце прогона.' : 'В этом прогоне иллюстрация на функции Растригина не строилась.');
  const [LB, UB] = r.params.bounds;
  const show = SHOW_PARTICLES.filter((k) => k < r.params.particles);
  const s2 = registerSvg('rast2d', 'Траектории частиц PSO на функции Растригина (2D)', () => heatmap({
    id: 'rast2d', title: 'PSO на функции Растригина (2D)', Z: r.grid.Z, x0: LB, x1: UB, y0: LB, y1: UB, colorLabel: 'f(x)', xLabel: 'x₁', yLabel: 'x₂', height: 420,
    overlay: (f) => {
      let o = '';
      show.forEach((k) => {
        o += `<path d="${pathFrom(r.X.map((x) => x[k]), f.sx, f.sy)}" fill="none" stroke="#fff" stroke-width="1.2" opacity="0.9"/>`;
        o += markerSvg('square', f.sx(r.X[0][k][0]), f.sy(r.X[0][k][1]), 4, '#f2a33a');
      });
      o += `<path d="${pathFrom(r.G, f.sx, f.sy)}" fill="none" stroke="#e03a3a" stroke-width="2.4"/>`;
      o += markerSvg('star', f.sx(0), f.sy(0), 9, '#e03a3a', '#fff');
      return o;
    },
    legend: [{ label: 'траектории 5 частиц', color: '#9aa7bd' }, { label: 'положение gbest по итерациям', color: '#e03a3a' }, { label: 'начальные положения', kind: 'marker', shape: 'square', color: '#f2a33a' }, { label: 'глобальный минимум (0; 0)', kind: 'marker', shape: 'star', color: '#e03a3a' }],
  }));
  const step = 2;
  const xs = r.grid.x.filter((_, i) => i % step === 0);
  const Zs = r.grid.Z.filter((_, i) => i % step === 0).map((row) => row.filter((_, j) => j % step === 0));
  const zmax = Math.max(...Zs.flat());
  const rast = (x, y) => 20 + x * x - 10 * Math.cos(2 * Math.PI * x) + y * y - 10 * Math.cos(2 * Math.PI * y);
  const s3 = register3D('rast3d', 'Ландшафт функции Растригина и траектории (3D)', () => ({
    ranges: { x: [LB, UB], y: [LB, UB], z: [0, zmax] }, surface: { xs, ys: xs, Z: Zs }, surfaceAlpha: 0.7,
    lines: show.map((k) => ({ pts: r.X.map((x) => [x[k][0], x[k][1], rast(x[k][0], x[k][1]) + 0.5]), color: '#182848', width: 1.2 }))
      .concat([{ pts: r.G.map((g) => [g[0], g[1], rast(g[0], g[1]) + 0.5]), color: '#e03a3a', width: 2.6 }]),
    axes: { x: 'x₁', y: 'x₂', z: 'f(x)' },
    legend: [{ label: 'траектории 5 частиц', color: '#182848', kind: 'line' }, { label: 'gbest', color: '#e03a3a', kind: 'line' }],
  }), { az: -1.05, el: 0.7 });
  const conv = registerSvg('rastconv', 'Сходимость PSO на функции Растригина', () => lineChart({
    id: 'rastconv', title: 'Сходимость f(gbest), лог. шкала', xLabel: 'итерация', yLabel: 'f(gbest), лог. шкала', logY: true,
    series: [{ name: 'f(gbest)', color: '#b63d3d', marker: 'circle', points: r.gbest.map((v, t) => [t, Math.max(v, 1e-6)]) }],
  }));
  const div = registerSvg('rastdiv', 'Разнообразие роя на функции Растригина', () => lineChart({
    id: 'rastdiv', title: 'Разнообразие роя', xLabel: 'итерация', yLabel: 'среднее расстояние до центра роя', yZero: true,
    series: [{ name: 'среднее расстояние до центра роя', color: '#1f6fd6', marker: 'circle', points: r.diversity.map((v, t) => [t, v]) }],
  }));
  return `<p class="rc-note-neutral">Иллюстрация динамики роя, не оптимизация плана: непрерывный PSO (w = ${fmt(r.params.w)}, c1 = ${fmt(r.params.c1)}, c2 = ${fmt(r.params.c2)}, ${r.params.particles} частиц, ${r.params.iterations} итераций, seed ${r.params.seed}; диапазон [−5,12; 5,12], v_max = 0,2·диапазон — как pso_test.py). gbest ${fmtSig(r.gbest[0], 3)} → ${fmtSig(r.gbest[r.gbest.length - 1], 3)}.</p>
    <div class="rc-chart-grid" style="margin-top:12px">${chartBox('rast2d', 'Ж.1: траектории (2D)', s2)}${chartBox('rast3d', 'Ж.2: ландшафт и траектории (3D)', s3, 'Поворот — перетаскиванием.')}
    ${chartBox('rastconv', 'Ж.7 а: сходимость', conv)}${chartBox('rastdiv', 'Ж.7 б: разнообразие', div)}</div>`;
}

/* ---------- сравнение стратегий */
function ciText(d) {
  if (!d || d.n === 0) return '—';
  if (d.n === 1 || d.sd === null || d.sd === undefined) return fmt(d.mean);
  return `${fmt(d.mean)} ± ${fmt(d.sd)}`;
}
function cmpStrategies() {
  const r = (state.run && state.run.results) || {};
  return ['greedy', 'conservative', 'hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search'].filter((s) => r[s]);
}
function pairNote(c) {
  if (c.budget === 'equal' && c.primary) return ' <span class="rc-badge ok">основная пара · равный бюджет</span>';
  if (c.budget === 'unequal') return ' <span class="rc-badge warn">дополнительная · бюджет НЕ равен</span>';
  if (c.budget === 'equal') return ' <span class="rc-badge grey">равный бюджет</span>';
  return '';
}
function welchText(c) {
  const w = c.welch;
  if (!w) return 'нужно n ≥ 2 в обеих группах';
  return `${w.diff >= 0 ? '+' : '−'}${fmt(Math.abs(w.diff))} [${fmt(w.ci95[0])}; ${fmt(w.ci95[1])}]`;
}
function welchReading(w) {
  if (!w || w.df === null) return 'интервал не построен';
  if (w.ci95[0] <= 0 && w.ci95[1] >= 0) return '95 % ДИ содержит 0 — по этим данным разница не отделяется от разброса';
  return '95 % ДИ не содержит 0 — разница средних не объясняется разбросом при данном n';
}
function renderCmp() {
  if (!state.run) return emptyState(NO_RUN);
  if (state.run.status !== 'done') return emptyState(isRunning() ? 'Сравнение появится по завершении прогона.' : 'Прогон не завершён — сравнения нет.');
  const toggle = `<div class="rc-row" role="group" aria-label="Вид сравнения" style="margin-bottom:12px">
    <button class="button small ${state.cmpMode === 'table12' ? 'primary' : ''}" type="button" data-cmp-mode="table12" aria-pressed="${state.cmpMode === 'table12'}">Таблица 13 (детерминированно, seed ${esc(state.run.seeds[0])})</button>
    <button class="button small ${state.cmpMode === 'stats' ? 'primary' : ''}" type="button" data-cmp-mode="stats" aria-pressed="${state.cmpMode === 'stats'}">Статистика по seed (n = ${state.run.seeds.length})</button></div>`;
  return toggle + (state.cmpMode === 'table12' ? renderTable12() : renderStats());
}
function renderTable12() {
  const run = state.run; const rows = run.deterministic_table12;
  if (!rows) return emptyState('В этом прогоне нет всех трёх стратегий таблицы 13 (жадная, консервативная, гибридная BPSO) — таблица не строится. Переключитесь на «Статистика по seed».');
  const cols = state.meta.table12_columns; const ref = state.meta.reference.table12; const tol = state.meta.reference.tolerance;
  const m = run.matches_reference || {};
  const devCell = (s, k) => m.applicable && ref[s] && Math.abs(rows.find((r) => r.strategy === s)[k] - ref[s][k]) > tol;
  state.charts.table12 = { type: 'table', title: 'Таблица 13', csv: () => ['Метод', ...cols.map((c) => c.label)].join(';') + '\r\n' + rows.map((r) => [r.method, ...cols.map((c) => r[c.key])].join(';')).join('\r\n') };
  return `<div class="rc-table-wrap"><table class="rc-table" id="table12"><caption class="rc-sr">Таблица 13: сравнение стратегий</caption>
    <thead><tr><th scope="col">Метод</th>${cols.map((c) => `<th scope="col">${esc(c.label)}</th>`).join('')}${m.applicable ? '<th scope="col">Записка</th>' : ''}</tr></thead>
    <tbody>${rows.map((r) => `<tr><td class="left">${esc(r.method)}</td>${cols.map((c) => `<td class="${devCell(r.strategy, c.key) ? 'dev' : ''}">${fmt(r[c.key])}</td>`).join('')}
      ${m.applicable ? `<td>${ref[r.strategy] && cols.every((c) => !devCell(r.strategy, c.key)) ? '✓ совпадает' : `ожидалось F = ${fmt(ref[r.strategy] && ref[r.strategy].objective_total)}`}</td>` : ''}</tr>`).join('')}</tbody></table></div>
    <div class="rc-row" style="margin-top:10px"><button class="button small" type="button" data-copy-tsv="table12">Копировать для Word (TSV)</button><button class="button small" type="button" data-csv="table12">CSV</button></div>
    <p class="rc-caption">${m.applicable ? `Сравнение с таблицей 13 записки с допуском ±${fmt(tol)} по каждой ячейке; расхождения подсвечены.` : 'Параметры отличаются от default_config.yaml — сравнение с запиской не применимо.'} Значения — одна точка (seed ${esc(run.seeds[0])}); у стохастической целевой функции это одна реализация, разброс — во вкладке «Статистика по seed».</p>`;
}
function renderStats() {
  const run = state.run; const list = cmpStrategies(); const res = run.results;
  const n = run.seeds.length;
  const head = ['Стратегия', 'n', 'gbest: среднее ± sd', 'отчётное F: среднее ± sd', '95 % ДИ среднего F', 'медиана F', 'min–max F', 'вычислений F (среднее)'];
  const row = (s) => {
    const sm = res[s].summary; const g = sm.gbest; const F = sm.objective_total;
    return [stratLabel(s), F.n, g ? ciText(g) : '—', ciText(F), F.ci95 ? `[${fmt(F.ci95[0])}; ${fmt(F.ci95[1])}]` : '—', fmt(F.median), F.n > 1 ? `${fmt(F.min)}–${fmt(F.max)}` : '—', fmtInt(sm.evals.mean)];
  };
  const rows = list.map(row);
  state.charts.stats = { type: 'table', title: 'Статистика по seed', csv: () => head.join(';') + '\r\n' + rows.map((r) => r.join(';')).join('\r\n') };
  const noiseRows = list.filter((s) => res[s].noise).map((s) => { const z = res[s].noise; return [stratLabel(s), z.n, ciText(z), `${fmt(z.min)}–${fmt(z.max)}`]; });
  const comps = run.comparisons || [];
  const stochastic = list.filter((s) => res[s].summary.objective_total.sd > 0);
  const groupsF = stochastic.map((s) => ({ label: stratLabel(s), color: STRATEGY_COLORS[s], values: res[s].per_seed.map((p) => p.metrics.objective_total) }));
  const groupsG = list.filter((s) => res[s].summary.gbest).map((s) => ({ label: stratLabel(s), color: STRATEGY_COLORS[s], values: res[s].per_seed.map((p) => p.gbest) }));
  const multi = n > 1;
  const bF = multi && groupsF.length ? registerSvg('boxF', 'Отчётное F_total по seed', () => boxPlot({ id: 'boxF', title: 'Отчётное F_total по seed', groups: groupsF, yLabel: 'F_total (повторная оценка)' }),
    () => 'strategy;seed;objective_total\r\n' + stochastic.flatMap((s) => res[s].per_seed.map((p) => [s, p.seed, p.metrics.objective_total].join(';'))).join('\r\n')) : '';
  const bG = multi && groupsG.length ? registerSvg('boxG', 'gbest по seed', () => boxPlot({ id: 'boxG', title: 'gbest по seed', groups: groupsG, yLabel: 'gbest (лучшее найденное значение)' }),
    () => 'strategy;seed;gbest\r\n' + list.filter((s) => res[s].summary.gbest).flatMap((s) => res[s].per_seed.map((p) => [s, p.seed, p.gbest].join(';'))).join('\r\n')) : '';
  const budgetParts = [];
  if (list.includes('bpso_pure_eq')) budgetParts.push(`BPSO без ЛП (= бюджет): итераций на каждом seed подобрано так, чтобы вычислений F было не меньше, чем у гибрида на том же seed (в среднем ${fmtInt(res.bpso_pure_eq.summary.evals.mean)} против ${res.hybrid_bpso ? fmtInt(res.hybrid_bpso.summary.evals.mean) : 'числа вычислений гибрида'}; расхождение на seed меньше P).`);
  if (list.includes('random_search')) budgetParts.push(`Случайный поиск использует столько же вычислений F, сколько гибридная BPSO на том же seed (${fmtInt(res.random_search.summary.evals.mean)} в среднем).`);
  if (list.includes('bpso_pure')) budgetParts.push(`BPSO без ЛП (P·(1+T)): ${fmtInt(res.bpso_pure.summary.evals.mean)} вычислений F — меньше, чем у гибрида; бюджеты не равны, эта пара дополнительная.`);
  const budget = budgetParts.join(' ');
  return `${multi ? '' : '<p class="rc-note-neutral">В прогоне один seed — разброс не оценивается. Для статистики выберите «11 предустановленных seed» в блоке «Параметры».</p>'}
    <div class="rc-table-wrap"><table class="rc-table" id="stats-table"><caption class="rc-sr">Статистика по seed</caption>
      <thead><tr>${head.map((h) => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead>
      <tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${i ? '' : 'left'}">${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
    <div class="rc-row" style="margin-top:10px"><button class="button small" type="button" data-copy-tsv="stats">Копировать для Word (TSV)</button><button class="button small" type="button" data-csv="stats">CSV</button>
      <button class="button small" type="button" data-export-perseed>CSV по каждому seed</button></div>
    <p class="rc-caption">seed: ${esc(run.seeds.join(', '))}. gbest — лучшее значение, найденное в процессе поиска; отчётное F — повторная оценка итогового плана с продолжением потока ГСЧ (как возвращает optimize()). sd — выборочное (n − 1). ${esc(budget)}</p>
    ${comps.length ? `<h4 class="rc-section-title" style="margin-top:16px">Разности средних (Уэлч, 95 % ДИ)</h4>
      <div class="rc-table-wrap"><table class="rc-table" id="welch-table"><thead><tr><th scope="col">Пара</th><th scope="col">Метрика</th><th scope="col">Разность средних A − B [95 % ДИ]</th><th scope="col">Как читать</th></tr></thead>
      <tbody>${comps.slice().sort((x, y) => (y.primary ? 1 : 0) - (x.primary ? 1 : 0)).map((c) => `<tr class="${c.primary ? 'current' : ''}"><td class="left wrap">${esc(stratLabel(c.a))} − ${esc(stratLabel(c.b))}${pairNote(c)}</td><td>${c.metric === 'gbest' ? 'gbest' : 'отчётное F'}</td><td>${esc(welchText(c))}</td><td class="left wrap">${esc(welchReading(c.welch))}${c.metric === 'gbest' ? ' · gbest смещён вниз (см. «Как читать»)' : ''}</td></tr>`).join('')}</tbody></table></div>
      <p class="rc-caption">Seed разных стратегий не парные; отрицательная разность означает меньшее среднее у A (F минимизируется). Интервал при n = ${n} широк — выводы ограничены этим n. Строка с выделенным фоном — основная пара «гибрид − BPSO» с равным бюджетом вычислений F.</p>
      <details class="rc-note-neutral" id="howto-read" open><summary style="cursor:pointer;font-weight:600">Как читать</summary>
        <ul style="margin:6px 0 0;padding-left:18px">
          <li><strong>gbest</strong> — минимум по зашумлённым оценкам: целевая функция стохастична, и рой выбирает наименьшее из многих случайных значений, поэтому gbest смещён вниз. Основная метрика — <strong>отчётное F</strong> (повторная оценка итогового плана), именно оно стоит в таблице 13.</li>
          <li>Для пары «гибрид − BPSO без ЛП» основной считается пара с равным бюджетом вычислений F; пара с неравным бюджетом приведена для справки.</li>
          <li>Если 95 % ДИ содержит 0, по этим данным разность не отделяется от разброса между запусками.</li></ul></details>` : ''}
    ${noiseRows.length ? `<h4 class="rc-section-title" style="margin-top:16px">Повторная оценка итогового плана (шум ГСЧ)</h4>
      <div class="rc-table-wrap"><table class="rc-table" id="noise-table"><thead><tr><th scope="col">План стратегии (seed ${esc(run.seeds[0])})</th><th scope="col">оценок</th><th scope="col">F: среднее ± sd</th><th scope="col">min–max</th></tr></thead>
      <tbody>${noiseRows.map((r) => `<tr>${r.map((c, i) => `<td class="${i ? '' : 'left'}">${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
      <p class="rc-caption">Один и тот же план, оценённый с default_rng(0…K−1), как noise_check.py: разброс показывает собственный шум целевой функции.</p>` : ''}
    ${multi ? `<div class="rc-chart-grid" style="margin-top:14px">${bF ? chartBox('boxF', 'Отчётное F_total по seed', bF, `Ящик — квартили, линия — медиана, усы — min–max, точки — отдельные seed.${list.length > stochastic.length ? ` Детерминированные стратегии (${list.filter((x) => !stochastic.includes(x)).map((x) => `${stratLabel(x)}: ${fmt(res[x].summary.objective_total.mean)}`).join('; ')}) дают одно и то же значение на всех seed и на графике не показаны.` : ''}`) : ''}${bG ? chartBox('boxG', 'gbest по seed', bG) : ''}</div>` : ''}`;
}
async function copyTsv(id) {
  const chart = state.charts[id];
  if (!chart || !chart.csv) return;
  const tsv = chart.csv().replace(/;/g, '\t');
  try { await navigator.clipboard.writeText(tsv); showStatus('Таблица скопирована (TSV) — вставьте в Word.', 'success'); } catch (_) {
    openModal('Копирование', `<p>Буфер обмена недоступен. Выделите текст и скопируйте вручную:</p><textarea class="rc-mono" rows="8" style="width:100%">${esc(tsv)}</textarea>`, [['Закрыть', closeModal]]);
  }
}

/* ---------- журнал */
async function loadJournal() {
  const panel = $('#panel-journal'); if (!panel) return;
  const j = state.journal;
  const q = new URLSearchParams();
  if (j.status) q.set('status', j.status);
  if (j.strategy) q.set('strategy', j.strategy);
  if (j.matches) q.set('matches', j.matches);
  q.set('offset', j.offset); q.set('limit', 20);
  try {
    const data = await api(`${API}/runs?${q}`);
    j.items = data.items; j.total = data.total;
    panel.innerHTML = renderJournal(data);
  } catch (err) { panel.innerHTML = `<div class="rc-error">${esc(err.message)}</div>`; }
}
function renderJournal(data) {
  const j = state.journal;
  const filters = `<div class="rc-filters">
    <label class="rc-field"><span class="rc-hint">Статус</span><select data-jf="status"><option value="">все</option>${['done', 'running', 'queued', 'failed', 'cancelled'].map((s) => `<option value="${s}" ${j.status === s ? 'selected' : ''}>${statusLabel(s)}</option>`).join('')}</select></label>
    <label class="rc-field"><span class="rc-hint">Стратегия</span><select data-jf="strategy"><option value="">все</option>${Object.keys(STRATEGY_SHORT).map((s) => `<option value="${s}" ${j.strategy === s ? 'selected' : ''}>${esc(stratLabel(s))}</option>`).join('')}</select></label>
    <label class="rc-field"><span class="rc-hint">Совпадение с запиской</span><select data-jf="matches"><option value="">любое</option><option value="true" ${j.matches === 'true' ? 'selected' : ''}>совпадает</option><option value="false" ${j.matches === 'false' ? 'selected' : ''}>не совпадает / не применимо</option></select></label></div>`;
  if (!data.items.length) return filters + emptyState(data.total === 0 && !j.status && !j.strategy && !j.matches ? 'Журнал пуст — запустите первый прогон.' : 'Под фильтр ничего не попало.');
  const rows = data.items.map((b) => {
    const key = b.key || {}; const s = ['hybrid_bpso', 'bpso_pure_eq', 'bpso_pure', 'random_search', 'greedy', 'conservative'].find((x) => key[x]);
    const k = s ? key[s] : null;
    const val = k ? `${stratLabel(s)}: F ${k.n > 1 && k.reported_sd !== null ? `${fmt(k.reported_mean)} ± ${fmt(k.reported_sd)}` : fmt(k.reported_mean)}` : '—';
    const match = b.matches_table12 === true ? '<span class="rc-badge ok">совпадает</span>' : (b.matches_table12 === false ? '<span class="rc-badge err">нет</span>' : '<span class="rc-badge grey">не применимо</span>');
    return `<tr class="${b.run_id === state.runId ? 'current' : ''}" ${b.run_id === state.runId ? 'aria-current="true"' : ''}><td class="left"><code>${esc(b.run_id)}</code></td><td>${esc(fmtTime(b.created_at))}</td><td>${esc(b.created_by || '')}</td>
      <td><span class="rc-badge ${statusTone(b.status)}">${statusLabel(b.status)}</span></td><td class="left">${esc((b.strategies || []).map(stratLabel).join(', '))}</td>
      <td>${esc((b.seeds || []).length > 3 ? `${b.seeds.length} seed` : (b.seeds || []).join(', '))}</td><td class="left">${esc(val)}</td><td>${match}${b.applied ? ' <span class="rc-badge ref">применялся</span>' : ''}</td>
      <td><div class="rc-actions"><button class="button small" type="button" data-j-open="${esc(b.run_id)}">Открыть</button>
        ${b.status === 'done' ? `<button class="button small" type="button" data-j-export="${esc(b.run_id)}">JSON</button>` : ''}
        ${isAdmin() && !b.applied && !['queued', 'running'].includes(b.status) ? `<button class="button small danger" type="button" data-j-delete="${esc(b.run_id)}">Удалить</button>` : ''}</div></td></tr>`;
  }).join('');
  const pages = Math.ceil(data.total / 20); const page = Math.floor(j.offset / 20) + 1;
  return `${filters}${data.over_limit ? `<p class="rc-warn-text">В журнале ${data.total} прогонов — больше лимита RC_MAX_RUNS = ${data.max_runs}. Удалите старые прогоны.</p>` : ''}
    <div class="rc-table-wrap"><table class="rc-table" id="journal-table"><thead><tr><th scope="col">run_id</th><th scope="col">Создан</th><th scope="col">Кем</th><th scope="col">Статус</th><th scope="col">Стратегии</th><th scope="col">seed</th><th scope="col">Ключевое значение</th><th scope="col">Записка</th><th scope="col">Действия</th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="rc-row" style="margin-top:10px"><span class="rc-hint" style="margin:0">Всего: ${data.total}${pages > 1 ? ` · страница ${page} из ${pages}` : ''}</span>
      ${pages > 1 ? `<button class="button small" type="button" data-j-page="-1" ${page <= 1 ? 'disabled' : ''}>← Назад</button><button class="button small" type="button" data-j-page="1" ${page >= pages ? 'disabled' : ''}>Вперёд →</button>` : ''}</div>`;
}
function deleteRun(runId) {
  openModal('Удалить прогон?', `<p>Прогон <code>${esc(runId)}</code> и его файлы будут удалены без возможности восстановления.</p>`, [
    ['Отмена', closeModal],
    ['Удалить', async () => {
      try { await api(`${API}/runs/${runId}`, { method: 'DELETE' }); closeModal(); showStatus('Прогон удалён.', 'success'); if (state.runId === runId) { state.run = null; state.runId = null; history.replaceState(null, '', '/research-contour'); renderAll(); } loadJournal(); } catch (err) { modalError(err.message); }
    }, 'danger'],
  ]);
}

/* ---------- применения */
async function loadApplied() {
  const panel = $('#panel-applied'); if (!panel) return;
  if (!isAdmin()) { panel.innerHTML = emptyState('История применений доступна только администратору.'); return; }
  try {
    const data = await api(`${API}/applied`);
    if (!data.items.length) { panel.innerHTML = emptyState('План из контура ещё не применялся к планировщику. Кнопка «Применить к планировщику» появляется у завершённого прогона (только для администратора).'); return; }
    const lastActive = data.items.find((i) => !i.rolled_back);
    panel.innerHTML = `<div class="rc-table-wrap"><table class="rc-table" id="applied-table"><thead><tr><th scope="col">Когда</th><th scope="col">Кем</th><th scope="col">Прогон</th><th scope="col">Стратегия, seed</th><th scope="col">F (одна оценка)</th><th scope="col">Резервная копия</th><th scope="col">Состояние</th><th scope="col"></th></tr></thead>
      <tbody>${data.items.map((i) => `<tr><td>${esc(fmtTime(i.at))}</td><td>${esc(i.user)}</td><td><button class="button small" type="button" data-j-open="${esc(i.run_id)}"><code>${esc(i.run_id)}</code></button></td>
        <td>${esc(stratLabel(i.strategy))}, ${esc(i.seed)}</td><td>${fmt(i.objective_total)}</td><td><code>${esc(i.backup_id)}</code></td>
        <td>${i.rolled_back ? `<span class="rc-badge grey">откачен ${esc(fmtTime(i.rolled_back_at))}</span>` : '<span class="rc-badge ok">действует</span>'}</td>
        <td>${!i.rolled_back && lastActive && lastActive.backup_id === i.backup_id ? `<button class="button small danger" type="button" data-rollback="${esc(i.backup_id)}">Откатить</button>` : ''}</td></tr>`).join('')}</tbody></table></div>
      <p class="rc-caption">Откат побайтно восстанавливает файлы артефактов MetaPlanner из резервной копии, сделанной перед применением. Повторный откат той же копии запрещён. <a href="/metaplanner">Открыть MetaPlanner</a></p>`;
  } catch (err) { panel.innerHTML = `<div class="rc-error">${esc(err.message)}</div>`; }
}
function rollbackBackup(backupId) {
  openModal('Откатить применение?', `<p>Файлы артефактов MetaPlanner будут восстановлены из резервной копии <code>${esc(backupId)}</code> — побайтно, как до применения.</p>`, [
    ['Отмена', closeModal],
    ['Откатить', async () => {
      try { const out = await api(`${API}/applied/${backupId}/rollback`, { method: 'POST' }); closeModal(); showStatus(`Откат выполнен: восстановлено файлов ${out.restored.length}.`, 'success'); loadApplied(); } catch (err) { modalError(err.message); }
    }, 'danger'],
  ]);
}

/* ---------- модальные окна */
function openModal(title, body, buttons) {
  const m = $('#modal');
  m.innerHTML = `<h3 id="modal-title">${esc(title)}</h3><div class="rc-modal-body">${body}</div><div class="rc-error" id="modal-error" hidden></div>
    <div class="rc-actions" style="justify-content:flex-end;margin-top:14px">${buttons.map(([label, , tone], i) => `<button class="button ${tone || (i === buttons.length - 1 ? 'primary' : '')}" type="button" data-modal-btn="${i}">${esc(label)}</button>`).join('')}</div>`;
  m.querySelectorAll('[data-modal-btn]').forEach((b) => b.addEventListener('click', () => buttons[Number(b.dataset.modalBtn)][1](b)));
  $('#modal-backdrop').hidden = false;
  document.body.classList.add('modal-open');
  setTimeout(() => { const f = m.querySelector('[data-modal-btn]:last-child'); if (f) f.focus(); }, 30);
}
function closeModal() { $('#modal-backdrop').hidden = true; document.body.classList.remove('modal-open'); }
function modalError(msg) { const e = $('#modal-error'); if (e) { e.hidden = false; e.textContent = msg; } }

const ZIP_FIGURES = [['conv-seed', 'conv'], ['conv-seeds', 'conv'], ['diversity', 'div'], ['pca2d', 'traj'], ['pca3d', 'traj'], ['land2d', 'land'], ['land3d', 'land'], ['rast2d', 'rast'], ['rast3d', 'rast'], ['rastconv', 'rast'], ['rastdiv', 'rast'], ['boxF', 'cmp'], ['boxG', 'cmp']];
function openZipModal() {
  const avail = ZIP_FIGURES.filter(([id]) => state.charts[id]);
  openModal('ZIP для приложения к записке', `<p>В архив войдут: <code>run.json</code>, CSV (сводка, по seed, сходимость), <code>console.txt</code> с командой воспроизведения, <code>manifest.json</code> с sha256 каждого файла и выбранные рисунки PNG 1600×900.</p>
    <fieldset style="border:0;padding:0;margin:8px 0"><legend class="rc-hint">Рисунки</legend>${avail.length ? avail.map(([id]) => `<label class="rc-check"><input type="checkbox" data-zip-fig="${id}" checked> ${esc(state.charts[id].title)}</label>`).join('') : '<p class="rc-hint">Графиков в этом прогоне нет — архив будет без рисунков.</p>'}</fieldset>`, [
    ['Отмена', closeModal],
    ['Скачать ZIP', async (btn) => {
      btn.disabled = true; btn.textContent = 'Готовлю…';
      try {
        const pngs = {};
        for (const cb of document.querySelectorAll('[data-zip-fig]:checked')) pngs[cb.dataset.zipFig.toLowerCase()] = await chartPng(cb.dataset.zipFig);
        await download(`${API}/runs/${state.runId}/export/zip`, `rc_${state.runId}.zip`, { method: 'POST', body: JSON.stringify({ pngs }) });
        closeModal();
      } catch (err) { modalError(err.message); btn.disabled = false; btn.textContent = 'Скачать ZIP'; }
    }],
  ]);
}

async function openApplyModal() {
  const run = state.run;
  const choices = Object.keys(run.results).filter((s) => run.results[s]);
  const strategy = choices.includes('hybrid_bpso') ? 'hybrid_bpso' : choices[0];
  openModal('Применить план к планировщику', '<p>Загружаю предпросмотр…</p>', [['Отмена', closeModal]]);
  const render = async (s, seed) => {
    try {
      const pv = await api(`${API}/runs/${run.run_id}/apply-preview?strategy=${s}${seed !== undefined ? `&seed=${seed}` : ''}`);
      const body = `<label class="rc-field"><span class="rc-hint">План стратегии</span><select id="apply-strategy">${choices.map((c) => `<option value="${c}" ${c === s ? 'selected' : ''}>${esc(stratLabel(c))}</option>`).join('')}</select></label>
        <label class="rc-field"><span class="rc-hint">seed</span><select id="apply-seed">${run.seeds.map((x) => `<option value="${x}" ${Number(x) === Number(pv.seed) ? 'selected' : ''}>${x}</option>`).join('')}</select></label>
        <ul><li>F_total этого плана в прогоне (отчётное): <strong>${fmt(pv.objective_total_reported)}</strong></li>
          <li>F_total, который покажет консоль MetaPlanner (одна оценка с default_rng(${esc(pv.seed)})): <strong>${fmt(pv.objective_total_single_eval)}</strong> — у стохастической функции эти числа различаются</li>
          ${pv.noise && pv.noise.n > 1 ? `<li>Разброс повторных оценок этого плана (${pv.noise.n} оценок с default_rng(0…${pv.noise.n - 1})): <strong>${fmt(pv.noise.mean)} ± ${fmt(pv.noise.sd)}</strong>, диапазон ${fmt(pv.noise.min)}–${fmt(pv.noise.max)}. Значения ${fmt(pv.objective_total_reported)} и ${fmt(pv.objective_total_single_eval)} — две реализации шума одного и того же плана; число в записке (${fmt(pv.objective_total_reported)}) — одна реализация, а не типичное значение.</li>` : ''}
          <li>Структура: ${pv.compatibility.current ? `ресурсов/классов/слотов ${pv.compatibility.plan.resources}/${pv.compatibility.plan.classes}/${pv.compatibility.plan.slots} — совпадает с действующей` : 'действующих артефактов нет — будут созданы'}</li>
          <li>Перед записью будут сохранены в резервную копию: ${pv.files_to_backup.length ? pv.files_to_backup.map((f) => `<code>${esc(f)}</code>`).join(', ') : 'файлов нет'}</li></ul>
        <p class="rc-hint">Метка источника в MetaPlanner: <code>research_contour:${esc(run.run_id)}</code>. Откат — на вкладке «Применения».</p>`;
      openModal('Применить план к планировщику', body, [['Отмена', closeModal], ['Применить', async (btn) => {
        btn.disabled = true;
        try {
          const out = await api(`${API}/runs/${run.run_id}/apply`, { method: 'POST', body: JSON.stringify({ strategy: s, seed: Number(pv.seed) }) });
          openModal('План применён', `<p>Источник: <code>${esc(out.source)}</code>, ${esc(out.at_local || '')}. Резервная копия: <code>${esc(out.backup_id)}</code>.</p><p><a href="/metaplanner">Открыть в MetaPlanner</a></p>`, [['Закрыть', () => { closeModal(); openRun(run.run_id); }]]);
        } catch (err) { modalError(err.message); btn.disabled = false; }
      }]]);
      $('#apply-strategy').addEventListener('change', (e) => render(e.target.value, $('#apply-seed').value));
      $('#apply-seed').addEventListener('change', (e) => render($('#apply-strategy').value, e.target.value));
    } catch (err) {
      openModal('Применение невозможно', `<div class="rc-error">${esc(err.message)}</div>`, [['Закрыть', closeModal]]);
    }
  };
  render(strategy);
}

/* ------------------------------------------------------------------ события и запуск */
function bindAuth() {
  $('#auth-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('/api/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: $('#auth-username').value.trim(), password: $('#auth-password').value }) });
      const payload = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof payload.detail === 'string' ? payload.detail : 'Неверный логин или пароль.');
      setStoredToken(payload.token); state.user = payload.user;
      setAuthVisible(false);
      await boot();
    } catch (err) { setAuthVisible(true, err.message); }
  });
  $('#logout-button').addEventListener('click', async () => {
    try { await api('/api/auth/logout', { method: 'POST' }, 1); } catch (_) { /* ignore */ }
    setStoredToken(''); state.user = null; renderUser(); setAuthVisible(true);
  });
}

function bindMain() {
  $('#tabs').addEventListener('click', (e) => { const b = e.target.closest('[data-tab]'); if (b) selectTab(b.dataset.tab); });
  $('#tabs').addEventListener('keydown', (e) => {
    if (!['ArrowRight', 'ArrowLeft'].includes(e.key)) return;
    const tabs = [...document.querySelectorAll('.rc-tab')]; const i = tabs.findIndex((t) => t.dataset.tab === state.tab);
    const next = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]; selectTab(next.dataset.tab); next.focus();
  });
  $('#result-actions').addEventListener('click', (e) => { const b = e.target.closest('[data-act]'); if (b) onAction(b.dataset.act); });
  document.addEventListener('click', (e) => {
    const t = e.target.closest('button'); if (!t) return;
    if (t.dataset.png) savePng(t.dataset.png);
    if (t.dataset.csv) chartCsv(t.dataset.csv);
    if (t.dataset.copyTsv) copyTsv(t.dataset.copyTsv);
    if (t.dataset.cmpMode) { state.cmpMode = t.dataset.cmpMode; $('#panel-cmp').innerHTML = renderCmp(); }
    if (t.hasAttribute('data-export-perseed')) download(`${API}/runs/${state.runId}/export?format=csv&table=per_seed`, 'per_seed.csv').catch((err) => showStatus(err.message, 'error'));
    if (t.hasAttribute('data-pca-play')) togglePcaPlay();
    if (t.hasAttribute('data-land-recompute')) recomputeLandscape();
    if (t.dataset.jOpen) { openRun(t.dataset.jOpen).then(() => selectTab('conv')).catch((err) => showStatus(err.message, 'error')); }
    if (t.dataset.jExport) download(`${API}/runs/${t.dataset.jExport}/export?format=json`, `run_${t.dataset.jExport}.json`).catch((err) => showStatus(err.message, 'error'));
    if (t.dataset.jDelete) deleteRun(t.dataset.jDelete);
    if (t.dataset.jPage) { state.journal.offset = Math.max(0, state.journal.offset + Number(t.dataset.jPage) * 20); loadJournal(); }
    if (t.dataset.rollback) rollbackBackup(t.dataset.rollback);
  });
  document.addEventListener('change', (e) => {
    const t = e.target;
    if (t.matches('[data-conv-strategy]')) { state.convStrategy = t.value; $('#panel-conv').innerHTML = renderConv(); $('#panel-div').innerHTML = renderDiv(); }
    if (t.matches('[data-jf]')) { state.journal[t.dataset.jf] = t.value; state.journal.offset = 0; loadJournal(); }
  });
  document.addEventListener('input', (e) => { if (e.target.matches('[data-pca-iter]')) setPcaIter(e.target.value); });
  window.addEventListener('hashchange', () => {
    const m = window.location.hash.match(/run=([\w-]+)/);
    if (m && m[1] !== state.runId) openRun(m[1]).catch((err) => showStatus(err.message, 'error'));
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#modal-backdrop').hidden) closeModal(); });
  $('#modal-backdrop').addEventListener('click', (e) => { if (e.target.id === 'modal-backdrop') closeModal(); });
  let rt = 0;
  window.addEventListener('resize', () => { window.clearTimeout(rt); rt = window.setTimeout(() => Object.values(state.charts).forEach((c) => c.redraw && c.redraw()), 150); });
}

async function boot() {
  if (boot.denied) { window.location.reload(); return; }
  renderUser();
  try {
    state.meta = await api(`${API}/meta`);
  } catch (err) {
    if (err.status === 403) {
      boot.denied = true;
      $('#rc-aside').hidden = true;
      $('#rc-main').innerHTML = `<div class="rc-card">${emptyState(`<strong>Нет доступа.</strong> Исследовательский контур доступен ролям «оператор» и «администратор»; у вашей учётной записи роль «${esc(roleLabel(state.user && state.user.role))}». Войдите под другой учётной записью (кнопка «Выйти»).`)}</div>`;
      return;
    }
    $('#rc-main').innerHTML = `<div class="rc-error">Не удалось загрузить настройки контура: ${esc(err.message)}</div>`;
    return;
  }
  $('#des-note').innerHTML = esc(state.meta.des_note);
  state.form = defaultForm();
  try { state.workload = await api(`${API}/workload`); } catch (err) { showStatus(`Нагрузка: ${err.message}`, 'error'); }
  if (!boot.bound) { bindForm(); bindMain(); boot.bound = true; }
  if (window.matchMedia('(max-width: 900px)').matches) ['panel-strategies', 'panel-params', 'panel-workload'].forEach((id) => { const d = document.getElementById(id); if (d) d.open = false; });
  renderForm(); renderEnv(); renderTabs();
  const m = window.location.hash.match(/run=([\w-]+)/);
  let runId = m ? m[1] : null;
  if (!runId) {
    try { const list = await api(`${API}/runs?limit=1`); runId = list.items.length ? list.items[0].run_id : null; } catch (_) { runId = null; }
  }
  if (runId) {
    try { await openRun(runId); } catch (err) { showStatus(`Прогон ${runId}: ${err.message}`, 'error'); state.run = null; renderAll(); }
  } else renderAll();
  const tabm = window.location.hash.match(/tab=(\w+)/);
  if (tabm && TABS.some(([id]) => id === tabm[1])) selectTab(tabm[1]);
}

document.addEventListener('DOMContentLoaded', async () => {
  bindAuth();
  if (!(await ensureAuth())) { renderUser(); setAuthVisible(true); return; }
  await boot();
});
