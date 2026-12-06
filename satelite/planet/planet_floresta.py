# -*- coding: utf-8 -*-
r"""Usa a cena PlanetScope de 27/10/2026 (antes do evento) para separar mata de lavoura e testa
se a perda de NDVI do Sentinel-2 (20/10 → 12/11) na faixa de dano caiu sobre mata.

Colheita e preparo do solo derrubam o NDVI de lavouras, mas não o de mata. Se a faixa tem perda
em mata muito acima do fundo, a explicação agrícola fica descartada.
Requer rasterio (mesmo venv do sentinel2_rastro.py). Saídas em satelite/figuras/sentinel2/planet/:
  floresta_faixa.csv   fração de pixels com ΔNDVI < −0,15, em mata e fora dela, por faixa paralela à trilha
  floresta_faixa.png   NDVI Planet de 27/10, máscara de mata e ΔNDVI do Sentinel-2 só em mata
"""
import csv
import glob
import math
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import sentinel2_rastro as s2  # noqa: E402

SAIDA = AQUI.parent / "figuras" / "sentinel2" / "planet"
LIMIAR_MATA = 0.80   # NDVI PlanetScope de 27/10 acima disso = copa densa
DEPOIS = "2026-11-12"


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    srs = sorted(glob.glob(str(AQUI / "*" / "PSScene" / "*_AnalyticMS_SR_clip.tif")))
    transf, w, h, lim = s2.grade()

    def para_grade(caminho, banda, nearest=False):
        out = np.full((h, w), np.nan, "f4")
        with rasterio.open(caminho) as src:
            arr = src.read(banda).astype("f4")
            arr[arr == 0] = np.nan if not nearest else 0
            reproject(arr, out, src_transform=src.transform, src_crs=src.crs, dst_transform=transf, dst_crs=s2.CRS_UTM,
                      src_nodata=np.nan if not nearest else None, dst_nodata=np.nan,
                      resampling=Resampling.nearest if nearest else Resampling.average)
        return out

    ndvi_pl = np.full((h, w), np.nan, "f4")
    for sr in srs:  # mosaico das cenas vizinhas da mesma passagem; a primeira com valor válido vence
        udm = sr.replace("_AnalyticMS_SR_clip.tif", "_udm2_clip.tif")
        print("Planet:", pathlib.Path(sr).name, flush=True)
        red, nir = para_grade(sr, 3), para_grade(sr, 4)   # PSScene 4 bandas: B, G, R, NIR
        claro = para_grade(udm, 1, nearest=True) == 1      # UDM2 banda 1: claro
        nd = np.where(claro, (nir - red) / (nir + red), np.nan)
        ndvi_pl = np.where(np.isnan(ndvi_pl), nd, ndvi_pl)
    mata = ndvi_pl >= LIMIAR_MATA

    dados = {}
    for k, d in (("antes", s2.DATAS["antes"]), ("depois", DEPOIS)):
        feats = s2.itens(d)
        dados[k] = {b: s2.ler(feats, b, transf, w, h, lim, nearest=(b == "scl")) for b in ("red", "nir", "scl")}
    ndvi = {k: (v["nir"] - v["red"]) / (v["nir"] + v["red"]) for k, v in dados.items()}
    limpo = np.isin(dados["antes"]["scl"], (4, 5, 6, 7)) & np.isin(dados["depois"]["scl"], (4, 5, 6, 7))
    dnd = np.where(limpo, ndvi["depois"] - ndvi["antes"], np.nan)

    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    tlon = [s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA]
    tlat = [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA]
    tx, ty = tr.transform(tlon, tlat)
    ax_, ay_ = tr.transform(*s2.AERO)
    b = np.polyfit(tx, ty, 1)
    xx = lim[0] + (np.arange(w) + .5) * s2.RES
    yy = lim[3] - (np.arange(h) + .5) * s2.RES
    X, Y = np.meshgrid(xx, yy)
    dist = (Y - np.polyval(b, X)) / math.hypot(1, b[0]) / 1000.0
    xk = (X - ax_) / 1000.0
    a, z = (float(v) for v in (sys.argv[1:3] if len(sys.argv) > 2 else (-8, -1)))  # trecho, km a leste do aeroporto
    print(f"trecho de {a} a {z} km a leste do aeroporto", flush=True)
    oeste = (xk >= a) & (xk <= z) & np.isfinite(dnd) & np.isfinite(ndvi_pl)

    linhas = []
    with open(SAIDA / "floresta_faixa.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["dist_km", "n_mata", "frac_perda_mata", "n_nao_mata", "frac_perda_nao_mata"])
        for d0 in np.arange(-3, 4, 0.25):
            m = oeste & (dist >= d0) & (dist < d0 + .25)
            fm = m & mata
            fn = m & ~mata
            row = [round(d0 + .125, 3), int(fm.sum()), round(float(np.mean(dnd[fm] < -.15)), 4) if fm.sum() else "",
                   int(fn.sum()), round(float(np.mean(dnd[fn] < -.15)), 4) if fn.sum() else ""]
            wr.writerow(row)
            linhas.append(row)
    for r in linhas:
        print(*r, sep="\t")
    faixa = oeste & (dist >= .5) & (dist < 1.25)
    fundo = oeste & (((dist >= -3) & (dist < -.5)) | ((dist >= 2) & (dist < 4)))
    for nome, m in (("faixa 0,5–1,25 km N", faixa), ("fundo", fundo)):
        print(f"{nome}: mata {int((m & mata).sum())} px, perda {np.mean(dnd[m & mata] < -.15):.3f} | "
              f"não mata {int((m & ~mata).sum())} px, perda {np.mean(dnd[m & ~mata] < -.15):.3f}", flush=True)

    ext = (lim[0], lim[2], lim[1], lim[3])
    y0 = np.polyval(b, ax_)
    fig, eixos = plt.subplots(3, 1, figsize=(12, 13), constrained_layout=True)
    paineis = ((ndvi_pl, "NDVI PlanetScope 27/10/2026 (antes)", "YlGn", 0.2, 0.95),
               (np.where(np.isfinite(ndvi_pl), mata.astype("f4"), np.nan), f"Mata: NDVI ≥ {LIMIAR_MATA}", "Greens", 0, 1.3),
               (np.where(mata, dnd, np.nan), f"ΔNDVI Sentinel-2 ({DEPOIS} − {s2.DATAS['antes']}) só em mata", "RdBu", -.3, .3))
    for ax, (img, tit, cm, a, z) in zip(eixos, paineis):
        im = ax.imshow(img, extent=ext, origin="upper", cmap=cm, vmin=a, vmax=z)
        ax.plot([lim[0], lim[2]], np.polyval(b, [lim[0], lim[2]]), "--", color="#be123c", lw=1)
        ax.plot(ax_, ay_, "*", color="yellow", mec="black", ms=13)
        ax.set_xlim(ax_ - 8000, ax_ + 1500); ax.set_ylim(y0 - 1500, y0 + 3000)
        ax.set_xticks(ax_ + np.arange(-8, 2) * 1000); ax.set_xticklabels([str(k) for k in range(-8, 2)])
        ax.set_yticks(y0 + np.arange(-1, 4) * 1000); ax.set_yticklabels([f"{k:+d}" for k in range(-1, 4)])
        ax.set_title(tit, fontweight="bold")
        fig.colorbar(im, ax=ax, shrink=.8)
    eixos[-1].set_xlabel("km a leste do aeroporto")
    eixos[1].set_ylabel("km ao norte da reta do radar")
    fig.savefig(SAIDA / "floresta_faixa.png", dpi=130)
    plt.close(fig)
    figura_artigo(ndvi_pl, mata, dnd, linhas, ext, b, ax_, ay_, y0, lim)
    kmz(dnd, mata, transf, w, h, b, tx, lim)
    print("saídas em", SAIDA)


def kmz(dnd, mata, transf, w, h, b, tx, lim):
    """KMZ para o Google Earth: perda de NDVI em mata, ΔNDVI do Sentinel-2, trilha do radar e bordas da faixa.
    Fica em satelite/planet/ (fora do Git), porque a máscara de mata deriva do PlanetScope."""
    import io
    import zipfile
    from matplotlib import cm as mcm
    from pyproj import Transformer
    from rasterio.warp import calculate_default_transform
    dst_t, dw, dh = calculate_default_transform(s2.CRS_UTM, "EPSG:4326", w, h, *lim)

    def geo(arr, nearest=False):
        out = np.full((dh, dw), np.nan, "f4")
        reproject(arr.astype("f4"), out, src_transform=transf, src_crs=s2.CRS_UTM, dst_transform=dst_t, dst_crs="EPSG:4326",
                  src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.nearest)
        return out
    d = geo(dnd)
    perda = geo(np.where(np.isfinite(dnd), (mata & (dnd < -.15)).astype("f4"), np.nan))
    camadas = {}
    rgba = np.zeros((dh, dw, 4), "u1")
    rgba[perda == 1] = (220, 20, 60, 255)
    camadas["perda_mata.png"] = ("Mata (NDVI PlanetScope ≥ 0,80) com ΔNDVI < −0,15", rgba)
    rgba = (mcm.RdBu((np.clip(d, -.3, .3) + .3) / .6) * 255).astype("u1")
    rgba[..., 3] = np.where(np.isfinite(d), 170, 0)
    camadas["dndvi.png"] = (f"ΔNDVI Sentinel-2 ({DEPOIS} − {s2.DATAS['antes']}), −0,3 a +0,3", rgba)
    oeste, norte = dst_t.c, dst_t.f
    leste, sul = oeste + dw * dst_t.a, norte + dh * dst_t.e
    inv = Transformer.from_crs(s2.CRS_UTM, "EPSG:4326", always_xy=True)
    xs = np.linspace(lim[0], lim[2], 50)
    k = math.hypot(1, b[0])

    def linha(nome, desloc_km, cor, larg=2):
        lo, la = inv.transform(xs, np.polyval(b, xs) + desloc_km * 1000 * k)
        coords = " ".join(f"{x:.6f},{y:.6f},0" for x, y in zip(lo, la))
        return (f"<Placemark><name>{nome}</name><Style><LineStyle><color>{cor}</color><width>{larg}</width></LineStyle></Style>"
                f"<LineString><tessellate>1</tessellate><coordinates>{coords}</coordinates></LineString></Placemark>")
    pts = "".join(f"<Placemark><name>Núcleo do radar {hh} UTC</name><Point><coordinates>{s2.RAD[0] + x / s2.KX:.6f},"
                  f"{s2.RAD[1] + y / s2.KY:.6f},0</coordinates></Point></Placemark>" for hh, x, y in s2.TRILHA)
    from xml.sax.saxutils import escape
    sob = "".join(f"<GroundOverlay><name>{escape(t)}</name><Icon><href>{n}</href></Icon><LatLonBox><north>{norte}</north><south>{sul}</south>"
                  f"<east>{leste}</east><west>{oeste}</west></LatLonBox></GroundOverlay>" for n, (t, _) in camadas.items())
    kml = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           "<name>Chapecó 04/11/2026: faixa de dano (Sentinel-2 e PlanetScope)</name>" + sob +
           linha("Reta da trilha do radar", 0, "ff3c14dc", 3) + linha("Faixa: 0,4 km ao norte da reta", .4, "ff00ffff") +
           linha("Faixa: 1,2 km ao norte da reta", 1.2, "ff00ffff") + pts +
           f"<Placemark><name>Aeroporto</name><Point><coordinates>{s2.AERO[0]},{s2.AERO[1]},0</coordinates></Point></Placemark>"
           "</Document></kml>")
    with zipfile.ZipFile(AQUI / "faixa_dano.kmz", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", kml)
        for n, (_, img) in camadas.items():
            buf = io.BytesIO()
            plt.imsave(buf, img, format="png")
            z.writestr(n, buf.getvalue())
    print("KMZ:", AQUI / "faixa_dano.kmz", flush=True)


TXT = {
    "pt": dict(a="(a) NDVI PlanetScope, 27/10/2026 (antes)", b="(b) ΔNDVI Sentinel-2 só em mata (NDVI ≥ 0,80), ",
               c="(c) Perfil transversal à trilha, de 8 a 1 km a oeste do aeroporto", mata="Mata", nm="Lavoura e outros",
               yl="km ao norte da reta do radar", xl="km a leste do aeroporto",
               dl="Distância à reta da trilha do radar (km, + = norte)", fl="% de pixels com ΔNDVI < −0,15",
               reta="Reta da trilha do radar", aero="Aeroporto"),
    "en": dict(a="(a) PlanetScope NDVI, 27 Oct 2026 (before)", b="(b) Sentinel-2 ΔNDVI in forest only (NDVI ≥ 0.80), ",
               c="(c) Profile across the track, 8 to 1 km west of the airport", mata="Forest", nm="Cropland and other",
               yl="km north of the radar track line", xl="km east of the airport",
               dl="Distance from the radar track line (km, + = north)", fl="% of pixels with ΔNDVI < −0.15",
               reta="Radar track line", aero="Airport"),
}


def figura_artigo(ndvi_pl, mata, dnd, linhas, ext, b, ax_, ay_, y0, lim):
    """Figura do artigo (17,2 cm, 300 dpi): NDVI Planet, ΔNDVI do Sentinel-2 em mata e perfil mata × não mata."""
    xr = np.array([lim[0], lim[2]])
    plt.rcParams.update({"font.size": 8})
    for lg, t in TXT.items():
        fig = plt.figure(figsize=(17.2 / 2.54, 17.2 / 2.54 * 0.92), constrained_layout=True)
        gs = fig.add_gridspec(3, 1, height_ratios=[1, 1, .85])
        for i, (img, cm, a, z, tit) in enumerate(((ndvi_pl, "YlGn", .2, .95, t["a"]),
                                                  (np.where(mata, dnd, np.nan), "RdBu", -.3, .3,
                                                   t["b"] + DEPOIS + " − " + s2.DATAS["antes"]))):
            ax = fig.add_subplot(gs[i])
            im = ax.imshow(img, extent=ext, origin="upper", cmap=cm, vmin=a, vmax=z)
            cax = ax.inset_axes([0.005, 1.02, 0.25, 0.05])
            fig.colorbar(im, cax=cax, orientation="horizontal")
            cax.tick_params(labelsize=6, top=True, labeltop=True, bottom=False, labelbottom=False)
            ax.set_title(tit, fontsize=8, loc="right", fontweight="bold")
            ax.plot(xr, np.polyval(b, xr), "--", color="#be123c", lw=.9, label=t["reta"])
            ax.plot(ax_, ay_, "*", color="yellow", mec="black", ms=9, label=t["aero"])
            ax.set_xlim(ax_ - 8000, ax_ + 1500); ax.set_ylim(y0 - 1500, y0 + 2500)
            ax.set_xticks(ax_ + np.arange(-8, 2) * 1000); ax.set_xticklabels([str(k) for k in range(-8, 2)] if i == 1 else [])
            ax.set_yticks(y0 + np.arange(-1, 3) * 1000); ax.set_yticklabels([f"{k:+d}" for k in range(-1, 3)])
            ax.set_ylabel(t["yl"], fontsize=7)
            if i == 1:
                ax.set_xlabel(t["xl"])
            if i == 0:
                ax.legend(loc="lower right", fontsize=7, framealpha=.85)
        ax = fig.add_subplot(gs[2])
        d = [r[0] for r in linhas]
        for col, nome, cor in ((2, t["mata"], "#166534"), (4, t["nm"], "#b45309")):
            ax.plot(d, [100 * r[col] if r[col] != "" else np.nan for r in linhas], "-o", ms=2.5, lw=1.3, color=cor, label=nome)
        ax.axvline(0, color="#be123c", ls="--", lw=.9)
        ax.set_xlim(-3, 4); ax.set_xlabel(t["dl"]); ax.set_ylabel(t["fl"])
        ax.set_title(t["c"], fontsize=8, loc="left", fontweight="bold")
        ax.legend(fontsize=7); ax.grid(alpha=.3)
        fig.savefig(SAIDA / f"planet_figura_artigo_{lg}.png", dpi=300)
        plt.close(fig)
    plt.rcdefaults()


if __name__ == "__main__":
    main()
