/**
 * NEXCODE Protocol Constants — NXC v1/v2 & NXVT v1
 * Exact mirror of nexcode/constants.py for byte-level interoperability.
 */

export const APP_NAME = "NEXCODE";
export const APP_VERSION = "0.2";

export const NXC_MAGIC_V1 = new Uint8Array([0x4e, 0x58, 0x43, 0x01, 0x0d, 0x0a, 0x1a, 0x0a]);
export const NXC_MAGIC = new Uint8Array([0x4e, 0x58, 0x43, 0x02, 0x0d, 0x0a, 0x1a, 0x0a]);
export const NXC_FORMAT_VERSION_V1 = 1;
export const NXC_FORMAT_VERSION = 2;

export const COMP_NONE = 0;
export const COMP_ZLIB = 1;
export const COMP_ZSTD = 2;
export const COMP_LZMA = 3;

export const COMP_ID_TO_NAME = {
  [COMP_NONE]: "none",
  [COMP_ZLIB]: "zlib",
  [COMP_ZSTD]: "zstd",
  [COMP_LZMA]: "lzma",
};

export const COMP_NAME_TO_ID = {
  none: COMP_NONE,
  zlib: COMP_ZLIB,
  zstd: COMP_ZSTD,
  lzma: COMP_LZMA,
};

export const CHUNK_MAGIC = new Uint8Array([0x4e, 0x43, 0x4b, 0x31]); // "NCK1"
export const FOOTER_MAGIC = new Uint8Array([0x4e, 0x58, 0x43, 0x45, 0x4f, 0x46, 0x01, 0x0a]); // "NXCEOF\x01\n"
export const FOOTER_END_MAGIC = new Uint8Array([0x4e, 0x58, 0x43, 0x21]); // "NXC!"

export const VISUAL_TILE_MAGIC = new Uint8Array([0x4e, 0x58, 0x56, 0x54]); // "NXVT"
export const VISUAL_TILE_VERSION = 1;

export const HEADER_SIZE = 64;
export const CHUNK_HEADER_SIZE = 24;
export const FOOTER_SIZE = 64;
export const VISUAL_TILE_HEADER_SIZE = 36;

// Header flags (uint16)
export const FLAG_COMPRESSED = 0x0001;
export const FLAG_ENCRYPTED = 0x0002;
export const FLAG_SEGMENTED = 0x0004;
export const FLAG_ECC = 0x0008;

// Per-chunk flags (uint8)
export const CHUNK_FLAG_COMPRESSED = 0x01;
export const CHUNK_FLAG_ENCRYPTED = 0x02;
export const CHUNK_FLAG_ECC = 0x04;

// Visual tile flags (uint8)
export const TILE_FLAG_SINGLE = 0x01;
export const TILE_FLAG_SEGMENTED = 0x02;
export const TILE_FLAG_FINAL = 0x04;

export const DEFAULT_CHUNK_SIZE = 256 * 1024;
export const MIN_CHUNK_SIZE = 4 * 1024;
export const MAX_CHUNK_SIZE = 4 * 1024 * 1024;
export const MAX_METADATA_BYTES = 64 * 1024;

export const DEFAULT_RS_PARITY = 16;
export const VISUAL_RS_PARITY = 24;
export const MAX_RS_BLOCK_SIZE = 255;

export const SCRYPT_N = 16384;
export const SCRYPT_R = 8;
export const SCRYPT_P = 1;
export const SCRYPT_KEY_LEN = 32;
export const AES_NONCE_LEN = 12;
export const AES_SALT_LEN = 16;
export const AES_TAG_LEN = 16;

export const VISUAL_PROFILES = {
  standard: [96, 8],
  compact: [64, 10],
  dense: [128, 6],
  ultra: [160, 5],
};
export const DEFAULT_VISUAL_PROFILE = "standard";
export const MAX_VISUAL_TILES_DEFAULT = 256;

export const FINDER_SIZE = 7;
export const FINDER_GAP = 1;
export const MARGIN_MODULES = FINDER_SIZE + FINDER_GAP; // 8
export const QUIET_ZONE_MODULES = 5;
export const MODULE_DARK_RGB = [11, 18, 32]; // #0B1220
export const MODULE_LIGHT_RGB = [255, 255, 255];
