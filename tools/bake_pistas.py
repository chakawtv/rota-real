#!/usr/bin/env python3
"""Baixa ruas (OpenStreetMap/Overpass) e relevo (AWS Terrain Tiles) de uma área
e grava um mapa compacto das pistas de corrida do Rota Real.

uso: python bake_pistas.py   (grava pistas/*.json e pistas/index.json)
"""
import io, json, math, sys, time, urllib.parse, urllib.request
from PIL import Image

UA = {"User-Agent": "rota-real-map-baker/1.0"}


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



CIRCUITOS = [
    # id, nome, pais, lat, lon (centro aproximado; a busca usa raio de 2,5 km)
    ("interlagos", "Interlagos", "Brasil", -23.7036, -46.6997),
    ("monza", "Monza", "Itália", 45.6156, 9.2811),
    ("silverstone", "Silverstone", "Inglaterra", 52.0786, -1.0169),
    ("spa", "Spa-Francorchamps", "Bélgica", 50.4372, 5.9714),
    ("suzuka", "Suzuka", "Japão", 34.8431, 136.5411),
    ("barcelona", "Barcelona-Catalunha", "Espanha", 41.5700, 2.2611),
    ("redbullring", "Spielberg", "Áustria", 47.2197, 14.7647),
    ("hungaroring", "Hungaroring", "Hungria", 47.5789, 19.2486),
    ("zandvoort", "Zandvoort", "Holanda", 52.3888, 4.5409),
    ("imola", "Imola", "Itália", 44.3439, 11.7167),
    ("yasmarina", "Yas Marina", "Emirados Árabes", 24.4672, 54.6031),
    ("cota", "Circuito das Américas", "Estados Unidos", 30.1328, -97.6411),
    ("bahrein", "Sakhir", "Bahrein", 26.0325, 50.5106),
    ("mexico", "Hermanos Rodríguez", "México", 19.4042, -99.0907),
]
R_ROAD, R_BLD = 2500, 500
HW = "raceway|motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|road"
HOSTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
import os
os.makedirs("pistas", exist_ok=True)
indice = []
flat = lambda pts: [int(round(v * 10)) for p in pts for v in p]
for cid, nome, pais, la, lo in CIRCUITOS:
    print("==", nome, flush=True)
    q = f"""[out:json][timeout:200][maxsize:500000000];
(way["highway"~"^({HW})$"](around:{R_ROAD},{la},{lo});
 way["building"](around:{R_BLD},{la},{lo});
 way["leisure"~"park|garden|pitch"](around:{R_ROAD},{la},{lo});
 way["natural"~"water|wood"](around:{R_ROAD},{la},{lo}););out geom;"""
    js = None
    for rodada in range(3):
        for host in HOSTS:
            try:
                txt = get(host, ("data=" + urllib.parse.quote(q)).encode(), tries=1).decode("utf-8", "replace")
                js = json.loads(txt)
                if "elements" in js:
                    break
                js = None
            except BaseException as e:  # servidor ocupado devolve HTML/vazio: tenta o próximo
                print("falhou", host, repr(e)[:120], file=sys.stderr)
                js = None
        if js is not None:
            break
        time.sleep(30)
    if js is None:
        print("pulou", nome); continue
    rw = [e for e in js["elements"] if e.get("tags", {}).get("highway") == "raceway" and "geometry" in e]
    if not rw:
        print("sem pista (raceway) em", nome); continue
    # centro do mapa = meio da pista
    allp = [(p["lat"], p["lon"]) for e in rw for p in e["geometry"]]
    lat0 = sum(p[0] for p in allp) / len(allp); lon0 = sum(p[1] for p in allp) / len(allp)
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110540
    P = lambda lat, lon: ((lon - lon0) * kx, -(lat - lat0) * ky)
    W, B, A = [], [], []
    for e in js["elements"]:
        t = e.get("tags", {})
        if e["type"] != "way" or "geometry" not in e:
            continue
        pts = [P(p["lat"], p["lon"]) for p in e["geometry"]]
        if "highway" in t:
            if t.get("area") == "yes":
                continue
            W.append([t["highway"], t.get("name") or "", 0, "", "", flat(pts), 0])
        elif "building" in t:
            B.append([0, flat(pts)])
        else:
            A.append(["water" if t.get("natural") == "water" else "park", flat(pts)])
    longest = max(rw, key=lambda e: len(e["geometry"]))
    s0 = P(longest["geometry"][0]["lat"], longest["geometry"][0]["lon"])
    half = R_ROAD + 200
    Z, STEP = 13, 40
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
    data = {"name": nome, "lat0": lat0, "lon0": lon0, "start": [round(s0[0], 1), round(s0[1], 1)],
            "elev": {"x0": -half, "y0": -half, "step": STEP, "nx": n, "ny": n, "z": zs},
            "w": W, "b": B, "a": A, "s": []}
    with open(f"pistas/{cid}.json", "w") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    indice.append({"id": cid, "nome": nome, "pais": pais, "kb": os.path.getsize(f"pistas/{cid}.json") // 1024})
    print("ok", cid, len(W), "vias", len(B), "predios", flush=True)
    time.sleep(8)
with open("pistas/index.json", "w") as f:
    json.dump(indice, f, ensure_ascii=False)
print(len(indice), "pistas")
