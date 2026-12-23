"""Generate tileable procedural PBR textures using numpy + Blender image saving."""
import os
import bpy
import numpy as np
from common_utils import ensure_dir


def _tileable_noise(size, octaves=4, seed=42):
    """Generate seamless periodic value noise using bilinearly interpolated random grids."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    total_amp = 0.0
    freq = 4
    y = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    xx, yy = np.meshgrid(x, y)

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
        nx0 = v00 * (1.0 - sx) + v10 * sx
        nx1 = v01 * (1.0 - sx) + v11 * sx
        acc += (nx0 * (1.0 - sy) + nx1 * sy) * amp
        total_amp += amp
        amp *= 0.5
        freq = min(size // 2, freq * 2)

    return np.clip(acc / max(total_amp, 1e-6), 0.0, 1.0)


def _save_rgb_png(arr_rgb, filepath):
    """Save a (H, W, 3) float32 [0..1] array as PNG via bpy."""
    h, w, _ = arr_rgb.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(arr_rgb, 0.0, 1.0)
    img = bpy.data.images.new(os.path.basename(filepath), width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return filepath


def _save_gray_png(arr_gray, filepath):
    rgb = np.stack([arr_gray, arr_gray, arr_gray], axis=-1)
    return _save_rgb_png(rgb, filepath)


def generate_all_textures(out_dir, size=512):
    ensure_dir(out_dir)
    paths = {}

    # 1. Asphalt (albedo + roughness)
    rng = np.random.default_rng(101)
    n1 = _tileable_noise(size, octaves=5, seed=101)
    speck = rng.random((size, size), dtype=np.float32)
    base = 0.14 + 0.07 * n1 + 0.045 * (speck - 0.5)
    asphalt = np.stack([base * 0.98, base * 0.99, base * 1.03], axis=-1)
    paths["asphalt_albedo"] = _save_rgb_png(asphalt, os.path.join(out_dir, "asphalt_albedo.png"))
    rough = np.clip(0.72 + 0.20 * n1 + 0.08 * (speck - 0.5), 0.45, 0.96)
    paths["asphalt_rough"] = _save_gray_png(rough, os.path.join(out_dir, "asphalt_roughness.png"))

    # 2. Grass / Ground
    g1 = _tileable_noise(size, octaves=5, seed=202)
    g2 = _tileable_noise(size, octaves=3, seed=203)
    fine = rng.random((size, size), dtype=np.float32)
    r = 0.16 + 0.11 * g2 + 0.04 * (fine - 0.5)
    g = 0.29 + 0.16 * g1 + 0.06 * (fine - 0.5)
    b = 0.11 + 0.06 * g2 + 0.02 * (fine - 0.5)
    paths["grass_albedo"] = _save_rgb_png(np.stack([r, g, b], axis=-1), os.path.join(out_dir, "grass_albedo.png"))
    paths["grass_rough"] = _save_gray_png(np.clip(0.84 + 0.12 * g1, 0.7, 0.98), os.path.join(out_dir, "grass_roughness.png"))

    # 3. Architectural Concrete
    c1 = _tileable_noise(size, octaves=4, seed=303)
    yy, xx = np.meshgrid(np.arange(size), np.arange(size), indexing="ij")
    seam = ((xx % (size // 4) < 3) | (yy % (size // 4) < 3)).astype(np.float32)
    c_val = 0.56 + 0.12 * c1 - 0.14 * seam
    concrete = np.stack([c_val * 0.99, c_val * 0.98, c_val * 0.96], axis=-1)
    paths["concrete_albedo"] = _save_rgb_png(concrete, os.path.join(out_dir, "concrete_albedo.png"))
    paths["concrete_rough"] = _save_gray_png(np.clip(0.68 + 0.18 * c1 + 0.12 * seam, 0.5, 0.95), os.path.join(out_dir, "concrete_roughness.png"))

    # 4. Sidewalk paving slabs
    slab_seam = ((xx % (size // 8) < 2) | (yy % (size // 8) < 2)).astype(np.float32)
    s_val = 0.60 + 0.08 * c1 - 0.18 * slab_seam + 0.03 * (fine - 0.5)
    paths["sidewalk_albedo"] = _save_rgb_png(np.stack([s_val, s_val * 0.98, s_val * 0.94], axis=-1), os.path.join(out_dir, "sidewalk_albedo.png"))

    # 5. Modern Glass Office Facade (window grid + mullions)
    w_cols, w_rows = 4, 6
    cw, rh = size // w_cols, size // w_rows
    ux = (xx % cw) / float(cw)
    uy = (yy % rh) / float(rh)
    is_glass = (ux > 0.11) & (ux < 0.89) & (uy > 0.18) & (uy < 0.86)
    cell_x = (xx // cw)
    cell_y = (yy // rh)
    rng_w = np.random.default_rng(404)
    cell_lit = rng_w.random((w_rows + 1, w_cols + 1)) > 0.72
    cell_tone = rng_w.uniform(0.85, 1.15, (w_rows + 1, w_cols + 1))
    lit_mask = cell_lit[cell_y, cell_x]
    tone_mask = cell_tone[cell_y, cell_x]

    facade_g = np.zeros((size, size, 3), dtype=np.float32)
    # Concrete/aluminum frame
    facade_g[:, :, 0] = 0.42 + 0.06 * c1
    facade_g[:, :, 1] = 0.45 + 0.06 * c1
    facade_g[:, :, 2] = 0.49 + 0.06 * c1
    # Sky-tinted dark glass
    grad = 0.7 + 0.4 * uy
    facade_g[is_glass, 0] = np.clip(0.11 * grad[is_glass] * tone_mask[is_glass], 0, 1)
    facade_g[is_glass, 1] = np.clip(0.19 * grad[is_glass] * tone_mask[is_glass], 0, 1)
    facade_g[is_glass, 2] = np.clip(0.28 * grad[is_glass] * tone_mask[is_glass], 0, 1)
    # Warm interior tint on select windows
    warm = is_glass & lit_mask
    facade_g[warm, 0] = 0.56
    facade_g[warm, 1] = 0.48
    facade_g[warm, 2] = 0.34
    paths["facade_glass"] = _save_rgb_png(facade_g, os.path.join(out_dir, "building_facade_glass.png"))

    # 6. Warm Urban Apartment Facade
    facade_w = np.zeros((size, size, 3), dtype=np.float32)
    w_noise = _tileable_noise(size, octaves=4, seed=505)
    facade_w[:, :, 0] = 0.64 + 0.09 * w_noise
    facade_w[:, :, 1] = 0.55 + 0.08 * w_noise
    facade_w[:, :, 2] = 0.46 + 0.07 * w_noise
    is_win2 = (ux > 0.22) & (ux < 0.78) & (uy > 0.22) & (uy < 0.80)
    is_frame2 = (ux > 0.18) & (ux < 0.82) & (uy > 0.18) & (uy < 0.84) & (~is_win2)
    facade_w[is_frame2] = np.array([0.82, 0.80, 0.76], dtype=np.float32)
    facade_w[is_win2, 0] = 0.10
    facade_w[is_win2, 1] = 0.14
    facade_w[is_win2, 2] = 0.20
    warm2 = is_win2 & lit_mask
    facade_w[warm2] = np.array([0.62, 0.52, 0.36], dtype=np.float32)
    paths["facade_warm"] = _save_rgb_png(facade_w, os.path.join(out_dir, "building_facade_warm.png"))

    # 7. Pine Bark
    b_noise = _tileable_noise(size, octaves=5, seed=606)
    stripes = 0.5 + 0.5 * np.sin((xx / float(size)) * 2.0 * np.pi * 18.0 + b_noise * 5.0)
    br = 0.18 + 0.11 * b_noise + 0.06 * stripes
    bg = 0.12 + 0.07 * b_noise + 0.03 * stripes
    bb = 0.08 + 0.04 * b_noise + 0.02 * stripes
    paths["bark_albedo"] = _save_rgb_png(np.stack([br, bg, bb], axis=-1), os.path.join(out_dir, "bark_albedo.png"))

    return paths
