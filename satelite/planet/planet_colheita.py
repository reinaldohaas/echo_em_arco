# -*- coding: utf-8 -*-
r"""A "perda de mata" na faixa de dano é colheita ou vento?

Usa a mesma máscara (NDVI PlanetScope 27/10 >= 0,80) e o mesmo ΔNDVI do Sentinel-2 (12/11 − 20/10) do planet_floresta.py,
de 8 a 1 km a oeste do aeroporto, e separa os pixels de "mata" com ΔNDVI < −0,15 por três critérios:
  NDVI depois   < 0,45: solo exposto ou palha (colheita, preparo, corte raso); 0,45 a 0,70: copa ainda verde com dano parcial
                (o que se espera de árvores quebradas ou tombadas); >= 0,70: perda leve.
  mancha        cada mancha conexa de "mata"; fração da mancha que perdeu NDVI. Mancha que perde quase tudo (> 70 %) é
                talhão inteiro mudando de uso; vento derruba partes, com bordas irregulares.
  textura       desvio-padrão do NDVI Planet numa janela 3x3 antes do evento: lavoura no auge é lisa, mata nativa é rugosa.
Compara faixa (0,5 a 1,25 km ao norte da reta do radar) com fundo (−3 a −0,5 e 2 a 4 km) e refaz a razão faixa/fundo
depois de tirar as perdas que parecem colheita.
Saída: satelite/figuras/sentinel2/planet/colheita_teste.txt
Requer o venv com rasterio e scipy.
"""
import glob
import math
import pathlib
import sys

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject
from scipy import ndimage

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import sentinel2_rastro as s2  # noqa: E402

SAIDA = AQUI.parent / "figuras" / "sentinel2" / "planet"
DEPOIS = "2026-11-12"
OUT = None


def pr(*a):
    print(*a, flush=True)
    print(*a, file=OUT, flush=True)


def main():
    global OUT
    SAIDA.mkdir(parents=True, exist_ok=True)
    OUT = open(SAIDA / "colheita_teste.txt", "w", encoding="utf-8")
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
    for sr in srs:
        udm = sr.replace("_AnalyticMS_SR_clip.tif", "_udm2_clip.tif")
        red, nir = para_grade(sr, 3), para_grade(sr, 4)
        claro = para_grade(udm, 1, nearest=True) == 1
        nd = np.where(claro, (nir - red) / (nir + red), np.nan)
        ndvi_pl = np.where(np.isnan(ndvi_pl), nd, ndvi_pl)
    mata = ndvi_pl >= 0.80

    dados = {}
    for k, d in (("antes", s2.DATAS["antes"]), ("depois", DEPOIS)):
        feats = s2.itens(d)
        dados[k] = {b: s2.ler(feats, b, transf, w, h, lim, nearest=(b == "scl")) for b in ("red", "nir", "scl")}
    ndvi = {k: (v["nir"] - v["red"]) / (v["nir"] + v["red"]) for k, v in dados.items()}
    limpo = np.isin(dados["antes"]["scl"], (4, 5, 6, 7)) & np.isin(dados["depois"]["scl"], (4, 5, 6, 7))
    dnd = np.where(limpo, ndvi["depois"] - ndvi["antes"], np.nan)
    nd_dep = ndvi["depois"]

    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    tx, ty = tr.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    ax_, _ = tr.transform(*s2.AERO)
    b = np.polyfit(tx, ty, 1)
    xx = lim[0] + (np.arange(w) + .5) * s2.RES
    yy = lim[3] - (np.arange(h) + .5) * s2.RES
    X, Y = np.meshgrid(xx, yy)
    dist = (Y - np.polyval(b, X)) / math.hypot(1, b[0]) / 1000.0
    xk = (X - ax_) / 1000.0
    trecho = (xk >= -8) & (xk <= -1) & np.isfinite(dnd) & np.isfinite(ndvi_pl)
    faixa = trecho & (dist >= .5) & (dist < 1.25)
    fundo = trecho & (((dist >= -3) & (dist < -.5)) | ((dist >= 2) & (dist < 4)))

    perda = mata & (dnd < -.15)

    # textura Planet (no grid de 10 m): desvio-padrão 3x3
    m0 = np.nan_to_num(ndvi_pl)
    med = ndimage.uniform_filter(m0, 3)
    tex = np.sqrt(np.maximum(ndimage.uniform_filter(m0 ** 2, 3) - med ** 2, 0))

    # manchas conexas de mata (8-vizinhança) e fração de cada uma que perdeu NDVI
    rot, n = ndimage.label(mata, structure=np.ones((3, 3)))
    area = ndimage.sum(np.ones_like(rot), rot, index=np.arange(1, n + 1))
    nperd = ndimage.sum(perda, rot, index=np.arange(1, n + 1))
    frac = np.zeros(n + 1)
    frac[1:] = nperd / np.maximum(area, 1)
    ar_ = np.zeros(n + 1)
    ar_[1:] = area
    frac_px = frac[rot]
    area_px = ar_[rot]

    pr("trecho de 8 a 1 km a oeste do aeroporto; mata = NDVI Planet 27/10 >= 0,80; perda = ΔNDVI S2 < −0,15")
    for nome, m in (("FAIXA 0,5–1,25 km N", faixa), ("FUNDO", fundo)):
        mm = m & mata
        pp = m & perda
        pr(f"\n== {nome}: mata {int(mm.sum())} px, perda {int(pp.sum())} px ({pp.sum() / max(mm.sum(), 1):.3f})")
        v = nd_dep[pp]
        pr(f"  NDVI depois (12/11) dos pixels de perda: mediana {np.nanmedian(v):.2f}, p10 {np.nanpercentile(v, 10):.2f}, "
           f"p90 {np.nanpercentile(v, 90):.2f}")
        for a, z, rot_ in ((-1, .45, "< 0,45 solo/palha"), (.45, .70, "0,45–0,70 verde com dano"), (.70, 2, ">= 0,70 leve")):
            pr(f"    {rot_}: {np.mean((v >= a) & (v < z)):.2f}")
        pr(f"  ΔNDVI mediano da perda: {np.nanmedian(dnd[pp]):.2f}")
        pr(f"  textura Planet (dp 3x3): mata sem perda {np.nanmedian(tex[mm & ~perda]):.3f}, mata com perda {np.nanmedian(tex[pp]):.3f}")
        f = frac_px[pp]
        pr(f"  perda em manchas que perderam > 70 % (talhão inteiro): {np.mean(f > .7):.2f}; 30–70 %: "
           f"{np.mean((f > .3) & (f <= .7)):.2f}; <= 30 %: {np.mean(f <= .3):.2f}")
        pr(f"  área mediana da mancha de mata onde há perda: {np.median(area_px[pp]) * .01:.1f} ha "
           f"(mata sem perda: {np.median(area_px[mm & ~perda]) * .01:.1f} ha)")

    # perda "tipo colheita": solo/palha depois OU mancha inteira perdida
    colheita = perda & ((nd_dep < .45) | (frac_px > .7))
    resto = perda & ~colheita
    pr("\n== razão faixa/fundo da fração de mata com perda")
    for nome, p in (("toda a perda", perda), ("só a que parece colheita", colheita), ("sem a que parece colheita", resto)):
        ff = (faixa & p).sum() / max((faixa & mata).sum(), 1)
        fu = (fundo & p).sum() / max((fundo & mata).sum(), 1)
        pr(f"  {nome}: faixa {ff:.3f}, fundo {fu:.3f}, razão {ff / max(fu, 1e-9):.1f}")
    pr(f"\nfração da perda na faixa que parece colheita: {(faixa & colheita).sum() / max((faixa & perda).sum(), 1):.2f}")
    pr(f"fração da perda no fundo que parece colheita: {(fundo & colheita).sum() / max((fundo & perda).sum(), 1):.2f}")

    # ao longo da faixa, em blocos de 0,5 km: vento dá perda contínua; lavouras dão blocos isolados.
    # e as duas datas de depois (09/11 e 12/11): colheita avança entre elas, dano de vento não.
    feats = s2.itens("2026-11-09")
    d9 = {b_: s2.ler(feats, b_, transf, w, h, lim, nearest=(b_ == "scl")) for b_ in ("red", "nir", "scl")}
    nd9 = (d9["nir"] - d9["red"]) / (d9["nir"] + d9["red"])
    ok9 = np.isin(d9["scl"], (4, 5, 6, 7)) & np.isin(dados["antes"]["scl"], (4, 5, 6, 7))
    dnd9 = np.where(ok9, nd9 - ndvi["antes"], np.nan)
    pr("\n== ao longo da faixa (mata, 0,5–1,25 km N), blocos de 0,5 km")
    pr("km_leste  n_mata  perda_12/11  perda_09/11  perda_fundo_12/11")
    for a in np.arange(-8, -1, .5):
        blk = (xk >= a) & (xk < a + .5)
        mf = faixa & mata & blk
        both = mf & np.isfinite(dnd9)
        mb = fundo & mata & blk
        pr(f"{a + .25:+.2f}  {int(mf.sum()):6d}  {np.mean(dnd[mf] < -.15) if mf.sum() else float('nan'):.2f}  "
           f"{np.mean(dnd9[both] < -.15) if both.sum() else float('nan'):.2f}  "
           f"{np.mean(dnd[mb] < -.15) if mb.sum() else float('nan'):.3f}")
    both = faixa & mata & np.isfinite(dnd9)
    pr(f"\nmata da faixa com as duas datas: perda 09/11 {np.mean(dnd9[both] < -.15):.3f}, 12/11 {np.mean(dnd[both] < -.15):.3f}; "
       f"perda nova entre 09/11 e 12/11 {np.mean((dnd[both] < -.15) & ~(dnd9[both] < -.15)):.3f}")
    OUT.close()


if __name__ == "__main__":
    main()
