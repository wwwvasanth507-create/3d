/**
 * AES-256-GCM Authenticated Chunk Encryption + RFC 7914 scrypt KDF
 * Exact mirror of nexcode/crypto.py:
 *   nonce = base_nonce (12B) XOR chunk_index (big-endian masked)
 *   AAD   = pack(">16sQIB", code_id_bytes, chunk_index, raw_len, chunk_flags)
 */

import {
  AES_NONCE_LEN,
  AES_SALT_LEN,
  SCRYPT_KEY_LEN,
  SCRYPT_N,
  SCRYPT_P,
  SCRYPT_R,
} from "./constants.js";
import { scrypt } from "./scrypt.js";

function bytesToBase64(bytes) {
  let s = "";
  for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
  return btoa(s);
}

function base64ToBytes(b64) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function getSubtle() {
  if (globalThis.crypto && globalThis.crypto.subtle) return globalThis.crypto.subtle;
  throw new Error("WebCrypto API (crypto.subtle) is unavailable in this context.");
}

function getRandomBytes(n) {
  const out = new Uint8Array(n);
  globalThis.crypto.getRandomValues(out);
  return out;
}

export class DecryptionError extends Error {
  constructor(msg) {
    super(msg);
    this.name = "DecryptionError";
  }
}

export class EncryptionContext {
  constructor(cryptoKey, salt, baseNonce, n = SCRYPT_N, r = SCRYPT_R, p = SCRYPT_P) {
    this.cryptoKey = cryptoKey;
    this.salt = salt;
    this.baseNonce = baseNonce;
    this.n = n;
    this.r = r;
    this.p = p;
  }

  static async create(password) {
    if (!password) throw new Error("Encryption password cannot be empty.");
    const salt = getRandomBytes(AES_SALT_LEN);
    const baseNonce = getRandomBytes(AES_NONCE_LEN);
    const rawKey = scrypt(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_KEY_LEN);
    const key = await getSubtle().importKey("raw", rawKey, { name: "AES-GCM" }, false, ["encrypt", "decrypt"]);
    rawKey.fill(0);
    return new EncryptionContext(key, salt, baseNonce, SCRYPT_N, SCRYPT_R, SCRYPT_P);
  }

  static async fromDescriptor(password, descriptor) {
    if (!password) {
      throw new DecryptionError("This NEXCODE is encrypted. A password is required to decode it.");
    }
    let salt, baseNonce, n, r, p;
    try {
      salt = base64ToBytes(descriptor.salt_b64);
      baseNonce = base64ToBytes(descriptor.base_nonce_b64);
      n = Number(descriptor.n ?? SCRYPT_N);
      r = Number(descriptor.r ?? SCRYPT_R);
      p = Number(descriptor.p ?? SCRYPT_P);
    } catch (err) {
      throw new DecryptionError(`Malformed encryption metadata: ${err.message}`);
    }
    if (salt.length !== AES_SALT_LEN || baseNonce.length !== AES_NONCE_LEN) {
      throw new DecryptionError("Invalid salt or nonce length in encryption metadata.");
    }
    if (n < 1024 || n > (1 << 20) || (n & (n - 1)) !== 0 || r < 1 || r > 64 || p < 1 || p > 16) {
      throw new DecryptionError("Unsafe or unsupported scrypt KDF parameters.");
    }
    const rawKey = scrypt(password, salt, n, r, p, SCRYPT_KEY_LEN);
    const key = await getSubtle().importKey("raw", rawKey, { name: "AES-GCM" }, false, ["encrypt", "decrypt"]);
    rawKey.fill(0);
    return new EncryptionContext(key, salt, baseNonce, n, r, p);
  }

  toDescriptor() {
    return {
      alg: "AES-256-GCM",
      kdf: "scrypt",
      salt_b64: bytesToBase64(this.salt),
      base_nonce_b64: bytesToBase64(this.baseNonce),
      n: this.n,
      r: this.r,
      p: this.p,
    };
  }

  _chunkNonce(chunkIndex) {
    let baseBig = 0n;
    for (let i = 0; i < AES_NONCE_LEN; i++) {
      baseBig = (baseBig << 8n) | BigInt(this.baseNonce[i]);
    }
    const xored = baseBig ^ BigInt(chunkIndex);
    const out = new Uint8Array(AES_NONCE_LEN);
    let tmp = xored;
    for (let i = AES_NONCE_LEN - 1; i >= 0; i--) {
      out[i] = Number(tmp & 0xffn);
      tmp >>= 8n;
    }
    return out;
  }

  static _chunkAAD(codeIdBytes, chunkIndex, rawLen, chunkFlags) {
    const aad = new Uint8Array(29);
    const dv = new DataView(aad.buffer);
    aad.set(codeIdBytes, 0);
    dv.setBigUint64(16, BigInt(chunkIndex), false);
    dv.setUint32(24, rawLen, false);
    aad[28] = chunkFlags & 0xff;
    return aad;
  }

  async encryptChunk(plaintext, codeIdBytes, chunkIndex, rawLen, chunkFlags) {
    const nonce = this._chunkNonce(chunkIndex);
    const aad = EncryptionContext._chunkAAD(codeIdBytes, chunkIndex, rawLen, chunkFlags);
    const ct = await getSubtle().encrypt(
      { name: "AES-GCM", iv: nonce, additionalData: aad, tagLength: 128 },
      this.cryptoKey,
      plaintext
    );
    return new Uint8Array(ct);
  }

  async decryptChunk(ciphertext, codeIdBytes, chunkIndex, rawLen, chunkFlags) {
    const nonce = this._chunkNonce(chunkIndex);
    const aad = EncryptionContext._chunkAAD(codeIdBytes, chunkIndex, rawLen, chunkFlags);
    try {
      const pt = await getSubtle().decrypt(
        { name: "AES-GCM", iv: nonce, additionalData: aad, tagLength: 128 },
        this.cryptoKey,
        ciphertext
      );
      return new Uint8Array(pt);
    } catch (_) {
      throw new DecryptionError(
        "Authentication failed: wrong password or corrupted encrypted payload."
      );
    }
  }
}
