#!/usr/bin/env python3
"""Gera pistas/*.json a partir dos tracados reais (pistas_fonte/f1-circuits.geojson, MIT, dados do OpenStreetMap).
Sem internet: roda em qualquer lugar.   uso: python tools/pistas_f1.py"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from limpar_pistas import abrir_curvas, resample

PAIS = {"au": "Austrália", "bh": "Bahrein", "cn": "China", "es": "Espanha", "mc": "Mônaco", "ca": "Canadá", "fr": "França", "at": "Áustria",
        "gb": "Inglaterra", "de": "Alemanha", "hu": "Hungria", "be": "Bélgica", "it": "Itália", "sg": "Singapura", "ru": "Rússia", "jp": "Japão",
        "us": "Estados Unidos", "mx": "México", "br": "Brasil", "ae": "Emirados Árabes", "pt": "Portugal", "my": "Malásia", "tr": "Turquia",
        "nl": "Holanda", "sa": "Arábia Saudita", "qa": "Catar", "az": "Azerbaijão", "ar": "Argentina", "za": "África do Sul"}
URBANO = {"mc-1929", "sg-2008", "az-2016", "sa-2021", "us-2023", "us-2022"}          # pistas de rua: mais estreitas, sem brita
# a ordem dos pontos da fonte ja segue o sentido real da corrida (conferido em 28 circuitos conhecidos); so estes dois estao invertidos na fonte
FORCAR_ANTIHORARIO = {"sg-2008", "ru-2014"}

def catmull(P, step):
    n = len(P); out = []
    for i in range(n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        L = math.hypot(p2[0] - p1[0], p2[1] - p1[1]); m = max(2, int(L / step))
        for k in range(m):
            t = k / m; t2 = t * t; t3 = t2 * t
            out.append(tuple(.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return out

def area(P): return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2

def main():
    src = json.load(open("pistas_fonte/f1-circuits.geojson")); os.makedirs("pistas", exist_ok=True)
    for f in os.listdir("pistas"):
        if f.endswith(".json"): os.remove("pistas/" + f)
    idx = []
    for ft in src["features"]:
        pr = ft["properties"]; cid = pr["id"]; C = ft["geometry"]["coordinates"][:-1]
        lat0 = sum(c[1] for c in C) / len(C); lon0 = sum(c[0] for c in C) / len(C)
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110540
        P = [((c[0] - lon0) * kx, -(c[1] - lat0) * ky) for c in C]
        a = area(P)          # y para baixo: area > 0 = sentido horario na tela
        if cid in FORCAR_ANTIHORARIO and a > 0: P = [P[0]] + P[:0:-1]
        pts = catmull(P, 8)
        pts = abrir_curvas(pts, 9 if cid in URBANO else 12, 800)
        pts = resample(pts, 10, True)
        flat = [int(round(v * 10)) for p in pts + [pts[0]] for v in p]
        d = {"name": pr["Name"], "lat0": lat0, "lon0": lon0, "start": [round(pts[0][0], 1), round(pts[0][1], 1)], "elev": None,
             "w": [["raceway", "Pista", 0, "2" if cid in URBANO else "3", "", flat, 0]], "b": [], "a": [], "s": [], "limpa": 1, "urbano": 1 if cid in URBANO else 0}
        json.dump(d, open(f"pistas/{cid}.json", "w"), ensure_ascii=False, separators=(",", ":"))
        idx.append({"id": cid, "nome": pr["Name"], "local": pr["Location"], "pais": PAIS.get(cid[:2], cid[:2]), "km": round(pr["length"] / 1000, 2), "kb": os.path.getsize(f"pistas/{cid}.json") // 1024})
    idx.sort(key=lambda x: (x["pais"] != "Brasil", x["pais"], x["nome"]))
    json.dump(idx, open("pistas/index.json", "w"), ensure_ascii=False)
    print(len(idx), "pistas")

if __name__ == "__main__": main()
