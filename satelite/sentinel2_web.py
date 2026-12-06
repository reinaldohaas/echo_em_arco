# -*- coding: utf-8 -*-
r"""Recortes Sentinel-2 L2A sem anotações, antes (20/10/2026) e depois (12/11/2026), para o comparador do index.html.

Grade UTM 22S de 10 m, norte para cima. Recorte de 8,5 km a oeste a 13 km a leste do aeroporto e de 2 km ao sul
a 4 km ao norte da reta da trilha do radar (a reta é quase leste-oeste). Mesmo realce nas duas datas.
Saídas em assets/sentinel2/: cor_antes.jpg, cor_depois.jpg (cor natural, B4-B3-B2), falsa_antes.jpg,
falsa_depois.jpg (B8-B4-B3) e recorte.json (limites e posição do aeroporto e da faixa, para o HTML).
Dados: Copernicus Sentinel-2 (ESA), catálogo Earth Search. Requer o venv com rasterio.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from pyproj import Transformer

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sentinel2_rastro as s2  # noqa: E402

SAIDA = AQUI.parent / "assets" / "sentinel2"
DATAS = {"antes": "2026-10-20", "depois": "2026-11-12"}
OESTE, LESTE, SUL, NORTE = -8.5, 13.0, -2.0, 4.0   # km em relação ao aeroporto (x) e à reta do radar (y)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    tr = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    ax_, ay_ = tr.transform(*s2.AERO)
    tx, ty = tr.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    b = np.polyfit(tx, ty, 1)
    y0 = float(np.polyval(b, ax_))
    lim = (round(ax_ + OESTE * 1000, -1), round(y0 + SUL * 1000, -1), round(ax_ + LESTE * 1000, -1), round(y0 + NORTE * 1000, -1))
    w, h = int((lim[2] - lim[0]) / s2.RES), int((lim[3] - lim[1]) / s2.RES)
    transf = s2.rasterio.transform.from_origin(lim[0], lim[3], s2.RES, s2.RES)
    for k, d in DATAS.items():
        feats = s2.itens(d)
        print(k, d, [f["id"] for f in feats], flush=True)
        v = {bd: s2.ler(feats, bd, transf, w, h, lim) / 10000.0 for bd in ("red", "green", "blue", "nir")}
        cor = np.clip(np.dstack([v["red"], v["green"], v["blue"]]) / 0.18, 0, 1) ** 0.8
        falsa = np.clip(np.dstack([v["nir"] / 0.45, v["red"] / 0.15, v["green"] / 0.15]), 0, 1)
        for nome, img in (("cor", cor), ("falsa", falsa)):
            arr = (np.nan_to_num(img) * 255).astype("u1")
            Image.fromarray(arr).save(SAIDA / f"{nome}_{k}.jpg", quality=90, optimize=True)
    meta = {"datas": DATAS, "km_oeste_leste": [OESTE, LESTE], "km_sul_norte": [SUL, NORTE],
            "aeroporto_km": [0.0, round((ay_ - y0) / 1000, 2)], "faixa_km_norte": [0.4, 1.2],
            "inclinacao_reta": round(float(b[0]), 4), "pixels": [w, h], "res_m": s2.RES}
    (SAIDA / "recorte.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(meta)


if __name__ == "__main__":
    main()
