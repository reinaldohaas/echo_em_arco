# -*- coding: utf-8 -*-
r"""O método de Rosenfeld et al. (2008) pode ser aplicado a todo o desenvolvimento do sistema? GOES-19, 03 e 04/11/2026.

1. Ciclo de vida: temperatura de brilho em 10,3 µm de hora em hora, de 03/11 12 UTC a 04/11 10 UTC (dia e noite).
2. Torres: pixels opacos (COD >= 15) com topo entre 0 e -38 °C e sol a 20° ou mais de altura (limite da tabela de
   perfil_tre.py), das 09:30 às 14:00 UTC, e perfil T-re acumulado até 200 km do aeroporto.
Uso: python satelite/rosenfeld_desenvolvimento.py (baixa o que faltar; rode antes baixar_tre.py). Grava
figuras/rosenfeld_desenvolvimento.txt.
"""
import math
import re
import subprocess

import netCDF4
import numpy as np

import perfil_tre as p
from baixar_tre import B, CURL, g

IR = p.DAD / "ir"
LO, LA = np.meshgrid(np.linspace(-66, -46, 501), np.linspace(-20, -35, 376))
KM2 = .04 ** 2 * 111.2 * 98


def infravermelho(dia, h):
    a = IR / f"{dia}{h:02d}.npz"
    if not a.exists():
        IR.mkdir(exist_ok=True)
        r = subprocess.run([CURL, "-sS", "-f", "-m", "60", f"{B}/?list-type=2&prefix=ABI-L2-CMIPF/2026/{dia}/{h:02d}/OR_ABI-L2-CMIPF-M6C13"], capture_output=True, text=True, check=True).stdout
        t = a.with_suffix(".nc")
        subprocess.run([CURL, "-sS", "-f", "-m", "400", "--retry", "3", "-o", str(t), f"{B}/{re.findall('<Key>([^<]+)</Key>', r)[0]}"], check=True)
        with netCDF4.Dataset(t) as ds:
            x, y, q = ds["x"], ds["y"], ds["goes_imager_projection"]
            fx, fy = g.latlon_para_fixa(LO, LA, {"rq": float(q.semi_major_axis), "rp": float(q.semi_minor_axis), "lon0": math.radians(float(q.longitude_of_projection_origin)), "h": float(q.perspective_point_height) + float(q.semi_major_axis)})
            j, i = np.rint((fx - float(x[0])) / float(x[1] - x[0])).astype(int), np.rint((fy - float(y[0])) / float(y[1] - y[0])).astype(int)
            v = ds["CMI"][i.min():i.max() + 1, j.min():j.max() + 1]
            np.savez_compressed(a, T=np.ma.filled(v, np.nan)[i - i.min(), j - j.min()] - 273.15)
        t.unlink()
    return np.load(a)["T"]


def main():
    L = ["Norte da Argentina e vizinhança (oeste de 56°O, 26-31°S), 04/11: hora UTC | T mínima (°C) e posição | área < -40 °C (mil km²) | área < -60 °C a oeste de 51°O e ao norte de 30,5°S"]
    W = (LO < -56) & (LA > -31) & (LA < -26)
    for h in range(0, 11):
        T = infravermelho(308, h)
        i = np.nanargmin(np.where(W, T, 99))
        L.append(f"{h:02d} | {T.flat[i]:.0f} em {LA.flat[i]:.1f} {LO.flat[i]:.1f} | {(W & (T < -40)).sum() * KM2 / 1e3:.0f} | {((LO < -51) & (LA > -30.5) & (T < -60)).sum() * KM2 / 1e3:.0f}")
    L += ["", "Torres (0 a -38 °C, opacas, sol >= 20°): UTC | altura do sol em Chapecó | até 200 km (água ou mista) | até 400 km (água ou mista)"]
    Ta, Tg = p.tabelas()
    A = []
    for f in sorted(p.DAD.glob("[01]???.npz")):
        d = p.carregar(f.stem, Ta, Tg)
        D = np.hypot((d["lon"] - p.LON0) * 99, (d["lat"] - p.LAT0) * 111.2)
        t = (d["tc"] <= 0) & (d["tc"] > -38) & (d["cod"] >= 15) & (d["sza"] <= 70)
        w = np.isin(d["fase"], (1, 2, 3))
        L.append(f"{f.stem} | {90 - d['sza'].flat[D.argmin()]:.0f} | " + " | ".join(f"{(t & (D <= r)).sum()} ({(t & w & (D <= r)).sum()})" for r in (200, 400)))
        m = t & (D <= 200)
        A.append(np.column_stack([d["tc"][m], d["re"][m], w[m], d["lon"][m], d["lat"][m]]))
    A = np.vstack(A)
    L += ["", f"Perfil acumulado até 200 km: {len(A)} pixels, {A[:, 2].sum():.0f} de água ou mistos; longitude {np.percentile(A[:, 3], [10, 50, 90]).round(1)}, latitude {np.percentile(A[:, 4], [10, 50, 90]).round(1)}",
          "T (°C) | n | água ou mista | re p15 e mediano (µm)"]
    for c in range(-2, -38, -4):
        k = np.abs(A[:, 0] - c) <= 2
        if k.any():
            L.append(f"{c} | {k.sum()} | {A[k, 2].sum():.0f} | {np.percentile(A[k, 1], 15):.1f} {np.median(A[k, 1]):.1f}")
    L.append(f"Glaciação (mediana): {p.glaciacao(*p.perfil(A[:, 0], A[:, 1], 50))}; percentil 15: {p.glaciacao(*p.perfil(A[:, 0], A[:, 1], 15))}")
    (p.AQUI / "figuras" / "rosenfeld_desenvolvimento.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
