/**
 * Pure-JS Integrity & Hashing Primitives (Zero dependencies)
 * - IEEE CRC-32 (exact match to Python zlib.crc32)
 * - Streaming incremental SHA-256 (FIPS 180-4) for bounded-RAM multi-GB hashing
 * - HMAC-SHA256 (RFC 2104) & PBKDF2-HMAC-SHA256 (RFC 2898) for scrypt KDF
 */

// -------- IEEE CRC-32 --------
const CRC_TABLE = new Uint32Array(256);
for (let i = 0; i < 256; i++) {
  let c = i;
  for (let k = 0; k < 8; k++) {
    c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
  }
  CRC_TABLE[i] = c >>> 0;
}

export function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) {
    c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

// -------- Helpers --------
export function bytesToHex(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i++) {
    s += bytes[i].toString(16).padStart(2, "0");
  }
  return s;
}

export function hexToBytes(hex) {
  const clean = hex.trim().toLowerCase();
  const out = new Uint8Array(clean.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(clean.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

export function concatBytes(parts) {
  let total = 0;
  for (let i = 0; i < parts.length; i++) total += parts[i].length;
  const out = new Uint8Array(total);
  let off = 0;
  for (let i = 0; i < parts.length; i++) {
    out.set(parts[i], off);
    off += parts[i].length;
  }
  return out;
}

export function bytesEqual(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) {
    if (a[i] !== b[i]) return false;
  }
  return true;
}

// -------- Streaming SHA-256 (FIPS 180-4) --------
const SHA256_K = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]);

const SHA256_INIT = new Uint32Array([
  0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
  0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
]);

export class Sha256 {
  constructor() {
    this._h = new Uint32Array(SHA256_INIT);
    this._buf = new Uint8Array(64);
    this._bufLen = 0;
    this._totalLen = 0; // byte length (supports up to 2^53 - 1 ≈ 9 PB)
    this._w = new Uint32Array(64);
    this._finalized = false;
  }

  _compress(block, offset) {
    const w = this._w;
    for (let i = 0; i < 16; i++) {
      const p = offset + i * 4;
      w[i] = ((block[p] << 24) | (block[p + 1] << 16) | (block[p + 2] << 8) | block[p + 3]) >>> 0;
    }
    for (let i = 16; i < 64; i++) {
      const x = w[i - 15];
      const s0 = (((x >>> 7) | (x << 25)) ^ ((x >>> 18) | (x << 14)) ^ (x >>> 3)) >>> 0;
      const y = w[i - 2];
      const s1 = (((y >>> 17) | (y << 15)) ^ ((y >>> 19) | (y << 13)) ^ (y >>> 10)) >>> 0;
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
    }

    const h = this._h;
    let a = h[0], b = h[1], c = h[2], d = h[3];
    let e = h[4], f = h[5], g = h[6], hh = h[7];

    for (let i = 0; i < 64; i++) {
      const S1 = (((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7))) >>> 0;
      const ch = ((e & f) ^ ((~e) & g)) >>> 0;
      const temp1 = (hh + S1 + ch + SHA256_K[i] + w[i]) >>> 0;
      const S0 = (((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10))) >>> 0;
      const maj = ((a & b) ^ (a & c) ^ (b & c)) >>> 0;
      const temp2 = (S0 + maj) >>> 0;

      hh = g;
      g = f;
      f = e;
      e = (d + temp1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) >>> 0;
    }

    h[0] = (h[0] + a) >>> 0;
    h[1] = (h[1] + b) >>> 0;
    h[2] = (h[2] + c) >>> 0;
    h[3] = (h[3] + d) >>> 0;
    h[4] = (h[4] + e) >>> 0;
    h[5] = (h[5] + f) >>> 0;
    h[6] = (h[6] + g) >>> 0;
    h[7] = (h[7] + hh) >>> 0;
  }

  update(data) {
    if (this._finalized) throw new Error("Sha256 already finalized.");
    const input = data instanceof Uint8Array ? data : new Uint8Array(data);
    let offset = 0;
    let remaining = input.length;
    this._totalLen += remaining;

    if (this._bufLen > 0) {
      const take = Math.min(64 - this._bufLen, remaining);
      this._buf.set(input.subarray(0, take), this._bufLen);
      this._bufLen += take;
      offset += take;
      remaining -= take;
      if (this._bufLen === 64) {
        this._compress(this._buf, 0);
        this._bufLen = 0;
      }
    }

    while (remaining >= 64) {
      this._compress(input, offset);
      offset += 64;
      remaining -= 64;
    }

    if (remaining > 0) {
      this._buf.set(input.subarray(offset), 0);
      this._bufLen = remaining;
    }
    return this;
  }

  digest() {
    if (!this._finalized) {
      const bitLen = this._totalLen * 8;
      this._buf[this._bufLen++] = 0x80;
      if (this._bufLen > 56) {
        this._buf.fill(0, this._bufLen, 64);
        this._compress(this._buf, 0);
        this._bufLen = 0;
      }
      this._buf.fill(0, this._bufLen, 56);
      const hi = Math.floor(bitLen / 0x100000000) >>> 0;
      const lo = bitLen >>> 0;
      this._buf[56] = (hi >>> 24) & 0xff;
      this._buf[57] = (hi >>> 16) & 0xff;
      this._buf[58] = (hi >>> 8) & 0xff;
      this._buf[59] = hi & 0xff;
      this._buf[60] = (lo >>> 24) & 0xff;
      this._buf[61] = (lo >>> 16) & 0xff;
      this._buf[62] = (lo >>> 8) & 0xff;
      this._buf[63] = lo & 0xff;
      this._compress(this._buf, 0);
      this._finalized = true;
    }

    const out = new Uint8Array(32);
    for (let i = 0; i < 8; i++) {
      const v = this._h[i];
      out[i * 4] = (v >>> 24) & 0xff;
      out[i * 4 + 1] = (v >>> 16) & 0xff;
      out[i * 4 + 2] = (v >>> 8) & 0xff;
      out[i * 4 + 3] = v & 0xff;
    }
    return out;
  }

  hex() {
    return bytesToHex(this.digest());
  }
}

export function sha256(bytes) {
  return new Sha256().update(bytes).digest();
}

export function sha256Hex(bytes) {
  return bytesToHex(sha256(bytes));
}

// -------- HMAC-SHA256 (RFC 2104) --------
export function hmacSha256(key, data) {
  const k = key.length > 64 ? sha256(key) : key;
  const ipad = new Uint8Array(64);
  const opad = new Uint8Array(64);
  ipad.fill(0x36);
  opad.fill(0x5c);
  for (let i = 0; i < k.length; i++) {
    ipad[i] ^= k[i];
    opad[i] ^= k[i];
  }
  const inner = new Sha256().update(ipad).update(data).digest();
  return new Sha256().update(opad).update(inner).digest();
}

// -------- PBKDF2-HMAC-SHA256 (RFC 2898) --------
export function pbkdf2Sha256(password, salt, iterations, dkLen) {
  const blocks = Math.ceil(dkLen / 32);
  const dk = new Uint8Array(blocks * 32);
  const saltBlock = new Uint8Array(salt.length + 4);
  saltBlock.set(salt, 0);

  for (let b = 1; b <= blocks; b++) {
    saltBlock[salt.length] = (b >>> 24) & 0xff;
    saltBlock[salt.length + 1] = (b >>> 16) & 0xff;
    saltBlock[salt.length + 2] = (b >>> 8) & 0xff;
    saltBlock[salt.length + 3] = b & 0xff;

    let u = hmacSha256(password, saltBlock);
    const t = new Uint8Array(u);
    for (let i = 1; i < iterations; i++) {
      u = hmacSha256(password, u);
      for (let j = 0; j < 32; j++) t[j] ^= u[j];
    }
    dk.set(t, (b - 1) * 32);
  }
  return dk.subarray(0, dkLen);
}
