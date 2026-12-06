# -*- coding: utf-8 -*-
r"""Procura o rastro de danos de 04/11/2026 em Chapecó nas imagens Sentinel-2 L2A (10 m).

Compara a cena de 20/10/2026 (antes) com a de 09/11/2026 (depois; anterior ao vendaval de 20/11).
Dados públicos: catálogo STAC Earth Search (Element84), COGs em sentinel-cogs (AWS), sem autenticação.
Saídas em satelite/figuras/sentinel2/:
  s2_rgb_antes_depois.png  cor verdadeira antes/depois, com a trilha do radar e o aeroporto
  s2_dndvi.png             diferença de NDVI (depois − antes), só pixels sem nuvem/sombra (SCL)
  s2_dndvi_perfil.csv      queda média de NDVI em faixas paralelas à trilha do radar
Requer rasterio (não está no ambiente py312; usar um venv com rasterio, numpy, matplotlib, pyproj).
"""
import csv
import sys
import json
import math
import pathlib
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

AQUI = pathlib.Path(__file__).resolve().parent
SAIDA = AQUI / "figuras" / "sentinel2"
STAC = "https://earth-search.aws.element84.com/v1"
BBOX = (-52.82, -27.26, -52.48, -27.03)  # lon/lat
DATAS = {"antes": "2026-10-20", "depois": "2026-11-09"}  # mesma órbita (13:40 UTC); a de 10/11 só cobre a borda oeste
RAD = (-52.60374, -27.04879)
AERO = (-52.6496, -27.1338)
KX, KY = 111.32 * math.cos(math.radians(RAD[1])), 111.132
TRILHA = [("13:24", -15.5, -10.1), ("13:30", -4.51, -9.55), ("13:36", 8.7, -10.2)]  # km do radar
RES = 10.0
CRS_UTM = "EPSG:32722"


def itens(data):
    q = {"collections": ["sentinel-2-l2a"], "bbox": list(BBOX), "datetime": f"{data}T00:00:00Z/{data}T23:59:59Z", "limit": 20}
    r = urllib.request.Request(STAC + "/search", json.dumps(q).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))["features"]


def grade():
    tr = Transformer.from_crs("EPSG:4326", CRS_UTM, always_xy=True)
    xs, ys = tr.transform([BBOX[0], BBOX[2], BBOX[0], BBOX[2]], [BBOX[1], BBOX[1], BBOX[3], BBOX[3]])
    x0, x1 = math.floor(min(xs) / RES) * RES, math.ceil(max(xs) / RES) * RES
    y0, y1 = math.floor(min(ys) / RES) * RES, math.ceil(max(ys) / RES) * RES
    w, h = int((x1 - x0) / RES), int((y1 - y0) / RES)
    return rasterio.transform.from_origin(x0, y1, RES, RES), w, h, (x0, y0, x1, y1)


def ler(feats, banda, transf, w, h, limites, nearest=False):
    """Mosaico das cenas do dia (tiles CR e CQ) na grade comum; o primeiro valor válido vence."""
    out = np.full((h, w), np.nan, "f4")
    for f in feats:
        with rasterio.open(f["assets"][banda]["href"]) as src:
            win = from_bounds(*rasterio.warp.transform_bounds(CRS_UTM, src.crs, *limites), transform=src.transform).round_offsets().round_lengths()
            arr = src.read(1, window=win, boundless=True, fill_value=0).astype("f4")
            arr[arr == 0] = np.nan
            tmp = np.full((h, w), np.nan, "f4")
            reproject(arr, tmp, src_transform=src.window_transform(win), src_crs=src.crs, dst_transform=transf, dst_crs=CRS_UTM,
                      src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.nearest if nearest else Resampling.bilinear)
            out = np.where(np.isnan(out), tmp, out)
    return out


def main():
    global SAIDA
    if len(sys.argv) > 1:  # outra data de "depois", para testar se a faixa persiste
        DATAS["depois"] = sys.argv[1]
        SAIDA = SAIDA / sys.argv[1]
    SAIDA.mkdir(parents=True, exist_ok=True)
    transf, w, h, lim = grade()
    tr = Transformer.from_crs("EPSG:4326", CRS_UTM, always_xy=True)
    dados = {}
    for k, d in DATAS.items():
        feats = itens(d)
        print(k, d, [f["id"] for f in feats], flush=True)
        dados[k] = {b: ler(feats, b, transf, w, h, lim, nearest=(b == "scl")) for b in ("red", "green", "blue", "nir", "scl")}
    ndvi = {k: (v["nir"] - v["red"]) / (v["nir"] + v["red"]) for k, v in dados.items()}
    limpo = np.ones((h, w), bool)
    for v in dados.values():
        limpo &= np.isin(v["scl"], (4, 5, 6, 7))  # vegetação, solo, água, não classificado
    dnd = np.where(limpo, ndvi["depois"] - ndvi["antes"], np.nan)
    ext = (lim[0], lim[2], lim[1], lim[3])

    # trilha do radar e aeroporto em UTM
    tlon = [RAD[0] + x / KX for _, x, _ in TRILHA]
    tlat = [RAD[1] + y / KY for _, _, y in TRILHA]
    tx, ty = tr.transform(tlon, tlat)
    ax_, ay_ = tr.transform(*AERO)
    b = np.polyfit(tx, ty, 1)
    xr = np.array([lim[0], lim[2]])

    def enfeitar(ax):
        ax.plot(xr, np.polyval(b, xr), "--", color="#be123c", lw=1.2, label="Reta da trilha do radar")
        ax.plot(tx, ty, "o", color="#be123c", ms=5)
        for (hh, _, _), x, y in zip(TRILHA, tx, ty):
            ax.annotate(hh, (x, y), xytext=(3, 4), textcoords="offset points", color="#be123c", fontsize=8)
        ax.plot(ax_, ay_, "*", color="yellow", mec="black", ms=13, label="Aeroporto")
        ax.set_xlim(lim[0], lim[2]); ax.set_ylim(lim[1], lim[3])
        ax.set_xticks([]); ax.set_yticks([])

    def rgb(v):
        m = np.dstack([v["red"], v["green"], v["blue"]]) / 10000.0
        return np.clip(m / 0.18, 0, 1) ** 0.8

    fig, eixos = plt.subplots(1, 2, figsize=(17, 6.6), constrained_layout=True)
    for ax, k in zip(eixos, DATAS):
        ax.imshow(rgb(dados[k]), extent=ext, origin="upper")
        enfeitar(ax)
        ax.set_title(f"Sentinel-2, {DATAS[k]} ({k})", fontweight="bold")
    eixos[0].legend(loc="lower left", fontsize=8)
    fig.savefig(SAIDA / "s2_rgb_antes_depois.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 7), constrained_layout=True)
    im = ax.imshow(dnd, extent=ext, origin="upper", cmap="RdBu", vmin=-0.3, vmax=0.3)
    enfeitar(ax)
    ax.legend(loc="lower left", fontsize=8)
    fig.colorbar(im, ax=ax, shrink=.8, label=f"ΔNDVI ({DATAS['depois']} − {DATAS['antes']})")
    ax.set_title(f"Queda de NDVI entre {DATAS['antes']} e {DATAS['depois']} (vermelho = perda de vegetação). Branco: nuvem ou sombra.", fontweight="bold")
    fig.savefig(SAIDA / "s2_dndvi.png", dpi=150)
    plt.close(fig)

    # perfil transversal: distância perpendicular à reta da trilha (+ = norte)
    xx = lim[0] + (np.arange(w) + .5) * RES
    yy = lim[3] - (np.arange(h) + .5) * RES
    X, Y = np.meshgrid(xx, yy)
    dist = (Y - np.polyval(b, X)) / math.hypot(1, b[0]) / 1000.0
    ao_longo = (X - tx[0]) / 1000.0
    seg = (ao_longo >= 0) & (X <= tx[-1])
    with open(SAIDA / "s2_dndvi_perfil.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dist_km_da_trilha", "n_pixels_limpos", "dndvi_medio", "frac_dndvi_menor_-0.15"])
        for d0 in np.arange(-8, 8, 0.5):
            m = seg & (dist >= d0) & (dist < d0 + .5) & np.isfinite(dnd)
            if m.sum():
                wr.writerow([round(d0 + .25, 2), int(m.sum()), round(float(np.mean(dnd[m])), 4), round(float(np.mean(dnd[m] < -.15)), 4)])
    # perfil fino (100 m) e perfil ao longo da faixa
    with open(SAIDA / "s2_dndvi_perfil_fino.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dist_km_da_trilha", "n", "dndvi_medio", "frac_menor_-0.15"])
        for d0 in np.arange(-3, 4, 0.1):
            m = (dist >= d0) & (dist < d0 + .1) & np.isfinite(dnd)
            if m.sum():
                wr.writerow([round(d0 + .05, 2), int(m.sum()), round(float(np.mean(dnd[m])), 4), round(float(np.mean(dnd[m] < -.15)), 4)])
    x_km = (X - ax_) / 1000.0  # + = leste do aeroporto
    with open(SAIDA / "s2_dndvi_ao_longo.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["km_leste_do_aeroporto", "faixa_0_a_2km_norte_frac", "controle_-6_a_-4km_frac", "lat_pico_km_da_reta"])
        for x0 in np.arange(np.floor(x_km.min()), np.ceil(x_km.max()), 1.0):
            col = (x_km >= x0) & (x_km < x0 + 1) & np.isfinite(dnd)
            f = col & (dist >= 0) & (dist < 2)
            c = col & (dist >= -6) & (dist < -4)
            if f.sum() > 500 and c.sum() > 500:
                bins = [(d, np.mean(dnd[col & (dist >= d) & (dist < d + .25)] < -.15)) for d in np.arange(-2, 3, .25) if (col & (dist >= d) & (dist < d + .25)).sum() > 100]
                wr.writerow([x0 + .5, round(float(np.mean(dnd[f] < -.15)), 3), round(float(np.mean(dnd[c] < -.15)), 3), round(max(bins, key=lambda t: t[1])[0] + .125, 2)])
    # zoom em três trechos da faixa
    rgbs = {k: rgb(v) for k, v in dados.items()}
    trechos = [(-14, -6), (-6, 2), (2, 10)]
    fig, eixos = plt.subplots(3, 3, figsize=(18, 12), constrained_layout=True)
    for lin, (a, z) in enumerate(trechos):
        xa, xz = ax_ + a * 1000, ax_ + z * 1000
        yc = np.polyval(b, (xa + xz) / 2)
        for col, (img, tit) in enumerate(((rgbs["antes"], "antes " + DATAS["antes"]), (rgbs["depois"], "depois " + DATAS["depois"]), (None, "ΔNDVI"))):
            ax = eixos[lin, col]
            if img is None:
                ax.imshow(dnd, extent=ext, origin="upper", cmap="RdBu", vmin=-.3, vmax=.3)
            else:
                ax.imshow(img, extent=ext, origin="upper")
            ax.plot(xr, np.polyval(b, xr), "--", color="#be123c", lw=1)
            ax.plot(ax_, ay_, "*", color="yellow", mec="black", ms=12)
            ax.set_xlim(xa, xz); ax.set_ylim(yc - 3000, yc + 3500)
            ax.set_xticks(np.arange(xa, xz + 1, 2000)); ax.set_xticklabels([f"{int(a + 2 * i)}" for i in range(len(np.arange(xa, xz + 1, 2000)))], fontsize=7)
            ax.set_yticks([]); ax.set_title(f"{tit}: {a} a {z} km do aeroporto (O−/L+)", fontsize=10)
    fig.suptitle("Faixa de 6,5 km centrada na reta da trilha do radar (tracejado). Eixo x: km a leste do aeroporto.", fontweight="bold")
    fig.savefig(SAIDA / "s2_zoom_faixa.png", dpi=130)
    plt.close(fig)
    # detalhe a oeste do aeroporto em falsa cor (NIR, vermelho, verde): mata danificada perde brilho no NIR
    def falsa(v):
        m = np.dstack([v["nir"] / 0.45, v["red"] / 0.15, v["green"] / 0.15]) / 10000.0
        return np.clip(m, 0, 1)
    xa, xz, ya, yz = ax_ - 8000, ax_ + 1500, np.polyval(b, ax_) - 1500, np.polyval(b, ax_) + 3000
    fig, eixos = plt.subplots(3, 1, figsize=(13, 15), constrained_layout=True)
    for ax, (img, tit) in zip(eixos, ((falsa(dados["antes"]), f"Falsa cor (NIR-R-G), {DATAS['antes']}"), (falsa(dados["depois"]), f"Falsa cor (NIR-R-G), {DATAS['depois']}"), (None, f"ΔNDVI ({DATAS['depois']} − {DATAS['antes']})"))):
        if img is None:
            ax.imshow(dnd, extent=ext, origin="upper", cmap="RdBu", vmin=-.3, vmax=.3)
        else:
            ax.imshow(img, extent=ext, origin="upper")
        ax.plot(xr, np.polyval(b, xr), "--", color="yellow" if img is not None else "#be123c", lw=1)
        ax.plot(ax_, ay_, "*", color="yellow", mec="black", ms=14)
        ax.set_xlim(xa, xz); ax.set_ylim(ya, yz)
        tk = np.arange(-8, 2, 1)
        ax.set_xticks(ax_ + tk * 1000); ax.set_xticklabels([str(t) for t in tk])
        ax.set_yticks(np.polyval(b, ax_) + np.arange(-1, 4) * 1000); ax.set_yticklabels([f"{t:+d}" for t in range(-1, 4)])
        ax.set_ylabel("km ao norte da reta do radar"); ax.set_title(tit, fontweight="bold")
    eixos[-1].set_xlabel("km a leste do aeroporto")
    fig.savefig(SAIDA / "s2_detalhe_oeste_aeroporto.png", dpi=130)
    plt.close(fig)
    figura_artigo(dados, dnd, ext, xr, b, ax_, ay_)
    print("limpos", round(float(limpo.mean()), 3), "| ΔNDVI mediana", round(float(np.nanmedian(dnd)), 3),
          "| frac < -0.15", round(float(np.nanmean(dnd < -.15)), 4), flush=True)
    print("saídas em", SAIDA)


TXT = {
    "pt": dict(a="(a) Falsa cor (NIR-R-G), ", b="(b) Falsa cor (NIR-R-G), ", c="(c) ΔNDVI, ", d="(d) Perfil transversal à trilha",
               yl="km ao norte da reta do radar", xl="km a leste do aeroporto", dl="Distância à reta da trilha do radar (km, + = norte)",
               fl="% de pixels com ΔNDVI < −0,15", reta="Reta da trilha do radar", aero="Aeroporto"),
    "en": dict(a="(a) False colour (NIR-R-G), ", b="(b) False colour (NIR-R-G), ", c="(c) ΔNDVI, ", d="(d) Profile across the track",
               yl="km north of the radar track line", xl="km east of the airport", dl="Distance from the radar track line (km, + = north)",
               fl="% of pixels with ΔNDVI < −0.15", reta="Radar track line", aero="Airport"),
}


def figura_artigo(dados, dnd, ext, xr, b, ax_, ay_):
    """Figura do artigo (17,2 cm, 300 dpi): falsa cor antes/depois, ΔNDVI e perfis transversais das duas datas de depois."""
    def falsa(v):
        return np.clip(np.dstack([v["nir"] / 0.45, v["red"] / 0.15, v["green"] / 0.15]) / 10000.0, 0, 1)
    perfis = {}
    for p in sorted((AQUI / "figuras" / "sentinel2").rglob("s2_dndvi_perfil_fino.csv")):
        d = p.parent.name if p.parent.name.startswith("20") else "2026-11-09"
        with open(p, encoding="utf-8") as fh:
            r = list(csv.DictReader(fh))
        perfis[d] = ([float(x["dist_km_da_trilha"]) for x in r], [100 * float(x["frac_menor_-0.15"]) for x in r])
    y0 = np.polyval(b, ax_)
    xa, xz, ya, yz = ax_ - 8000, ax_ + 1500, y0 - 1500, y0 + 2500
    plt.rcParams.update({"font.size": 8})
    for lg, t in TXT.items():
        fig = plt.figure(figsize=(17.2 / 2.54, 17.2 / 2.54 * 1.02), constrained_layout=True)
        gs = fig.add_gridspec(4, 1, height_ratios=[1, 1, 1, .9])
        for i, (img, tit) in enumerate(((falsa(dados["antes"]), t["a"] + DATAS["antes"]), (falsa(dados["depois"]), t["b"] + DATAS["depois"]),
                                        (None, t["c"] + DATAS["depois"] + " − " + DATAS["antes"]))):
            ax = fig.add_subplot(gs[i])
            if img is None:
                im = ax.imshow(dnd, extent=ext, origin="upper", cmap="RdBu", vmin=-.3, vmax=.3)
                cax = ax.inset_axes([0.005, 1.02, 0.25, 0.05])
                fig.colorbar(im, cax=cax, orientation="horizontal")
                cax.tick_params(labelsize=6, top=True, labeltop=True, bottom=False, labelbottom=False)
                ax.set_title(tit, fontsize=8, loc="right", fontweight="bold")
                tit = ""
            else:
                ax.imshow(img, extent=ext, origin="upper")
            ax.plot(xr, np.polyval(b, xr), "--", color="yellow" if img is not None else "#be123c", lw=.9, label=t["reta"])
            ax.plot(ax_, ay_, "*", color="yellow", mec="black", ms=9, label=t["aero"])
            ax.set_xlim(xa, xz); ax.set_ylim(ya, yz)
            ax.set_xticks(ax_ + np.arange(-8, 2) * 1000); ax.set_xticklabels([str(k) for k in range(-8, 2)] if i == 2 else [])
            ax.set_yticks(y0 + np.arange(-1, 3) * 1000); ax.set_yticklabels([f"{k:+d}" for k in range(-1, 3)])
            ax.set_title(tit, fontsize=8, loc="left", fontweight="bold")
            if i == 1:
                ax.set_ylabel(t["yl"])
            if i == 2:
                ax.set_xlabel(t["xl"])
            if i == 0:
                ax.legend(loc="lower right", fontsize=7, framealpha=.85)
        ax = fig.add_subplot(gs[3])
        for d, (x, y) in perfis.items():
            ax.plot(x, y, lw=1.3, label=d)
        ax.axvline(0, color="#be123c", ls="--", lw=.9)
        ax.set_xlim(-3, 4); ax.set_xlabel(t["dl"]); ax.set_ylabel(t["fl"])
        ax.set_title(t["d"], fontsize=8, loc="left", fontweight="bold")
        ax.legend(fontsize=7); ax.grid(alpha=.3)
        fig.savefig(SAIDA / f"s2_figura_artigo_{lg}.png", dpi=300)
        plt.close(fig)
    plt.rcdefaults()


if __name__ == "__main__":
    main()
