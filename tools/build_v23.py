#!/usr/bin/env python3
"""Pack v23 = published v22 + recoloured Maiden talisman/ink icons + the quill icon (oasis:talisman/quill) + the Ink Bottle icon (oasis:talisman/ink_bottle).
Local build only; never uploads or publishes.

  python3 tools/build_v23.py <v22 Oasis-Music.zip> <out Oasis-Music.zip>

Textures come from assets_v23/maiden_recolor/ (next to this tools/ folder).
"""
import hashlib, json, os, sys, zipfile

V22_SHA1 = "4208a5626f80dee0c1a3a4963721fca5e2e36884"
STAMP = (2026, 12, 14, 0, 0, 0)
DESC = "Oasis music, talisman textures, Faerie's Blessing, the Frozen Heart, the Police Baton, invisible armour and the quill and ink bottle v23"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets_v23", "maiden_recolor")
TEX = "assets/oasis/textures/item/talisman/"
REPLACE = {TEX + n + ".png": os.path.join(SRC, n + ".png") for n in ("inscribed_maiden", "flawed_maiden", "ink_maiden")}
INK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets_v23", "ink_bottle", "ink_bottle.png")
ADD = {
    TEX + "ink_bottle.png": open(INK, "rb").read(),
    "assets/oasis/models/item/talisman/ink_bottle.json": (json.dumps(
        {"parent": "minecraft:item/generated", "textures": {"layer0": "oasis:item/talisman/ink_bottle"}}, indent=2) + "\n").encode(),
    "assets/oasis/items/talisman/ink_bottle.json": (json.dumps(
        {"model": {"type": "minecraft:model", "model": "oasis:item/talisman/ink_bottle"}}, indent=2) + "\n").encode(),
    TEX + "quill.png": open(os.path.join(SRC, "quill.png"), "rb").read(),
    "assets/oasis/models/item/talisman/quill.json": (json.dumps(
        {"parent": "minecraft:item/generated", "textures": {"layer0": "oasis:item/talisman/quill"}}, indent=2) + "\n").encode(),
    "assets/oasis/items/talisman/quill.json": (json.dumps(
        {"model": {"type": "minecraft:model", "model": "oasis:item/talisman/quill"}}, indent=2) + "\n").encode(),
}

src, out = sys.argv[1], sys.argv[2]
assert hashlib.sha1(open(src, "rb").read()).hexdigest() == V22_SHA1, "not the published v22"
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
    names = set(zin.namelist())
    assert not (set(ADD) & names), "quill or ink bottle already in the pack"
    assert set(REPLACE) <= names
    for info in zin.infolist():
        data = zin.read(info.filename)
        date = info.date_time
        if info.filename == "pack.mcmeta":
            m = json.loads(data)
            assert m["pack"]["pack_format"] == 46
            m["pack"]["description"] = DESC
            data = (json.dumps(m, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        elif info.filename in REPLACE:
            data = open(REPLACE[info.filename], "rb").read()
            date = STAMP
        zi = zipfile.ZipInfo(info.filename, date)
        zi.external_attr = info.external_attr
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
    for name, data in ADD.items():
        zi = zipfile.ZipInfo(name, STAMP)
        zi.external_attr = 0o644 << 16
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
h = hashlib.sha1(open(out, "rb").read()).hexdigest()
open(out + ".sha1", "w").write(h + "\n")
print(out, h)
