/* Transport Cassettes — Pure-JS 3D Print Studio (.3mf Core reader, in-browser Binary .stl exporter,
   and multi-part Loadout .3mf build-plate packer)
   Zero external dependencies · Uses native DecompressionStream('deflate-raw')
   Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0 + Tier M0 Commons
   Background IP (QualiaDB, Webizen, VibeScript, Etalon, Synth, .q42/.10d/.hmc) excluded. */

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    t[i] = c >>> 0;
  }
  return t;
})();

function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}

async function inflateRaw(data) {
  const ds = new DecompressionStream('deflate-raw');
  const writer = ds.writable.getWriter();
  writer.write(data);
  writer.close();
  const ab = await new Response(ds.readable).arrayBuffer();
  return new Uint8Array(ab);
}

/** Read a specific file entry from a ZIP / .3mf Uint8Array. */
export async function readZipEntry(zipBytes, entryName) {
  const dv = new DataView(zipBytes.buffer, zipBytes.byteOffset, zipBytes.byteLength);
  // Find End of Central Directory (EOCD)
  let eocd = -1;
  for (let i = zipBytes.length - 22; i >= Math.max(0, zipBytes.length - 65558); i--) {
    if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  }
  if (eocd < 0) throw new Error('Invalid .3mf / ZIP archive (EOCD not found)');
  const cdOffset = dv.getUint32(eocd + 16, true);
  const cdCount = dv.getUint16(eocd + 10, true);
  const dec = new TextDecoder();
  let off = cdOffset;
  for (let i = 0; i < cdCount; i++) {
    if (dv.getUint32(off, true) !== 0x02014b50) break;
    const method = dv.getUint16(off + 10, true);
    const compSize = dv.getUint32(off + 20, true);
    const nameLen = dv.getUint16(off + 28, true);
    const extraLen = dv.getUint16(off + 30, true);
    const commentLen = dv.getUint16(off + 32, true);
    const localOff = dv.getUint32(off + 42, true);
    const name = dec.decode(zipBytes.subarray(off + 46, off + 46 + nameLen));
    off += 46 + nameLen + extraLen + commentLen;
    if (name === entryName) {
      const lNameLen = dv.getUint16(localOff + 26, true);
      const lExtraLen = dv.getUint16(localOff + 28, true);
      const dataStart = localOff + 30 + lNameLen + lExtraLen;
      const comp = zipBytes.subarray(dataStart, dataStart + compSize);
      if (method === 0) return comp;
      if (method === 8) return await inflateRaw(comp);
      throw new Error(`Unsupported ZIP compression method ${method}`);
    }
  }
  throw new Error(`Entry "${entryName}" not found in .3mf archive`);
}

/** Parse 3D/3dmodel.model XML into array of objects { name, vertices, triangles, transform, color }. */
export function parse3mfModelXml(xmlText) {
  const parser = new DOMParser();
  const doc = parser.parseFromString(xmlText, 'application/xml');
  const colors = [];
  doc.querySelectorAll('color, m\\:color').forEach((el) => {
    const c = el.getAttribute('color');
    if (c) colors.push(c);
  });
  const objects = [];
  const objMap = new Map();
  doc.querySelectorAll('resources > object').forEach((obj) => {
    const id = obj.getAttribute('id') || '';
    const name = obj.getAttribute('name') || `part_${id}`;
    const pindex = parseInt(obj.getAttribute('pindex') || '0', 10) || 0;
    const meshEl = obj.querySelector('mesh');
    if (!meshEl) return;
    const verts = [];
    meshEl.querySelectorAll('vertices > vertex').forEach((v) => {
      verts.push([
        parseFloat(v.getAttribute('x') || '0'),
        parseFloat(v.getAttribute('y') || '0'),
        parseFloat(v.getAttribute('z') || '0'),
      ]);
    });
    const tris = [];
    meshEl.querySelectorAll('triangles > triangle').forEach((t) => {
      tris.push([
        parseInt(t.getAttribute('v1') || '0', 10),
        parseInt(t.getAttribute('v2') || '0', 10),
        parseInt(t.getAttribute('v3') || '0', 10),
      ]);
    });
    const rec = { id, name, verts, tris, color: colors[pindex] || '#596B80FF', transform: null };
    objMap.set(id, rec);
    objects.push(rec);
  });
  doc.querySelectorAll('build > item').forEach((it) => {
    const id = it.getAttribute('objectid') || '';
    const tf = it.getAttribute('transform');
    if (tf && objMap.has(id)) {
      const nums = tf.trim().split(/\s+/).map(Number);
      if (nums.length === 12) objMap.get(id).transform = nums;
    }
  });
  return objects;
}

function apply3mfTransform(v, t) {
  if (!t) return v;
  const [x, y, z] = v;
  return [
    x * t[0] + y * t[3] + z * t[6] + t[9],
    x * t[1] + y * t[4] + z * t[7] + t[10],
    x * t[2] + y * t[5] + z * t[8] + t[11],
  ];
}

/** Convert parsed 3MF objects into an IEEE-754 little-endian Binary STL Uint8Array. */
export function objectsToBinaryStl(objects, headerLabel = 'Transport Cassettes CC BY-NC-ND 4.0') {
  let triCount = 0;
  for (const o of objects) triCount += o.tris.length;
  const buf = new ArrayBuffer(84 + triCount * 50);
  const bytes = new Uint8Array(buf);
  const dv = new DataView(buf);
  const enc = new TextEncoder().encode(headerLabel.slice(0, 79));
  bytes.set(enc, 0);
  dv.setUint32(80, triCount, true);
  let off = 84;
  for (const o of objects) {
    for (const [i1, i2, i3] of o.tris) {
      const a = apply3mfTransform(o.verts[i1], o.transform);
      const b = apply3mfTransform(o.verts[i2], o.transform);
      const c = apply3mfTransform(o.verts[i3], o.transform);
      const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
      const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
      let nx = uy * vz - uz * vy;
      let ny = uz * vx - ux * vz;
      let nz = ux * vy - uy * vx;
      const len = Math.hypot(nx, ny, nz) || 1;
      nx /= len; ny /= len; nz /= len;
      dv.setFloat32(off, nx, true); dv.setFloat32(off + 4, ny, true); dv.setFloat32(off + 8, nz, true);
      dv.setFloat32(off + 12, a[0], true); dv.setFloat32(off + 16, a[1], true); dv.setFloat32(off + 20, a[2], true);
      dv.setFloat32(off + 24, b[0], true); dv.setFloat32(off + 28, b[1], true); dv.setFloat32(off + 32, b[2], true);
      dv.setFloat32(off + 36, c[0], true); dv.setFloat32(off + 40, c[1], true); dv.setFloat32(off + 44, c[2], true);
      dv.setUint16(off + 48, 0, true);
      off += 50;
    }
  }
  return bytes;
}

/** Build a valid uncompressed (STORE) ZIP Uint8Array from [{ name, bytes }]. */
export function buildStoreZip(entries) {
  const enc = new TextEncoder();
  const locals = [];
  const centrals = [];
  let offset = 0;
  for (const e of entries) {
    const nameB = enc.encode(e.name);
    const data = e.bytes;
    const crc = crc32(data);
    const lh = new Uint8Array(30 + nameB.length);
    const ldv = new DataView(lh.buffer);
    ldv.setUint32(0, 0x04034b50, true);
    ldv.setUint16(4, 20, true);
    ldv.setUint16(8, 0, true); // STORE
    ldv.setUint32(14, crc, true);
    ldv.setUint32(18, data.length, true);
    ldv.setUint32(22, data.length, true);
    ldv.setUint16(26, nameB.length, true);
    lh.set(nameB, 30);
    locals.push(lh, data);

    const ch = new Uint8Array(46 + nameB.length);
    const cdv = new DataView(ch.buffer);
    cdv.setUint32(0, 0x02014b50, true);
    cdv.setUint16(4, 20, true);
    cdv.setUint16(6, 20, true);
    cdv.setUint32(16, crc, true);
    cdv.setUint32(20, data.length, true);
    cdv.setUint32(24, data.length, true);
    cdv.setUint16(28, nameB.length, true);
    cdv.setUint32(42, offset, true);
    ch.set(nameB, 46);
    centrals.push(ch);

    offset += lh.length + data.length;
  }
  const cdSize = centrals.reduce((s, c) => s + c.length, 0);
  const eocd = new Uint8Array(22);
  const edv = new DataView(eocd.buffer);
  edv.setUint32(0, 0x06054b50, true);
  edv.setUint16(8, entries.length, true);
  edv.setUint16(10, entries.length, true);
  edv.setUint32(12, cdSize, true);
  edv.setUint32(16, offset, true);
  const total = offset + cdSize + eocd.length;
  const out = new Uint8Array(total);
  let pos = 0;
  for (const part of [...locals, ...centrals, eocd]) {
    out.set(part, pos);
    pos += part.length;
  }
  return out;
}

export function triggerBlobDownload(bytes, mime, filename) {
  const blob = new Blob([bytes], { type: mime });
  const a = document.createElement('a');
  const url = URL.createObjectURL(blob);
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

/** Fetch a Synth-certified .3mf URL, convert to binary .stl in browser, and download it. */
export async function export3mfUrlAsStl(url, filename) {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`HTTP ${resp.status} loading ${url}`);
  const zip = new Uint8Array(await resp.arrayBuffer());
  const xmlBytes = await readZipEntry(zip, '3D/3dmodel.model');
  const xmlText = new TextDecoder().decode(xmlBytes);
  const objects = parse3mfModelXml(xmlText);
  if (!objects.length) throw new Error('No 3D mesh objects found in .3mf archive');
  const stl = objectsToBinaryStl(objects, `${filename} | Copyright 2026 Timothy Charles Holborn CC BY-NC-ND 4.0`);
  triggerBlobDownload(stl, 'model/stl', filename);
  return { objectCount: objects.length, bytes: stl.length };
}

function xmlEsc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/** Pack a truck + loaded cassettes into one ready-to-slice 1:24 .3mf Core build plate! */
export async function exportLoadoutAs3mf(rackId, crownIds, baySkus, basePath = 'assets/print') {
  const itemIds = [rackId, ...crownIds, ...baySkus].filter(Boolean);
  const uniqueIds = Array.from(new Set(itemIds));
  const fetched = [];
  for (const id of uniqueIds) {
    try {
      const resp = await fetch(`${basePath}/${id}-1to24.3mf`);
      if (!resp.ok) continue;
      const zip = new Uint8Array(await resp.arrayBuffer());
      const xmlBytes = await readZipEntry(zip, '3D/3dmodel.model');
      const objs = parse3mfModelXml(new TextDecoder().decode(xmlBytes));
      if (objs.length) fetched.push({ id, objs });
    } catch (_) {
      // Skip any missing optional SKU cleanly
    }
  }
  if (!fetched.length) throw new Error('No printable .3mf assets available for this loadout');

  const colorList = [];
  const colorIdxMap = new Map();
  const objXml = [];
  const itemXml = [];
  let nextId = 2;
  let cursorX = 0;
  let cursorZ = 0;
  let rowDepth = 0;

  for (const group of fetched) {
    let minX = Infinity, maxX = -Infinity, minY = Infinity, minZ = Infinity, maxZ = -Infinity;
    for (const o of group.objs) {
      for (const p of o.verts) {
        const tp = apply3mfTransform(p, o.transform);
        minX = Math.min(minX, tp[0]); maxX = Math.max(maxX, tp[0]);
        minY = Math.min(minY, tp[1]);
        minZ = Math.min(minZ, tp[2]); maxZ = Math.max(maxZ, tp[2]);
      }
    }
    const w = Math.max(10, maxX - minX);
    const d = Math.max(10, maxZ - minZ);
    if (cursorX + w > 210 && cursorX > 0) {
      cursorX = 0;
      cursorZ += rowDepth + 6;
      rowDepth = 0;
    }
    const tx = cursorX - minX;
    const ty = -minY;
    const tz = cursorZ - minZ;

    for (const o of group.objs) {
      let cIdx = colorIdxMap.get(o.color);
      if (cIdx === undefined) {
        cIdx = colorList.length;
        colorList.push(o.color);
        colorIdxMap.set(o.color, cIdx);
      }
      const oid = nextId++;
      const vs = o.verts.map((p) => {
        const tp = apply3mfTransform(p, o.transform);
        return `          <vertex x="${tp[0].toFixed(4)}" y="${tp[1].toFixed(4)}" z="${tp[2].toFixed(4)}"/>`;
      }).join('\n');
      const ts = o.tris.map(([a, b, c]) => `          <triangle v1="${a}" v2="${b}" v3="${c}"/>`).join('\n');
      objXml.push(
        `    <object id="${oid}" type="model" name="${xmlEsc(`${group.id}_${o.name}`)}" pid="1" pindex="${cIdx}">\n` +
        `      <mesh>\n        <vertices>\n${vs}\n        </vertices>\n        <triangles>\n${ts}\n        </triangles>\n      </mesh>\n    </object>`
      );
      itemXml.push(`    <item objectid="${oid}" transform="1 0 0 0 1 0 0 0 1 ${tx.toFixed(4)} ${ty.toFixed(4)} ${tz.toFixed(4)}"/>`);
    }
    cursorX += w + 6;
    rowDepth = Math.max(rowDepth, d);
  }

  const colorsXml = colorList.map((c) => `      <m:color color="${xmlEsc(c)}"/>`).join('\n');
  const modelXml =
    `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `<model unit="millimeter" xml:lang="en-AU" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:m="http://schemas.microsoft.com/3dmanufacturing/material/2015/02">\n` +
    `  <metadata name="Title">Transport Cassettes Loadout (${xmlEsc(rackId)})</metadata>\n` +
    `  <metadata name="Copyright">Copyright (c) 2026 Timothy Charles Holborn | CC BY-NC-ND 4.0</metadata>\n` +
    `  <metadata name="Description">1:24 printable loadout plate. QualiaDB, Webizen, VibeScript, Etalon, Synth and WASM runtimes explicitly excluded from commercial licensing.</metadata>\n` +
    `  <resources>\n    <m:colorgroup id="1">\n${colorsXml}\n    </m:colorgroup>\n${objXml.join('\n')}\n  </resources>\n` +
    `  <build>\n${itemXml.join('\n')}\n  </build>\n</model>\n`;

  const contentTypes =
    `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n` +
    `  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n` +
    `  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n</Types>\n`;
  const rels =
    `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n` +
    `  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n`;

  const enc = new TextEncoder();
  const zipBytes = buildStoreZip([
    { name: '[Content_Types].xml', bytes: enc.encode(contentTypes) },
    { name: '_rels/.rels', bytes: enc.encode(rels) },
    { name: '3D/3dmodel.model', bytes: enc.encode(modelXml) },
  ]);
  const filename = `transport-cassettes-${rackId.toLowerCase()}-loadout-1to24.3mf`;
  triggerBlobDownload(zipBytes, 'model/3mf', filename);
  return { filename, partCount: itemXml.length, bytes: zipBytes.length };
}
