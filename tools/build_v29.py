import hashlib, io, json, os, zipfile
from PIL import Image

V28_ZIP = "/workspace/oasis-1.14.6-work/Oasis-Music-v28.zip"
OUT_DIR = "/workspace/oasis-jars/1.14.6"
os.makedirs(OUT_DIR, exist_ok=True)
V29_ZIP = os.path.join(OUT_DIR, "Oasis-Music-v29.zip")
BUNDLE_ZIP = os.path.join(OUT_DIR, "nminimap-server-bundle.zip")
PREVIEW_PNG = "/workspace/oasis-1.14.6-work/marker_preview.png"

SUFFIXES = ["_r", "_l", "_r_round", "_l_round"]
HEAD_NAMES = [
    "head_143_",
    "head__zmonster_",
    "head_coffoboffo",
    "head_ghost_130",
    "head_harvestbreeze",
    "head_heartsformomo",
    "head_lucidvalley1",
    "head_mollymooooooo",
    "head_niftygifty",
    "head_riverstarship",
    "head_spindrifttea",
]

# Shading palettes for 2x5 banner interior (y=5 is top in-game, y=1 is bottom base)
WHITE_SHADE = {
    5: [(255, 255, 255, 255), (237, 237, 237, 255)],
    4: [(247, 247, 247, 255), (224, 224, 224, 255)],
    3: [(237, 237, 237, 255), (210, 210, 210, 255)],
    2: [(223, 223, 223, 255), (194, 194, 194, 255)],
    1: [(204, 204, 204, 255), (176, 176, 176, 255)],
}
GREEN_SHADE = {
    5: [(128, 255, 128, 255), (82, 232, 88, 255)],
    4: [(90, 232, 94, 255),   (54, 204, 60, 255)],
    3: [(63, 212, 69, 255),   (36, 176, 43, 255)],
    2: [(43, 189, 50, 255),   (26, 148, 32, 255)],
    1: [(30, 158, 36, 255),   (20, 120, 25, 255)],
}

def img_to_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()

def shade_banner(base_im: Image.Image, palette: dict) -> Image.Image:
    out = base_im.copy().convert("RGBA")
    for y, (c_left, c_right) in palette.items():
        out.putpixel((3, y), c_left)
        out.putpixel((4, y), c_right)
    return out

with zipfile.ZipFile(V28_ZIP, "r") as zin:
    # Load skeleton header templates & white_banner templates
    skel_templates = {}
    banner_templates = {}
    for s in SUFFIXES:
        skel_templates[s] = Image.open(io.BytesIO(zin.read(f"assets/nminimap/textures/font/skeleton{s}.png"))).convert("RGBA")
        banner_templates[s] = Image.open(io.BytesIO(zin.read(f"assets/nminimap/textures/font/white_banner{s}.png"))).convert("RGBA")

    # Build replacements dict
    replacements = {}
    raw_markers = {}

    old_head_sample = Image.open(io.BytesIO(zin.read("assets/nminimap/textures/font/head_coffoboffo_l.png"))).convert("RGBA")
    old_banner_sample = banner_templates["_l"].copy()
    player_small_sample = Image.open(io.BytesIO(zin.read("assets/nminimap/textures/font/player_small_l.png"))).convert("RGBA")

    # 1. Rebuild all 11 player heads: 12x10 (1px black border, scale 10x10) -> 10x8 (borderless 8x8, scale 5x4 matching skeleton)
    for head in HEAD_NAMES:
        for s in SUFFIXES:
            entry = f"assets/nminimap/textures/font/{head}{s}.png"
            orig = Image.open(io.BytesIO(zin.read(entry))).convert("RGBA")
            assert orig.size == (12, 10), f"Unexpected head size {orig.size} for {entry}"
            face_8x8 = orig.crop((2, 1, 10, 9))
            tmpl = skel_templates[s]
            out = Image.new("RGBA", (10, 8), (0, 0, 0, 0))
            # Copy exact shader header columns (x=0 and x=9) from skeleton template
            for y in range(8):
                out.putpixel((0, y), tmpl.getpixel((0, y)))
                out.putpixel((9, y), tmpl.getpixel((9, y)))
            out.paste(face_8x8, (1, 0))
            replacements[entry] = img_to_bytes(out)
            if s == "_l":
                raw_markers[f"{head}.png"] = img_to_bytes(face_8x8)
                if head == "head_coffoboffo":
                    new_head_sample = out.copy()

    # 2. Shade white_banner (locked) and create waypoint_unlocked (green shaded)
    for s in SUFFIXES:
        wb = shade_banner(banner_templates[s], WHITE_SHADE)
        gb = shade_banner(banner_templates[s], GREEN_SHADE)
        replacements[f"assets/nminimap/textures/font/white_banner{s}.png"] = img_to_bytes(wb)
        replacements[f"assets/nminimap/textures/font/waypoint_unlocked{s}.png"] = img_to_bytes(gb)
        if s == "_l":
            raw_markers["white_banner.png"] = img_to_bytes(wb.crop((1, 0, 7, 8)))
            raw_markers["waypoint_unlocked.png"] = img_to_bytes(gb.crop((1, 0, 7, 8)))
            new_white_banner_sample = wb.copy()
            new_green_banner_sample = gb.copy()

    # Keep player_neutral raw marker in bundle too
    pn = Image.open(io.BytesIO(zin.read("assets/nminimap/textures/font/player_neutral_l.png"))).convert("RGBA")
    raw_markers["player_neutral.png"] = img_to_bytes(pn.crop((1, 0, pn.width - 1, pn.height)))

    # 3. Update assets/nminimap/font/default.json (+4 glyphs U+E05E..U+E061)
    font = json.loads(zin.read("assets/nminimap/font/default.json").decode("utf-8"))
    providers = font["providers"]
    max_cp = max(ord(p["chars"][0]) for p in providers)
    assert max_cp == 0xE05D, f"Expected max codepoint U+E05D, got U+{max_cp:04X}"
    next_cp = max_cp + 1
    for s in SUFFIXES:
        providers.append({
            "type": "bitmap",
            "file": f"nminimap:font/waypoint_unlocked{s}.png",
            "ascent": 8,
            "height": 9,
            "chars": [chr(next_cp)],
        })
        next_cp += 1
    replacements["assets/nminimap/font/default.json"] = json.dumps(font, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    # Build markers-font-cache.json matching NMinimap's FontImageIdCache
    char_ids = {}
    for p in providers:
        fl = p["file"]  # "nminimap:font/<imageName>.png"
        assert fl.startswith("nminimap:font/") and fl.endswith(".png")
        image_name = fl[len("nminimap:font/"):-len(".png")]
        char_ids[image_name] = ord(p["chars"][0])
    font_cache = {"charIds": char_ids, "nextCharId": next_cp}

    # 4. Write Oasis-Music-v29.zip
    written = set()
    with zipfile.ZipFile(V29_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = replacements[info.filename] if info.filename in replacements else zin.read(info.filename)
            zout.writestr(info, data)
            written.add(info.filename)
        for name, data in replacements.items():
            if name not in written:
                zi = zipfile.ZipInfo(name, date_time=(2026, 12, 26, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(zi, data)

# 5. Write nminimap-server-bundle.zip
with zipfile.ZipFile(BUNDLE_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zb:
    for fname, data in sorted(raw_markers.items()):
        zi = zipfile.ZipInfo(f"plugins/NMinimap/markers/{fname}", date_time=(2026, 12, 26, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zb.writestr(zi, data)
    zi = zipfile.ZipInfo("plugins/NMinimap/markers-font-cache.json", date_time=(2026, 12, 26, 0, 0, 0))
    zi.compress_type = zipfile.ZIP_DEFLATED
    zb.writestr(zi, json.dumps(font_cache, ensure_ascii=False, indent=2).encode("utf-8"))

# 6. Build visual preview (16x nearest-neighbor, stripping shader columns for clean look, flipping banners right-side-up)
def crop_inner(im):
    return im.crop((1, 0, im.width - 1, im.height))

tiles = [
    crop_inner(skel_templates["_l"]),
    crop_inner(old_head_sample),
    crop_inner(new_head_sample),
    crop_inner(old_banner_sample).transpose(Image.FLIP_TOP_BOTTOM),
    crop_inner(new_white_banner_sample).transpose(Image.FLIP_TOP_BOTTOM),
    crop_inner(new_green_banner_sample).transpose(Image.FLIP_TOP_BOTTOM),
    crop_inner(player_small_sample),
]
SCALE = 14
CELL = 16 * SCALE
preview = Image.new("RGBA", (CELL * len(tiles), CELL), (90, 125, 85, 255))
for i, t in enumerate(tiles):
    up = t.resize((t.width * SCALE, t.height * SCALE), Image.NEAREST)
    ox = i * CELL + (CELL - up.width) // 2
    oy = (CELL - up.height) // 2
    preview.alpha_composite(up, (ox, oy))
preview.save(PREVIEW_PNG)

for path in (V29_ZIP, BUNDLE_ZIP):
    sha1 = hashlib.sha1(open(path, "rb").read()).hexdigest()
    print(f"{path}: {os.path.getsize(path)} bytes, SHA-1 {sha1}")
print(f"Total font providers: {len(providers)}, nextCharId: 0x{next_cp:04X}")
