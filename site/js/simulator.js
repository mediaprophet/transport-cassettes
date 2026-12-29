/* Live VibeScript WASM Financial & Pre-Purchase Break-Even Simulator
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */
import { loadVibe, fmtAud, fmtNum, escHtml } from './app.js';

// Verified constants from Executive Inputs & Break-Even Matrix Excel model (AUD, Dec 2026 ATO rules)
const TRACKS = {
  trackB: {
    label: 'Track B — Turnkey Co-Manufacturing JV (Recommended)',
    grossCap: 4300000,
    rdtiRefund: 1035300,
    crcpGrant: 0,
    overhead18m: 780000,
    rackCm: 16320,
    podCm: 6880,
    spareCm: 600,
    telemMarginPerPod: 147.58,
  },
  trackC: {
    label: 'Track C — Full In-House Scale Facility',
    grossCap: 5600000,
    rdtiRefund: 1340000,
    crcpGrant: 0,
    overhead18m: 950000,
    rackCm: 16320,
    podCm: 6880,
    spareCm: 600,
    telemMarginPerPod: 147.58,
  },
  trackCPlus: {
    label: 'Track C+ — Full Scale + $750k CRC-P Grant',
    grossCap: 5600000,
    rdtiRefund: 1013750,
    crcpGrant: 750000,
    overhead18m: 950000,
    rackCm: 16320,
    podCm: 6880,
    spareCm: 600,
    telemMarginPerPod: 147.58,
  },
  trackA: {
    label: 'Track A — Pure Asset-Light IP Steward',
    grossCap: 3100000,
    rdtiRefund: 1035300,
    crcpGrant: 0,
    overhead18m: 480000,
    rackCm: 3570,
    podCm: 612,
    spareCm: 194,
    telemMarginPerPod: 429,
  },
};

function renderChart(container, points, currentTrucks) {
  const W = 680;
  const H = 250;
  const padL = 74;
  const padR = 20;
  const padT = 20;
  const padB = 34;
  const minY = Math.min(...points.map((p) => p.surplus), -4500000);
  const maxY = Math.max(...points.map((p) => p.surplus), 1000000);
  const range = maxY - minY || 1;
  const xPos = (i) => padL + (i / (points.length - 1)) * (W - padL - padR);
  const yPos = (v) => padT + ((maxY - v) / range) * (H - padT - padB);
  const zeroY = yPos(0);

  const barW = Math.max(18, ((W - padL - padR) / points.length) * 0.62);
  const bars = points.map((p, i) => {
    const x = xPos(i) - barW / 2;
    const yTop = p.surplus >= 0 ? yPos(p.surplus) : zeroY;
    const h = Math.max(2, Math.abs(yPos(p.surplus) - zeroY));
    const isSel = p.trucks === currentTrucks;
    const fill = p.surplus >= 0 ? (isSel ? '#14532d' : '#1f6f50') : (isSel ? '#991b1b' : '#c44536');
    return `
      <rect x="${x.toFixed(1)}" y="${yTop.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${fill}" opacity="${isSel ? 1 : 0.85}" />
      <text x="${xPos(i).toFixed(1)}" y="${H - 12}" text-anchor="middle" font-size="11" font-family="ui-monospace, monospace" fill="#435666">${p.trucks}</text>
    `;
  }).join('');

  const ticks = [minY, 0, maxY].map((t) => {
    const y = yPos(t);
    const lbl = `${t < 0 ? '-' : ''}$${(Math.abs(t) / 1e6).toFixed(1)}M`;
    return `
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="${t === 0 ? '#10202e' : '#dbe3e8'}" stroke-width="${t === 0 ? 1.5 : 1}" ${t === 0 ? '' : 'stroke-dasharray="4 4"'} />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10.5" font-family="ui-monospace, monospace" fill="#435666">${lbl}</text>
    `;
  }).join('');

  container.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Pre-purchased fleet net cash surplus bar chart">
      ${ticks}
      ${bars}
      <text x="${W / 2}" y="${H - 0}" text-anchor="middle" font-size="10" fill="#5a6c79">Pre-Ordered Fleet Size (Trucks)</text>
    </svg>`;
}

async function initSimulator() {
  const root = document.getElementById('econ-simulator');
  if (!root) return;

  const trackEl = document.getElementById('sim-track');
  const podsEl = document.getElementById('sim-pods');
  const trucksEl = document.getElementById('sim-trucks');
  const rdtiEl = document.getElementById('sim-rdti');
  const vibeSrcEl = document.getElementById('sim-vibe-expr');
  const vibeBadge = document.getElementById('sim-vibe-badge');
  const chartEl = document.getElementById('sim-chart');

  let vibe = null;
  try {
    vibe = await loadVibe();
    vibeBadge.className = 'badge badge-green';
    vibeBadge.textContent = 'VibeScript WASM active (CompiledCell)';
  } catch (err) {
    vibeBadge.className = 'badge badge-red';
    vibeBadge.textContent = `VibeScript unavailable: ${err.message}`;
  }

  function evalVibeFormula(expr, fallback) {
    if (!vibe) return fallback;
    const cell = vibe.CompiledCell.compile(expr);
    try {
      const res = cell.run();
      if (res instanceof Map && res.get('ok')) return Number(res.get('value'));
      if (res?.ok) return Number(res.value);
      return fallback;
    } finally {
      cell.free();
    }
  }

  function update() {
    const t = TRACKS[trackEl.value];
    const pods = Number(podsEl.value);
    const trucks = Number(trucksEl.value);
    const useRdti = rdtiEl.checked;

    document.getElementById('sim-pods-val').textContent = `${pods} pods/truck`;
    document.getElementById('sim-trucks-val').textContent = `${trucks} trucks`;

    const netCap = Math.round(t.grossCap - (useRdti ? t.rdtiRefund : 0) - t.crcpGrant + t.overhead18m);
    const cmPerTruck = Math.round(t.rackCm + pods * t.podCm + t.spareCm + pods * t.telemMarginPerPod);
    const expr = `= ${trucks} * ${cmPerTruck} - ${netCap}`;
    const fallback = trucks * cmPerTruck - netCap;
    const surplus = evalVibeFormula(expr, fallback);
    const beTrucks = Math.ceil(netCap / cmPerTruck);
    const modRev = trucks * (48000 + pods * 21500 + 1500);

    document.getElementById('sim-cm').textContent = fmtAud(cmPerTruck);
    document.getElementById('sim-cap').textContent = fmtAud(netCap);
    document.getElementById('sim-be').textContent = `${fmtNum(beTrucks)} trucks`;
    document.getElementById('sim-rev').textContent = fmtAud(modRev);
    const surpEl = document.getElementById('sim-surplus');
    surpEl.textContent = fmtAud(surplus);
    surpEl.style.color = surplus >= 0 ? 'var(--green)' : 'var(--red)';
    vibeSrcEl.textContent = `${expr}   =>   ${surplus}`;

    const fleetSteps = [10, 25, 35, 47, 75, 100, 125, 150, 200, 250];
    if (!fleetSteps.includes(trucks)) fleetSteps.push(trucks);
    fleetSteps.sort((a, b) => a - b);
    const pts = fleetSteps.map((n) => ({ trucks: n, surplus: n * cmPerTruck - netCap }));
    renderChart(chartEl, pts, trucks);
  }

  [trackEl, podsEl, trucksEl, rdtiEl].forEach((el) => el.addEventListener('input', update));
  trackEl.addEventListener('change', update);
  rdtiEl.addEventListener('change', update);
  update();
}

// Reconciled Year 0 to Year 10 post-tax free cash flows (AUD, Track B -> Open Licensing)
const NPV_CFS = {
  cons: [-3250000.0, 1830559.98, 1291427.90, 1747675.98, 3985682.27, 6926551.60, 9995240.80, 13361245.36, 17016271.06, 20206578.94, 20151916.60],
  base: [-3250000.0, 2540760.55, 3063632.94, 5564786.51, 10610539.52, 17198687.45, 24121071.92, 29629693.21, 37393620.62, 44957272.55, 51755223.95],
  sdg: [-3250000.0, 2942671.51, 4591354.45, 9571622.09, 18688285.38, 29423182.22, 43367871.97, 59352799.31, 76808195.17, 94678701.24, 111922742.44],
};

function calcNpv(rate, cf) {
  return cf.reduce((sum, c, t) => sum + c / ((1 + rate) ** t), 0);
}

function calcPvTv(rate, cf, g = 0.025) {
  const tvY10 = (cf[cf.length - 1] * (1 + g)) / (rate - g);
  return tvY10 / ((1 + rate) ** 10);
}

function renderStageGateChart(container, stages) {
  const W = 680;
  const H = 240;
  const padL = 78;
  const padR = 24;
  const padT = 26;
  const padB = 42;
  const maxVal = Math.max(...stages.map((s) => s.val), 1000000);
  const slotW = (W - padL - padR) / stages.length;
  const barW = Math.min(96, slotW * 0.62);
  const yPos = (v) => padT + ((maxVal - Math.max(0, v)) / maxVal) * (H - padT - padB);

  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const val = maxVal * f;
    const y = yPos(val);
    return `
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="${f === 0 ? '#10202e' : '#dbe3e8'}" stroke-width="${f === 0 ? 1.5 : 1}" ${f === 0 ? '' : 'stroke-dasharray="4 4"'} />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10.5" font-family="ui-monospace, monospace" fill="#435666">$${(val / 1e6).toFixed(0)}M</text>
    `;
  }).join('');

  const bars = stages.map((s, i) => {
    const cx = padL + i * slotW + slotW / 2;
    const x = cx - barW / 2;
    const y = yPos(s.val);
    const h = Math.max(3, yPos(0) - y);
    return `
      <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="4" fill="${s.color}" />
      <text x="${cx.toFixed(1)}" y="${(y - 6).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" font-family="ui-monospace, monospace" fill="#10202e">$${(s.val / 1e6).toFixed(2)}M</text>
      <text x="${cx.toFixed(1)}" y="${H - 22}" text-anchor="middle" font-size="11" font-weight="600" fill="#10202e">${escHtml(s.label)}</text>
      <text x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="9.5" font-family="ui-monospace, monospace" fill="#5a6c79">${escHtml(s.sub)}</text>
    `;
  }).join('');

  container.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Stage-Gate rNPV value inflection chart">${ticks}${bars}</svg>`;
}

function initRnpvExplorer() {
  const root = document.getElementById('rnpv-explorer');
  if (!root) return;

  const waccEl = document.getElementById('rnpv-wacc');
  const p0El = document.getElementById('rnpv-p0');
  const p1El = document.getElementById('rnpv-p1');
  const p2El = document.getElementById('rnpv-p2');
  const tvEl = document.getElementById('rnpv-tv');
  const chartEl = document.getElementById('rnpv-chart');

  function update() {
    const r = Number(waccEl.value) / 100;
    const p0 = Number(p0El.value) / 100;
    const p1 = Number(p1El.value) / 100;
    const p2 = Number(p2El.value) / 100;
    const useTv = tvEl.checked;
    const pLaunch = p0 * p1 * p2;

    document.getElementById('rnpv-wacc-val').textContent = `${(r * 100).toFixed(1)}%`;
    document.getElementById('rnpv-p0-val').textContent = `${Math.round(p0 * 100)}%`;
    document.getElementById('rnpv-p1-val').textContent = `${Math.round(p1 * 100)}%`;
    document.getElementById('rnpv-p2-val').textContent = `${Math.round(p2 * 100)}%`;

    const rdtiY1 = 965047.50;
    const pvOp = (cf) => {
      const pure = calcNpv(r, [0, ...cf.slice(1)]) - rdtiY1 / (1 + r);
      return useTv ? pure + calcPvTv(r, cf, 0.025) : pure;
    };

    const pvCons = pvOp(NPV_CFS.cons);
    const pvBase = pvOp(NPV_CFS.base);
    const pvSdg = pvOp(NPV_CFS.sdg);
    const blendedOp = 0.40 * pvCons + 0.45 * pvBase + 0.15 * pvSdg;

    const pvNetRdTotal = 3250000.0 - rdtiY1 / (1 + r);
    const cG0 = 350000.0;
    const cG2 = 450000.0 - 78300.0 / (1 + r);
    const cG1 = pvNetRdTotal - cG0 - cG2;

    const expRdPv = cG0 + p0 * cG1 + pLaunch * cG2;
    const day0 = pLaunch * blendedOp - expRdPv;
    const postG0 = (p1 * p2) * blendedOp - (cG1 + (p1 * p2) * cG2);
    const postG1 = p2 * (blendedOp - cG2);
    const postG2 = blendedOp - cG2;

    const baseNpvExec = calcNpv(r, NPV_CFS.base) + (useTv ? calcPvTv(r, NPV_CFS.base, 0.025) : 0);

    document.getElementById('rnpv-pl').textContent = `${(pLaunch * 100).toFixed(2)}%`;
    document.getElementById('rnpv-rd-pv').textContent = fmtAud(expRdPv);
    document.getElementById('rnpv-day0').textContent = fmtAud(day0);
    document.getElementById('rnpv-base-exec').textContent = fmtAud(baseNpvExec);
    document.getElementById('rnpv-g0-delta').textContent = `+$${((postG0 - day0) / 1e6).toFixed(2)}M`;
    document.getElementById('rnpv-g1-delta').textContent = `+$${((postG1 - postG0) / 1e6).toFixed(2)}M`;
    document.getElementById('rnpv-g2-delta').textContent = `+$${((postG2 - postG1) / 1e6).toFixed(2)}M`;

    renderStageGateChart(chartEl, [
      { label: 'Day 0 (Today)', sub: `${(pLaunch * 100).toFixed(1)}% prob`, val: day0, color: '#4f6b82' },
      { label: 'Post-Gate 0', sub: `${(p1 * p2 * 100).toFixed(1)}% rem`, val: postG0, color: '#1d5d9b' },
      { label: 'Post-Gate 1', sub: `${(p2 * 100).toFixed(0)}% rem`, val: postG1, color: '#d97706' },
      { label: 'Post-Gate 2', sub: 'Launched (100%)', val: postG2, color: '#1f6f50' },
    ]);
  }

  [waccEl, p0El, p1El, p2El, tvEl].forEach((el) => el.addEventListener('input', update));
  tvEl.addEventListener('change', update);
  update();
}

initSimulator();
initRnpvExplorer();
