#!/usr/bin/env python3
"""Build oasis-pack v28 = released v27 + NMinimap head markers (11 player heads + player_neutral).

Only assets/nminimap/font/default.json is replaced and the new baked marker PNGs are added, all taken
from NMinimap V1.0.10's built-pack.zip after a boot with the 12 marker PNGs installed. Every other v27
entry is copied byte-for-byte with its original compression and timestamp.
"""
import hashlib
import json
import os
import sys
import zipfile

V27 = "/workspace/pack-v27/Oasis-Music.zip"
BUILT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/oqi48p2/heads-out/built-pack.zip"
OUT = "/workspace/pack-v28/Oasis-Music.zip"
FONT = "assets/nminimap/font/default.json"
TEX = "assets/nminimap/textures/font/"

with zipfile.ZipFile(BUILT) as b:
    built_names = set(b.namelist())
    new_pngs = sorted(n for n in built_names if n.startswith(TEX) and (os.path.basename(n).startswith("head_") or os.path.basename(n).startswith("player_neutral_")))
    assert len(new_pngs) == 48, len(new_pngs)
    default_json = b.read(FONT)
    png_data = {n: b.read(n) for n in new_pngs}
    png_info = {n: b.getinfo(n) for n in new_pngs}

with zipfile.ZipFile(V27) as src, zipfile.ZipFile(OUT, "w") as out:
    names = set(src.namelist())
    assert not (names & set(new_pngs)), "v27 already has head textures"
    for info in src.infolist():
        data = default_json if info.filename == FONT else src.read(info.filename)
        zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
        zi.compress_type = info.compress_type
        zi.external_attr = info.external_attr
        out.writestr(zi, data)
    for n in new_pngs:
        zi = zipfile.ZipInfo(n, date_time=(2026, 12, 24, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        out.writestr(zi, png_data[n])

print("wrote", OUT, os.path.getsize(OUT), hashlib.sha1(open(OUT, "rb").read()).hexdigest())
