/**
 * Pure-JS GF(2^8) Reed-Solomon Error Correction Codec
 * Exact mirror of nexcode/ecc.py (primitive polynomial 0x11D, generator root alpha^0,
 * round-robin byte interleaving for burst damage resilience).
 */

import { MAX_RS_BLOCK_SIZE } from "./constants.js";

const GF_EXP = new Uint8Array(512);
const GF_LOG = new Uint8Array(256);

(function initTables() {
  let x = 1;
  for (let i = 0; i < 255; i++) {
    GF_EXP[i] = x;
    GF_LOG[x] = i;
    x <<= 1;
    if (x & 0x100) x ^= 0x11d;
  }
  for (let i = 255; i < 512; i++) {
    GF_EXP[i] = GF_EXP[i - 255];
  }
})();

function gfMul(x, y) {
  if (x === 0 || y === 0) return 0;
  return GF_EXP[GF_LOG[x] + GF_LOG[y]];
}

function gfDiv(x, y) {
  if (y === 0) throw new Error("GF(2^8) division by zero");
  if (x === 0) return 0;
  return GF_EXP[(GF_LOG[x] + 255 - GF_LOG[y]) % 255];
}

function gfPow(x, power) {
  let p = (GF_LOG[x] * power) % 255;
  if (p < 0) p += 255;
  return GF_EXP[p];
}

function gfInv(x) {
  if (x === 0) throw new Error("GF(2^8) inverse of zero");
  return GF_EXP[255 - GF_LOG[x]];
}

function polyMul(p, q) {
  const r = new Array(p.length + q.length - 1).fill(0);
  for (let j = 0; j < q.length; j++) {
    const qj = q[j];
    if (qj === 0) continue;
    const lq = GF_LOG[qj];
    for (let i = 0; i < p.length; i++) {
      const pi = p[i];
      if (pi !== 0) r[i + j] ^= GF_EXP[GF_LOG[pi] + lq];
    }
  }
  return r;
}

function polyScale(p, x) {
  if (x === 0) return new Array(p.length).fill(0);
  const lx = GF_LOG[x];
  return p.map((c) => (c === 0 ? 0 : GF_EXP[GF_LOG[c] + lx]));
}

function polyAdd(p, q) {
  const length = Math.max(p.length, q.length);
  const r = new Array(length).fill(0);
  for (let i = 0; i < p.length; i++) r[i + length - p.length] = p[i];
  for (let i = 0; i < q.length; i++) r[i + length - q.length] ^= q[i];
  return r;
}

function polyEval(p, x) {
  let y = p[0];
  const lx = x !== 0 ? GF_LOG[x] : -1;
  for (let i = 1; i < p.length; i++) {
    const c = p[i];
    y = (y !== 0 && lx >= 0) ? (GF_EXP[GF_LOG[y] + lx] ^ c) : c;
  }
  return y;
}

function polyDiv(dividend, divisor) {
  const msgOut = dividend.slice();
  const limit = dividend.length - (divisor.length - 1);
  for (let i = 0; i < limit; i++) {
    const coef = msgOut[i];
    if (coef !== 0) {
      for (let j = 1; j < divisor.length; j++) {
        if (divisor[j] !== 0) msgOut[i + j] ^= gfMul(divisor[j], coef);
      }
    }
  }
  const sep = msgOut.length - (divisor.length - 1);
  return [msgOut.slice(0, sep), msgOut.slice(sep)];
}

const GEN_CACHE = new Map();
function getGenerator(nsym) {
  if (!GEN_CACHE.has(nsym)) {
    let g = [1];
    for (let i = 0; i < nsym; i++) g = polyMul(g, [1, GF_EXP[i]]);
    GEN_CACHE.set(nsym, g);
  }
  return GEN_CACHE.get(nsym);
}

export class ReedSolomonError extends Error {
  constructor(msg) {
    super(msg);
    this.name = "ReedSolomonError";
  }
}

export function rsEncodeBlock(data, nsym) {
  if (nsym <= 0) return new Uint8Array(0);
  if (data.length + nsym > MAX_RS_BLOCK_SIZE) {
    throw new Error(`RS block too large: ${data.length} + ${nsym} > ${MAX_RS_BLOCK_SIZE}`);
  }
  const gen = getGenerator(nsym);
  const msgOut = new Uint8Array(data.length + nsym);
  msgOut.set(data, 0);
  for (let i = 0; i < data.length; i++) {
    const coef = msgOut[i];
    if (coef !== 0) {
      const lcoef = GF_LOG[coef];
      for (let j = 1; j < gen.length; j++) {
        const gj = gen[j];
        if (gj !== 0) msgOut[i + j] ^= GF_EXP[GF_LOG[gj] + lcoef];
      }
    }
  }
  return msgOut.slice(data.length);
}

function calcSyndromes(msg, nsym) {
  const arr = Array.from(msg);
  const synd = [0];
  for (let i = 0; i < nsym; i++) synd.push(polyEval(arr, GF_EXP[i]));
  return synd;
}

function findErrorLocator(synd, nsym) {
  let errLoc = [1];
  let oldLoc = [1];
  const syndShift = synd.length - nsym;
  for (let i = 0; i < nsym; i++) {
    const k = i + syndShift;
    let delta = synd[k];
    for (let j = 1; j < errLoc.length; j++) {
      delta ^= gfMul(errLoc[errLoc.length - 1 - j], synd[k - j]);
    }
    oldLoc = oldLoc.concat([0]);
    if (delta !== 0) {
      if (oldLoc.length > errLoc.length) {
        const newLoc = polyScale(oldLoc, delta);
        oldLoc = polyScale(errLoc, gfInv(delta));
        errLoc = newLoc;
      }
      errLoc = polyAdd(errLoc, polyScale(oldLoc, delta));
    }
  }
  while (errLoc.length > 0 && errLoc[0] === 0) errLoc.shift();
  const errs = errLoc.length - 1;
  if (errs * 2 > nsym) {
    throw new ReedSolomonError(`Too many errors to correct (${errs} > ${nsym >> 1}).`);
  }
  return errLoc;
}

function findErrors(errLocRev, msgLen) {
  const errs = errLocRev.length - 1;
  const errPos = [];
  for (let i = 0; i < msgLen; i++) {
    if (polyEval(errLocRev, gfPow(2, i)) === 0) {
      errPos.push(msgLen - 1 - i);
    }
  }
  if (errPos.length !== errs) {
    throw new ReedSolomonError("Unable to locate all errors in Reed-Solomon codeword.");
  }
  return errPos;
}

function findErrataLocator(ePos) {
  let eLoc = [1];
  for (const i of ePos) eLoc = polyMul(eLoc, polyAdd([1], [gfPow(2, i), 0]));
  return eLoc;
}

function findErrorEvaluator(syndRev, errLoc, nsym) {
  const zeros = new Array(nsym + 1).fill(0);
  const [, rem] = polyDiv(polyMul(syndRev, errLoc), [1].concat(zeros));
  return rem;
}

function correctErrata(msgIn, synd, errPos) {
  const coefPos = errPos.map((p) => msgIn.length - 1 - p);
  const errLoc = findErrataLocator(coefPos);
  const errEval = findErrorEvaluator(synd.slice().reverse(), errLoc, errLoc.length - 1).reverse();

  const xList = coefPos.map((c) => gfPow(2, -(255 - c)));
  const e = new Uint8Array(msgIn.length);
  const errEvalRev = errEval.slice().reverse();

  for (let i = 0; i < xList.length; i++) {
    const xi = xList[i];
    const xiInv = gfInv(xi);
    let errLocPrime = 1;
    for (let j = 0; j < xList.length; j++) {
      if (j !== i) errLocPrime = gfMul(errLocPrime, 1 ^ gfMul(xiInv, xList[j]));
    }
    const y = gfMul(gfPow(xi, 1), polyEval(errEvalRev, xiInv));
    if (errLocPrime === 0) throw new ReedSolomonError("Error locator derivative is zero.");
    e[errPos[i]] = gfDiv(y, errLocPrime);
  }

  const out = new Uint8Array(msgIn.length);
  for (let i = 0; i < msgIn.length; i++) out[i] = msgIn[i] ^ e[i];
  return out;
}

export function rsDecodeBlock(codeword, nsym) {
  if (nsym <= 0) return { data: codeword, correctedSymbols: 0 };
  if (codeword.length > MAX_RS_BLOCK_SIZE || codeword.length <= nsym) {
    throw new ReedSolomonError(`Invalid RS codeword length: ${codeword.length} (nsym=${nsym})`);
  }
  const synd = calcSyndromes(codeword, nsym);
  if (Math.max(...synd) === 0) {
    return { data: codeword.slice(0, codeword.length - nsym), correctedSymbols: 0 };
  }
  const errLoc = findErrorLocator(synd, nsym);
  const errPos = findErrors(errLoc.slice().reverse(), codeword.length);
  const corrected = correctErrata(codeword, synd, errPos);
  const verify = calcSyndromes(corrected, nsym);
  if (Math.max(...verify) !== 0) {
    throw new ReedSolomonError("Reed-Solomon verification failed after error correction.");
  }
  return { data: corrected.slice(0, corrected.length - nsym), correctedSymbols: errPos.length };
}

export function rsExpectedParityLen(dataLen, nsym) {
  if (nsym <= 0 || dataLen <= 0) return 0;
  const maxData = MAX_RS_BLOCK_SIZE - nsym;
  return Math.ceil(dataLen / maxData) * nsym;
}

export function rsInterleavedEncode(data, nsym) {
  if (nsym <= 0 || data.length === 0) return new Uint8Array(0);
  const maxData = MAX_RS_BLOCK_SIZE - nsym;
  const parts = [];
  let total = 0;
  for (let off = 0; off < data.length; off += maxData) {
    const blk = data.subarray(off, Math.min(data.length, off + maxData));
    const p = rsEncodeBlock(blk, nsym);
    parts.push(p);
    total += p.length;
  }
  const out = new Uint8Array(total);
  let pos = 0;
  for (const p of parts) {
    out.set(p, pos);
    pos += p.length;
  }
  return out;
}

export function rsInterleavedDecode(data, parity, nsym) {
  if (nsym <= 0 || data.length === 0) return { data, correctedSymbols: 0 };
  const expected = rsExpectedParityLen(data.length, nsym);
  if (parity.length !== expected) {
    throw new ReedSolomonError(`ECC parity length mismatch: got ${parity.length}, expected ${expected}`);
  }
  const maxData = MAX_RS_BLOCK_SIZE - nsym;
  const repaired = new Uint8Array(data.length);
  let totalCorrected = 0;
  let pOff = 0;
  for (let off = 0; off < data.length; off += maxData) {
    const end = Math.min(data.length, off + maxData);
    const blk = data.subarray(off, end);
    const pBlk = parity.subarray(pOff, pOff + nsym);
    pOff += nsym;
    const cw = new Uint8Array(blk.length + nsym);
    cw.set(blk, 0);
    cw.set(pBlk, blk.length);
    const res = rsDecodeBlock(cw, nsym);
    repaired.set(res.data, off);
    totalCorrected += res.correctedSymbols;
  }
  return { data: repaired, correctedSymbols: totalCorrected };
}

export function rsFrameExpectedLen(dataLen, nsym) {
  return dataLen + rsExpectedParityLen(dataLen, nsym);
}

export function rsFrameEncode(data, nsym) {
  if (nsym <= 0 || data.length === 0) return data;
  const maxData = MAX_RS_BLOCK_SIZE - nsym;
  const codewords = [];
  let maxCwLen = 0;
  let totalLen = 0;
  for (let off = 0; off < data.length; off += maxData) {
    const blk = data.subarray(off, Math.min(data.length, off + maxData));
    const parity = rsEncodeBlock(blk, nsym);
    const cw = new Uint8Array(blk.length + parity.length);
    cw.set(blk, 0);
    cw.set(parity, blk.length);
    codewords.push(cw);
    if (cw.length > maxCwLen) maxCwLen = cw.length;
    totalLen += cw.length;
  }
  const out = new Uint8Array(totalLen);
  let idx = 0;
  for (let pos = 0; pos < maxCwLen; pos++) {
    for (let c = 0; c < codewords.length; c++) {
      if (pos < codewords[c].length) out[idx++] = codewords[c][pos];
    }
  }
  return out;
}

export function rsFrameDecode(interleaved, originalLen, nsym) {
  if (nsym <= 0 || originalLen === 0) {
    return { data: interleaved.slice(0, originalLen), correctedSymbols: 0 };
  }
  const expectedTotal = rsFrameExpectedLen(originalLen, nsym);
  if (interleaved.length < expectedTotal) {
    throw new ReedSolomonError(`Truncated RS frame: got ${interleaved.length}, expected ${expectedTotal}`);
  }
  const maxData = MAX_RS_BLOCK_SIZE - nsym;
  const cwLengths = [];
  let rem = originalLen;
  while (rem > 0) {
    const take = Math.min(maxData, rem);
    cwLengths.push(take + nsym);
    rem -= take;
  }
  const codewords = cwLengths.map((len) => new Uint8Array(len));
  const maxCwLen = Math.max(...cwLengths);
  let idx = 0;
  for (let pos = 0; pos < maxCwLen; pos++) {
    for (let c = 0; c < cwLengths.length; c++) {
      if (pos < cwLengths[c]) codewords[c][pos] = interleaved[idx++];
    }
  }
  const out = new Uint8Array(originalLen);
  let outOff = 0;
  let totalCorrected = 0;
  for (const cw of codewords) {
    const res = rsDecodeBlock(cw, nsym);
    out.set(res.data, outOff);
    outOff += res.data.length;
    totalCorrected += res.correctedSymbols;
  }
  return { data: out, correctedSymbols: totalCorrected };
}
