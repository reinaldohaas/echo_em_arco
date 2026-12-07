# -*- coding: utf-8 -*-
r"""O granizo pode ter chegado ao chão sobre a faixa de queda de NDVI do Sentinel-2?

Trecho rural de 8 a 1 km a oeste do aeroporto, em tiras de 0,25 km paralelas à reta da trilha do radar (a mesma reta de
geometria_feixe_faixa.py), de −3 a +4 km dela; a faixa de NDVI fica de 0,4 a 1,2 km ao norte.
Nas três elevações mais baixas (0,5°, 0,9° e 1,3°), de 13:12 a 13:42 UTC, guarda em cada gate (azimute arredondado a 1°)
o máximo no tempo de Z e de HDR, e se em algum volume o gate teve sinal de granizo:
  HDR (Aydin et al. 1986, banda S) = Z − f(ZDR), f = 27 se ZDR <= 0; 19·ZDR + 27 se 0 < ZDR <= 1,74; 60 se ZDR > 1,74.
  HDR > 0 com Z >= 50 dBZ indica granizo; HDR > 10, granizo mais provável. ZDR corrigido do viés de 0,6 dB.
  CC de 0,85 a 0,95 com Z >= 50 dBZ: chuva misturada com granizo em fusão (banda S).
Perfil por tira: fração de gates com Z máx >= 50 e >= 55 dBZ, com HDR > 0 e > 10, e mediana de Z máx; altura do feixe.
O feixe fica algumas centenas de metros acima do solo: granizo a essa altura não prova granizo no chão.
Saída: figuras/granizo_faixa.txt
"""
import math
import pathlib
import sys
import warnings

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
TRILHA = [(-15.5, -10.1), (-4.51, -9.55), (8.7, -10.2)]
B = np.polyfit([p[0] for p in TRILHA], [p[1] for p in TRILHA], 1)
HORAS = ("131205", "131804", "132404", "133004", "133604", "134204")
ZDR_VIES = 0.6
SAIDA = open(AQUI / "figuras" / "granizo_faixa.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def f_zdr(d):
    return np.where(d <= 0, 27.0, np.where(d <= 1.74, 19 * d + 27, 60.0))


def main():
    pr("# dist_km = distância à reta da trilha (positivo ao norte); trecho de 8 a 1 km a oeste do aeroporto")
    for idx in range(3):
        zmax = np.full((360, 2000), np.nan)
        hmax = np.full((360, 2000), np.nan)
        ccm = np.zeros((360, 2000), bool)
        quando = {}
        ele = None
        for h in HORAS:
            sz = ar.volume(h, "dBZ")[idx]
            ele = sz["ele_deg"]
            az = np.asarray(sz["azimuths"], "f8")
            f = {}
            for v in ("dBZ", "ZDR", "RhoHV"):
                sv = ar.volume(h, v)[idx]
                ia = np.array([int(np.abs(((np.asarray(sv["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in az])
                f[v] = sv["data"][ia].astype("f8")
            nb = min(x.shape[1] for x in f.values())
            Z, D, C = f["dBZ"][:, :nb], f["ZDR"][:, :nb] - ZDR_VIES, f["RhoHV"][:, :nb]
            HDR = np.where(Z >= 50, Z - f_zdr(D), np.nan)
            ai = np.round(az).astype(int) % 360
            for k in range(len(ai)):
                zmax[ai[k], :nb] = np.fmax(zmax[ai[k], :nb], Z[k])
                hmax[ai[k], :nb] = np.fmax(hmax[ai[k], :nb], HDR[k])
                ccm[ai[k], :nb] |= (Z[k] >= 50) & (C[k] >= .85) & (C[k] < .95)
            # quando a faixa teve Z >= 55
            rs = (np.arange(nb) + .5) * sz["rstep_km"]
            r = rs * math.cos(math.radians(ele))
            X = np.sin(np.radians(az))[:, None] * r[None, :]
            Y = np.cos(np.radians(az))[:, None] * r[None, :]
            dist = (Y - np.polyval(B, X)) / math.hypot(1, B[0])
            xa = X - ar.AX
            faixa = (dist >= .4) & (dist < 1.2) & (xa >= -8) & (xa <= -1)
            quando[h] = (int(faixa.sum()), np.nanmax(np.where(faixa, Z, np.nan)), np.mean(Z[faixa] >= 55),
                         np.mean(HDR[faixa] > 0))
        rstep = ar.volume(HORAS[0], "dBZ")[idx]["rstep_km"]
        rs = (np.arange(2000) + .5) * rstep
        r = rs * math.cos(math.radians(ele))
        azc = np.radians(np.arange(360))
        X = np.sin(azc)[:, None] * r[None, :]
        Y = np.cos(azc)[:, None] * r[None, :]
        dist = (Y - np.polyval(B, X)) / math.hypot(1, B[0])
        xa = X - ar.AX
        trecho = (xa >= -8) & (xa <= -1) & np.isfinite(zmax)
        alt = ar.alt_radar(np.broadcast_to(rs[None, :], X.shape), ele)
        pr(f"\n## elevação {ele:.1f}°")
        pr("hora_UTC", "n_gates_faixa", "Zmax_faixa", "frac_Z>=55", "frac_HDR>0")
        for h, (n, zm, f55, fh) in quando.items():
            pr(f"{h[:2]}:{h[2:4]}", n, f"{zm:.1f}", f"{f55:.3f}", f"{fh:.3f}")
        pr("dist_km", "n", "alt_feixe_km_acima_radar", "Zmax_mediana", "frac_Z>=50", "frac_Z>=55", "frac_HDR>0",
           "frac_HDR>10", "frac_CC_0,85-0,95")
        for d0 in np.arange(-3, 4, .25):
            m = trecho & (dist >= d0) & (dist < d0 + .25)
            if m.sum() < 5:
                continue
            pr(f"{d0 + .125:+.3f}", int(m.sum()), f"{np.median(alt[m]):.2f}", f"{np.nanmedian(zmax[m]):.1f}",
               f"{np.mean(zmax[m] >= 50):.2f}", f"{np.mean(zmax[m] >= 55):.2f}", f"{np.mean(hmax[m] > 0):.2f}",
               f"{np.mean(hmax[m] > 10):.2f}", f"{np.mean(ccm[m]):.2f}")
        for nome, m in (("FAIXA 0,4–1,2 km", trecho & (dist >= .4) & (dist < 1.2)),
                        ("FUNDO −3 a −0,5 e 2 a 4 km", trecho & (((dist >= -3) & (dist < -.5)) | ((dist >= 2) & (dist < 4))))):
            pr(f"RESUMO {ele:.1f}° {nome}: n {int(m.sum())}, Z>=55 {np.mean(zmax[m] >= 55):.2f}, HDR>0 {np.mean(hmax[m] > 0):.2f}, "
               f"HDR>10 {np.mean(hmax[m] > 10):.2f}, CC 0,85–0,95 com Z>=50 {np.mean(ccm[m]):.2f}")


if __name__ == "__main__":
    main()
