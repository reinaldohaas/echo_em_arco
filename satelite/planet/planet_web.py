# -*- coding: utf-8 -*-
r"""Recorte PlanetScope de 27/10/2026 (antes do evento) na mesma área do comparador do index.html.

Mesma grade do satelite/sentinel2_web.py (UTM 22S, norte para cima, de 8,5 km a oeste a 13 km a leste do
aeroporto), mas com pixel de 10/3 m, três vezes mais fino. Mosaico das cenas baixadas por baixar_planet.py;
a primeira com valor válido vence. Fora da área pedida à Planet a imagem fica preta.
Realce igual ao do Sentinel-2 (reflectância de superfície / 10000), para as cores serem comparáveis.
Saídas em assets/planet/: cor_antes.jpg (B3-B2-B1) e falsa_antes.jpg (B4-B3-B2).
Imagem © Planet Labs PBC; publicação autorizada pela licença do autor.
Requer o venv com rasterio.
"""
import glob
import pathlib
import sys

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.warp import Resampling, reproject

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import sentinel2_rastro as s2  # noqa: E402
import sentinel2_web as web  # noqa: E402

SAIDA = AQUI.parent.parent / "assets" / "planet"
FATOR = 3


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    tr = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    ax_, _ = tr.transform(*s2.AERO)
    tx, ty = tr.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    y0 = float(np.polyval(np.polyfit(tx, ty, 1), ax_))
    lim = (round(ax_ + web.OESTE * 1000, -1), round(y0 + web.SUL * 1000, -1),
           round(ax_ + web.LESTE * 1000, -1), round(y0 + web.NORTE * 1000, -1))
    res = s2.RES / FATOR
    w, h = round((lim[2] - lim[0]) / res), round((lim[3] - lim[1]) / res)
    transf = rasterio.transform.from_origin(lim[0], lim[3], res, res)
    bandas = np.full((4, h, w), np.nan, "f4")   # B, G, R, NIR
    for sr in sorted(glob.glob(str(AQUI / "*" / "PSScene" / "*_AnalyticMS_SR_clip.tif"))):
        print("Planet:", pathlib.Path(sr).name, flush=True)
        with rasterio.open(sr) as src:
            for i in range(4):
                arr = src.read(i + 1).astype("f4")
                arr[arr == 0] = np.nan
                out = np.full((h, w), np.nan, "f4")
                reproject(arr, out, src_transform=src.transform, src_crs=src.crs, dst_transform=transf, dst_crs=s2.CRS_UTM,
                          src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.bilinear)
                bandas[i] = np.where(np.isnan(bandas[i]), out, bandas[i])
    b, g, r, n = bandas / 10000.0
    cor = np.clip(np.dstack([r, g, b]) / 0.18, 0, 1) ** 0.8
    falsa = np.clip(np.dstack([n / 0.45, r / 0.15, g / 0.15]), 0, 1)
    for nome, img in (("cor", cor), ("falsa", falsa)):
        Image.fromarray((np.nan_to_num(img) * 255).astype("u1")).save(SAIDA / f"{nome}_antes.jpg", quality=85, optimize=True)
    print(w, "x", h, "px,", f"{100 * np.isfinite(n).mean():.0f}% com dado", flush=True)


if __name__ == "__main__":
    main()
