# -*- coding: utf-8 -*-
r"""Resumo do método de Rosenfeld et al. (2008) de 11:00 a 14:00 UTC, a partir de perfil_tre.py (ver lá os limites).

torres = pixels opacos (COD >= 15) com topo entre 0 e -38 °C. 25 km = até 25 km do aeroporto, com paralaxe de 14 km.
escudo = topo <= -65 °C, de 25 a 200 km. R = refletância em 3,9 µm; re = raio efetivo em 3,9 µm; cps = re da NOAA em 2,2 µm.
Saída: figuras/resumo_tre.txt.
"""
import numpy as np

import perfil_tre as p
from teste_overshoot import paralaxe

dl, da = paralaxe(p.LON0, p.LAT0)
Ta, Tg = p.tabelas()
L = ["UTC | torres até 200 km (água ou mista) | 25 km: Tmin °C, R mediana e máxima %, re mediano, cps mediano | escudo: R mediana %, re, cps"]
for f in sorted(p.DAD.glob("1*.npz")):
    d = p.carregar(f.stem, Ta, Tg)
    D = np.hypot((d["lon"] + dl - p.LON0) * 99, (d["lat"] + da - p.LAT0) * 111.2)
    torre = (d["tc"] <= 0) & (d["tc"] > -38) & (d["cod"] >= 15) & (D <= 200)
    agua = torre & np.isin(d["fase"], (1, 2, 3))
    m = D <= 25
    e = (D <= 200) & (d["tc"] <= -65) & ~m
    R = d["R"] * 100
    L.append(f"{f.stem} | {torre.sum()} ({agua.sum()}) | {d['tc'][m].min():.1f} {np.median(R[m]):.1f} {R[m].max():.1f} {np.median(d['re'][m]):.1f} {np.nanmedian(d['cps'][m]):.1f}"
             f" | {np.median(R[e]):.1f} {np.median(d['re'][e]):.1f} {np.nanmedian(d['cps'][e]):.1f}")
txt = "\n".join(L) + "\n"
(p.AQUI / "figuras" / "resumo_tre.txt").write_text(txt, encoding="utf-8")
print(txt)
