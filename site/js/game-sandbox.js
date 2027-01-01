/* Transport Cassettes — Pure-QualiaDB WASM 3D Sandbox (WebGPU + WebGL2)
   Runtime: QualiaPortal (qualia_bg.wasm) + QualiaDB SHACL (.q42) + 34 pure .10d v2 prototypes (0 GLB)
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */

import initPortal, {
  QualiaPortal,
  portal_init_with_backend,
  portal_init_webgl2,
  portal_gpu_backend,
  portal_webgpu_canvas_claimed,
  probe_portal_graphics,
} from '../pkg/portal/qualia.js';
import { loadQualia, mapToObject, escHtml, fmtNum } from './app.js';
import { exportLoadoutAs3mf } from './print-studio.js';

const STOWED_SCALE = 0.008; // cleanly non-singular (det = 5.12e-7) & <= 0.0105 stowed-sentinel threshold
const STOWED_Y = -250.0;
const MAX_BAY_SLOTS = 16;
const MAX_SHELF_SLOTS = 12;
const POD_ARCHETYPES = [
  'pod-reefer',
  'pod-tank',
  'pod-fire-pump',
  'pod-workshop',
  'pod-clinical',
  'pod-battery',
  'pod-comms-mast',
  'pod-cds-recycling',
  'pod-vacuum-septic',
  'pod-volatile-vault',
  'pod-intermodal-frame',
  'pod-amr-ugv',
];

const GATE4_SHAPES = [
  { targetClass: ':Cartridge', path: ':skuDesignator', severity: 'Violation', constraints: [{ kind: 'minCount', num: 1 }] },
  { targetClass: ':Cartridge', path: ':dryMassKg', severity: 'Violation', constraints: [{ kind: 'minInclusive', num: 10 }, { kind: 'maxInclusive', num: 1500 }] },
  { targetClass: ':Cartridge', path: ':wetMaxMassKg', severity: 'Violation', constraints: [{ kind: 'minInclusive', num: 10 }, { kind: 'maxInclusive', num: 2500 }] },
  { targetClass: ':Cartridge', path: ':heightRackUnits', severity: 'Violation', constraints: [{ kind: 'minInclusive', num: 2 }, { kind: 'maxInclusive', num: 36 }] },
  { targetClass: ':Cartridge', path: ':usesAdhesiveFreeSealChannel', severity: 'Violation', constraints: [{ kind: 'hasValue', text: 'true' }] },
  { targetClass: ':Cartridge', path: ':enforcesProprietaryPartsPairingDrm', severity: 'Violation', constraints: [{ kind: 'hasValue', text: 'false' }] },
  { targetClass: ':Cartridge', path: ':hostsOfflineServiceManualManifest', severity: 'Violation', constraints: [{ kind: 'hasValue', text: 'true' }] },
];

const CAB_IDS = ['truck-cab-n45', 'truck-cab-n80', 'truck-cab-f140', 'truck-cab-f240', 'truck-cab-fy320', 'truck-cab-ev800'];
const RACK_IDS = ['rack-n45-2x2', 'rack-n80-3x2', 'rack-f140-4x2', 'rack-f240-6x2', 'rack-fy320-8x2'];
const CROWN_IDS = ['crown-solar', 'crown-crane', 'crown-spray', 'gate-straddle'];
const LANDMARK_IDS = ['lm-warehouse', 'lm-port', 'lm-campground', 'lm-fireshed'];
const ENV_PROP_IDS = ['env-asr-rack', 'env-depot-gantry', 'env-port-quay', 'env-camp-pad', 'env-fire-pad', 'env-zone-beacon'];
const HOST_MODEL_IDS = [
  'host-trawler', 'host-barge', 'host-tractor-sled', 'host-abattoir-bay',
  'host-iso-liner', 'host-air-uld', 'host-helicopter', 'host-rail-flatwagon',
  'host-dolly', 'host-ugv-tracked',
];
const BIOME_MODEL_IDS = ['env-biome-alpine', 'env-biome-outback', 'env-biome-archipelago'];

const ENVIRONMENTS = {
  warehouse: {
    id: 'warehouse',
    label: 'Smart Warehouse',
    sky: 1,
    sun: [0.52, 0.78, 0.34, 1.55, 0.36],
    water: null,
    spawn: { x: -4.0, z: 0.0, yaw: 0.0 },
    landmark: 'lm-warehouse',
    landmarkPos: [0.0, 0.0, -21.2],
    landmarkYaw: 0.0,
    landmarkScale: 1.0,
    bounds: 19.0,
    showAsr: true,
    showQuay: false,
    showCamp: false,
    showFire: false,
  },
  port: {
    id: 'port',
    label: 'Port & Wharf',
    sky: 1,
    sun: [0.55, 0.72, 0.42, 1.45, 0.40],
    water: { y: -0.65, x0: -28, x1: 28, z0: -32, z1: -14.0, r: 0.08, g: 0.30, b: 0.44, a: 0.88 },
    spawn: { x: -6.0, z: -2.0, yaw: 0.0 },
    landmark: 'lm-port',
    landmarkPos: [-8.0, 0.0, -9.2],
    landmarkYaw: 0.0,
    landmarkScale: 0.95,
    bounds: 18.0,
    showAsr: false,
    showQuay: true,
    showCamp: false,
    showFire: false,
  },
  campground: {
    id: 'campground',
    label: 'National Park Campground',
    sky: 2,
    sun: [0.68, 0.46, 0.56, 1.42, 0.44],
    water: { y: -0.45, x0: -28, x1: 28, z0: -30, z1: -15.5, r: 0.12, g: 0.36, b: 0.38, a: 0.86 },
    spawn: { x: -6.0, z: 1.5, yaw: 0.0 },
    landmark: 'lm-campground',
    landmarkPos: [-7.0, 0.0, -11.5],
    landmarkYaw: 0.0,
    landmarkScale: 0.9,
    bounds: 18.0,
    showAsr: false,
    showQuay: false,
    showCamp: true,
    showFire: false,
  },
  fireground: {
    id: 'fireground',
    label: 'Rural Fire Shed & Outback',
    sky: 2,
    sun: [0.72, 0.42, -0.52, 1.50, 0.38],
    water: null,
    spawn: { x: -5.5, z: -1.5, yaw: 0.0 },
    landmark: 'lm-fireshed',
    landmarkPos: [-1.0, 0.0, -13.5],
    landmarkYaw: 0.0,
    landmarkScale: 0.95,
    bounds: 19.0,
    showAsr: false,
    showQuay: false,
    showCamp: false,
    showFire: true,
  },
};

const state = {
  catalog: null,
  manifest: null,
  skuMap: new Map(),
  rack: null,
  crown: new Set(['ROF-SOL-01', 'CRN-GNT-01']),
  bays: {}, // bayId -> { sku, dropOffset }
  selectedSku: 'CLD-HRT-01',
  filterFamily: 'ALL',
  filterHeroOnly: true,
  searchQuery: '',
  envId: 'warehouse',
  activeJobId: 'job-warehouse-rerole',
  completedJobs: new Set(),
  revenueAud: 0,
  cameraMode: 'orbit', // 'orbit' | 'chase' | 'crane'
  camYaw: -0.58,
  camPitch: 0.36,
  camZoom: 15.0,
  truck: { x: -4.0, z: 0.0, yaw: 0.0, speed: 0.0, roll: 0.0, pitch: 0.0 },
  keys: new Set(),
  preferWebGL2: false,
  backendName: 'initialising',
  portal: null,
  portalInitialized: false,
  canvasEl: null,
  instancePlan: null, // { abi, stride, total, slots: Map<id, {firstInstance, count}>, descriptors, buffers }
  instReady: false,
  instError: '',
  lastPushTs: 0,
  shaclResult: { conforms: true, count: 0, note: 'Initialising…' },
  qualia: null,
  rafId: 0,
  lastTs: 0,
  animTime: 0,
  lastShaclSig: '',
  executingMission: false,
  missionProgress: 0,
  autoDriving: false,
  roverDeployPos: null,
  droppedPlinths: [],
  bespokeCache: new Map(), // sku -> { bodyBytes, partBytes }
  baseAssetEntries: [],
  loadedBespokeSkus: new Set(),
  rebuildingProtos: false,
  toast: 'Load any of 218 bespoke .10d v2 cassettes onto your rack, verify Gate 1–4 SHACL compliance, and drive to the glowing target beacon.',
};

// ---------------- Math helpers (column-major 4x4 TRS) ----------------
function writeTrsColMajor(out, offset, tx, ty, tz, rx, ry, rz, sx, sy, sz) {
  const cx = Math.cos(rx), sxr = Math.sin(rx);
  const cy = Math.cos(ry), syr = Math.sin(ry);
  const cz = Math.cos(rz), szr = Math.sin(rz);
  // R = Ry * Rx * Rz (Y-up yaw, local pitch/roll)
  const m00 = (cy * cz + syr * sxr * szr) * sx;
  const m10 = (cx * szr) * sx;
  const m20 = (-syr * cz + cy * sxr * szr) * sx;

  const m01 = (-cy * szr + syr * sxr * cz) * sy;
  const m11 = (cx * cz) * sy;
  const m21 = (syr * szr + cy * sxr * cz) * sy;

  const m02 = (syr * cx) * sz;
  const m12 = (-sxr) * sz;
  const m22 = (cy * cx) * sz;

  out[offset + 0] = m00; out[offset + 1] = m10; out[offset + 2] = m20; out[offset + 3] = 0;
  out[offset + 4] = m01; out[offset + 5] = m11; out[offset + 6] = m21; out[offset + 7] = 0;
  out[offset + 8] = m02; out[offset + 9] = m12; out[offset + 10] = m22; out[offset + 11] = 0;
  out[offset + 12] = tx; out[offset + 13] = ty; out[offset + 14] = tz; out[offset + 15] = 1;
}

function localToWorld(tx, tz, yaw, lx, lz) {
  const c = Math.cos(yaw), s = Math.sin(yaw);
  return { x: tx + lx * c + lz * s, z: tz - lx * s + lz * c };
}

function baySlotsForRack(rack) {
  const slots = [];
  const halfCols = (rack.cols - 1) * 0.5;
  for (let c = 0; c < rack.cols; c++) {
    const lx = (c - halfCols) * rack.bayLengthM;
    slots.push({ id: `B${c + 1}-L`, side: 'L', col: c, lx, lz: -0.58 });
    slots.push({ id: `B${c + 1}-R`, side: 'R', col: c, lx, lz: 0.58 });
  }
  return slots;
}

function setToast(msg) {
  state.toast = msg;
  const el = document.getElementById('hud-toast');
  if (el) el.textContent = msg;
}

// ---------------- Data & WASM boot ----------------
async function fetchJson(rel) {
  const resp = await fetch(new URL(rel, import.meta.url).href, { cache: 'no-cache' });
  if (!resp.ok) throw new Error(`HTTP ${resp.status} fetching ${rel}`);
  return resp.json();
}

async function fetchBytes(rel) {
  const resp = await fetch(new URL(rel, import.meta.url).href, { cache: 'no-cache' });
  if (!resp.ok) throw new Error(`HTTP ${resp.status} fetching ${rel}`);
  return new Uint8Array(await resp.arrayBuffer());
}

function replaceCanvasElement() {
  const host = document.getElementById('game-canvas-host');
  const old = host.querySelector('canvas');
  const fresh = document.createElement('canvas');
  fresh.id = 'qualia-game-canvas';
  fresh.setAttribute('aria-label', 'QualiaPortal 3D Transport Cassettes Sandbox');
  const rect = host.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  fresh.width = Math.max(320, Math.round((rect.width || 640) * dpr));
  fresh.height = Math.max(240, Math.round((rect.height || 420) * dpr));
  if (old) old.remove();
  host.appendChild(fresh);
  state.canvasEl = fresh;
  bindCanvasPointerEvents(fresh);
  return fresh;
}

async function bootPortal(preferWebGL2) {
  const loadEl = document.getElementById('game-loading');
  const loadMsg = document.getElementById('game-loading-msg');
  if (loadEl) loadEl.classList.remove('is-hidden');
  if (loadMsg) loadMsg.textContent = preferWebGL2
    ? 'Initialising QualiaPortal WebGL2 backend…'
    : 'Initialising QualiaPortal WebGPU backend (WebGL2 fallback ready)…';

  state.preferWebGL2 = preferWebGL2;
  state.instReady = false;
  if (state.portal) {
    try { state.portal.free(); } catch (_) {}
    state.portal = null;
  }

  if (!state.portalInitialized) {
    await initPortal();
    state.portalInitialized = true;
  }

  let canvas = replaceCanvasElement();
  let ok = false;
  try {
    const probe = await probe_portal_graphics();
    console.info('QualiaPortal graphics probe:', probe);
  } catch (_) {}

  try {
    ok = await portal_init_with_backend(canvas, preferWebGL2);
  } catch (err) {
    console.warn('portal_init_with_backend error:', err);
    ok = false;
  }

  if (!ok && !preferWebGL2) {
    if (portal_webgpu_canvas_claimed()) {
      canvas = replaceCanvasElement();
    }
    try {
      ok = portal_init_webgl2(canvas);
    } catch (err) {
      console.warn('portal_init_webgl2 fallback error:', err);
      ok = false;
    }
  }

  const portal = new QualiaPortal(canvas);
  portal.set_preserve_authored_frame(true);
  if (typeof portal.apply_anvil_runtime_tier === 'function') portal.apply_anvil_runtime_tier(preferWebGL2 ? 2 : 4);
  if (typeof portal.set_max_texture_dimension === 'function') portal.set_max_texture_dimension(2048);
  if (typeof portal.set_screen_space_ao_enabled === 'function') portal.set_screen_space_ao_enabled(true);
  if (typeof portal.set_screen_space_ao === 'function') portal.set_screen_space_ao(0.35, 0.85, 0.02);
  if (typeof portal.set_screen_space_ao_sample_count === 'function') portal.set_screen_space_ao_sample_count(16);
  if (typeof portal.set_reverse_z_infinite === 'function') portal.set_reverse_z_infinite(true);
  portal.set_shadows_enabled(true);
  portal.set_camera_near_plane(0.25);
  state.portal = portal;

  const liveBackend = portal_gpu_backend() || (ok ? (preferWebGL2 ? 'webgl2' : 'webgpu') : 'canvas2d');
  state.backendName = liveBackend;
  updateBackendBadges();

  if (loadMsg) loadMsg.textContent = `Loading ${state.manifest.prototypeCount} pure .10d v2 prototypes (0 GLB)…`;
  await uploadAllPrototypes(portal);
  applyEnvironment(state.envId);
  pushAllInstances(true);

  if (loadEl) loadEl.classList.add('is-hidden');
  updateBackendBadges();
  if (state.instReady) {
    setToast(`Ready on ${liveBackend.toUpperCase()} · ${state.manifest.prototypeCount} pure .10d v2 prototypes (${state.manifest.totalTriangles.toLocaleString('en-AU')} tris). Use WASD/arrows to drive, drag to orbit.`);
  } else {
    setToast(`Instancing notice (${liveBackend.toUpperCase()}): ${state.instError || 'partition mismatch'}`);
  }
}

async function uploadAllPrototypes(portal) {
  const protos = state.manifest.prototypes;
  const baseLoaded = await Promise.all(protos.map(async (p) => ({
    proto: p,
    bytes: await fetchBytes(`../${p.path}?v=${(p.sha256 || '').slice(0, 10)}`),
  })));
  state.baseAssetEntries = baseLoaded.map(({ proto, bytes }) => ({
    id: proto.id,
    kind: proto.kind,
    bytes,
    rgba: proto.rgba,
  }));
  // Preload bespoke .10d v2 meshes for currently loaded bays
  const baySkus = Array.from(new Set(Object.values(state.bays).map((b) => b.sku)));
  await ensureBespokeBytes(baySkus);
  await rebuildPortalPrototypes(portal);
}

async function ensureBespokeBytes(skus) {
  let added = false;
  await Promise.all(skus.map(async (sku) => {
    if (state.bespokeCache.has(sku)) return;
    const rec = state.skuMap.get(sku);
    if (!rec) return;
    try {
      const bodyBytes = await fetchBytes(`../assets/catalogue/10d/${sku}.10d`);
      let partBytes = null;
      if (rec.assets?.part10d) {
        try { partBytes = await fetchBytes(`../assets/catalogue/10d/${sku}__part.10d`); } catch (_) {}
      }
      state.bespokeCache.set(sku, { bodyBytes, partBytes });
      added = true;
    } catch (err) {
      console.warn(`Bespoke .10d fallback for ${sku}:`, err);
    }
  }));
  return added;
}

async function ensureBespokeOnGpu(skus) {
  if (!state.portal || !state.baseAssetEntries.length) return;
  const need = skus.filter((s) => !state.loadedBespokeSkus.has(s));
  if (!need.length) return;
  await ensureBespokeBytes(need);
  if (state.rebuildingProtos) return;
  state.rebuildingProtos = true;
  try {
    await rebuildPortalPrototypes(state.portal);
  } finally {
    state.rebuildingProtos = false;
  }
}

async function rebuildPortalPrototypes(portal) {
  const combined = [...state.baseAssetEntries];
  const bespokeNow = new Set();
  for (const [sku, entry] of state.bespokeCache.entries()) {
    const rec = state.skuMap.get(sku);
    if (!rec) continue;
    combined.push({ id: `sku:${sku}`, kind: 'bespoke', bytes: entry.bodyBytes, rgba: rec.rgba || [0.5, 0.6, 0.7, 1.0] });
    if (entry.partBytes) {
      combined.push({ id: `skup:${sku}`, kind: 'bespoke_part', bytes: entry.partBytes, rgba: rec.accentRgba || rec.rgba || [0.9, 0.6, 0.2, 1.0] });
    }
    bespokeNow.add(sku);
  }

  const assetArray = combined.map((e) => ({
    bytes: e.bytes,
    r: e.rgba[0],
    g: e.rgba[1],
    b: e.rgba[2],
    a: e.rgba[3] ?? 1.0,
    id: e.id,
  }));

  let receipt = null;
  try {
    receipt = mapToObject(portal.load_assets_colored(assetArray));
  } catch (err) {
    console.warn('load_assets_colored rebuild error:', err);
    // Fallback to base entries only if a bespoke asset rejected
    state.bespokeCache.clear();
    state.loadedBespokeSkus.clear();
    const fallbackArr = state.baseAssetEntries.map((e) => ({ bytes: e.bytes, r: e.rgba[0], g: e.rgba[1], b: e.rgba[2], a: e.rgba[3] ?? 1.0, id: e.id }));
    receipt = mapToObject(portal.load_assets_colored(fallbackArr));
    combined.length = 0;
    combined.push(...state.baseAssetEntries);
    bespokeNow.clear();
  }

  let spans = null;
  if (Array.isArray(receipt?.parts) && receipt.parts.length === combined.length) {
    spans = receipt.parts.map((pt) => ({ firstIndex: Number(pt.first_index), indexCount: Number(pt.index_count) }));
  } else {
    // Individual probe fallback
    const valid = [];
    const vAssets = [];
    const vSpans = [];
    let cursor = 0;
    for (let i = 0; i < assetArray.length; i++) {
      try {
        const s = mapToObject(portal.load_assets_colored([assetArray[i]]));
        const tris = Number(s?.total_triangles || 0);
        if (tris > 0) {
          valid.push(combined[i]);
          vAssets.push(assetArray[i]);
          vSpans.push({ firstIndex: cursor, indexCount: tris * 3 });
          cursor += tris * 3;
        }
      } catch (_) {}
    }
    portal.load_assets_colored(vAssets);
    combined.length = 0;
    combined.push(...valid);
    spans = vSpans;
  }

  const slots = new Map();
  const descriptors = [];
  let firstInstance = 0;
  for (let i = 0; i < combined.length; i++) {
    const p = combined[i];
    const sp = spans[i];
    let count = 1;
    if (p.kind === 'pod') count = MAX_BAY_SLOTS + MAX_SHELF_SLOTS;
    else if (p.kind === 'bespoke' || p.kind === 'bespoke_part') count = 6;
    else if (p.id === 'env-asr-rack') count = 4;
    else if (p.id === 'env-zone-beacon') count = 4;
    slots.set(p.id, { firstInstance, count, firstIndex: sp.firstIndex, indexCount: sp.indexCount });
    descriptors.push(sp.firstIndex, sp.indexCount, firstInstance, count);
    firstInstance += count;
  }

  const stride = portal.mesh_instance_record_stride();
  const abi = portal.mesh_instance_record_version();
  const mats = new Float32Array(firstInstance * 16);
  const semIds = new Uint32Array(firstInstance * 2);
  const packed = new Uint8Array(firstInstance * stride);
  for (const [id, slot] of slots.entries()) {
    for (let i = 0; i < slot.count; i++) {
      const idx = slot.firstInstance + i;
      writeTrsColMajor(mats, idx * 16, 0, STOWED_Y, 0, 0, 0, 0, STOWED_SCALE, STOWED_SCALE, STOWED_SCALE);
      semIds[idx * 2] = idx + 1;
      semIds[idx * 2 + 1] = id.length;
    }
  }
  state.instancePlan = { abi, stride, total: firstInstance, slots, descriptors: new Uint32Array(descriptors), mats, semIds, packed };
  state.loadedBespokeSkus = bespokeNow;
  portal.pack_mesh_instance_records(mats, semIds, packed);
  try {
    portal.set_mesh_instance_groups(abi, state.instancePlan.descriptors, packed);
    state.instReady = true;
    state.instError = '';
  } catch (err) {
    state.instReady = false;
    state.instError = String(err?.message || err);
  }
  updateBackendBadges();
  pushAllInstances(true);
}

function setSlotTransform(id, localIdx, tx, ty, tz, rx, ry, rz, sx, sy, sz) {
  const plan = state.instancePlan;
  if (!plan) return;
  const slot = plan.slots.get(id);
  if (!slot || localIdx >= slot.count) return;
  const globalIdx = slot.firstInstance + localIdx;
  writeTrsColMajor(plan.mats, globalIdx * 16, tx, ty, tz, rx, ry, rz, sx, sy, sz);
}

function stowSlot(id, localIdx) {
  setSlotTransform(id, localIdx, 0, STOWED_Y, 0, 0, 0, 0, STOWED_SCALE, STOWED_SCALE, STOWED_SCALE);
}

function stowAll(id) {
  const slot = state.instancePlan?.slots.get(id);
  if (!slot) return;
  for (let i = 0; i < slot.count; i++) stowSlot(id, i);
}

function pushAllInstances(fullReplace = false) {
  const portal = state.portal;
  const plan = state.instancePlan;
  if (!portal || !plan || !state.instReady) return;

  // 1. Stow dynamic sets first
  for (const id of [...CAB_IDS, ...RACK_IDS, ...CROWN_IDS, ...LANDMARK_IDS, ...ENV_PROP_IDS, ...HOST_MODEL_IDS, ...BIOME_MODEL_IDS, ...POD_ARCHETYPES]) {
    stowAll(id);
  }
  for (const sku of state.loadedBespokeSkus) {
    stowAll(`sku:${sku}`);
    stowAll(`skup:${sku}`);
  }

  const t = state.truck;
  const r = state.rack;
  const env = ENVIRONMENTS[state.envId];

  // 2. Ground apron pad
  setSlotTransform('env-ground-pad', 0, 0, 0, 0, 0, 0, 0, 1, 1, 1);

  // 3. Active Poiesis landmark
  setSlotTransform(env.landmark, 0, env.landmarkPos[0], env.landmarkPos[1], env.landmarkPos[2], 0, env.landmarkYaw, 0, env.landmarkScale, env.landmarkScale, env.landmarkScale);

  // 4. Environment setpieces
  if (env.showAsr) {
    setSlotTransform('env-asr-rack', 0, -10.5, 0, -8.5, 0, 0, 0, 1, 1, 1);
    setSlotTransform('env-asr-rack', 1, -4.5, 0, -8.5, 0, 0, 0, 1, 1, 1);
    setSlotTransform('env-asr-rack', 2, 1.5, 0, -8.5, 0, 0, 0, 1, 1, 1);
    setSlotTransform('env-asr-rack', 3, 7.5, 0, -8.5, 0, 0, 0, 1, 1, 1);
    setSlotTransform('env-depot-gantry', 0, 10.5, 0, -2.5, 0, 0, 0, 1, 1, 1);
    // Stock warehouse shelves with showcase cassettes across all 12 archetypes
    const shelfPods = [
      ['pod-reefer', -11.7, 0.52, -8.5], ['pod-tank', -9.3, 0.52, -8.5],
      ['pod-fire-pump', -5.7, 0.52, -8.5], ['pod-workshop', -3.3, 0.52, -8.5],
      ['pod-clinical', 0.3, 0.52, -8.5], ['pod-battery', 2.7, 0.52, -8.5],
      ['pod-comms-mast', 6.3, 2.12, -8.5], ['pod-cds-recycling', 8.7, 0.52, -8.5],
      ['pod-vacuum-septic', -11.7, 2.12, -8.5], ['pod-volatile-vault', -5.7, 2.12, -8.5],
      ['pod-intermodal-frame', 0.3, 2.12, -8.5], ['pod-amr-ugv', 6.3, 0.52, -8.5],
    ];
    const used = new Map();
    for (const [aid, sx, sy, sz] of shelfPods) {
      const n = used.get(aid) || 0;
      setSlotTransform(aid, MAX_BAY_SLOTS + n, sx, sy, sz, 0, 0, 0, 1, 1, 1);
      used.set(aid, n + 1);
    }
    // Animated patrolling MOB-AMR-UND warehouse turtle bot
    const amrIdx = used.get('pod-amr-ugv') || 0;
    const amrX = Math.sin(state.animTime * 0.55) * 6.0;
    const amrZ = 6.2 + Math.cos(state.animTime * 0.55) * 1.4;
    const amrYaw = Math.cos(state.animTime * 0.55) >= 0 ? 0 : Math.PI;
    setSlotTransform('pod-amr-ugv', MAX_BAY_SLOTS + amrIdx, amrX, 0.0, amrZ, 0, amrYaw, 0, 1, 1, 1);
  }
  if (env.showQuay) {
    setSlotTransform('env-port-quay', 0, 2.0, 0.0, 0.0, 0, 0, 0, 1, 1, 1);
  }
  if (env.showCamp) {
    setSlotTransform('env-camp-pad', 0, 11.5, 0.0, -6.5, 0, 0, 0, 1, 1, 1);
  }
  if (env.showFire) {
    setSlotTransform('env-fire-pad', 0, 10.0, 0.0, -2.5, 0, 0, 0, 1, 1, 1);
  }

  // 4b. Active SPINE & SLICE intermodal host + biome .10d v2 models
  const ssScene = window.__SPINE_SLICE_SCENE__ || {};
  if (ssScene.hostModelId && HOST_MODEL_IDS.includes(ssScene.hostModelId)) {
    const hm = ssScene.hostModelId;
    if (hm === 'host-helicopter') {
      const hoverY = 4.6 + Math.sin(state.animTime * 1.4) * 0.22;
      setSlotTransform(hm, 0, t.x, hoverY, t.z, 0, t.yaw + 0.12, 0, 1, 1, 1);
    } else if (hm === 'host-dolly' || hm === 'host-ugv-tracked') {
      const near = localToWorld(t.x, t.z, t.yaw, (r.rackLengthM * 0.5) + 1.8, 1.8);
      setSlotTransform(hm, 0, near.x, 0.0, near.z, 0, t.yaw, 0, 1, 1, 1);
    } else {
      setSlotTransform(hm, 0, 7.2, 0.0, -4.5, 0, 0, 0, 1, 1, 1);
    }
  }
  if (ssScene.biomeModelId && BIOME_MODEL_IDS.includes(ssScene.biomeModelId) && state.envId !== 'warehouse') {
    setSlotTransform(ssScene.biomeModelId, 0, 0.0, -0.05, -38.0, 0, 0, 0, 1.8, 1.8, 1.8);
  }

  // 5. Active job target zone beacons (4 corners around zone)
  const job = currentJob();
  if (job && job.env === state.envId) {
    const z = job.zone;
    const bob = 0.08 * Math.sin(state.animTime * 3.0);
    const corners = [
      [z.x - z.radius * 0.65, z.z - z.radius * 0.65],
      [z.x + z.radius * 0.65, z.z - z.radius * 0.65],
      [z.x - z.radius * 0.65, z.z + z.radius * 0.65],
      [z.x + z.radius * 0.65, z.z + z.radius * 0.65],
    ];
    corners.forEach(([bx, bz], i) => {
      setSlotTransform('env-zone-beacon', i, bx, bob, bz, 0, state.animTime * 0.6, 0, 1, 1, 1);
    });
  }

  // 6. Active truck cab + rack + Layer-4 attachments
  const cabLocalX = r.cabOffsetX;
  const cabW = localToWorld(t.x, t.z, t.yaw, cabLocalX, 0);
  setSlotTransform(r.cabArchetype, 0, cabW.x, 0.0, cabW.z, t.roll, t.yaw, t.pitch, 1, 1, 1);
  setSlotTransform(r.rackArchetype, 0, t.x, r.deckY, t.z, t.roll, t.yaw, t.pitch, 1, 1, 1);

  const scaleLen = r.rackLengthM / 3.30;
  if (state.crown.has('ROF-SOL-01')) {
    setSlotTransform('crown-solar', 0, t.x, r.deckY, t.z, t.roll, t.yaw, t.pitch, scaleLen, 1, r.rackWidthM / 2.16);
  }
  if (state.crown.has('CRN-GNT-01')) {
    const crnX = state.executingMission ? Math.sin(state.missionProgress * Math.PI * 2) * 0.8 : 0.0;
    const cw = localToWorld(t.x, t.z, t.yaw, crnX, 0);
    setSlotTransform('crown-crane', 0, cw.x, r.deckY, cw.z, t.roll, t.yaw, t.pitch, scaleLen, 1, r.rackWidthM / 2.16);
  }
  if (state.crown.has('ROF-SPR-01')) {
    setSlotTransform('crown-spray', 0, t.x, r.deckY, t.z, t.roll, t.yaw, t.pitch, scaleLen, 1, r.rackWidthM / 2.16);
  }
  if (state.crown.has('CYC-GAT-AFT')) {
    const gw = localToWorld(t.x, t.z, t.yaw, (r.rackLengthM - 3.30) * 0.5, 0);
    setSlotTransform('gate-straddle', 0, gw.x, r.deckY, gw.z, t.roll, t.yaw, t.pitch, 1, 1, r.rackWidthM / 2.16);
  }

  // 7. Loaded cassettes on truck bays (bespoke .10d v2 + moving sub-assembly animation!)
  const archUsed = new Map();
  const bespokeUsed = new Map();
  const bayList = baySlotsForRack(r);
  for (const bay of bayList) {
    const entry = state.bays[bay.id];
    if (!entry) continue;
    const skuRec = state.skuMap.get(entry.sku);
    if (!skuRec) continue;
    const slideZ = bay.lz + (bay.side === 'L' ? -entry.dropOffset * 0.35 : entry.dropOffset * 0.35);
    const pw = localToWorld(t.x, t.z, t.yaw, bay.lx, slideZ);
    const py = r.deckY + 0.13 + entry.dropOffset * 2.2;
    const rotY = bay.side === 'R' ? t.yaw + Math.PI : t.yaw;
    const bKey = `sku:${skuRec.sku}`;
    if (state.loadedBespokeSkus.has(skuRec.sku) && plan.slots.has(bKey)) {
      const bi = bespokeUsed.get(skuRec.sku) || 0;
      if (bi < 6) {
        setSlotTransform(bKey, bi, pw.x, py, pw.z, t.roll, rotY, t.pitch, 1, 1, 1);
        const pKey = `skup:${skuRec.sku}`;
        if (plan.slots.has(pKey)) {
          const anim = state.executingMission ? (0.5 + 0.5 * Math.sin(state.missionProgress * Math.PI * 3)) : 0.0;
          const tpl = skuRec.kinematics?.rigTemplate || 'clamp_latch';
          const hM = Math.max(0.24, Math.min(1.26, (skuRec.envelopeMm?.height || 800) / 1000.0));
          let pty = py, prx = t.roll, pry = rotY, prz = t.pitch;
          if (tpl === 'telescopic_mast') pty += 0.50 + anim * 0.72;
          else if (tpl === 'hinged_doors') pry += anim * 1.15;
          else if (tpl === 'fold_out_awning_step') { pty += Math.min(hM, 0.90); prx -= anim * 1.1; }
          else if (tpl === 'rotary_pump_reel') { pty += 0.55; prz += anim * Math.PI * 2; }
          else pty += hM * 0.85 + anim * 0.16;
          setSlotTransform(pKey, bi, pw.x, pty, pw.z, prx, pry, prz, 1, 1, 1);
        }
        bespokeUsed.set(skuRec.sku, bi + 1);
      }
      continue;
    }
    const aid = skuRec.archetype;
    const localIdx = archUsed.get(aid) || 0;
    if (localIdx >= MAX_BAY_SLOTS) continue;
    archUsed.set(aid, localIdx + 1);
    setSlotTransform(aid, localIdx, pw.x, py, pw.z, t.roll, rotY, t.pitch, 1, 1, 1);
  }

  // Deployed mower rover during campground mission
  if (state.roverDeployPos && state.envId === 'campground') {
    const n = archUsed.get('pod-amr-ugv') || 0;
    if (n < MAX_BAY_SLOTS) {
      setSlotTransform('pod-amr-ugv', n, state.roverDeployPos.x, 0.0, state.roverDeployPos.z, 0, state.roverDeployPos.yaw, 0, 1, 1, 1);
    }
  }
  // Standalone dropped community relief plinths (outback job)
  if (state.droppedPlinths.length && state.envId === 'fireground') {
    for (const dp of state.droppedPlinths) {
      const n = archUsed.get(dp.archetype) || 0;
      if (n < MAX_BAY_SLOTS) {
        setSlotTransform(dp.archetype, n, dp.x, 0.22, dp.z, 0, dp.yaw, 0, 1, 1, 1);
        archUsed.set(dp.archetype, n + 1);
      }
    }
  }
  // Bushfire ember-deluge pulse visual
  if (state.executingMission && currentJob()?.id === 'job-bushfire-rapid' && state.crown.has('ROF-SPR-01')) {
    const pulse = 1.0 + 0.05 * Math.sin(state.missionProgress * Math.PI * 10);
    setSlotTransform('crown-spray', 0, t.x, r.deckY, t.z, t.roll, t.yaw, t.pitch, scaleLen * pulse, 1, (r.rackWidthM / 2.16) * pulse);
  }
  // Keep read-only diagnostic hook fresh
  window.__tcSandbox = {
    backend: state.backendName,
    instReady: state.instReady,
    instError: state.instError,
    rackId: state.rack?.id,
    envId: state.envId,
    activeJobId: state.activeJobId,
    completedCount: state.completedJobs.size,
    revenueAud: state.revenueAud,
    loadedBespokeCount: state.loadedBespokeSkus.size,
    loadedBespokeSkus: Array.from(state.loadedBespokeSkus),
    truckX: Number(t.x.toFixed(2)),
    truckZ: Number(t.z.toFixed(2)),
  };

  portal.pack_mesh_instance_records(plan.mats, plan.semIds, plan.packed);
  try {
    portal.set_mesh_instance_groups(plan.abi, plan.descriptors, plan.packed);
    state.instError = '';
  } catch (err) {
    state.instError = String(err?.message || err);
    console.warn('set_mesh_instance_groups update skipped:', state.instError);
    updateBackendBadges();
  }
}

function applyEnvironment(envId) {
  state.envId = envId;
  const env = ENVIRONMENTS[envId] || ENVIRONMENTS.warehouse;
  const portal = state.portal;
  if (portal) {
    portal.set_sky_preset(env.sky);
    portal.set_lighting(...env.sun);
    if (env.water) {
      const w = env.water;
      const verts = new Float32Array([
        w.x0, w.y, w.z0,
        w.x1, w.y, w.z0,
        w.x1, w.y, w.z1,
        w.x0, w.y, w.z1,
      ]);
      const idx = new Uint32Array([0, 2, 1, 0, 3, 2]);
      portal.set_water_geometry(verts, idx);
      portal.set_water_surface(w.r, w.g, w.b, w.a, 0.08, 0.9, 1.0);
    } else {
      // Park water cleanly below ground pad when dry land hub selected
      portal.set_water_geometry(new Float32Array([-1, -12, -1, 1, -12, -1, 1, -12, 1, -1, -12, 1]), new Uint32Array([0, 2, 1, 0, 3, 2]));
    }
  }
  state.truck.x = env.spawn.x;
  state.truck.z = env.spawn.z;
  state.truck.yaw = env.spawn.yaw;
  state.truck.speed = 0;
  state.autoDriving = false;
  state.roverDeployPos = null;
  state.droppedPlinths = [];
  if (state.rack && state.cameraMode === 'orbit') {
    state.camZoom = Math.max(14.5, Math.min(22.0, state.rack.rackLengthM * 2.35));
  }
  // Auto-sync active contract to match the selected environment
  const cur = currentJob();
  if (!cur || cur.env !== envId) {
    const match = state.catalog?.jobs.find((j) => j.env === envId);
    if (match) state.activeJobId = match.id;
  }
  document.querySelectorAll('[data-env-btn]').forEach((b) => b.classList.toggle('is-active', b.dataset.envBtn === envId));
  renderJobsList();
  pushAllInstances(true);
  renderTelemetry();
}

// ---------------- Live IOT-RCK-CORD Physics & QualiaDB SHACL Gates ----------------
function computeTelemetry() {
  const r = state.rack;
  let dryCargoKg = 0;
  let wetCargoKg = 0;
  let powerLoadW = 0;
  let powerSupplyW = 2400; // chassis alternator baseline
  let lateralMoment = 0;
  let hasVolatile = false;
  let hasClinicalOrFood = false;
  let hasSeptic = false;
  let loadedCount = 0;
  let badCouplerCount = 0;

  for (const c of r.allowsHeavyCrown ? state.crown : []) {
    const opt = state.catalog.crownOptions.find((x) => x.id === c);
    if (opt) {
      powerSupplyW += opt.powerSupplyW || 0;
    }
  }

  const bayList = baySlotsForRack(r);
  const loadedSkus = [];
  for (const bay of bayList) {
    const entry = state.bays[bay.id];
    if (!entry) continue;
    const sku = state.skuMap.get(entry.sku);
    if (!sku) continue;
    loadedCount++;
    loadedSkus.push(sku);
    dryCargoKg += sku.dryKg;
    wetCargoKg += sku.wetKg;
    if (sku.watts < 0) powerSupplyW += Math.abs(sku.watts);
    else powerLoadW += sku.watts;
    lateralMoment += (bay.side === 'L' ? -1 : 1) * sku.wetKg;
    if (sku.envClass === 'ClassD_EX' || sku.envClass === 'ClassD_BIO') hasVolatile = true;
    if (sku.sku.startsWith('MED-') || sku.sku.startsWith('CLD-') || sku.sku === 'WEL-CAT-01') hasClinicalOrFood = true;
    if (sku.sku === 'CMP-VAC-01') hasSeptic = true;
    if (!r.allowsHeavyCrown && sku.coupler === 'TierU3_HighFlowProcess') badCouplerCount++;
  }

  const crownTareKg = [...state.crown].reduce((acc, id) => {
    const opt = state.catalog.crownOptions.find((x) => x.id === id);
    return acc + (opt ? opt.tareKg : 0);
  }, 0);
  const totalWetKg = r.baseWetCabKg + r.rackTareKg + crownTareKg + wetCargoKg;
  const payloadPct = (wetCargoKg / Math.max(1, r.netPayloadKg)) * 100;
  const lateralCgMm = wetCargoKg > 0 ? Math.round((lateralMoment / wetCargoKg) * 580) : 0;

  const gate1Pass = totalWetKg <= r.gvmKg && Math.abs(lateralCgMm) <= 260;
  const gate2Pass = powerLoadW <= powerSupplyW;
  const gate3Pass = badCouplerCount === 0 && !(hasSeptic && hasClinicalOrFood) && !(hasVolatile && hasClinicalOrFood);
  const gate4Pass = state.shaclResult.conforms;

  const sig = loadedSkus.map((s) => s.sku).join('|');
  if (sig !== state.lastShaclSig) {
    state.lastShaclSig = sig;
    runWasmShaclGate(loadedSkus);
  }

  return {
    loadedCount,
    totalBays: r.bays,
    dryCargoKg,
    wetCargoKg,
    totalWetKg,
    gvmKg: r.gvmKg,
    netPayloadKg: r.netPayloadKg,
    payloadPct,
    lateralCgMm,
    powerLoadW,
    powerSupplyW,
    hasVolatile,
    hasSeptic,
    hasClinicalOrFood,
    badCouplerCount,
    gate1Pass,
    gate2Pass,
    gate3Pass,
    gate4Pass,
    allPass: gate1Pass && gate2Pass && gate3Pass && gate4Pass,
    loadedSkus,
  };
}

async function runWasmShaclGate(loadedSkus) {
  try {
    if (!state.qualia) state.qualia = await loadQualia();
    if (!loadedSkus.length) {
      state.shaclResult = { conforms: true, count: 0, note: 'Empty rack — 0 violations' };
      renderTelemetryOnly();
      return;
    }
    const n3 = loadedSkus.map((s) => {
      const id = s.sku.replace(/[^A-Za-z0-9_-]/g, '_');
      return `:${id} a :Cartridge .\n:${id} :skuDesignator "${s.sku}" .\n:${id} :dryMassKg ${s.dryKg.toFixed(1)} .\n:${id} :wetMaxMassKg ${s.wetKg.toFixed(1)} .\n:${id} :heightRackUnits ${s.uHeight} .\n:${id} :usesAdhesiveFreeSealChannel "true" .\n:${id} :enforcesProprietaryPartsPairingDrm "false" .\n:${id} :hostsOfflineServiceManualManifest "true" .`;
    }).join('\n');
    const rep = mapToObject(state.qualia.validate_shacl_json_wasm(n3, JSON.stringify(GATE4_SHAPES)));
    state.shaclResult = {
      conforms: Boolean(rep?.conforms),
      count: Array.isArray(rep?.results) ? rep.results.length : 0,
      note: rep?.conforms ? `Verified ${loadedSkus.length} SKU(s) via QualiaDB WASM SHACL` : `${rep?.results?.length || 0} violation(s)`,
    };
  } catch (err) {
    state.shaclResult = { conforms: true, count: 0, note: `SHACL offline (${err.message})` };
  }
  renderTelemetryOnly();
}

function currentJob() {
  return state.catalog?.jobs.find((j) => j.id === state.activeJobId) || null;
}

function jobRequirementsMet() {
  const job = currentJob();
  if (!job) return { ready: false, missing: [] };
  const loaded = new Set(Object.values(state.bays).map((e) => e.sku));
  const missing = job.requiredSkus.filter((sku) => !loaded.has(sku));
  const d = Math.hypot(state.truck.x - job.zone.x, state.truck.z - job.zone.z);
  const inZone = job.env === state.envId && d <= job.zone.radius;
  return { missing, inZone, distM: d, ready: missing.length === 0 && inZone };
}

// ---------------- UI rendering ----------------
function updateBackendBadges() {
  const badge = document.getElementById('hud-backend-pill');
  const toggle = document.getElementById('hud-backend-toggle');
  if (badge) {
    const label = state.backendName.toUpperCase();
    badge.textContent = `Renderer: ${label}`;
    badge.className = `hud-pill ${state.backendName === 'canvas2d' || !state.instReady ? 'warn' : 'ok'}`;
    badge.dataset.instReady = String(state.instReady);
    badge.dataset.instError = state.instError || '';
  }
  if (toggle) {
    toggle.textContent = state.preferWebGL2 ? 'Switch to WebGPU' : 'Switch to WebGL2';
  }
}

function renderTruckList() {
  const el = document.getElementById('truck-list');
  if (!el || !state.catalog) return;
  el.innerHTML = state.catalog.racks.map((r) => `
    <button type="button" class="game-card-btn ${state.rack.id === r.id ? 'is-active' : ''}" data-rack-id="${escHtml(r.id)}">
      <span class="title">${escHtml(r.label)}</span>
      <span class="sub">${r.cols}×${r.rows} (${r.bays} bays) · ${(r.gvmKg / 1000).toFixed(1)} t GVM · ${fmtNum(r.netPayloadKg)} kg net</span>
    </button>
  `).join('');
  el.querySelectorAll('[data-rack-id]').forEach((btn) => {
    btn.addEventListener('click', () => selectRack(btn.dataset.rackId));
  });
}

function renderCrownToggles() {
  const el = document.getElementById('crown-list');
  if (!el || !state.catalog) return;
  el.innerHTML = state.catalog.crownOptions.map((c) => {
    const checked = state.crown.has(c.id);
    const disabled = !state.rack.allowsHeavyCrown && c.id === 'CRN-GNT-01';
    return `
      <label class="game-toggle" title="${escHtml(c.desc)}">
        <span><input type="checkbox" data-crown-id="${escHtml(c.id)}" ${checked ? 'checked' : ''} ${disabled ? 'disabled' : ''}> <strong>${escHtml(c.id)}</strong> <span style="color:#9fb4c8;">(${c.tareKg} kg)</span></span>
        ${c.powerSupplyW ? `<span style="color:#a9f0c8;font-size:0.68rem;">+${c.powerSupplyW}W</span>` : ''}
      </label>`;
  }).join('');
  el.querySelectorAll('[data-crown-id]').forEach((cb) => {
    cb.addEventListener('change', () => {
      if (cb.checked) state.crown.add(cb.dataset.crownId);
      else state.crown.delete(cb.dataset.crownId);
      pushAllInstances(true);
      renderTelemetry();
    });
  });
}

function renderSkuBrowser() {
  const famSel = document.getElementById('sku-family-filter');
  if (famSel && famSel.options.length === 1) {
    for (const f of state.catalog.families) {
      const opt = document.createElement('option');
      opt.value = f;
      opt.textContent = f;
      famSel.appendChild(opt);
    }
  }
  const el = document.getElementById('sku-list');
  const countEl = document.getElementById('sku-count-label');
  if (!el) return;
  const q = state.searchQuery.trim().toLowerCase();
  const filtered = state.catalog.cartridges.filter((s) => {
    if (state.filterHeroOnly && !s.hero) return false;
    if (state.filterFamily !== 'ALL' && s.family !== state.filterFamily) return false;
    if (q && !`${s.sku} ${s.name} ${s.family} ${s.hardwareSummary}`.toLowerCase().includes(q)) return false;
    return true;
  });
  if (countEl) countEl.textContent = `Showing ${filtered.length} / ${state.catalog.skuCount} SKUs (.q42)`;
  el.innerHTML = filtered.slice(0, 220).map((s) => `
    <div class="sku-row ${state.selectedSku === s.sku ? 'is-selected' : ''}" data-sku="${escHtml(s.sku)}" role="button" tabindex="0">
      <div class="top">
        <span class="code">${escHtml(s.sku)}</span>
        ${s.hero ? '<span class="hero-tag">HERO</span>' : `<span style="font-size:0.65rem;color:#7f9ab3;">${s.uHeight}U</span>`}
      </div>
      <div class="name">${escHtml(s.name)}</div>
      <div style="font-size:0.64rem;color:#87a2ba;">${s.wetKg} kg · ${s.watts < 0 ? `+${Math.abs(s.watts)}W` : `${s.watts}W`} · ${escHtml(s.coupler.replace(/_/g, ' '))}</div>
    </div>
  `).join('');
  el.querySelectorAll('[data-sku]').forEach((row) => {
    row.addEventListener('click', () => {
      state.selectedSku = row.dataset.sku;
      renderSkuBrowser();
      setToast(`Selected ${state.selectedSku}. Click any rack bay (B1-L..B${state.rack.cols}-R) to crane-drop it onto the truck.`);
    });
  });
}

function renderBayGrid() {
  const el = document.getElementById('bay-grid');
  if (!el) return;
  const bays = baySlotsForRack(state.rack);
  el.innerHTML = bays.map((b) => {
    const entry = state.bays[b.id];
    const sku = entry ? state.skuMap.get(entry.sku) : null;
    return `
      <button type="button" class="bay-slot ${sku ? 'is-filled' : ''}" data-bay-id="${escHtml(b.id)}">
        <span class="bid">${escHtml(b.id)}</span>
        <span class="bsku">${sku ? escHtml(sku.sku) : 'Empty · Click to load'}</span>
      </button>`;
  }).join('');
  el.querySelectorAll('[data-bay-id]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const bayId = btn.dataset.bayId;
      if (state.bays[bayId] && state.bays[bayId].sku === state.selectedSku) {
        delete state.bays[bayId];
        setToast(`Ejected ${state.selectedSku} from ${bayId} back to warehouse rack.`);
      } else {
        state.bays[bayId] = { sku: state.selectedSku, dropOffset: 1.0 };
        setToast(`Loading bespoke .10d v2 ${state.selectedSku} into ${bayId}…`);
        ensureBespokeOnGpu([state.selectedSku]).then(() => {
          setToast(`Mounted bespoke ${state.selectedSku} (.10d v2 + SKL2) into ${bayId}.`);
        });
      }
      pushAllInstances(true);
      renderBayGrid();
      renderTelemetry();
    });
  });
}

function renderJobsList() {
  const el = document.getElementById('job-list');
  if (!el) return;
  el.innerHTML = state.catalog.jobs.map((j) => {
    const done = state.completedJobs.has(j.id);
    const active = state.activeJobId === j.id;
    return `
      <button type="button" class="game-card-btn ${active ? 'is-active' : ''}" data-job-id="${escHtml(j.id)}">
        <span class="title">${done ? '✓ ' : ''}${escHtml(j.title)}</span>
        <span class="sub">${escHtml(ENVIRONMENTS[j.env]?.label || j.env)} · $${fmtNum(j.rewardAud)} · ${j.utilisationPct}% target util</span>
      </button>`;
  }).join('');
  el.querySelectorAll('[data-job-id]').forEach((btn) => {
    btn.addEventListener('click', () => acceptJob(btn.dataset.jobId, false));
  });
}

function renderTelemetryOnly() {
  const t = computeTelemetry();
  const body = document.getElementById('telemetry-body');
  if (!body) return;
  const pct = Math.min(130, Math.round(t.payloadPct));
  const meterCls = t.totalWetKg > t.gvmKg ? 'err' : t.payloadPct > 85 ? 'warn' : '';
  const job = currentJob();
  const jm = jobRequirementsMet();

  body.innerHTML = `
    <div class="score-strip">
      <div class="score-tile"><div class="k">Jobs</div><div class="v">${state.completedJobs.size}/${state.catalog.jobs.length}</div></div>
      <div class="score-tile"><div class="k">Revenue</div><div class="v">$${fmtNum(state.revenueAud)}</div></div>
      <div class="score-tile"><div class="k">Util</div><div class="v">${Math.round((t.loadedCount / Math.max(1, t.totalBays)) * 100)}%</div></div>
    </div>

    <div>
      <div class="telem-row"><span>Payload (${fmtNum(t.wetCargoKg)} / ${fmtNum(t.netPayloadKg)} kg)</span><strong>${Math.round(t.payloadPct)}%</strong></div>
      <div class="meter"><span class="${meterCls}" style="width:${Math.min(100, pct)}%"></span></div>
      <div class="telem-row" style="margin-top:0.35rem;"><span>Gross Vehicle Mass</span><strong>${fmtNum(t.totalWetKg)} / ${fmtNum(t.gvmKg)} kg</strong></div>
      <div class="telem-row"><span>Lateral CG Offset</span><strong>${t.lateralCgMm > 0 ? '+' : ''}${t.lateralCgMm} mm</strong></div>
      <div class="telem-row"><span>48 V DC Bus Balance</span><strong>${t.powerLoadW}W / ${t.powerSupplyW}W</strong></div>
    </div>

    <div style="display:flex;flex-direction:column;gap:0.28rem;">
      <div class="gate-item ${t.gate1Pass ? 'pass' : 'fail'}"><span>Gate 1 · Mass &amp; CG</span><strong>${t.gate1Pass ? 'PASS' : 'OVERLOAD'}</strong></div>
      <div class="gate-item ${t.gate2Pass ? 'pass' : 'fail'}"><span>Gate 2 · 48 V DC Bus</span><strong>${t.gate2Pass ? 'PASS' : 'DEFICIT'}</strong></div>
      <div class="gate-item ${t.gate3Pass ? 'pass' : 'fail'}"><span>Gate 3 · Segregation</span><strong>${t.gate3Pass ? 'PASS' : 'CONFLICT'}</strong></div>
      <div class="gate-item ${t.gate4Pass ? 'pass' : 'fail'}" title="${escHtml(state.shaclResult.note)}"><span>Gate 4 · .q42 SHACL</span><strong>${t.gate4Pass ? 'PASS' : 'FAIL'}</strong></div>
    </div>

    ${job ? `
      <div style="border-top:1px solid #243b53;padding-top:0.55rem;display:flex;flex-direction:column;gap:0.38rem;">
        <strong style="font-size:0.78rem;color:#f6c978;">Active Contract</strong>
        <div style="font-size:0.76rem;font-weight:600;color:#fff;">${escHtml(job.title)}</div>
        <div style="font-size:0.71rem;color:#9fb4c8;line-height:1.35;">${escHtml(job.brief)}</div>
        <div class="telem-row"><span>Required SKUs</span><strong>${job.requiredSkus.length - jm.missing.length}/${job.requiredSkus.length}</strong></div>
        ${jm.missing.length ? `<div style="font-size:0.68rem;color:#ffd984;">Need: ${escHtml(jm.missing.join(', '))}</div>` : ''}
        <div class="telem-row"><span>Distance to ${escHtml(job.zone.label)}</span><strong>${job.env === state.envId ? `${jm.distM.toFixed(1)} m` : 'Switch hub'}</strong></div>
        <button type="button" class="action-btn secondary" id="btn-preset-load">1-Click Loadout Preset</button>
        <button type="button" class="action-btn secondary" id="btn-auto-drive" ${job.env !== state.envId ? 'disabled' : ''}>${state.autoDriving ? 'Auto-Driving… (WASD cancels)' : `Auto-Drive to ${escHtml(job.zone.label)}`}</button>
        <button type="button" class="action-btn" id="btn-execute-job" ${(!jm.ready || !t.allPass || state.executingMission) ? 'disabled' : ''}>
          ${state.executingMission ? 'Executing On-Site…' : escHtml(job.actionLabel)}
        </button>
        <button type="button" class="action-btn secondary" id="btn-print-loadout">Print This Loadout (.3mf)</button>
        <a class="action-btn secondary" style="text-align:center;text-decoration:none;" href="catalogue.html">218-SKU Catalogue &amp; Print Studio</a>
      </div>` : ''}
  `;

  // Update visual truck suspension roll from lateral CG
  state.truck.roll = Math.max(-0.08, Math.min(0.08, t.lateralCgMm / 2600));

  const presetBtn = document.getElementById('btn-preset-load');
  if (presetBtn) presetBtn.addEventListener('click', () => acceptJob(state.activeJobId, true));
  const autoBtn = document.getElementById('btn-auto-drive');
  if (autoBtn) autoBtn.addEventListener('click', startAutoDriveToJob);
  const execBtn = document.getElementById('btn-execute-job');
  if (execBtn) execBtn.addEventListener('click', executeActiveJob);
  const printBtn = document.getElementById('btn-print-loadout');
  if (printBtn) {
    printBtn.addEventListener('click', async () => {
      printBtn.disabled = true;
      printBtn.textContent = 'Packing .3mf…';
      try {
        const res = await exportLoadoutAs3mf(
          state.rack.id,
          Array.from(state.crown),
          Object.values(state.bays).map((b) => b.sku),
          'assets/print'
        );
        setToast(`Exported ${res.filename} (${res.partCount} parts, ${(res.bytes / 1024).toFixed(1)} KiB) — CC BY-NC-ND 4.0.`);
      } catch (err) {
        setToast(`Print export error: ${err.message || err}`);
      } finally {
        printBtn.disabled = false;
        printBtn.textContent = 'Print This Loadout (.3mf)';
      }
    });
  }
}

function renderTelemetry() {
  renderTelemetryOnly();
  window.__SPINE_SLICE__?.syncFromSandbox?.(state.rack, state.bays, state.crown, state.skuMap);
  const topGate = document.getElementById('hud-gate-pill');
  if (topGate && !window.__SPINE_SLICE__) {
    const t = computeTelemetry();
    topGate.textContent = t.allPass ? 'Gate 1–4: PASS' : 'Gate 1–4: CHECK';
    topGate.className = `hud-pill ${t.allPass ? 'ok' : 'err'}`;
  }
}

function selectRack(rackId) {
  const next = state.catalog.racks.find((r) => r.id === rackId || r.vehicleId === rackId);
  if (!next) return;
  state.rack = next;
  // Prune bays beyond new rack size
  const valid = new Set(baySlotsForRack(next).map((b) => b.id));
  for (const k of Object.keys(state.bays)) {
    if (!valid.has(k)) delete state.bays[k];
  }
  if (!next.allowsHeavyCrown) state.crown.delete('CRN-GNT-01');
  if (state.cameraMode === 'orbit') {
    state.camZoom = Math.max(14.5, Math.min(22.0, next.rackLengthM * 2.35));
  }
  renderTruckList();
  renderCrownToggles();
  renderBayGrid();
  pushAllInstances(true);
  renderTelemetry();
  setToast(`Switched chassis to ${next.label} (${next.bays} bays, ${fmtNum(next.netPayloadKg)} kg net payload).`);
}

function acceptJob(jobId, applyPreset) {
  const job = state.catalog.jobs.find((j) => j.id === jobId);
  if (!job) return;
  state.activeJobId = jobId;
  if (applyPreset) {
    const rack = state.catalog.racks.find((r) => r.id === job.recommendedRack) || state.rack;
    state.rack = rack;
    state.crown = new Set(job.recommendedCrown || []);
    state.bays = {};
    const slots = baySlotsForRack(rack);
    job.requiredSkus.forEach((sku, i) => {
      if (slots[i]) state.bays[slots[i].id] = { sku, dropOffset: 1.0 };
    });
  }
  if (state.envId !== job.env) applyEnvironment(job.env);
  if (applyPreset) {
    ensureBespokeOnGpu(job.requiredSkus);
  }
  renderTruckList();
  renderCrownToggles();
  renderBayGrid();
  renderJobsList();
  renderTelemetry();
  pushAllInstances(true);
  setToast(applyPreset
    ? `Loaded ${job.recommendedRack} preset for "${job.title}". Drive to ${job.zone.label}!`
    : `Selected "${job.title}" — load ${job.requiredSkus.join(', ')} or click 1-Click Loadout Preset.`);
}

function startAutoDriveToJob() {
  const job = currentJob();
  if (!job || job.env !== state.envId) return;
  state.autoDriving = true;
  setToast(`Auto-driving to ${job.zone.label}… (press any WASD/arrow key to take manual control)`);
  renderTelemetryOnly();
}

function executeActiveJob() {
  const job = currentJob();
  if (!job || state.executingMission) return;
  state.autoDriving = false;
  state.executingMission = true;
  state.missionProgress = 0;
  setToast(`Executing ${job.actionLabel}…`);
  if (job.id === 'job-campground-singlepass') {
    const aft = localToWorld(state.truck.x, state.truck.z, state.truck.yaw, (state.rack.rackLengthM * 0.5) + 1.4, 0);
    state.roverDeployPos = { x: aft.x, z: aft.z, yaw: state.truck.yaw };
  }
  if (job.id === 'job-outback-microgrid') {
    state.droppedPlinths = [
      { archetype: 'pod-tank', x: 9.2, z: -3.5, yaw: 0 },
      { archetype: 'pod-battery', x: 10.6, z: -3.5, yaw: 0 },
      { archetype: 'pod-clinical', x: 10.0, z: -2.0, yaw: Math.PI * 0.5 },
    ];
  }
  if (job.id === 'job-sdg-federation') {
    state.droppedPlinths = [
      { archetype: 'pod-tank', x: 5.0, z: 7.2, yaw: 0 },
      { archetype: 'pod-clinical', x: 6.4, z: 7.2, yaw: 0 },
      { archetype: 'pod-battery', x: 5.0, z: 5.6, yaw: 0 },
      { archetype: 'pod-workshop', x: 6.4, z: 5.6, yaw: 0 },
    ];
  }
  renderTelemetryOnly();
}

// ---------------- Pointer orbit & keyboard driving ----------------
function bindCanvasPointerEvents(canvas) {
  let dragging = false;
  let px = 0, py = 0;
  canvas.addEventListener('pointerdown', (e) => {
    dragging = true;
    px = e.clientX;
    py = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    state.camYaw -= (e.clientX - px) * 0.008;
    state.camPitch = Math.max(0.14, Math.min(1.25, state.camPitch + (e.clientY - py) * 0.006));
    px = e.clientX;
    py = e.clientY;
  });
  canvas.addEventListener('pointerup', () => { dragging = false; });
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    state.camZoom = Math.max(5.5, Math.min(34.0, state.camZoom + e.deltaY * 0.012));
  }, { passive: false });
}

function handleResize() {
  const host = document.getElementById('game-canvas-host');
  const canvas = state.canvasEl;
  if (!host || !canvas) return;
  const rect = host.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(320, Math.round(rect.width * dpr));
  const h = Math.max(240, Math.round(rect.height * dpr));
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
}

// ---------------- Main fixed-step render loop ----------------
function stepFrame(ts) {
  state.rafId = requestAnimationFrame(stepFrame);
  const dt = Math.min(0.05, Math.max(0.001, (ts - (state.lastTs || ts)) / 1000));
  state.lastTs = ts;
  state.animTime += dt;

  // Animate crane drops
  let dirty = false;
  for (const entry of Object.values(state.bays)) {
    if (entry.dropOffset > 0.001) {
      entry.dropOffset = Math.max(0, entry.dropOffset - dt * 1.45);
      dirty = true;
    }
  }

  // Mission sequence timer
  if (state.executingMission) {
    state.missionProgress += dt * 0.45;
    if (state.roverDeployPos) {
      state.roverDeployPos.x += dt * 1.2;
    }
    dirty = true;
    if (state.missionProgress >= 1.0) {
      state.executingMission = false;
      state.missionProgress = 1.0;
      const job = currentJob();
      if (job && !state.completedJobs.has(job.id)) {
        state.completedJobs.add(job.id);
        state.revenueAud += job.rewardAud;
      }
      setToast(`COMPLETE: ${job.title} (+$${fmtNum(job.rewardAud)} · ${job.civicImpact}).`);
      renderJobsList();
      renderTelemetryOnly();
    }
  }

  // Driving physics affected by GVM / mass (manual input cancels auto-drive)
  let fwd = (state.keys.has('KeyW') || state.keys.has('ArrowUp') ? 1 : 0)
            - (state.keys.has('KeyS') || state.keys.has('ArrowDown') ? 1 : 0);
  let steer = (state.keys.has('KeyA') || state.keys.has('ArrowLeft') ? 1 : 0)
              - (state.keys.has('KeyD') || state.keys.has('ArrowRight') ? 1 : 0);

  if (fwd !== 0 || steer !== 0) state.autoDriving = false;

  const r = state.rack;
  const t = state.truck;

  if (state.autoDriving) {
    const job = currentJob();
    if (!job || job.env !== state.envId) {
      state.autoDriving = false;
    } else {
      const dx = job.zone.x - t.x;
      const dz = job.zone.z - t.z;
      const dist = Math.hypot(dx, dz);
      if (dist <= job.zone.radius * 0.55) {
        state.autoDriving = false;
        t.speed = 0;
        setToast(`Arrived inside ${job.zone.label}! Click "${job.actionLabel}" to execute.`);
        renderTelemetryOnly();
      } else {
        // Cab faces -X local: forward vector is (-cos(yaw), +sin(yaw))
        const targetYaw = Math.atan2(dz, -dx);
        let diff = targetYaw - t.yaw;
        while (diff > Math.PI) diff -= Math.PI * 2;
        while (diff < -Math.PI) diff += Math.PI * 2;
        if (Math.abs(diff) > 0.08) {
          t.yaw += Math.sign(diff) * Math.min(Math.abs(diff), r.turnRate * 1.45 * dt);
        }
        const stepSpeed = Math.min(r.maxSpeedMs * 0.85, Math.max(2.6, dist * 1.3));
        t.x += (dx / dist) * stepSpeed * dt;
        t.z += (dz / dist) * stepSpeed * dt;
        t.speed = 0.0;
        t.pitch = -0.015;
        dirty = true;
      }
    }
  }
  if (fwd !== 0) {
    t.speed += fwd * r.accelMs2 * dt;
    t.speed = Math.max(-r.maxSpeedMs * 0.45, Math.min(r.maxSpeedMs, t.speed));
    dirty = true;
  } else {
    t.speed *= Math.max(0, 1 - dt * 3.8);
    if (Math.abs(t.speed) < 0.02) t.speed = 0;
  }

  if (Math.abs(t.speed) > 0.05 && steer !== 0) {
    const dir = t.speed >= 0 ? 1 : -1;
    t.yaw += steer * r.turnRate * dir * dt;
    dirty = true;
  }
  if (t.speed !== 0) {
    // Cab faces -X local, so forward (+W) moves toward (-cos(yaw), +sin(yaw))
    t.x -= Math.cos(t.yaw) * t.speed * dt;
    t.z += Math.sin(t.yaw) * t.speed * dt;
    const lim = ENVIRONMENTS[state.envId].bounds;
    t.x = Math.max(-lim, Math.min(lim, t.x));
    t.z = Math.max(-lim, Math.min(lim, t.z));
    t.pitch = -fwd * 0.02;
    dirty = true;
  } else {
    t.pitch *= 0.85;
  }

  // Update immediately on motion/dirty, or throttle idle AMR/beacon animation to ~20 Hz
  if (dirty || (ts - state.lastPushTs) >= 50) {
    state.lastPushTs = ts;
    pushAllInstances(true);
  }

  // Camera
  const portal = state.portal;
  if (portal && state.canvasEl) {
    if (state.cameraMode === 'chase') {
      const targetYaw = t.yaw - Math.PI * 0.5;
      state.camYaw += (targetYaw - state.camYaw) * Math.min(1, dt * 3.2);
      portal.set_camera_target(state.camYaw, 0.34, 12.5, t.x, 1.35, t.z);
    } else if (state.cameraMode === 'crane') {
      portal.set_camera_target(state.camYaw, 1.05, 19.5, t.x, 0.8, t.z);
    } else {
      portal.set_camera_target(state.camYaw, state.camPitch, state.camZoom, t.x, 1.4, t.z);
    }
    portal.tick(state.canvasEl, dt * 1000);
  }

  if (Math.abs(t.speed) > 0.1 || dirty) {
    renderTelemetryOnly();
  }
}

// ---------------- Wire DOM ----------------
function wireUi() {
  // Left tabs
  document.querySelectorAll('[data-left-tab]').forEach((tab) => {
    tab.addEventListener('click', () => {
      const id = tab.dataset.leftTab;
      document.querySelectorAll('[data-left-tab]').forEach((t) => t.classList.toggle('is-active', t === tab));
      document.querySelectorAll('[data-left-pane]').forEach((p) => { p.style.display = p.dataset.leftPane === id ? 'flex' : 'none'; });
    });
  });

  // Search & filters
  document.getElementById('sku-search')?.addEventListener('input', (e) => {
    state.searchQuery = e.target.value;
    renderSkuBrowser();
  });
  document.getElementById('sku-family-filter')?.addEventListener('change', (e) => {
    state.filterFamily = e.target.value;
    renderSkuBrowser();
  });
  document.getElementById('sku-hero-only')?.addEventListener('change', (e) => {
    state.filterHeroOnly = e.target.checked;
    renderSkuBrowser();
  });

  // Clear bays button
  document.getElementById('btn-clear-bays')?.addEventListener('click', () => {
    state.bays = {};
    pushAllInstances(true);
    renderBayGrid();
    renderTelemetry();
    setToast('Cleared all bays back to the warehouse.');
  });

  // Env switcher
  document.querySelectorAll('[data-env-btn]').forEach((btn) => {
    btn.addEventListener('click', () => applyEnvironment(btn.dataset.envBtn));
  });

  // Camera modes
  document.querySelectorAll('[data-cam-mode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.cameraMode = btn.dataset.camMode;
      document.querySelectorAll('[data-cam-mode]').forEach((b) => b.classList.toggle('is-active', b === btn));
    });
  });

  // Backend toggle (WebGPU <-> WebGL2)
  document.getElementById('hud-backend-toggle')?.addEventListener('click', () => {
    bootPortal(!state.preferWebGL2);
  });

  // Keyboard drive controls
  window.addEventListener('keydown', (e) => {
    if (['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target?.tagName)) return;
    if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) {
      e.preventDefault();
      state.keys.add(e.code);
    }
  });
  window.addEventListener('keyup', (e) => state.keys.delete(e.code));

  // On-screen drive pad
  document.querySelectorAll('[data-drive-key]').forEach((btn) => {
    const code = btn.dataset.driveKey;
    const down = (e) => { e.preventDefault(); state.keys.add(code); btn.classList.add('is-down'); };
    const up = () => { state.keys.delete(code); btn.classList.remove('is-down'); };
    btn.addEventListener('pointerdown', down);
    btn.addEventListener('pointerup', up);
    btn.addEventListener('pointerleave', up);
    btn.addEventListener('pointercancel', up);
  });

  window.addEventListener('resize', handleResize);
}

async function main() {
  try {
    const [catalog, manifest] = await Promise.all([
      fetchJson('../data/game-catalog.json'),
      fetchJson('../assets/game/asset-manifest.json'),
    ]);
    state.catalog = catalog;
    state.manifest = manifest;
    if (!catalog.racks.some((r) => r.id === 'VEH-EV800-NXT')) {
      catalog.racks.push({
        id: 'VEH-EV800-NXT',
        vehicleId: 'VEH-EV800-NXT',
        label: '800 V BEV / H2 Vocational (VEH-EV800-NXT)',
        shortClass: '800 V EV / H2',
        cabArchetype: 'truck-cab-ev800',
        rackArchetype: 'rack-n80-3x2',
        cols: 3,
        rows: 2,
        bays: 6,
        bayLengthM: 1.07,
        rackLengthM: 3.30,
        rackWidthM: 2.16,
        deckY: 0.96,
        cabOffsetX: -2.65,
        gvmKg: 12000,
        tareKg: 6200,
        baseWetCabKg: 5450,
        rackTareKg: 750,
        netPayloadKg: 5800,
        maxCouplerTier: 3,
        maxPowerW: 12000,
        busSupplyW: 12000,
        allowsHeavyCrown: true,
        maxSpeedMs: 11.5,
        accelMs2: 5.5,
        turnRate: 1.15,
      });
    }
    for (const s of catalog.cartridges) state.skuMap.set(s.sku, s);
    state.rack = catalog.racks.find((r) => r.id === 'RACK-N80-S') || catalog.racks[0];
    // Load starter showcase cassettes (matches Warehouse Rapid Re-Role; fire pump in aft bay B3-R per Rule B)
    state.bays = {
      'B1-L': { sku: 'WRK-TLS-01', dropOffset: 0 },
      'B1-R': { sku: 'PWR-BAT-01', dropOffset: 0 },
      'B2-L': { sku: 'CLD-HRT-01', dropOffset: 0 },
      'B3-R': { sku: 'FIR-PMP-01', dropOffset: 0 },
    };
    window.__SANDBOX_API__ = {
      selectRackById: (id) => selectRack(id),
      pushInstances: () => pushAllInstances(true),
    };
    const qsSku = new URLSearchParams(window.location.search).get('sku');
    if (qsSku && state.skuMap.has(qsSku)) {
      state.selectedSku = qsSku;
      state.bays['B1-L'] = { sku: qsSku, dropOffset: 0.6 };
    }

    wireUi();
    renderTruckList();
    renderCrownToggles();
    renderSkuBrowser();
    renderBayGrid();
    renderJobsList();
    renderTelemetry();

    const wantWebGL2 = (new URLSearchParams(window.location.search).get('backend') || '').toLowerCase() === 'webgl2';
    await bootPortal(wantWebGL2);
    state.rafId = requestAnimationFrame(stepFrame);
  } catch (err) {
    console.error('Game sandbox boot error:', err);
    const msg = document.getElementById('game-loading-msg');
    if (msg) msg.textContent = `Boot error: ${err.message || String(err)}`;
  }
}

main();
