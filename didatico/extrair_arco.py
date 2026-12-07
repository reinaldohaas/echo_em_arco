# -*- coding: utf-8 -*-
r"""Contorno da linha (Z >= 40 dBZ a 0,5°) e gates de CC baixo, para o esquema didático do eco em arco.

Grade de 1 km, até 150 km do radar, suavizada (gaussiana de 2 km); eco fixo (Z >= 35 dBZ já às 13:18) fora dos gates de CC.
Saída: didatico/arco.json, com eixos em km a leste e ao norte do aeroporto, e didatico/arco.png, para conferência.
"""
import json
import math
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "radar"))
import analise_rotacao as ar  # noqa: E402

HORAS = ("130005", "131205", "131804", "132404", "133004", "133604", "134204", "135404")
R = 150
# limite leste do arco (x da ponta sudeste, lido em arco.png), para não misturar com a outra linha, a leste
PONTA = {"1300": -24, "1312": -5, "1318": 4, "1324": 10, "1330": 18, "1336": 24, "1342": 34, "1354": 60}
CENTRO = (-100.0, -70.0)  # ponto atrás do arco, de onde partem os raios que medem a borda dianteira (km do aeroporto)


def campos(h, v):
    s = ar.volume(h, v)[0]
    az = np.asarray(s["azimuths"], "f8")
    o = np.argsort(az)
    return az[o], s["data"][o].astype("f8"), s["rstep_km"], s["ele_deg"]


def amostra(az, d, dr, rr, aa):
    i = np.abs(((aa[..., None] - az + 180) % 360) - 180).argmin(-1) if aa.size < 1e5 else (np.searchsorted(az, aa) % len(az))
    j = (rr / dr).astype(int)
    return np.where(j < d.shape[1], d[i, np.minimum(j, d.shape[1] - 1)], np.nan)


def main():
    g = np.arange(-R, R + 1, 1.0)
    X, Y = np.meshgrid(g, g)
    rr, aa = np.hypot(X, Y), np.degrees(np.arctan2(X, Y)) % 360
    saida, fig = {}, plt.figure(figsize=(20, 10))
    fixo = None
    for k, h in enumerate(HORAS):
        az, z, dr, ele = campos(h, "dBZ")
        Z = np.where(rr < R, np.nan_to_num(amostra(az, z, dr, rr, aa), nan=-10), -10)
        Zs = gaussian_filter(np.clip(Z, 0, None), 2)
        ax = fig.add_subplot(2, 4, k + 1)
        ax.pcolormesh(g - ar.AX, g - ar.AY, Z, vmin=10, vmax=65, cmap="turbo")
        c = ax.contour(g - ar.AX, g - ar.AY, Zs, [40], colors="k")
        pol = [p for p in c.allsegs[0] if len(p) > 60]
        ax.plot(0, 0, "w*", ms=14, mec="k"); ax.set_title(h); ax.set_aspect("equal"); ax.grid(alpha=.3)
        gates = []
        azc, cc, drc, _ = campos(h, "RhoHV")
        n = min(z.shape[1], cc.shape[1])
        ic = np.abs(((az[:, None] - azc + 180) % 360) - 180).argmin(1)
        C, Zp = cc[ic, :n], z[:, :n]
        r = (np.arange(n) + .5) * dr
        xg, yg = np.sin(np.radians(az))[:, None] * r - ar.AX, np.cos(np.radians(az))[:, None] * r - ar.AY
        if h == "131804":
            fixo = np.stack([xg[(Zp >= 35)], yg[(Zp >= 35)]], 1)
            fixo = fixo[np.hypot(*fixo.T) < 22]
        if h == "133004":
            m = (C < .85) & (Zp >= 35) & (r > 4) & (np.hypot(xg, yg) < 12)
            for a, b in zip(xg[m], yg[m]):
                if np.hypot(fixo[:, 0] - a, fixo[:, 1] - b).min() > .4:
                    gates.append([round(a, 2), round(b, 2)])
        az0 = np.arange(-20, 91, 2.0)
        borda = []
        for a in az0:
            s = np.arange(40, 240, .5)
            px, py = CENTRO[0] + s * math.sin(math.radians(a)), CENTRO[1] + s * math.cos(math.radians(a))
            i, j = np.round(py + ar.AY + R).astype(int), np.round(px + ar.AX + R).astype(int)
            ok = (i >= 0) & (i <= 2 * R) & (j >= 0) & (j <= 2 * R)
            v = np.zeros_like(s); v[ok] = Zs[i[ok], j[ok]]
            f = np.flatnonzero((v >= 40) & (np.hypot(px + ar.AX, py + ar.AY) < R - 3) & (px <= PONTA[h[:4]]))
            if len(f) and (a > 30 or py[f[-1]] > 35):
                q = f[-1]
                borda.append([round(float(px[q]), 1), round(float(py[q]), 1)])
        b = np.array(borda)
        ax.plot(*b.T, "m.-")
        u = b[-1] - b[0]; L = np.hypot(*u); u = u / L
        d = (b - b[0]) @ np.array([-u[1], u[0]]); k2 = int(np.abs(d).argmax())
        ta, td = float((-b[0]) @ u), float((b[k2] - b[0]) @ u)
        print(h, "corda km", round(L), "flecha km", round(float(abs(d[k2])), 1), "ápice", b[k2], "extremos", b[0], b[-1],
              "aeroporto à direita do ápice, ao longo da corda, km", round(ta - td), "dist. ao ápice", round(float(np.hypot(*b[k2]))))
        m0 = b[:, 0] > -80
        x0 = np.interp(0, b[m0][::-1, 1], b[m0][::-1, 0])
        print("   borda na latitude do aeroporto: x =", round(float(x0), 1))
        saida[h[:4]] = {"corda": round(L), "flecha": round(float(abs(d[k2]))), "apice": b[k2].tolist(), "x_lat_aeroporto": round(float(x0), 1), "borda": borda, "linha": [[[round(float(a), 1), round(float(b), 1)] for a, b in p[::3]] for p in pol], "gates": gates}
        print(h, ele, [len(p) for p in pol], len(gates))
    (AQUI / "arco.json").write_text(json.dumps(saida), encoding="utf-8")
    fig.tight_layout(); fig.savefig(AQUI / "arco.png", dpi=70)


if __name__ == "__main__":
    main()
