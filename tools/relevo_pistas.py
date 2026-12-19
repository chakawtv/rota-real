#!/usr/bin/env python3
"""Poe relevo (altura do terreno, AWS Terrain Tiles / terrarium) em cada pistas/*.json.
Rodar depois de tools/pistas_f1.py. Precisa de internet (s3.amazonaws.com) e Pillow."""
import io, json, math, glob, sys, time, urllib.request
from PIL import Image
Z, STEP, MARGEM = 13, 30, 300
UA = {"User-Agent": "rota-real-relevo/1.0"}
tiles = {}
def tile(tx, ty):
    if (tx, ty) not in tiles:
        for t in range(4):
            try:
                req = urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{tx}/{ty}.png", headers=UA)
                tiles[(tx, ty)] = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGB").load(); break
            except Exception as e:
                print("retry", tx, ty, e, file=sys.stderr); time.sleep(3 * (t + 1))
        else: raise SystemExit("falhou tile")
    return tiles[(tx, ty)]
def lon2x(lon): return (lon + 180) / 360 * 2 ** Z
def lat2y(lat): return (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * 2 ** Z
def elev(lat, lon):
    fx, fy = lon2x(lon), lat2y(lat)
    px = tile(int(fx), int(fy))[int((fx % 1) * 256), int((fy % 1) * 256)]
    return px[0] * 256 + px[1] + px[2] / 256 - 32768
for f in sorted(glob.glob("pistas/*.json")):
    if f.endswith("index.json"): continue
    d = json.load(open(f)); p = d["w"][0][5]
    xs = [p[i] / 10 for i in range(0, len(p), 2)]; ys = [p[i] / 10 for i in range(1, len(p), 2)]
    x0, y0 = min(xs) - MARGEM, min(ys) - MARGEM
    nx, ny = int((max(xs) + MARGEM - x0) / STEP) + 2, int((max(ys) + MARGEM - y0) / STEP) + 2
    kx, ky = math.cos(math.radians(d["lat0"])) * 111320, 110540
    zs = [round(elev(d["lat0"] - (y0 + j * STEP) / ky, d["lon0"] + (x0 + i * STEP) / kx), 1) for j in range(ny) for i in range(nx)]
    d["elev"] = {"x0": round(x0, 1), "y0": round(y0, 1), "step": STEP, "nx": nx, "ny": ny, "z": zs}
    json.dump(d, open(f, "w"), ensure_ascii=False, separators=(",", ":"))
    print("ok", f, nx, "x", ny, "alt", min(zs), "a", max(zs), flush=True)
