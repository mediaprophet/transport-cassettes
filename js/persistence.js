/* Local OPFS + IndexedDB/localStorage persistence for SPINE & SLICE campaign state,
 * custom certified workbench SKUs, and 48-byte NQuin ledger snapshots.
 * Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0
 */
const CAMPAIGN_KEY = 'spine-slice-campaign-v1';
const CUSTOM_SKUS_KEY = 'spine-slice-custom-skus-v1';

export async function opfsAvailable() {
  return !!(navigator.storage && typeof navigator.storage.getDirectory === 'function');
}

export async function saveCampaignState(state) {
  const payload = JSON.stringify({ ...state, savedAt: new Date().toISOString() });
  try { localStorage.setItem(CAMPAIGN_KEY, payload); } catch (_) {}
  if (await opfsAvailable()) {
    try {
      const root = await navigator.storage.getDirectory();
      const fh = await root.getFileHandle('campaign.json', { create: true });
      const w = await fh.createWritable();
      await w.write(payload);
      await w.close();
      return 'OPFS';
    } catch (_) {}
  }
  return 'localStorage';
}

export async function loadCampaignState() {
  if (await opfsAvailable()) {
    try {
      const root = await navigator.storage.getDirectory();
      const fh = await root.getFileHandle('campaign.json');
      const file = await fh.getFile();
      return JSON.parse(await file.text());
    } catch (_) {}
  }
  try {
    const raw = localStorage.getItem(CAMPAIGN_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch (_) {
    return null;
  }
}

export async function saveNQuinLedger(uint8Bytes) {
  if (!uint8Bytes || !uint8Bytes.length) return false;
  if (await opfsAvailable()) {
    try {
      const root = await navigator.storage.getDirectory();
      const fh = await root.getFileHandle('ledger.q42.nquin', { create: true });
      const w = await fh.createWritable();
      await w.write(uint8Bytes);
      await w.close();
      return true;
    } catch (_) {}
  }
  return false;
}

export async function listCustomSkus() {
  if (await opfsAvailable()) {
    try {
      const root = await navigator.storage.getDirectory();
      const fh = await root.getFileHandle('custom-skus.json');
      const file = await fh.getFile();
      const arr = JSON.parse(await file.text());
      if (Array.isArray(arr)) return arr;
    } catch (_) {}
  }
  try {
    const raw = localStorage.getItem(CUSTOM_SKUS_KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return Array.isArray(arr) ? arr : [];
  } catch (_) {
    return [];
  }
}

export async function saveCustomSku(entry) {
  const existing = await listCustomSkus();
  const filtered = existing.filter((x) => x.sku !== entry.sku);
  filtered.unshift({ ...entry, mintedAt: new Date().toISOString() });
  const text = JSON.stringify(filtered, null, 2);
  try { localStorage.setItem(CUSTOM_SKUS_KEY, text); } catch (_) {}
  if (await opfsAvailable()) {
    try {
      const root = await navigator.storage.getDirectory();
      const fh = await root.getFileHandle('custom-skus.json', { create: true });
      const w = await fh.createWritable();
      await w.write(text);
      await w.close();
      return { backend: 'OPFS', count: filtered.length };
    } catch (_) {}
  }
  return { backend: 'localStorage', count: filtered.length };
}
