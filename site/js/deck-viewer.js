/* Interactive 15-Slide Architecture Deck Viewer
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 or Commercial NPV Licence */

const SLIDES = [
  { n: 1, title: 'Universal Modular Rear-Tray Rack & Cartridge System', caption: 'OEM-agnostic architecture for civics, emergency, and industrial infrastructure.' },
  { n: 2, title: 'Decoupling Payload from Platform', caption: 'Replacing stranded single-purpose fleet trucks with hot-swappable cartridges targeting high chassis utilisation.' },
  { n: 3, title: 'The 5-Layer Mechanical Architecture', caption: 'Layer 0 Chassis Adapters (VSB6 Code J1), Layer 1 Subframe & Deck, Layer 2 Utility Spine, Layer 3 Rack Cage (3×2, 1U=50 mm), Layer 4 Active Crown.' },
  { n: 4, title: 'The Central Utility Spine: The Multi-Tier Backplane', caption: 'Tier U1 data/comms (CAN-FD, 10BASE-T1S), Tier U2 floating 48 V DC ELV & thermal loops, Tier U3 heavy fluids & PTO hydraulics.' },
  { n: 5, title: 'The Interface Control Document (ICD) Boundary', caption: 'Strict external compliance (1,000 × 920 mm footprint, twist-lock datums, ZIF gather cones) with builder freedom inside the payload envelope.' },
  { n: 6, title: 'Multi-Stage Fastening & Active Clamping', caption: 'Gather cones (±12 mm), 24 mm hardened shear pins, 25 mm active cam-clamp stroke, and Make-Last / Break-First (<2 ms) cold-switched 48 V DC pins.' },
  { n: 7, title: 'Chassis Matrix: Scaling the Form-Factor', caption: 'Scaling the same 1,000 × 920 mm cartridge footprint from RACK-N45 (4.5–6.5t) through RACK-N80-S (3×2), F140-M (4×2), F240-L (6×2), and FY320-XL (8×2).' },
  { n: 8, title: 'The Modular Payload Ecosystem', caption: 'Over 140 standardised cartridge specifications across emergency/fire, healthcare/clinical, industrial/civil, and primary production.' },
  { n: 9, title: 'Intermodal Logistics & Rapid Handling', caption: 'Harmonised 4-mode base plinth transferring across maritime trawler decks, truck racks, ISO 20 ft marine reefers, and IATA aircraft pallets.' },
  { n: 10, title: 'Advanced Kinematics: Cranes, Cyclers & Autonomy', caption: 'Aft straddle drop-gate (CYC-GAT-AFT) with optical AprilTag AMR handshakes and overhead crown gantry (CRN-GNT-01).' },
  { n: 11, title: 'Web of Things (WoT) & The Digital Nervous System', caption: 'Offline-capable 4-tier local telemetry: IOT-CRG-NODE, IOT-RCK-CORD firewall coordinator, isolated J1939 cab bus, and V2V convoy mesh.' },
  { n: 12, title: 'Cryptographic Probity & Right-to-Repair', caption: 'Zero proprietary DRM lockouts; 3-tier black-box ledger (flight recorder, custody session, lifecycle chain) supporting independent repair.' },
  { n: 13, title: 'Synthesis: The ‘Single-Pass’ Off-Grid Mission', caption: 'One truck combining mid-bay septic vacuum (CMP-VAC-01), Layer 4 crane CDS swap, and aft drop-gate robotic mower (CMP-MOW-01).' },
  { n: 14, title: 'The OEM Partnership & Licensing Model', caption: 'Lead OEM co-engineering, certified multi-OEM chassis adapters, and civics/government 25-year modular payload migration.' },
  { n: 15, title: 'The Future of Commercial Infrastructure', caption: 'Decoupled, interoperable, future-proof heavy logistics platforms built around open physical and digital interfaces.' },
];

function pad2(n) {
  return String(n).padStart(2, '0');
}

function initDeckViewer() {
  const root = document.getElementById('deck-viewer');
  if (!root) return;

  const imgEl = document.getElementById('deck-img');
  const titleEl = document.getElementById('deck-title');
  const capEl = document.getElementById('deck-caption');
  const countEl = document.getElementById('deck-count');
  const fullEl = document.getElementById('deck-full-link');
  const thumbsEl = document.getElementById('deck-thumbs');
  const prevBtn = document.getElementById('deck-prev');
  const nextBtn = document.getElementById('deck-next');

  let idx = 0;

  thumbsEl.innerHTML = SLIDES.map((s, i) => `
    <button type="button" class="deck-thumb" data-slide="${i}" aria-label="Show slide ${s.n}: ${s.title}">
      <img src="assets/slides/slide-${pad2(s.n)}.jpg" alt="Slide ${s.n}: ${s.title}" loading="lazy">
      <span>${s.n}</span>
    </button>
  `).join('');

  function render() {
    const s = SLIDES[idx];
    const src = `assets/slides/slide-${pad2(s.n)}.jpg`;
    imgEl.src = src;
    imgEl.alt = `Slide ${s.n} of ${SLIDES.length}: ${s.title}`;
    titleEl.textContent = `${s.n}. ${s.title}`;
    capEl.textContent = s.caption;
    countEl.textContent = `${s.n} / ${SLIDES.length}`;
    fullEl.href = src;
    prevBtn.disabled = idx === 0;
    nextBtn.disabled = idx === SLIDES.length - 1;
    thumbsEl.querySelectorAll('.deck-thumb').forEach((btn, i) => {
      btn.classList.toggle('is-active', i === idx);
      btn.setAttribute('aria-current', i === idx ? 'true' : 'false');
    });
  }

  prevBtn.addEventListener('click', () => {
    if (idx > 0) { idx -= 1; render(); }
  });
  nextBtn.addEventListener('click', () => {
    if (idx < SLIDES.length - 1) { idx += 1; render(); }
  });
  thumbsEl.querySelectorAll('.deck-thumb').forEach((btn) => {
    btn.addEventListener('click', () => {
      idx = Number(btn.dataset.slide);
      render();
    });
  });

  document.addEventListener('keydown', (ev) => {
    if (ev.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(ev.target.tagName)) return;
    if (ev.key === 'ArrowLeft' && idx > 0) { idx -= 1; render(); }
    if (ev.key === 'ArrowRight' && idx < SLIDES.length - 1) { idx += 1; render(); }
  });

  render();
}

initDeckViewer();
