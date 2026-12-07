# -*- coding: utf-8 -*-
r"""Alvos para sobrevoo de drone: manchas com queda de NDVI (Sentinel-2, 20/10 -> 12/11/2026) na faixa a oeste do aeroporto.

Mancha = pixels contíguos com ΔNDVI < -0,15 (mediana 3x3), de 0,2 a 1,5 km ao norte da reta do radar e de 9 a 0,5 km a oeste do
aeroporto; as grandes são divididas pelo contraste da imagem de antes (watershed no gradiente de NDVI). Não são talhões
cadastrais. Árvore perene = NDVI >= 0,70 em todas as datas sem nuvem de janeiro a outubro de 2026 (lavoura anual cai em
alguma delas). É na árvore que o sentido de queda pode ser medido, por isso ela define a prioridade.
Saídas em satelite/drone/ (fora do Git): alvos_drone.csv, alvos_drone.kml.
"""
import csv
import json
import math
import pathlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from pyproj import Transformer
from rasterio.features import shapes
from scipy.ndimage import binary_opening, gaussian_gradient_magnitude, gaussian_filter, label, median_filter, minimum_filter, watershed_ift

import sentinel2_rastro as s2

DEST = pathlib.Path(__file__).resolve().parent / "drone"
s2.BBOX = (-52.75, -27.19, -52.645, -27.08)  # só a área dos alvos e o fundo até 5 km da reta


def datas_limpas():
    """Datas de jan a out/2026 com menos de 5% de nuvem, uma por mês."""
    q = {"collections": ["sentinel-2-l2a"], "bbox": list(s2.BBOX), "datetime": "2026-01-01T00:00:00Z/2026-10-15T23:59:59Z", "limit": 300,
         "query": {"eo:cloud_cover": {"lt": 15}}}
    r = urllib.request.Request(s2.STAC + "/search", json.dumps(q).encode(), {"Content-Type": "application/json"})
    mes = {}
    for f in json.load(urllib.request.urlopen(r, timeout=60))["features"]:
        d, c = f["properties"]["datetime"][:10], f["properties"]["eo:cloud_cover"]
        if f["properties"].get("s2:nodata_pixel_percentage", 0) < 40 and c < mes.get(d[:7], (99, 0))[0]:
            mes[d[:7]] = (c, d)
    return [v[1] for _, v in sorted(mes.items())]


def main():
    DEST.mkdir(exist_ok=True)
    transf, w, h, lim = s2.grade()
    T = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    I = Transformer.from_crs(s2.CRS_UTM, "EPSG:4326", always_xy=True)
    tx, ty = T.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    b = np.polyfit(tx, ty, 1)
    ax, ay = T.transform(*s2.AERO)
    X, Y = np.meshgrid(lim[0] + (np.arange(w) + .5) * 10, lim[3] - (np.arange(h) + .5) * 10)
    D = (Y - np.polyval(b, X)) / math.hypot(1, b[0]) / 1000
    O = (ax - X) / 1000

    def banda(dk):
        """Uma banda de uma data, com cópia local para retomar se a rede falhar."""
        d, k = dk
        arq = DEST / f"{d}_{k}.npy"
        for tent in range(8):
            if arq.exists():
                break
            try:
                np.save(arq, s2.ler(s2.itens(d), k, transf, w, h, lim, nearest=k == "scl"))
                print(d, k, flush=True)
            except (OSError, s2.rasterio.errors.RasterioIOError):
                if tent == 7:
                    raise
        return np.load(arq)

    def ndvi(d):
        v = {k: banda((d, k)) for k in ("red", "nir", "scl")}
        return np.where(np.isin(v["scl"], (4, 5, 6, 7)), (v["nir"] - v["red"]) / (v["nir"] + v["red"]), np.nan)

    ds = datas_limpas()
    print("datas para árvore perene:", ds, flush=True)
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(banda, [(d, k) for d in ["2026-10-20", "2026-11-12"] + ds for k in ("red", "nir", "scl")]))
    antes, depois = ndvi("2026-10-20"), ndvi("2026-11-12")
    dn = depois - antes
    pilha = np.stack([ndvi(d) for d in ds] + [antes])
    n = np.isfinite(pilha).sum(0)
    arv = (np.nanmin(np.where(np.isfinite(pilha), pilha, 9), 0) >= .70) & (n >= 4)
    rural = (O > .5) & (O < 9)
    for nome, m in (("faixa 0,5-1,25 km N", (D > .5) & (D < 1.25)), ("fundo", ((D > 2) & (D < 5)) | ((D < -1) & (D > -5)))):
        k = rural & m & arv & np.isfinite(dn)
        print(f"árvore perene, {nome}: {k.sum() / 100:.0f} ha, ΔNDVI<-0,15 em {np.mean(dn[k] < -.15):.1%}, ΔNDVI mediano {np.median(dn[k]):+.3f}", flush=True)

    perda = binary_opening(median_filter(np.nan_to_num(dn), 3) < -.15, iterations=1) & rural & (D > .2) & (D < 1.5)
    grad = gaussian_gradient_magnitude(np.nan_to_num(antes, nan=.5), 1)
    gs = gaussian_filter(grad, 1.5)
    mk, _ = label((gs == minimum_filter(gs, 15)) & perda)
    mk = mk.astype("i4")
    mk[~perda] = -1
    g16 = np.clip(grad / np.percentile(grad, 99) * 60000, 0, 60000).astype("u2")
    rot = watershed_ift(g16, mk)
    rot[(rot < 0) | ~perda] = 0
    comp, _ = label(perda)  # manchas sem semente própria
    rot = np.where(perda & (rot == 0), comp + rot.max(), rot)
    alvos = []
    for r in np.unique(rot[rot > 0]):
        m = rot == r
        ha = m.sum() / 100
        if ha < .5:
            continue
        geo = max((g for g, v in shapes(m.astype("u1"), mask=m, transform=transf) if v == 1), key=lambda g: len(g["coordinates"][0]))
        i, j = np.nonzero(m)
        c = np.argmin((i - i.mean()) ** 2 + (j - j.mean()) ** 2)
        viz = (np.abs(X - X[i[c], j[c]]) < 150) & (np.abs(Y - Y[i[c], j[c]]) < 150)
        alvos.append(dict(ha=ha, dn=float(np.nanmean(dn[m])), arv=float(arv[m].sum() / 100), x=X[i[c], j[c]], y=Y[i[c], j[c]], d=float(D[i[c], j[c]]), o=float(O[i[c], j[c]]),
                          arv_viz=float((arv & viz).sum() / 100), geo=[I.transform(*p) for p in geo["coordinates"][0]]))
    for a in alvos:
        a["pri"] = 1 if a["arv"] >= .3 else 2 if a["arv_viz"] >= 1 else 3
    alvos.sort(key=lambda a: -a["o"])
    cor = {1: "ff0000ff", 2: "ff00a5ff", 3: "ff00ffff"}
    kml = ['<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Alvos para drone, Chapecó, 04/11/2026</name>']
    with open(DEST / "alvos_drone.csv", "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f, delimiter=";")
        wr.writerow(["alvo", "prioridade", "latitude", "longitude", "area_ha", "arvores_na_mancha_ha", "arvores_ate_150m_ha", "dNDVI_medio", "km_a_oeste_do_aeroporto", "km_ao_norte_da_reta"])
        for k, a in enumerate(alvos, 1):
            lo, la = I.transform(a["x"], a["y"])
            n = f"T{k:02d}"
            wr.writerow([n, a["pri"], f"{la:.6f}", f"{lo:.6f}"] + [f"{a[c]:.2f}" for c in ("ha", "arv", "arv_viz", "dn", "o", "d")])
            desc = f"Prioridade {a['pri']}; {a['ha']:.1f} ha; árvores perenes na mancha: {a['arv']:.1f} ha; ΔNDVI {a['dn']:.2f}; centro {la:.6f}, {lo:.6f}"
            anel = " ".join(f"{p[0]:.6f},{p[1]:.6f},0" for p in a["geo"])
            kml.append(f'<Placemark><name>{n}</name><description>{desc}</description><Style><LineStyle><color>{cor[a["pri"]]}</color><width>2</width></LineStyle><PolyStyle><color>40{cor[a["pri"]][2:]}</color></PolyStyle></Style>'
                       f'<MultiGeometry><Point><coordinates>{lo:.6f},{la:.6f},0</coordinates></Point><Polygon><outerBoundaryIs><LinearRing><coordinates>{anel}</coordinates></LinearRing></outerBoundaryIs></Polygon></MultiGeometry></Placemark>')
    (DEST / "alvos_drone.kml").write_text("".join(kml) + "</Document></kml>", encoding="utf-8")
    print(len(alvos), "alvos;", {p: (sum(a["pri"] == p for a in alvos), round(sum(a["ha"] for a in alvos if a["pri"] == p))) for p in (1, 2, 3)}, "(n, ha) por prioridade")


if __name__ == "__main__":
    main()
