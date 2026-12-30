"""Offline bounded-memory CLI for NEXCODE v0.2 (ideal for multi-GB / 100 GB files).

Usage:
  python -m nexcode.cli encode input.bin output.nxc [--strategy auto|zstd|zlib|lzma|none] [--password ...] [--ecc]
  python -m nexcode.cli decode input.nxc output.bin [--password ...]
  python -m nexcode.cli inspect input.nxc
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .decoder import decode_file, inspect_file
from .encoder import EncodeOptions, encode_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nexcode", description="NEXCODE v0.2 Offline Streaming CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_enc = sub.add_parser("encode", help="Encode any file into a self-contained .nxc container")
    p_enc.add_argument("input", type=Path)
    p_enc.add_argument("output", type=Path)
    p_enc.add_argument("--strategy", default="auto", choices=["auto", "zstd", "zlib", "lzma", "none"])
    p_enc.add_argument("--chunk-size", type=int, default=256 * 1024)
    p_enc.add_argument("--password", default=None)
    p_enc.add_argument("--ecc", action="store_true")

    p_dec = sub.add_parser("decode", help="Decode and SHA-256 verify an .nxc container offline")
    p_dec.add_argument("input", type=Path)
    p_dec.add_argument("output", type=Path)
    p_dec.add_argument("--password", default=None)

    p_insp = sub.add_parser("inspect", help="Inspect header and metadata of an .nxc container")
    p_insp.add_argument("input", type=Path)

    args = parser.parse_args(argv)

    if args.cmd == "encode":
        opts = EncodeOptions(
            chunk_size=args.chunk_size,
            compress=args.strategy != "none",
            compression_strategy=args.strategy,
            password=args.password,
            enable_ecc=args.ecc,
        )
        res = encode_file(args.input, args.output, opts)
        print(
            json.dumps(
                {
                    "code_id": res.code_id,
                    "format_version": res.format_version,
                    "filename": res.filename,
                    "content_category": res.content_category,
                    "compression_alg": res.compression_alg,
                    "compression_reason": res.compression_reason,
                    "original_size": res.original_size,
                    "compressed_payload_size": res.compressed_payload_size,
                    "container_size": res.container_size,
                    "compression_percentage": res.compression_percentage,
                    "encoding_overhead_bytes": res.encoding_overhead_bytes,
                    "is_smaller_than_original": res.is_smaller_than_original,
                    "processing_time_ms": res.processing_time_ms,
                    "original_sha256": res.original_sha256,
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "decode":
        res = decode_file(args.input, args.output, password=args.password)
        print(
            json.dumps(
                {
                    "code_id": res.info.code_id,
                    "format_version": res.info.format_version,
                    "filename": res.info.filename,
                    "compression_alg": res.info.compression_alg,
                    "bytes_written": res.bytes_written,
                    "verified": res.verified,
                    "original_sha256": res.original_sha256,
                    "corrected_symbols": res.corrected_symbols,
                    "processing_time_ms": res.processing_time_ms,
                },
                indent=2,
            )
        )
        return 0

    if args.cmd == "inspect":
        info = inspect_file(args.input)
        print(
            json.dumps(
                {
                    "code_id": info.code_id,
                    "format_version": info.format_version,
                    "filename": info.filename,
                    "mime_type": info.mime_type,
                    "original_size": info.original_size,
                    "chunk_count": info.chunk_count,
                    "compression_alg": info.compression_alg,
                    "encrypted": info.encrypted,
                    "ecc_enabled": info.ecc_enabled,
                    "created_at": info.created_at,
                },
                indent=2,
            )
        )
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
