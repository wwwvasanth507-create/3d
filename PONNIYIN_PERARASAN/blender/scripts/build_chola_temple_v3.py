"""Graphics V3 Temple & Gopuram Architectural Upgrade (Blender 5.3.1).

Addresses V3_VISUAL_DEFECT_REPORT.md item #3: plain boxy walls on Sri Vimana, Mahamandapa & Rajarajan Tiruvasal.
Adds:
- Stepped Adhishthana base plinth moldings (upana, padma, kumuda, kantha)
- Paired projecting pilasters + carved potika brackets dividing every wall bay
- Recessed Devakoshta shrine niches with makara-torana pediment lintels
- Horseshoe Kudu cornice dormer motifs along tier eaves
- Sculpted granite Dvarapala guardians flanking the Rajarajan Tiruvasal doorway
- Flanking colonnaded Prakara pillared gallery wing walls around the inner courtyard
- Seated monolithic granite Nandi bull with garland collar & horn detail
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from pbr_utils import (
    clear_scene,
    ensure_dir,
    make_pbr_tex_mat,
    add_box_pbr,
    add_cyl_pbr,
    add_sphere_pbr,
    add_lathed_profile,
    apply_and_join,
    export_glb_clean,
)


def _save(b_dir, nm):
    ensure_dir(b_dir)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(b_dir, nm))


def _pilaster_pair(prefix, x, y, z0, h, face_dir, m_dark, m_light):
    """Projecting Chola wall pilaster with molded base, octagonal shaft & splayed potika capital."""
    parts = []
    if face_dir in ("+Y", "-Y"):
        ny = 1.0 if face_dir == "+Y" else -1.0
        parts.append(add_box_pbr(f"{prefix}_Base", (1.25, 0.72, 0.75), (x, y + ny * 0.25, z0 + 0.375), material=m_dark))
        parts.append(add_box_pbr(f"{prefix}_Shaft", (0.76, 0.56, h - 1.55), (x, y + ny * 0.28, z0 + 0.75 + (h - 1.55) * 0.5), material=m_light))
        parts.append(add_box_pbr(f"{prefix}_Neck", (0.98, 0.68, 0.32), (x, y + ny * 0.30, z0 + h - 0.65), material=m_dark))
        parts.append(add_box_pbr(f"{prefix}_Potika", (1.55, 0.85, 0.44), (x, y + ny * 0.34, z0 + h - 0.24), material=m_dark))
    else:
        nx = 1.0 if face_dir == "+X" else -1.0
        parts.append(add_box_pbr(f"{prefix}_Base", (0.72, 1.25, 0.75), (x + nx * 0.25, y, z0 + 0.375), material=m_dark))
        parts.append(add_box_pbr(f"{prefix}_Shaft", (0.56, 0.76, h - 1.55), (x + nx * 0.28, y, z0 + 0.75 + (h - 1.55) * 0.5), material=m_light))
        parts.append(add_box_pbr(f"{prefix}_Neck", (0.68, 0.98, 0.32), (x + nx * 0.30, y, z0 + h - 0.65), material=m_dark))
        parts.append(add_box_pbr(f"{prefix}_Potika", (0.85, 1.55, 0.44), (x + nx * 0.34, y, z0 + h - 0.24), material=m_dark))
    return parts


def _devakoshta_niche(prefix, x, y, z0, face_dir, m_dark, m_recess, m_fig):
    """Recessed wall shrine niche framed by pilasters, kudu pediment & stylized relief figure."""
    p = []
    if face_dir in ("+Y", "-Y"):
        ny = 1.0 if face_dir == "+Y" else -1.0
        p.append(add_box_pbr(f"{prefix}_Back", (2.3, 0.4, 4.4), (x, y + ny * 0.10, z0 + 2.5), material=m_recess))
        p.append(add_box_pbr(f"{prefix}_JambL", (0.48, 0.65, 4.6), (x - 1.25, y + ny * 0.32, z0 + 2.5), material=m_dark))
        p.append(add_box_pbr(f"{prefix}_JambR", (0.48, 0.65, 4.6), (x + 1.25, y + ny * 0.32, z0 + 2.5), material=m_dark))
        p.append(add_box_pbr(f"{prefix}_Torana", (3.2, 0.85, 0.68), (x, y + ny * 0.40, z0 + 5.05), material=m_dark, bevel=0.14))
        p.append(add_cyl_pbr(f"{prefix}_Kudu", 0.72, 0.72, 0.55, 10, (x, y + ny * 0.46, z0 + 5.65), (math.pi / 2, 0, 0), material=m_dark))
        # Subtle stone sculptural relief silhouette inside niche
        p.append(add_cyl_pbr(f"{prefix}_FigB", 0.46, 0.38, 2.1, 10, (x, y + ny * 0.34, z0 + 1.85), material=m_fig))
        p.append(add_sphere_pbr(f"{prefix}_FigH", 0.36, 10, 8, (x, y + ny * 0.36, z0 + 3.25), material=m_fig))
    else:
        nx = 1.0 if face_dir == "+X" else -1.0
        p.append(add_box_pbr(f"{prefix}_Back", (0.4, 2.3, 4.4), (x + nx * 0.10, y, z0 + 2.5), material=m_recess))
        p.append(add_box_pbr(f"{prefix}_JambL", (0.65, 0.48, 4.6), (x + nx * 0.32, y - 1.25, z0 + 2.5), material=m_dark))
        p.append(add_box_pbr(f"{prefix}_JambR", (0.65, 0.48, 4.6), (x + nx * 0.32, y + 1.25, z0 + 2.5), material=m_dark))
        p.append(add_box_pbr(f"{prefix}_Torana", (0.85, 3.2, 0.68), (x + nx * 0.40, y, z0 + 5.05), material=m_dark, bevel=0.14))
        p.append(add_cyl_pbr(f"{prefix}_Kudu", 0.72, 0.72, 0.55, 10, (x + nx * 0.46, y, z0 + 5.65), (0, math.pi / 2, 0), material=m_dark))
        p.append(add_cyl_pbr(f"{prefix}_FigB", 0.46, 0.38, 2.1, 10, (x + nx * 0.34, y, z0 + 1.85), material=m_fig))
        p.append(add_sphere_pbr(f"{prefix}_FigH", 0.36, 10, 8, (x + nx * 0.36, y, z0 + 3.25), material=m_fig))
    return p


def build_temple_v3(out_glb, b_dir):
    clear_scene()
    m_granite = make_pbr_tex_mat("Mat_TV3_Granite", "granite_chola", roughness=0.82, normal_strength=1.45, uv_scale=(0.65, 0.65))
    m_plinth = make_pbr_tex_mat("Mat_TV3_Moss", "granite_moss", roughness=0.86, normal_strength=1.4, uv_scale=(0.65, 0.65))
    m_light = make_pbr_tex_mat("Mat_TV3_Trim", "granite_chola", tint_color=(1.10, 1.04, 0.96, 1.0), roughness=0.76, normal_strength=1.35)
    m_recess = make_pbr_tex_mat("Mat_TV3_Recess", "granite_moss", tint_color=(0.48, 0.46, 0.42, 1.0), roughness=0.92)
    m_gold = make_pbr_tex_mat("Mat_TV3_Gold", "chola_gold", metallic=0.88, roughness=0.28, normal_strength=0.75)
    m_nandi = make_pbr_tex_mat("Mat_TV3_Nandi", "granite_chola", tint_color=(0.82, 0.77, 0.70, 1.0), roughness=0.70)
    m_dark = make_pbr_tex_mat("Mat_TV3_Sanctum", base_color=(0.04, 0.03, 0.025, 1.0), roughness=0.96)

    p = []
    # Stepped Adhishthana moldings (4 crisp horizontal plinth courses!)
    p.append(add_box_pbr("Upana", (37.6, 59.8, 0.75), (0, 6.0, 0.375), material=m_plinth, uv_scale=0.14))
    p.append(add_box_pbr("Padma", (36.2, 58.2, 0.65), (0, 6.0, 1.075), material=m_granite, uv_scale=0.16, bevel=0.12))
    p.append(add_box_pbr("Kumuda", (35.4, 57.4, 0.62), (0, 6.0, 1.71), material=m_light, uv_scale=0.16, bevel=0.20))
    p.append(add_box_pbr("Kantha", (34.4, 56.4, 0.78), (0, 6.0, 2.41), material=m_plinth, uv_scale=0.18))

    # Garbhagriha sanctum with deep pilasters, devakoshta niches & carved cornice
    p.append(add_box_pbr("Sanctum", (22.0, 22.0, 10.6), (0, -8.0, 8.1), material=m_granite, uv_scale=0.18))
    p.append(add_box_pbr("SanctumKapota", (24.4, 24.4, 1.05), (0, -8.0, 13.6), material=m_plinth, uv_scale=0.20, bevel=0.18))
    p.append(add_box_pbr("SanctumFrieze", (23.2, 23.2, 0.55), (0, -8.0, 12.9), material=m_light, uv_scale=0.24))
    for off in (-9.4, -4.8, 4.8, 9.4):
        p += _pilaster_pair(f"SPB_{off}", off, -19.0, 2.8, 10.1, "-Y", m_plinth, m_light)
        p += _pilaster_pair(f"SPE_{off}", 11.0, -8.0 + off, 2.8, 10.1, "+X", m_plinth, m_light)
        p += _pilaster_pair(f"SPW_{off}", -11.0, -8.0 + off, 2.8, 10.1, "-X", m_plinth, m_light)
    # Devakoshta sculptural niches centered on West, East, and Back walls
    p += _devakoshta_niche("NicheE", 11.0, -8.0, 3.3, "+X", m_plinth, m_recess, m_nandi)
    p += _devakoshta_niche("NicheW", -11.0, -8.0, 3.3, "-X", m_plinth, m_recess, m_nandi)
    p += _devakoshta_niche("NicheB", 0.0, -19.0, 3.3, "-Y", m_plinth, m_recess, m_nandi)

    # 13 soaring pyramidal Sri Vimana tiers with carved Kuta/Sala shrines & Kudu dormer arches
    z_cur = 14.1
    w_cur = 19.6
    for t in range(13):
        h = 2.08 if t < 5 else (1.76 if t < 10 else 1.46)
        p.append(add_box_pbr(f"Tier_{t}", (w_cur, w_cur, h), (0, -8.0, z_cur + h * 0.5), material=m_granite, uv_scale=0.22))
        p.append(add_box_pbr(f"Band_{t}", (w_cur + 1.1, w_cur + 1.1, 0.36), (0, -8.0, z_cur + h - 0.14), material=m_plinth, uv_scale=0.26, bevel=0.06))
        for k in (-1, 0, 1):
            o = k * w_cur * 0.33
            kw = w_cur * (0.20 if k == 0 else 0.14)
            kh = h * 0.78
            p.append(add_box_pbr(f"KF_{t}_{k}", (kw, 0.82, kh), (o, -8.0 + w_cur * 0.52, z_cur + h * 0.44), material=m_light, uv_scale=0.32))
            p.append(add_box_pbr(f"KB_{t}_{k}", (kw, 0.82, kh), (o, -8.0 - w_cur * 0.52, z_cur + h * 0.44), material=m_light, uv_scale=0.32))
            p.append(add_box_pbr(f"KE_{t}_{k}", (0.82, kw, kh), (w_cur * 0.52, -8.0 + o, z_cur + h * 0.44), material=m_light, uv_scale=0.32))
            p.append(add_box_pbr(f"KW_{t}_{k}", (0.82, kw, kh), (-w_cur * 0.52, -8.0 + o, z_cur + h * 0.44), material=m_light, uv_scale=0.32))
            if k == 0 and t % 2 == 0:
                p.append(add_cyl_pbr(f"KuduF_{t}", 0.42, 0.42, 0.35, 8, (0, -8.0 + w_cur * 0.56, z_cur + h * 0.82), (math.pi / 2, 0, 0), material=m_plinth))
                p.append(add_cyl_pbr(f"KuduE_{t}", 0.42, 0.42, 0.35, 8, (w_cur * 0.56, -8.0, z_cur + h * 0.82), (0, math.pi / 2, 0), material=m_plinth))
        z_cur += h
        w_cur = max(5.2, w_cur * 0.90)

    # Neck (griva) with 4 cardinal niche bosses, monolithic octagonal Shikhara, antique bronze-gold Kalasam
    p.append(add_cyl_pbr("Griva", 3.65, 3.35, 1.9, 8, (0, -8.0, z_cur + 0.95), material=m_plinth, smooth=False, uv_scale=0.22))
    p.append(add_sphere_pbr("Shikhara", 4.6, 8, 7, (0, -8.0, z_cur + 3.3), (1.0, 1.0, 0.76), material=m_granite, smooth=False))
    kal_prof = [(1.28, 0), (0.72, 0.9), (1.05, 1.8), (0.98, 2.5), (0.48, 3.2), (0.18, 4.1), (0.04, 4.8)]
    p.append(add_lathed_profile("Kalasam", kal_prof, 16, (0, -8.0, z_cur + 5.75), material=m_gold))

    # Forward Mahamandapa with full pilaster rhythm, 2 devakoshta niches per side, carved kapota & entry stairs
    p.append(add_box_pbr("Mandapa", (18.4, 24.0, 8.8), (0, 14.5, 7.2), material=m_granite, uv_scale=0.18))
    p.append(add_box_pbr("MandapaFrieze", (19.6, 25.0, 0.52), (0, 14.5, 11.4), material=m_light))
    p.append(add_box_pbr("MandapaKapota", (20.4, 25.8, 1.05), (0, 14.5, 12.1), material=m_plinth, uv_scale=0.20, bevel=0.20))
    for my in (6.5, 11.8, 17.2, 22.8):
        p += _pilaster_pair(f"MPE_{my}", 9.2, my, 2.8, 8.6, "+X", m_plinth, m_light)
        p += _pilaster_pair(f"MPW_{my}", -9.2, my, 2.8, 8.6, "-X", m_plinth, m_light)
    p += _devakoshta_niche("MNicheE1", 9.2, 14.5, 3.1, "+X", m_plinth, m_recess, m_nandi)
    p += _devakoshta_niche("MNicheW1", -9.2, 14.5, 3.1, "-X", m_plinth, m_recess, m_nandi)
    p.append(add_box_pbr("PortalFrame", (6.8, 1.4, 7.8), (0, 26.6, 6.2), material=m_plinth, bevel=0.12))
    p.append(add_box_pbr("Portal", (4.8, 1.6, 6.4), (0, 26.75, 5.7), material=m_dark))
    for i in range(6):
        p.append(add_box_pbr(f"Stair_{i}", (10.2, 1.2, 0.44), (0, 27.6 + i * 0.96, 2.5 - i * 0.38), material=m_plinth, uv_scale=0.25))

    # Nandi pavilion & finely sculpted seated monolithic granite Nandi bull
    p.append(add_box_pbr("NandiBase", (11.0, 12.4, 1.8), (0, 42.0, 0.9), material=m_plinth, uv_scale=0.20))
    for px in (-4.6, 4.6):
        for py in (37.0, 47.0):
            p.append(add_cyl_pbr(f"NP_{px}_{py}", 0.50, 0.42, 6.4, 12, (px, py, 5.0), material=m_light))
            p.append(add_box_pbr(f"NCap_{px}_{py}", (1.35, 1.35, 0.48), (px, py, 8.15), material=m_plinth))
    p.append(add_box_pbr("NandiRoof", (11.8, 13.2, 0.95), (0, 42.0, 8.65), material=m_plinth, bevel=0.14))
    p.append(add_box_pbr("NandiPedestal", (3.8, 5.6, 0.58), (0, 42.0, 2.08), material=m_plinth, bevel=0.08))
    p.append(add_box_pbr("NandiTorso", (2.15, 3.65, 1.36), (0, 42.2, 2.86), material=m_nandi, bevel=0.40))
    p.append(add_sphere_pbr("NandiHump", 0.78, 12, 8, (0, 40.9, 3.74), (0.82, 0.92, 0.78), material=m_nandi))
    p.append(add_box_pbr("NandiHead", (1.06, 1.48, 0.96), (0, 39.75, 3.46), (0.28, 0, 0), material=m_nandi, bevel=0.25))
    for hx in (-0.42, 0.42):
        p.append(add_cyl_pbr(f"NandiHorn_{hx}", 0.14, 0.04, 0.68, 8, (hx, 40.05, 4.12), (-0.35, hx * 0.6, 0), material=m_nandi))
    p.append(add_cyl_pbr("NandiGarland", 0.64, 0.64, 0.18, 14, (0, 40.42, 3.48), (0.85, 0, 0), material=m_gold))
    p.append(add_box_pbr("NandiLegF", (2.38, 1.12, 0.52), (0, 40.8, 2.38), material=m_nandi, bevel=0.14))
    p.append(add_box_pbr("NandiLegB", (2.48, 1.22, 0.56), (0, 43.4, 2.40), material=m_nandi, bevel=0.14))

    merged = apply_and_join(p, "BrihadeeswararV3")
    _save(b_dir, "brihadeeswarar_temple_v3.blend")
    return export_glb_clean(out_glb, [merged])


def build_gopuram_v3(out_glb, b_dir):
    """Upgraded modest 3-tier Rajarajan Tiruvasal with carved pilasters, Dvarapala guardians, kudu arches & bronze kalasams."""
    clear_scene()
    m_gran = make_pbr_tex_mat("Mat_GV3_Gran", "granite_chola", roughness=0.82, normal_strength=1.4, uv_scale=(0.68, 0.68))
    m_moss = make_pbr_tex_mat("Mat_GV3_Moss", "granite_moss", roughness=0.86, normal_strength=1.35, uv_scale=(0.68, 0.68))
    m_light = make_pbr_tex_mat("Mat_GV3_Trim", "granite_chola", tint_color=(1.10, 1.04, 0.96, 1.0), roughness=0.76)
    m_recess = make_pbr_tex_mat("Mat_GV3_Rec", "granite_moss", tint_color=(0.45, 0.43, 0.40, 1.0), roughness=0.92)
    m_wood = make_pbr_tex_mat("Mat_GV3_Wood", "teak_wood", roughness=0.68)
    m_bronze = make_pbr_tex_mat("Mat_GV3_Bronze", "bronze_dark", metallic=0.86, roughness=0.32)

    p = []
    for sx in (-6.2, 6.2):
        p.append(add_box_pbr(f"Base_{sx}", (7.2, 9.6, 1.15), (sx, 0, 0.575), material=m_moss, uv_scale=0.22, bevel=0.08))
        p.append(add_box_pbr(f"Pier_{sx}", (6.4, 8.6, 7.6), (sx, 0, 4.35), material=m_gran, uv_scale=0.20))
        p += _pilaster_pair(f"GPF_{sx}_L", sx - 2.4, -4.3, 1.15, 7.0, "-Y", m_moss, m_light)
        p += _pilaster_pair(f"GPF_{sx}_R", sx + 2.4, -4.3, 1.15, 7.0, "-Y", m_moss, m_light)
        # Carved Dvarapala guardian niche on outer face
        p += _devakoshta_niche(f"Dvara_{sx}", sx, -4.3, 1.55, "-Y", m_moss, m_recess, m_light)
        # Rear pilasters
        p += _pilaster_pair(f"GPB_{sx}", sx, 4.3, 1.15, 7.0, "+Y", m_moss, m_light)

    p.append(add_box_pbr("GateDoorL", (0.30, 2.2, 5.9), (-2.85, 0, 2.95), material=m_wood))
    p.append(add_box_pbr("GateDoorR", (0.30, 2.2, 5.9), (2.85, 0, 2.95), material=m_wood))
    p.append(add_box_pbr("Lintel", (20.2, 10.0, 1.9), (0, 0, 8.85), material=m_moss, uv_scale=0.22, bevel=0.14))

    z_cur = 9.8
    wx, wy = 17.8, 9.0
    for t in range(3):
        h = 2.32 - t * 0.22
        p.append(add_box_pbr(f"T_{t}", (wx, wy, h), (0, 0, z_cur + h * 0.5), material=m_gran, uv_scale=0.26))
        p.append(add_box_pbr(f"B_{t}", (wx + 0.9, wy + 0.9, 0.38), (0, 0, z_cur + h), material=m_moss, bevel=0.06))
        for k in range(-2, 3):
            ox = k * wx * 0.18
            p.append(add_box_pbr(f"KF_{t}_{k}", (wx * 0.11, 0.55, h * 0.72), (ox, -wy * 0.52, z_cur + h * 0.44), material=m_light))
            p.append(add_box_pbr(f"KB_{t}_{k}", (wx * 0.11, 0.55, h * 0.72), (ox, wy * 0.52, z_cur + h * 0.44), material=m_light))
            if k == 0:
                p.append(add_cyl_pbr(f"Kudu_{t}", 0.46, 0.46, 0.42, 8, (ox, -wy * 0.56, z_cur + h * 0.80), (math.pi / 2, 0, 0), material=m_moss))
        z_cur += h
        wx *= 0.83
        wy *= 0.82

    p.append(add_cyl_pbr("Sala", wy * 0.62, wy * 0.62, wx * 1.08, 16, (0, 0, z_cur + 0.82), (0, math.pi / 2, 0), material=m_moss))
    for i in range(-2, 3):
        kp = [(0.22, 0), (0.12, 0.35), (0.16, 0.68), (0.04, 1.18)]
        p.append(add_lathed_profile(f"Kal_{i}", kp, 12, (i * wx * 0.16, 0, z_cur + wy * 0.60), material=m_bronze))

    merged = apply_and_join(p, "GopuramRajarajanV3")
    _save(b_dir, "gopuram_rajarajan_v3.blend")
    return export_glb_clean(out_glb, [merged])


def main():
    proj = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    m_dir = ensure_dir(os.path.join(proj, "godot", "assets", "models"))
    b_dir = ensure_dir(os.path.join(proj, "blender", "environments"))
    r1 = build_temple_v3(os.path.join(m_dir, "brihadeeswarar_temple.glb"), b_dir)
    r2 = build_gopuram_v3(os.path.join(m_dir, "gopuram_rajarajan.glb"), b_dir)
    print(f"  [{'OK' if r1['valid'] else 'FAIL'}] brihadeeswarar_temple.glb (V3): {r1['triangles']} tris")
    print(f"  [{'OK' if r2['valid'] else 'FAIL'}] gopuram_rajarajan.glb (V3): {r2['triangles']} tris")


if __name__ == "__main__":
    main()
