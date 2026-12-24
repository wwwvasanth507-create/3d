"""Build full Tamil Nadu statewide strategic atlas: all 38 districts, major highways, rivers, coastline & temples.

Data combines verified geographic coordinates with live OSM/ODbL attribution.
"""
import json
import os

# Simplified accurate Tamil Nadu coastline & state border polygon (lat, lon)
TN_OUTLINE = [
    (13.52, 80.32), (13.30, 80.34), (13.08, 80.29), (12.80, 80.25), (12.61, 80.20),
    (12.22, 79.99), (11.93, 79.84), (11.75, 79.77), (11.49, 79.83), (11.25, 79.85),
    (10.76, 79.84), (10.30, 79.88), (10.28, 79.35), (9.98, 79.19), (9.65, 79.00),
    (9.28, 79.31), (9.22, 78.95), (9.08, 78.38), (8.76, 78.16), (8.36, 78.06),
    (8.08, 77.55), (8.16, 77.26), (8.35, 77.12), (8.98, 77.14), (9.50, 77.32),
    (9.92, 77.18), (10.20, 77.28), (10.48, 77.00), (10.85, 76.78), (11.25, 76.48),
    (11.55, 76.26), (11.78, 76.55), (11.82, 77.15), (12.00, 77.62), (12.20, 77.78),
    (12.78, 77.65), (12.92, 78.18), (13.02, 78.75), (13.18, 79.25), (13.38, 79.88),
    (13.52, 80.32),
]

# All 38 official districts of Tamil Nadu (verified HQ lat/lon + Tamil names)
DISTRICTS_38 = [
    {"name": "Ariyalur", "ta": "அரியலூர்", "lat": 11.1401, "lon": 79.0786, "zone_id": "gangaikonda_cholapuram"},
    {"name": "Chengalpattu", "ta": "செங்கல்பட்டு", "lat": 12.6819, "lon": 79.9888, "zone_id": "mamallapuram"},
    {"name": "Chennai", "ta": "சென்னை", "lat": 13.0827, "lon": 80.2707, "zone_id": "chennai_mylapore"},
    {"name": "Coimbatore", "ta": "கோயம்புத்தூர்", "lat": 11.0168, "lon": 76.9558, "zone_id": ""},
    {"name": "Cuddalore", "ta": "கடலூர்", "lat": 11.7480, "lon": 79.7714, "zone_id": ""},
    {"name": "Dharmapuri", "ta": "தருமபுரி", "lat": 12.1211, "lon": 78.1582, "zone_id": ""},
    {"name": "Dindigul", "ta": "திண்டுக்கல்", "lat": 10.3673, "lon": 77.9803, "zone_id": ""},
    {"name": "Erode", "ta": "ஈரோடு", "lat": 11.3410, "lon": 77.7172, "zone_id": ""},
    {"name": "Kallakurichi", "ta": "கள்ளக்குறிச்சி", "lat": 11.7384, "lon": 78.9639, "zone_id": ""},
    {"name": "Kanchipuram", "ta": "காஞ்சிபுரம்", "lat": 12.8342, "lon": 79.7036, "zone_id": "kanchipuram"},
    {"name": "Kanniyakumari", "ta": "கன்னியாகுமரி", "lat": 8.0883, "lon": 77.5385, "zone_id": ""},
    {"name": "Karur", "ta": "கரூர்", "lat": 10.9601, "lon": 78.0766, "zone_id": ""},
    {"name": "Krishnagiri", "ta": "கிருஷ்ணகிரி", "lat": 12.5186, "lon": 78.2137, "zone_id": ""},
    {"name": "Madurai", "ta": "மதுரை", "lat": 9.9252, "lon": 78.1198, "zone_id": "madurai"},
    {"name": "Mayiladuthurai", "ta": "மயிலாடுதுறை", "lat": 11.1025, "lon": 79.6550, "zone_id": ""},
    {"name": "Nagapattinam", "ta": "நாகப்பட்டினம்", "lat": 10.7672, "lon": 79.8449, "zone_id": ""},
    {"name": "Namakkal", "ta": "நாமக்கல்", "lat": 11.2189, "lon": 78.1674, "zone_id": ""},
    {"name": "Nilgiris", "ta": "நீலகிரி", "lat": 11.4102, "lon": 76.6950, "zone_id": ""},
    {"name": "Perambalur", "ta": "பெரம்பலூர்", "lat": 11.2342, "lon": 78.8820, "zone_id": ""},
    {"name": "Pudukkottai", "ta": "புதுக்கோட்டை", "lat": 10.3797, "lon": 78.8208, "zone_id": ""},
    {"name": "Ramanathapuram", "ta": "இராமநாதபுரம்", "lat": 9.3639, "lon": 78.8395, "zone_id": ""},
    {"name": "Ranipet", "ta": "ராணிப்பேட்டை", "lat": 12.9275, "lon": 79.3330, "zone_id": ""},
    {"name": "Salem", "ta": "சேலம்", "lat": 11.6643, "lon": 78.1460, "zone_id": ""},
    {"name": "Sivaganga", "ta": "சிவகங்கை", "lat": 9.8473, "lon": 78.4836, "zone_id": ""},
    {"name": "Tenkasi", "ta": "தென்காசி", "lat": 8.9594, "lon": 77.3161, "zone_id": ""},
    {"name": "Thanjavur", "ta": "தஞ்சாவூர்", "lat": 10.7870, "lon": 79.1378, "zone_id": "thanjavur"},
    {"name": "Theni", "ta": "தேனி", "lat": 10.0104, "lon": 77.4777, "zone_id": ""},
    {"name": "Thoothukudi", "ta": "தூத்துக்குடி", "lat": 8.7642, "lon": 78.1348, "zone_id": ""},
    {"name": "Tiruchirappalli", "ta": "திருச்சிராப்பள்ளி", "lat": 10.7905, "lon": 78.7047, "zone_id": ""},
    {"name": "Tirunelveli", "ta": "திருநெல்வேலி", "lat": 8.7139, "lon": 77.7567, "zone_id": ""},
    {"name": "Tirupathur", "ta": "திருப்பத்தூர்", "lat": 12.4960, "lon": 78.5730, "zone_id": ""},
    {"name": "Tiruppur", "ta": "திருப்பூர்", "lat": 11.1085, "lon": 77.3411, "zone_id": ""},
    {"name": "Tiruvallur", "ta": "திருவள்ளூர்", "lat": 13.1431, "lon": 79.9089, "zone_id": ""},
    {"name": "Tiruvannamalai", "ta": "திருவண்ணாமலை", "lat": 12.2253, "lon": 79.0747, "zone_id": ""},
    {"name": "Tiruvarur", "ta": "திருவாரூர்", "lat": 10.7725, "lon": 79.6365, "zone_id": ""},
    {"name": "Vellore", "ta": "வேலூர்", "lat": 12.9165, "lon": 79.1325, "zone_id": ""},
    {"name": "Viluppuram", "ta": "விழுப்புரம்", "lat": 11.9401, "lon": 79.4861, "zone_id": ""},
    {"name": "Virudhunagar", "ta": "விருதுநகர்", "lat": 9.5680, "lon": 77.9624, "zone_id": ""},
]

# Major real National Highway corridors (route polylines in lat, lon)
HIGHWAYS = [
    {"name": "NH-44 (Hosur → Madurai → Kanyakumari)", "pts": [(12.74, 77.82), (12.52, 78.21), (12.12, 78.16), (11.66, 78.15), (11.22, 78.17), (10.96, 78.08), (10.37, 77.98), (9.93, 78.12), (9.57, 77.96), (8.71, 77.76), (8.09, 77.54)]},
    {"name": "NH-32 (Chennai → Trichy → Thanjavur → Nagapattinam)", "pts": [(13.08, 80.27), (12.68, 79.99), (12.25, 79.65), (11.94, 79.49), (11.75, 79.77), (11.40, 79.70), (11.10, 79.66), (10.79, 79.14), (10.77, 79.64), (10.77, 79.84)]},
    {"name": "NH-48 (Chennai → Kanchipuram → Vellore → Krishnagiri)", "pts": [(13.08, 80.27), (12.97, 79.95), (12.83, 79.70), (12.93, 79.33), (12.92, 79.13), (12.68, 78.60), (12.52, 78.21)]},
    {"name": "NH-38 (Vellore → Tiruvannamalai → Trichy → Madurai → Thoothukudi)", "pts": [(12.92, 79.13), (12.23, 79.07), (11.94, 79.49), (11.23, 78.88), (10.79, 78.70), (9.93, 78.12), (9.57, 77.96), (8.76, 78.13)]},
    {"name": "NH-83 (Coimbatore → Dindigul → Trichy → Thanjavur → Nagapattinam)", "pts": [(11.02, 76.96), (10.66, 77.01), (10.37, 77.98), (10.79, 78.70), (10.79, 79.14), (10.77, 79.84)]},
    {"name": "NH-36 (Viluppuram → Kumbakonam → Thanjavur → Pudukkottai → Ramanathapuram)", "pts": [(11.94, 79.49), (11.21, 79.45), (10.96, 79.38), (10.79, 79.14), (10.38, 78.82), (9.85, 78.48), (9.36, 78.84), (9.29, 79.31)]},
    {"name": "ECR (Chennai → Mamallapuram → Cuddalore → Karaikal)", "pts": [(13.08, 80.27), (12.80, 80.25), (12.62, 80.20), (12.15, 79.96), (11.93, 79.84), (11.75, 79.77), (11.25, 79.85), (10.77, 79.84)]},
]

# Major real rivers of Tamil Nadu
RIVERS = [
    {"name": "Kaveri (Cauvery)", "ta": "காவிரி", "pts": [(12.00, 77.72), (11.78, 77.78), (11.34, 77.72), (10.96, 78.08), (10.82, 78.70), (10.88, 79.14), (10.97, 79.38), (11.14, 79.85)]},
    {"name": "Vaigai", "ta": "வைகை", "pts": [(10.01, 77.48), (10.04, 77.82), (9.93, 78.12), (9.74, 78.42), (9.37, 78.84), (9.33, 79.00)]},
    {"name": "Palar", "ta": "பாலாறு", "pts": [(12.92, 78.75), (12.92, 79.13), (12.83, 79.70), (12.56, 80.14)]},
    {"name": "Thamirabarani", "ta": "தாமிரபரணி", "pts": [(8.72, 77.32), (8.72, 77.75), (8.62, 78.12)]},
]

# Major historic temples & playable zone pins
TEMPLES = [
    {"name": "Brihadeeswarar Temple", "ta": "பெருவுடையார் கோவில்", "lat": 10.7828, "lon": 79.1318, "zone_id": "thanjavur", "era": "Chola (1010 CE)"},
    {"name": "Gangaikonda Cholapuram", "ta": "கங்கைகொண்ட சோழபுரம்", "lat": 11.2063, "lon": 79.4494, "zone_id": "gangaikonda_cholapuram", "era": "Chola (1025 CE)"},
    {"name": "Meenakshi Amman Temple", "ta": "மீனாட்சி அம்மன் கோவில்", "lat": 9.9195, "lon": 78.1193, "zone_id": "madurai", "era": "Pandya"},
    {"name": "Ekambareswarar Temple", "ta": "ஏகாம்பரநாதர் கோவில்", "lat": 12.8473, "lon": 79.6996, "zone_id": "kanchipuram", "era": "Pallava / Chola"},
    {"name": "Kapaleeshwarar Temple", "ta": "கபாலீஸ்வரர் கோவில்", "lat": 13.0338, "lon": 80.2698, "zone_id": "chennai_mylapore", "era": "Pallava / Chola"},
    {"name": "Shore Temple", "ta": "கடற்கரைக் கோவில்", "lat": 12.6168, "lon": 80.1993, "zone_id": "mamallapuram", "era": "Pallava (700 CE)"},
    {"name": "Srirangam Ranganathaswamy", "ta": "ஸ்ரீரங்கம் அரங்கநாதர்", "lat": 10.8625, "lon": 78.6901, "zone_id": "", "era": "Ancient / Chola"},
    {"name": "Ramanathaswamy Rameswaram", "ta": "ராமேஸ்வரம் ராமநாதசுவாமி", "lat": 9.2881, "lon": 79.3174, "zone_id": "", "era": "Pandya"},
    {"name": "Chidambaram Natarajar", "ta": "சிதம்பரம் நடராஜர்", "lat": 11.3992, "lon": 79.6935, "zone_id": "", "era": "Chola"},
    {"name": "Arunachaleswarar", "ta": "திருவண்ணாமலை அருணாசலேசுவரர்", "lat": 12.2319, "lon": 79.0677, "zone_id": "", "era": "Chola"},
    {"name": "Airavatesvara Darasuram", "ta": "தாராசுரம் ஐராவதேஸ்வரர்", "lat": 10.9483, "lon": 79.3566, "zone_id": "", "era": "Chola (1166 CE)"},
]


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out_path = os.path.join(root, "godot", "assets", "map_data", "tn_atlas.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    atlas = {
        "title": "Tamil Nadu Royal Atlas — Chola Empire & Modern Roads",
        "title_ta": "தமிழ்நாடு வரைபடம் — சோழப் பேரரசு",
        "attribution": "Base zone geometry © OpenStreetMap contributors (ODbL); strategic atlas coordinates public geographic reference.",
        "bounds": {"lat_min": 7.95, "lat_max": 13.65, "lon_min": 76.15, "lon_max": 80.45},
        "outline": TN_OUTLINE,
        "districts": DISTRICTS_38,
        "highways": HIGHWAYS,
        "rivers": RIVERS,
        "temples": TEMPLES,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(atlas, f, ensure_ascii=False, indent=2)
    print(f"[ATLAS] Wrote {out_path}: {len(DISTRICTS_38)} districts, {len(HIGHWAYS)} highways, {len(RIVERS)} rivers, {len(TEMPLES)} temples.")


if __name__ == "__main__":
    main()
