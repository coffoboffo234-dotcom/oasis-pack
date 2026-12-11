#!/usr/bin/env python3
"""Pack v22 = published v21 + assets/oasis/equipment/invisible.json (Oasis 1.12.0 invisible-armour mode, the wearer's
own third-person view). Local build only; never uploads or publishes.

  python3 tools/build_v22.py <v21 Oasis-Music.zip> <out Oasis-Music.zip>
"""
import hashlib, json, sys, zipfile

V21_SHA1 = "244d16e7dca60d3999e6d9dfe811e5a312e42a05"
STAMP = (2026, 12, 11, 3, 0, 0)
DESC = "Oasis music, talisman textures, Faerie's Blessing, the Frozen Heart, the Police Baton and invisible armour v22"
EQUIP_PATH = "assets/oasis/equipment/invisible.json"
EQUIP = {"layers": {}}   # no layers: armour using this equipment model draws nothing

src, out = sys.argv[1], sys.argv[2]
assert hashlib.sha1(open(src, "rb").read()).hexdigest() == V21_SHA1, "not the published v21"
with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
    names = set(zin.namelist())
    assert EQUIP_PATH not in names
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename == "pack.mcmeta":
            m = json.loads(data)
            assert m["pack"]["pack_format"] == 46
            m["pack"]["description"] = DESC
            data = (json.dumps(m, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        zi = zipfile.ZipInfo(info.filename, info.date_time)
        zi.external_attr = info.external_attr
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
    zi = zipfile.ZipInfo(EQUIP_PATH, STAMP)
    zi.external_attr = 0o644 << 16
    zi.compress_type = zipfile.ZIP_DEFLATED
    zout.writestr(zi, (json.dumps(EQUIP, indent=2) + "\n").encode("utf-8"))
h = hashlib.sha1(open(out, "rb").read()).hexdigest()
open(out + ".sha1", "w").write(h + "\n")
print(out, h)
