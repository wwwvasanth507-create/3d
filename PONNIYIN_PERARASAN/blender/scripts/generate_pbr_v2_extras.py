"""Add remaining PBR categories for full 20-category library & refine gold/silk/skin tones (V2)."""
import os
import sys
import math
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from generate_pbr_textures import fbm_periodic, save_set, ensure_dir


def main():
    proj_root = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
    out_dir = ensure_dir(os.path.join(proj_root, "godot", "assets", "textures", "pbr"))
    size = 1024
    yy, xx = np.meshgrid(np.arange(size), np.arange(size), indexing="ij")
    u = xx.astype(np.float32) / size
    v = yy.astype(np.float32) / size

    # Refine Chola Gold -> authentic hammered antique bronze-gold (NOT bright yellow!)
    cg1 = fbm_periodic(size, 14, 4, 211)
    cg2 = fbm_periodic(size, 42, 3, 212)
    alb_cg = np.stack([0.74 + 0.12 * cg1, 0.56 + 0.09 * cg1, 0.21 + 0.06 * cg2], axis=-1)
    save_set(out_dir, "chola_gold", alb_cg, 0.6 * cg1 + 0.4 * cg2, np.clip(0.28 + 0.20 * cg2, 0.18, 0.54), 2.5)

    # Refine Royal Silk -> deep regal maroon-crimson woven silk with muted antique zari
    s1 = fbm_periodic(size, 14, 3, 213)
    weave = 0.5 + 0.25 * np.sin(u * math.pi * 170.0) + 0.25 * np.sin(v * math.pi * 170.0)
    zari = ((v < 0.08) | (v > 0.92) | ((v > 0.105) & (v < 0.128)) | ((v > 0.872) & (v < 0.895))).astype(np.float32)
    alb_s = np.stack([
        (0.36 + 0.09 * weave + 0.04 * s1) * (1 - zari) + 0.72 * zari,
        (0.08 + 0.03 * weave + 0.02 * s1) * (1 - zari) + 0.55 * zari,
        (0.08 + 0.02 * weave + 0.02 * s1) * (1 - zari) + 0.20 * zari,
    ], axis=-1)
    save_set(out_dir, "royal_silk", alb_s, 0.55 * weave + 0.25 * s1 + 0.20 * zari, np.clip(0.50 + 0.22 * weave - 0.18 * zari, 0.26, 0.78), 2.6)

    # Refine Human Skin -> natural matte warm South Indian complexion (NO plastic sheen!)
    sk1 = fbm_periodic(size, 14, 4, 214)
    sk2 = fbm_periodic(size, 48, 2, 215)
    alb_sk = np.stack([0.49 + 0.07 * sk1 + 0.02 * sk2, 0.32 + 0.05 * sk1 + 0.015 * sk2, 0.21 + 0.035 * sk1 + 0.01 * sk2], axis=-1)
    save_set(out_dir, "human_skin", alb_sk, 0.35 * sk1 + 0.65 * sk2, np.clip(0.56 + 0.14 * sk2, 0.44, 0.74), 1.3)

    # 18. Aged Dark Chola Bronze (for Officer armor, lamps, Nandi ornaments)
    b1 = fbm_periodic(size, 10, 5, 221)
    b2 = fbm_periodic(size, 32, 3, 222)
    patina = np.clip((b1 - 0.62) * 2.2, 0.0, 0.45)
    alb_b = np.stack([
        (0.36 + 0.10 * b2) * (1 - patina) + 0.18 * patina,
        (0.28 + 0.08 * b2) * (1 - patina) + 0.29 * patina,
        (0.16 + 0.05 * b2) * (1 - patina) + 0.22 * patina,
    ], axis=-1)
    save_set(out_dir, "bronze_dark", alb_b, 0.55 * b1 + 0.45 * b2, np.clip(0.34 + 0.24 * patina + 0.12 * b2, 0.22, 0.72), 2.8)

    # 19. Aged Copper (vessels, ritual water pots)
    c1 = fbm_periodic(size, 12, 4, 231)
    alb_c = np.stack([0.66 + 0.12 * c1, 0.34 + 0.08 * c1, 0.22 + 0.05 * c1], axis=-1)
    save_set(out_dir, "copper_aged", alb_c, c1, np.clip(0.30 + 0.22 * c1, 0.20, 0.62), 2.2)

    # 20. Natural Handloom Cotton Cloth
    ct1 = fbm_periodic(size, 10, 4, 241)
    cw = 0.5 + 0.25 * np.sin(u * math.pi * 120.0) + 0.25 * np.sin(v * math.pi * 120.0)
    alb_ct = np.stack([0.74 + 0.09 * cw + 0.05 * ct1, 0.69 + 0.08 * cw + 0.05 * ct1, 0.60 + 0.07 * cw + 0.04 * ct1], axis=-1)
    save_set(out_dir, "cotton_cloth", alb_ct, 0.6 * cw + 0.4 * ct1, np.clip(0.84 + 0.12 * ct1, 0.72, 0.96), 2.8)

    # 21. Aged Leather (scabbards, sandals, straps)
    l1 = fbm_periodic(size, 16, 4, 251)
    alb_l = np.stack([0.24 + 0.08 * l1, 0.13 + 0.05 * l1, 0.08 + 0.03 * l1], axis=-1)
    save_set(out_dir, "leather_aged", alb_l, l1, np.clip(0.58 + 0.22 * l1, 0.42, 0.86), 3.4)

    print("[PBR V2] Refined gold/silk/skin & added bronze_dark, copper_aged, cotton_cloth, leather_aged (21 PBR categories total!).")


if __name__ == "__main__":
    main()
