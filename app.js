import {
  PROJECT_INFO,
  FLOORPLAN_DIMS,
  ROOM_ZONES,
  PANORAMA_SCENES,
  GALLERY_ITEMS,
  DEFAULT_BRING_OVER,
  DEFAULT_BUDGET_GROUPS,
  DEFAULT_PHASES,
} from './data.js';
import { PanoViewer } from './pano-viewer.js';
import { ArchitecturalModelViewer, MODEL_CAMERA_PRESETS } from './model-viewer.js';

const STORAGE_KEY = 'xiangjiangwan_232_state_v1';

// Deep clone helper
const clone = (x) => JSON.parse(JSON.stringify(x));
const fmtMoney = (n) => '¥' + Math.round(Number(n) || 0).toLocaleString('zh-CN');
const todayStr = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const uid = () => 'id_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 7);

function createDefaultState() {
  return {
    version: 2,
    totalBudget: PROJECT_INFO.defaultTotalBudget,
    budgetGroups: clone(DEFAULT_BUDGET_GROUPS),
    completedTasks: {},
    bringOverStatus: Object.fromEntries(DEFAULT_BRING_OVER.map((b) => [b.id, b.status])),
    collapsedGroups: {},
    collapsedPhases: {},
    updatedAt: new Date().toISOString(),
  };
}

let state = createDefaultState();
let activeTab = 'pano';
let activePanoId = PANORAMA_SCENES[0].id;
let budgetGroupFilter = 'all';
let budgetFilter = 'all';
let budgetQuery = '';
let processFilter = 'all';
let panoViewer = null;
let modelViewer = null;
let saveTimer = null;
let serverAvailable = true;

// DOM refs
const syncPill = document.getElementById('syncPill');
const fabQuickAdd = document.getElementById('fabQuickAdd');
const sheetBackdrop = document.getElementById('sheetBackdrop');
const sheetKicker = document.getElementById('sheetKicker');
const sheetTitle = document.getElementById('sheetTitle');
const sheetBody = document.getElementById('sheetBody');
const lightbox = document.getElementById('lightbox');
const lightboxImg = document.getElementById('lightboxImg');
const lightboxTitle = document.getElementById('lightboxTitle');
const lightboxCaption = document.getElementById('lightboxCaption');
const toastEl = document.getElementById('toast');

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove('hidden');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => toastEl.classList.add('hidden'), 2200);
}

function setSyncBadge(mode, text) {
  syncPill.className = 'sync-pill' + (mode ? ' ' + mode : '');
  syncPill.textContent = text;
}

function mergeWithDefaults(loaded) {
  const base = createDefaultState();
  if (!loaded || typeof loaded !== 'object') return base;

  // Auto-upgrade v1 (25 bundled items) -> v2 (38 granular items), preserving any recorded entries!
  let groups = Array.isArray(loaded.budgetGroups) && loaded.budgetGroups.length ? loaded.budgetGroups : base.budgetGroups;
  if ((loaded.version || 1) < 2) {
    const oldEntriesById = {};
    for (const g of groups) {
      for (const it of g.items || []) {
        if (it.entries && it.entries.length) oldEntriesById[it.id] = it.entries;
      }
    }
    const idMap = {
      'b-door': 'b-door-wood',
      'b-smart': 'b-smarthome',
      'b-kitchen-app': 'b-hood-stove',
      'b-laundry-app': 'b-laundry-robot',
      'b-living-furn': 'b-sofa-chair',
      'b-dining-furn': 'b-dining-table',
      'b-bed-furn': 'b-beds',
      'b-curtain-misc': 'b-curtains',
    };
    const nextGroups = clone(DEFAULT_BUDGET_GROUPS);
    for (const [oldId, entries] of Object.entries(oldEntriesById)) {
      const targetId = idMap[oldId] || oldId;
      for (const ng of nextGroups) {
        const hit = ng.items.find((x) => x.id === targetId);
        if (hit) hit.entries = [...(hit.entries || []), ...entries];
      }
    }
    groups = nextGroups;
  }

  return {
    ...base,
    ...loaded,
    version: 2,
    totalBudget: Number(loaded.totalBudget) > 0 ? Number(loaded.totalBudget) : base.totalBudget,
    budgetGroups: groups,
    completedTasks: loaded.completedTasks || {},
    bringOverStatus: { ...base.bringOverStatus, ...(loaded.bringOverStatus || {}) },
    collapsedGroups: loaded.collapsedGroups || {},
    collapsedPhases: loaded.collapsedPhases || {},
  };
}

async function loadState() {
  // First load instant local cache
  try {
    const localRaw = localStorage.getItem(STORAGE_KEY);
    if (localRaw) state = mergeWithDefaults(JSON.parse(localRaw));
  } catch {}

  // Only attempt LAN Node sync when hosted locally (skip on static GitHub Pages)
  const isStaticHost = location.hostname.endsWith('github.io');
  if (isStaticHost) {
    serverAvailable = false;
    setSyncBadge('local', '本机已保存');
    return;
  }

  try {
    const resp = await fetch('./api/state', { cache: 'no-store' });
    if (resp.ok) {
      const data = await resp.json();
      if (data.ok && data.state) {
        state = mergeWithDefaults(data.state);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      } else {
        await pushStateToServer();
      }
      serverAvailable = true;
      setSyncBadge('', '双人同步中');
      return;
    }
  } catch {}
  serverAvailable = false;
  setSyncBadge('local', '本机已保存');
}

async function pushStateToServer() {
  if (location.hostname.endsWith('github.io')) {
    serverAvailable = false;
    setSyncBadge('local', '本机已保存');
    return;
  }
  try {
    const resp = await fetch('./api/state', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(state),
    });
    if (resp.ok) {
      serverAvailable = true;
      setSyncBadge('', '已同步');
      return;
    }
  } catch {}
  serverAvailable = false;
  setSyncBadge('local', '本机已保存');
}

function persistState() {
  state.updatedAt = new Date().toISOString();
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {}
  setSyncBadge('saving', '保存中…');
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    pushStateToServer();
  }, 260);
}

// ==========================================
// TAB NAVIGATION
// ==========================================
function switchTab(tab) {
  activeTab = tab;
  document.querySelectorAll('.tab-panel').forEach((el) => {
    el.classList.toggle('active', el.id === `tab-${tab}`);
  });
  document.querySelectorAll('.nav-item').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.tab === tab);
  });
  fabQuickAdd.classList.toggle('hidden', tab !== 'budget');
  window.scrollTo({ top: 0, behavior: 'instant' });
  if (tab === 'pano') {
    setTimeout(() => {
      if (panoViewer) panoViewer.resize();
      if (modelViewer) modelViewer.resize();
    }, 40);
  }
}

document.getElementById('bottomNav').addEventListener('click', (e) => {
  const btn = e.target.closest('.nav-item');
  if (btn) switchTab(btn.dataset.tab);
});

// ==========================================
// INTERACTIVE CLICKABLE FLOOR PLAN & ROOM SPOTLIGHT
// ==========================================
function getRoomBudgetSummary(room) {
  const items = [];
  for (const id of room.budgetIds || []) {
    const found = findBudgetItem(id);
    if (found) items.push(found.item);
  }
  const budgetSum = items.reduce((s, i) => s + (Number(i.budget) || 0), 0);
  const actualSum = items.reduce((s, i) => s + itemActual(i), 0);
  return { items, budgetSum, actualSum };
}

function renderInteractiveFloorplans() {
  const layers = [document.getElementById('homePlanPins'), document.getElementById('tabPlanPins')].filter(Boolean);
  for (const layer of layers) {
    layer.innerHTML = ROOM_ZONES.map((r) => {
      const { actualSum } = getRoomBudgetSummary(r);
      return `<button type="button" class="plan-room-pin ${r.highlight ? 'highlight' : ''} ${r.panoId === activePanoId ? 'active' : ''}" style="left:${r.pin.x}%;top:${r.pin.y}%" data-room-id="${r.id}">
        <span class="plan-pin-dot"></span>${r.shortPin}${actualSum > 0 ? ` · ${fmtMoney(actualSum)}` : ''}
      </button>`;
    }).join('');
    layer.onclick = (e) => {
      const btn = e.target.closest('[data-room-id]');
      if (btn) openRoomSpotlight(btn.dataset.roomId);
    };
  }
}

function openRoomSpotlight(roomId) {
  const room = ROOM_ZONES.find((r) => r.id === roomId);
  if (!room) return;
  const { items, budgetSum, actualSum } = getRoomBudgetSummary(room);
  const remain = budgetSum - actualSum;

  openSheet(`区域方案与花费 · ${room.area}`, room.name, `
    <div class="room-hero-gallery" id="roomHeroGallery">
      ${room.renders.map((rd) => `
        <div class="room-hero-slide" data-zoom-img="${rd.image}" data-zoom-title="${escapeHtml(rd.label)}">
          <img src="${rd.image}" alt="${escapeHtml(rd.label)}" />
          <span class="room-hero-label">${escapeHtml(rd.label)} · 点击放大</span>
        </div>
      `).join('')}
    </div>
    ${room.renders.length > 1 ? '<div class="item-note-hint" style="text-align:center;margin:-6px 0 10px;">← 左右滑动查看本区多视角高清图 →</div>' : ''}
    <div class="room-desc-box">${escapeHtml(room.desc)}</div>

    <div class="room-action-bar">
      <button type="button" class="primary-btn" style="flex:1;" id="btnJumpRoom3D">查看 3D 实景 ◈</button>
      <button type="button" class="outline-btn" style="flex:1;" id="btnJumpRoomPano">360° 全景 ↻</button>
      <button type="button" class="outline-btn" id="btnRoomQuickExpense">+ 记支出</button>
    </div>

    <div class="sheet-summary-strip">
      <div>
        <div class="sum-label">本区关联预算</div>
        <div class="sum-val">${fmtMoney(budgetSum)}</div>
      </div>
      <div>
        <div class="sum-label">本区已花费</div>
        <div class="sum-val ${remain < 0 ? 'over' : ''}">${fmtMoney(actualSum)}</div>
      </div>
      <div>
        <div class="sum-label">${remain < 0 ? '已超出' : '剩余可用'}</div>
        <div class="sum-val ${remain < 0 ? 'over' : ''}">${fmtMoney(Math.abs(remain))}</div>
      </div>
    </div>

    <div class="form-section-title">本区域关联预算与花费细项（点击可记多笔）</div>
    <div class="entries-list" id="roomBudgetItems">
      ${items.map((it) => {
        const act = itemActual(it);
        const bud = Number(it.budget) || 0;
        const cnt = (it.entries || []).length;
        return `
          <div class="entry-card" data-open-budget-item="${it.id}" style="cursor:pointer;">
            <div>
              <div class="entry-title">${escapeHtml(it.name)}${it.scope ? `<span class="scope-badge">${escapeHtml(it.scope)}</span>` : ''}</div>
              <div class="entry-meta">
                <span>预算 ${fmtMoney(bud)}</span>
                <span class="entry-tag">${cnt > 0 ? `${cnt} 笔支出` : '点此记账 ›'}</span>
              </div>
            </div>
            <div class="entry-right">
              <div class="entry-amt ${act > bud ? 'over' : ''}">${fmtMoney(act)}</div>
            </div>
          </div>`;
      }).join('')}
    </div>
  `);

  document.getElementById('roomHeroGallery').onclick = (ev) => {
    const slide = ev.target.closest('[data-zoom-img]');
    if (slide) openLightbox(slide.dataset.zoomImg, slide.dataset.zoomTitle, room.desc);
  };

  document.getElementById('btnJumpRoom3D').onclick = () => {
    closeSheet();
    switchTab('pano');
    if (modelViewer) {
      modelViewer.goToRoomId(room.id);
    }
    const card3d = document.getElementById('model3dCard');
    if (card3d) card3d.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

  document.getElementById('btnJumpRoomPano').onclick = () => {
    closeSheet();
    switchTab('pano');
    selectPanoScene(room.panoId);
    const panoCard = document.getElementById('panoCard');
    if (panoCard) panoCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

  document.getElementById('btnRoomQuickExpense').onclick = () => {
    const firstId = items[0]?.id;
    openQuickAddSheet(firstId);
  };

  document.getElementById('roomBudgetItems').onclick = (ev) => {
    const card = ev.target.closest('[data-open-budget-item]');
    if (card) openItemSheet(card.dataset.openBudgetItem);
  };
}

// ==========================================
// TAB 1: 360° PANORAMA & DESIGN GALLERY
// ==========================================
const COMPASS_LABELS = ['正北', '东北', '正东', '东南', '正南', '西南', '正西', '西北'];

function updateCompassLabel(yawDeg) {
  const badge = document.getElementById('panoCompassBadge');
  if (!badge) return;
  const scene = PANORAMA_SCENES.find((s) => s.id === activePanoId);
  const base = scene?.centerCompassDeg || 0;
  const heading = ((base + yawDeg) % 360 + 360) % 360;
  const idx = Math.round(heading / 45) % 8;
  badge.textContent = `当前朝向 · ${COMPASS_LABELS[idx]}`;
}

function initPanorama() {
  const stage = document.getElementById('panoStage');
  const hotspotsLayer = document.getElementById('panoHotspots');
  const panoCard = document.getElementById('panoCard');
  const btnMap = document.getElementById('btnMinimap');
  const btnCloseMap = document.getElementById('btnCloseMinimap');
  const minimapEl = document.getElementById('panoMinimap');
  const btnAuto = document.getElementById('btnAutoRotate');
  const btnGyro = document.getElementById('btnGyro');
  const btnFs = document.getElementById('btnFullscreen');
  const hint = document.getElementById('panoHint');

  panoViewer = new PanoViewer(stage, hotspotsLayer, {
    onHotspotClick: (hs) => {
      if (hs.target) selectPanoScene(hs.target);
    },
    onViewChange: (yawDeg) => updateCompassLabel(yawDeg),
  });

  btnMap.addEventListener('click', () => {
    const shown = !minimapEl.classList.toggle('hidden');
    btnMap.classList.toggle('active', shown);
  });
  btnCloseMap.addEventListener('click', () => {
    minimapEl.classList.add('hidden');
    btnMap.classList.remove('active');
  });

  btnAuto.addEventListener('click', () => {
    const next = !panoViewer.autoRotate;
    panoViewer.setAutoRotate(next);
    btnAuto.classList.toggle('active', next);
  });

  btnGyro.addEventListener('click', async () => {
    const enabled = await panoViewer.toggleGyro();
    btnGyro.classList.toggle('active', enabled);
    if (enabled) {
      btnAuto.classList.remove('active');
      showToast('已开启手机陀螺仪环视');
    } else {
      showToast('已切换为手动触控环视');
    }
  });

  btnFs.addEventListener('click', () => {
    const fs = panoCard.classList.toggle('is-fullscreen');
    btnFs.textContent = fs ? '退出' : '全屏';
    btnFs.classList.toggle('active', fs);
    setTimeout(() => panoViewer.resize(), 60);
  });

  stage.addEventListener('pointerdown', () => {
    btnAuto.classList.remove('active');
    if (hint) hint.style.opacity = '0';
  }, { once: false });

  renderPanoPills();
  selectPanoScene(activePanoId);
}

function renderPanoPills() {
  const wrap = document.getElementById('panoRoomPills');
  wrap.innerHTML = PANORAMA_SCENES.map(
    (s) => `<button type="button" class="pano-pill ${s.id === activePanoId ? 'active' : ''}" data-pid="${s.id}">${s.shortName}</button>`
  ).join('');
  wrap.onclick = (e) => {
    const btn = e.target.closest('.pano-pill');
    if (btn) selectPanoScene(btn.dataset.pid);
  };
  const pinsWrap = document.getElementById('minimapPins');
  if (pinsWrap) {
    pinsWrap.innerHTML = PANORAMA_SCENES.filter((s) => s.pin).map(
      (s) => `<button type="button" class="map-pin ${s.id === activePanoId ? 'active' : ''}" style="left:${s.pin.x}%;top:${s.pin.y}%" data-pid="${s.id}">${s.shortName}</button>`
    ).join('');
    pinsWrap.onclick = (e) => {
      const btn = e.target.closest('.map-pin');
      if (btn) {
        selectPanoScene(btn.dataset.pid);
        document.getElementById('panoMinimap').classList.add('hidden');
        document.getElementById('btnMinimap').classList.remove('active');
      }
    };
  }
}

function selectPanoScene(sceneId) {
  const scene = PANORAMA_SCENES.find((s) => s.id === sceneId) || PANORAMA_SCENES[0];
  activePanoId = scene.id;
  document.getElementById('panoTitle').textContent = scene.title;
  document.getElementById('panoCaption').textContent = scene.caption;
  renderPanoPills();
  renderInteractiveFloorplans();
  if (panoViewer) panoViewer.loadScene(scene);
  updateCompassLabel(scene.initialYaw || 0);
}

function renderGallery() {
  const grid = document.getElementById('galleryGrid');
  document.getElementById('galleryCount').textContent = `${GALLERY_ITEMS.length} 张高清实景`;
  grid.innerHTML = GALLERY_ITEMS.map(
    (g) => `
    <article class="gallery-card" data-gid="${g.id}">
      <div class="gallery-thumb ${g.square ? 'square' : ''}">
        <img src="${g.image}" alt="${g.name}" loading="lazy" />
        <span class="gallery-tag">${g.tag}</span>
      </div>
      <div class="gallery-info">
        <div class="gallery-name">${g.name}</div>
        <div class="gallery-desc">${g.desc}</div>
      </div>
    </article>`
  ).join('');

  grid.onclick = (e) => {
    const card = e.target.closest('.gallery-card');
    if (!card) return;
    const item = GALLERY_ITEMS.find((g) => g.id === card.dataset.gid);
    if (item) openLightbox(item.image, item.name, item.desc);
  };
}

// ==========================================
// TAB 2: 50万预算与多笔实际支出记账
// ==========================================
function calcBudgetStats() {
  let allocatedSum = 0;
  let actualSum = 0;
  let entryCount = 0;
  const payerTotals = { Lucien: 0, '拯': 0, '共同': 0 };

  for (const g of state.budgetGroups) {
    for (const item of g.items) {
      allocatedSum += Number(item.budget) || 0;
      for (const e of item.entries || []) {
        const amt = Number(e.amount) || 0;
        actualSum += amt;
        entryCount += 1;
        const p = e.payer || '共同';
        payerTotals[p] = (payerTotals[p] || 0) + amt;
      }
    }
  }
  return { allocatedSum, actualSum, entryCount, payerTotals };
}

function itemActual(item) {
  return (item.entries || []).reduce((s, e) => s + (Number(e.amount) || 0), 0);
}

function findBudgetItem(itemId) {
  for (const g of state.budgetGroups) {
    for (const item of g.items) {
      if (item.id === itemId) return { group: g, item };
    }
  }
  return null;
}

function renderBudget() {
  const { allocatedSum, actualSum, entryCount, payerTotals } = calcBudgetStats();
  const totalBudget = Number(state.totalBudget) || allocatedSum;
  const remain = totalBudget - actualSum;
  const pct = totalBudget > 0 ? Math.min(100, (actualSum / totalBudget) * 100) : 0;

  document.getElementById('heroBudgetTotal').textContent = fmtMoney(totalBudget);
  document.getElementById('heroActualTotal').textContent = fmtMoney(actualSum);
  const remainEl = document.getElementById('heroRemainTotal');
  const remainLabel = document.getElementById('heroRemainLabel');
  if (remain < 0) {
    remainLabel.textContent = '已超支金额';
    remainEl.textContent = fmtMoney(Math.abs(remain));
    remainEl.classList.add('over');
  } else {
    remainLabel.textContent = '剩余可用预算';
    remainEl.textContent = fmtMoney(remain);
    remainEl.classList.remove('over');
  }
  document.getElementById('heroEntryCount').textContent = `${entryCount} 笔`;

  const fill = document.getElementById('heroProgressFill');
  fill.style.width = `${pct.toFixed(1)}%`;
  fill.classList.toggle('over', remain < 0);

  const payerWrap = document.getElementById('payerSummary');
  payerWrap.innerHTML = ['Lucien', '拯', '共同']
    .map((p) => `<span class="payer-badge">${p} ${fmtMoney(payerTotals[p] || 0)}</span>`)
    .join('');

  // Render quick category jump pills
  const totalItemsCount = state.budgetGroups.reduce((s, g) => s + g.items.length, 0);
  const groupPillsEl = document.getElementById('budgetGroupPills');
  if (groupPillsEl) {
    groupPillsEl.innerHTML =
      `<button type="button" class="filter-pill group-pill-bar ${budgetGroupFilter === 'all' ? 'active' : ''}" data-gfilter="all">全部大类(${totalItemsCount})</button>` +
      state.budgetGroups
        .map(
          (g) =>
            `<button type="button" class="filter-pill group-pill-bar ${budgetGroupFilter === g.id ? 'active' : ''}" data-gfilter="${g.id}">${g.shortName || g.title.slice(2, 6)}</button>`
        )
        .join('');
  }

  // Render groups & filtered items
  const q = budgetQuery.trim().toLowerCase();
  const container = document.getElementById('budgetGroupList');
  const htmlParts = [];

  for (const g of state.budgetGroups) {
    if (budgetGroupFilter !== 'all' && g.id !== budgetGroupFilter) continue;
    const groupBudget = g.items.reduce((s, i) => s + (Number(i.budget) || 0), 0);
    const groupActual = g.items.reduce((s, i) => s + itemActual(i), 0);

    const visibleItems = g.items.filter((item) => {
      const act = itemActual(item);
      const count = (item.entries || []).length;
      if (budgetFilter === 'recorded' && count === 0) return false;
      if (budgetFilter === 'unrecorded' && count > 0) return false;
      if (budgetFilter === 'over' && act <= (Number(item.budget) || 0)) return false;
      if (q) {
        const matchText = (
          item.name + ' ' + (item.scope || '') + ' ' + (item.hint || '') + ' ' + g.title + ' ' +
          (item.entries || []).map((e) => `${e.title} ${e.note || ''} ${e.payer || ''}`).join(' ')
        ).toLowerCase();
        if (!matchText.includes(q)) return false;
      }
      return true;
    });

    if (visibleItems.length === 0) continue;
    const isCollapsed = !!state.collapsedGroups[g.id] && !q && budgetGroupFilter === 'all';

    htmlParts.push(`
      <div class="budget-group" data-gid="${g.id}">
        <div class="budget-group-head" data-toggle-group="${g.id}">
          <div>
            <div class="group-title">${g.title}</div>
            <div class="group-sub">${visibleItems.length} 个细项 · 分配 ${fmtMoney(groupBudget)}</div>
          </div>
          <div class="group-right">
            <div class="group-actual">${fmtMoney(groupActual)}</div>
            <div class="group-budget">${groupBudget > 0 ? Math.round((groupActual / groupBudget) * 100) : 0}% 已用</div>
          </div>
        </div>
        ${isCollapsed ? '' : visibleItems.map((item) => {
          const act = itemActual(item);
          const bud = Number(item.budget) || 0;
          const cnt = (item.entries || []).length;
          const isOver = bud > 0 && act > bud;
          const ratio = bud > 0 ? Math.min(100, (act / bud) * 100) : (act > 0 ? 100 : 0);
          return `
            <div class="budget-item-row" data-open-item="${item.id}">
              <div class="item-top-line">
                <div>
                  <div class="item-name">${item.name}${item.scope ? `<span class="scope-badge">${item.scope}</span>` : ''}</div>
                  ${item.hint ? `<div class="item-note-hint">${item.hint}</div>` : ''}
                </div>
                <div class="item-amounts">
                  <div class="item-actual ${act === 0 ? 'zero' : ''} ${isOver ? 'over' : ''}">${fmtMoney(act)}</div>
                  <div class="item-target">预算 ${fmtMoney(bud)}</div>
                </div>
              </div>
              <div class="item-bar-line">
                <div class="item-mini-bar">
                  <div class="item-mini-fill ${isOver ? 'over' : ''}" style="width:${ratio.toFixed(1)}%"></div>
                </div>
                <span class="item-chip ${isOver ? 'over' : cnt > 0 ? 'has-entries' : ''}">
                  ${isOver ? `超 ${fmtMoney(act - bud)}` : cnt > 0 ? `${cnt} 笔记录` : '+ 记支出'}
                </span>
              </div>
            </div>`;
        }).join('')}
      </div>
    `);
  }

  if (htmlParts.length === 0) {
    container.innerHTML = '<div class="empty-state">没有匹配的预算细项，可清空筛选条件或新增自定义细项。</div>';
  } else {
    container.innerHTML = htmlParts.join('');
  }
}

document.getElementById('budgetGroupList').addEventListener('click', (e) => {
  const head = e.target.closest('[data-toggle-group]');
  if (head) {
    const gid = head.dataset.toggleGroup;
    state.collapsedGroups[gid] = !state.collapsedGroups[gid];
    persistState();
    renderBudget();
    return;
  }
  const row = e.target.closest('[data-open-item]');
  if (row) openItemSheet(row.dataset.openItem);
});

document.getElementById('budgetSearch').addEventListener('input', (e) => {
  budgetQuery = e.target.value;
  renderBudget();
});

document.getElementById('budgetGroupPills').addEventListener('click', (e) => {
  const btn = e.target.closest('.filter-pill');
  if (!btn) return;
  budgetGroupFilter = btn.dataset.gfilter;
  renderBudget();
});

document.getElementById('budgetFilterPills').addEventListener('click', (e) => {
  const btn = e.target.closest('.filter-pill');
  if (!btn) return;
  budgetFilter = btn.dataset.filter;
  document.querySelectorAll('#budgetFilterPills .filter-pill').forEach((b) =>
    b.classList.toggle('active', b === btn)
  );
  renderBudget();
});

document.getElementById('btnEditTotalBudget').addEventListener('click', () => {
  openSheet('TOTAL BUDGET', '调整总预算目标', `
    <div class="entry-form">
      <div class="field-full">
        <label class="field-label">总预算上限（元）</label>
        <input type="number" id="inpTotalBudget" class="field-input" value="${state.totalBudget}" step="10000" inputmode="decimal" />
      </div>
      <div class="card-sub" style="margin-top:6px;">当前 ${state.budgetGroups.reduce((s, g) => s + g.items.length, 0)} 个细项的分配合计为 <strong>${fmtMoney(calcBudgetStats().allocatedSum)}</strong>。</div>
      <button type="button" class="primary-btn full-width" id="saveTotalBudgetBtn">保存总预算</button>
    </div>
  `);
  document.getElementById('saveTotalBudgetBtn').onclick = () => {
    const val = Number(document.getElementById('inpTotalBudget').value);
    if (!val || val <= 0) return showToast('请输入有效金额');
    state.totalBudget = Math.round(val);
    persistState();
    renderBudget();
    closeSheet();
    showToast('总预算已更新');
  };
});

document.getElementById('btnAllEntries').addEventListener('click', () => openAllEntriesSheet());
fabQuickAdd.addEventListener('click', () => openQuickAddSheet());
document.getElementById('btnAddCustomBudgetItem').addEventListener('click', () => openNewBudgetItemSheet());

function openItemSheet(itemId) {
  const found = findBudgetItem(itemId);
  if (!found) return;
  const { group, item } = found;
  const act = itemActual(item);
  const bud = Number(item.budget) || 0;
  const diff = bud - act;
  let selectedPayer = '共同';
  let selectedStatus = '已付清';

  const renderContent = () => {
    const curAct = itemActual(item);
    const curBud = Number(item.budget) || 0;
    const curDiff = curBud - curAct;
    const entries = (item.entries || []).slice().sort((a, b) => (b.date || '').localeCompare(a.date || ''));

    openSheet(group.title, item.name, `
      <div class="sheet-summary-strip">
        <div>
          <div class="sum-label">本项预算</div>
          <div class="sum-val">${fmtMoney(curBud)}</div>
        </div>
        <div>
          <div class="sum-label">已支出（${entries.length}笔）</div>
          <div class="sum-val ${curDiff < 0 ? 'over' : ''}">${fmtMoney(curAct)}</div>
        </div>
        <div>
          <div class="sum-label">${curDiff < 0 ? '超出' : '剩余'}</div>
          <div class="sum-val ${curDiff < 0 ? 'over' : ''}">${fmtMoney(Math.abs(curDiff))}</div>
        </div>
      </div>

      <form class="entry-form" id="addEntryForm">
        <div class="form-section-title">+ 新增一条支出记录</div>
        <div class="field-grid">
          <div>
            <label class="field-label">金额（元）*</label>
            <input type="number" id="fAmount" class="field-input" placeholder="如 12800" step="0.01" inputmode="decimal" required />
          </div>
          <div>
            <label class="field-label">日期</label>
            <input type="date" id="fDate" class="field-input" value="${todayStr()}" />
          </div>
        </div>
        <div class="field-full">
          <label class="field-label">支出说明 / 商家 / 型号 *</label>
          <input type="text" id="fTitle" class="field-input" placeholder="如：水电材料定金 / 伟星水管 / 师傅人工尾款" required />
        </div>
        <div class="field-grid">
          <div>
            <label class="field-label">付款人</label>
            <div class="seg-row" id="segPayer">
              ${['Lucien', '拯', '共同'].map((p) => `<button type="button" class="seg-btn ${p === selectedPayer ? 'active' : ''}" data-val="${p}">${p}</button>`).join('')}
            </div>
          </div>
          <div>
            <label class="field-label">款项节点</label>
            <div class="seg-row" id="segStatus">
              ${['定金', '进度款', '已付清'].map((s) => `<button type="button" class="seg-btn ${s === selectedStatus ? 'active' : ''}" data-val="${s}">${s}</button>`).join('')}
            </div>
          </div>
        </div>
        <div class="field-full">
          <label class="field-label">补充备注（选填）</label>
          <input type="text" id="fNote" class="field-input" placeholder="如：含安装费、质保5年、合同尾款待验收后付" />
        </div>
        <button type="submit" class="primary-btn full-width">保存这条支出记录</button>
      </form>

      <div class="form-section-title" style="display:flex;justify-content:space-between;align-items:center;">
        <span>历史支出明细（${entries.length} 笔）</span>
        <button type="button" class="mini-link-btn" style="color:var(--bronze);" id="btnEditItemBudget">修改本项预算</button>
      </div>

      <div class="entries-list" id="itemEntriesList">
        ${entries.length === 0 ? '<div class="empty-state">这一项还没有记账记录，在上方可直接记录定金、材料费、工费等多条明细。</div>' : entries.map((e) => `
          <div class="entry-card">
            <div>
              <div class="entry-title">${escapeHtml(e.title)}</div>
              <div class="entry-meta">
                <span>${e.date || ''}</span>
                <span class="entry-tag">${escapeHtml(e.payer || '共同')}</span>
                <span class="entry-tag">${escapeHtml(e.status || '已付清')}</span>
              </div>
              ${e.note ? `<div class="item-note-hint" style="margin-top:5px;">${escapeHtml(e.note)}</div>` : ''}
            </div>
            <div class="entry-right">
              <div class="entry-amt">${fmtMoney(e.amount)}</div>
              <button type="button" class="entry-del" data-del-entry="${e.id}">删除</button>
            </div>
          </div>
        `).join('')}
      </div>
    `);

    document.getElementById('segPayer').onclick = (ev) => {
      const b = ev.target.closest('.seg-btn');
      if (!b) return;
      selectedPayer = b.dataset.val;
      document.querySelectorAll('#segPayer .seg-btn').forEach((x) => x.classList.toggle('active', x === b));
    };
    document.getElementById('segStatus').onclick = (ev) => {
      const b = ev.target.closest('.seg-btn');
      if (!b) return;
      selectedStatus = b.dataset.val;
      document.querySelectorAll('#segStatus .seg-btn').forEach((x) => x.classList.toggle('active', x === b));
    };

    document.getElementById('addEntryForm').onsubmit = (ev) => {
      ev.preventDefault();
      const amt = Number(document.getElementById('fAmount').value);
      const title = document.getElementById('fTitle').value.trim();
      const date = document.getElementById('fDate').value || todayStr();
      const note = document.getElementById('fNote').value.trim();
      if (!amt || amt <= 0) return showToast('请输入大于 0 的金额');
      if (!title) return showToast('请填写支出说明');

      item.entries = item.entries || [];
      item.entries.unshift({
        id: uid(),
        amount: Math.round(amt * 100) / 100,
        title,
        date,
        payer: selectedPayer,
        status: selectedStatus,
        note,
      });
      persistState();
      renderBudget();
      renderInteractiveFloorplans();
      renderContent();
      showToast(`已记录 ${fmtMoney(amt)}`);
    };

    document.getElementById('itemEntriesList').onclick = (ev) => {
      const btn = ev.target.closest('[data-del-entry]');
      if (!btn) return;
      const eid = btn.dataset.delEntry;
      item.entries = (item.entries || []).filter((e) => e.id !== eid);
      persistState();
      renderBudget();
      renderInteractiveFloorplans();
      renderContent();
      showToast('已删除该笔记录');
    };

    document.getElementById('btnEditItemBudget').onclick = () => {
      const nextStr = prompt(`调整「${item.name}」的预算分配（元）：`, String(item.budget));
      if (nextStr === null) return;
      const nextVal = Number(nextStr);
      if (Number.isNaN(nextVal) || nextVal < 0) return showToast('请输入有效数字');
      item.budget = Math.round(nextVal);
      persistState();
      renderBudget();
      renderContent();
      showToast('细项预算已更新');
    };
  };

  renderContent();
}

function openQuickAddSheet(preselectItemId = null) {
  const defaultFound = preselectItemId ? findBudgetItem(preselectItemId) : null;
  let activeGroupId = defaultFound ? defaultFound.group.id : state.budgetGroups[0].id;
  let selectedItemId = defaultFound ? defaultFound.item.id : state.budgetGroups[0].items[0].id;
  let pickerSearch = '';
  let selectedPayer = '共同';
  let selectedStatus = '已付清';

  openSheet('QUICK RECORD', '快速记一笔装修支出', `
    <form class="entry-form" id="quickAddForm" style="background:transparent;border:none;padding:0;margin-bottom:0;">
      <div class="field-full">
        <label class="field-label">1. 选择归属细项（点大类或直接搜，告别系统下拉框）</label>
        <input type="search" id="qItemSearch" class="field-input" placeholder="搜关键词：水电 / 灯具 / 开关 / 胡桃木 / 壁炉…" style="margin-bottom:8px;" />
        <div class="picker-group-pills" id="qPickerGroups"></div>
        <div class="picker-item-grid" id="qPickerItems"></div>
      </div>

      <div class="field-full">
        <label class="field-label">2. 实际支出金额（元）*</label>
        <div class="amount-input-hero">
          <span class="amount-currency">¥</span>
          <input type="number" id="qAmount" placeholder="0" step="0.01" inputmode="decimal" required />
        </div>
        <div class="quick-amt-row" id="qAmtChips">
          <button type="button" class="quick-amt-chip" data-add="1000">+1千</button>
          <button type="button" class="quick-amt-chip" data-add="3000">+3千</button>
          <button type="button" class="quick-amt-chip" data-add="5000">+5千</button>
          <button type="button" class="quick-amt-chip" data-add="10000">+1万</button>
        </div>
      </div>

      <div class="field-full">
        <label class="field-label">3. 支出说明 / 商家 / 型号 *</label>
        <input type="text" id="qTitle" class="field-input" placeholder="如：水电材料定金 / 柔光砖首付 / 师傅人工尾款" required />
      </div>

      <div class="field-grid">
        <div>
          <label class="field-label">付款人</label>
          <div class="seg-row" id="qSegPayer">
            ${['Lucien', '拯', '共同'].map((p) => `<button type="button" class="seg-btn ${p === selectedPayer ? 'active' : ''}" data-val="${p}">${p}</button>`).join('')}
          </div>
        </div>
        <div>
          <label class="field-label">日期</label>
          <input type="date" id="qDate" class="field-input" value="${todayStr()}" />
        </div>
      </div>

      <div class="field-full">
        <label class="field-label">款项节点</label>
        <div class="seg-row" id="qSegStatus">
          ${['定金', '进度款', '已付清'].map((s) => `<button type="button" class="seg-btn ${s === selectedStatus ? 'active' : ''}" data-val="${s}">${s}</button>`).join('')}
        </div>
      </div>

      <div class="field-full">
        <label class="field-label">补充备注（选填）</label>
        <input type="text" id="qNote" class="field-input" placeholder="门店地址、合同号或质保约定" />
      </div>

      <button type="submit" class="primary-btn full-width" style="height:48px;">立即入账</button>
    </form>
  `);

  const renderPicker = () => {
    const grpEl = document.getElementById('qPickerGroups');
    const itemsEl = document.getElementById('qPickerItems');
    const q = pickerSearch.trim().toLowerCase();

    grpEl.innerHTML = state.budgetGroups
      .map(
        (g) => `<button type="button" class="filter-pill group-pill-bar ${!q && g.id === activeGroupId ? 'active' : ''}" data-pgid="${g.id}">${escapeHtml(g.shortName || g.title.slice(2, 6))}</button>`
      )
      .join('');

    let pool = [];
    if (q) {
      for (const g of state.budgetGroups) {
        for (const it of g.items) {
          if (`${it.name} ${it.hint || ''} ${it.scope || ''} ${g.title}`.toLowerCase().includes(q)) {
            pool.push(it);
          }
        }
      }
    } else {
      const grp = state.budgetGroups.find((g) => g.id === activeGroupId) || state.budgetGroups[0];
      pool = grp.items;
    }

    if (pool.length && !pool.some((it) => it.id === selectedItemId)) {
      selectedItemId = pool[0].id;
    }

    itemsEl.innerHTML =
      pool.length === 0
        ? '<div class="empty-state" style="padding:14px;">没有匹配的细项</div>'
        : pool
            .map((it) => {
              const act = itemActual(it);
              const sel = it.id === selectedItemId;
              return `<button type="button" class="picker-item-card ${sel ? 'selected' : ''}" data-pick-item="${it.id}">
                <div class="picker-item-left">
                  <div class="picker-item-name">${escapeHtml(it.name)}${it.scope ? `<span class="scope-badge">${escapeHtml(it.scope)}</span>` : ''}</div>
                  <div class="picker-item-meta">预算 ${fmtMoney(it.budget)} · 已花 ${fmtMoney(act)}</div>
                </div>
                <span class="picker-check">✓</span>
              </button>`;
            })
            .join('');
  };

  renderPicker();

  document.getElementById('qItemSearch').addEventListener('input', (ev) => {
    pickerSearch = ev.target.value;
    renderPicker();
  });

  document.getElementById('qPickerGroups').onclick = (ev) => {
    const b = ev.target.closest('[data-pgid]');
    if (!b) return;
    pickerSearch = '';
    document.getElementById('qItemSearch').value = '';
    activeGroupId = b.dataset.pgid;
    renderPicker();
  };

  document.getElementById('qPickerItems').onclick = (ev) => {
    const c = ev.target.closest('[data-pick-item]');
    if (!c) return;
    selectedItemId = c.dataset.pickItem;
    renderPicker();
  };

  document.getElementById('qAmtChips').onclick = (ev) => {
    const b = ev.target.closest('[data-add]');
    if (!b) return;
    const inp = document.getElementById('qAmount');
    const cur = Number(inp.value) || 0;
    inp.value = String(cur + Number(b.dataset.add));
  };

  document.getElementById('qSegPayer').onclick = (ev) => {
    const b = ev.target.closest('.seg-btn');
    if (!b) return;
    selectedPayer = b.dataset.val;
    document.querySelectorAll('#qSegPayer .seg-btn').forEach((x) => x.classList.toggle('active', x === b));
  };
  document.getElementById('qSegStatus').onclick = (ev) => {
    const b = ev.target.closest('.seg-btn');
    if (!b) return;
    selectedStatus = b.dataset.val;
    document.querySelectorAll('#qSegStatus .seg-btn').forEach((x) => x.classList.toggle('active', x === b));
  };
  document.getElementById('quickAddForm').onsubmit = (ev) => {
    ev.preventDefault();
    const amt = Number(document.getElementById('qAmount').value);
    const title = document.getElementById('qTitle').value.trim();
    const date = document.getElementById('qDate').value || todayStr();
    const note = document.getElementById('qNote').value.trim();
    if (!amt || amt <= 0) return showToast('请输入大于 0 的金额');
    if (!title) return showToast('请填写支出说明');

    const found = findBudgetItem(selectedItemId);
    if (!found) return showToast('请选择归属预算细项');
    found.item.entries = found.item.entries || [];
    found.item.entries.unshift({
      id: uid(),
      amount: Math.round(amt * 100) / 100,
      title,
      date,
      payer: selectedPayer,
      status: selectedStatus,
      note,
    });
    persistState();
    renderBudget();
    renderInteractiveFloorplans();
    closeSheet();
    showToast(`已计入「${found.item.name}」 ${fmtMoney(amt)}`);
  };
}

function openAllEntriesSheet() {
  const all = [];
  for (const g of state.budgetGroups) {
    for (const item of g.items) {
      for (const e of item.entries || []) {
        all.push({ ...e, itemId: item.id, itemName: item.name, groupTitle: g.title });
      }
    }
  }
  all.sort((a, b) => (b.date || '').localeCompare(a.date || ''));
  const total = all.reduce((s, e) => s + (Number(e.amount) || 0), 0);

  openSheet('LEDGER HISTORY', `全部实际支出流水（${all.length} 笔）`, `
    <div class="sheet-summary-strip" style="grid-template-columns:1fr 1fr;">
      <div>
        <div class="sum-label">累计支出总额</div>
        <div class="sum-val">${fmtMoney(total)}</div>
      </div>
      <div>
        <div class="sum-label">流水导出</div>
        <div class="sum-val"><button type="button" id="sheetExportCsvBtn" class="mini-link-btn" style="color:var(--bronze);font-size:14px;">下载 Excel CSV ›</button></div>
      </div>
    </div>
    <div class="entries-list" id="allEntriesList">
      ${all.length === 0 ? '<div class="empty-state">还没有任何支出记录，点击任意细项或右下角「+ 记一笔」即可开始记账。</div>' : all.map((e) => `
        <div class="entry-card" data-jump-item="${e.itemId}" style="cursor:pointer;">
          <div>
            <div class="entry-title">${escapeHtml(e.title)}</div>
            <div class="entry-meta">
              <span>${e.date || ''}</span>
              <span class="entry-tag">${escapeHtml(e.itemName)}</span>
              <span class="entry-tag">${escapeHtml(e.payer || '共同')} · ${escapeHtml(e.status || '')}</span>
            </div>
            ${e.note ? `<div class="item-note-hint" style="margin-top:4px;">${escapeHtml(e.note)}</div>` : ''}
          </div>
          <div class="entry-right">
            <div class="entry-amt">${fmtMoney(e.amount)}</div>
          </div>
        </div>
      `).join('')}
    </div>
  `);

  document.getElementById('sheetExportCsvBtn').onclick = () => exportCsvClient();
  document.getElementById('allEntriesList').onclick = (ev) => {
    const card = ev.target.closest('[data-jump-item]');
    if (card) openItemSheet(card.dataset.jumpItem);
  };
}

function openNewBudgetItemSheet() {
  let pickedGroupId = state.budgetGroups[0].id;
  openSheet('CUSTOM ITEM', '新增自定义预算细项', `
    <form class="entry-form" id="newItemForm" style="background:transparent;border:none;padding:0;margin-bottom:0;">
      <div class="field-full">
        <label class="field-label">所属大类</label>
        <div class="picker-group-pills" id="niGroupPills">
          ${state.budgetGroups.map((g) => `<button type="button" class="filter-pill group-pill-bar ${g.id === pickedGroupId ? 'active' : ''}" data-ngid="${g.id}">${escapeHtml(g.shortName || g.title.slice(2, 6))}</button>`).join('')}
        </div>
      </div>
      <div class="field-full">
        <label class="field-label">细项名称 *</label>
        <input type="text" id="niName" class="field-input" placeholder="如：全屋地暖 / 全屋净软水 / 独立设计费" required />
      </div>
      <div class="field-full">
        <label class="field-label">计划预算（元）</label>
        <input type="number" id="niBudget" class="field-input" placeholder="如 10000" value="5000" inputmode="decimal" />
      </div>
      <div class="field-full">
        <label class="field-label">说明备注（选填）</label>
        <input type="text" id="niHint" class="field-input" placeholder="规格、品牌或注意事项" />
      </div>
      <button type="submit" class="primary-btn full-width" style="height:48px;">添加到预算表</button>
    </form>
  `);

  document.getElementById('niGroupPills').onclick = (ev) => {
    const b = ev.target.closest('[data-ngid]');
    if (!b) return;
    pickedGroupId = b.dataset.ngid;
    document.querySelectorAll('#niGroupPills [data-ngid]').forEach((x) => x.classList.toggle('active', x === b));
  };

  document.getElementById('newItemForm').onsubmit = (ev) => {
    ev.preventDefault();
    const gid = pickedGroupId;
    const name = document.getElementById('niName').value.trim();
    const budget = Math.max(0, Math.round(Number(document.getElementById('niBudget').value) || 0));
    const hint = document.getElementById('niHint').value.trim();
    if (!name) return showToast('请填写细项名称');
    const g = state.budgetGroups.find((x) => x.id === gid);
    if (!g) return;
    g.items.push({ id: uid(), name, scope: '自定义', budget, hint, entries: [] });
    persistState();
    renderBudget();
    closeSheet();
    showToast(`已新增「${name}」`);
  };
}

// ==========================================
// TAB 3: FULL RENOVATION PROCESS CHECKLIST
// ==========================================
function renderProcess() {
  let totalTasks = 0;
  let doneTasks = 0;
  let currentStageTitle = '全部完工 · 恭喜入住！';

  for (const ph of DEFAULT_PHASES) {
    let phaseHasTodo = false;
    for (const t of ph.tasks) {
      totalTasks += 1;
      if (state.completedTasks[t.id]) doneTasks += 1;
      else phaseHasTodo = true;
    }
    if (phaseHasTodo && currentStageTitle === '全部完工 · 恭喜入住！') {
      currentStageTitle = ph.title;
    }
  }

  const pct = totalTasks > 0 ? Math.round((doneTasks / totalTasks) * 100) : 0;
  document.getElementById('processPctText').textContent = `${pct}%`;
  document.getElementById('processBarFill').style.width = `${pct}%`;
  document.getElementById('processCountText').textContent = `已完成 ${doneTasks} / ${totalTasks} 项关键节点`;
  document.getElementById('processCurrentStage').textContent = `当前阶段：${currentStageTitle}`;

  const list = document.getElementById('processPhaseList');
  list.innerHTML = DEFAULT_PHASES.map((ph) => {
    const phDone = ph.tasks.filter((t) => state.completedTasks[t.id]).length;
    const filteredTasks = ph.tasks.filter((t) => {
      const done = !!state.completedTasks[t.id];
      if (processFilter === 'todo' && done) return false;
      if (processFilter === 'done' && !done) return false;
      return true;
    });
    if (filteredTasks.length === 0) return '';
    const isCollapsed = !!state.collapsedPhases[ph.id];

    return `
      <div class="phase-card ${isCollapsed ? 'collapsed' : ''}" data-ph="${ph.id}">
        <div class="phase-head" data-toggle-phase="${ph.id}">
          <div>
            <div class="phase-badge">${ph.code}</div>
            <div class="phase-title">${ph.title}</div>
            <div class="phase-duration">${ph.duration}</div>
          </div>
          <span class="phase-count ${phDone === ph.tasks.length ? 'all-done' : ''}">${phDone}/${ph.tasks.length}</span>
        </div>
        <div class="phase-tasks">
          ${filteredTasks.map((t) => {
            const done = !!state.completedTasks[t.id];
            return `
              <div class="task-row ${done ? 'done' : ''}">
                <button type="button" class="task-check ${done ? 'checked' : ''}" data-check-task="${t.id}" aria-label="完成">${done ? '✓' : ''}</button>
                <div class="task-body">
                  <div class="task-title">
                    ${escapeHtml(t.title)}
                    ${t.tag ? `<span class="task-tag">${escapeHtml(t.tag)}</span>` : ''}
                  </div>
                  <div class="task-tip">${escapeHtml(t.tip)}</div>
                </div>
              </div>`;
          }).join('')}
        </div>
      </div>`;
  }).join('') || '<div class="empty-state">该筛选下暂无节点。</div>';
}

document.getElementById('processPhaseList').addEventListener('click', (e) => {
  const chk = e.target.closest('[data-check-task]');
  if (chk) {
    const tid = chk.dataset.checkTask;
    state.completedTasks[tid] = !state.completedTasks[tid];
    persistState();
    renderProcess();
    return;
  }
  const head = e.target.closest('[data-toggle-phase]');
  if (head) {
    const pid = head.dataset.togglePhase;
    state.collapsedPhases[pid] = !state.collapsedPhases[pid];
    persistState();
    renderProcess();
  }
});

document.getElementById('processFilterPills').addEventListener('click', (e) => {
  const btn = e.target.closest('.filter-pill');
  if (!btn) return;
  processFilter = btn.dataset.pfilter;
  document.querySelectorAll('#processFilterPills .filter-pill').forEach((b) =>
    b.classList.toggle('active', b === btn)
  );
  renderProcess();
});

// ==========================================
// TAB 4: FLOORPLAN, BRING-OVER & BACKUP
// ==========================================
const BRING_STATUSES = ['待整理', '已预埋对接', '已进场', '已安装调试'];

function renderPlanTab() {
  document.getElementById('dimGrid').innerHTML = FLOORPLAN_DIMS.map(
    (d) => `<div class="dim-item"><div class="dim-label">${d.label}</div><div class="dim-val">${d.value}</div></div>`
  ).join('');

  const boWrap = document.getElementById('bringoverList');
  boWrap.innerHTML = DEFAULT_BRING_OVER.map((b) => {
    const st = state.bringOverStatus[b.id] || b.status;
    const isReady = st === '已安装调试' || st === '已进场';
    return `
      <div class="bring-card">
        <div class="bring-top">
          <div class="bring-name">${b.name} <span class="item-chip" style="margin-left:4px;">${b.badge}</span></div>
          <button type="button" class="bring-status-btn ${isReady ? 'ready' : ''}" data-cycle-bo="${b.id}">${st} ↻</button>
        </div>
        <div class="bring-detail">${b.detail}</div>
      </div>`;
  }).join('');

  boWrap.onclick = (e) => {
    const btn = e.target.closest('[data-cycle-bo]');
    if (!btn) return;
    const bid = btn.dataset.cycleBo;
    const cur = state.bringOverStatus[bid] || BRING_STATUSES[0];
    const idx = BRING_STATUSES.indexOf(cur);
    const next = BRING_STATUSES[(idx + 1) % BRING_STATUSES.length];
    state.bringOverStatus[bid] = next;
    persistState();
    renderPlanTab();
    showToast(`状态更新为：${next}`);
  };
}

const openFloorplanLightbox = () =>
  openLightbox(
    './assets/floorplan_original.jpg',
    '乾道湘江湾 232㎡ 原始改造平面方案',
    '点击图片可放大查看毫米级精确尺寸标注（双指或滚动查看细节）'
  );

const btnHomeZoom = document.getElementById('btnHomeZoomPlan');
if (btnHomeZoom) btnHomeZoom.addEventListener('click', openFloorplanLightbox);
document.getElementById('btnZoomFloorplan').addEventListener('click', openFloorplanLightbox);

function csvCell(val) {
  const s = String(val ?? '');
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function exportCsvClient() {
  const rows = [['大类', '细项名称', '细项预算(元)', '日期', '支出说明/商家', '金额(元)', '付款人', '款项状态', '备注']];
  for (const g of state.budgetGroups || []) {
    for (const item of g.items || []) {
      const entries = item.entries || [];
      if (entries.length === 0) {
        rows.push([g.title, item.name, item.budget, '', '（暂无支出记录）', 0, '', '', '']);
      } else {
        for (const e of entries) {
          rows.push([g.title, item.name, item.budget, e.date || '', e.title || '', Number(e.amount) || 0, e.payer || '', e.status || '', e.note || '']);
        }
      }
    }
  }
  const csv = '\uFEFF' + rows.map((r) => r.map(csvCell).join(',')).join('\r\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `xiangjiangwan-232-budget-${todayStr()}.csv`;
  a.click();
  URL.revokeObjectURL(a.href);
  showToast('已导出 Excel CSV 账单');
}

document.getElementById('btnExportCsv').addEventListener('click', exportCsvClient);

document.getElementById('btnShareSync').addEventListener('click', () => {
  const syncText = JSON.stringify(state);
  openSheet('WECHAT SYNC', 'Lucien & 拯 · 微信双人同步', `
    <div class="entry-form">
      <div class="form-section-title">发给对方（复制当前全部账单和进度）</div>
      <button type="button" class="primary-btn full-width" id="btnCopySyncCode">一键复制同步数据</button>
    </div>
    <div class="entry-form">
      <div class="form-section-title">导入对方发来的同步数据</div>
      <div class="field-full">
        <textarea id="inpSyncPaste" class="field-input" rows="4" placeholder="把对方微信发来的同步文本粘贴到这里…"></textarea>
      </div>
      <button type="button" class="outline-btn full-width" id="btnApplySyncCode">覆盖导入最新数据</button>
    </div>
  `);
  document.getElementById('btnCopySyncCode').onclick = async () => {
    try {
      await navigator.clipboard.writeText(syncText);
      showToast('已复制，直接去微信粘贴发给对方');
    } catch {
      const ta = document.getElementById('inpSyncPaste');
      ta.value = syncText;
      ta.select();
      document.execCommand('copy');
      showToast('已复制同步文本');
    }
  };
  document.getElementById('btnApplySyncCode').onclick = () => {
    const raw = document.getElementById('inpSyncPaste').value.trim();
    if (!raw) return showToast('请先粘贴同步数据');
    try {
      state = mergeWithDefaults(JSON.parse(raw));
      persistState();
      renderAll();
      closeSheet();
      showToast('已成功导入对方最新账单和进度');
    } catch {
      showToast('格式不正确，请确认完整复制了同步文本');
    }
  };
});

document.getElementById('btnExportJson').addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `xiangjiangwan-232-backup-${todayStr()}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
  showToast('已导出 JSON 备份文件');
});

document.getElementById('inputImportJson').addEventListener('change', async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const text = await file.text();
    const parsed = JSON.parse(text);
    state = mergeWithDefaults(parsed);
    persistState();
    renderAll();
    showToast('备份已导入并同步');
  } catch {
    showToast('导入失败，请确认是有效的备份 JSON');
  }
  e.target.value = '';
});

// ==========================================
// SHEET & LIGHTBOX HELPERS
// ==========================================
function openSheet(kicker, title, html) {
  sheetKicker.textContent = kicker;
  sheetTitle.textContent = title;
  sheetBody.innerHTML = html;
  sheetBackdrop.classList.remove('hidden');
  document.body.style.overflow = 'hidden';
}

function closeSheet() {
  sheetBackdrop.classList.add('hidden');
  document.body.style.overflow = '';
}

document.getElementById('sheetClose').addEventListener('click', closeSheet);
sheetBackdrop.addEventListener('click', (e) => {
  if (e.target === sheetBackdrop) closeSheet();
});

function openLightbox(src, title, caption) {
  lightboxImg.src = src;
  lightboxImg.classList.remove('zoomed');
  lightboxTitle.textContent = title || '';
  lightboxCaption.textContent = caption || '';
  lightbox.classList.remove('hidden');
  document.body.style.overflow = 'hidden';
}

function closeLightbox() {
  lightbox.classList.add('hidden');
  document.body.style.overflow = '';
}

document.getElementById('lightboxClose').addEventListener('click', closeLightbox);
lightboxImg.addEventListener('click', () => {
  lightboxImg.classList.toggle('zoomed');
});

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderAll() {
  renderInteractiveFloorplans();
  renderGallery();
  renderBudget();
  renderProcess();
  renderPlanTab();
}

function initModel3D() {
  const stageEl = document.getElementById('model3dStage');
  if (!stageEl) return;

  const appShell = document.querySelector('.app-shell');
  const titleEl = document.getElementById('model3dTitle');
  const captionEl = document.getElementById('model3dCaption');
  const presetsEl = document.getElementById('model3dPresets');
  const loadingEl = document.getElementById('model3dLoading');
  const loadingTextEl = document.getElementById('model3dLoadingText');
  const hintEl = document.getElementById('model3dHint');
  const walkHud = document.getElementById('walkHud');
  const joyEl = document.getElementById('walkJoystick');
  const knobEl = document.getElementById('walkJoyKnob');
  const btnWalk = document.getElementById('btn3dWalkToggle');
  const btnAutoTour = document.getElementById('btn3dAutoTour');
  const btnMode = document.getElementById('btn3dModeToggle');
  const btnMood = document.getElementById('btn3dMood');
  const btnCeiling = document.getElementById('btn3dCeiling');
  const btnRotate = document.getElementById('btn3dRotate');
  const btnWide = document.getElementById('btn3dWide');
  const btnFull = document.getElementById('btn3dFullscreen');

  if (window.innerWidth >= 900 && appShell) {
    appShell.classList.add('wide-mode');
    btnWide.classList.add('active');
  }

  function sync3dButtons(preset) {
    const isCut = modelViewer ? modelViewer.cutaway : true;
    const isWalk = modelViewer ? modelViewer.walkMode : false;
    const isTour = modelViewer ? modelViewer.walkTourActive : false;

    btnMode.textContent = isCut ? '开顶沙盘' : '室内无主灯';
    btnMode.classList.toggle('active', isCut && !isWalk);
    btnCeiling.textContent = isCut ? '装吊顶' : '开顶看';
    btnCeiling.classList.toggle('active', !isCut);

    if (btnWalk) {
      btnWalk.textContent = isWalk ? '退出漫步' : '🚶 沉浸漫步';
      btnWalk.classList.toggle('active', isWalk);
    }
    if (walkHud) walkHud.classList.toggle('hidden', !isWalk);
    if (hintEl) hintEl.classList.toggle('hidden', isWalk);
    if (btnRotate) btnRotate.classList.toggle('hidden', isWalk);
    if (btnAutoTour) {
      btnAutoTour.classList.toggle('hidden', !isWalk);
      btnAutoTour.classList.toggle('active', isTour);
      btnAutoTour.textContent = isTour ? '暂停巡游' : '自动巡游';
    }

    const p = preset || MODEL_CAMERA_PRESETS.find((x) => x.id === (modelViewer?.activePresetId || 'birdseye')) || MODEL_CAMERA_PRESETS[0];
    if (!isWalk) {
      titleEl.textContent = `${p.label} · ${isCut ? '开顶沙盘' : '室内无主灯'}`;
      captionEl.textContent = p.caption;
    }
    presetsEl.querySelectorAll('.pano-pill').forEach((el) => {
      el.classList.toggle('active', el.dataset.presetId === p.id);
    });
  }

  const initialUrlPreset = new URLSearchParams(location.search).get('preset') || 'birdseye';
  presetsEl.innerHTML = MODEL_CAMERA_PRESETS.map(
    (p) => `<button type="button" class="pano-pill ${p.id === initialUrlPreset ? 'active' : ''}" data-preset-id="${p.id}">${escapeHtml(p.label)}</button>`
  ).join('');

  modelViewer = new ArchitecturalModelViewer(stageEl, {
    onPresetChange: (preset) => sync3dButtons(preset),
    onWalkModeChange: () => sync3dButtons(),
    onMoodChange: (mood) => {
      if (btnMood) btnMood.textContent = mood.label;
    },
    onSmartInteract: (msg) => {
      showToast(msg);
    },
    onWalkLocation: ({ room, note }) => {
      if (!modelViewer?.walkMode) return;
      const tourTag = modelViewer.walkTourActive ? '自动回家巡游' : '沉浸漫步';
      titleEl.textContent = `${tourTag} · ${room}`;
      captionEl.textContent = note || `当前位于「${room}」：推摇杆或轻点地面走动，点击墙面智能面板、黄铜开关或壁炉可直接控灯互动。`;
    },
    onLoadProgress: (pct) => {
      if (pct < 0) {
        loadingTextEl.textContent = '3D 模型加载失败，请刷新页面重试';
      } else {
        loadingTextEl.textContent = `正在加载 232㎡ 圆弧吊顶、磁吸无主灯与智能面板模型… ${pct}%`;
      }
    },
    onLoaded: () => {
      loadingEl.classList.add('hidden');
      const qp = new URLSearchParams(location.search);
      const initPreset = qp.get('preset');
      const initMood = qp.get('mood');
      const initWalk = qp.get('walk');
      const initTour = qp.get('tour');
      if (initMood && modelViewer) {
        while (modelViewer.getCurrentMood().id !== initMood) {
          const m = modelViewer.cycleLightingMood();
          if (btnMood) btnMood.textContent = m.label;
          if (modelViewer.moodIndex === 0) break;
        }
      }
      if (initTour === '1' && modelViewer) {
        modelViewer.enterWalkMode([3.68, 9.65], [7.10, 9.65, 1.48], true);
      } else if (initWalk === '1' && modelViewer) {
        modelViewer.goToPreset('walk_home', 0);
      } else if (initPreset && modelViewer) {
        modelViewer.goToPreset(initPreset, 0);
      } else {
        sync3dButtons(MODEL_CAMERA_PRESETS[0]);
      }
      setTimeout(() => {
        if (hintEl) hintEl.style.opacity = '0.78';
      }, 3500);
    },
  });

  // Bust browser cache on v4 ultra-tactile curved ceiling, magnetic luminaire & smart switch model
  modelViewer.loadModel('./assets/xiangjiangwan_232.glb?v=4');
  sync3dButtons(MODEL_CAMERA_PRESETS.find((p) => p.id === initialUrlPreset) || MODEL_CAMERA_PRESETS[0]);

  // Virtual Thumb Joystick pointer handler
  if (joyEl && knobEl) {
    let joyPid = null;
    const maxR = 26;
    const updateJoy = (clientX, clientY) => {
      const rect = joyEl.getBoundingClientRect();
      const cx = rect.left + rect.width * 0.5;
      const cy = rect.top + rect.height * 0.5;
      let dx = clientX - cx;
      let dy = clientY - cy;
      const dist = Math.hypot(dx, dy);
      if (dist > maxR) {
        dx = (dx / dist) * maxR;
        dy = (dy / dist) * maxR;
      }
      knobEl.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
      if (modelViewer) {
        modelViewer.setJoystickInput(dx / maxR, -dy / maxR);
      }
    };
    const resetJoy = () => {
      joyPid = null;
      knobEl.style.transform = 'translate(0px, 0px)';
      if (modelViewer) modelViewer.setJoystickInput(0, 0);
    };
    joyEl.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      joyPid = e.pointerId;
      joyEl.setPointerCapture?.(e.pointerId);
      updateJoy(e.clientX, e.clientY);
    });
    joyEl.addEventListener('pointermove', (e) => {
      if (e.pointerId !== joyPid) return;
      e.stopPropagation();
      updateJoy(e.clientX, e.clientY);
    });
    joyEl.addEventListener('pointerup', (e) => {
      if (e.pointerId !== joyPid) return;
      e.stopPropagation();
      joyEl.releasePointerCapture?.(e.pointerId);
      resetJoy();
    });
    joyEl.addEventListener('pointercancel', resetJoy);
  }

  if (btnWalk) {
    btnWalk.addEventListener('click', () => {
      if (!modelViewer) return;
      if (modelViewer.walkMode) {
        modelViewer.exitWalkMode('birdseye');
        showToast('已返回全局高精沙盘');
      } else {
        modelViewer.goToPreset('walk_home');
        showToast('已进入第一人称回家漫步：推摇杆或轻点地面自由走动');
      }
    });
  }

  if (btnAutoTour) {
    btnAutoTour.addEventListener('click', () => {
      if (!modelViewer) return;
      if (modelViewer.walkTourActive) {
        modelViewer.stopAutoWalkTour();
        showToast('已暂停自动巡游，可自由走动环顾');
      } else {
        modelViewer.startAutoWalkTour();
        showToast('开始全屋自动回家漫步巡游…');
      }
    });
  }

  if (btnMood) {
    btnMood.addEventListener('click', () => {
      if (!modelViewer) return;
      const mood = modelViewer.cycleLightingMood();
      btnMood.textContent = mood.label;
      showToast(`已切换 3D 光影：${mood.label}`);
    });
  }

  presetsEl.addEventListener('click', (e) => {
    const pill = e.target.closest('[data-preset-id]');
    if (!pill || !modelViewer) return;
    modelViewer.goToPreset(pill.dataset.presetId);
    pill.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
  });

  const toggleCutaway = () => {
    if (!modelViewer) return;
    modelViewer.setCutaway(!modelViewer.cutaway);
    sync3dButtons();
    showToast(modelViewer.cutaway ? '已切换为开顶鸟瞰沙盘（隐藏吊顶）' : '已切换为室内实景（开启无主灯吊顶与窗外湘江暮色）');
  };
  btnMode.addEventListener('click', toggleCutaway);
  btnCeiling.addEventListener('click', toggleCutaway);

  btnRotate.addEventListener('click', () => {
    if (!modelViewer) return;
    const next = !modelViewer.autoRotate;
    modelViewer.setAutoRotate(next);
    btnRotate.classList.toggle('active', next);
  });

  btnWide.addEventListener('click', () => {
    if (!appShell) return;
    const isWide = appShell.classList.toggle('wide-mode');
    btnWide.classList.toggle('active', isWide);
    setTimeout(() => {
      if (modelViewer) modelViewer.resize();
      if (panoViewer) panoViewer.resize();
    }, 60);
  });

  btnFull.addEventListener('click', () => {
    if (document.fullscreenElement) {
      document.exitFullscreen?.();
    } else {
      (stageEl.requestFullscreen || stageEl.webkitRequestFullscreen)?.call(stageEl);
    }
  });
}

// Boot
async function init() {
  await loadState();
  initModel3D();
  initPanorama();
  renderAll();
  const h = (location.hash || '').replace('#', '');
  if (['pano', 'budget', 'process', 'plan'].includes(h)) switchTab(h);
}

init();
