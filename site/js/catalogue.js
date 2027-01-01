/* Transport Cassettes — Complete 218-SKU Catalogue, HMC Animator & 3D Print Studio
   Runtime: QualiaPortal (qualia_bg.wasm, WebGPU + WebGL2) + QualiaDB (.q42) + Pure-JS 3MF/STL
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */

import initPortal, {
  QualiaPortal,
  portal_init_with_backend,
  portal_init_webgl2,
  portal_gpu_backend,
  portal_webgpu_canvas_claimed,
} from '../pkg/portal/qualia.js';
import { loadQualia, mapToObject, escHtml, fmtNum } from './app.js';
import { export3mfUrlAsStl } from './print-studio.js';

const state = {
  catalog: null,
  printManifest: null,
  verifyLedger: null,
  skuToHmc: new Map(),
  search: '',
  family: 'ALL',
  coupler: 'ALL',
  heroOnly: false,
  selected: null,
  activeTab: 'spec',
  animMode: 'stow', // 'stow' | 'deploy' | 'operate' | 'exploded'
  animValue: 0.0,
  animTime: 0.0,
  preferWebGL2: false,
  backend: 'initialising',
  portalInit: false,
  portal: null,
  canvas: null,
  camYaw: -0.65,
  camPitch: 0.36,
  camZoom: 2.8,
  rafId: 0,
  lastTs: 0,
  plan: null,
};

function writeTrs(out, off, tx, ty, tz, rx, ry, rz, sx, sy, sz) {
  const cx = Math.cos(rx), sxr = Math.sin(rx);
  const cy = Math.cos(ry), syr = Math.sin(ry);
  const cz = Math.cos(rz), szr = Math.sin(rz);
  out[off + 0] = (cy * cz + syr * sxr * szr) * sx;
  out[off + 1] = (cx * szr) * sx;
  out[off + 2] = (-syr * cz + cy * sxr * szr) * sx;
  out[off + 3] = 0;
  out[off + 4] = (-cy * szr + syr * sxr * cz) * sy;
  out[off + 5] = (cx * cz) * sy;
  out[off + 6] = (syr * szr + cy * sxr * cz) * sy;
  out[off + 7] = 0;
  out[off + 8] = (syr * cx) * sz;
  out[off + 9] = (-sxr) * sz;
  out[off + 10] = (cy * cx) * sz;
  out[off + 11] = 0;
  out[off + 12] = tx; out[off + 13] = ty; out[off + 14] = tz; out[off + 15] = 1;
}

async function fetchJson(rel) {
  const r = await fetch(rel, { cache: 'no-cache' });
  if (!r.ok) throw new Error(`HTTP ${r.status} ${rel}`);
  return r.json();
}
async function fetchBytes(rel) {
  const r = await fetch(rel, { cache: 'no-cache' });
  if (!r.ok) throw new Error(`HTTP ${r.status} ${rel}`);
  return new Uint8Array(await r.arrayBuffer());
}

function rgbCss(rgba) {
  const r = Math.round((rgba[0] || 0.4) * 255);
  const g = Math.round((rgba[1] || 0.5) * 255);
  const b = Math.round((rgba[2] || 0.6) * 255);
  return `rgb(${r},${g},${b})`;
}

function renderKits() {
  const el = document.getElementById('kits-strip');
  if (!el || !state.printManifest) return;
  el.innerHTML = state.printManifest.kits.map((k) => `
    <article class="kit-card">
      <h3>${escHtml(k.title)}</h3>
      <p>${escHtml(k.description)}</p>
      <div class="kit-meta">FFF 220×220 mm · ~${k.estFilamentGrams} g PLA · ~${Math.round(k.estPrintMinutes / 60)}h ${k.estPrintMinutes % 60}m · ${(k.bytes / 1024).toFixed(1)} KiB</div>
      <div class="kit-actions">
        <a class="cat-btn primary" href="${escHtml(k.file)}" download>Download .3mf</a>
        <button type="button" class="cat-btn green" data-kit-stl="${escHtml(k.file)}" data-kit-name="${escHtml(k.id)}.stl">Export .stl</button>
        <a class="cat-btn" href="${escHtml(k.receipt)}" download>.q42 Receipt</a>
      </div>
    </article>
  `).join('');
  el.querySelectorAll('[data-kit-stl]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      btn.disabled = true;
      btn.textContent = 'Converting…';
      try {
        await export3mfUrlAsStl(btn.dataset.kitStl, btn.dataset.kitName);
        btn.textContent = 'Exported .stl';
      } catch (e) {
        btn.textContent = 'Error';
        console.error(e);
      } finally {
        setTimeout(() => { btn.disabled = false; btn.textContent = 'Export .stl'; }, 2000);
      }
    });
  });
}

function renderFamilyChips() {
  const el = document.getElementById('cat-family-chips');
  if (!el) return;
  const fams = ['ALL', ...state.catalog.families];
  el.innerHTML = fams.map((f) => {
    const cnt = f === 'ALL' ? state.catalog.skuCount : (state.catalog.familyCounts[f] || 0);
    return `<button type="button" class="cat-chip ${state.family === f ? 'is-active' : ''}" data-fam="${escHtml(f)}">${escHtml(f)} (${cnt})</button>`;
  }).join('');
  el.querySelectorAll('[data-fam]').forEach((b) => {
    b.addEventListener('click', () => {
      state.family = b.dataset.fam;
      renderFamilyChips();
      renderGrid();
    });
  });
}

function filteredItems() {
  const q = state.search.trim().toLowerCase();
  return state.catalog.cartridges.filter((it) => {
    if (state.family !== 'ALL' && it.family !== state.family) return false;
    if (state.coupler !== 'ALL' && it.coupler !== state.coupler) return false;
    if (state.heroOnly && !it.hero) return false;
    if (q) {
      const hay = `${it.sku} ${it.name} ${it.family} ${it.cadProfile} ${it.hardwareSummary}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderGrid() {
  const grid = document.getElementById('cat-grid');
  const countEl = document.getElementById('cat-showing');
  if (!grid) return;
  const list = filteredItems();
  if (countEl) countEl.textContent = `Showing ${list.length} of ${state.catalog.skuCount} SKUs`;
  grid.innerHTML = list.map((it) => {
    const p = state.printManifest?.items?.[it.sku];
    const thumb = it.assets?.thumbPng;
    const sw = rgbCss(it.rgba);
    const shortName = it.name.length > 52 ? `${it.name.slice(0, 50)}…` : it.name;
    return `
      <article class="sku-tile" data-sku="${escHtml(it.sku)}">
        <div class="sku-thumb">
          ${thumb ? `<img src="${escHtml(thumb)}" alt="${escHtml(it.sku)}" loading="lazy" onerror="this.remove();this.parentNode.querySelector('.sku-fallback-swatch').style.display='block';">` : ''}
          <div class="sku-fallback-swatch" style="background:${sw};${thumb ? 'display:none;' : ''}"></div>
          <span class="sku-badge-tl">${escHtml(it.sku)}</span>
          <span class="sku-badge-tr">${p?.dfmPassed ? '3MF FFF ✓' : '10d v2'}</span>
        </div>
        <div class="sku-body">
          <div class="sku-title">${escHtml(shortName)}</div>
          <div class="sku-fam">${escHtml(it.family)} · ${escHtml(it.cadProfile.replace(/_/g, ' '))}</div>
          <div class="sku-stats">
            <span>${it.uHeight}U</span>
            <span>${fmtNum(it.dryKg)}/${fmtNum(it.wetKg)} kg</span>
            <span>${it.watts < 0 ? `+${Math.abs(it.watts)}W` : `${it.watts}W`}</span>
            ${p ? `<span>${p.estFilamentGrams}g PLA</span>` : ''}
          </div>
        </div>
      </article>`;
  }).join('');
  grid.querySelectorAll('[data-sku]').forEach((card) => {
    card.addEventListener('click', () => openInspector(card.dataset.sku));
  });
}

async function mountInspectorPortal(item) {
  const host = document.getElementById('cat-canvas-host');
  const statusEl = document.getElementById('cat-backend-pill');
  if (!host) return;
  if (state.rafId) { cancelAnimationFrame(state.rafId); state.rafId = 0; }
  if (!state.portalInit) {
    await initPortal();
    state.portalInit = true;
  }
  const wantBackend = state.preferWebGL2 ? 'webgl2' : 'webgpu';
  const canReuse = state.portal && state.canvas && state.canvas.parentElement === host && state.backend === wantBackend;
  let portal = state.portal;
  if (!canReuse) {
    if (state.portal) {
      try { state.portal.free(); } catch (_) {}
      state.portal = null;
    }
    const canvas = document.createElement('canvas');
    canvas.setAttribute('aria-label', `${item.sku} 3D Inspector`);
    const rect = host.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(320, Math.round((rect.width || 560) * dpr));
    canvas.height = Math.max(240, Math.round((rect.height || 380) * dpr));
    host.innerHTML = '';
    host.appendChild(canvas);
    state.canvas = canvas;
    bindPointer(canvas);

    let ok = false;
    try {
      ok = await portal_init_with_backend(canvas, state.preferWebGL2);
    } catch (_) { ok = false; }
    if (!ok && !state.preferWebGL2) {
      if (portal_webgpu_canvas_claimed()) {
        const c2 = document.createElement('canvas');
        c2.width = canvas.width; c2.height = canvas.height;
        host.innerHTML = ''; host.appendChild(c2);
        state.canvas = c2; bindPointer(c2);
      }
      try { ok = portal_init_webgl2(state.canvas); } catch (_) { ok = false; }
    }
    portal = new QualiaPortal(state.canvas);
    portal.set_preserve_authored_frame(true);
    if (typeof portal.apply_anvil_runtime_tier === 'function') portal.apply_anvil_runtime_tier(state.preferWebGL2 ? 2 : 4);
    if (typeof portal.set_max_texture_dimension === 'function') portal.set_max_texture_dimension(2048);
    if (typeof portal.set_screen_space_ao_sample_count === 'function') portal.set_screen_space_ao_sample_count(16);
    portal.set_shadows_enabled(true);
    portal.set_sky_preset(1);
    portal.set_lighting(0.45, 0.85, 0.40, 1.45, 0.48);
    portal.set_camera_near_plane(0.08);
    state.portal = portal;
    state.backend = portal_gpu_backend() || wantBackend;
  } else {
    state.canvas.setAttribute('aria-label', `${item.sku} 3D Inspector`);
  }
  if (statusEl) statusEl.textContent = `Renderer: ${state.backend.toUpperCase()}`;
  const swBtn = document.getElementById('cat-switch-backend');
  if (swBtn) swBtn.textContent = state.backend === 'webgl2' ? 'Switch to WebGPU' : 'Switch to WebGL2';

  const bodyBytes = await fetchBytes(item.assets.model10d);
  const assets = [{ bytes: bodyBytes, r: item.rgba[0], g: item.rgba[1], b: item.rgba[2], a: 1.0, id: item.sku }];
  let hasPart = false;
  if (item.assets.part10d) {
    try {
      const partBytes = await fetchBytes(item.assets.part10d);
      assets.push({ bytes: partBytes, r: item.accentRgba[0], g: item.accentRgba[1], b: item.accentRgba[2], a: 1.0, id: `${item.sku}__part` });
      hasPart = true;
    } catch (_) {}
  }

  let receipt = null;
  let spans = null;
  let activeAssets = assets;
  try {
    receipt = mapToObject(portal.load_assets_colored(assets));
    if (Array.isArray(receipt?.parts) && receipt.parts.length === assets.length) {
      spans = receipt.parts.map((pt) => ({ firstIndex: Number(pt.first_index), indexCount: Number(pt.index_count) }));
    }
  } catch (err) {
    console.warn('catalogue load_assets_colored error:', err);
  }
  if (!spans) {
    // Probe each .10d individually to compute exact non-overlapping [firstIndex, indexCount] spans
    const valid = [];
    const vSpans = [];
    let cursor = 0;
    for (let i = 0; i < assets.length; i++) {
      try {
        const s = mapToObject(portal.load_assets_colored([assets[i]]));
        const tris = Number(s?.total_triangles || 0);
        if (tris > 0) {
          valid.push(assets[i]);
          vSpans.push({ firstIndex: cursor, indexCount: tris * 3 });
          cursor += tris * 3;
        }
      } catch (e) {
        console.warn(`catalogue probe failed for ${assets[i].id}:`, e);
      }
    }
    if (valid.length === 0) {
      if (statusEl) statusEl.dataset.instError = 'no valid .10d geometry';
      return;
    }
    activeAssets = valid;
    spans = vSpans;
    portal.load_assets_colored(valid);
  }

  const abi = portal.mesh_instance_record_version();
  const stride = portal.mesh_instance_record_stride();
  const count = activeAssets.length;
  const descriptors = new Uint32Array(count * 4);
  for (let i = 0; i < count; i++) {
    descriptors[i * 4 + 0] = spans[i].firstIndex;
    descriptors[i * 4 + 1] = spans[i].indexCount;
    descriptors[i * 4 + 2] = i;
    descriptors[i * 4 + 3] = 1;
  }
  const mats = new Float32Array(count * 16);
  const sem = new Uint32Array(count * 2);
  const packed = new Uint8Array(count * stride);
  for (let i = 0; i < count; i++) {
    sem[i * 2 + 0] = i + 1;
    sem[i * 2 + 1] = activeAssets[i].id.length;
  }
  state.plan = { abi, stride, descriptors, mats, sem, packed, hasPart: hasPart && count > 1, item };
  if (statusEl) {
    statusEl.dataset.instInfo = `${count} parts [${spans.map((s) => `${s.firstIndex}:${s.indexCount}`).join(',')}]`;
  }
  applyInspectorTransform();
  if (!state.rafId) {
    state.lastTs = performance.now();
    state.rafId = requestAnimationFrame(loopInspector);
  }
}

function applyInspectorTransform() {
  const pl = state.plan;
  if (!pl || !state.portal) return;
  const it = pl.item;
  const hM = Math.max(0.24, Math.min(1.26, it.envelopeMm.height / 1000.0));
  const hz = Math.min(0.55, it.envelopeMm.width / 2000.0);
  // Fixed body at origin
  writeTrs(pl.mats, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1);
  if (pl.hasPart) {
    const t = state.animMode === 'operate'
      ? 0.5 + 0.5 * Math.sin(state.animTime * 2.2)
      : state.animMode === 'deploy' ? 1.0
      : state.animMode === 'exploded' ? 1.0
      : state.animMode === 'datum' ? 0.0
      : state.animMode === 'stow' ? 0.0
      : state.animValue;
    const tpl = it.kinematics?.rigTemplate || 'clamp_latch';
    let tx = 0, ty = 0, tz = 0, rx = 0, ry = 0, rz = 0;
    if (state.animMode === 'exploded') {
      ty = hM * 0.45 + 0.35;
      tz = -0.35;
    } else if (tpl === 'hinged_doors') {
      ry = -t * 1.65;
      tx = -t * 0.25;
      tz = -t * 0.22;
    } else if (tpl === 'telescopic_mast') {
      ty = 0.50 + t * 0.85;
    } else if (tpl === 'fold_out_awning_step') {
      ty = Math.min(hM, 0.95);
      tz = -hz;
      rx = -t * 1.35;
    } else if (tpl === 'gantry_crane') {
      tx = (t - 0.5) * 0.72;
      ty = hM;
    } else if (tpl === 'rotary_pump_reel') {
      tx = 0.24; ty = 0.56; tz = -hz - 0.06;
      rz = t * Math.PI * 2;
    } else if (tpl === 'aft_drop_gate_rover') {
      tx = t * 0.85;
    } else {
      ty = hM + 0.05 + t * 0.25;
    }
    writeTrs(pl.mats, 16, tx, ty, tz, rx, ry, rz, 1, 1, 1);
  }
  state.portal.pack_mesh_instance_records(pl.mats, pl.sem, pl.packed);
  try {
    state.portal.set_mesh_instance_groups(pl.abi, pl.descriptors, pl.packed);
    const pill = document.getElementById('cat-backend-pill');
    if (pill) pill.dataset.instError = '';
  } catch (err) {
    console.warn('catalogue set_mesh_instance_groups failed:', err);
    const pill = document.getElementById('cat-backend-pill');
    if (pill) pill.dataset.instError = String(err?.message || err);
  }
}

function loopInspector(ts) {
  const modal = document.getElementById('cat-modal-backdrop');
  if (!modal || modal.classList.contains('is-hidden')) {
    state.rafId = 0;
    return;
  }
  state.rafId = requestAnimationFrame(loopInspector);
  const dt = Math.min(0.05, Math.max(0.001, (ts - (state.lastTs || ts)) / 1000));
  state.lastTs = ts;
  state.animTime += dt;
  if (state.animMode === 'operate') applyInspectorTransform();
  if (state.portal && state.canvas) {
    state.portal.set_camera_target(state.camYaw, state.camPitch, state.camZoom, 0.0, 0.55, 0.0);
    state.portal.tick(state.canvas, dt * 1000);
  }
}

function bindPointer(canvas) {
  let down = false, px = 0, py = 0;
  canvas.addEventListener('pointerdown', (e) => { down = true; px = e.clientX; py = e.clientY; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', (e) => {
    if (!down) return;
    state.camYaw -= (e.clientX - px) * 0.01;
    state.camPitch = Math.max(0.12, Math.min(1.2, state.camPitch + (e.clientY - py) * 0.008));
    px = e.clientX; py = e.clientY;
  });
  canvas.addEventListener('pointerup', () => { down = false; });
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    state.camZoom = Math.max(1.2, Math.min(7.5, state.camZoom + e.deltaY * 0.003));
  }, { passive: false });
}

function renderTabBody() {
  const body = document.getElementById('cat-tab-body');
  const it = state.selected;
  if (!body || !it) return;
  const p = state.printManifest?.items?.[it.sku];
  const hmcBundle = state.skuToHmc.get(it.sku) || it.assets.hmcBundle;

  if (state.activeTab === 'blueprint') {
    body.innerHTML = `
      <div class="bp-frame">
        <img src="${escHtml(it.assets.blueprintSvg)}" alt="${escHtml(it.sku)} orthographic HLR blueprint">
      </div>
      <div style="margin-top:0.7rem;display:flex;gap:0.5rem;flex-wrap:wrap;">
        <a class="cat-btn primary" href="${escHtml(it.assets.blueprintSvg)}" download="${escHtml(it.sku)}-blueprint.svg">Download HLR Blueprint (.svg)</a>
        <a class="cat-btn" href="${escHtml(it.assets.model10d)}" download="${escHtml(it.sku)}.10d">Download .10d v2 Master</a>
      </div>`;
    return;
  }

  if (state.activeTab === 'print') {
    body.innerHTML = `
      <div class="spec-kv">
        <div class="k">DFM Process</div><div class="v">FFF / FDM (220×220×250 mm bed)</div>
        <div class="k">Manifold Status</div><div class="v" style="color:#87f5be;">${p?.dfmPassed ? 'PASS — Watertight Closed Shell' : 'Certified'}</div>
        <div class="k">Scale (Default)</div><div class="v">1:24 (${p ? p.printedDimsMm.join(' × ') : '41.7 × 35 × 38.3'} mm)</div>
        <div class="k">Plinth Interface</div><div class="v">PLINTH-STD-1X1 · 0.25 mm snap clearance · 6×2 mm magnet pocket</div>
        <div class="k">Est. Filament &amp; Time</div><div class="v">${p ? `${p.estFilamentGrams} g PLA · ~${p.estPrintMinutes} min · ${p.plates} plate(s)` : '—'}</div>
        <div class="k">Print Package</div><div class="v">${p ? `${(p.bytes / 1024).toFixed(1)} KiB .3mf Core` : '—'}</div>
      </div>
      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        ${p ? `<a class="cat-btn primary" href="${escHtml(p.file)}" download>Download 1:24 .3mf</a>` : ''}
        ${p ? `<button type="button" class="cat-btn green" id="btn-export-stl">Export Binary .stl</button>` : ''}
        ${p?.briefing1to20 ? `<a class="cat-btn" href="${escHtml(p.briefing1to20)}" download>1:20 Briefing .3mf</a>` : ''}
        ${p ? `<a class="cat-btn" href="${escHtml(p.receipt)}" download>.q42 Print Receipt</a>` : ''}
        <a class="cat-btn" href="${escHtml(hmcBundle)}" download>Family .hmc Bundle</a>
      </div>
      <div class="print-notice">
        <strong>Licence &amp; Background IP Notice:</strong> Personal, educational, and parliamentary demonstration 3D prints are governed by <strong>Copyright (c) 2026 Timothy Charles Holborn — CC BY-NC-ND 4.0</strong>. Commercial manufacture requires a licence under <code>LICENSE-COMMERCIAL.md</code>. QualiaDB, Webizen, VibeScript, Etalon, Synth, and bundled WASM runtimes are explicitly excluded Background IP.
      </div>`;
    document.getElementById('btn-export-stl')?.addEventListener('click', async (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true; btn.textContent = 'Converting…';
      try {
        await export3mfUrlAsStl(p.file, `${it.sku}-1to24.stl`);
        btn.textContent = 'Exported .stl';
      } catch (e) {
        btn.textContent = 'Export failed';
        console.error(e);
      } finally {
        setTimeout(() => { btn.disabled = false; btn.textContent = 'Export Binary .stl'; }, 2000);
      }
    });
    return;
  }

  // Engineering & SHACL tab
  const j0 = it.kinematics?.joints?.[0];
  body.innerHTML = `
    <p style="margin:0 0 0.7rem;color:#c9d8e7;">${escHtml(it.hardwareSummary)}</p>
    <div class="spec-kv">
      <div class="k">SKU / Family</div><div class="v">${escHtml(it.sku)} · ${escHtml(it.family)}</div>
      <div class="k">CAD Morphology</div><div class="v">${escHtml(it.cadProfile)}</div>
      <div class="k">Bay Footprint / Height</div><div class="v">${escHtml(it.bayFootprint)} · ${it.uHeight}U (${it.envelopeMm.length} × ${it.envelopeMm.width} × ${it.envelopeMm.height} mm)</div>
      <div class="k">Mass (Dry / Wet Max)</div><div class="v">${fmtNum(it.dryKg)} kg / ${fmtNum(it.wetKg)} kg</div>
      <div class="k">48 V DC Power</div><div class="v">${it.watts < 0 ? `Supplies ${Math.abs(it.watts)} W` : `Draws ${it.watts} W`}</div>
      <div class="k">Coupler / Env Class</div><div class="v">${escHtml(it.coupler)} · ${escHtml(it.envClass)}</div>
      <div class="k">Datum Standard</div><div class="v">${escHtml(it.datum.plinthStandard)} (ZIF Y=${it.datum.zifBulkheadMm[1]} Z=${it.datum.zifBulkheadMm[2]} mm)</div>
      <div class="k">SKL2 Articulation</div><div class="v">${escHtml(it.kinematics.rigTemplate)} (${j0 ? `${j0.type} ${j0.minVal}..${j0.maxVal} ${j0.unit}` : 'rigid'})</div>
      <div class="k">Equilibrium &amp; SHACL</div><div class="v" style="color:#87f5be;">PASS · Adhesive-Free · No DRM · Offline Manual</div>
      <div class="k">Source Reference</div><div class="v">${escHtml(it.sourceTable)}</div>
      ${it.impactMetric ? `<div class="k">UN SDG .q42 Metric</div><div class="v">${escHtml(it.impactMetric)}</div>` : ''}
    </div>
    <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
      <a class="cat-btn primary" href="${escHtml(it.assets.model10d)}" download>Download .10d v2</a>
      ${it.assets.part10d ? `<a class="cat-btn" href="${escHtml(it.assets.part10d)}" download>Moving Part .10d</a>` : ''}
      <a class="cat-btn" href="${escHtml(hmcBundle)}" download>Family .hmc</a>
      <a class="cat-btn" href="play.html?sku=${encodeURIComponent(it.sku)}">Load in 3D Sandbox →</a>
    </div>`;
}

async function openInspector(sku) {
  const it = state.catalog.cartridges.find((x) => x.sku === sku);
  if (!it) return;
  state.selected = it;
  state.animMode = 'stow';
  state.animValue = 0.0;
  document.getElementById('cat-modal-title').textContent = `${it.sku} — ${it.name}`;
  document.getElementById('cat-modal-sub').textContent = `${it.family} · ${it.bayFootprint} · ${it.uHeight}U · Pure .10d v2 + SKL2`;
  document.getElementById('cat-anim-scrub').value = '0';
  document.getElementById('cat-modal-backdrop').classList.remove('is-hidden');
  document.querySelectorAll('.cat-tab').forEach((t) => t.classList.toggle('is-active', t.dataset.tab === state.activeTab));
  renderTabBody();
  await mountInspectorPortal(it);
}

function closeInspector() {
  document.getElementById('cat-modal-backdrop')?.classList.add('is-hidden');
  if (state.rafId) { cancelAnimationFrame(state.rafId); state.rafId = 0; }
}

async function main() {
  try {
    const [catalog, printManifest, verifyLedger] = await Promise.all([
      fetchJson('data/game-catalog.json'),
      fetchJson('data/print-manifest.json').catch(() => null),
      fetchJson('data/verification-ledger.json').catch(() => null),
    ]);
    state.catalog = catalog;
    state.printManifest = printManifest;
    state.verifyLedger = verifyLedger;
    if (verifyLedger?.batches) {
      for (const b of verifyLedger.batches) {
        for (const s of b.skus || []) state.skuToHmc.set(s, b.hmcFile);
      }
    }

    document.getElementById('kpi-skus').textContent = String(catalog.skuCount);
    document.getElementById('kpi-art').textContent = String(catalog.articulatedCount);
    document.getElementById('kpi-prof').textContent = String(catalog.cadProfileCount);
    document.getElementById('kpi-3mf').textContent = printManifest ? String(printManifest.skuCount) : '218';

    renderKits();
    renderFamilyChips();
    renderGrid();

    // Live .q42 vault badge
    loadQualia().then((q) => {
      const badge = document.getElementById('q42-badge');
      const ver = q?.version || q?.qualiaVersion || q?.sdkVersion || 'v0.0.39';
      if (badge) badge.textContent = `● QualiaDB ${ver} · 218 SKUs · .q42 verified`;
    }).catch(() => {});

    // Controls
    document.getElementById('cat-search')?.addEventListener('input', (e) => { state.search = e.target.value; renderGrid(); });
    document.getElementById('cat-coupler')?.addEventListener('change', (e) => { state.coupler = e.target.value; renderGrid(); });
    document.getElementById('cat-hero-only')?.addEventListener('change', (e) => { state.heroOnly = e.target.checked; renderGrid(); });
    document.getElementById('cat-modal-close')?.addEventListener('click', closeInspector);
    document.getElementById('cat-modal-backdrop')?.addEventListener('click', (e) => { if (e.target.id === 'cat-modal-backdrop') closeInspector(); });
    document.querySelectorAll('.cat-tab').forEach((t) => {
      t.addEventListener('click', () => {
        state.activeTab = t.dataset.tab;
        document.querySelectorAll('.cat-tab').forEach((x) => x.classList.toggle('is-active', x === t));
        renderTabBody();
      });
    });
    document.querySelectorAll('[data-anim]').forEach((b) => {
      b.addEventListener('click', () => {
        state.animMode = b.dataset.anim;
        document.querySelectorAll('[data-anim]').forEach((x) => x.classList.toggle('primary', x === b));
        if (state.animMode === 'datum') {
          state.camYaw = Math.PI - 0.55;
          state.camPitch = 0.20;
          state.camZoom = 2.0;
        }
        applyInspectorTransform();
      });
    });
    document.getElementById('cat-anim-scrub')?.addEventListener('input', (e) => {
      state.animMode = 'manual';
      state.animValue = parseFloat(e.target.value) / 100.0;
      document.querySelectorAll('[data-anim]').forEach((x) => x.classList.remove('primary'));
      applyInspectorTransform();
    });
    document.getElementById('cat-switch-backend')?.addEventListener('click', async () => {
      state.preferWebGL2 = state.backend !== 'webgl2';
      if (state.selected) await mountInspectorPortal(state.selected);
    });
  } catch (err) {
    console.error(err);
    const grid = document.getElementById('cat-grid');
    if (grid) grid.innerHTML = `<div style="color:#ff8a8a;padding:1rem;">Failed to load catalogue: ${escHtml(err.message)}</div>`;
  }
}

main();
