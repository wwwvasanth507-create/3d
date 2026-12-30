"""Protocol constants for the NEXCODE (.nxc) v1 binary container and visual frames."""

# Container signature (8 bytes) — inspired by PNG's 8-byte magic header for corruption detection.
NXC_MAGIC = b"NXC\x01\r\n\x1a\n"
NXC_FORMAT_VERSION = 1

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

# Scrypt KDF parameters (interactive yet strong memory-hard derivation)
SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_KEY_LEN = 32
AES_NONCE_LEN = 12
AES_SALT_LEN = 16
AES_TAG_LEN = 16

# Supported visual grid profiles: name -> (grid_size, default_module_px)
# Total bits = grid_size^2 minus reserved border/finder/timing cells.
VISUAL_PROFILES = {
    "standard": (96, 8),   # Good balance for phone cameras and screens
    "compact": (64, 10),   # Larger modules, easiest to scan in low light
    "dense": (128, 6),     # Higher capacity per visual code (screen/high-res print)
    "ultra": (160, 5),     # Maximum practical monochrome tile capacity
}
DEFAULT_VISUAL_PROFILE = "standard"

# Safety cap for generating individual PNG visual tiles in one web request
# so accidental multi-GB visual exports do not exhaust disk space.
MAX_VISUAL_TILES_DEFAULT = 256
