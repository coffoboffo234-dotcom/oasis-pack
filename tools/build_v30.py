"""Oasis Music v30 (Oasis 1.14.23): small triangular player markers on the minimap.

Redraws NMinimap's player (own marker) and player_small (other players) marker glyphs as small
white triangles with a black outline, pointing up (the facing direction). Only the inner pixels
change; the shader metadata columns and the shader size stay as in v29, and no glyph is added,
so assets/nminimap/font/default.json and markers-font-cache.json are unchanged.

Usage: python3 tools/build_v30.py
"""
import hashlib, io, json, os, zipfile
from PIL import Image

V29_ZIP = "/workspace/oasis-jars/1.14.6/Oasis-Music-v29.zip"
OUT_DIR = "/workspace/oasis-jars/pack-v30"
os.makedirs(OUT_DIR, exist_ok=True)
V30_ZIP = os.path.join(OUT_DIR, "Oasis-Music-v30.zip")
BUNDLE_ZIP = os.path.join(OUT_DIR, "nminimap-server-bundle-v30.zip")
V29_BUNDLE = "/workspace/oasis-jars/1.14.6/nminimap-server-bundle.zip"

SUFFIXES = ["_r", "_l", "_r_round", "_l_round"]
K = (0, 0, 0, 255); W = (255, 255, 255, 255); G = (224, 224, 224, 255); D = (188, 188, 188, 255)
COL = {".": (0, 0, 0, 0), "K": K, "W": W, "G": G, "D": D}
TRIANGLES = {
    "player": [
        "...K...",
        "..KWK..",
        ".KWGWK.",
        "KGGDGGK",
        "KKKKKKK",
    ],
    "player_small": [
        "....K....",
        "...KWK...",
        "..KWGWK..",
        ".KGGDGGK.",
        ".KKKKKKK.",
    ],
}

def img_to_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()

def redraw(src, rows):
    out = src.copy()
    w, h = src.size
    for y in range(h):
        for x in range(1, w - 1):
            out.putpixel((x, y), (0, 0, 0, 0))
    top = (h - len(rows)) // 2
    for j, row in enumerate(rows):
        assert len(row) == w - 2
        for i, ch in enumerate(row):
            out.putpixel((i + 1, top + j), COL[ch])
    # metadata columns untouched
    for y in range(h):
        assert out.getpixel((0, y)) == src.getpixel((0, y))
        assert out.getpixel((w - 1, y)) == src.getpixel((w - 1, y))
    return out

assert hashlib.sha1(open(V29_ZIP, "rb").read()).hexdigest() == "6d9426b40f3129b0e6fd9945d142efd762b4b306"
replacements = {}
raw = {}
with zipfile.ZipFile(V29_ZIP) as zin:
    for base, rows in TRIANGLES.items():
        for s in SUFFIXES:
            entry = f"assets/nminimap/textures/font/{base}{s}.png"
            src = Image.open(io.BytesIO(zin.read(entry))).convert("RGBA")
            replacements[entry] = img_to_bytes(redraw(src, rows))
        src = Image.open(io.BytesIO(zin.read(f"assets/nminimap/textures/font/{base}_r.png"))).convert("RGBA")
        raw[f"{base}.png"] = img_to_bytes(redraw(src, rows).crop((1, 0, src.width - 1, src.height)))
    with zipfile.ZipFile(V30_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = replacements.get(info.filename, zin.read(info.filename))
            zout.writestr(info, data)

# server bundle: v29 bundle plus the two redrawn source markers (for plugins/NMinimap/markers/)
with zipfile.ZipFile(V29_BUNDLE) as zb, zipfile.ZipFile(BUNDLE_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zo:
    for info in zb.infolist():
        zo.writestr(info, zb.read(info.filename))
    for fname, data in sorted(raw.items()):
        zi = zipfile.ZipInfo(f"plugins/NMinimap/markers/{fname}", date_time=(2026, 12, 29, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zo.writestr(zi, data)

# verify: only the 8 marker files differ, font json identical
with zipfile.ZipFile(V29_ZIP) as a, zipfile.ZipFile(V30_ZIP) as b:
    assert a.namelist() == b.namelist()
    diff = [n for n in a.namelist() if a.read(n) != b.read(n)]
    print("changed entries:", diff)
    assert sorted(diff) == sorted(replacements)

for path in (V30_ZIP, BUNDLE_ZIP):
    print(f"{path}: {os.path.getsize(path)} bytes, SHA-1 {hashlib.sha1(open(path, 'rb').read()).hexdigest()}")
