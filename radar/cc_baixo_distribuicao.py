# -*- coding: utf-8 -*-
r"""O CC baixo anda com o núcleo de chuva ou fica para trás, como detritos caindo?

Sem os filtros do detritos_kmz.py (Z ≥ 45 dBZ e até 4 km da trilha): todos os gates a 0,5° com Z ≥ 20 dBZ,
de 5 a 60 km do radar, de 13:18 a 13:48 UTC. Para cada volume:
  n por classe de Z dos gates com CC < 0,85;
  centro (km do aeroporto) do núcleo Z ≥ 50 e do CC baixo com Z ≥ 45;
  ZDR mediano do CC baixo (Z ≥ 45) e do CC alto (CC ≥ 0,95, Z ≥ 45);
  CC baixo com Z ≥ 45 a mais de 3 km do núcleo (o que ficou para trás ou se espalhou).
Detritos de tornado: CC < 0,8, ZDR perto de 0 ou negativo, concentrados num ponto e ficando para trás do núcleo.
Granizo molhado ou mistura chuva-granizo: CC 0,8–0,9, ZDR variável, ocupando o núcleo e andando com ele.
Saída: figuras/cc_baixo_distribuicao.txt
"""
import math
import pathlib
import sys
import warnings

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
HORAS = ("131804", "132404", "133004", "133604", "134204", "134804")
CLASSES = [(20, 35), (35, 45), (45, 55), (55, 99)]
SAIDA = open(AQUI / "figuras" / "cc_baixo_distribuicao.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def main():
    pr("hora", *(f"nCC<.85_Z{a}-{b}" for a, b in CLASSES), "nucleoZ50_x,y", "CCbaixoZ45_x,y",
       "ZDR_CCbaixo", "ZDR_CCalto", "n_CCbaixoZ45", "frac_>3km_do_nucleo", "raio90_km")
    for h in HORAS:
        try:
            sz, sc, sd = ar.volume(h, "dBZ")[0], ar.volume(h, "RhoHV")[0], ar.volume(h, "ZDR")[0]
        except FileNotFoundError:
            continue
        az = np.asarray(sz["azimuths"], "f8")
        nb = min(sz["data"].shape[1], sc["data"].shape[1], sd["data"].shape[1])
        r = (np.arange(nb) + .5) * sz["rstep_km"] * math.cos(math.radians(sz["ele_deg"]))
        X = np.sin(np.radians(az))[:, None] * r[None, :] - ar.AX
        Y = np.cos(np.radians(az))[:, None] * r[None, :] - ar.AY
        Z = sz["data"][:, :nb].astype("f8")
        ia = lambda s: np.array([int(np.abs(((np.asarray(s["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in az])  # noqa: E731
        C = sc["data"][ia(sc), :nb].astype("f8")
        D = sd["data"][ia(sd), :nb].astype("f8")
        ok = (r[None, :] > 5) & (r[None, :] < 60) & (np.hypot(X, Y) < 40)
        baixo = ok & (C < .85)
        n = [int((baixo & (Z >= a) & (Z < b)).sum()) for a, b in CLASSES]
        nuc = ok & (Z >= 50)
        b45 = baixo & (Z >= 45)
        alto = ok & (C >= .95) & (Z >= 45)
        cx, cy = X[nuc].mean(), Y[nuc].mean()
        bx, by = X[b45].mean(), Y[b45].mean()
        d = np.hypot(X[b45] - cx, Y[b45] - cy)
        pr(f"{h[:2]}:{h[2:4]}", *n, f"{cx:.1f},{cy:.1f}", f"{bx:.1f},{by:.1f}",
           f"{np.nanmedian(D[b45]):.2f}", f"{np.nanmedian(D[alto]):.2f}", int(b45.sum()),
           f"{np.mean(d > 3):.2f}", f"{np.percentile(d, 90):.1f}")


if __name__ == "__main__":
    main()
