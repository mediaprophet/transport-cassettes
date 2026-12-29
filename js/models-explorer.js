/* Interactive Multi-Workbook Spreadsheet Explorer (3 Excel workbooks / 16 sheets)
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */
import { escHtml } from './app.js';

async function initModelsExplorer() {
  const root = document.getElementById('models-explorer');
  if (!root) return;

  const wbBar = document.getElementById('wb-tabs');
  const shBar = document.getElementById('sheet-tabs');
  const metaEl = document.getElementById('sheet-meta');
  const tableEl = document.getElementById('sheet-table');
  const filterEl = document.getElementById('sheet-filter');
  const dlEl = document.getElementById('wb-download');

  let data;
  try {
    const resp = await fetch(new URL('../data/models.json', import.meta.url).href);
    if (!resp.ok) throw new Error(`HTTP ${resp.status} loading models.json`);
    data = await resp.json();
  } catch (err) {
    tableEl.innerHTML = `<div class="callout" style="border-left-color:var(--red);">Could not load models.json: ${escHtml(err.message)}</div>`;
    return;
  }

  let wbIdx = 0;
  let shIdx = 0;

  function render() {
    const wb = data.workbooks[wbIdx];
    const sh = wb.sheets[shIdx];
    const q = filterEl.value.trim().toLowerCase();

    wbBar.innerHTML = data.workbooks.map((w, i) => `
      <button type="button" class="tab-btn ${i === wbIdx ? 'is-active' : ''}" data-wb="${i}">${escHtml(w.shortTitle)}</button>
    `).join('');

    shBar.innerHTML = wb.sheets.map((s, i) => `
      <button type="button" class="tab-btn ${i === shIdx ? 'is-active' : ''}" data-sh="${i}">${escHtml(s.name)}</button>
    `).join('');

    wbBar.querySelectorAll('[data-wb]').forEach((b) => b.addEventListener('click', () => {
      wbIdx = Number(b.dataset.wb);
      shIdx = 0;
      render();
    }));
    shBar.querySelectorAll('[data-sh]').forEach((b) => b.addEventListener('click', () => {
      shIdx = Number(b.dataset.sh);
      render();
    }));

    dlEl.href = `downloads/${encodeURIComponent(wb.filename)}`;
    dlEl.textContent = `Download ${wb.filename}`;

    const rows = q
      ? sh.rows.filter((r) => r.some((cell) => String(cell.v ?? '').toLowerCase().includes(q)))
      : sh.rows;

    metaEl.innerHTML = `<strong>${escHtml(wb.title)}</strong> · Sheet <span class="mono">${escHtml(sh.name)}</span> · ${rows.length} of ${sh.rows.length} rows × ${sh.maxCols} cols`;

    const thead = sh.rows.length
      ? `<thead><tr>${sh.rows[0].map((c) => `<th>${escHtml(c.v)}</th>`).join('')}</tr></thead>`
      : '';
    const bodyRows = q ? rows : rows.slice(1);
    const tbody = bodyRows.map((r) => `
      <tr>${r.map((c) => `<td class="${c.isNum ? 'num' : ''}">${escHtml(c.v)}</td>`).join('')}</tr>
    `).join('');

    tableEl.innerHTML = `<div class="table-wrap"><table>${thead}<tbody>${tbody}</tbody></table></div>`;
  }

  filterEl.addEventListener('input', render);
  render();
}

initModelsExplorer();
