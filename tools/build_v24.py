#!/usr/bin/env python3
"""Pack v24 = published v23 + the new 32x32 Veil Lily icon (replaces textures/item/talisman/veil_lily.png, same path and model).
Local build only; never uploads or publishes.

  python3 tools/build_v24.py <v23 Oasis-Music.zip> <out Oasis-Music.zip>

The texture comes from assets_v24/veil_lily/veil_lily.png (next to this tools/ folder).
"""
import hashlib, json, os, sys, zipfile

V23_SHA1 = "719ab5bd94dd578cac2ada0e5c718a795019eeec"
STAMP = (2026, 12, 14, 0, 0, 0)
DESC = "Oasis music, talisman textures, Faerie's Blessing, the Frozen Heart, the Police Baton, invisible armour and the quill and ink bottle v24"
LILY = "assets/oasis/textures/item/talisman/veil_lily.png"
LILY_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets_v24", "veil_lily", "veil_lily.png")

src, out = sys.argv[1], sys.argv[2]
assert hashlib.sha1(open(src, "rb").read()).hexdigest() == V23_SHA1, "not the published v23"
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
    assert LILY in zin.namelist()
    for info in zin.infolist():
        data = zin.read(info.filename)
        date = info.date_time
        if info.filename == "pack.mcmeta":
            m = json.loads(data)
            assert m["pack"]["pack_format"] == 46
            m["pack"]["description"] = DESC
            data = (json.dumps(m, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        elif info.filename == LILY:
            data = open(LILY_SRC, "rb").read()
            date = STAMP
        zi = zipfile.ZipInfo(info.filename, date)
        zi.external_attr = info.external_attr
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
h = hashlib.sha1(open(out, "rb").read()).hexdigest()
open(out + ".sha1", "w").write(h + "\n")
print(out, h)
