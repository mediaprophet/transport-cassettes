/* PLINTH-STD-1X1 Custom Cartridge Workbench
 * Calls Rust/WASM SpineSliceSim.certify_workbench_json() for 4-Gate Certification,
 * renders live footprint CG SVG + optional QualiaPortal plinth preview,
 * mints certified custom SKUs to OPFS/localStorage, and exports custom .3mf!
 * Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0
 */
import initSim, { SpineSliceSim } from '../pkg/sim/spine_slice_sim.js';
import { listCustomSkus, saveCustomSku } from './persistence.js';
import { buildStoreZip, triggerBlobDownload } from './print-studio.js';

const PART_PRESETS = [
  { id: 'bat', label: '48 V LFP Pack (180 kg, +2.4 kW)', mass_kg: 180, power_w: 2400, x_mm: 500, z_mm: 460, y_mm: 180 },
  { id: 'inv', label: 'Hybrid Inverter 6 kW (42 kg, -120 W)', mass_kg: 42, power_w: -120, x_mm: 320, z_mm: 360, y_mm: 240 },
  { id: 'tank', label: 'Potable Tank 300 L (315 kg, -90 W)', mass_kg: 315, power_w: -90, x_mm: 500, z_mm: 460, y_mm: 220 },
  { id: 'pump', label: 'Hydro/Vac Pump Module (95 kg, -1.8 kW)', mass_kg: 95, power_w: -1800, x_mm: 680, z_mm: 580, y_mm: 200 },
  { id: 'solar', label: 'Fold-Out Solar Wing (54 kg, +1.2 kW)', mass_kg: 54, power_w: 1200, x_mm: 500, z_mm: 460, y_mm: 620 },
  { id: 'bench', label: 'CNC / Repair Bench (110 kg, -850 W)', mass_kg: 110, power_w: -850, x_mm: 480, z_mm: 440, y_mm: 380 },
  { id: 'sat', label: 'LEO Satcom & Edge Node (36 kg, -420 W)', mass_kg: 36, power_w: -420, x_mm: 520, z_mm: 320, y_mm: 540 },
];

let sim = null;
let lastCert = null;
const design = {
  sku: 'CUS-RES-01',
  title: 'Community Resilience Micro-Utility Pod',
  family: 'Energy & Comms',
  height_u: 14,
  enclosure_material: 'marine-5083',
  coupler_tier: 2,
  insulation_mohm: 42.0,
  pressure_decay_pa_min: 6.5,
  has_blk_pri_ip68: true,
  has_sac_plate: true,
  has_status_leds: true,
  parts: [
    { id: 'p1', label: '48 V LFP Pack', x_mm: 500, z_mm: 460, y_mm: 180, mass_kg: 180, power_w: 2400 },
    { id: 'p2', label: 'LEO Satcom & Edge Node', x_mm: 520, z_mm: 320, y_mm: 540, mass_kg: 36, power_w: -420 },
  ],
};

function $(id) { return document.getElementById(id); }

function renderParts() {
  const host = $('wb-parts-list');
  host.innerHTML = '';
  design.parts.forEach((p, idx) => {
    const row = document.createElement('div');
    row.className = 'wb-part-row';
    row.innerHTML = `
      <div>
        <strong>${p.label}</strong><br>
        <span style="color:#94a3b8;">${p.mass_kg} kg • ${p.power_w >= 0 ? '+' : ''}${p.power_w} W • (${p.x_mm}, ${p.z_mm}) mm</span>
      </div>
      <div style="display:flex;gap:4px;">
        <button class="wb-btn" data-nudge="${idx}" title="Centre on plinth">Centre</button>
        <button class="wb-btn" data-del="${idx}" title="Remove">×</button>
      </div>`;
    host.appendChild(row);
  });
  host.querySelectorAll('[data-del]').forEach((b) => {
    b.onclick = () => {
      design.parts.splice(Number(b.dataset.del), 1);
      refreshAll();
    };
  });
  host.querySelectorAll('[data-nudge]').forEach((b) => {
    b.onclick = () => {
      const p = design.parts[Number(b.dataset.nudge)];
      p.x_mm = 500; p.z_mm = 460;
      refreshAll();
    };
  });
}

function renderBlueprintSvg(cert) {
  const svgHost = $('wb-blueprint-svg');
  const cx = 500 + (cert?.cg_offset_x_mm || 0);
  const cz = 460 + (cert?.cg_offset_z_mm || 0);
  const sx = (x) => 40 + (x / 1000) * 320;
  const sz = (z) => 30 + (z / 920) * 230;
  const partRects = design.parts.map((p) => {
    const px = sx(p.x_mm), pz = sz(p.z_mm);
    return `<g>
      <rect x="${px - 22}" y="${pz - 14}" width="44" height="28" rx="4" fill="#1e3a5f" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="${px}" y="${pz + 3}" text-anchor="middle" fill="#e0f2fe" font-size="8" font-family="monospace">${p.mass_kg}kg</text>
    </g>`;
  }).join('');

  svgHost.innerHTML = `<svg viewBox="0 0 400 290" width="100%" style="background:#08101a;border-radius:6px;">
    <rect x="40" y="30" width="320" height="230" rx="6" fill="#0f1f33" stroke="#60a5fa" stroke-width="2"/>
    <rect x="${sx(415)}" y="${sz(375)}" width="${sx(585) - sx(415)}" height="${sz(545) - sz(375)}" fill="rgba(34,197,94,0.12)" stroke="#22c55e" stroke-dasharray="4,3"/>
    <text x="200" y="20" text-anchor="middle" fill="#93c5fd" font-size="11" font-family="monospace">PLINTH-STD-1X1 Plan View (1,000 × 920 mm) — JIG-PLN-1X1</text>
    ${partRects}
    <circle cx="${sx(cx)}" cy="${sz(cz)}" r="5" fill="${cert?.certified ? '#22c55e' : '#f59e0b'}" stroke="#ffffff" stroke-width="1.4"/>
    <rect x="242" y="34" width="114" height="18" rx="4" fill="rgba(8,16,26,0.9)" stroke="#334155" stroke-width="1"/>
    <text x="351" y="46" text-anchor="end" fill="#fde68a" font-size="9" font-family="monospace">CG (${(cert?.cg_offset_x_mm || 0).toFixed(0)}, ${(cert?.cg_offset_z_mm || 0).toFixed(0)}) mm</text>
    <text x="200" y="278" text-anchor="middle" fill="#64748b" font-size="9" font-family="monospace">Green box = ±85 mm Gate-1 CG tolerance • BLK-PRI-IP68 Bulkhead @ rear edge</text>
  </svg>`;
}

function renderGates(cert) {
  const host = $('wb-gates');
  host.innerHTML = (cert.gates || []).map((g) => `
    <div class="wb-gate ${g.passed ? 'pass' : 'fail'}">
      <div class="wb-gate-head">
        <span>Gate ${g.gate}: ${g.name}</span>
        <span class="${g.passed ? 'wb-badge-pass' : 'wb-badge-fail'}">${g.passed ? 'PASS' : 'FAIL'}</span>
      </div>
      <div>${g.reading}</div>
      <div style="color:#94a3b8;font-size:0.72rem;margin-top:2px;">${g.criteria}</div>
    </div>`).join('');

  const c = cert.corner_weights_kg || [0, 0, 0, 0];
  $('wb-corners').innerHTML = `
    <div class="wb-corner">FL: ${c[0].toFixed(1)} kg</div>
    <div class="wb-corner">FR: ${c[1].toFixed(1)} kg</div>
    <div class="wb-corner">RL: ${c[2].toFixed(1)} kg</div>
    <div class="wb-corner">RR: ${c[3].toFixed(1)} kg</div>`;

  $('wb-nquin').textContent = cert.nquin_hex ? `NQuin48: ${cert.nquin_hex.slice(0, 24)}… (${cert.nquin_hex.length / 2} bytes)` : '';
  $('wb-mint-btn').disabled = !cert.certified;
  $('wb-export-3mf').disabled = !cert.certified;
}

async function renderSavedSkus() {
  const list = await listCustomSkus();
  const host = $('wb-saved-list');
  if (!list.length) {
    host.innerHTML = '<div style="color:#94a3b8;font-size:0.76rem;">No custom SKUs minted yet. Certify Gates 1–4 and click Mint to OPFS.</div>';
    return;
  }
  host.innerHTML = list.map((s) => `
    <div class="wb-saved-item">
      <strong>${s.sku}</strong> — ${s.title}<br>
      <span style="color:#86efac;">${s.total_mass_kg.toFixed(0)} kg • ${s.height_u}U • ${s.enclosure_material} • NQuin ${String(s.nquin_hex || '').slice(0, 12)}…</span>
    </div>`).join('');
}

function refreshAll() {
  renderParts();
  if (!sim) return;
  lastCert = JSON.parse(sim.certify_workbench_json(JSON.stringify(design)));
  renderBlueprintSvg(lastCert);
  renderGates(lastCert);
}

function buildCustomPlinth3mfXml(sku, heightU) {
  // 1:24 scale of 1000 x 920 mm plinth (41.67 x 38.33 mm) x scaled height
  const hx = 20.833, hy = 19.167, hz = Math.max(8, (heightU * 44.45) / 24);
  const verts = [
    [-hx, -hy, 0], [hx, -hy, 0], [hx, hy, 0], [-hx, hy, 0],
    [-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz],
  ].map(([x, y, z]) => `<vertex x="${x.toFixed(3)}" y="${y.toFixed(3)}" z="${z.toFixed(3)}"/>`).join('');
  const tris = [
    [0,2,1],[0,3,2],[4,5,6],[4,6,7],
    [0,1,5],[0,5,4],[1,2,6],[1,6,5],
    [2,3,7],[2,7,6],[3,0,4],[3,4,7],
  ].map(([a,b,c]) => `<triangle v1="${a}" v2="${b}" v3="${c}"/>`).join('');
  return `<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
  <metadata name="Title">${sku} (1:24 PLINTH-STD-1X1)</metadata>
  <metadata name="Copyright">Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0</metadata>
  <resources><object id="1" type="model"><mesh><vertices>${verts}</vertices><triangles>${tris}</triangles></mesh></object></resources>
  <build><item objectid="1"/></build>
</model>`;
}

async function tryMountPortalPreview() {
  const canvas = $('wb-canvas');
  const statusEl = $('wb-portal-status');
  try {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(320, Math.round((rect.width || 560) * dpr));
    canvas.height = Math.max(240, Math.round((rect.height || 360) * dpr));
    const portalMod = await import('../pkg/portal/qualia.js');
    if (typeof portalMod.default === 'function') await portalMod.default();
    let ok = false;
    if (typeof portalMod.portal_init_with_backend === 'function') {
      ok = await portalMod.portal_init_with_backend(canvas, true);
    }
    if (!ok && typeof portalMod.portal_init_webgl2 === 'function') {
      ok = Boolean(portalMod.portal_init_webgl2(canvas));
    }
    const Portal = portalMod.QualiaPortal;
    if (!Portal) throw new Error('QualiaPortal export missing');
    const portal = new Portal(canvas);
    if (typeof portal.set_preserve_authored_frame === 'function') portal.set_preserve_authored_frame(true);
    if (typeof portal.apply_anvil_runtime_tier === 'function') portal.apply_anvil_runtime_tier(2);
    if (typeof portal.set_max_texture_dimension === 'function') portal.set_max_texture_dimension(2048);
    if (typeof portal.set_screen_space_ao_sample_count === 'function') portal.set_screen_space_ao_sample_count(16);
    if (typeof portal.set_shadows_enabled === 'function') portal.set_shadows_enabled(true);
    if (typeof portal.set_sky_preset === 'function') portal.set_sky_preset(1);
    if (typeof portal.set_lighting === 'function') portal.set_lighting(0.45, 0.85, 0.40, 1.45, 0.48);
    if (typeof portal.set_camera_near_plane === 'function') portal.set_camera_near_plane(0.08);
    const resp = await fetch('assets/game/pod-workshop.10d');
    if (!resp.ok) throw new Error('pod-workshop.10d HTTP ' + resp.status);
    const buf = new Uint8Array(await resp.arrayBuffer());
    portal.load_assets_colored([{ bytes: buf, r: 0.72, g: 0.76, b: 0.80, a: 1.0, id: 'plinth-preview' }]);
    const tick = (ts) => {
      const yaw = (ts || 0) * 0.00045 + 0.7;
      if (typeof portal.set_camera_target === 'function') {
        portal.set_camera_target(yaw, 0.42, 2.8, 0, 0.50, 0);
      }
      if (typeof portal.tick === 'function') portal.tick(canvas, 16.6);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    const be = (typeof portalMod.portal_gpu_backend === 'function' && portalMod.portal_gpu_backend()) || 'webgl2';
    statusEl.textContent = `QualiaPortal live 1:1 PLINTH-STD-1X1 preview (pure .10d v2, ${be.toUpperCase()})`;
  } catch (err) {
    const msg = (err && typeof err === 'object' && 'message' in err && err.message) ? err.message : String(err || 'preview unavailable');
    statusEl.textContent = `JIG-PLN-1X1 interactive CAD plan active below (${msg})`;
  }
}

async function boot() {
  await initSim();
  sim = new SpineSliceSim();

  // Populate preset picker
  const sel = $('wb-part-preset');
  PART_PRESETS.forEach((p) => {
    const opt = document.createElement('option');
    opt.value = p.id;
    opt.textContent = p.label;
    sel.appendChild(opt);
  });

  // Wire form inputs
  const bind = (id, key, conv = (v) => v) => {
    const el = $(id);
    el.oninput = el.onchange = () => {
      design[key] = el.type === 'checkbox' ? el.checked : conv(el.value);
      refreshAll();
    };
  };
  bind('wb-sku', 'sku');
  bind('wb-title', 'title');
  bind('wb-family', 'family');
  bind('wb-height-u', 'height_u', Number);
  bind('wb-material', 'enclosure_material');
  bind('wb-mohm', 'insulation_mohm', Number);
  bind('wb-decay', 'pressure_decay_pa_min', Number);
  bind('wb-ip68', 'has_blk_pri_ip68');
  bind('wb-sac', 'has_sac_plate');
  bind('wb-led', 'has_status_leds');

  $('wb-add-part').onclick = () => {
    const p = PART_PRESETS.find((x) => x.id === sel.value);
    if (!p) return;
    design.parts.push({
      id: p.id + '-' + (design.parts.length + 1),
      label: p.label.split(' (')[0],
      x_mm: p.x_mm,
      z_mm: p.z_mm,
      y_mm: p.y_mm,
      mass_kg: p.mass_kg,
      power_w: p.power_w,
    });
    refreshAll();
  };

  $('wb-run-cert').onclick = () => {
    refreshAll();
    $('wb-status').textContent = lastCert.certified
      ? `ALL 4 GATES PASSED — ${design.sku} ready to mint & export.`
      : 'Certification blocked — resolve red gates above.';
  };

  $('wb-mint-btn').onclick = async () => {
    if (!lastCert || !lastCert.certified) return;
    const res = await saveCustomSku({
      sku: design.sku,
      title: design.title,
      family: design.family,
      height_u: design.height_u,
      enclosure_material: design.enclosure_material,
      total_mass_kg: lastCert.total_mass_kg,
      power_w: lastCert.total_power_w,
      nquin_hex: lastCert.nquin_hex,
    });
    $('wb-status').textContent = `Minted ${design.sku} into ${res.backend} (${res.count} custom SKUs). Available in play.html!`;
    await renderSavedSkus();
  };

  $('wb-export-3mf').onclick = async () => {
    if (!lastCert || !lastCert.certified) return;
    const enc = new TextEncoder();
    const contentTypes = `<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="json" ContentType="application/json"/></Types>`;
    const rels = `<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>`;
    const modelXml = buildCustomPlinth3mfXml(design.sku, design.height_u);
    const receipt = JSON.stringify({ sku: design.sku, license: 'CC BY-NC-ND 4.0', nquin_hex: lastCert.nquin_hex, massKg: lastCert.total_mass_kg, certified: true }, null, 2);
    const zipBytes = buildStoreZip([
      { name: '[Content_Types].xml', data: enc.encode(contentTypes) },
      { name: '_rels/.rels', data: enc.encode(rels) },
      { name: '3D/3dmodel.model', data: enc.encode(modelXml) },
      { name: 'Metadata/q42-receipt.json', data: enc.encode(receipt) },
    ]);
    triggerBlobDownload(zipBytes, 'model/3mf', `${design.sku.toLowerCase()}-1to24.3mf`);
    $('wb-status').textContent = `Exported ${design.sku.toLowerCase()}-1to24.3mf (1:24 printable core + NQuin48 receipt).`;
  };

  refreshAll();
  await renderSavedSkus();
  tryMountPortalPreview();
}

boot().catch((e) => {
  console.error(e);
  const el = $('wb-status');
  if (el) el.textContent = 'Workbench init failed: ' + e.message;
});
