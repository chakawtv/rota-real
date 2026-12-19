#!/usr/bin/env python3
"""Transforma o rascunho do OpenStreetMap (muitos trechos, pit lane, atalhos) em UMA pista limpa:
o contorno externo do circuito, suavizado. Roda depois do bake_pistas.py (ou sozinho nos arquivos de pistas/)."""
import json, math, glob, os


def key(x, y): return (round(x / 6), round(y / 6))   # une pontos a menos de ~6 m (cruzamentos de trechos)

def area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2

def chaikin(pts, closed, it=3):
    for _ in range(it):
        out = []
        n = len(pts)
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            a, b = pts[i], pts[(i + 1) % n]
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        pts = out if closed else [pts[0]] + out + [pts[-1]]
    return pts

def resample(pts, step, closed):
    P = pts + [pts[0]] if closed else pts
    out = [P[0]]; acc = 0
    for i in range(1, len(P)):
        a, b = P[i - 1], P[i]; L = math.hypot(b[0] - a[0], b[1] - a[1]); t = step - acc
        while t <= L:
            out.append((a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)); t += step
        acc = L - (t - step)
    if closed and math.hypot(out[-1][0] - out[0][0], out[-1][1] - out[0][1]) < step * .5: out.pop()
    return out

def limpar(d):
    import networkx as nx
    G = nx.Graph(); pos = {}
    for w in d["w"]:
        if w[0] != "raceway" or "pit" in (w[1] or "").lower(): continue
        p = [(w[5][i] / 10, w[5][i + 1] / 10) for i in range(0, len(w[5]), 2)]
        for a, b in zip(p, p[1:]):
            ka, kb = key(*a), key(*b)
            if ka == kb: continue
            pos.setdefault(ka, a); pos.setdefault(kb, b); G.add_edge(ka, kb)
    if not G: return None
    # tira pontinhas soltas e pontes (ligações entre dois circuitos)
    while True:
        dead = [n for n in G if G.degree(n) == 1]
        if not dead: break
        G.remove_nodes_from(dead)
    G.remove_edges_from(list(nx.bridges(G))); G.remove_nodes_from([n for n in list(G) if G.degree(n) == 0])
    best = None
    for comp in nx.connected_components(G):
        H = G.subgraph(comp)
        if len(H) < 6: continue
        # contorno externo: percorre a face de maior área
        emb_ok, emb = nx.check_planarity(H) if False else (False, None)
        # percurso pela borda externa: parte do ponto mais à esquerda e vai virando sempre o mais à direita
        start = min(H, key=lambda n: pos[n][0]); prev = (pos[start][0] - 1, pos[start][1])
        cur = start; walk = [start]; seen = set()
        for _ in range(len(H) * 4):
            cx, cy = pos[cur]; ref = math.atan2(prev[1] - cy, prev[0] - cx)
            nxt = min((n for n in H[cur]), key=lambda n: (math.atan2(pos[n][1] - cy, pos[n][0] - cx) - ref - 1e-9) % (2 * math.pi))
            if (cur, nxt) in seen: break
            seen.add((cur, nxt)); prev = pos[cur]; cur = nxt; walk.append(cur)
            if cur == start and len(walk) > 4: break
        pts = [pos[n] for n in walk]
        if len(pts) > 6 and (best is None or abs(area(pts)) > best[0]): best = (abs(area(pts)), pts)
    if best is None:
        # circuito aberto: usa o maior pedaço contínuo
        comp = max(nx.connected_components(G), key=len); H = G.subgraph(comp)
        path = max((nx.shortest_path(H, a, b) for a in list(H)[:1] for b in H), key=len)
        return chaikin([pos[n] for n in path], False), False
    pts = best[1][:-1]
    return pts, True

def despike(pts):
    """tira pontas de agulha (idas e voltas coladas) do contorno"""
    P = list(pts); mudou = True
    while mudou and len(P) > 8:
        mudou = False
        for i in range(len(P)):
            a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
            t1 = math.atan2(b[1]-a[1], b[0]-a[0]); t2 = math.atan2(c[1]-b[1], c[0]-b[0]); dt = abs((t2 - t1 + math.pi) % (2 * math.pi) - math.pi)
            if dt > 2.3: P.pop(i); mudou = True; break
    return P

def abrir_curvas(pts, rmin=14, voltas=400):
    """curvas mais fechadas que a metade da largura da pista se atravessam: afrouxa os pontos apertados"""
    n = len(pts); P = [list(p) for p in pts]
    for _ in range(voltas):
        mexeu = False
        for i in range(n):
            a, b, c = P[i - 1], P[i], P[(i + 1) % n]
            t1 = math.atan2(b[1]-a[1], b[0]-a[0]); t2 = math.atan2(c[1]-b[1], c[0]-b[0])
            dt = abs((t2 - t1 + math.pi) % (2 * math.pi) - math.pi)
            ds = (math.hypot(b[0]-a[0], b[1]-a[1]) + math.hypot(c[0]-b[0], c[1]-b[1])) / 2
            if dt > 1e-3 and ds / dt < rmin:
                P[i] = [b[0] * .5 + (a[0] + c[0]) * .25, b[1] * .5 + (a[1] + c[1]) * .25]; mexeu = True
        if not mexeu: break
    return [tuple(p) for p in P]

def largada(pts):
    """gira a volta para largar no meio de uma reta comprida, longe de outros trechos da pista"""
    n = len(pts); best = None
    for i in range(n):
        tur = 0; ok = True
        for k in range(-10, 10):
            a, b, c = pts[(i + k - 1) % n], pts[(i + k) % n], pts[(i + k + 1) % n]
            d = math.atan2(b[1]-a[1], b[0]-a[0]); e = math.atan2(c[1]-b[1], c[0]-b[0]); t = (e - d + math.pi) % (2 * math.pi) - math.pi
            tur += abs(t)
        clear = min(math.hypot(pts[i][0]-pts[j][0], pts[i][1]-pts[j][1]) for j in range(n) if min((i - j) % n, (j - i) % n) > 25)
        sc = tur + (0 if clear >= 90 else 50 + (90 - clear))
        if best is None or sc < best[0]: best = (sc, i)
    i = best[1]
    return pts[i:] + pts[:i]

def main():
    for f in sorted(glob.glob("pistas/*.json")):
        if f.endswith("index.json"): continue
        d = json.load(open(f))
        if d.get("limpa"): continue
        r = limpar(d)
        if not r: print("sem pista", f); continue
        pts, closed = r
        if closed: pts = despike(pts)
        pts = resample(chaikin(pts, closed, 2), 10, closed)
        if closed: pts = abrir_curvas(pts, 14, 1500)
        if closed: pts = largada(pts); pts = pts + [pts[0]]
        flat = [int(round(v * 10)) for p in pts for v in p]
        d["w"] = [["raceway", "Pista", 0, "", "", flat, 0]]
        d["b"] = []; d["s"] = []
        d["start"] = [round(pts[0][0], 1), round(pts[0][1], 1)]; d["limpa"] = 1
        json.dump(d, open(f, "w"), ensure_ascii=False, separators=(",", ":"))
        print("ok", f, len(pts), "pontos", "fechada" if closed else "aberta")

if __name__ == "__main__": main()
