/* Interactive 3x2 Modular Bay Configurator
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */
import { escHtml, fmtNum } from './app.js';

const CATALOG = [
  {
    sku: 'EMPTY',
    name: 'Empty Bay (Option Value)',
    family: 'empty',
    u: 0,
    dryKg: 0,
    wetKg: 0,
    watts: 0,
    coupler: 'None',
    sdg: 'Reserved',
    env: '—',
  },
  {
    sku: 'SDG-WTR-ATM',
    name: 'Atmospheric Water Gen / PFAS Skid',
    family: 'sdg',
    u: 20,
    dryKg: 215,
    wetKg: 560,
    watts: 1800,
    coupler: 'TierU2_SanitaryThermalWet',
    sdg: 'SDG-6 Clean Water',
    env: 'ClassB',
  },
  {
    sku: 'FIR-PMP-01',
    name: '48V Bushfire Pump & Foam Pod',
    family: 'fir',
    u: 18,
    dryKg: 260,
    wetKg: 820,
    watts: 2400,
    coupler: 'TierU3_HighFlowProcess',
    sdg: 'SDG-13 Climate Action',
    env: 'ClassA',
  },
  {
    sku: 'CLD-HRT-01',
    name: 'Point-of-Harvest Cold-Chain Reefer',
    family: 'sdg',
    u: 22,
    dryKg: 290,
    wetKg: 740,
    watts: 1200,
    coupler: 'TierU1_DryPowerData',
    sdg: 'SDG-2 Zero Hunger',
    env: 'ClassB',
  },
  {
    sku: 'CMP-CDS-STN',
    name: 'Brigade 10c CDS Recycling Pod',
    family: 'sdg',
    u: 18,
    dryKg: 185,
    wetKg: 420,
    watts: 450,
    coupler: 'TierU1_DryPowerData',
    sdg: 'SDG-12 Circularity',
    env: 'ClassB',
  },
  {
    sku: 'PWR-BAT-01',
    name: '16S LiFePO4 48V Micro-Grid Plinth',
    family: 'pwr',
    u: 10,
    dryKg: 240,
    wetKg: 240,
    watts: 0,
    coupler: 'TierU1_DryPowerData',
    sdg: 'SDG-7 Clean Energy',
    env: 'ClassA',
  },
  {
    sku: 'MED-POD-01',
    name: 'Mobile Outreach Clinical & Vaccine Pod',
    family: 'pwr',
    u: 24,
    dryKg: 310,
    wetKg: 460,
    watts: 1500,
    coupler: 'TierU2_SanitaryThermalWet',
    sdg: 'SDG-3 Health',
    env: 'ClassAPlus',
  },
  {
    sku: 'WRK-TLS-01',
    name: 'Municipal Civil Workshop Bay',
    family: 'pwr',
    u: 16,
    dryKg: 195,
    wetKg: 390,
    watts: 900,
    coupler: 'TierU1_DryPowerData',
    sdg: 'SDG-9 Infrastructure',
    env: 'ClassB',
  },
  {
    sku: 'SDG-COM-MSH',
    name: 'Open-RAN & HaLow Disaster Comms Pod',
    family: 'sdg',
    u: 14,
    dryKg: 160,
    wetKg: 160,
    watts: 650,
    coupler: 'TierU1_DryPowerData',
    sdg: 'SDG-9 Connectivity',
    env: 'ClassAPlus',
  },
];

// Longitudinal positions (mm from deck centre) and transverse positions (mm from spine centre)
const BAYS = [
  { id: 'B1-L', row: 'L', xMm: -1070, zMm: -570 },
  { id: 'B2-L', row: 'L', xMm: 0, zMm: -570 },
  { id: 'B3-L', row: 'L', xMm: 1070, zMm: -570 },
  { id: 'B1-R', row: 'R', xMm: -1070, zMm: 570 },
  { id: 'B2-R', row: 'R', xMm: 0, zMm: 570 },
  { id: 'B3-R', row: 'R', xMm: 1070, zMm: 570 },
];

const PRESETS = {
  resilience: {
    'B1-L': 'SDG-WTR-ATM',
    'B2-L': 'CLD-HRT-01',
    'B3-L': 'PWR-BAT-01',
    'B1-R': 'SDG-COM-MSH',
    'B2-R': 'FIR-PMP-01',
    'B3-R': 'CMP-CDS-STN',
  },
  outreach: {
    'B1-L': 'MED-POD-01',
    'B2-L': 'SDG-WTR-ATM',
    'B3-L': 'PWR-BAT-01',
    'B1-R': 'SDG-COM-MSH',
    'B2-R': 'CLD-HRT-01',
    'B3-R': 'EMPTY',
  },
  council: {
    'B1-L': 'WRK-TLS-01',
    'B2-L': 'PWR-BAT-01',
    'B3-L': 'CMP-CDS-STN',
    'B1-R': 'FIR-PMP-01',
    'B2-R': 'EMPTY',
    'B3-R': 'EMPTY',
  },
};

function initConfigurator() {
  const root = document.getElementById('bay-configurator');
  if (!root) return;

  const state = { ...PRESETS.resilience };
  let selectedBay = 'B1-L';
  let manifestMode = 'jsonld';

  const getSku = (sku) => CATALOG.find((c) => c.sku === sku) || CATALOG[0];

  const selectEl = document.getElementById('cfg-sku-select');
  const bayLabelEl = document.getElementById('cfg-selected-bay');
  const manifestEl = document.getElementById('cfg-manifest');
  const copyBtn = document.getElementById('cfg-copy-btn');
  const gridEl = document.getElementById('cfg-rack-grid');

  selectEl.innerHTML = CATALOG.map(
    (c) => `<option value="${escHtml(c.sku)}">${escHtml(c.sku)} — ${escHtml(c.name)}</option>`,
  ).join('');

  function render() {
    let totalDry = 0;
    let totalWet = 0;
    let totalWatts = 0;
    let momentX = 0;
    let momentZ = 0;
    let filledCount = 0;

    const leftBays = BAYS.filter((b) => b.row === 'L');
    const rightBays = BAYS.filter((b) => b.row === 'R');

    const slotHtml = (b) => {
      const item = getSku(state[b.id]);
      const isFilled = item.sku !== 'EMPTY';
      if (isFilled) {
        filledCount += 1;
        totalDry += item.dryKg;
        totalWet += item.wetKg;
        totalWatts += item.watts;
        momentX += item.wetKg * b.xMm;
        momentZ += item.wetKg * b.zMm;
      }
      const cls = [
        'bay-slot',
        isFilled ? `is-filled fam-${item.family}` : '',
        selectedBay === b.id ? 'is-selected' : '',
      ].join(' ');
      return `
        <button type="button" class="${cls}" data-bay="${b.id}" aria-pressed="${selectedBay === b.id}">
          <span class="bay-id">${b.id} · ${isFilled ? `${item.u}U` : 'OPEN'}</span>
          <span class="bay-sku">${escHtml(item.sku)}</span>
          <span class="bay-meta">${isFilled ? `${item.wetKg} kg wet · ${item.watts} W` : 'Click to assign module'}</span>
        </button>`;
    };

    gridEl.innerHTML = `
      ${leftBays.map(slotHtml).join('')}
      <div class="spine-bar">LAYER 2 · FLOATING 48 V DC ELV SPINE (44–58 V DC · ISO 13849-1 PL d · 25 mm CAM-CLAMP)</div>
      ${rightBays.map(slotHtml).join('')}
    `;

    gridEl.querySelectorAll('[data-bay]').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedBay = btn.dataset.bay;
        render();
      });
    });

    bayLabelEl.textContent = selectedBay;
    selectEl.value = state[selectedBay];

    const cgX = totalWet > 0 ? Math.round(momentX / totalWet) : 0;
    const cgZ = totalWet > 0 ? Math.round(momentZ / totalWet) : 0;
    const amps48 = totalWatts / 51.2;

    document.getElementById('cfg-filled').textContent = `${filledCount} / 6`;
    document.getElementById('cfg-dry').textContent = `${fmtNum(totalDry)} kg`;
    document.getElementById('cfg-wet').textContent = `${fmtNum(totalWet)} kg`;
    document.getElementById('cfg-power').textContent = `${fmtNum(totalWatts)} W (${amps48.toFixed(1)} A)`;
    document.getElementById('cfg-cg').textContent = `X ${cgX >= 0 ? '+' : ''}${cgX} / Z ${cgZ >= 0 ? '+' : ''}${cgZ} mm`;

    const balanceEl = document.getElementById('cfg-balance-badge');
    const lateralWarn = Math.abs(cgZ) > 160;
    balanceEl.className = `badge ${lateralWarn ? 'badge-amber' : 'badge-green'}`;
    balanceEl.textContent = lateralWarn ? 'Check lateral Z balance' : 'Within nominal envelope';

    if (manifestMode === 'jsonld') {
      const doc = {
        '@context': [
          'https://www.w3.org/2019/wot/td/v1',
          {
            crg: 'https://ns.webcivics.net/modular-rack/cartridge#',
            rck: 'https://ns.webcivics.net/modular-rack/rack#',
          },
        ],
        id: 'urn:qualia:rack:ref-plt-01-configured',
        'rck:busVoltageNominalVdc': 51.2,
        'rck:totalWetMassKg': totalWet,
        'rck:totalPowerDrawWatts': totalWatts,
        'rck:cgOffsetMm': { x: cgX, z: cgZ },
        'rck:bays': BAYS.filter((b) => state[b.id] !== 'EMPTY').map((b) => {
          const it = getSku(state[b.id]);
          return {
            bay: b.id,
            sku: it.sku,
            heightRackUnits: it.u,
            wetMaxMassKg: it.wetKg,
            requiredCouplerTier: it.coupler,
            enforcesProprietaryPartsPairingDrm: false,
          };
        }),
      };
      manifestEl.textContent = JSON.stringify(doc, null, 2);
    } else {
      const lines = [
        '@prefix crg: <https://ns.webcivics.net/modular-rack/cartridge#> .',
        '@prefix rck: <https://ns.webcivics.net/modular-rack/rack#> .',
        '',
        'rck:ConfiguredRack a rck:RackInstance ;',
        `  rck:totalWetMassKg ${totalWet}.0 ;`,
        `  rck:totalPowerDrawWatts ${totalWatts} ;`,
        `  rck:cgOffsetXMm ${cgX} ;`,
        `  rck:cgOffsetZMm ${cgZ} .`,
        '',
      ];
      BAYS.filter((b) => state[b.id] !== 'EMPTY').forEach((b) => {
        const it = getSku(state[b.id]);
        lines.push(`crg:${it.sku} a crg:Cartridge ;`);
        lines.push(`  rck:assignedBay "${b.id}" ;`);
        lines.push(`  crg:heightRackUnits ${it.u} ;`);
        lines.push(`  crg:wetMaxMassKg ${it.wetKg}.0 ;`);
        lines.push(`  crg:enforcesProprietaryPartsPairingDrm false .`);
        lines.push('');
      });
      manifestEl.textContent = lines.join('\n');
    }
  }

  selectEl.addEventListener('change', () => {
    state[selectedBay] = selectEl.value;
    render();
  });

  root.querySelectorAll('[data-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      Object.assign(state, PRESETS[btn.dataset.preset]);
      render();
    });
  });

  root.querySelectorAll('[data-manifest-mode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      manifestMode = btn.dataset.manifestMode;
      root.querySelectorAll('[data-manifest-mode]').forEach((b) => b.classList.toggle('is-active', b === btn));
      render();
    });
  });

  if (copyBtn) {
    copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(manifestEl.textContent);
        copyBtn.textContent = 'Copied';
        setTimeout(() => { copyBtn.textContent = 'Copy manifest'; }, 1400);
      } catch (_) {
        copyBtn.textContent = 'Select & copy';
      }
    });
  }

  render();
}

initConfigurator();
