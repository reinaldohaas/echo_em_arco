# -*- coding: utf-8 -*-
r"""Zoom antes/depois em torno de um ponto, com os recortes do comparador do index.html.

Uso: python satelite\zoom_ponto.py LAT LON NOME [RAIO_KM]
Painéis: Sentinel-2 20/10, PlanetScope 27/10 e Sentinel-2 12/11, em cor natural (acima) e falsa-cor (abaixo).
Saída: satelite/figuras/zoom_<NOME>.png (fica fora do Git: pode mostrar uma casa particular).
Requer o venv com rasterio (para a grade do sentinel2_rastro.py).
"""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from pyproj import Transformer  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sentinel2_rastro as s2  # noqa: E402
import sentinel2_web as web  # noqa: E402

RAIZ = AQUI.parent
PAINEIS = [("sentinel2", "antes", "Sentinel-2 20/10 (10 m)", 10.0), ("planet", "antes", "PlanetScope 27/10 (3 m)", 10.0 / 3),
           ("sentinel2", "depois", "Sentinel-2 12/11 (10 m)", 10.0)]


def main():
    lat, lon, nome = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    raio = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    tr = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    ax_, _ = tr.transform(*s2.AERO)
    tx, ty = tr.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    b = np.polyfit(tx, ty, 1)
    y0 = float(np.polyval(b, ax_))
    oeste, norte = round(ax_ + web.OESTE * 1000, -1), round(y0 + web.NORTE * 1000, -1)
    E, N = tr.transform(lon, lat)
    dx, dn = (E - ax_) / 1000, (N - np.polyval(b, E)) / 1000
    print(f"{nome}: {dx:+.2f} km a leste do aeroporto, {dn:+.2f} km ao norte da reta da trilha do radar")
    fig, axs = plt.subplots(2, 3, figsize=(13, 9), constrained_layout=True)
    for i, comp in enumerate(("cor", "falsa")):
        for j, (pasta, quando, titulo, res) in enumerate(PAINEIS):
            img = np.asarray(Image.open(RAIZ / "assets" / pasta / f"{comp}_{quando}.jpg"))
            cx, cy = (E - oeste) / res, (norte - N) / res
            k = raio * 1000 / res
            ax = axs[i, j]
            ext = ((0 - cx) * res / 1000, (img.shape[1] - cx) * res / 1000, (cy - img.shape[0]) * res / 1000, cy * res / 1000)
            ax.imshow(img, extent=ext, interpolation="nearest" if res == 10 else "antialiased")
            ax.set_xlim(-raio, raio)
            ax.set_ylim(-raio, raio)
            ax.plot(0, 0, "o", ms=16, mfc="none", mec="#facc15", mew=2)
            # bordas da faixa de dano (0,4 e 1,2 km ao norte da reta) e a reta, relativas ao ponto
            xs = np.array([-raio, raio])
            for d, cor in ((0.4, "#facc15"), (1.2, "#facc15"), (0.0, "#f43f5e")):
                ax.plot(xs, xs * b[0] + (d - dn) * np.hypot(1, b[0]), "--", color=cor, lw=1)
            ax.set_title(f"{titulo}, {'cor natural' if comp == 'cor' else 'falsa-cor'}", fontsize=10)
            ax.set_xlabel("km a leste do ponto", fontsize=8)
            ax.tick_params(labelsize=8)
            del k
    axs[0, 0].set_ylabel("km ao norte do ponto")
    axs[1, 0].set_ylabel("km ao norte do ponto")
    fig.suptitle(f"{nome} ({lat:.4f}, {lon:.4f}): {dx:+.2f} km a leste do aeroporto, {dn:+.2f} km ao norte da trilha. "
                 "Amarelo: bordas da faixa de dano; vermelho: trilha do radar.", fontsize=10)
    destino = AQUI / "figuras" / f"zoom_{nome}.png"
    fig.savefig(destino, dpi=130)
    print(destino)


if __name__ == "__main__":
    main()
