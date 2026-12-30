"""Pure-Python GF(2^8) Reed-Solomon Error Correction Codec + integrity utilities.

Uses the standard QR/CCSDS primitive polynomial x^8 + x^4 + x^3 + x^2 + 1 (0x11D)
with generator root alpha^0. This is an established coding-theory algorithm (Reed &
Solomon, 1960), not a claim of mathematical novelty.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

from .constants import MAX_RS_BLOCK_SIZE

# GF(2^8) tables (primitive polynomial 0x11D)
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256


def _init_tables() -> None:
    x = 1
    for i in range(255):
        _GF_EXP[i] = x
        _GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        _GF_EXP[i] = _GF_EXP[i - 255]


_init_tables()


def _gf_mul(x: int, y: int) -> int:
    if x == 0 or y == 0:
        return 0
    return _GF_EXP[_GF_LOG[x] + _GF_LOG[y]]


def _gf_div(x: int, y: int) -> int:
    if y == 0:
        raise ZeroDivisionError("GF(2^8) division by zero")
    if x == 0:
        return 0
    return _GF_EXP[(_GF_LOG[x] + 255 - _GF_LOG[y]) % 255]


def _gf_pow(x: int, power: int) -> int:
    return _GF_EXP[(_GF_LOG[x] * power) % 255]


def _gf_inv(x: int) -> int:
    if x == 0:
        raise ZeroDivisionError("GF(2^8) inverse of zero")
    return _GF_EXP[255 - _GF_LOG[x]]


def _poly_mul(p: list[int], q: list[int]) -> list[int]:
    r = [0] * (len(p) + len(q) - 1)
    for j in range(len(q)):
        qj = q[j]
        if qj == 0:
            continue
        for i in range(len(p)):
            pi = p[i]
            if pi != 0:
                r[i + j] ^= _GF_EXP[_GF_LOG[pi] + _GF_LOG[qj]]
    return r


def _poly_scale(p: list[int], x: int) -> list[int]:
    if x == 0:
        return [0] * len(p)
    lx = _GF_LOG[x]
    return [0 if c == 0 else _GF_EXP[_GF_LOG[c] + lx] for c in p]


def _poly_add(p: list[int], q: list[int]) -> list[int]:
    length = max(len(p), len(q))
    r = [0] * length
    for i in range(len(p)):
        r[i + length - len(p)] = p[i]
    for i in range(len(q)):
        r[i + length - len(q)] ^= q[i]
    return r


def _poly_eval(p: list[int], x: int) -> int:
    y = p[0]
    lx = _GF_LOG[x] if x != 0 else -1
    for c in p[1:]:
        if y != 0 and lx >= 0:
            y = _GF_EXP[_GF_LOG[y] + lx] ^ c
        else:
            y = c
    return y


def _generator_poly(nsym: int) -> list[int]:
    g = [1]
    for i in range(nsym):
        g = _poly_mul(g, [1, _GF_EXP[i]])
    return g


_GEN_CACHE: dict[int, list[int]] = {}


def _get_generator(nsym: int) -> list[int]:
    if nsym not in _GEN_CACHE:
        _GEN_CACHE[nsym] = _generator_poly(nsym)
    return _GEN_CACHE[nsym]


class ReedSolomonError(ValueError):
    """Raised when a codeword has more errors than the parity symbols can correct."""


@dataclass
class RSDecodeResult:
    data: bytes
    corrected_symbols: int


def rs_encode_block(data: bytes, nsym: int) -> bytes:
    """Compute `nsym` Reed-Solomon parity bytes for a single data block."""
    if nsym <= 0:
        return b""
    if len(data) + nsym > MAX_RS_BLOCK_SIZE:
        raise ValueError(f"RS block too large: {len(data)} + {nsym} > {MAX_RS_BLOCK_SIZE}")
    gen = _get_generator(nsym)
    msg_out = bytearray(data) + bytearray(nsym)
    # Synthetic polynomial division
    for i in range(len(data)):
        coef = msg_out[i]
        if coef != 0:
            lcoef = _GF_LOG[coef]
            for j in range(1, len(gen)):
                gj = gen[j]
                if gj != 0:
                    msg_out[i + j] ^= _GF_EXP[_GF_LOG[gj] + lcoef]
    return bytes(msg_out[len(data):])


def _rs_calc_syndromes(msg: bytes | bytearray, nsym: int) -> list[int]:
    synd = [0] * nsym
    for i in range(nsym):
        synd[i] = _poly_eval(list(msg), _GF_EXP[i])
    return [0] + synd


def _rs_find_error_locator(synd: list[int], nsym: int) -> list[int]:
    err_loc = [1]
    old_loc = [1]
    synd_shift = len(synd) - nsym
    for i in range(nsym):
        k = i + synd_shift
        delta = synd[k]
        for j in range(1, len(err_loc)):
            delta ^= _gf_mul(err_loc[-(j + 1)], synd[k - j])
        old_loc = old_loc + [0]
        if delta != 0:
            if len(old_loc) > len(err_loc):
                new_loc = _poly_scale(old_loc, delta)
                old_loc = _poly_scale(err_loc, _gf_inv(delta))
                err_loc = new_loc
            err_loc = _poly_add(err_loc, _poly_scale(old_loc, delta))

    # Drop leading zeros
    while len(err_loc) > 0 and err_loc[0] == 0:
        err_loc.pop(0)
    errs = len(err_loc) - 1
    if errs * 2 > nsym:
        raise ReedSolomonError(f"Too many errors to correct ({errs} > {nsym // 2}).")
    return err_loc


def _rs_find_errors(err_loc: list[int], msg_len: int) -> list[int]:
    errs = len(err_loc) - 1
    err_pos = []
    for i in range(msg_len):
        if _poly_eval(err_loc, _gf_pow(2, i)) == 0:
            err_pos.append(msg_len - 1 - i)
    if len(err_pos) != errs:
        raise ReedSolomonError("Unable to locate all errors in Reed-Solomon codeword.")
    return err_pos


def _rs_find_errata_locator(e_pos: list[int]) -> list[int]:
    e_loc = [1]
    for i in e_pos:
        e_loc = _poly_mul(e_loc, _poly_add([1], [_gf_pow(2, i), 0]))
    return e_loc


def _rs_find_error_evaluator(synd: list[int], err_loc: list[int], nsym: int) -> list[int]:
    _, remainder = _poly_div(_poly_mul(synd, err_loc), [1] + [0] * (nsym + 1))
    return remainder


def _poly_div(dividend: list[int], divisor: list[int]) -> tuple[list[int], list[int]]:
    msg_out = list(dividend)
    for i in range(len(dividend) - (len(divisor) - 1)):
        coef = msg_out[i]
        if coef != 0:
            for j in range(1, len(divisor)):
                if divisor[j] != 0:
                    msg_out[i + j] ^= _gf_mul(divisor[j], coef)
    separator = -(len(divisor) - 1)
    return msg_out[:separator], msg_out[separator:]


def _rs_correct_errata(msg_in: bytearray, synd: list[int], err_pos: list[int]) -> bytearray:
    coef_pos = [len(msg_in) - 1 - p for p in err_pos]
    err_loc = _rs_find_errata_locator(coef_pos)
    err_eval = _rs_find_error_evaluator(synd[::-1], err_loc, len(err_loc) - 1)[::-1]

    x_list = []
    for c in coef_pos:
        l = 255 - c
        x_list.append(_gf_pow(2, -l))

    e = bytearray(len(msg_in))
    for i, xi in enumerate(x_list):
        xi_inv = _gf_inv(xi)
        err_loc_prime = 1
        for j in range(len(x_list)):
            if j != i:
                err_loc_prime = _gf_mul(err_loc_prime, 1 ^ _gf_mul(xi_inv, x_list[j]))
        y = _poly_eval(err_eval[::-1], xi_inv)
        y = _gf_mul(_gf_pow(xi, 1), y)
        if err_loc_prime == 0:
            raise ReedSolomonError("Error locator derivative is zero.")
        e[err_pos[i]] = _gf_div(y, err_loc_prime)

    return bytearray(m ^ ei for m, ei in zip(msg_in, e))


def rs_decode_block(codeword: bytes, nsym: int) -> RSDecodeResult:
    """Verify and repair a single codeword (`data + parity`)."""
    if nsym <= 0:
        return RSDecodeResult(data=codeword, corrected_symbols=0)
    if len(codeword) > MAX_RS_BLOCK_SIZE or len(codeword) <= nsym:
        raise ReedSolomonError(f"Invalid RS codeword length: {len(codeword)} (nsym={nsym})")

    synd = _rs_calc_syndromes(codeword, nsym)
    if max(synd) == 0:
        return RSDecodeResult(data=codeword[:-nsym], corrected_symbols=0)

    msg = bytearray(codeword)
    err_loc = _rs_find_error_locator(synd, nsym)
    err_pos = _rs_find_errors(err_loc[::-1], len(msg))
    corrected = _rs_correct_errata(msg, synd, err_pos)

    # Re-verify syndromes
    verify_synd = _rs_calc_syndromes(corrected, nsym)
    if max(verify_synd) != 0:
        raise ReedSolomonError("Reed-Solomon verification failed after error correction.")

    return RSDecodeResult(data=bytes(corrected[:-nsym]), corrected_symbols=len(err_pos))


def rs_interleaved_encode(data: bytes, nsym: int) -> bytes:
    """Encode arbitrary-length bytes using block-partitioned RS(<=255, k) parity.

    Returns the concatenated parity bytes only (suitable for separate ECC streams
    or appending right after `data`).
    """
    if nsym <= 0 or not data:
        return b""
    max_data = MAX_RS_BLOCK_SIZE - nsym
    parity_parts = []
    for offset in range(0, len(data), max_data):
        block = data[offset:offset + max_data]
        parity_parts.append(rs_encode_block(block, nsym))
    return b"".join(parity_parts)


def rs_expected_parity_len(data_len: int, nsym: int) -> int:
    """Exact parity byte count produced by `rs_interleaved_encode`."""
    if nsym <= 0 or data_len <= 0:
        return 0
    max_data = MAX_RS_BLOCK_SIZE - nsym
    blocks = (data_len + max_data - 1) // max_data
    return blocks * nsym


def rs_interleaved_decode(data: bytes, parity: bytes, nsym: int) -> RSDecodeResult:
    """Decode and repair arbitrary-length bytes using separate parity bytes."""
    if nsym <= 0 or not data:
        return RSDecodeResult(data=data, corrected_symbols=0)
    expected = rs_expected_parity_len(len(data), nsym)
    if len(parity) != expected:
        raise ReedSolomonError(f"ECC parity length mismatch: got {len(parity)}, expected {expected}")

    max_data = MAX_RS_BLOCK_SIZE - nsym
    repaired_parts = []
    total_corrected = 0
    p_offset = 0
    for offset in range(0, len(data), max_data):
        block = data[offset:offset + max_data]
        p_block = parity[p_offset:p_offset + nsym]
        p_offset += nsym
        res = rs_decode_block(block + p_block, nsym)
        repaired_parts.append(res.data)
        total_corrected += res.corrected_symbols
    return RSDecodeResult(data=b"".join(repaired_parts), corrected_symbols=total_corrected)


def rs_frame_encode(data: bytes, nsym: int) -> bytes:
    """Encode arbitrary-length bytes into RS-protected frame (byte-interleaved!).

    Interleaving spreads burst damage (scratches, glare, JPEG blocks) evenly across
    multiple RS codewords so error correction handles spatial clusters robustly.
    """
    if nsym <= 0 or not data:
        return data
    max_data = MAX_RS_BLOCK_SIZE - nsym
    blocks = [data[i:i + max_data] for i in range(0, len(data), max_data)]
    codewords = [blk + rs_encode_block(blk, nsym) for blk in blocks]
    max_cw_len = max(len(cw) for cw in codewords)
    # Round-robin interleave bytes across codewords
    out = bytearray()
    for pos in range(max_cw_len):
        for cw in codewords:
            if pos < len(cw):
                out.append(cw[pos])
    return bytes(out)


def rs_frame_expected_len(data_len: int, nsym: int) -> int:
    return data_len + rs_expected_parity_len(data_len, nsym)


def rs_frame_decode(interleaved: bytes, original_len: int, nsym: int) -> RSDecodeResult:
    """De-interleave and repair an RS-protected frame created by `rs_frame_encode`."""
    if nsym <= 0 or original_len == 0:
        return RSDecodeResult(data=interleaved[:original_len], corrected_symbols=0)
    expected_total = rs_frame_expected_len(original_len, nsym)
    if len(interleaved) < expected_total:
        raise ReedSolomonError(
            f"Truncated RS frame: got {len(interleaved)} bytes, expected {expected_total}"
        )
    max_data = MAX_RS_BLOCK_SIZE - nsym
    cw_lengths = []
    remaining = original_len
    while remaining > 0:
        take = min(max_data, remaining)
        cw_lengths.append(take + nsym)
        remaining -= take

    # De-interleave
    codewords = [bytearray() for _ in cw_lengths]
    max_cw_len = max(cw_lengths)
    idx = 0
    for pos in range(max_cw_len):
        for cw_i, cw_len in enumerate(cw_lengths):
            if pos < cw_len:
                codewords[cw_i].append(interleaved[idx])
                idx += 1

    repaired_parts = []
    total_corrected = 0
    for cw in codewords:
        res = rs_decode_block(bytes(cw), nsym)
        repaired_parts.append(res.data)
        total_corrected += res.corrected_symbols
    return RSDecodeResult(data=b"".join(repaired_parts), corrected_symbols=total_corrected)


def crc32(data: bytes) -> int:
    """Unsigned 32-bit IEEE CRC-32."""
    return zlib.crc32(data) & 0xFFFFFFFF
