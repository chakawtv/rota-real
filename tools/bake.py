#!/usr/bin/env python3
"""Baixa ruas (OpenStreetMap/Overpass) e relevo (AWS Terrain Tiles) de uma área
e grava um mapa compacto para o modo teste do Rota Real.

uso: python bake.py "endereço" saida.json [raio_ruas_m] [raio_predios_m]
"""
import io, json, math, sys, time, urllib.parse, urllib.request
from PIL import Image

UA = {"User-Agent": "rota-real-map-baker/1.0"}
addr, out = sys.argv[1], sys.argv[2]
R_ROAD = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
R_BLD = int(sys.argv[4]) if len(sys.argv) > 4 else 2000


def get(url, data=None, tries=4):
    for t in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read()
        except Exception as e:  # servidores públicos às vezes recusam; tenta de novo
            print("retry", url[:60], e, file=sys.stderr)
            time.sleep(10 * (t + 1))
    raise SystemExit("falhou: " + url)


g = json.loads(get("https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + urllib.parse.quote(addr)))
lat0, lon0 = float(g[0]["lat"]), float(g[0]["lon"])
print("centro", lat0, lon0, g[0]["display_name"])
kx, ky = math.cos(math.radians(lat0)) * 111320, 110540
P = lambda lat, lon: ((lon - lon0) * kx, -(lat - lat0) * ky)

HW = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|road|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link"
q = f"""[out:json][timeout:300][maxsize:1000000000];
(way["highway"~"^({HW})$"](around:{R_ROAD},{lat0},{lon0});
 way["building"](around:{R_BLD},{lat0},{lon0});
 way["leisure"~"park|garden|pitch"](around:{R_ROAD},{lat0},{lon0});
 way["natural"~"water|wood"](around:{R_ROAD},{lat0},{lon0});
 node["highway"~"traffic_signals|stop|give_way|crossing"](around:{R_ROAD},{lat0},{lon0}););out geom;"""
js = None
for host in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]:
    try:
        js = json.loads(get(host, ("data=" + urllib.parse.quote(q)).encode(), tries=2)); break
    except SystemExit as e:
        print(e, file=sys.stderr)
if js is None:
    raise SystemExit("overpass indisponível")

flat = lambda pts: [int(round(v * 10)) for p in pts for v in p]
W, B, A, S = [], [], [], []
for e in js["elements"]:
    t = e.get("tags", {})
    if e["type"] == "node":
        ty = {"traffic_signals": "signal", "stop": "stop", "give_way": "yield", "crossing": "crossing"}.get(t.get("highway"))
        if ty:
            x, y = P(e["lat"], e["lon"]); S.append([ty, int(x * 10), int(y * 10)])
        continue
    if "geometry" not in e:
        continue
    pts = [P(p["lat"], p["lon"]) for p in e["geometry"]]
    if "highway" in t:
        if t.get("area") == "yes":
            continue
        if t.get("oneway") == "-1":
            pts.reverse()
        ow = 1 if (t.get("oneway") in ("yes", "1", "-1") or t.get("junction") == "roundabout" or t["highway"] == "motorway") else 0
        W.append([t["highway"], t.get("name") or t.get("ref") or "", ow, t.get("lanes", ""), t.get("maxspeed", ""), flat(pts), 1 if (t.get("tunnel") not in (None, "no")) else 0])
    elif "building" in t:
        try:
            h = float(t.get("building:levels", 0)) * 3.2 or float(t.get("height", 0))
        except ValueError:
            h = 0
        B.append([round(h, 1), flat(pts)])
    else:
        A.append(["water" if t.get("natural") == "water" else "park", flat(pts)])
print(len(W), "ruas", len(B), "prédios", len(A), "áreas", len(S), "sinais")

# relevo: AWS Terrain Tiles (terrarium), zoom 13 (~17 m), amostrado numa grade de 40 m
Z, STEP = 13, 40
half = R_ROAD + 200
def lon2x(lon): return (lon + 180) / 360 * 2 ** Z
def lat2y(lat): return (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * 2 ** Z
tiles = {}
def tile(tx, ty):
    if (tx, ty) not in tiles:
        img = Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{tx}/{ty}.png"))).convert("RGB")
        tiles[(tx, ty)] = img.load()
    return tiles[(tx, ty)]
def elev(lat, lon):
    fx, fy = lon2x(lon), lat2y(lat)
    px = tile(int(fx), int(fy))[int((fx % 1) * 256), int((fy % 1) * 256)]
    return px[0] * 256 + px[1] + px[2] / 256 - 32768
n = int(2 * half / STEP) + 1
zs = []
for j in range(n):
    for i in range(n):
        x, y = -half + i * STEP, -half + j * STEP
        zs.append(round(elev(lat0 - y / ky, lon0 + x / kx), 1))
print("relevo", n, "x", n, "min", min(zs), "max", max(zs))

data = {"name": "Belo Horizonte (teste)", "lat0": lat0, "lon0": lon0, "start": [0, 0],
        "elev": {"x0": -half, "y0": -half, "step": STEP, "nx": n, "ny": n, "z": zs},
        "w": W, "b": B, "a": A, "s": S}
import os
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
with open(out, "w") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
print("ok", out)
