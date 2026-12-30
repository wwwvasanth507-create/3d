"""Protocol constants for the NEXCODE (.nxc) v1/v2 binary container and visual frames."""

# Container signatures (8 bytes)
NXC_MAGIC_V1 = b"NXC\x01\r\n\x1a\n"
NXC_MAGIC = b"NXC\x02\r\n\x1a\n"
NXC_FORMAT_VERSION_V1 = 1
NXC_FORMAT_VERSION = 2

# Header compression algorithm IDs (uint8 stored at header offset 34 in v2)
COMP_NONE = 0
COMP_ZLIB = 1
COMP_ZSTD = 2
COMP_LZMA = 3

COMP_ID_TO_NAME = {
    COMP_NONE: "none",
    COMP_ZLIB: "zlib",
    COMP_ZSTD: "zstd",
    COMP_LZMA: "lzma",
}
COMP_NAME_TO_ID = {v: k for k, v in COMP_ID_TO_NAME.items()}

# Chunk record marker (4 bytes)
CHUNK_MAGIC = b"NCK1"

# Container EOF footer signatures
FOOTER_MAGIC = b"NXCEOF\x01\n"
FOOTER_END_MAGIC = b"NXC!"

# Visual tile frame marker (4 bytes)
VISUAL_TILE_MAGIC = b"NXVT"
VISUAL_TILE_VERSION = 1

# Fixed struct sizes (bytes)
HEADER_SIZE = 64
CHUNK_HEADER_SIZE = 24
FOOTER_SIZE = 64
VISUAL_TILE_HEADER_SIZE = 36

# Header flags (uint16)
FLAG_COMPRESSED = 0x0001
FLAG_ENCRYPTED = 0x0002
FLAG_SEGMENTED = 0x0004
FLAG_ECC = 0x0008

# Per-chunk flags (uint8)
CHUNK_FLAG_COMPRESSED = 0x01
CHUNK_FLAG_ENCRYPTED = 0x02
CHUNK_FLAG_ECC = 0x04

# Visual tile flags (uint8)
TILE_FLAG_SINGLE = 0x01
TILE_FLAG_SEGMENTED = 0x02
TILE_FLAG_FINAL = 0x04

# Streaming defaults
DEFAULT_CHUNK_SIZE = 256 * 1024  # 256 KiB
MIN_CHUNK_SIZE = 4 * 1024        # 4 KiB
MAX_CHUNK_SIZE = 4 * 1024 * 1024 # 4 MiB
MAX_METADATA_BYTES = 64 * 1024   # 64 KiB

# Default Reed-Solomon parameters over GF(2^8)
DEFAULT_RS_PARITY = 16           # Corrects up to 8 byte errors per RS codeword
VISUAL_RS_PARITY = 24            # Corrects up to 12 byte errors per RS codeword in visual tiles
MAX_RS_BLOCK_SIZE = 255

# Scrypt KDF parameters
SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_KEY_LEN = 32
AES_NONCE_LEN = 12
AES_SALT_LEN = 16
AES_TAG_LEN = 16

# Supported visual grid profiles: name -> (grid_size, default_module_px)
VISUAL_PROFILES = {
    "standard": (96, 8),   # 996 B payload / tile
    "compact": (64, 10),   # 426 B payload / tile
    "dense": (128, 6),     # 1,812 B payload / tile
    "ultra": (160, 5),     # 2,852 B payload / tile
}
DEFAULT_VISUAL_PROFILE = "standard"

# Safety cap for generating individual PNG visual tiles in one stateless API request
MAX_VISUAL_TILES_DEFAULT = 256

# Max inline base64 payload returned directly by stateless JSON API (larger files stream)
MAX_INLINE_API_BYTES = 16 * 1024 * 1024  # 16 MiB
