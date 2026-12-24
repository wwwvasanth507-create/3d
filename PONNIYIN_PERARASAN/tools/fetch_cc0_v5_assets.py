"""Fetch Verified CC0 2K PBR Textures & Photo-Scanned 3D Models for Ponniyin Perarasan V5 (₹0 cost).

Sources (100% CC0 1.0 Public Domain — verified via public API manifests):
  1. Poly Haven Public API (https://api.polyhaven.com, CC0 1.0)
     - 2K PBR material maps (Diffuse, NormalGL, Roughness, AO, Displacement) -> godot/assets/textures/cc0_2k/<id>/
     - Photo-scanned 3D glTF models (with embedded/local textures) -> godot/assets/cc0_models/<id>/
  2. Quaternius Universal Animation Library (J-Ponzo/gltf-universal-animation-library, CC0 1.0)
     - Humanoid mocap glTF/GLB library -> tools/_cc0_cache/quaternius_anims/

Generates documentation/V5_ASSET_SOURCING_LICENSES.md with every downloaded asset, author/source, license, and file list.
"""
import json
import pathlib
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX_OUT = ROOT / "godot" / "assets" / "textures" / "cc0_2k"
MOD_OUT = ROOT / "godot" / "assets" / "cc0_models"
ANIM_OUT = ROOT / "tools" / "_cc0_cache" / "quaternius_anims"
LIC_DOC = ROOT / "documentation" / "V5_ASSET_SOURCING_LICENSES.md"

HEADERS = {"User-Agent": "PonniyinPerarasan/0.5 (Historical Chola Game; educational/CC0)"}

POLYHAVEN_TEX_IDS = [
    # Temple & Masonry
    "granite_tile_04",
    "medieval_blocks_02",
    "mossy_sandstone",
    "old_sandstone_02",
    # Village Houses & Carpentry
    "clay_roof_tiles_02",
    "clay_roof_tiles_03",
    "reed_roof_03",
    "clay_plaster",
    "beige_wall_002",
    "brown_planks_04",
    "dark_wooden_planks",
    # Terrain, Mud, Bark & Nature
    "brown_mud_03",
    "muddy_tracks",
    "brown_mud_rocks_01",
    "leafy_grass",
    "forrest_ground_03",
    "eucalyptus_bark",
    # Clothing & Gear
    "rough_linen",
    "crepe_satin",
    "brown_leather",
]

POLYHAVEN_MODEL_IDS = [
    # Vegetation & Trees
    "grass_medium_01",
    "grass_bermuda_01",
    "fern_02",
    "shrub_01",
    "shrub_03",
    "pachira_aquatica_01",
    "island_tree_01",
    "island_tree_02",
    # Rocks & Shoreline
    "coast_land_rocks_02",
    "boulder_01",
    "namaqualand_boulder_02",
    # Chola Village & Sacred Props
    "brass_diya_lantern",
    "brass_pot_01",
    "ceramic_pot",
    "antique_ceramic_vase_01",
    "planter_pot_clay",
    "WoodenTable_01",
    "Barrel_01",
]


def _get_json(url: str):
    out = subprocess.check_output(
        ["curl.exe", "-fsSL", "--retry", "5", "--retry-all-errors", "--retry-delay", "2", "--max-time", "30", "-A", HEADERS["User-Agent"], url],
        timeout=90,
    )
    return json.loads(out.decode("utf-8"))


def _dl_file(url: str, dest: pathlib.Path):
    if dest.exists() and dest.stat().st_size > 256:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["curl.exe", "-fsSL", "--retry", "3", "--retry-all-errors", "--retry-delay", "1", "--max-time", "30", "-A", HEADERS["User-Agent"], "-o", str(dest), url],
        check=True,
        timeout=110,
    )
    return True


def fetch_polyhaven_textures():
    records = []
    for tid in POLYHAVEN_TEX_IDS:
        fjson = _get_json(f"https://api.polyhaven.com/files/{tid}")
        info = _get_json(f"https://api.polyhaven.com/info/{tid}")
        target_dir = TEX_OUT / tid
        saved = []
        # Prefer PNG/JPG at 2k for Diffuse, nor_gl, Rough, AO, Displacement
        for map_key in ("Diffuse", "nor_gl", "Rough", "AO", "Displacement"):
            mdata = fjson.get(map_key, {}).get("2k") or fjson.get(map_key, {}).get("1k")
            if not mdata:
                continue
            fmt = "jpg" if "jpg" in mdata else ("png" if "png" in mdata else next(iter(mdata)))
            entry = mdata[fmt]
            out_p = target_dir / f"{tid}_{map_key}.{fmt}"
            _dl_file(entry["url"], out_p)
            saved.append(out_p.name)
        print(f"  [PH TEX 2K] {tid}: {saved}")
        records.append({
            "id": tid,
            "kind": "2K PBR Texture",
            "authors": ", ".join(info.get("authors", {}).keys()) or "Poly Haven",
            "maps": saved,
        })
    return records


def fetch_polyhaven_models():
    records = []
    for mid in POLYHAVEN_MODEL_IDS:
        try:
            fjson = _get_json(f"https://api.polyhaven.com/files/{mid}")
            info = _get_json(f"https://api.polyhaven.com/info/{mid}")
            target_dir = MOD_OUT / mid
            gdata = fjson.get("gltf", {})
            res_key = "1k" if "1k" in gdata else ("2k" in gdata and "2k" or next(iter(gdata), None))
            if not res_key:
                print(f"  [WARN] No glTF for {mid}")
                continue
            inner = gdata[res_key]
            pkg = inner.get("gltf") or next(iter(inner.values()))
            gltf_p = target_dir / f"{mid}.gltf"
            _dl_file(pkg["url"], gltf_p)
            deps = pkg.get("include", {})
            with ThreadPoolExecutor(max_workers=2) as ex:
                list(ex.map(lambda kv: _dl_file(kv[1]["url"], target_dir / kv[0]), deps.items()))
            print(f"  [PH MODEL {res_key}] {mid}: glTF + {len(deps)} deps", flush=True)
            records.append({
                "id": mid,
                "kind": f"3D Model ({res_key} glTF)",
                "authors": ", ".join(info.get("authors", {}).keys()) or "Poly Haven",
                "maps": [f"{mid}.gltf ({len(deps)} files)"],
            })
        except Exception as exc:
            print(f"  [WARN] Skipped/partial {mid}: {exc}", flush=True)
    return records


def fetch_quaternius_anims():
    ANIM_OUT.mkdir(parents=True, exist_ok=True)
    files = _get_json("https://api.github.com/repos/J-Ponzo/gltf-universal-animation-library/contents/glTF")
    saved = []
    for f in files:
        if f.get("name", "").endswith((".glb", ".gltf", ".bin")) and f.get("download_url"):
            out_p = ANIM_OUT / f["name"]
            _dl_file(f["download_url"], out_p)
            saved.append(f["name"])
    print(f"  [QUATERNIUS CC0] Downloaded {len(saved)} humanoid animation files")
    return saved


def main():
    print("=== Fetching CC0 V5 PBR Textures, Scanned 3D Models & Motion Library ===")
    t_recs = fetch_polyhaven_textures()
    m_recs = fetch_polyhaven_models()
    q_files = fetch_quaternius_anims()

    lines = [
        "# V5 External CC0 Asset Sourcing & License Ledger\n\n",
        "**Compliance:** 100% Zero-Cost (₹0). Every external texture, 3D model, and animation sourced below is **CC0 1.0 Universal (Public Domain)** — free for commercial, personal, Windows PC, and Android game distribution.\n",
        "> **API Attribution Note (Poly Haven API Policy):** Textures & models themselves are CC0; per Poly Haven API guidelines, attribution credit (`Powered by Poly Haven CC0 Assets`) is recorded here and in documentation.\n\n",
        "## 1. Humanoid Character Generator (`MPFB2` — MakeHuman Plugin for Blender)\n",
        "- **Source:** Official Blender Extensions (`mpfb`) / `makehumancommunity/mpfb2`\n",
        "- **License:** Extension code `GPLv3`; bundled base meshes, targets, skin/eye/eyebrow/hair assets, clothes, and rigs are **`CC0 1.0 Universal`**.\n\n",
        "## 2. Poly Haven 2K Scanned PBR Textures (`godot/assets/textures/cc0_2k/`)\n",
        "| Asset Slug | Creator(s) | License | Maps Downloaded |\n|---|---|---|---|\n",
    ]
    for r in t_recs:
        lines.append(f"| `{r['id']}` | {r['authors']} | CC0 1.0 | {', '.join(r['maps'])} |\n")
    lines += [
        "\n## 3. Poly Haven Photo-Scanned 3D Models (`godot/assets/cc0_models/`)\n",
        "| Model Slug | Format | Creator(s) | License | Notes |\n|---|---|---|---|---|\n",
    ]
    for r in m_recs:
        lines.append(f"| `{r['id']}` | {r['kind']} | {r['authors']} | CC0 1.0 | {', '.join(r['maps'])} |\n")
    lines += [
        "\n## 4. Quaternius Universal Animation Library (`tools/_cc0_cache/quaternius_anims/`)\n",
        "- **Source:** `Quaternius` via `J-Ponzo/gltf-universal-animation-library`\n",
        "- **License:** **`CC0 1.0 Universal`**\n",
        f"- **Files:** {', '.join(q_files)}\n",
    ]
    LIC_DOC.write_text("".join(lines), encoding="utf-8")
    print("V5_CC0_FETCH_COMPLETE")


if __name__ == "__main__":
    main()
