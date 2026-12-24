#!/usr/bin/env python3
"""Pack v25 = published v24 + NMinimap V1.0.10 generated pack (built-pack.zip), for Oasis 1.14.0 on Paper 26.3."""
import hashlib, json, sys, zipfile

V24, NM, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
assert hashlib.sha1(open(V24, "rb").read()).hexdigest() == "8e64bbd5b22d04844e67d85b9f2640cbaf4c3472", "not published v24"
STAMP = (2026, 12, 23, 0, 0, 0)
DESC = "Oasis music, talisman textures, Faerie's Blessing, the Frozen Heart, the Police Baton, invisible armour, the quill and ink bottle, and the NMinimap minimap v25"

with zipfile.ZipFile(V24) as zv, zipfile.ZipFile(NM) as zn:
    vnames = set(zv.namelist()); nnames = [n for n in zn.namelist() if not n.endswith("/")]
    collisions = (set(nnames) & vnames) - {"pack.mcmeta"}
    assert not collisions, collisions
    nm_meta = json.loads(zn.read("pack.mcmeta"))
    meta = {
        "pack": {
            "pack_format": 46,
            "min_format": 46,
            "max_format": 9999,
            "supported_formats": {"min_inclusive": 46, "max_inclusive": 9999},
            "description": DESC,
        },
        "overlays": nm_meta["overlays"],
    }
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zo:
        for info in zv.infolist():
            data = zv.read(info.filename)
            date = info.date_time
            if info.filename == "pack.mcmeta":
                data = (json.dumps(meta, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
                date = STAMP
            zi = zipfile.ZipInfo(info.filename, date)
            zi.external_attr = info.external_attr
            zi.compress_type = zipfile.ZIP_DEFLATED
            zo.writestr(zi, data)
        for n in sorted(nnames):
            if n == "pack.mcmeta":
                continue
            zi = zipfile.ZipInfo(n, STAMP)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zo.writestr(zi, zn.read(n))
print(OUT, hashlib.sha1(open(OUT, "rb").read()).hexdigest())
