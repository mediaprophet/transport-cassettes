/* Universal Modular Rear-Tray Rack — Shared App & Live QualiaDB Vault Pill
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */

export function mapToObject(v) {
  if (v instanceof Map) {
    const out = {};
    for (const [k, val] of v.entries()) out[k] = mapToObject(val);
    return out;
  }
  if (Array.isArray(v)) return v.map(mapToObject);
  return v;
}

export function escHtml(s) {
  return String(s ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function fmtAud(n, decimals = 0) {
  if (!Number.isFinite(n)) return '—';
  const sign = n < 0 ? '-' : '';
  const abs = Math.abs(n);
  return `${sign}$${abs.toLocaleString('en-AU', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
}

export function fmtNum(n, decimals = 0) {
  if (!Number.isFinite(n)) return '—';
  return n.toLocaleString('en-AU', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

export function toHex(bytes) {
  return Array.from(bytes).map((b) => b.toString(16).padStart(2, '0')).join('');
}

let _qualiaPromise = null;
let _vibePromise = null;
let _vaultPromise = null;

export async function loadQualia() {
  if (!_qualiaPromise) {
    _qualiaPromise = (async () => {
      const mod = await import('../pkg/webcivics/qualia.js');
      const wasmUrl = new URL('../pkg/webcivics/qualia_webcivics_bg.wasm', import.meta.url).href;
      await mod.default({ module_or_path: wasmUrl });
      return mod;
    })();
  }
  return _qualiaPromise;
}

export async function loadVibe() {
  if (!_vibePromise) {
    _vibePromise = (async () => {
      const mod = await import('../pkg/vibe/vibe_wasm.js');
      const wasmUrl = new URL('../pkg/vibe/vibe_wasm_bg.wasm', import.meta.url).href;
      await mod.default({ module_or_path: wasmUrl });
      return mod;
    })();
  }
  return _vibePromise;
}

export async function loadVault() {
  if (!_vaultPromise) {
    _vaultPromise = (async () => {
      const [qualia, vfs] = await Promise.all([
        loadQualia(),
        import('./vendor/vfs.js'),
      ]);
      const vaultUrl = new URL('../data/transport-cassettes.q42', import.meta.url).href;
      const resp = await fetch(vaultUrl);
      if (!resp.ok) throw new Error(`HTTP ${resp.status} fetching .q42 vault`);
      const q42Bytes = new Uint8Array(await resp.arrayBuffer());
      const header = vfs.parseQ42Header(new DataView(q42Bytes.buffer, q42Bytes.byteOffset, 256));
      const quins = vfs.flattenUnifiedVolumeQuins(q42Bytes);
      const blake3 = mapToObject(qualia.crypto_blake3({ hex: toHex(q42Bytes) }));
      const sha256 = mapToObject(qualia.crypto_sha256({ hex: toHex(q42Bytes) }));
      const eccCheck = (() => {
        try {
          if (typeof qualia.verify_superblock_ecc === 'function' && quins.length >= 48) {
            return JSON.parse(qualia.verify_superblock_ecc(q42Bytes));
          }
        } catch (err) {
          return { note: String(err) };
        }
        return null;
      })();
      return {
        qualia,
        vfs,
        q42Bytes,
        header,
        quins,
        quinCount: quins.length / vfs.QUIN_SIZE,
        quinSize: vfs.QUIN_SIZE,
        blake3: blake3?.hex || '',
        sha256: sha256?.hex || '',
        version: typeof qualia.get_engine_version === 'function' ? qualia.get_engine_version() : 'wasm',
        eccCheck,
      };
    })();
  }
  return _vaultPromise;
}

function initNav() {
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('.site-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', String(open));
    });
  }
  const printBtn = document.getElementById('print-brief-btn');
  if (printBtn) {
    printBtn.addEventListener('click', () => window.print());
  }
}

async function initVaultPill() {
  const pill = document.getElementById('vault-status-pill');
  if (!pill) return;
  try {
    const v = await loadVault();
    pill.classList.remove('is-error');
    pill.classList.add('is-ready');
    pill.innerHTML = `<span class="dot" aria-hidden="true"></span>QualiaDB v${escHtml(v.version)} · .q42 v${v.header.version} · ${v.quinCount} Quins`;
    pill.title = `BLAKE3: ${v.blake3}`;
  } catch (err) {
    pill.classList.add('is-error');
    pill.innerHTML = `<span class="dot" aria-hidden="true"></span>Vault offline (${escHtml(err.message)})`;
  }
}

initNav();
initVaultPill();
