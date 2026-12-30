/**
 * Minimal Pure-JS ZIP Builder (STORE method, zero dependencies)
 * Used to bundle Mode B multi-tile PNGs + manifest.json completely offline in browser.
 */

import { crc32 } from "./hash.js";

function u16LE(view, off, val) {
  view.setUint16(off, val & 0xffff, true);
}

function u32LE(view, off, val) {
  view.setUint32(off, val >>> 0, true);
}

/**
 * Create a valid ZIP Uint8Array from [{ name: string, data: Uint8Array }].
 */
export function buildZip(entries) {
  const enc = new TextEncoder();
  const localParts = [];
  const centralParts = [];
  let offset = 0;

  for (const entry of entries) {
    const nameBytes = enc.encode(entry.name);
    const data = entry.data instanceof Uint8Array ? entry.data : new Uint8Array(entry.data);
    const crc = crc32(data);

    // Local file header (30 bytes + name)
    const lh = new Uint8Array(30 + nameBytes.length);
    const lv = new DataView(lh.buffer);
    u32LE(lv, 0, 0x04034b50);
    u16LE(lv, 4, 20); // version needed
    u16LE(lv, 6, 0x0800); // UTF-8 flag
    u16LE(lv, 8, 0); // STORE
    u16LE(lv, 10, 0);
    u16LE(lv, 12, 0x5421);
    u32LE(lv, 14, crc);
    u32LE(lv, 18, data.length);
    u32LE(lv, 22, data.length);
    u16LE(lv, 26, nameBytes.length);
    u16LE(lv, 28, 0);
    lh.set(nameBytes, 30);

    localParts.push(lh, data);

    // Central directory header (46 bytes + name)
    const cd = new Uint8Array(46 + nameBytes.length);
    const cv = new DataView(cd.buffer);
    u32LE(cv, 0, 0x02014b50);
    u16LE(cv, 4, 20);
    u16LE(cv, 6, 20);
    u16LE(cv, 8, 0x0800);
    u16LE(cv, 10, 0);
    u16LE(cv, 12, 0);
    u16LE(cv, 14, 0x5421);
    u32LE(cv, 16, crc);
    u32LE(cv, 20, data.length);
    u32LE(cv, 24, data.length);
    u16LE(cv, 28, nameBytes.length);
    u16LE(cv, 30, 0);
    u16LE(cv, 32, 0);
    u16LE(cv, 34, 0);
    u16LE(cv, 36, 0);
    u32LE(cv, 38, 0);
    u32LE(cv, 42, offset);
    cd.set(nameBytes, 46);
    centralParts.push(cd);

    offset += lh.length + data.length;
  }

  let cdSize = 0;
  for (const c of centralParts) cdSize += c.length;

  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  u32LE(ev, 0, 0x06054b50);
  u16LE(ev, 4, 0);
  u16LE(ev, 6, 0);
  u16LE(ev, 8, entries.length);
  u16LE(ev, 10, entries.length);
  u32LE(ev, 12, cdSize);
  u32LE(ev, 16, offset);
  u16LE(ev, 20, 0);

  const totalSize = offset + cdSize + eocd.length;
  const out = new Uint8Array(totalSize);
  let pos = 0;
  for (const p of localParts) {
    out.set(p, pos);
    pos += p.length;
  }
  for (const p of centralParts) {
    out.set(p, pos);
    pos += p.length;
  }
  out.set(eocd, pos);
  return out;
}
