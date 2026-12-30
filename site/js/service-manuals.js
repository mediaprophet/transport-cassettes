/* Offline vector service manuals (inline SVG schematics) & 5-profile .q42
 * inspection checkpoint modal with 10 Hz black-box diagnostic sparkline.
 * Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0
 */
const MANUALS = {
  spine48v: {
    title: '48 V DC Active-Clamping Spine & IOT-UMB-01 Schematic',
    svg: `<svg viewBox="0 0 640 220" width="100%" style="background:#0c1420;border:1px solid #2b4464;border-radius:8px;">
      <rect x="20" y="30" width="130" height="65" rx="6" fill="#18324f" stroke="#4ea8de" stroke-width="2"/>
      <text x="85" y="58" text-anchor="middle" fill="#e6f2ff" font-size="12" font-family="monospace">PWR-BAT-01</text>
      <text x="85" y="76" text-anchor="middle" fill="#8bc7f5" font-size="10" font-family="monospace">48V LFP 44–58V</text>
      <line x1="150" y1="62" x2="230" y2="62" stroke="#f59e0b" stroke-width="4"/>
      <rect x="230" y="36" width="120" height="52" rx="6" fill="#3a2810" stroke="#f59e0b" stroke-width="2"/>
      <text x="290" y="58" text-anchor="middle" fill="#fde68a" font-size="11" font-family="monospace">INT-SAC-ELC</text>
      <text x="290" y="74" text-anchor="middle" fill="#fcd34d" font-size="9" font-family="monospace">17mm Shear Plate</text>
      <line x1="350" y1="62" x2="430" y2="62" stroke="#22c55e" stroke-width="4"/>
      <rect x="430" y="30" width="180" height="65" rx="6" fill="#103628" stroke="#22c55e" stroke-width="2"/>
      <text x="520" y="56" text-anchor="middle" fill="#dcfce7" font-size="12" font-family="monospace">BLK-PRI-IP68 Spine</text>
      <text x="520" y="74" text-anchor="middle" fill="#86efac" font-size="10" font-family="monospace">Rule P Shed | >5 MΩ</text>
      <line x1="520" y1="95" x2="520" y2="140" stroke="#38bdf8" stroke-width="3" stroke-dasharray="6,4"/>
      <rect x="180" y="140" width="430" height="54" rx="6" fill="#162233" stroke="#64748b" stroke-width="1.5"/>
      <text x="395" y="164" text-anchor="middle" fill="#e2e8f0" font-size="11" font-family="monospace">IOT-UMB-01 Multi-Protocol Bridge (2.5–5 kVrms Optocoupler)</text>
      <text x="395" y="182" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">ISOBUS (ISO 11783) • Trailer (ISO 11992) • Marine (NMEA 2000)</text>
    </svg>`,
    steps: [
      '1. Confirm Tri-State LED is RED/isolated before unbolting sheared INT-SAC-ELC.',
      '2. Use 17 mm spanner from cab tray to remove four M10 sacrificial plate fasteners.',
      '3. Seat fresh plate against BLK-PRI-IP68 alignment dowels and torque evenly.',
      '4. Run 500 V DC megohmmeter check (> 5.0 MΩ required by Rules O & X).',
    ],
  },
  camRelief: {
    title: '19 mm Eccentric Cam-Jacking Bolt & Bogged Recovery',
    svg: `<svg viewBox="0 0 640 200" width="100%" style="background:#0c1420;border:1px solid #2b4464;border-radius:8px;">
      <polygon points="80,150 560,90 560,175 80,175" fill="#3a2a1e" stroke="#92400e" stroke-width="2"/>
      <text x="320" y="162" text-anchor="middle" fill="#fde68a" font-size="11" font-family="monospace">18° Muddy Cross-Slope — Torsional Subframe Twist (±5°)</text>
      <rect x="200" y="52" width="210" height="58" rx="6" transform="rotate(-7 305 81)" fill="#1e293b" stroke="#60a5fa" stroke-width="2"/>
      <circle cx="255" cy="108" r="14" fill="#f59e0b" stroke="#fef3c7" stroke-width="2"/>
      <text x="255" y="112" text-anchor="middle" fill="#0f172a" font-size="9" font-weight="bold">19mm</text>
      <line x1="410" y1="78" x2="545" y2="62" stroke="#f43f5e" stroke-width="3"/>
      <text x="480" y="56" text-anchor="middle" fill="#fda4af" font-size="10" font-family="monospace">25 kN Winch Line</text>
    </svg>`,
    steps: [
      '1. Chock uphill wheels and apply spring brakes before dismounting.',
      '2. Apply 19 mm socket to the eccentric cam-jacking shear-relief bolt (90° turn).',
      '3. Withdraw spring-actuated mounting deadbolt once twist binding clears.',
      '4. Attach 25 kN recovery winch to cassette skid point and extract vehicle.',
    ],
  },
  hydronic: {
    title: '65–90 °C Hydronic Waste-Heat Enthalpy Loop',
    svg: `<svg viewBox="0 0 640 200" width="100%" style="background:#0c1420;border:1px solid #2b4464;border-radius:8px;">
      <rect x="24" y="40" width="160" height="60" rx="6" fill="#4c1d24" stroke="#f43f5e" stroke-width="2"/>
      <text x="104" y="66" text-anchor="middle" fill="#ffe4e6" font-size="11" font-family="monospace">Heat Source (85 °C)</text>
      <text x="104" y="84" text-anchor="middle" fill="#fda4af" font-size="9" font-family="monospace">APU / COM-CMP-01 Edge</text>
      <line x1="184" y1="70" x2="256" y2="70" stroke="#fb7185" stroke-width="5"/>
      <rect x="256" y="40" width="150" height="60" rx="6" fill="#172a45" stroke="#38bdf8" stroke-width="2"/>
      <text x="331" y="66" text-anchor="middle" fill="#e0f2fe" font-size="11" font-family="monospace">Q̇ = ṁ · Cp · ΔT</text>
      <text x="331" y="84" text-anchor="middle" fill="#7dd3fc" font-size="9" font-family="monospace">0.45 kg/s Glycol</text>
      <line x1="406" y1="70" x2="466" y2="70" stroke="#38bdf8" stroke-width="5"/>
      <rect x="466" y="40" width="150" height="60" rx="6" fill="#103628" stroke="#34d399" stroke-width="2"/>
      <text x="541" y="66" text-anchor="middle" fill="#d1fae5" font-size="11" font-family="monospace">Thermal Sinks</text>
      <text x="541" y="84" text-anchor="middle" fill="#6ee7b7" font-size="9" font-family="monospace">CLD-ADS / WEL-DSL</text>
      <line x1="541" y1="100" x2="541" y2="145" stroke="#60a5fa" stroke-width="3"/>
      <line x1="541" y1="145" x2="104" y2="145" stroke="#60a5fa" stroke-width="3"/>
      <line x1="104" y1="145" x2="104" y2="100" stroke="#60a5fa" stroke-width="3"/>
      <text x="320" y="166" text-anchor="middle" fill="#93c5fd" font-size="10" font-family="monospace">Return Loop — Monitor Outback 47 °C Radiator Dust Fouling (Air Purge 0.3–0.5 bar)</text>
    </svg>`,
    steps: [
      '1. Keep compute rack cooling dampers open (Rule AH4).',
      '2. Purge radiator core when Outback fouling exceeds 40%.',
      '3. Maintain 0.3–0.5 bar linear-bearing air purge in bull-dust.',
    ],
  },
};

function renderSparkline(blackBox) {
  if (!blackBox || blackBox.length < 2) {
    return '<div style="color:#94a3b8;font-size:12px;padding:10px;">Accumulating 10 Hz black-box frames… drive or step simulation for live traces.</div>';
  }
  const w = 580, h = 110;
  const pts = (idx, minV, maxV) =>
    blackBox.slice(-120).map((row, i, arr) => {
      const x = (i / Math.max(1, arr.length - 1)) * w;
      const y = h - 10 - ((Math.max(minV, Math.min(maxV, row[idx])) - minV) / (maxV - minV)) * (h - 22);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" style="background:#0a111b;border:1px solid #243952;border-radius:6px;">
    <polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${pts(2, 42, 58)}"/>
    <polyline fill="none" stroke="#22c55e" stroke-width="2" points="${pts(1, 0.15, 0.75)}"/>
    <polyline fill="none" stroke="#f59e0b" stroke-width="2" points="${pts(3, 0, 105)}"/>
    <text x="10" y="16" fill="#38bdf8" font-size="10" font-family="monospace">48V Bus (42–58V)</text>
    <text x="150" y="16" fill="#22c55e" font-size="10" font-family="monospace">SRT (g)</text>
    <text x="230" y="16" fill="#f59e0b" font-size="10" font-family="monospace">Hydronic (°C)</text>
  </svg>`;
}

export function openInspectionModal(sim, initialProfile = 'Profile-OPS') {
  let modal = document.getElementById('ss-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'ss-modal';
    modal.className = 'ss-modal-backdrop';
    document.body.appendChild(modal);
  }
  const profiles = ['Profile-OPS', 'Profile-SC', 'Profile-MNT', 'Profile-REG', 'Profile-OEM-WRN'];
  const render = (active, tab = 'profile') => {
    const view = JSON.parse(sim.get_inspection_profile_json(active));
    const bb = JSON.parse(sim.get_black_box_json());
    const ledColor = view.tri_state_led === 'RED' ? '#ef4444' : view.tri_state_led === 'AMBER' ? '#f59e0b' : '#22c55e';
    const manual = MANUALS[tab] || null;
    modal.innerHTML = `<div class="ss-modal-card" role="dialog" aria-modal="true">
      <div class="ss-modal-head">
        <div>
          <span class="ss-led-dot" style="background:${ledColor};"></span>
          <strong>.q42 Inspection Checkpoints &amp; Offline Service Manuals</strong>
        </div>
        <button id="ss-modal-close" class="ss-btn-sm">Close</button>
      </div>
      <div class="ss-tab-strip">
        ${profiles.map((p) => `<button class="ss-chip ${tab === 'profile' && active === p ? 'active' : ''}" data-profile="${p}">${p}</button>`).join('')}
        <button class="ss-chip ${tab === 'spine48v' ? 'active' : ''}" data-manual="spine48v">SVG: 48V Spine</button>
        <button class="ss-chip ${tab === 'camRelief' ? 'active' : ''}" data-manual="camRelief">SVG: 19mm Cam</button>
        <button class="ss-chip ${tab === 'hydronic' ? 'active' : ''}" data-manual="hydronic">SVG: Hydronic</button>
      </div>
      <div class="ss-modal-body">
        ${manual ? `
          <h3>${manual.title}</h3>
          ${manual.svg}
          <ul class="ss-manual-steps">${manual.steps.map((s) => `<li>${s}</li>`).join('')}</ul>
        ` : `
          <h3>${view.title}</h3>
          <p class="muted">${view.summary}</p>
          <div class="ss-kv-grid">
            ${view.fields.map(([k, v]) => `<div class="ss-kv"><span>${k}</span><strong>${v}</strong></div>`).join('')}
          </div>
          <h4 style="margin:12px 0 6px;">10 Hz Black-Box Telemetry (${view.black_box_count} frames)</h4>
          ${renderSparkline(bb)}
          <div style="margin-top:10px;font-family:monospace;font-size:11px;color:#93c5fd;">
            Latest NQuin48 samples: ${view.nquin_hex_sample.join(' | ') || 'none'}
          </div>
        `}
      </div>
    </div>`;
    modal.style.display = 'flex';
    modal.querySelector('#ss-modal-close').onclick = () => { modal.style.display = 'none'; };
    modal.querySelectorAll('[data-profile]').forEach((b) => {
      b.onclick = () => render(b.dataset.profile, 'profile');
    });
    modal.querySelectorAll('[data-manual]').forEach((b) => {
      b.onclick = () => render(active, b.dataset.manual);
    });
  };
  modal.onclick = (e) => { if (e.target === modal) modal.style.display = 'none'; };
  render(initialProfile, 'profile');
}
