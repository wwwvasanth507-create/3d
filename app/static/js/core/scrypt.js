/**
 * Pure-JS RFC 7914 scrypt Key Derivation Function
 * Byte-for-byte compatible with Python `cryptography.hazmat.primitives.kdf.scrypt.Scrypt`.
 * Uses Uint32Array typed buffers and inlined Salsa20/8 for fast browser execution.
 */

import { pbkdf2Sha256 } from "./hash.js";

function salsa20_8(b, off, x) {
  for (let i = 0; i < 16; i++) x[i] = b[off + i];

  for (let i = 0; i < 8; i += 2) {
    // Column round
    let t = (x[0] + x[12]) | 0; x[4] ^= (t << 7) | (t >>> 25);
    t = (x[4] + x[0]) | 0;  x[8] ^= (t << 9) | (t >>> 23);
    t = (x[8] + x[4]) | 0;  x[12] ^= (t << 13) | (t >>> 19);
    t = (x[12] + x[8]) | 0; x[0] ^= (t << 18) | (t >>> 14);

    t = (x[5] + x[1]) | 0;  x[9] ^= (t << 7) | (t >>> 25);
    t = (x[9] + x[5]) | 0;  x[13] ^= (t << 9) | (t >>> 23);
    t = (x[13] + x[9]) | 0; x[1] ^= (t << 13) | (t >>> 19);
    t = (x[1] + x[13]) | 0; x[5] ^= (t << 18) | (t >>> 14);

    t = (x[10] + x[6]) | 0;  x[14] ^= (t << 7) | (t >>> 25);
    t = (x[14] + x[10]) | 0; x[2] ^= (t << 9) | (t >>> 23);
    t = (x[2] + x[14]) | 0;  x[6] ^= (t << 13) | (t >>> 19);
    t = (x[6] + x[2]) | 0;   x[10] ^= (t << 18) | (t >>> 14);

    t = (x[15] + x[11]) | 0; x[3] ^= (t << 7) | (t >>> 25);
    t = (x[3] + x[15]) | 0;  x[7] ^= (t << 9) | (t >>> 23);
    t = (x[7] + x[3]) | 0;   x[11] ^= (t << 13) | (t >>> 19);
    t = (x[11] + x[7]) | 0;  x[15] ^= (t << 18) | (t >>> 14);

    // Row round
    t = (x[0] + x[3]) | 0; x[1] ^= (t << 7) | (t >>> 25);
    t = (x[1] + x[0]) | 0; x[2] ^= (t << 9) | (t >>> 23);
    t = (x[2] + x[1]) | 0; x[3] ^= (t << 13) | (t >>> 19);
    t = (x[3] + x[2]) | 0; x[0] ^= (t << 18) | (t >>> 14);

    t = (x[5] + x[4]) | 0; x[6] ^= (t << 7) | (t >>> 25);
    t = (x[6] + x[5]) | 0; x[7] ^= (t << 9) | (t >>> 23);
    t = (x[7] + x[6]) | 0; x[4] ^= (t << 13) | (t >>> 19);
    t = (x[4] + x[7]) | 0; x[5] ^= (t << 18) | (t >>> 14);

    t = (x[10] + x[9]) | 0;  x[11] ^= (t << 7) | (t >>> 25);
    t = (x[11] + x[10]) | 0; x[8] ^= (t << 9) | (t >>> 23);
    t = (x[8] + x[11]) | 0;  x[9] ^= (t << 13) | (t >>> 19);
    t = (x[9] + x[8]) | 0;   x[10] ^= (t << 18) | (t >>> 14);

    t = (x[15] + x[14]) | 0; x[12] ^= (t << 7) | (t >>> 25);
    t = (x[12] + x[15]) | 0; x[13] ^= (t << 9) | (t >>> 23);
    t = (x[13] + x[12]) | 0; x[14] ^= (t << 13) | (t >>> 19);
    t = (x[14] + x[13]) | 0; x[15] ^= (t << 18) | (t >>> 14);
  }

  for (let i = 0; i < 16; i++) b[off + i] = (b[off + i] + x[i]) >>> 0;
}

function blockMix(B, Y, r, tmp, x) {
  const twoR = r * 2;
  // tmp = B[2r - 1]
  const lastOff = (twoR - 1) * 16;
  for (let k = 0; k < 16; k++) tmp[k] = B[lastOff + k];

  for (let i = 0; i < twoR; i++) {
    const bOff = i * 16;
    for (let k = 0; k < 16; k++) tmp[k] ^= B[bOff + k];
    salsa20_8(tmp, 0, x);
    // Even indices go to first half of Y, odd indices to second half
    const yIdx = (i & 1) === 0 ? (i >> 1) : (r + (i >> 1));
    const yOff = yIdx * 16;
    for (let k = 0; k < 16; k++) Y[yOff + k] = tmp[k];
  }
  B.set(Y);
}

function romix(B, N, r) {
  const blockWords = 32 * r;
  const V = new Uint32Array(N * blockWords);
  const Y = new Uint32Array(blockWords);
  const tmp = new Uint32Array(16);
  const x = new Uint32Array(16);
  const nMask = N - 1;
  const intOff = (2 * r - 1) * 16;

  for (let i = 0; i < N; i++) {
    V.set(B, i * blockWords);
    blockMix(B, Y, r, tmp, x);
  }

  for (let i = 0; i < N; i++) {
    const j = B[intOff] & nMask;
    const vOff = j * blockWords;
    for (let k = 0; k < blockWords; k++) B[k] ^= V[vOff + k];
    blockMix(B, Y, r, tmp, x);
  }
}

/**
 * Derive a key using RFC 7914 scrypt.
 * @param {Uint8Array|string} password
 * @param {Uint8Array} salt
 * @param {number} N  Cost factor (power of 2, e.g. 16384)
 * @param {number} r  Block size (e.g. 8)
 * @param {number} p  Parallelization (e.g. 1)
 * @param {number} dkLen Derived key length in bytes (e.g. 32)
 * @returns {Uint8Array}
 */
export function scrypt(password, salt, N, r, p, dkLen) {
  if (N < 2 || (N & (N - 1)) !== 0) throw new Error("scrypt N must be a power of 2 >= 2.");
  if (r < 1 || p < 1 || dkLen < 1) throw new Error("Invalid scrypt parameters.");

  const pwBytes = typeof password === "string" ? new TextEncoder().encode(password) : password;
  const blockBytes = 128 * r;
  const B = pbkdf2Sha256(pwBytes, salt, 1, p * blockBytes);

  // Convert each p-slice to little-endian Uint32Array for fast ROMix
  const blockWords = 32 * r;
  const u32 = new Uint32Array(blockWords);
  for (let i = 0; i < p; i++) {
    const byteOff = i * blockBytes;
    const dv = new DataView(B.buffer, B.byteOffset + byteOff, blockBytes);
    for (let w = 0; w < blockWords; w++) {
      u32[w] = dv.getUint32(w * 4, true);
    }
    romix(u32, N, r);
    for (let w = 0; w < blockWords; w++) {
      dv.setUint32(w * 4, u32[w], true);
    }
  }

  return pbkdf2Sha256(pwBytes, B, 1, dkLen);
}
