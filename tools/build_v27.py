#!/usr/bin/env python3
import hashlib
import json
import math
import os
import struct
import zipfile
import zlib

SRC_ZIP = "/workspace/pack-v26/Oasis-Music.zip"
OUT_DIR = "/workspace/pack-v27"
OUT_ZIP = os.path.join(OUT_DIR, "Oasis-Music.zip")

os.makedirs(OUT_DIR, exist_ok=True)

def make_png(width, height, rgba_fn):
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0
        for x in range(width):
            r, g, b, a = rgba_fn(x, y)
            raw.extend((max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))), max(0, min(255, int(a)))))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")

def crystal_texture(palette):
    """32x32 faceted crystal texture: top half = crystal facets, bottom half = dark/metallic trim & glowing ring."""
    deep, mid, bright, core, rim = palette
    def px(x, y):
        if y < 16:
            # Faceted diamond crystal surface (0..15)
            dx = abs(x - 15.5) / 16.0
            dy = abs(y - 7.5) / 8.0
            d = dx * 0.75 + dy * 0.85
            # Diagonal facet specular streak
            streak = abs((x - y * 1.4) - 6.0)
            if d < 0.28 or streak < 1.3 and d < 0.65:
                c = core
            elif d < 0.52:
                c = bright
            elif d < 0.82:
                c = mid
            else:
                c = deep
            # Subtle pixel dithering for crisp MC pixel-art feel
            jitter = ((x * 7 + y * 13) % 5 - 2) * 4
            return (c[0] + jitter, c[1] + jitter, c[2] + jitter, 255)
        else:
            # Bottom half (16..31): metallic/rune collar & orbit ring band
            ly = y - 16
            if ly in (0, 1, 14, 15) or x in (0, 1, 30, 31):
                c = deep
            elif 5 <= ly <= 10 and (x % 4 in (1, 2)):
                c = bright
            else:
                c = rim
            jitter = ((x * 11 + y * 3) % 3 - 1) * 5
            return (c[0] + jitter, c[1] + jitter, c[2] + jitter, 255)
    return make_png(32, 32, px)

# Locked: dormant muted slate / steel-indigo crystal
LOCKED_PNG = crystal_texture((
    (36, 46, 66),     # deep
    (68, 84, 112),    # mid
    (112, 134, 168),  # bright
    (168, 188, 214),  # core
    (48, 56, 72),     # rim
))

# Unlocked: luminous emerald / jade crystal harmonizing with &2 [WAYPOINT]
UNLOCKED_PNG = crystal_texture((
    (10, 82, 46),     # deep
    (22, 158, 82),    # mid
    (74, 232, 134),   # bright
    (208, 255, 224),  # core
    (24, 118, 66),    # rim
))

def make_waypoint_model(texture_ref):
    facet_uv = [0, 0, 16, 8]
    ring_uv = [0, 8, 16, 16]
    def all_faces(uv):
        return {f: {"uv": uv, "texture": "#0"} for f in ("north", "south", "east", "west", "up", "down")}
    return {
        "textures": {
            "0": texture_ref,
            "particle": texture_ref
        },
        "elements": [
            # Central diamond crystal body (rotated 45 deg around Y)
            {
                "name": "core_main",
                "from": [5.2, 4.0, 5.2],
                "to": [10.8, 12.2, 10.8],
                "shade": False,
                "rotation": {"angle": 45, "axis": "y", "origin": [8, 8, 8]},
                "faces": all_faces(facet_uv)
            },
            # Secondary crossed crystal facet (0 deg) for octagonal silhouette
            {
                "name": "core_cross",
                "from": [5.6, 4.6, 5.6],
                "to": [10.4, 11.6, 10.4],
                "shade": False,
                "faces": all_faces(facet_uv)
            },
            # Upper spire (mid taper)
            {
                "name": "spire_top_mid",
                "from": [6.3, 12.2, 6.3],
                "to": [9.7, 14.6, 9.7],
                "shade": False,
                "rotation": {"angle": 45, "axis": "y", "origin": [8, 13.4, 8]},
                "faces": all_faces(facet_uv)
            },
            # Upper spire tip
            {
                "name": "spire_top_tip",
                "from": [7.2, 14.6, 7.2],
                "to": [8.8, 16.0, 8.8],
                "shade": False,
                "rotation": {"angle": 45, "axis": "y", "origin": [8, 15.3, 8]},
                "faces": all_faces(facet_uv)
            },
            # Lower spire (mid taper)
            {
                "name": "spire_bot_mid",
                "from": [6.3, 1.6, 6.3],
                "to": [9.7, 4.0, 9.7],
                "shade": False,
                "rotation": {"angle": 45, "axis": "y", "origin": [8, 2.8, 8]},
                "faces": all_faces(facet_uv)
            },
            # Lower spire point
            {
                "name": "spire_bot_tip",
                "from": [7.2, 0.0, 7.2],
                "to": [8.8, 1.6, 8.8],
                "shade": False,
                "rotation": {"angle": 45, "axis": "y", "origin": [8, 0.8, 8]},
                "faces": all_faces(facet_uv)
            },
            # 4 floating crystal wing-fins around the waist (Genshin monument feel)
            {
                "name": "fin_north",
                "from": [7.1, 6.2, 2.0],
                "to": [8.9, 10.0, 3.6],
                "shade": False,
                "rotation": {"angle": 22.5, "axis": "x", "origin": [8, 8.1, 2.8]},
                "faces": all_faces(ring_uv)
            },
            {
                "name": "fin_south",
                "from": [7.1, 6.2, 12.4],
                "to": [8.9, 10.0, 14.0],
                "shade": False,
                "rotation": {"angle": -22.5, "axis": "x", "origin": [8, 8.1, 13.2]},
                "faces": all_faces(ring_uv)
            },
            {
                "name": "fin_west",
                "from": [2.0, 6.2, 7.1],
                "to": [3.6, 10.0, 8.9],
                "shade": False,
                "rotation": {"angle": -22.5, "axis": "z", "origin": [2.8, 8.1, 8]},
                "faces": all_faces(ring_uv)
            },
            {
                "name": "fin_east",
                "from": [12.4, 6.2, 7.1],
                "to": [14.0, 10.0, 8.9],
                "shade": False,
                "rotation": {"angle": 22.5, "axis": "z", "origin": [13.2, 8.1, 8]},
                "faces": all_faces(ring_uv)
            },
        ],
        "display": {
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1.0, 1.0, 1.0]},
            "gui": {"rotation": [20, 45, 0], "translation": [0, 0, 0], "scale": [0.85, 0.85, 0.85]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]}
        }
    }

NEW_CONFIG_GLSL = """// Oasis pack v27: resolution-independent configurable minimap size.
// MAP_HEIGHT_FRACTION sets minimap size as a fraction of monitor height (0.28 = 28% on 1080p, 1440p, 4K, ultrawide).
// Adjust MAP_HEIGHT_FRACTION (e.g. 0.22 smaller, 0.34 larger) in this file and in assets/nminimap/stitches/minimap.vert.glsl.

#define MAP_ABSOLUTE_SIZES
#define MAP_HEIGHT_FRACTION 0.28
#define MAP_OFFSET_FRACTION 0.045
#define MAP_OFFSET vec2(ScreenSize.y * MAP_OFFSET_FRACTION)
#define MAP_SIZE vec2(ScreenSize.y * MAP_HEIGHT_FRACTION)

#define MAP_CONTENT_SIZE 127
#define MAP_CROP_RADIUS (MAP_CONTENT_SIZE/2.0)
"""

STITCH_HEADER_GLSL = """// Oasis pack v27: resolution-independent configurable minimap size (Stitch / Iris shader path).
// Keep MAP_HEIGHT_FRACTION and MAP_OFFSET_FRACTION in sync with assets/nminimap/shaders/include/config.glsl.

#define MAP_ABSOLUTE_SIZES
#define MAP_HEIGHT_FRACTION 0.28
#define MAP_OFFSET_FRACTION 0.045
#define MAP_OFFSET vec2(stitch_screen_size.y * MAP_OFFSET_FRACTION)
#define MAP_SIZE vec2(stitch_screen_size.y * MAP_HEIGHT_FRACTION)

#define MAP_CONTENT_SIZE 127
#define MAP_CROP_RADIUS (MAP_CONTENT_SIZE/2.0)
"""

NEW_FILES = {
    "assets/oasis/items/waypoint_locked.json": json.dumps({
        "model": {"type": "minecraft:model", "model": "oasis:item/waypoint_locked"}
    }, indent=2).encode("utf-8"),
    "assets/oasis/items/waypoint_unlocked.json": json.dumps({
        "model": {"type": "minecraft:model", "model": "oasis:item/waypoint_unlocked"}
    }, indent=2).encode("utf-8"),
    "assets/oasis/models/item/waypoint_locked.json": json.dumps(
        make_waypoint_model("oasis:item/waypoint_locked"), indent=2
    ).encode("utf-8"),
    "assets/oasis/models/item/waypoint_unlocked.json": json.dumps(
        make_waypoint_model("oasis:item/waypoint_unlocked"), indent=2
    ).encode("utf-8"),
    "assets/oasis/textures/item/waypoint_locked.png": LOCKED_PNG,
    "assets/oasis/textures/item/waypoint_unlocked.png": UNLOCKED_PNG,
}

with zipfile.ZipFile(SRC_ZIP, "r") as zin, zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == "assets/nminimap/shaders/include/config.glsl":
            data = NEW_CONFIG_GLSL.encode("utf-8")
        elif info.filename == "assets/nminimap/stitches/minimap.vert.glsl":
            text = data.decode("utf-8")
            marker = "// The minimap under shader packs (Stitch mod):"
            idx = text.find(marker)
            assert idx != -1, "Missing stitch marker in minimap.vert.glsl"
            data = (STITCH_HEADER_GLSL + "\n" + text[idx:]).encode("utf-8")
        zout.writestr(info, data)
    for name, data in NEW_FILES.items():
        zout.writestr(name, data)

# Validate all JSONs + Stitch files + SHA-1
invalid = []
count = 0
stitch_found = []
with zipfile.ZipFile(OUT_ZIP, "r") as z:
    for name in z.namelist():
        count += 1
        if "stitches/" in name:
            stitch_found.append(name)
        if name.endswith(".json") or name.endswith(".mcmeta"):
            try:
                json.loads(z.read(name).decode("utf-8"))
            except Exception as e:
                invalid.append((name, str(e)))

sha1 = hashlib.sha1(open(OUT_ZIP, "rb").read()).hexdigest()
size = os.path.getsize(OUT_ZIP)
print(f"Built {OUT_ZIP}: {size} bytes, {count} files, SHA-1 {sha1}")
print(f"Invalid JSONs: {len(invalid)} {invalid}")
print(f"Stitch files preserved: {sorted(stitch_found)}")
print(f"Added waypoint files: {sorted(NEW_FILES.keys())}")
