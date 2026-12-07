# -*- coding: utf-8 -*-
r"""Monta os namelists da rodada C0 do WRF (Chapecó, 4/11/2026) a partir da O2_d02oeste_nssl do projeto Floripa.

Muda só: datas (4/11, 00 a 17 UTC), posição e tamanho do d03 (1 km, 300 x 240 km, em torno de Chapecó), intervalos de saída
(60, 15 e 5 min) e restart_interval (7200 min, para nenhum restart ser gravado). d01 (9 km), d02 (3 km) e física iguais.
Confere os cantos do d02 calculados aqui com os do geo_em da rodada original e imprime os do d03.
Uso: python ambiente\wrf\montar_kit.py C:\gis4wrf\projects\Floripa\oeste_20261029
"""
import pathlib
import re
import shutil
import sys

from pyproj import Transformer

AQUI = pathlib.Path(__file__).resolve().parent
ORIG = pathlib.Path(sys.argv[1])
ALVO = (-52.66, -27.134)
NX, NY = 300, 240
LCC = "+proj=lcc +lat_1=-27.5 +lat_2=-27.5 +lat_0=-27.5 +lon_0=-48 +R=6370000"
IDA = Transformer.from_crs("+proj=longlat +R=6370000", LCC, always_xy=True)


def lonlat(x, y):
    return IDA.transform(x, y, direction="INVERSE")


def troca(t, nome, valor):
    t, n = re.subn(rf"(?m)^{nome} = .*$", f"{nome} = {valor}", t)
    assert n == 1, (nome, n)
    return t


def main():
    xc, yc = IDA.transform(-53.0, -27.5)
    x1, y1 = xc - 222 * 9000 / 2, yc - 162 * 9000 / 2          # borda SO do d01
    x2, y2 = x1 + 53 * 9000, y1 + 37 * 9000                    # borda SO do d02 (i, j = 54, 38)
    so, ne = lonlat(x2 + 1500, y2 + 1500), lonlat(x2 + 402 * 3000 - 1500, y2 + 243 * 3000 - 1500)
    print(f"d02 SO {so[0]:.2f} {so[1]:.2f}  NE {ne[0]:.2f} {ne[1]:.2f}  (geo_em: lon -58.60 a -46.01, lat -31.14 a -24.24)")
    xa, ya = IDA.transform(*ALVO)
    i3 = round((xa - 0.60 * NX * 1000 - x2) / 3000) + 1        # Chapecó a 60% da largura: a linha vem de oeste
    j3 = round((ya - 0.50 * NY * 1000 - y2) / 3000) + 1
    x3, y3 = x2 + (i3 - 1) * 3000, y2 + (j3 - 1) * 3000
    cantos = [lonlat(x3 + a * NX * 1000, y3 + b * NY * 1000) for a in (0, 1) for b in (0, 1)]
    print(f"d03 i,j = {i3}, {j3}; lon {min(c[0] for c in cantos):.2f} a {max(c[0] for c in cantos):.2f}, "
          f"lat {min(c[1] for c in cantos):.2f} a {max(c[1] for c in cantos):.2f}; "
          f"Chapecó na célula {(xa - x3) / 1000:.0f}, {(ya - y3) / 1000:.0f}")
    (AQUI / "C0_nssl").mkdir(exist_ok=True)

    w = (ORIG / "namelist.wps").read_text()
    w = troca(w, "start_date", ", ".join(["'2026-11-04_00:00:00'"] * 3))
    w = troca(w, "end_date", ", ".join(["'2026-11-04_17:00:00'"] * 3))
    n = (ORIG / "O2_d02oeste_nssl" / "namelist.input").read_text()
    for k, v in {"start_month": 11, "start_day": 4, "start_hour": 0, "end_month": 11, "end_day": 4, "end_hour": 17}.items():
        n = troca(n, k, f"{v}, {v}, {v}")
    n = troca(n, "history_interval", "60, 15, 5")
    n = troca(n, "restart_interval", "7200")
    grade = {"i_parent_start": f"1, 54, {i3}", "j_parent_start": f"1, 38, {j3}", "e_we": f"223, 403, {NX + 1}", "e_sn": f"163, 244, {NY + 1}"}
    for k, v in grade.items():
        w, n = troca(w, k, v), troca(n, k, v)
    (AQUI / "namelist.wps").write_text(w, newline="\n")
    (AQUI / "C0_nssl" / "namelist.input").write_text(n, newline="\n")
    shutil.copy(ORIG / "iofields.txt", AQUI / "iofields.txt")


if __name__ == "__main__":
    main()
