# -*- coding: utf-8 -*-
r"""Namelists das rodadas C1 (grade nova) e C2 (grade nova e assimilação) e do teste local, a partir da C0.

Motivo: no GOES-19 a convecção que deu origem ao sistema surgiu às 03 UTC em 28,6°S 63,8°O. O d01 da C0 acabava em 64,0°O
e o d02, em 58,6°O. Física igual à da C0.
d01 9 km, d02 3 km (do nascimento do sistema até Chapecó), d03 1 km em torno de Chapecó, a partir das 12:30 UTC,
todo interpolado do d02 (input_from_file = .false.), inclusive o relevo: o WPS e o real.exe só fazem d01 e d02.
C2 = C1 + observation nudging de temperatura e umidade no d02 (pseudo_obs.py), das 02:30 às 12:30 UTC. Depois, previsão
livre, 1 h antes da passagem da linha por Chapecó (13:30).
C3 = C2 + correção do vento (spectral nudging de u e v para o ERA5 no d01 e no d02, ondas de ~480 km ou mais, até 12:00, com rampa até 12:30),
assimilação só nos núcleos (pseudo_obs.py C3) e d03 maior para oeste (450 x 300), até 16 UTC. WPS igual ao da C1 e da C2.
Uso: python ambiente\wrf\c2\montar.py
"""
import pathlib
import re

from pyproj import Transformer

AQUI = pathlib.Path(__file__).resolve().parent
LAT0, LON_PAD, CEN = -27.5, -57.0, (-55.75, -27.5)
IDA = Transformer.from_crs("+proj=longlat +R=6370000", f"+proj=lcc +lat_1={LAT0} +lat_2={LAT0} +lat_0={LAT0} +lon_0={LON_PAD} +R=6370000", always_xy=True)
N1, N2, N3 = (256, 210), (489, 321), (300, 240)
N3G, OESTE, OESTE_G = (450, 300), 180, 330  # d03 da C3; km de Chapecó até a borda oeste do d03
SO2 = (-65.2, -32.2)  # canto sudoeste do d02, aproximado
CHAPECO = (-52.66, -27.134)
NT, SOT = (240, 222), (-65.2, -31.6)  # d02 do teste local


def lonlat(x, y):
    return IDA.transform(x, y, direction="INVERSE")


def troca(t, nome, valor):
    t, n = re.subn(rf"(?m)^{nome} = .*$", f"{nome} = {valor}", t)
    assert n == 1, (nome, n)
    return t


def cantos(nome, x, y, n, d):
    c = [lonlat(x + a * n[0] * d, y + b * n[1] * d) for a in (0, .5, 1) for b in (0, .5, 1)]
    print(f"{nome}: {n[0]} x {n[1]}, {d / 1000:g} km; lon {min(q[0] for q in c):.2f} a {max(q[0] for q in c):.2f}; lat {min(q[1] for q in c):.2f} a {max(q[1] for q in c):.2f}")


def grade(teste=False, c3=False):
    n3, oeste = (N3G, OESTE_G) if c3 else (N3, OESTE)
    xc, yc = IDA.transform(*CEN)
    x1, y1 = xc - N1[0] * 4500, yc - N1[1] * 4500
    n2, so = (NT, SOT) if teste else (N2, SO2)
    xs, ys = IDA.transform(*so)
    i2, j2 = round((xs - x1) / 9000) + 1, round((ys - y1) / 9000) + 1
    x2, y2 = x1 + (i2 - 1) * 9000, y1 + (j2 - 1) * 9000
    cantos("d01", x1, y1, N1, 9000)
    cantos("d02", x2, y2, n2, 3000)
    ii, jj, we, sn = [1, i2], [1, j2], [N1[0] + 1, n2[0] + 1], [N1[1] + 1, n2[1] + 1]
    if not teste:
        xa, ya = IDA.transform(*CHAPECO)
        i3, j3 = round((xa - oeste * 1000 - x2) / 3000) + 1, round((ya - .5 * n3[1] * 1000 - y2) / 3000) + 1
        x3, y3 = x2 + (i3 - 1) * 3000, y2 + (j3 - 1) * 3000
        cantos("d03", x3, y3, n3, 1000)
        print(f"margem do d03 até a borda leste do d02: {(x2 + n2[0] * 3000 - x3 - n3[0] * 1000) / 3000:.0f} células")
        ii, jj, we, sn = ii + [i3], jj + [j3], we + [n3[0] + 1], sn + [n3[1] + 1]
    return {k: ", ".join(map(str, v)) for k, v in dict(i_parent_start=ii, j_parent_start=jj, e_we=we, e_sn=sn).items()}


FDDA = """&fdda
obs_nudge_opt = 0, 1, 0
max_obs = 400000
fdda_start = 0., 150., 0.
fdda_end = 0., 750., 0.
obs_nudge_wind = 0, 0, 0
obs_nudge_temp = 0, 1, 0
obs_coef_temp = 0., 1.5E-3, 0.
obs_nudge_mois = 0, 1, 0
obs_coef_mois = 0., 3.E-3, 0.
obs_rinxy = 0., 6., 0.
obs_rinsig = 0.05
obs_twindo = 0.1, 0.1, 0.1
obs_npfi = 100
obs_ionf = 1, 1, 1
obs_idynin = 0
obs_dtramp = 0.
obs_prt_freq = 5000, 5000, 5000
obs_prt_max = 10
obs_ipf_in4dob = .true.
obs_ipf_errob = .true.
obs_ipf_nudob = .false.
obs_ipf_init = .true.
/"""

VENTO = """&fdda
grid_fdda = 2, 2, 0
gfdda_inname = 'wrffdda_d<domain>'
gfdda_interval_m = 60, 60, 60
gfdda_end_h = 12, 12, 0
io_form_gfdda = 2
fgdt = 5, 5, 0
if_no_pbl_nudging_uv = 0, 0, 0
if_no_pbl_nudging_t = 1, 1, 1
if_no_pbl_nudging_ph = 1, 1, 1
guv = 0.0006, 0.0006, 0.
gt = 0., 0., 0.
gq = 0., 0., 0.
gph = 0., 0., 0.
xwavenum = 5, 3, 0
ywavenum = 4, 2, 0
if_ramping = 1
dtramp_min = 30.
"""


def main():
    w0 = (AQUI.parent / "namelist.wps").read_text()
    n0 = (AQUI.parent / "C0_nssl" / "namelist.input").read_text()
    for nome in ("C1", "C2", "C3", "teste"):
        t = nome == "teste"
        g = grade(t, nome == "C3")
        w, n = w0, n0
        for k, v in g.items():
            w, n = troca(w, k, v), troca(n, k, v)
        w = troca(troca(w, "ref_lon", CEN[0]), "stand_lon", LON_PAD)
        if t:
            w = troca(w, "max_dom", 2)
            w = troca(w, "geog_data_res", "'default', 'default'")
            w = troca(w, "geog_data_path", "'/mnt/c/gis4wrf/datasets/geog/'")
            w = troca(troca(w, "start_date", "'2026-11-04_00:00:00', '2026-11-04_00:00:00'"), "end_date", "'2026-11-04_07:00:00', '2026-11-04_07:00:00'")
            n = troca(troca(troca(n, "max_dom", 2), "end_hour", "7, 7, 7"), "history_interval", "60, 15, 15")
        else:
            n = troca(troca(n, "start_hour", "0, 0, 12"), "start_minute", "0, 0, 30")
            w = troca(w, "max_dom", 2)
            n = troca(n, "input_from_file", ".true., .true., .false.")
            n = troca(n, "history_interval", "60, 30, 5")  # d02 a cada 30 min, por causa do disco do VLab
        if nome != "C1":
            n = n.replace("nwp_diagnostics = 1", "nwp_diagnostics = 1\nauxinput11_interval_s = 60, 60, 60\nauxinput11_end_h = 13, 13, 13")
            assert "&fdda\n/" in n
            n = n.replace("&fdda\n/", FDDA)
        if nome == "C3":
            n = troca(n.replace("&fdda\n", VENTO), "end_hour", "16, 16, 16")
        d = AQUI / nome
        d.mkdir(exist_ok=True)
        (d / "namelist.input").write_text(n, newline="\n")
        if nome != "C3":
            (AQUI / ("namelist.wps" if not t else "teste/namelist.wps")).write_text(w, newline="\n")


if __name__ == "__main__":
    main()
