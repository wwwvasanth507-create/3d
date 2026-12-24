# Graphics Upgrade Plan — V1 (Realistic Historical Cinematic 3D)

## Stage 1 — High-Resolution Procedural PBR Texture Library (`generate_pbr_textures.py`)
Generate **seamless 1024×1024 (and 2048×2048 hero) Albedo + Sobel Tangent Normal + Roughness + AO maps** using `numpy` — zero cost, zero paid textures, embedded or imported with VRAM compression (`S3TC/BPTC` PC, `ETC2/ASTC` Android):
- Weathered Thanjavur ochre granite ashlar courses (temple & gopuram)
- Mossy temple plinth / riverbank granite
- Carved Tamil-style *Kalvettu* inscription plaque (albedo + deep chiseled normal + roughness)
- Terracotta barrel roof tiles (corrugated height → crisp normal & roughness!)
- Warm lime-plaster village wall with subtle weathering & bottom damp stain
- Carved aged teakwood & rope wrap
- Packed Kaveri delta red-ochre earthen road with ruts & pebbles
- Rich organic delta grass & wet riverbank mud
- Fibrous coconut palm bark & neem bark
- Rajaraja royal silk *angavastram* (crimson + gold zari weave), ivory *kasavu veshti*, warm hammered Chola gold, human skin subsurface-warm micro-texture!

## Stage 2 — Sculpted Anatomical Character & Animation Overhaul (`build_chola_characters.py`)
- Continuous lofted anatomical human mesh (broad athletic shoulders, tapered waist, chest pectorals, hips, rounded thighs/calves, biceps/forearms, neck, sculpted head with brow ridge, eye sockets, eyeballs/iris/eyebrows, nose bridge, cheekbones, lips, ears, jawline, mustache/trimmed beard, tied royal hair knot, articulated hand palm + thumb + 4 fingers, leather/gold sandals!).
- Historically informed Chola garments (`[B]` reconstruction documented from bronze iconography): draped layered *veshti* folds with gold zari borders, diagonal woven silk *angavastram*, sculpted crimson waist sash (*kamarbandh*), detailed multi-tier golden *kireedam/makuta* crown with lotus-petal rim & cabochon ruby, layered *haram* necklaces, *vanki* armlets, *udayaval* curved-guard sword.
- **Full smooth-blended animation suite** (14 actions via `AnimationTree` / smooth crossfade `AnimationPlayer`):
  `Idle`, `Walk`, `Run`, `TurnL`, `TurnR`, `StartMove`, `StopMove`, `LookAround`, `Interact`, `SwordDraw`, `Slash1`, `Slash2`, `Block`, `Parry`, `Dodge`, `HitReact`, `Death`, `Recover`, `Jump`.
- **Distinct NPCs:** `npc_guard.glb` (Captain Veerapandi — bronze lamellar armor, crested helmet, shield & spear), `npc_elder.glb` (Elder Kandan — silver hair bun, white *veshti*, *angavastram*, walking staff), `npc_villager_a.glb` & `npc_merchant.glb` (distinct builds, skin/garment tones, cloths).

## Stage 3 — Architecture, Temple, Props & Natural Foliage (`build_chola_world_assets.py`)
- **Upgraded `brihadeeswarar_temple_v2.glb` & `gopuram_chola_v2.glb`:** real granite ashlar PBR maps, stepped *adhishthana* moldings, pilaster capitals, *kudu* horseshoe motifs, carved lintels, recessed dark sanctum, sculpted bronze *kalasams*, monolithic Nandi mandapam.
- **Upgraded `chola_house_thinnai_v2.glb`:** sculpted corrugated terracotta barrel-tile roof, carved pillar brackets, raised *thinnai* seats, carved wooden paneled door, plaster & stone plinth PBR, eaves rafters, porch pots.
- **New story props:** `bullock_cart.glb`, `market_stall.glb`, `village_well.glb`, `clay_pots.glb`, `grain_storage.glb`, `stone_wall.glb`, `ghat_steps.glb`, `oil_lamp_vilakku_v2.glb`, `chola_inscription_stele_v2.glb`, `training_post_v2.glb`.
- **Realistic vegetation:** 2 curving **coconut palm** variants with individual V-angled leaflet fronds (NOT flat planks!), 2 **branching neem/banyan broadleaf trees** with organic layered leaf clusters, **shrub clusters**, **grass blade tufts**, **canal reeds**, and **granite river boulders**.

## Stage 4 — Terrain, Kaveri Canal, Sky, Lighting, Camera & UI
- Real **sculpted heightmapped terrain** (`ArrayMesh` + `ConcavePolygonShape3D` collision!) with **sunken Kaveri canal bed**, sloped mossy banks, granite *padithurai* bathing steps, undulating earthen road with vertex-blended dirt/grass/mud splatting shader (`terrain_chola.gdshader`)!
- Dense **`MultiMeshInstance3D`** grass blades, reeds, shrubs, and scattered stones (hundreds of blades in 1 draw call!).
- Upgraded **`water_kaveri.gdshader`** (animated multi-octave normal ripples, depth-tinted emerald/amber Kaveri hue, shoreline foam edge, sky Fresnel reflection, sun specular glint).
- Custom **`sky_chola.gdshader`** (warm golden atmospheric scattering, soft volumetric-look cumulus clouds drifting gently, radiant sun disk, Morning / Afternoon / Golden Evening presets via `L` key!).
- **Cinematic Lighting & Post:** ACES Filmic, `tonemap_exposure = 0.88`, low raking golden sunlight with soft 4-split shadows, `SSAO`, `ReflectionProbe`, subtle `Glow`, aerial perspective fog, `Adjustment` color grading.
- **Camera & UI:** Smoothly damped third-person camera with subtle sprint FOV boost, camera mode toggle (`C`), wall collision, **ZERO oversized floating center labels**, sleek compact Tamil+English top panels + bottom proximity pill!
- **Real GPU Screenshot Verification:** Capture actual RTX 4050 rendered screenshots of gameplay, character close-up, temple vista, canal & market, and `HIGH`/`MEDIUM`/`LOW` presets — visually inspect every PNG!
