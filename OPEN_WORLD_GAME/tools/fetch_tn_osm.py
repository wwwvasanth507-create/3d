"""Fetch real OpenStreetMap (ODbL) roads, buildings, temples, water & place names for Tamil Nadu zones.

Strictly zero-cost, open-data, legal alternative to scraping Google Maps.
Attribution: © OpenStreetMap contributors (https://www.openstreetmap.org/copyright)
"""
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]

ZONES = [
    {
        "id": "thanjavur",
        "name_en": "Thanjavur — Brihadeeswarar Temple",
        "name_ta": "தஞ்சாவூர் — பெருவுடையார் கோவில்",
        "district": "Thanjavur",
        "era_note": "Imperial Chola Capital of Raja Raja Cholan I (1010 CE)",
        "lat": 10.7828,
        "lon": 79.1318,
        "radius_m": 450,
        "landmark_type": "brihadeeswarar",
        "spawn_offset": [0.0, 92.0],
    },
    {
        "id": "gangaikonda_cholapuram",
        "name_en": "Gangaikonda Cholapuram",
        "name_ta": "கங்கைகொண்ட சோழபுரம்",
        "district": "Ariyalur",
        "era_note": "Royal Chola Capital built by Rajendra Chola I (1025 CE)",
        "lat": 11.2063,
        "lon": 79.4494,
        "radius_m": 450,
        "landmark_type": "gangaikonda",
        "spawn_offset": [0.0, 82.0],
    },
    {
        "id": "madurai",
        "name_en": "Madurai — Meenakshi Amman Temple",
        "name_ta": "மதுரை — மீனாட்சி அம்மன் கோவில்",
        "district": "Madurai",
        "era_note": "Historic Pandya Temple City",
        "lat": 9.9195,
        "lon": 78.1193,
        "radius_m": 380,
        "landmark_type": "meenakshi",
        "spawn_offset": [0.0, 96.0],
    },
    {
        "id": "kanchipuram",
        "name_en": "Kanchipuram — Ekambareswarar Core",
        "name_ta": "காஞ்சிபுரம் — ஏகாம்பரநாதர் கோவில்",
        "district": "Kanchipuram",
        "era_note": "Ancient Pallava & Chola Temple Town",
        "lat": 12.8473,
        "lon": 79.6996,
        "radius_m": 400,
        "landmark_type": "gopuram_temple",
        "spawn_offset": [0.0, 88.0],
    },
    {
        "id": "chennai_mylapore",
        "name_en": "Chennai — Mylapore Kapaleeshwarar",
        "name_ta": "சென்னை — மயிலாப்பூர் கபாலீஸ்வரர்",
        "district": "Chennai",
        "era_note": "Historic Coastal Temple Quarter",
        "lat": 13.0338,
        "lon": 80.2698,
        "radius_m": 380,
        "landmark_type": "meenakshi",
        "spawn_offset": [0.0, 88.0],
    },
    {
        "id": "mamallapuram",
        "name_en": "Mamallapuram — Shore Temple",
        "name_ta": "மாமல்லபுரம் — கடற்கரைக் கோவில்",
        "district": "Chengalpattu",
        "era_note": "7th Century Coastal Pallava Port",
        "lat": 12.6168,
        "lon": 80.1993,
        "radius_m": 420,
        "landmark_type": "shore_temple",
        "spawn_offset": [-22.0, 68.0],
    },
]

ROAD_WIDTHS = {
    "motorway": 12.0,
    "trunk": 11.0,
    "primary": 9.5,
    "secondary": 8.0,
    "tertiary": 6.8,
    "residential": 5.4,
    "unclassified": 5.0,
    "living_street": 4.2,
    "service": 3.6,
    "pedestrian": 5.5,
    "footway": 2.4,
    "path": 2.0,
    "track": 3.0,
}


def latlon_to_xz(lat, lon, origin_lat, origin_lon):
    """Project WGS84 lat/lon to local metric Godot (x=East, z=South) coords."""
    dlat = lat - origin_lat
    dlon = lon - origin_lon
    m_per_deg_lat = 111132.92 - 559.82 * math.cos(2.0 * math.radians(origin_lat))
    m_per_deg_lon = 111412.84 * math.cos(math.radians(origin_lat))
    x = dlon * m_per_deg_lon
    z = -dlat * m_per_deg_lat
    return (round(x, 2), round(z, 2))


def query_overpass(ql):
    data = urllib.parse.urlencode({"data": ql}).encode("utf-8")
    last_err = None
    for ep in OVERPASS_ENDPOINTS:
        try:
            req = urllib.request.Request(
                ep,
                data=data,
                headers={"User-Agent": "CholaTamilNadu-OpenSourceGame/0.2"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            print(f"  [WARN] {ep} failed: {e}")
            time.sleep(1.5)
    raise RuntimeError(f"All Overpass endpoints failed: {last_err}")


def parse_height(tags):
    if "height" in tags:
        val = str(tags["height"]).lower().replace("m", "").strip()
        try:
            return max(3.2, min(48.0, float(val)))
        except ValueError:
            pass
    if "building:levels" in tags:
        try:
            return max(3.2, min(45.0, float(tags["building:levels"]) * 3.3))
        except ValueError:
            pass
    btype = tags.get("building", "yes")
    if btype in ("temple", "cathedral", "church", "mosque"):
        return 11.0
    if btype in ("commercial", "office", "retail", "hotel", "hospital", "school", "college"):
        return 9.5
    if btype in ("apartments",):
        return 12.0
    if btype in ("hut", "shed", "kiosk", "garage"):
        return 3.4
    return 5.8  # Standard Tamil Nadu 1–2 story house


def fetch_zone(zone, raw_dir, out_dir):
    zid = zone["id"]
    lat, lon, rad = zone["lat"], zone["lon"], zone["radius_m"]
    raw_path = os.path.join(raw_dir, f"{zid}_raw.json")
    out_path = os.path.join(out_dir, f"zone_{zid}.json")

    if os.path.isfile(raw_path) and os.path.getsize(raw_path) > 500:
        print(f"[OSM] Using cached raw JSON for {zid}")
        with open(raw_path, "r", encoding="utf-8") as f:
            osm = json.load(f)
    else:
        print(f"[OSM] Downloading real data for {zid} ({lat}, {lon}, r={rad}m)...")
        ql = f"""
[out:json][timeout:40];
(
  way(around:{rad},{lat},{lon})["highway"];
  way(around:{rad},{lat},{lon})["building"];
  way(around:{rad},{lat},{lon})["natural"="water"];
  way(around:{rad},{lat},{lon})["water"];
  way(around:{rad},{lat},{lon})["amenity"="place_of_worship"];
  way(around:{rad},{lat},{lon})["leisure"="park"];
  node(around:{rad},{lat},{lon})["amenity"="place_of_worship"];
  node(around:{rad},{lat},{lon})["historic"];
  node(around:{rad},{lat},{lon})["tourism"];
  node(around:{rad},{lat},{lon})["place"];
  node(around:{rad},{lat},{lon})["name"];
);
out body geom;
"""
        osm = query_overpass(ql)
        os.makedirs(raw_dir, exist_ok=True)
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(osm, f)
        print(f"  -> Saved {len(osm.get('elements', []))} raw elements to {raw_path}")

    roads = []
    buildings = []
    water_polys = []
    parks = []
    pois = []
    seen_poi_names = set()

    for el in osm.get("elements", []):
        tags = el.get("tags", {})
        etype = el.get("type")

        if etype == "way" and "geometry" in el:
            pts = [latlon_to_xz(p["lat"], p["lon"], lat, lon) for p in el["geometry"]]
            if len(pts) < 2:
                continue

            if "highway" in tags:
                hwy = tags["highway"]
                if hwy in ("construction", "proposed"):
                    continue
                roads.append({
                    "name": tags.get("name:en") or tags.get("name") or "",
                    "name_ta": tags.get("name:ta") or "",
                    "type": hwy,
                    "width": ROAD_WIDTHS.get(hwy, 4.5),
                    "pts": pts,
                })
            elif "building" in tags:
                if len(pts) < 4:
                    continue
                # Compute centroid & cap overly huge polygons that obscure gameplay
                cx = sum(p[0] for p in pts[:-1]) / max(1, len(pts) - 1)
                cz = sum(p[1] for p in pts[:-1]) / max(1, len(pts) - 1)
                buildings.append({
                    "name": tags.get("name:en") or tags.get("name") or "",
                    "name_ta": tags.get("name:ta") or "",
                    "type": tags.get("building", "yes"),
                    "height": round(parse_height(tags), 2),
                    "center": [round(cx, 2), round(cz, 2)],
                    "pts": pts[:-1],
                })
            elif tags.get("natural") == "water" or "water" in tags or tags.get("amenity") == "fountain":
                if len(pts) >= 4:
                    water_polys.append({
                        "name": tags.get("name:en") or tags.get("name") or "Temple Tank",
                        "name_ta": tags.get("name:ta") or "",
                        "pts": pts[:-1],
                    })
            elif tags.get("leisure") == "park":
                if len(pts) >= 4:
                    parks.append({
                        "name": tags.get("name:en") or tags.get("name") or "",
                        "pts": pts[:-1],
                    })
            if tags.get("amenity") == "place_of_worship" or tags.get("historic"):
                nm = tags.get("name:en") or tags.get("name") or ""
                if nm and nm not in seen_poi_names:
                    seen_poi_names.add(nm)
                    cx = sum(p[0] for p in pts) / len(pts)
                    cz = sum(p[1] for p in pts) / len(pts)
                    pois.append({
                        "name": nm,
                        "name_ta": tags.get("name:ta") or "",
                        "kind": "temple" if tags.get("amenity") == "place_of_worship" else "historic",
                        "pos": [round(cx, 2), round(cz, 2)],
                    })

        elif etype == "node" and "lat" in el and "lon" in el:
            nm = tags.get("name:en") or tags.get("name") or ""
            if not nm or nm in seen_poi_names:
                continue
            kind = ""
            if tags.get("amenity") == "place_of_worship":
                kind = "temple"
            elif tags.get("historic"):
                kind = "historic"
            elif tags.get("tourism"):
                kind = "tourism"
            elif tags.get("place"):
                kind = "place"
            elif tags.get("amenity") in ("school", "college", "hospital", "marketplace", "bus_station"):
                kind = tags["amenity"]
            if kind:
                seen_poi_names.add(nm)
                x, z = latlon_to_xz(el["lat"], el["lon"], lat, lon)
                pois.append({
                    "name": nm,
                    "name_ta": tags.get("name:ta") or "",
                    "kind": kind,
                    "pos": [x, z],
                })

    result = {
        "zone": zone,
        "attribution": "© OpenStreetMap contributors (ODbL)",
        "stats": {
            "roads": len(roads),
            "buildings": len(buildings),
            "water": len(water_polys),
            "parks": len(parks),
            "pois": len(pois),
        },
        "roads": roads,
        "buildings": buildings,
        "water": water_polys,
        "parks": parks,
        "pois": pois[:80],
    }

    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    print(f"  [OK] {zid}: {len(roads)} roads, {len(buildings)} buildings/houses, {len(water_polys)} water, {len(pois)} named POIs")
    return result


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    raw_dir = os.path.join(root, "data", "osm_raw")
    out_dir = os.path.join(root, "godot", "assets", "map_data")
    os.makedirs(out_dir, exist_ok=True)

    only = sys.argv[1:] if len(sys.argv) > 1 else None
    summary = []
    for z in ZONES:
        if only and z["id"] not in only:
            continue
        res = fetch_zone(z, raw_dir, out_dir)
        summary.append({"id": z["id"], "name": z["name_en"], "stats": res["stats"]})
        time.sleep(1.0)

    print("\n=== REAL OSM FETCH SUMMARY ===")
    for s in summary:
        print(f"  {s['id']}: {s['stats']}")


if __name__ == "__main__":
    main()
