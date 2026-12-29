/* QualiaDB WASM & VibeScript Workbench + Embedded Gate 4 SHACL Validator
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons */
import { loadVault, loadQualia, loadVibe, mapToObject, escHtml, toHex } from './app.js';

const GATE4_SHAPES = [
  { targetClass: ':Cartridge', path: ':skuDesignator', severity: 'Violation', constraints: [{ kind: 'minCount', num: 1 }] },
  { targetClass: ':Cartridge', path: ':dryMassKg', severity: 'Violation', constraints: [{ kind: 'minInclusive', num: 10 }, { kind: 'maxInclusive', num: 1500 }] },
  { targetClass: ':Cartridge', path: ':wetMaxMassKg', severity: 'Violation', constraints: [{ kind: 'minInclusive', num: 10 }, { kind: 'maxInclusive', num: 2500 }] },
  { targetClass: ':Cartridge', path: ':heightRackUnits', severity: 'Violation', constraints: [{ kind: 'minInclusive', num: 2 }, { kind: 'maxInclusive', num: 36 }] },
  { targetClass: ':Cartridge', path: ':usesAdhesiveFreeSealChannel', severity: 'Violation', constraints: [{ kind: 'hasValue', text: 'true' }] },
  { targetClass: ':Cartridge', path: ':enforcesProprietaryPartsPairingDrm', severity: 'Violation', constraints: [{ kind: 'hasValue', text: 'false' }] },
  { targetClass: ':Cartridge', path: ':hostsOfflineServiceManualManifest', severity: 'Violation', constraints: [{ kind: 'hasValue', text: 'true' }] },
];

const SHACL_PRESET_PASS = `:SDG-WTR-ATM a :Cartridge .
:SDG-WTR-ATM :skuDesignator "SDG-WTR-ATM" .
:SDG-WTR-ATM :dryMassKg 215.0 .
:SDG-WTR-ATM :wetMaxMassKg 560.0 .
:SDG-WTR-ATM :heightRackUnits 20 .
:SDG-WTR-ATM :usesAdhesiveFreeSealChannel "true" .
:SDG-WTR-ATM :enforcesProprietaryPartsPairingDrm "false" .
:SDG-WTR-ATM :hostsOfflineServiceManualManifest "true" .`;

const SHACL_PRESET_FAIL = `:NON-COMPLIANT-01 a :Cartridge .
:NON-COMPLIANT-01 :skuDesignator "NON-COMPLIANT-01" .
:NON-COMPLIANT-01 :dryMassKg 215.0 .
:NON-COMPLIANT-01 :wetMaxMassKg 3200.0 .
:NON-COMPLIANT-01 :heightRackUnits 42 .
:NON-COMPLIANT-01 :usesAdhesiveFreeSealChannel "false" .
:NON-COMPLIANT-01 :enforcesProprietaryPartsPairingDrm "true" .
:NON-COMPLIANT-01 :hostsOfflineServiceManualManifest "false" .`;

function renderShaclReport(targetEl, report) {
  const obj = mapToObject(report);
  const conforms = Boolean(obj?.conforms);
  const results = Array.isArray(obj?.results) ? obj.results : [];
  if (conforms) {
    targetEl.innerHTML = `<div class="callout green"><strong>PASS — SHACL Conforms (0 violations)</strong><br><span class="mono">conforms: true</span> · Cartridge satisfies all 7 Gate 4 certification rules (mass, rack height, adhesive-free seal, zero DRM pairing, offline manual).</div>`;
    return;
  }
  const rows = results.map((r) => `
    <tr>
      <td class="mono">${escHtml(r.focus_node)}</td>
      <td class="mono">${escHtml(r.result_path)}</td>
      <td><span class="badge badge-red">${escHtml(r.severity)}</span></td>
      <td class="mono">${escHtml(r.source_constraint_component)}</td>
      <td>${escHtml(r.message)}${r.value != null ? ` <span class="mono">(got ${escHtml(r.value)})</span>` : ''}</td>
    </tr>`).join('');
  targetEl.innerHTML = `
    <div class="callout" style="border-left-color:var(--red);background:var(--red-soft);border-color:#f2a29b;margin-bottom:0.7rem;">
      <strong>FAIL — ${results.length} SHACL Violation${results.length === 1 ? '' : 's'} Detected</strong> · Gate 4 certification blocked until resolved.
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>Focus Node</th><th>Path</th><th>Severity</th><th>Constraint</th><th>Message</th></tr></thead>
      <tbody>${rows}</tbody>
    </table></div>`;
}

async function initShaclWidget() {
  const inputEl = document.getElementById('shacl-input');
  const runBtn = document.getElementById('shacl-run-btn');
  const outEl = document.getElementById('shacl-output');
  if (!inputEl || !runBtn || !outEl) return;

  inputEl.value = SHACL_PRESET_PASS;

  document.querySelectorAll('[data-shacl-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      inputEl.value = btn.dataset.shaclPreset === 'pass' ? SHACL_PRESET_PASS : SHACL_PRESET_FAIL;
      runValidation();
    });
  });

  async function runValidation() {
    outEl.innerHTML = '<p class="mono" style="font-size:0.8rem;">Running QualiaDB SHACL engine in WASM…</p>';
    try {
      const q = await loadQualia();
      const report = q.validate_shacl_json_wasm(inputEl.value, JSON.stringify(GATE4_SHAPES));
      renderShaclReport(outEl, report);
    } catch (err) {
      outEl.innerHTML = `<div class="callout" style="border-left-color:var(--red);">${escHtml(err.message || String(err))}</div>`;
    }
  }

  runBtn.addEventListener('click', runValidation);

  const ttlCompileEl = document.getElementById('shacl-ttl-status');
  if (ttlCompileEl) {
    try {
      const q = await loadQualia();
      const resp = await fetch(new URL('../ontology/cartridge-shapes.ttl', import.meta.url).href);
      if (!resp.ok) throw new Error(`HTTP ${resp.status} loading cartridge-shapes.ttl`);
      const ttl = await resp.text();
      const compiled = mapToObject(q.compile_shacl_turtle_wasm(ttl));
      const shape0 = compiled?.shapes?.[0] || {};
      ttlCompileEl.textContent = `Compiled ontology/cartridge-shapes.ttl: ${compiled.shape_count} NodeShape (${shape0.name || 'shape'}, target ${shape0.target_class || ''}, ${shape0.constraint_count ?? 0} constraints)`;
    } catch (err) {
      ttlCompileEl.textContent = `Shape compile note: ${err.message}`;
    }
  }

  runValidation();
}

async function initVaultInspectorAndQuery() {
  const statsEl = document.getElementById('vault-stats');
  if (!statsEl) return;

  try {
    const v = await loadVault();
    const merkleHex = v.header.merkleRoot ? toHex(new Uint8Array(v.header.merkleRoot)) : '—';
    statsEl.innerHTML = `
      <div class="stat-tile"><div class="k">QualiaDB WASM</div><div class="v">v${escHtml(v.version)}</div></div>
      <div class="stat-tile"><div class="k">Q42 Format</div><div class="v">v${v.header.version} (${escHtml((v.header.flagNames || []).join(', '))})</div></div>
      <div class="stat-tile"><div class="k">File Size</div><div class="v">${v.q42Bytes.length.toLocaleString('en-AU')} B</div></div>
      <div class="stat-tile"><div class="k">Packed Quins</div><div class="v">${v.quinCount} × ${v.quinSize} B</div></div>
      <div class="stat-tile"><div class="k">SuperBlocks</div><div class="v">${v.header.blockCount} block(s)</div></div>
      <div class="stat-tile"><div class="k">Lexicon Blob</div><div class="v">${v.header.lexLength.toLocaleString('en-AU')} B</div></div>
      <div class="stat-tile" style="grid-column:span 2;"><div class="k">BLAKE3 Digest</div><div class="v">${escHtml(v.blake3)}</div></div>
      <div class="stat-tile" style="grid-column:span 2;"><div class="k">SHA-256 Digest</div><div class="v">${escHtml(v.sha256)}</div></div>
      <div class="stat-tile" style="grid-column:span 2;"><div class="k">Merkle Root</div><div class="v">${escHtml(merkleHex)}</div></div>
    `;

    const queryInput = document.getElementById('q-input');
    const queryBtn = document.getElementById('q-run-btn');
    const queryOut = document.getElementById('q-output');
    const compileOut = document.getElementById('q-compile');

    const runQuery = () => {
      const qStr = queryInput.value.trim();
      const raw = v.qualia.execute_ntriples_query(qStr, v.quins, 64);
      const compiled = v.qualia.compile_query_to_json(qStr);
      let parsed;
      try { parsed = JSON.parse(raw); } catch (_) { parsed = { raw }; }
      compileOut.textContent = compiled;
      const matches = Array.isArray(parsed.matches) ? parsed.matches : [];
      queryOut.innerHTML = `
        <div class="stat-grid" style="margin-bottom:0.75rem;">
          <div class="stat-tile"><div class="k">VM Cycles</div><div class="v">${parsed.vm_cycles ?? '—'}</div></div>
          <div class="stat-tile"><div class="k">Lexicon Lookup Ops</div><div class="v">${parsed.lexicon_lookup_ops ?? '—'}</div></div>
          <div class="stat-tile"><div class="k">Direct Jump Ops</div><div class="v">${parsed.direct_jump_ops ?? '—'}</div></div>
          <div class="stat-tile"><div class="k">Matches Returned</div><div class="v">${matches.length}</div></div>
        </div>
        <pre>${escHtml(JSON.stringify(parsed, null, 2))}</pre>`;
    };

    document.querySelectorAll('[data-query-preset]').forEach((btn) => {
      btn.addEventListener('click', () => {
        queryInput.value = btn.dataset.queryPreset;
        runQuery();
      });
    });

    if (queryBtn) queryBtn.addEventListener('click', runQuery);
    runQuery();

    // Sample hex of packed 48-byte NQuins
    const hexOut = document.getElementById('q-quin-sample');
    if (hexOut && typeof v.qualia.sample_packed_quins_wasm === 'function') {
      const sample = v.qualia.sample_packed_quins_wasm(v.quins, 3);
      const lines = [];
      for (let i = 0; i + 48 <= sample.length; i += 48) {
        const s = sample.subarray(i, i + 48);
        lines.push(`NQuin[${i / 48}] (48B): ${toHex(s)}`);
      }
      hexOut.textContent = lines.join('\n');
    }
  } catch (err) {
    statsEl.innerHTML = `<div class="callout" style="border-left-color:var(--red);">Failed to load .q42 vault: ${escHtml(err.message)}</div>`;
  }
}

async function initVibePlayground() {
  const input = document.getElementById('vibe-cell-input');
  const btn = document.getElementById('vibe-run-btn');
  const out = document.getElementById('vibe-output');
  const disasm = document.getElementById('vibe-disasm');
  if (!input || !btn || !out || !disasm) return;

  const runCell = async () => {
    try {
      const vibe = await loadVibe();
      const src = input.value.trim();
      const check = mapToObject(vibe.check_cell_src(src));
      if (!check.ok) {
        out.innerHTML = `<span class="badge badge-red">Syntax / Type Error</span> ${escHtml(JSON.stringify(check))}`;
        disasm.textContent = '';
        return;
      }
      const cell = vibe.CompiledCell.compile(src);
      try {
        const t0 = performance.now();
        const res = mapToObject(cell.run());
        const dt = (performance.now() - t0).toFixed(3);
        out.innerHTML = `<span class="badge badge-green">OK (${dt} ms)</span> Result: <strong class="mono">${escHtml(res.value)}</strong>`;
        disasm.textContent = cell.disassembly();
      } finally {
        cell.free();
      }
    } catch (err) {
      out.innerHTML = `<span class="badge badge-red">Error</span> ${escHtml(err.message || String(err))}`;
    }
  };

  document.querySelectorAll('[data-vibe-preset]').forEach((b) => {
    b.addEventListener('click', () => {
      input.value = b.dataset.vibePreset;
      runCell();
    });
  });

  btn.addEventListener('click', runCell);
  runCell();
}

initShaclWidget();
initVaultInspectorAndQuery();
initVibePlayground();
