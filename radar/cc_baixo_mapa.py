# -*- coding: utf-8 -*-
r"""Mapa do CC baixo a 0,5° de 13:18 a 13:48 UTC, sem os filtros do detritos_kmz.py.

Cinza: Z ≥ 20 dBZ; contorno preto: Z = 45 dBZ; pontos: gates com CC < 0,85 e Z ≥ 35 dBZ, coloridos pelo ZDR.
Retângulo tracejado: a área que o detritos_kmz.py mostrava (até 4 km da trilha, de 20 km a oeste a 15 km a leste
do radar). Estrela: aeroporto. Eixos em km a leste e ao norte do aeroporto.
Saída: figuras/cc_baixo_mapa.png
"""
import math
import pathlib
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
HORAS = ("131804", "132404", "133004", "133604", "134204", "134804")
TRILHA = [(-15.5, -10.1), (-4.51, -9.55), (8.7, -10.2)]
B = np.polyfit([p[0] for p in TRILHA], [p[1] for p in TRILHA], 1)


def main():
    fig, axs = plt.subplots(2, 3, figsize=(15, 9.5), constrained_layout=True, sharex=True, sharey=True)
    for ax, h in zip(axs.flat, HORAS):
        sz, sc, sd = ar.volume(h, "dBZ")[0], ar.volume(h, "RhoHV")[0], ar.volume(h, "ZDR")[0]
        az = np.asarray(sz["azimuths"], "f8")
        nb = min(sz["data"].shape[1], sc["data"].shape[1], sd["data"].shape[1])
        r = (np.arange(nb) + .5) * sz["rstep_km"] * math.cos(math.radians(sz["ele_deg"]))
        Xr = np.sin(np.radians(az))[:, None] * r[None, :]
        Yr = np.cos(np.radians(az))[:, None] * r[None, :]
        X, Y = Xr - ar.AX, Yr - ar.AY
        Z = sz["data"][:, :nb].astype("f8")
        idx = lambda s: np.array([int(np.abs(((np.asarray(s["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in az])  # noqa: E731
        C = sc["data"][idx(sc), :nb].astype("f8")
        D = sd["data"][idx(sd), :nb].astype("f8")
        perto = r[None, :] > 3
        m20 = perto & (Z >= 20)
        ax.scatter(X[m20], Y[m20], s=1, c="0.85", lw=0, rasterized=True)
        m45 = perto & (Z >= 45)
        ax.scatter(X[m45], Y[m45], s=1.5, c="0.55", lw=0, rasterized=True)
        mb = perto & (C < .85) & (Z >= 35)
        sca = ax.scatter(X[mb], Y[mb], s=5, c=D[mb], cmap="coolwarm", vmin=-2, vmax=4, lw=0, rasterized=True)
        # área do KMZ antigo: |dist à trilha| ≤ 4 km, −20 < X < 15 (km do radar)
        xs = np.linspace(-20, 15, 50)
        for s in (-4, 4):
            ax.plot(xs - ar.AX, np.polyval(B, xs) + s * math.hypot(1, B[0]) - ar.AY, "k--", lw=0.8)
        ax.plot(0, 0, "*", ms=14, color="#facc15", mec="k")
        ax.plot(-ar.AX, -ar.AY, "k^", ms=7)
        ax.set_title(f"{h[:2]}:{h[2:4]} UTC, 0,5° — {int(mb.sum())} gates CC < 0,85 e Z ≥ 35", fontsize=10)
        ax.set_xlim(-30, 30)
        ax.set_ylim(-20, 25)
        ax.set_aspect("equal")
        ax.grid(alpha=.3)
    for a in axs[-1]:
        a.set_xlabel("km a leste do aeroporto")
    for a in axs[:, 0]:
        a.set_ylabel("km ao norte do aeroporto")
    fig.colorbar(sca, ax=axs, shrink=0.6, label="ZDR (dB) dos gates com CC < 0,85")
    destino = AQUI / "figuras" / "cc_baixo_mapa.png"
    fig.savefig(destino, dpi=120)
    print(destino)


if __name__ == "__main__":
    main()
