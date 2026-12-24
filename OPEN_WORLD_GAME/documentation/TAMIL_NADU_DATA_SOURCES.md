# Tamil Nadu Real Map Data Sources, Licensing & Scale Notes

## 1. Why OpenStreetMap Instead of Google Maps?
- **Google Maps Terms of Service** strictly prohibit scraping, bulk downloading, caching, or redistributing Google Maps tiles/roads/buildings inside a game, and Google Maps Platform 3D/Maps APIs require paid billing accounts (violating our strict **₹0 Zero-Cost Policy**).
- **OpenStreetMap (OSM)** via the public **Overpass API** is **100% free, open-data (ODbL), legal for game worlds** with proper attribution (`© OpenStreetMap contributors`), and supplies **real Tamil Nadu streets, building/house footprints, temple compounds, water tanks, parks, and English/Tamil place names**.

## 2. Live Real Data Fetched (Milestone 0.2.0)
Generated via `OPEN_WORLD_GAME/tools/fetch_tn_osm.py` (cached in `data/osm_raw/` and exported to `godot/assets/map_data/`):

| Zone ID | Location (Real GPS) | Radius | Real Roads | Real Buildings/Houses | Water Bodies | Named POIs |
|---|---|---:|---:|---:|---:|---:|
| `thanjavur` | Brihadeeswarar Temple (`10.7828, 79.1318`) | 450 m | 88 | 515 | 7 | 17 |
| `gangaikonda_cholapuram` | Gangaikonda Cholapuram (`11.2063, 79.4494`) | 450 m | 21 | 6 | 1 | 3 |
| `madurai` | Meenakshi Amman Temple (`9.9195, 78.1193`) | 380 m | 105 | 93 | 1 | 23 |
| `kanchipuram` | Ekambareswarar Core (`12.8473, 79.6996`) | 400 m | 45 | 580 | 4 | 17 |
| `chennai_mylapore` | Kapaleeshwarar Temple (`13.0338, 80.2698`) | 380 m | 93 | 297 | 4 | 11 |
| `mamallapuram` | Shore Temple Coast (`12.6168, 80.1993`) | 420 m | 34 | 11 | 1 | 31 |
| **Total Real 3D Zones** | **6 Iconic Tamil Nadu Sites** | — | **386** | **1,502** | **18** | **102** |

Plus **Full Tamil Nadu Statewide Atlas** (`tn_atlas.json`):
- **All 38 official Tamil Nadu districts** (English + Tamil names & HQ GPS coordinates)
- **7 major National Highway corridors** (`NH-44`, `NH-32`, `NH-48`, `NH-38`, `NH-83`, `NH-36`, `ECR`)
- **4 major rivers** (Kaveri, Vaigai, Palar, Thamirabarani)
- **11 major historic temples**

## 3. Expanding to Any Other Tamil Nadu City or Larger Radius
Edit `ZONES` in `OPEN_WORLD_GAME/tools/fetch_tn_osm.py` (add e.g. Srirangam, Rameswaram, Kumbakonam, Coimbatore, Tirunelveli, Kanyakumari, or increase `radius_m`) and run:
```powershell
C:\Users\wwwva\AppData\Local\Programs\Python\Python312\python.exe OPEN_WORLD_GAME/tools/fetch_tn_osm.py
```

## 4. Honest Scale & Detail Limitations
- All of Tamil Nadu spans **130,058 km²** with tens of millions of buildings. Packing every single house across the entire state at 1:1 inch-level 3D detail is physically impossible on a 6 GB VRAM laptop / Android phone.
- This milestone provides the **complete 38-district Tamil Nadu strategic map + 6 real-OSM playable 3D urban/temple cores**, plus an automated repeatable pipeline to fetch and add more real zones on demand.
- Areas with sparser OSM mapping (such as rural Gangaikonda Cholapuram and parts of Mamallapuram) show fewer building footprints because those polygons have not yet been digitized by OSM contributors.
- **Historical vs. Modern blend:** Roads/buildings follow real current OpenStreetMap geometry so routes and street names match real Tamil Nadu maps, while central monuments, guards, Raja Raja Cholan I, and the Royal Chola Chariot celebrate the Chola imperial heritage.

## 5. Attribution
- Map geometry & POI names: **© OpenStreetMap contributors**, licensed under the **Open Database License (ODbL)**.
