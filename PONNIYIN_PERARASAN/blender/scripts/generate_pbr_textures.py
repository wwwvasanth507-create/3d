"""Generate seamless 1024x1024 PBR Albedo, Tangent Normal, and Roughness maps for Ponniyin Perarasan V1.

Runs headless inside Blender 5.3.1 using numpy + bpy.data.images (zero external paid assets).
"""
import json
import math
import os
import sys
import time
import bpy
import numpy as np


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p


def fbm_periodic(size, base_freq=4, octaves=5, seed=1):
    """Seamless periodic fractional Brownian motion noise in [0..1]."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    tot = 0.0
    freq = base_freq
    t = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    xx, yy = np.meshgrid(t, t)
    for _ in range(octaves):
        grid = rng.random((freq, freq), dtype=np.float32)
        gx = xx * freq
        gy = yy * freq
        x0 = np.floor(gx).astype(np.int32) % freq
        y0 = np.floor(gy).astype(np.int32) % freq
        x1 = (x0 + 1) % freq
        y1 = (y0 + 1) % freq
        fx = gx - np.floor(gx)
        fy = gy - np.floor(gy)
        sx = fx * fx * (3.0 - 2.0 * fx)
        sy = fy * fy * (3.0 - 2.0 * fy)
        v00 = grid[y0, x0]
        v10 = grid[y0, x1]
        v01 = grid[y1, x0]
        v11 = grid[y1, x1]
        n = (v00 * (1 - sx) + v10 * sx) * (1 - sy) + (v01 * (1 - sx) + v11 * sx) * sy
        acc += n * amp
        tot += amp
        amp *= 0.5
        freq = min(size // 2, freq * 2)
    return np.clip(acc / max(tot, 1e-6), 0.0, 1.0)


def height_to_normal(height, strength=3.0):
    """Compute OpenGL tangent-space normal map RGB [0..1] from seamless height [0..1]."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (Blender/Godot standard)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
    return np.clip(rgb, 0.0, 1.0)


def save_png(arr, path, non_color=False):
    if arr.ndim == 2:
        rgb = np.stack([arr, arr, arr], axis=-1)
    else:
        rgb = arr
    h, w, _ = rgb.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(rgb, 0.0, 1.0)
    img = bpy.data.images.new(os.path.basename(path), width=w, height=h, alpha=False)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path


def save_set(out_dir, name, albedo, height, rough, normal_strength=4.0):
    paths = {
        "albedo": save_png(albedo, os.path.join(out_dir, f"{name}_albedo.png"), False),
        "normal": save_png(height_to_normal(height, normal_strength), os.path.join(out_dir, f"{name}_normal.png"), True),
        "roughness": save_png(rough, os.path.join(out_dir, f"{name}_roughness.png"), True),
    }
    return paths


def main():
    t0 = time.time()
    proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    out_dir = ensure_dir(os.path.join(proj_root, "godot", "assets", "textures", "pbr"))
    size = 1024
    yy, xx = np.meshgrid(np.arange(size), np.arange(size), indexing="ij")
    u = xx.astype(np.float32) / size
    v = yy.astype(np.float32) / size
    sets = {}

    # 1. Weathered Thanjavur Chola Granite Ashlar Courses (rich warm ochre-brown sandstone/granite)
    n1 = fbm_periodic(size, 6, 5, 11)
    n2 = fbm_periodic(size, 16, 4, 12)
    rows = 8
    cols = 4
    row_id = (yy * rows // size)
    stagger = ((row_id % 2) * (size // (cols * 2)))
    bx = (xx + stagger) % (size // cols)
    by = yy % (size // rows)
    cw, rh = size // cols, size // rows
    mortar = ((bx < 6) | (bx > cw - 5) | (by < 5) | (by > rh - 5)).astype(np.float32)
    # Soft bevel near mortar edges
    edge_d = np.minimum(np.minimum(bx, cw - bx), np.minimum(by, rh - by)).astype(np.float32)
    bevel = np.clip(edge_d / 12.0, 0.0, 1.0)
    rng_b = np.random.default_rng(13)
    block_tone = rng_b.uniform(0.84, 1.14, (rows + 1, cols + 1)).astype(np.float32)
    bt = block_tone[row_id, ((xx + stagger) // cw) % cols]
    h = np.clip(bevel * 0.72 + n1 * 0.22 + n2 * 0.14 - mortar * 0.55, 0.0, 1.0)
    base_r = (0.46 * bt + 0.12 * n1 - 0.10 * mortar) * (0.86 + 0.14 * bevel)
    base_g = (0.35 * bt + 0.09 * n1 - 0.09 * mortar) * (0.86 + 0.14 * bevel)
    base_b = (0.24 * bt + 0.06 * n1 - 0.08 * mortar) * (0.86 + 0.14 * bevel)
    # Subtle ancient dark weathering/lichen speckles
    lichen = np.clip((n2 - 0.66) * 2.5, 0.0, 0.35)
    alb = np.stack([base_r * (1 - lichen) + 0.22 * lichen, base_g * (1 - lichen) + 0.26 * lichen, base_b * (1 - lichen) + 0.17 * lichen], axis=-1)
    rgh = np.clip(0.76 + 0.16 * n2 + 0.12 * mortar - 0.10 * (n1 > 0.7), 0.52, 0.98)
    sets["granite_chola"] = save_set(out_dir, "granite_chola", alb, h, rgh, 5.5)

    # 2. Dark Mossy Riverbank / Plinth Granite
    m1 = fbm_periodic(size, 6, 5, 21)
    m2 = fbm_periodic(size, 20, 4, 22)
    moss = np.clip((m1 - 0.48) * 2.4, 0.0, 0.72)
    alb_m = np.stack([
        (0.28 + 0.12 * m2) * (1 - moss) + 0.16 * moss,
        (0.26 + 0.11 * m2) * (1 - moss) + 0.28 * moss,
        (0.23 + 0.09 * m2) * (1 - moss) + 0.12 * moss,
    ], axis=-1)
    sets["granite_moss"] = save_set(out_dir, "granite_moss", alb_m, 0.5 * m1 + 0.5 * m2, np.clip(0.78 + 0.16 * m2, 0.55, 0.97), 4.8)

    # 3. Terracotta Corrugated Barrel Roof Tiles (authentic Tamil Nadu Oodu!)
    t1 = fbm_periodic(size, 8, 4, 31)
    t2 = fbm_periodic(size, 24, 3, 32)
    tc_cols = 14
    tc_rows = 8
    wave_x = np.abs(np.sin(u * math.pi * tc_cols))  # rounded barrel profile
    row_v = (v * tc_rows) % 1.0
    row_idx = np.floor(v * tc_rows).astype(np.int32)
    col_idx = np.floor(u * tc_cols).astype(np.int32)
    rng_t = np.random.default_rng(33)
    ttone = rng_t.uniform(0.78, 1.18, (tc_rows + 1, tc_cols + 1)).astype(np.float32)[row_idx, col_idx]
    step_shadow = np.clip(row_v / 0.16, 0.35, 1.0)
    h_t = np.clip(wave_x * 0.65 + (1.0 - row_v) * 0.25 + t2 * 0.10, 0.0, 1.0)
    soot = np.clip((t1 - 0.56) * 1.9, 0.0, 0.45)
    alb_t = np.stack([
        (0.52 * ttone + 0.08 * t2) * step_shadow * (1.0 - soot * 0.55),
        (0.20 * ttone + 0.05 * t2) * step_shadow * (1.0 - soot * 0.55),
        (0.11 * ttone + 0.03 * t2) * step_shadow * (1.0 - soot * 0.50),
    ], axis=-1)
    rgh_t = np.clip(0.68 + 0.20 * t1 + 0.10 * soot, 0.48, 0.96)
    sets["terracotta_tiles"] = save_set(out_dir, "terracotta_tiles", alb_t, h_t, rgh_t, 7.2)

    # 4. Aged South Indian Lime Plaster Wall (warm cream/ochre, subtle cracks & base dampness)
    p1 = fbm_periodic(size, 5, 5, 41)
    p2 = fbm_periodic(size, 18, 4, 42)
    stain = np.clip((1.0 - v) * 0.45 + (p1 - 0.5) * 0.45, 0.0, 0.55)
    alb_p = np.stack([
        0.72 + 0.11 * p1 - 0.14 * stain,
        0.63 + 0.09 * p1 - 0.15 * stain,
        0.49 + 0.07 * p1 - 0.15 * stain,
    ], axis=-1)
    sets["lime_plaster"] = save_set(out_dir, "lime_plaster", alb_p, 0.65 * p1 + 0.35 * p2, np.clip(0.82 + 0.13 * p2, 0.65, 0.98), 2.8)

    # 5. Carved Granite Kalvettu Inscription Plaque (etched rows of stylized Tamil chisel glyphs!)
    k1 = fbm_periodic(size, 8, 4, 51)
    k2 = fbm_periodic(size, 28, 3, 52)
    border = (u < 0.08) | (u > 0.92) | (v < 0.07) | (v > 0.93)
    in_field = (~border)
    # 16 horizontal inscription bands with glyph-like chisel rhythm
    rng_k = np.random.default_rng(55)
    carve = np.zeros((size, size), dtype=np.float32)
    for row in range(16):
        y0 = int((0.12 + row * 0.048) * size)
        y1 = y0 + int(0.028 * size)
        # Pseudo-glyph strokes (curved/vertical chisel segments)
        x = int(0.11 * size)
        while x < int(0.88 * size):
            gw = int(rng_k.integers(14, 28))
            if rng_k.random() > 0.12:
                carve[y0:y1, x:x+4] = 0.85
                if rng_k.random() > 0.35:
                    carve[y0:y0+5, x:min(x+gw, int(0.89*size))] = 0.85
                if rng_k.random() > 0.4:
                    carve[y1-5:y1, x:min(x+gw, int(0.89*size))] = 0.78
                if rng_k.random() > 0.5:
                    midx = min(x + gw // 2, int(0.89 * size) - 3)
                    carve[y0:y1, midx:midx+3] = 0.72
            x += gw + int(rng_k.integers(6, 14))
    # Subtle soft blur on carve mask
    carve_s = (carve + np.roll(carve, 1, 0) + np.roll(carve, -1, 0) + np.roll(carve, 1, 1) + np.roll(carve, -1, 1)) / 5.0
    h_k = np.clip(0.62 + 0.18 * k1 + 0.10 * k2 - 0.52 * carve_s + 0.18 * border.astype(np.float32), 0.0, 1.0)
    alb_k = np.stack([
        (0.32 + 0.10 * k1 - 0.14 * carve_s + 0.07 * border),
        (0.28 + 0.09 * k1 - 0.13 * carve_s + 0.05 * border),
        (0.24 + 0.07 * k1 - 0.11 * carve_s + 0.03 * border),
    ], axis=-1)
    sets["kalvettu_stele"] = save_set(out_dir, "kalvettu_stele", alb_k, h_k, np.clip(0.74 + 0.18 * k2 + 0.12 * carve_s, 0.55, 0.98), 8.0)

    # 6. Carved Aged Teak Wood
    w1 = fbm_periodic(size, 4, 5, 61)
    grain = 0.5 + 0.5 * np.sin((u * 26.0 + w1 * 5.2) * math.pi * 2.0)
    planks = ((xx % (size // 4)) < 5).astype(np.float32)
    h_w = np.clip(0.55 + 0.25 * grain + 0.15 * w1 - 0.45 * planks, 0.0, 1.0)
    alb_w = np.stack([
        0.26 + 0.11 * grain + 0.05 * w1 - 0.12 * planks,
        0.15 + 0.07 * grain + 0.03 * w1 - 0.08 * planks,
        0.08 + 0.04 * grain + 0.02 * w1 - 0.05 * planks,
    ], axis=-1)
    sets["teak_wood"] = save_set(out_dir, "teak_wood", alb_w, h_w, np.clip(0.62 + 0.22 * w1 + 0.16 * planks, 0.45, 0.92), 4.2)

    # 7. Rich Tropical Delta Grass (natural olive/emerald — NOT neon!)
    g1 = fbm_periodic(size, 6, 5, 71)
    g2 = fbm_periodic(size, 24, 4, 72)
    dry = np.clip((g1 - 0.58) * 2.2, 0.0, 0.55)
    alb_g = np.stack([
        (0.18 + 0.10 * g2) * (1 - dry) + 0.34 * dry,
        (0.29 + 0.14 * g2) * (1 - dry) + 0.31 * dry,
        (0.11 + 0.05 * g2) * (1 - dry) + 0.14 * dry,
    ], axis=-1)
    sets["delta_grass"] = save_set(out_dir, "delta_grass", alb_g, 0.45 * g1 + 0.55 * g2, np.clip(0.86 + 0.10 * g2, 0.72, 0.98), 3.6)

    # 8. Packed Kaveri Delta Red-Ochre Earthen Road with ruts & fine gravel
    r1 = fbm_periodic(size, 6, 5, 81)
    r2 = fbm_periodic(size, 32, 3, 82)
    ruts = 0.5 + 0.5 * np.cos((u - 0.28) * math.pi * 6.0) * 0.6
    pebble = (r2 > 0.76).astype(np.float32)
    alb_r = np.stack([
        0.48 + 0.14 * r1 - 0.08 * ruts + 0.10 * pebble,
        0.34 + 0.11 * r1 - 0.06 * ruts + 0.08 * pebble,
        0.22 + 0.07 * r1 - 0.04 * ruts + 0.06 * pebble,
    ], axis=-1)
    sets["earth_road"] = save_set(out_dir, "earth_road", alb_r, np.clip(0.48 + 0.30 * r1 + 0.22 * r2 - 0.14 * ruts, 0.0, 1.0), np.clip(0.86 + 0.12 * r2 - 0.08 * pebble, 0.68, 0.98), 4.6)

    # 9. Wet Riverbank Mud & Silt
    rm1 = fbm_periodic(size, 8, 5, 91)
    rm2 = fbm_periodic(size, 28, 3, 92)
    alb_rm = np.stack([0.23 + 0.09 * rm1, 0.18 + 0.07 * rm1, 0.12 + 0.05 * rm1], axis=-1)
    sets["river_mud"] = save_set(out_dir, "river_mud", alb_rm, 0.55 * rm1 + 0.45 * rm2, np.clip(0.44 + 0.32 * rm2, 0.25, 0.85), 4.2)

    # 10. Coconut Palm Ringed Fibrous Bark
    pb1 = fbm_periodic(size, 8, 4, 101)
    rings = 0.5 + 0.5 * np.sin((v * 22.0 + pb1 * 0.9) * math.pi * 2.0)
    fibers = fbm_periodic(size, 24, 3, 102)
    alb_pb = np.stack([0.31 + 0.12 * rings + 0.06 * fibers, 0.25 + 0.09 * rings + 0.05 * fibers, 0.19 + 0.07 * rings + 0.04 * fibers], axis=-1)
    sets["palm_bark"] = save_set(out_dir, "palm_bark", alb_pb, np.clip(0.5 * rings + 0.5 * fibers, 0.0, 1.0), np.clip(0.86 + 0.12 * fibers, 0.72, 0.98), 5.6)

    # 11. Royal Crimson Silk Angavastram (woven cross-thread + gold zari motif!)
    s1 = fbm_periodic(size, 12, 3, 111)
    weave = 0.5 + 0.25 * np.sin(u * math.pi * 160.0) + 0.25 * np.sin(v * math.pi * 160.0)
    zari_band = ((v < 0.09) | (v > 0.91) | ((v > 0.115) & (v < 0.14)) | ((v > 0.86) & (v < 0.885))).astype(np.float32)
    alb_s = np.stack([
        (0.48 + 0.10 * weave + 0.06 * s1) * (1 - zari_band) + 0.88 * zari_band,
        (0.06 + 0.03 * weave + 0.02 * s1) * (1 - zari_band) + 0.66 * zari_band,
        (0.08 + 0.03 * weave + 0.02 * s1) * (1 - zari_band) + 0.18 * zari_band,
    ], axis=-1)
    sets["royal_silk"] = save_set(out_dir, "royal_silk", alb_s, 0.5 * weave + 0.3 * s1 + 0.2 * zari_band, np.clip(0.42 + 0.22 * weave - 0.18 * zari_band, 0.20, 0.72), 2.4)

    # 12. Handloom Ivory Kasavu Veshti (cotton folds + broad gold zari hem)
    kv1 = fbm_periodic(size, 8, 4, 121)
    fold = 0.5 + 0.5 * np.sin(u * math.pi * 16.0 + kv1 * 1.4)
    hem = ((v < 0.12) | ((v > 0.14) & (v < 0.16))).astype(np.float32)
    red_stripe = ((v > 0.12) & (v < 0.14)).astype(np.float32)
    alb_kv = np.stack([
        (0.84 + 0.07 * fold) * (1 - hem - red_stripe) + 0.86 * hem + 0.56 * red_stripe,
        (0.79 + 0.06 * fold) * (1 - hem - red_stripe) + 0.66 * hem + 0.10 * red_stripe,
        (0.67 + 0.05 * fold) * (1 - hem - red_stripe) + 0.19 * hem + 0.10 * red_stripe,
    ], axis=-1)
    sets["kasavu_veshti"] = save_set(out_dir, "kasavu_veshti", alb_kv, 0.6 * fold + 0.4 * kv1, np.clip(0.72 + 0.16 * fold - 0.42 * hem, 0.24, 0.92), 3.0)

    # 13. Hammered Antique Chola Gold
    cg1 = fbm_periodic(size, 14, 4, 131)
    cg2 = fbm_periodic(size, 36, 3, 132)
    alb_cg = np.stack([0.86 + 0.10 * cg1, 0.63 + 0.10 * cg1, 0.18 + 0.06 * cg2], axis=-1)
    sets["chola_gold"] = save_set(out_dir, "chola_gold", alb_cg, 0.6 * cg1 + 0.4 * cg2, np.clip(0.22 + 0.18 * cg2, 0.12, 0.46), 2.2)

    # 14. Aged Clay Earthenware (potter wheel rings)
    cp1 = fbm_periodic(size, 10, 4, 141)
    wheel = 0.5 + 0.5 * np.sin(v * math.pi * 42.0)
    alb_cp = np.stack([0.52 + 0.08 * cp1 + 0.03 * wheel, 0.25 + 0.05 * cp1 + 0.02 * wheel, 0.14 + 0.04 * cp1], axis=-1)
    sets["clay_pot"] = save_set(out_dir, "clay_pot", alb_cp, 0.55 * wheel + 0.45 * cp1, np.clip(0.72 + 0.18 * cp1, 0.55, 0.92), 2.8)

    # 15. Woven Dried Palm-Leaf Thatch
    wt1 = fbm_periodic(size, 12, 4, 151)
    straw = 0.5 + 0.5 * np.sin((u * 90.0 + wt1 * 2.5) * math.pi)
    rows_w = (np.sin(v * math.pi * 12.0) > 0.0).astype(np.float32)
    alb_wt = np.stack([0.49 + 0.14 * straw + 0.06 * rows_w, 0.39 + 0.11 * straw + 0.04 * rows_w, 0.21 + 0.07 * straw], axis=-1)
    sets["woven_thatch"] = save_set(out_dir, "woven_thatch", alb_wt, 0.65 * straw + 0.35 * wt1, np.clip(0.86 + 0.10 * wt1, 0.72, 0.98), 4.5)

    # 16. Human Skin Warm South Indian Micro-texture
    sk1 = fbm_periodic(size, 16, 4, 161)
    sk2 = fbm_periodic(size, 48, 2, 162)
    alb_sk = np.stack([0.54 + 0.06 * sk1 + 0.02 * sk2, 0.35 + 0.05 * sk1 + 0.015 * sk2, 0.23 + 0.04 * sk1 + 0.01 * sk2], axis=-1)
    sets["human_skin"] = save_set(out_dir, "human_skin", alb_sk, 0.4 * sk1 + 0.6 * sk2, np.clip(0.48 + 0.16 * sk2, 0.34, 0.68), 1.4)

    # 17. Rope / Straw Wrap
    rp1 = fbm_periodic(size, 14, 3, 171)
    twist = 0.5 + 0.5 * np.sin((v * 38.0 + u * 12.0) * math.pi * 2.0)
    alb_rp = np.stack([0.56 + 0.14 * twist, 0.44 + 0.11 * twist, 0.24 + 0.08 * rp1], axis=-1)
    sets["rope_straw"] = save_set(out_dir, "rope_straw", alb_rp, twist * 0.7 + rp1 * 0.3, np.clip(0.88 + 0.08 * rp1, 0.78, 0.98), 5.0)

    manifest = {
        "resolution": size,
        "elapsed_seconds": round(time.time() - t0, 2),
        "sets": sets,
    }
    mf_path = os.path.join(out_dir, "pbr_manifest.json")
    with open(mf_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"[PBR] Generated {len(sets)} complete 1024x1024 PBR sets (albedo+normal+roughness = {len(sets)*3} PNGs) in {manifest['elapsed_seconds']}s")


if __name__ == "__main__":
    main()
