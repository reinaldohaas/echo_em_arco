# -*- coding: utf-8 -*-
r"""Figura do artigo: Sentinel-2 20/10, PlanetScope 27/10 e Sentinel-2 12/11 lado a lado, em falsa-cor, em dois trechos.

Usa os recortes do comparador do index.html (assets/sentinel2/falsa_*.jpg, 10 m; assets/planet/falsa_antes.jpg,
10/3 m), que estão na mesma grade: de 8,5 km a oeste a 13 km a leste do aeroporto e de 2 km ao sul a 4 km ao norte
da reta da trilha do radar. Rode antes satelite/sentinel2_web.py e satelite/planet/planet_web.py.
Linhas: faixa de dano (amarelo, 0,4–1,2 km ao norte) e reta da trilha (vermelho), as mesmas do index.html.
Saídas: satelite/figuras/sentinel2/planet_zoom_{pt,en}.png
Imagem PlanetScope © Planet Labs PBC.
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
SAIDA = AQUI.parent / "figuras" / "sentinel2"
EXT = (-8.5, 13.0, -2.0, 4.0)   # km: oeste, leste, sul, norte (a reta da trilha em y ≈ 0)
# linhas do index.html em pixels da imagem de 2150 × 600: (y em x = 0, y em x = 2150)
LINHAS = {"faixa": [(366.3, 350.4), (286.3, 270.4)], "trilha": [(406.3, 390.4)]}
TRECHOS = [(-8.0, -1.0, -0.5, 2.0), (-2.0, 3.0, -0.5, 2.0)]   # km: x0, x1, y0, y1
TXT = {
    "pt": {"cols": ["(a) Sentinel-2, 20/10 (10 m)", "(b) PlanetScope, 27/10 (3 m)", "(c) Sentinel-2, 12/11 (10 m)"],
           "linhas": ["Mata a oeste do aeroporto", "Aeroporto"], "x": "km a leste do aeroporto",
           "y": "km ao norte da trilha", "faixa": "faixa de dano", "trilha": "trilha do radar", "aero": "aeroporto"},
    "en": {"cols": ["(a) Sentinel-2, 20 Oct (10 m)", "(b) PlanetScope, 27 Oct (3 m)", "(c) Sentinel-2, 12 Nov (10 m)"],
           "linhas": ["Forest west of the airport", "Airport"], "x": "km east of the airport",
           "y": "km north of the track", "faixa": "damage swath", "trilha": "radar track", "aero": "airport"},
}


def km_linha(y_a, y_b):
    """Converte uma linha do index.html (pixels) em (x km, y km)."""
    x = np.array([EXT[0], EXT[1]])
    return x, EXT[3] - np.array([y_a, y_b]) / 100.0


def main():
    imgs = [np.asarray(Image.open(RAIZ / "assets" / p)) for p in
            ("sentinel2/falsa_antes.jpg", "planet/falsa_antes.jpg", "sentinel2/falsa_depois.jpg")]
    for lg, t in TXT.items():
        fig, axs = plt.subplots(2, 3, figsize=(15, 5.3), constrained_layout=True,
                                gridspec_kw={"height_ratios": [2.5 / 7, 2.5 / 5]})
        for i, (x0, x1, y0, y1) in enumerate(TRECHOS):
            for j, img in enumerate(imgs):
                ax = axs[i, j]
                ax.imshow(img, extent=EXT, interpolation="nearest" if j != 1 else "antialiased")
                for k, cor, ls in (("faixa", "#facc15", (0, (6, 4))), ("trilha", "#f43f5e", (0, (2, 3)))):
                    for n, (ya, yb) in enumerate(LINHAS[k]):
                        ax.plot(*km_linha(ya, yb), color=cor, lw=1.3, ls=ls, label=t[k] if n == 0 else None)
                ax.plot(0, 0.5, marker="*", ms=13, color="#facc15", mec="k", mew=0.6, ls="none", label=t["aero"])
                ax.set_xlim(x0, x1)
                ax.set_ylim(y0, y1)
                ax.set_aspect("equal")
                ax.tick_params(labelsize=8)
                if i == 0:
                    ax.set_title(t["cols"][j], fontsize=10)
                if j == 0:
                    ax.set_ylabel(f"{t['linhas'][i]}\n{t['y']}", fontsize=9)
                if i == 1:
                    ax.set_xlabel(t["x"], fontsize=9)
        axs[0, 0].legend(loc="lower left", fontsize=7.5, framealpha=0.85)
        destino = SAIDA / f"planet_zoom_{lg}.png"
        fig.savefig(destino, dpi=170)
        plt.close(fig)
        print(destino)


if __name__ == "__main__":
    main()
