# -*- coding: utf-8 -*-
r"""Estações da Epagri/Ciram na passagem da linha de 4/11/2026: queda de T e de θe, e o ambiente com a superfície medida em Chapecó.

Fonte: Dados Ambientais de Santa Catarina Epagri/Ciram 2024. O extrato (ambiente/dados_epagri/) não vai para o Git, pelo termo de uso.
A umidade é média horária. Depois da linha, θe usa T mínima da hora e duas umidades: a da própria hora (mistura antes e depois,
limite baixo) e a da hora seguinte (limite alto). Pressão de Chapecó: A895 do INMET; onde falta, atmosfera padrão.
Uso: python ambiente\epagri.py METPACK   (requer ambiente/wrf/era5/)
Saída: ambiente/figuras/epagri.txt
"""
import csv
import pathlib
import sys

import metpy.calc as mpcalc
import numpy as np
from metpy.units import units

import sondagem_foz as sf
from era5_inmet import AERO, era5, km, perfil

AQUI = pathlib.Path(__file__).resolve().parent
fh = open(AQUI / "figuras" / "epagri.txt", "w", encoding="utf-8")
CH = ("SBCAPE", "SBCIN", "MLCAPE", "MLCIN", "MUCAPE", "DCAPE", "dThetaE_K", "LCL_m", "shear_0-1km", "shear_0-3km", "shear_0-6km")


def pr(*a):
    for f in (sys.stdout, fh):
        print(*a, file=f, flush=True)


def td(t, ur):
    return mpcalc.dewpoint_from_relative_humidity(t * units.degC, min(ur, 100) * units.percent).m


def te(p, t, d):
    return mpcalc.equivalent_potential_temperature(p * units.hPa, t * units.degC, d * units.degC).m


if __name__ == "__main__":
    c, lat, lon = era5()
    j, i = int(np.abs(lat - AERO[0]).argmin()), int(np.abs(lon - AERO[1]).argmin())
    base, zs = perfil(c[13], j, i)
    tb = te(base[0].m, base[2].m, base[3].m)
    linhas = [l for l in open(AQUI / "dados_epagri" / "epagri_20261104.csv", encoding="utf-8") if not l.startswith("#")]
    est = {}
    for r in csv.DictReader(linhas):
        est.setdefault(r["nome"], []).append(r)
    for nome, (a, b, d) in est.items():
        p = float(a["p"] or 0) or {"Chapecó": 929.3}.get(nome) or 1013.25 * (1 - 2.25577e-5 * float(a["alt"])) ** 5.2559
        tda = td(float(a["t"]), float(a["ur"]))
        e0 = te(p, float(a["t"]), tda)
        e1, e2 = (te(p, float(b["tmin"]), td(float(b["tmin"]), float(x["ur"]))) for x in (b, d))
        z = [base[1].m[np.nonzero(tb <= e)[0][0]] / 1000 if (tb <= e).any() else np.nan for e in (e2, e1)]
        pr(f"{nome} ({km(float(a['lat']), float(a['lon'])):.0f} km, hora {a['hora']}-{b['hora']} local): {float(a['t']):.1f}/{tda:.1f} °C -> "
           f"{float(b['tmin']):.1f} °C, dT {float(b['tmin']) - float(a['t']):.1f}; rajada {b['rajada'] or '-'}; "
           f"θe {e0:.0f} -> {e1:.0f} a {e2:.0f} K; no ERA5 a partir de {z[0]:.1f} a {z[1]:.1f} km")
    a = est["Chapecó"][0]
    t, d = float(a["t"]), td(float(a["t"]), float(a["ur"]))
    pr(f"\nERA5 em Chapecó 13 UTC {base[2].m[0]:.1f}/{base[3].m[0]:.1f} a {zs:.0f} m; a 687 m: {base[2].m[0] - .0065 * (687 - zs):.1f}/"
       f"{base[3].m[0] - .002 * (687 - zs):.1f}; medido {t:.1f}/{d:.1f}")
    pf, _ = perfil(c[13], j, i, t + .0065 * (687 - zs) - base[2].m[0], d + .002 * (687 - zs) - base[3].m[0])
    r = sf.indices(*pf)
    pr("ERA5 com a superfície medida: " + "; ".join(f"{k} {r[k]:.0f}" for k in CH))
    s, _, ok, _ = sf.getsounding_wyoming(83827, 2026, 11, 4, 12, src="BUFR", pasta_saida=str(AQUI / "sondagens" / "83827_20261104_12"))
    s = s[np.all(np.isfinite(s[:, [0, 1, 2, 3, 6, 7]]), axis=1)]
    sup = np.full((1, s.shape[1]), np.nan)
    sup[0, [0, 1, 2, 3, 6, 7]] = 929.3, 687, t, d, 344, 17
    r = sf.indices(*sf.perfil(np.vstack([sup, s[s[:, 1] >= 1000]])))
    pr("Foz com a superfície medida:  " + "; ".join(f"{k} {r[k]:.0f}" for k in CH))
