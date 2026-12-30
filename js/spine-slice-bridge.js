/* SPINE & SLICE Companion Runtime Bridge for play.html
 * Connects the compiled Rust/WASM SpineSliceSim engine (6 vehicles, 11 hosts, 5 biomes,
 * 60–120 Hz dynamics, 48 V DC nodal, 65–90 °C hydronic enthalpy, 36-rule SHACL A–AJ sentinel,
 * A* puzzle-deck cycler, economy, servicing, 5-profile .q42 inspection checkpoints)
 * alongside the live QualiaPortal 3D viewport (WebGPU / WebGL2).
 * Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0
 */
import initSim, { SpineSliceSim } from '../pkg/sim/spine_slice_sim.js';
import { SpineAudioSynth } from './audio-synth.js';
import { ConvoyMesh } from './convoy-mesh.js';
import { listCustomSkus, loadCampaignState, saveCampaignState, saveNQuinLedger } from './persistence.js';
import { openInspectionModal } from './service-manuals.js';

const MISSIONS_12 = [
  { id: 'MC-1', kind: 'Multi-Modal Chain', title: 'Chain 1: Sea-to-Air Live Seafood', route: 'HST-MAR-TRW → VEH-N80-4X4 → HST-AIR-ULD', biome: 'coastal', host: 'HST-AIR-ULD', veh: 'VEH-N80-4X4', base: 14500, sla: 3200, sdg: 2400, credits: 180, desc: 'Trawler INT-MAR-DCK swell lift, brine tank, RF-inhibit air pallet handover.' },
  { id: 'MC-2', kind: 'Multi-Modal Chain', title: 'Chain 2: Paddock-to-Reefer Horticulture', route: 'HST-AGR-SLD → VEH-F140-VOC → HST-SEA-ISO', biome: 'coastal', host: 'HST-SEA-ISO', veh: 'VEH-F140-VOC', base: 16200, sla: 2900, sdg: 2800, credits: 210, desc: 'ISOBUS orchard sled to forced-air precooling wall to 40-ft HC marine liner.' },
  { id: 'MC-3', kind: 'Multi-Modal Chain', title: 'Chain 3: Abattoir Clean-Room to Retail', route: 'HST-CLN-ABT → VEH-N80-4X4 → HST-MOB-DLY', biome: 'metro', host: 'HST-CLN-ABT', veh: 'VEH-N80-4X4', base: 13800, sla: 2600, sdg: 1900, credits: 140, desc: 'Hanging carcass rail switch, Rule R 80 °C CIP passport, passive dolly handover.' },
  { id: 'MC-4', kind: 'Multi-Modal Chain', title: 'Chain 4: Cyclone Island Barge-to-Heli', route: 'HST-MAR-BRG → VEH-N80-4X4 → HST-AIR-HEL', biome: 'archipelago', host: 'HST-AIR-HEL', veh: 'VEH-N80-4X4', base: 24500, sla: 5000, sdg: 6200, credits: 420, desc: 'Ro-Ro desalination run, Rule AB gullwing open, static wand, ±40 mm sling lift.' },
  { id: 'MC-5', kind: 'Multi-Modal Chain', title: 'Chain 5: Road-to-Rail 4.0g Corridor', route: 'VEH-F240-ISO → HST-RAL-FLR (25 kV AC)', biome: 'alpine', host: 'HST-RAL-FLR', veh: 'VEH-F240-ISO', base: 19800, sla: 3500, sdg: 3100, credits: 260, desc: '±150 mm cant bridge levelling, 4.0g shear cones, Rule M catenary interlock.' },
  { id: 'MC-6', kind: 'Multi-Modal Chain', title: 'Chain 6: Dark-Store AS/RS & AMR/UGV', route: 'HST-DEP-ASR → VEH-EV800-NXT → HST-MOB-DRN', biome: 'metro', host: 'HST-MOB-DRN', veh: 'VEH-EV800-NXT', base: 12900, sla: 2800, sdg: 3400, credits: 240, desc: 'Silent 800 V EV rapid swap, A* matrix cycling, 290 mm AMR/UGV drop-gate.' },
  { id: 'RG-7', kind: 'Regional Contract', title: 'Alpine Single-Pass Campground', route: 'National Park Loop (Slide 13)', biome: 'alpine', host: 'HST-MOB-DRN', veh: 'VEH-N80-4X4', base: 9200, sla: 1800, sdg: 2500, credits: 190, desc: 'Septic vac, 10c CDS swap (Rule AJ1 separated), cold battery hydronic pre-warm.' },
  { id: 'RG-8', kind: 'Regional Contract', title: 'Outback 47 °C Core Logging & EV Rescue', route: 'Mining Corridor 300 km', biome: 'outback', host: 'HST-DEP-ASR', veh: 'VEH-F140-VOC', base: 18400, sla: 3400, sdg: 2200, credits: 160, desc: 'Monitor dust fouling, maintain 0.3–0.5 bar air purge, rescue stranded EV.' },
  { id: 'RG-9', kind: 'Regional Contract', title: 'Bushfire 5-Min Rapid Re-Role', route: 'RFS Shed → Ridge Containment', biome: 'alpine', host: 'HST-AIR-HEL', veh: 'VEH-N80-4X4', base: 15600, sla: 4100, sdg: 4800, credits: 360, desc: 'Aft FIR-PMP-01 (Rule B), ember-deluge crown, hot ash >55 °C quench (Rule AJ2).' },
  { id: 'RG-10', kind: 'Regional Contract', title: 'Twin-Steer 2×2 Mobile Surgical Clinic', route: 'Regional Outreach Hub', biome: 'outback', host: 'HST-DEP-ASR', veh: 'VEH-FY320-8X4', base: 26800, sla: 4200, sdg: 7400, credits: 490, desc: 'Heavy 8×4 twin-steer, Rule AI occupant interlock, IEC 60364 floating IT power.' },
  { id: 'RG-11', kind: 'Regional Contract', title: 'Urban Hydro-Vac Fibre & Grease Run', route: 'Metro Utility Corridor', biome: 'metro', host: 'HST-MOB-DLY', veh: 'VEH-N45-URB', base: 8600, sla: 1600, sdg: 1500, credits: 110, desc: 'Tight 10.5 m urban turns, Rule A ADR 80/03 steer axle check, passive dolly.' },
  { id: 'RG-12', kind: 'Regional Contract', title: 'UN SDG Open Federation Community Kit', route: 'Archipelago Micro-Utility Drop', biome: 'archipelago', host: 'HST-MAR-BRG', veh: 'VEH-EV800-NXT', base: 21500, sla: 3800, sdg: 8500, credits: 560, desc: 'SDG-WTR-ATM + SDG-MED-DIA + 48 V microgrid, zinc anode protection (Rule Z).' },
];

const UPGRADES = [
  { id: 'DEP-CIP-01', label: '80 °C CIP Washdown Bay', cost: 25000 },
  { id: 'DEP-CHG-01', label: '-30 °C Eutectic Freeze Tower', cost: 32000 },
  { id: 'DEP-LVL-01', label: 'Laser Wheel-Guide Level Pad', cost: 18000 },
  { id: 'MOB-AMR-UND', label: 'Under-Ride Warehouse AMR', cost: 28000 },
];

const DEFAULT_SLOTS = [
  { bay_index: 0, row: 0, col: 0, tier: 0, sku: 'PWR-BAT-01', family: 'Energy', dry_mass_kg: 420, fluid_mass_kg: 0, height_u: 14, power_w: 3600, heat_kw: 0.6, coupler_tier: 2, is_fluid: false, is_baffled: true, is_hanging_carcass: false, is_sanitary: false, is_sewage: false, is_flammable: false, is_hazmat_bio: false, is_fire_pump: false, is_occupied: false, is_ash_vacuum: false, ash_temp_c: 20, ash_spray_on: true, is_cip_dirty: false, is_rf_emitter: false, rf_inhibited: true, is_exhaust_near: false, is_server_rack: false, cooling_damper_open: true, pressure_kpa: 101.3, lel_pct: 0, neg_pressure_pa: -50, mkt_temp_c: 2.0, shock_peak_g: 0.4, clamped: true, sac_plate_ok: true, breather_ok: true, isolation_mohm: 48, decay_pa_min: 4.5, swl_rating_kg: 1200, cg_offset_x_mm: 0, cg_offset_z_mm: 0, earthing_ok: true, flight_pin_ok: true },
  { bay_index: 1, row: 0, col: 1, tier: 0, sku: 'TNK-WTR-POT', family: 'Water', dry_mass_kg: 160, fluid_mass_kg: 450, height_u: 10, power_w: -240, heat_kw: 0, coupler_tier: 1, is_fluid: true, is_baffled: true, is_hanging_carcass: false, is_sanitary: true, is_sewage: false, is_flammable: false, is_hazmat_bio: false, is_fire_pump: false, is_occupied: false, is_ash_vacuum: false, ash_temp_c: 20, ash_spray_on: true, is_cip_dirty: false, is_rf_emitter: false, rf_inhibited: true, is_exhaust_near: false, is_server_rack: false, cooling_damper_open: true, pressure_kpa: 101.3, lel_pct: 0, neg_pressure_pa: -50, mkt_temp_c: 2.0, shock_peak_g: 0.4, clamped: true, sac_plate_ok: true, breather_ok: true, isolation_mohm: 52, decay_pa_min: 3.8, swl_rating_kg: 1200, cg_offset_x_mm: 0, cg_offset_z_mm: 0, earthing_ok: true, flight_pin_ok: true },
  { bay_index: 2, row: 1, col: 0, tier: 0, sku: 'COM-CMP-01', family: 'Compute', dry_mass_kg: 260, fluid_mass_kg: 0, height_u: 16, power_w: -1200, heat_kw: 2.8, coupler_tier: 3, is_fluid: false, is_baffled: true, is_hanging_carcass: false, is_sanitary: false, is_sewage: false, is_flammable: false, is_hazmat_bio: false, is_fire_pump: false, is_occupied: false, is_ash_vacuum: false, ash_temp_c: 20, ash_spray_on: true, is_cip_dirty: false, is_rf_emitter: true, rf_inhibited: false, is_exhaust_near: false, is_server_rack: true, cooling_damper_open: true, pressure_kpa: 101.3, lel_pct: 0, neg_pressure_pa: -50, mkt_temp_c: 2.0, shock_peak_g: 0.4, clamped: true, sac_plate_ok: true, breather_ok: true, isolation_mohm: 44, decay_pa_min: 5.0, swl_rating_kg: 1200, cg_offset_x_mm: 0, cg_offset_z_mm: 0, earthing_ok: true, flight_pin_ok: true },
  { bay_index: 3, row: 2, col: 1, tier: 0, sku: 'FIR-PMP-01', family: 'Emergency', dry_mass_kg: 380, fluid_mass_kg: 120, height_u: 14, power_w: -450, heat_kw: 0.4, coupler_tier: 2, is_fluid: true, is_baffled: true, is_hanging_carcass: false, is_sanitary: false, is_sewage: false, is_flammable: false, is_hazmat_bio: false, is_fire_pump: true, is_occupied: false, is_ash_vacuum: false, ash_temp_c: 20, ash_spray_on: true, is_cip_dirty: false, is_rf_emitter: false, rf_inhibited: true, is_exhaust_near: false, is_server_rack: false, cooling_damper_open: true, pressure_kpa: 101.3, lel_pct: 0, neg_pressure_pa: -50, mkt_temp_c: 2.0, shock_peak_g: 0.4, clamped: true, sac_plate_ok: true, breather_ok: true, isolation_mohm: 46, decay_pa_min: 4.1, swl_rating_kg: 1200, cg_offset_x_mm: 0, cg_offset_z_mm: 0, earthing_ok: true, flight_pin_ok: true },
];

const HOST_MODEL_MAP = {
  'HST-MAR-TRW': 'host-trawler',
  'HST-MAR-BRG': 'host-barge',
  'HST-AGR-SLD': 'host-tractor-sled',
  'HST-CLN-ABT': 'host-abattoir-bay',
  'HST-SEA-ISO': 'host-iso-liner',
  'HST-AIR-ULD': 'host-air-uld',
  'HST-AIR-HEL': 'host-helicopter',
  'HST-RAL-FLR': 'host-rail-flatwagon',
  'HST-MOB-DLY': 'host-dolly',
  'HST-MOB-DRN': 'host-ugv-tracked',
};
const BIOME_MODEL_MAP = {
  alpine: 'env-biome-alpine',
  outback: 'env-biome-outback',
  archipelago: 'env-biome-archipelago',
};
window.__SPINE_SLICE_SCENE__ = { hostModelId: null, biomeModelId: null };

function updateSceneModels(hostId, biomeId) {
  window.__SPINE_SLICE_SCENE__ = {
    hostModelId: HOST_MODEL_MAP[hostId] || null,
    biomeModelId: BIOME_MODEL_MAP[biomeId] || null,
  };
  window.__SANDBOX_API__?.pushInstances?.();
}

function mapRackToVehicleId(rackId) {
  const map = {
    'RACK-N45': 'VEH-N45-URB',
    'RACK-N80-S': 'VEH-N80-4X4',
    'RACK-F140-M': 'VEH-F140-VOC',
    'RACK-F240-L': 'VEH-F240-ISO',
    'RACK-FY320-XL': 'VEH-FY320-8X4',
    'VEH-EV800-NXT': 'VEH-EV800-NXT',
  };
  return map[rackId] || 'VEH-N80-4X4';
}

function syncFromSandbox(rack, bays, crown, skuMap) {
  if (!sim || !rack) return;
  sim.set_vehicle(mapRackToVehicleId(rack.id));
  const nextSlots = [];
  let idx = 0;
  for (const [bayId, entry] of Object.entries(bays || {})) {
    if (!entry || !entry.sku) continue;
    const m = /^B(\d+)-([LR])$/.exec(bayId);
    const row = m ? Math.max(0, Number(m[1]) - 1) : Math.floor(idx / 2);
    const col = m ? (m[2] === 'R' ? 1 : 0) : (idx % 2);
    const rec = skuMap?.get?.(entry.sku) || {};
    const dry = Number(rec.dryMassKg || rec.massKg || 320);
    const skuU = String(entry.sku).toUpperCase();
    const isFluid = skuU.includes('TNK-') || skuU.includes('WTR-') || skuU.includes('SEW') || skuU.includes('VAC');
    const isFirePump = skuU.includes('FIR-PMP');
    const isSewage = skuU.includes('SEW') || skuU.includes('VAC');
    const isSanitary = skuU.includes('CLD-') || skuU.includes('MED-') || skuU.includes('CDS');
    const isFlam = skuU.includes('FUE-') || skuU.includes('GAS-');
    const isServer = skuU.includes('COM-CMP');
    const isRf = skuU.includes('COM-SAT') || skuU.includes('COM-CMP');
    const powerW = skuU.includes('PWR-BAT') ? 3600 : skuU.includes('PWR-APU') ? 4500 : -Number(rec.powerDrawW || 350);
    nextSlots.push({
      bay_index: idx++, row, col, tier: 0,
      sku: entry.sku,
      family: rec.family || 'Modular',
      dry_mass_kg: dry,
      fluid_mass_kg: isFluid ? 180 : 0,
      height_u: Number(rec.heightU || 14),
      power_w: powerW,
      heat_kw: isServer ? 2.4 : skuU.includes('PWR-APU') ? 3.2 : 0.0,
      coupler_tier: Number(String(rec.couplerTier || 'U1').replace(/\D/g, '')) || 1,
      is_fluid: isFluid, is_baffled: true, is_hanging_carcass: skuU.includes('ABT'),
      is_sanitary: isSanitary, is_sewage: isSewage, is_flammable: isFlam,
      is_hazmat_bio: skuU.includes('VOL-BIO'), is_fire_pump: isFirePump,
      is_occupied: false, is_ash_vacuum: false, ash_temp_c: 20, ash_spray_on: true,
      is_cip_dirty: false, is_rf_emitter: isRf, rf_inhibited: !isRf ? true : false,
      is_exhaust_near: false, is_server_rack: isServer, cooling_damper_open: true,
      pressure_kpa: 101.3, lel_pct: 0, neg_pressure_pa: -50, mkt_temp_c: 2.0,
      shock_peak_g: 0.4, clamped: true, sac_plate_ok: true, breather_ok: true,
      isolation_mohm: 48, decay_pa_min: 4.5, swl_rating_kg: 1200,
      cg_offset_x_mm: 0, cg_offset_z_mm: 0, earthing_ok: true, flight_pin_ok: true,
    });
  }
  simSlots = nextSlots;
  sim.set_slots_json(JSON.stringify(simSlots));
  renderRulesPanel();
}

let sim = null;
let audio = new SpineAudioSynth();
let mesh = null;
let currentMode = 'twin';
let currentCam = 'orbit';
let simSlots = JSON.parse(JSON.stringify(DEFAULT_SLOTS));
let lastTelem = null;

function $(id) { return document.getElementById(id); }

function toast(msg) {
  const el = $('hud-toast');
  if (el) el.textContent = msg;
}

function renderOrthoOverlay(t) {
  const ov = $('ss-ortho-overlay');
  if (!ov) return;
  if (currentCam !== 'ortho' && currentCam !== 'uav') {
    ov.style.display = 'none';
    return;
  }
  ov.style.display = 'flex';
  const srt = t.srt_g || 0.48;
  const srtCol = srt < 0.28 ? '#ef4444' : srt < 0.35 ? '#f59e0b' : '#22c55e';
  const cgX = Math.max(-55, Math.min(55, (t.cg_x_m || 0) * 65));
  const cgZ = Math.max(-45, Math.min(45, (t.cg_z_m || 0) * 28));
  if (currentCam === 'uav') {
    ov.innerHTML = `<div class="ss-overlay-card">
      <strong>UAV Tactical Logistics Map (${t.biome_id.toUpperCase()} • ${t.weather})</strong>
      <svg viewBox="0 0 360 190" width="100%" style="background:#08121c;border-radius:6px;margin-top:6px;">
        <path d="M20,150 Q110,40 200,110 T340,45" fill="none" stroke="#38bdf8" stroke-width="2" stroke-dasharray="6,4"/>
        <circle cx="${180 + (t.x || 0) * 3}" cy="${95 + (t.z || 0) * 3}" r="7" fill="#f59e0b" stroke="#fff" stroke-width="2"/>
        <text x="16" y="20" fill="#7dd3fc" font-size="10" font-family="monospace">Host: ${t.host_id} | Vehicle: ${t.vehicle_id} | Speed: ${(t.speed_ms * 3.6).toFixed(1)} km/h</text>
        <text x="16" y="178" fill="#86efac" font-size="10" font-family="monospace">POS (${t.x.toFixed(1)}, ${t.z.toFixed(1)}) m | Balance: $${t.balance_aud.toLocaleString()} AUD | SDG: ${t.sdg_credits}</text>
      </svg>
    </div>`;
    return;
  }
  ov.innerHTML = `<div class="ss-overlay-card">
    <strong>Orthographic Spine &amp; Stability Triangle Overlay</strong>
    <svg viewBox="0 0 420 190" width="100%" style="background:#08121c;border-radius:6px;margin-top:6px;">
      <polygon points="110,30 40,160 180,160" fill="rgba(34,197,94,0.12)" stroke="${srtCol}" stroke-width="2"/>
      <circle cx="${110 + cgX}" cy="${115 - cgZ}" r="7" fill="${srtCol}" stroke="#fff" stroke-width="1.5"/>
      <text x="110" y="18" text-anchor="middle" fill="${srtCol}" font-size="10" font-family="monospace">SRT ${srt.toFixed(3)} g | Roll ${t.roll_deg.toFixed(1)}°</text>
      <rect x="210" y="30" width="190" height="58" rx="6" fill="#0f2136" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="305" y="52" text-anchor="middle" fill="#e0f2fe" font-size="11" font-family="monospace">48 V DC Nodal Bus</text>
      <text x="305" y="72" text-anchor="middle" fill="#7dd3fc" font-size="11" font-family="monospace">${t.bus_voltage_v.toFixed(1)} V | SoC ${t.battery_soc_pct.toFixed(0)}% | I²R ${t.bus_loss_w.toFixed(1)} W</text>
      <rect x="210" y="102" width="190" height="58" rx="6" fill="#231622" stroke="#f59e0b" stroke-width="1.5"/>
      <text x="305" y="124" text-anchor="middle" fill="#fef3c7" font-size="11" font-family="monospace">Hydronic 65–90 °C Loop</text>
      <text x="305" y="144" text-anchor="middle" fill="#fcd34d" font-size="11" font-family="monospace">${t.hydronic_temp_c.toFixed(1)} °C | Q̇ ${t.hydronic_q_kw.toFixed(2)} kW | Dust ${(t.dust_level*100).toFixed(0)}%</text>
    </svg>
  </div>`;
}

function renderRulesPanel() {
  const el = $('ss-rules-list');
  if (!el || !sim) return;
  const rules = JSON.parse(sim.get_rules_json());
  const pass = rules.filter((r) => r.status === 'PASS').length;
  const warn = rules.filter((r) => r.status === 'WARN').length;
  const fail = rules.filter((r) => r.status === 'FAIL').length;
  const pill = $('hud-gate-pill');
  if (pill) {
    pill.textContent = fail > 0 ? `Rules A–AJ: ${fail} FAIL` : warn > 0 ? `Rules A–AJ: ${warn} WARN` : `Rules A–AJ: ${pass} PASS`;
    pill.className = 'hud-pill ' + (fail > 0 ? 'bad' : warn > 0 ? 'warn' : 'ok');
  }
  const summary = $('ss-rules-summary');
  if (summary) summary.textContent = `${pass} PASS · ${warn} WARN · ${fail} FAIL`;
  el.innerHTML = rules
    .sort((a, b) => (a.status === 'FAIL' ? -2 : a.status === 'WARN' ? -1 : 0) - (b.status === 'FAIL' ? -2 : b.status === 'WARN' ? -1 : 0))
    .slice(0, 36)
    .map((r) => `<div class="ss-rule-row ${r.status.toLowerCase()}" title="${r.remediation}">
      <span class="ss-rule-code">${r.code}</span>
      <span class="ss-rule-name">${r.name}</span>
      <span class="ss-rule-st">${r.status}</span>
    </div>`).join('');
}

function renderSimMetrics(t) {
  const box = $('ss-sim-metrics');
  if (!box) return;
  box.innerHTML = `
    <div class="ss-mini-grid">
      <div><span>GVM / Steer</span><strong>${t.total_mass_kg.toFixed(0)} kg · ${t.steer_pct.toFixed(1)}%</strong></div>
      <div><span>SRT / Twist</span><strong>${t.srt_g.toFixed(3)} g · ${t.twist_deg.toFixed(1)}°</strong></div>
      <div><span>48V Bus</span><strong>${t.bus_voltage_v.toFixed(1)} V · ${t.battery_soc_pct.toFixed(0)}%</strong></div>
      <div><span>Hydronic</span><strong>${t.hydronic_temp_c.toFixed(1)} °C · ${t.hydronic_q_kw.toFixed(2)} kW</strong></div>
      <div><span>Pressure / Swell</span><strong>${t.ambient_pressure_kpa.toFixed(0)} kPa · ${t.wave_roll_deg.toFixed(0)}°</strong></div>
      <div><span>Slosh / Sway</span><strong>${t.slosh_deg.toFixed(1)}° · ${t.sling_sway_mm.toFixed(0)} mm</strong></div>
      <div><span>Dust / Anode</span><strong>${(t.dust_level * 100).toFixed(0)}% · ${t.zinc_anode_pct.toFixed(0)}%</strong></div>
      <div><span>Balance / SDG</span><strong>$${Math.round(t.balance_aud).toLocaleString()} · ${t.sdg_credits}</strong></div>
    </div>
    <div style="font-size:0.66rem;color:#8aa3ba;margin-top:4px;">Loan Rate: ${t.loan_rate_pct.toFixed(2)}% • NQuin48s: ${t.nquin_count} • ${t.bogged ? 'BOGGED/BOUND' : t.active_status}</div>
  `;
}

function renderMissions12() {
  const host = $('ss-missions-12');
  if (!host || !sim) return;
  const econ = JSON.parse(sim.get_economy_json());
  host.innerHTML = MISSIONS_12.map((m) => {
    const done = econ.completed_missions.includes(m.id);
    return `<div class="ss-mission-card ${done ? 'done' : ''}">
      <div class="ss-mission-head"><strong>${m.id}: ${m.title}</strong><span>${done ? 'DONE' : `+$${m.base.toLocaleString()}`}</span></div>
      <div style="font-size:0.66rem;color:#7dd3fc;">${m.kind} · ${m.route}</div>
      <div style="font-size:0.66rem;color:#94a3b8;margin:2px 0 4px;">${m.desc}</div>
      <div style="display:flex;gap:4px;">
        <button type="button" class="hud-btn" data-load-mission="${m.id}">Load</button>
        <button type="button" class="hud-btn" data-settle-mission="${m.id}">Complete &amp; Settle</button>
      </div>
    </div>`;
  }).join('');
  host.querySelectorAll('[data-load-mission]').forEach((b) => {
    b.onclick = () => {
      const m = MISSIONS_12.find((x) => x.id === b.dataset.loadMission);
      if (!m) return;
      sim.set_vehicle(m.veh);
      sim.set_host(m.host);
      sim.set_biome(m.biome);
      const selHost = $('ss-host-select');
      const selBiome = $('ss-biome-select');
      if (selHost) selHost.value = m.host;
      if (selBiome) selBiome.value = m.biome;
      updateSceneModels(m.host, m.biome);
      const vehToRack = { 'VEH-N45-URB': 'RACK-N45', 'VEH-N80-4X4': 'RACK-N80-S', 'VEH-F140-VOC': 'RACK-F140-M', 'VEH-F240-ISO': 'RACK-F240-L', 'VEH-FY320-8X4': 'RACK-FY320-XL', 'VEH-EV800-NXT': 'VEH-EV800-NXT' };
      window.__SANDBOX_API__?.selectRackById?.(vehToRack[m.veh] || m.veh);
      audio.playContactor();
      toast(`Loaded ${m.id}: ${m.title} (${m.veh} / ${m.host} / ${m.biome}).`);
      renderRulesPanel();
    };
  });
  host.querySelectorAll('[data-settle-mission]').forEach((b) => {
    b.onclick = async () => {
      const m = MISSIONS_12.find((x) => x.id === b.dataset.settleMission);
      if (!m) return;
      const r = JSON.parse(sim.settle_mission_json(m.id, m.base, m.sla, m.sdg, 420, 180, 260, 0, m.credits));
      audio.playSuccess();
      toast(`Settled ${m.id}: Net +$${Math.round(r.net_payout_aud).toLocaleString()} AUD & +${m.credits} SDG credits!`);
      await saveCampaignState(JSON.parse(sim.get_economy_json()));
      await saveNQuinLedger(sim.export_nquin_ledger_bytes());
      renderMissions12();
      renderRulesPanel();
    };
  });
}

function renderOpsPanel() {
  const host = $('ss-ops-upgrades');
  if (!host || !sim) return;
  const econ = JSON.parse(sim.get_economy_json());
  host.innerHTML = UPGRADES.map((u) => {
    const owned = econ.upgrades.includes(u.id);
    return `<div style="display:flex;justify-content:space-between;align-items:center;font-size:0.7rem;padding:4px 6px;background:#0b1420;border:1px solid #243952;border-radius:6px;">
      <span><strong>${u.id}</strong> ${u.label}</span>
      <button type="button" class="hud-btn" data-buy-upg="${u.id}" data-cost="${u.cost}" ${owned ? 'disabled' : ''}>${owned ? 'Owned' : `$${(u.cost/1000).toFixed(0)}k`}</button>
    </div>`;
  }).join('');
  host.querySelectorAll('[data-buy-upg]').forEach((b) => {
    b.onclick = () => {
      const ok = sim.buy_upgrade(b.dataset.buyUpg, Number(b.dataset.cost));
      toast(ok ? `Installed ${b.dataset.buyUpg}!` : `Insufficient AUD or already owned.`);
      if (ok) audio.playSuccess();
      renderOpsPanel();
    };
  });
}

function wireControls() {
  // Top strip selectors
  const selHost = $('ss-host-select');
  if (selHost) {
    const hosts = JSON.parse(sim.get_hosts_json());
    selHost.innerHTML = hosts.map((h) => `<option value="${h.id}">${h.id} — ${h.label}</option>`).join('');
    selHost.value = 'HST-DEP-ASR';
    selHost.onchange = () => {
      sim.set_host(selHost.value);
      updateSceneModels(selHost.value, $('ss-biome-select')?.value || 'coastal');
      audio.playContactor();
      renderRulesPanel();
      toast(`Active intermodal host: ${selHost.value}`);
    };
  }
  const selBiome = $('ss-biome-select');
  if (selBiome) {
    selBiome.onchange = () => {
      sim.set_biome(selBiome.value);
      updateSceneModels($('ss-host-select')?.value || 'HST-DEP-ASR', selBiome.value);
      renderRulesPanel();
      toast(`Biome: ${selBiome.value}`);
    };
  }
  const selWeather = $('ss-weather-select');
  if (selWeather) {
    selWeather.onchange = () => sim.set_weather(selWeather.value);
  }
  const btnMode = $('ss-mode-toggle');
  if (btnMode) {
    btnMode.onclick = () => {
      currentMode = currentMode === 'twin' ? 'campaign' : 'twin';
      btnMode.textContent = currentMode === 'twin' ? 'Mode: Digital Twin' : 'Mode: Campaign';
      audio.playContactor();
    };
  }
  const btnAssist = $('ss-assist-toggle');
  if (btnAssist) {
    btnAssist.onclick = () => {
      const next = btnAssist.dataset.assist === 'engineering' ? 'assisted' : 'engineering';
      btnAssist.dataset.assist = next;
      btnAssist.textContent = next === 'engineering' ? 'Full Engineering' : 'Assisted';
      sim.set_assist_mode(next);
    };
  }
  const btnAudio = $('ss-audio-toggle');
  if (btnAudio) {
    btnAudio.onclick = () => {
      audio.unlock();
      audio.setMuted(!btnAudio.classList.contains('is-muted') ? true : false);
      btnAudio.classList.toggle('is-muted');
      btnAudio.textContent = btnAudio.classList.contains('is-muted') ? 'Audio: Off' : 'Audio: On';
    };
  }
  const btnCvd = $('ss-cvd-toggle');
  if (btnCvd) {
    btnCvd.onclick = () => {
      document.body.classList.toggle('ss-cvd-safe');
      btnCvd.classList.toggle('is-active');
    };
  }
  const btnText = $('ss-text-scale');
  if (btnText) {
    btnText.onclick = () => {
      document.body.classList.toggle('ss-large-text');
      btnText.classList.toggle('is-active');
    };
  }

  // Camera modes (all 5)
  document.querySelectorAll('[data-cam-mode]').forEach((b) => {
    b.addEventListener('click', () => {
      currentCam = b.dataset.camMode;
      if (lastTelem) renderOrthoOverlay(lastTelem);
    });
  });

  // Servicing buttons
  document.querySelectorAll('[data-service-action]').forEach((b) => {
    b.onclick = () => {
      audio.unlock();
      const msg = sim.perform_service_action(b.dataset.serviceAction);
      audio.playClampLock();
      toast(msg);
      renderRulesPanel();
    };
  });

  // Driving helpers
  const diffChk = $('ss-diff-lock');
  const tyreRng = $('ss-tyre-kpa');
  const updateHelpers = () => {
    const kpa = Number(tyreRng?.value || 320);
    if ($('ss-tyre-val')) $('ss-tyre-val').textContent = `${kpa} kPa`;
    sim.set_driving_helpers(!!diffChk?.checked, kpa);
  };
  if (diffChk) diffChk.onchange = updateHelpers;
  if (tyreRng) tyreRng.oninput = updateHelpers;

  // A* Puzzle-Deck Cycler
  const btnCycler = $('ss-run-cycler');
  if (btnCycler) {
    btnCycler.onclick = () => {
      audio.unlock();
      const plan = JSON.parse(sim.run_cycler_json());
      audio.playClampLock();
      const out = $('ss-cycler-out');
      if (out) out.textContent = `${plan.note} (${plan.moves.length} moves)`;
      toast(`A* Cycler: ${plan.note}`);
    };
  }

  // 5-profile inspection checkpoint modal
  const btnInspect = $('ss-open-inspect');
  if (btnInspect) {
    btnInspect.onclick = () => openInspectionModal(sim, 'Profile-OPS');
  }

  // Inject custom SKU trigger & V2V Convoy share
  const btnShareV2v = $('ss-v2v-share');
  if (btnShareV2v) {
    btnShareV2v.onclick = () => {
      if (!mesh) return;
      mesh.shareResource('48V DC', 2500);
      toast(`Broadcasted 2.5 kW 48 V DC offer to V2V Convoy Mesh (${mesh.peerId}).`);
    };
  }

  // Save campaign button
  const btnSave = $('ss-save-campaign');
  if (btnSave) {
    btnSave.onclick = async () => {
      const backend = await saveCampaignState(JSON.parse(sim.get_economy_json()));
      await saveNQuinLedger(sim.export_nquin_ledger_bytes());
      toast(`Campaign & NQuin48 ledger saved to ${backend}.`);
    };
  }
}

async function bootBridge() {
  await initSim();
  sim = new SpineSliceSim();
  sim.set_slots_json(JSON.stringify(simSlots));

  // Restore saved campaign/custom SKUs cleanly
  const saved = await loadCampaignState();
  if (saved && saved.sdg_credits) {
    toast(`Restored local campaign (${saved.sdg_credits} SDG credits).`);
  }
  const customs = await listCustomSkus();
  const customHost = $('ss-custom-skus');
  if (customHost) {
    customHost.innerHTML = customs.length
      ? customs.map((c) => `<div style="font-size:0.68rem;color:#86efac;">• ${c.sku} (${c.total_mass_kg.toFixed(0)} kg, ${c.height_u}U)</div>`).join('')
      : '<div style="font-size:0.68rem;color:#8aa3ba;">No custom SKUs yet — certify one in <a href="workbench.html" style="color:#7dd3fc;">Workbench</a>.</div>';
  }

  mesh = new ConvoyMesh(
    (peers) => {
      const el = $('ss-v2v-peers');
      if (el) el.textContent = peers.length ? `${peers.length} peer(s): ${peers.map((p) => p.peerId).join(', ')}` : `Solo (${mesh.peerId}) — open another tab to test V2V mesh`;
    },
    (offer) => toast(`V2V Offer from ${offer.peerId}: ${offer.amount} W ${offer.kind}`),
  );
  const peerEl = $('ss-v2v-peers');
  if (peerEl) peerEl.textContent = `Solo (${mesh.peerId}) — open another tab to test V2V mesh`;

  wireControls();
  renderRulesPanel();
  renderMissions12();
  renderOpsPanel();

  // Fixed-rate simulation pump (keys mirror driving inputs)
  const keys = new Set();
  window.addEventListener('keydown', (e) => { keys.add(e.code); audio.unlock(); });
  window.addEventListener('keyup', (e) => keys.delete(e.code));

  let frame = 0;
  setInterval(() => {
    const thr = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
    const str = (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0) - (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0);
    const brk = keys.has('Space') ? 1 : 0;
    const raw = sim.step(thr, str, brk, 1 / 30);
    lastTelem = JSON.parse(raw);
    audio.updatePowertrain(lastTelem.speed_ms, lastTelem.vehicle_id === 'VEH-EV800-NXT');
    mesh.broadcastState(lastTelem);
    frame++;
    if (frame % 6 === 0) {
      renderSimMetrics(lastTelem);
      renderRulesPanel();
      renderOrthoOverlay(lastTelem);
    }
  }, 33);

  // Sync left tab click for new 4th Ops tab cleanly
  const tabs = document.querySelectorAll('[data-left-tab]');
  tabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      const id = tab.dataset.leftTab;
      document.querySelectorAll('[data-left-pane]').forEach((p) => {
        p.style.display = p.dataset.leftPane === id ? 'flex' : 'none';
      });
    });
  });

  // Expose handle for quick QA & debugging
  window.__SPINE_SLICE__ = { sim, getTelemetry: () => lastTelem, syncFromSandbox };
}

bootBridge().catch((e) => {
  console.error('SPINE & SLICE bridge init failed:', e);
});
