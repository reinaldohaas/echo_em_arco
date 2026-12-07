# -*- coding: utf-8 -*-
r"""Figuras 8, 9 e 10 do artigo, no tamanho final (17,2 cm, 400 dpi, letras de 7 a 8 pt), em português e inglês.

Figura 8: Sentinel-2 antes e depois, ΔNDVI e perfil transversal (perfis de satelite/sentinel2_rastro.py).
Figura 9: NDVI PlanetScope, ΔNDVI na vegetação densa (NDVI >= 0,80) e perfis (satelite/planet/planet_floresta.py), com as
          árvores perenes: NDVI >= 0,70 no Sentinel-2 em todas as datas sem nuvem, de janeiro a 20 de outubro de 2026.
Figura 10: três datas em falsa-cor (recortes de assets/, de sentinel2_web.py e planet_web.py).
As bandas lidas da rede ficam em satelite/dados_s2/ (fora do Git). Requer rasterio. Uso: figuras_satelite.py [8 9 10]
Saída numérica das árvores perenes: satelite/figuras/sentinel2/arvores_perenes.txt
"""
import csv
import glob
import math
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402
from PIL import Image  # noqa: E402
from pyproj import Transformer  # noqa: E402
from rasterio.warp import Resampling, reproject  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "satelite")]
import faixa  # noqa: E402
import sentinel2_rastro as s2  # noqa: E402

S2F = RAIZ / "satelite" / "figuras" / "sentinel2"
CACHE = RAIZ / "satelite" / "dados_s2"
LARG = 6.77
ANTES, NOVE, DEPOIS = "2026-10-20", "2026-11-09", "2026-11-12"
MENSAIS = ["2026-01-26", "2026-02-05", "2026-03-27", "2026-04-11", "2026-05-11", "2026-06-25", "2026-07-15", "2026-08-01", "2026-09-08"]
MES = {"10": "Oct", "11": "Nov"}
RETA, BR = "#be123c", dict(boxstyle="round,pad=.15", fc="white", ec="none", alpha=.85)
s2.BBOX = (-52.75, -27.19, -52.630, -27.08)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": .6})


def data(d, pt):
    a, m, x = d.split("-")
    return f"{x}/{m}/{a}" if pt else f"{int(x)} {MES[m]} {a}"


def num(pt, c=1):
    return lambda v, _: f"{v:.{c}f}".replace("-", "−").replace(".", "," if pt else ".")


def banda(dk):
    d, k = dk
    arq = CACHE / f"{d}_{k}.npy"
    transf, w, h, lim = s2.grade()
    for tent in range(8):
        if arq.exists():
            break
        try:
            np.save(arq, s2.ler(s2.itens(d), k, transf, w, h, lim, nearest=k == "scl"))
            print(d, k, flush=True)
        except (OSError, rasterio.errors.RasterioIOError):
            if tent == 7:
                raise
    return np.load(arq)


def baixar(pares):
    CACHE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(banda, pares))


def ndvi(d):
    r, n, c = (banda((d, k)) for k in ("red", "nir", "scl"))
    return np.where(np.isin(c, (4, 5, 6, 7)), (n - r) / (n + r), np.nan)


def geo():
    transf, w, h, lim = s2.grade()
    T = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    tx, ty = T.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    b = np.polyfit(tx, ty, 1)
    ax, ay = T.transform(*s2.AERO)
    X, Y = np.meshgrid(lim[0] + (np.arange(w) + .5) * 10, lim[3] - (np.arange(h) + .5) * 10)
    return dict(transf=transf, w=w, h=h, lim=lim, b=b, ax=ax, ay=ay, D=(Y - np.polyval(b, X)) / math.hypot(1, b[0]) / 1000, L=(X - ax) / 1000)


def mapa(ax, g, img, pt, ultimo, linha=RETA, **k):
    l, y0 = g["lim"], np.polyval(g["b"], g["ax"])
    im = ax.imshow(img, extent=(l[0], l[2], l[1], l[3]), origin="upper", **k)
    xr = np.array([l[0], l[2]])
    ax.plot(xr, np.polyval(g["b"], xr), "--", color=linha, lw=1, label="Reta da trilha do radar" if pt else "Radar track line")
    faixa.desenhar(ax, lambda x, y: (g["ax"] + (x - faixa.XA) * 1000, np.polyval(g["b"], g["ax"] + (x - faixa.XA) * 1000) + (y - faixa.reta(x)) * 1000), leste=3, lw=1.1, z=3)
    ax.plot([], [], color=faixa.COR, lw=1.1, path_effects=faixa.CASCA, label=faixa.rotulo(pt))
    ax.plot([], [], color=faixa.COR, lw=1.1, ls=(0, (3.5, 2.2)), path_effects=faixa.CASCA, label=faixa.rotulo_leste(pt))
    ax.plot(g["ax"], g["ay"], "*", color="yellow", mec="black", mew=.6, ms=9, zorder=5, label="Aeroporto" if pt else "Airport")
    ax.set(xlim=(g["ax"] - 8000, g["ax"] + 1500), ylim=(y0 - 1000, y0 + 2300))
    ax.set_xticks(g["ax"] + np.arange(-8, 2) * 1000, [f"{v}".replace("-", "−") for v in range(-8, 2)] if ultimo else [])
    ax.set_yticks(y0 + np.arange(-1, 3) * 1000, ["−1", "0", "1", "2"])
    if ultimo:
        ax.set_xlabel("km a leste do aeroporto" if pt else "km east of the airport")
    return im


def perfil_eixo(ax, pt, tit):
    ax.axvline(0, color=RETA, ls="--", lw=.9)
    faixa.perfil(ax)
    ax.set(xlim=(-3, 4), ylim=(0, None))
    ax.xaxis.set_major_formatter(num(pt, 0))
    ax.set_xlabel("Distância à reta da trilha do radar (km, positiva ao norte)" if pt else "Distance from the radar track line (km, positive to the north)")
    ax.set_ylabel("% de pixels com\nΔNDVI < −0,15" if pt else "% of pixels with\nΔNDVI < −0.15")
    ax.set_title(tit, loc="left", fontweight="bold")
    ax.grid(alpha=.3, lw=.5)
    ax.legend(fontsize=7, frameon=False)


def salvar(fig, pt, nome):
    d = RAIZ / "artigo" / ("figuras_pt" if pt else "figuras_en") / nome
    fig.savefig(d, dpi=400)
    plt.close(fig)
    print("[ok]", d, flush=True)


def fig8():
    baixar([(d, k) for d in (ANTES, DEPOIS) for k in ("red", "nir", "green", "scl")])
    g = geo()
    falsa = lambda d: np.nan_to_num(np.clip(np.dstack([banda((d, k)) / q / 1e4 for k, q in (("nir", .45), ("red", .15), ("green", .15))]), 0, 1))
    dn = ndvi(DEPOIS) - ndvi(ANTES)
    P = {}
    for d, p in ((NOVE, S2F / "s2_dndvi_perfil_fino.csv"), (DEPOIS, S2F / DEPOIS / "s2_dndvi_perfil_fino.csv")):
        r = list(csv.DictReader(open(p, encoding="utf-8")))
        P[d] = [float(x["dist_km_da_trilha"]) for x in r], [100 * float(x["frac_menor_-0.15"]) for x in r]
    for pt in (True, False):
        fig, ex = plt.subplots(4, 1, figsize=(LARG * .95, 8.6), constrained_layout=True, gridspec_kw=dict(height_ratios=[1, 1, 1, .72]))
        fc = "Falsa-cor" if pt else "False colour"
        mapa(ex[0], g, falsa(ANTES), pt, False, "white")
        mapa(ex[1], g, falsa(DEPOIS), pt, False, "white")
        im = mapa(ex[2], g, dn, pt, True, cmap="RdBu", vmin=-.3, vmax=.3)
        fig.colorbar(im, ax=ex[:3], shrink=.3, anchor=(0, 0), pad=.01, label="ΔNDVI", format=num(pt), ticks=[-.3, -.15, 0, .15, .3] if 0 else [-.3, -.2, -.1, 0, .1, .2, .3])
        for a, t in zip(ex, (f"(a) {fc}, {data(ANTES, pt)}", f"(b) {fc}, {data(DEPOIS, pt)}", f"(c) ΔNDVI, {data(DEPOIS, pt)} − {data(ANTES, pt)}")):
            a.set_title(t, loc="left", fontweight="bold")
        ex[1].set_ylabel("km ao norte da reta da trilha do radar" if pt else "km north of the radar track line")
        ex[2].legend(loc="lower left", ncol=2, fontsize=6.5, framealpha=.85)
        for d, c in ((NOVE, "#1f77b4"), (DEPOIS, "#d95f02")):
            ex[3].plot(*P[d], lw=1.3, color=c, label=data(d, pt))
        perfil_eixo(ex[3], pt, "(d) Perfil transversal à trilha, todo o recorte" if pt else "(d) Profile across the track, whole scene subset")
        salvar(fig, pt, "fig8_sentinel2.png")


def perenes(g, dn):
    """Perda de NDVI nas árvores perenes, de 8 a 1 km a oeste do aeroporto, em faixas de 0,25 km."""
    baixar([(d, k) for d in MENSAIS for k in ("red", "nir", "scl")])
    P = np.stack([ndvi(d) for d in MENSAIS + [ANTES]])
    n = np.isfinite(P).sum(0)
    out, L = {}, []
    tr = (g["L"] >= -8) & (g["L"] <= -1) & np.isfinite(dn)
    D = g["D"]
    for lim in (.70, .65, .75):
        arv = (np.where(np.isfinite(P), P, 9).min(0) >= lim) & (n >= 4)
        fx, fu = tr & arv & (D >= .5) & (D < 1.25), tr & arv & (((D >= -3) & (D < -.5)) | ((D >= 2) & (D < 4)))
        L.append(f"NDVI >= {lim:.2f} em todas as datas: faixa {fx.sum() / 100:.0f} ha, perda {np.mean(dn[fx] < -.15):.3f}; fundo {fu.sum() / 100:.0f} ha, perda {np.mean(dn[fu] < -.15):.4f}; "
                 f"razão {np.mean(dn[fx] < -.15) / np.mean(dn[fu] < -.15):.0f}; ΔNDVI mediano {np.median(dn[fx]):+.3f} e {np.median(dn[fu]):+.3f}")
        out[lim] = arv
    ds = np.arange(-3, 4, .25)
    m = [tr & out[.70] & (D >= d) & (D < d + .25) for d in ds]
    v = [100 * np.mean(dn[q] < -.15) if q.sum() >= 100 else np.nan for q in m]
    L += ["dist_km  ha  %perda (NDVI >= 0,70)"] + [f"{d + .125:+.3f}  {q.sum() / 100:.0f}  {x:.1f}" for d, q, x in zip(ds, m, v)]
    L.insert(0, "Árvores perenes no Sentinel-2; datas: " + ", ".join(MENSAIS + [ANTES]) + f"; perda: ΔNDVI < -0,15 entre {ANTES} e {DEPOIS}")
    (S2F / "arvores_perenes.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L), flush=True)
    return ds + .125, v


def fig9():
    baixar([(d, k) for d in (ANTES, DEPOIS) for k in ("red", "nir", "scl")])
    g = geo()
    dn = ndvi(DEPOIS) - ndvi(ANTES)

    def grade(arq, b, nearest=False):
        out = np.full((g["h"], g["w"]), np.nan, "f4")
        with rasterio.open(arq) as src:
            a = src.read(b).astype("f4")
            if not nearest:
                a[a == 0] = np.nan
            reproject(a, out, src_transform=src.transform, src_crs=src.crs, dst_transform=g["transf"], dst_crs=s2.CRS_UTM, src_nodata=None if nearest else np.nan,
                      dst_nodata=np.nan, resampling=Resampling.nearest if nearest else Resampling.average)
        return out
    pl = np.full((g["h"], g["w"]), np.nan, "f4")
    for sr in sorted(glob.glob(str(RAIZ / "satelite" / "planet" / "*" / "PSScene" / "*_AnalyticMS_SR_clip.tif"))):
        r, n = grade(sr, 3), grade(sr, 4)
        nd = np.where(grade(sr.replace("_AnalyticMS_SR_clip", "_udm2_clip"), 1, True) == 1, (n - r) / (n + r), np.nan)
        pl = np.where(np.isnan(pl), nd, pl)
    R = list(csv.DictReader(open(S2F / "planet" / "floresta_faixa.csv", encoding="utf-8")))
    x = [float(q["dist_km"]) for q in R]
    per = perenes(g, dn)
    for pt in (True, False):
        fig, ex = plt.subplots(3, 1, figsize=(LARG * .95, 7.0), constrained_layout=True, gridspec_kw=dict(height_ratios=[1, 1, .85]))
        im = mapa(ex[0], g, pl, pt, False, cmap="YlGn", vmin=.2, vmax=.95)
        fig.colorbar(im, ax=ex[0], shrink=.85, pad=.01, label="NDVI", format=num(pt), ticks=[.2, .4, .6, .8])
        im = mapa(ex[1], g, np.where(pl >= .8, dn, np.nan), pt, True, cmap="RdBu", vmin=-.3, vmax=.3)
        fig.colorbar(im, ax=ex[1], shrink=.85, pad=.01, label="ΔNDVI", format=num(pt), ticks=[-.3, -.2, -.1, 0, .1, .2, .3])
        dt = f"{data(DEPOIS, pt)} − {data(ANTES, pt)}"
        ex[0].set_title(f"(a) NDVI PlanetScope, {data('2026-10-27', pt)}" if pt else f"(a) PlanetScope NDVI, {data('2026-10-27', pt)}", loc="left", fontweight="bold")
        ex[1].set_title(f"(b) ΔNDVI na vegetação densa (NDVI ≥ 0,80), {dt}" if pt else f"(b) ΔNDVI in dense vegetation (NDVI ≥ 0.80), {dt}", loc="left", fontweight="bold")
        for a in ex[:2]:
            a.set_ylabel("km ao norte da reta" if pt else "km north of the line")
        ex[0].legend(loc="lower right", ncol=2, fontsize=6.5, framealpha=.85)
        ex[2].plot(x, [100 * float(q["frac_perda_mata"]) for q in R], "-o", ms=2.5, lw=1.3, color="#166534", label="Vegetação densa (NDVI ≥ 0,80)" if pt else "Dense vegetation (NDVI ≥ 0.80)")
        ex[2].plot(*per, "-s", ms=2.5, lw=1.3, color="#6a3d9a", label="Árvores perenes" if pt else "Perennial trees")
        ex[2].plot(x, [100 * float(q["frac_perda_nao_mata"]) for q in R], "-^", ms=2.5, lw=1.3, color="#b45309", label="Demais pixels (NDVI < 0,80)" if pt else "Other pixels (NDVI < 0.80)")
        perfil_eixo(ex[2], pt, "(c) Perfil transversal, de 8 a 1 km a oeste do aeroporto" if pt else "(c) Profile across the track, 8 to 1 km west of the airport")
        salvar(fig, pt, "fig9_planetscope.png")


def fig10():
    sys.path.insert(0, str(RAIZ / "satelite" / "planet"))
    import planet_figura_zoom as z
    imgs = [np.asarray(Image.open(RAIZ / "assets" / p)) for p in ("sentinel2/falsa_antes.jpg", "planet/falsa_antes.jpg", "sentinel2/falsa_depois.jpg")]
    for pt in (True, False):
        fig, ex = plt.subplots(3, 2, figsize=(LARG, 5.0), constrained_layout=True, sharex="col", sharey=True, gridspec_kw=dict(width_ratios=[7, 5]))
        for i, (img, (s, d, r)) in enumerate(zip(imgs, (("Sentinel-2", ANTES, 10), ("PlanetScope", "2026-10-27", 3), ("Sentinel-2", DEPOIS, 10)))):
            for j, (x0, x1, y0, y1) in enumerate(z.TRECHOS):
                ax = ex[i, j]
                ax.imshow(img, extent=z.EXT, interpolation="antialiased" if i == 1 else "nearest")
                xt, yt = z.km_linha(*z.LINHAS["trilha"][0])
                ax.plot(xt, yt, color="white", lw=1.2, ls=(0, (1.5, 1.5)))
                faixa.desenhar(ax, lambda x, y: (x - faixa.XA, np.interp(x - faixa.XA, xt, yt) + y - faixa.reta(x)), leste=5, lw=1.1, z=3)
                ax.plot(0, .5, "*", ms=9, color="#facc15", mec="black", mew=.6)
                ax.set(xlim=(x0, x1), ylim=(y0, y1), aspect="equal", yticks=[0, 1, 2])
                ax.xaxis.set_major_formatter(num(pt, 0))
            ex[i, 0].text(.012, .95, f"({'abc'[i]}) {s}, {data(d, pt)}, {r} m", transform=ex[i, 0].transAxes, va="top", fontweight="bold", fontsize=7.5, bbox=BR)
        ex[0, 0].set_title("Setor rural a oeste do aeroporto" if pt else "Rural sector west of the airport", fontweight="bold")
        ex[0, 1].set_title("Aeroporto" if pt else "Airport", fontweight="bold")
        ex[1, 0].set_ylabel("km ao norte da reta da trilha do radar" if pt else "km north of the radar track line")
        for a in ex[2]:
            a.set_xlabel("km a leste do aeroporto" if pt else "km east of the airport")
        H = [faixa.marca(), faixa.marca(True), plt.Line2D([], [], color="white", ls=(0, (1.5, 1.5)), lw=1.2, path_effects=[pe.withStroke(linewidth=2.6, foreground="#777777")]), plt.Line2D([], [], ls="", marker="*", ms=9, color="#facc15", mec="black", mew=.6)]
        fig.legend(H, [faixa.rotulo(pt), faixa.rotulo_leste(pt)] + (["Reta da trilha do radar", "Aeroporto"] if pt else ["Radar track line", "Airport"]), ncol=4, loc="outside lower center", frameon=False, fontsize=7.5)
        salvar(fig, pt, "fig10_falsa_cor.png" if pt else "fig10_false_colour.png")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["8", "9", "10"]:
        globals()["fig" + n]()
