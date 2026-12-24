import zipfile, json, pathlib, hashlib

src_zip = pathlib.Path("/workspace/pack-v25/Oasis-Music.zip")
dst_zip = pathlib.Path("/workspace/pack-v26/Oasis-Music.zip")
stitch_dir = pathlib.Path("/workspace/nminimap-ref/src/main/resources/defaults/stitches")

with zipfile.ZipFile(src_zip, "r") as zin:
    config_glsl = zin.read("assets/nminimap/shaders/include/config.glsl").decode("utf-8")
    mcmeta = json.loads(zin.read("pack.mcmeta").decode("utf-8"))
    mcmeta["pack"]["description"] = mcmeta["pack"]["description"].replace("v25", "v26")

    with zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        for info in zin.infolist():
            if info.filename == "pack.mcmeta":
                zout.writestr("pack.mcmeta", json.dumps(mcmeta, indent=2) + chr(10))
            else:
                zout.writestr(info, zin.read(info.filename))
        zout.writestr("assets/nminimap/stitches/minimap.json", (stitch_dir / "minimap.json").read_bytes())
        for name in ("minimap.vert.glsl", "minimap.frag.glsl"):
            body = (stitch_dir / name).read_text(encoding="utf-8")
            zout.writestr(f"assets/nminimap/stitches/{name}", (config_glsl + chr(10) + body).encode("utf-8"))

with zipfile.ZipFile(dst_zip, "r") as z:
    names = z.namelist()
    bad = []
    for n in names:
        if n.endswith(".json") or n.endswith(".mcmeta"):
            try:
                json.loads(z.read(n).decode("utf-8"))
            except Exception as e:
                bad.append((n, str(e)))
    sha1 = hashlib.sha1(dst_zip.read_bytes()).hexdigest()
    print(f"Staged {dst_zip}: {dst_zip.stat().st_size} bytes, {len(names)} files, invalid JSONs: {len(bad)}")
    print(f"SHA-1: {sha1}")
    for n in names:
        if "stitches" in n:
            print("  added:", n)