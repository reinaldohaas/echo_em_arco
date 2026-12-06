# -*- coding: utf-8 -*-
r"""Que componente do vento o Doppler mede sobre a faixa de dano?

A faixa do Sentinel-2 vai quase de oeste para leste, de 0,4 a 1,2 km ao norte da reta da trilha do radar.
Em trechos de 2 km ao longo dela, a 0,5°, calcula o azimute do feixe visto do radar e quanto de um vento de oeste
(soprando para leste, ao longo da faixa) e de um vento de sul ou norte (perpendicular à faixa) entra na velocidade radial:
  Vr = u·sen(az) + v·cos(az), com u para leste e v para norte.
Depois compara com a velocidade radial corrigida (v_qc) às 13:24, 13:30 e 13:36 UTC: mediana e percentis 10 e 90
dos gates do trecho, e o vento de oeste que explicaria a mediana sozinho (u = Vr / sen az), quando |sen az| > 0,3.
Positivo = afastando-se do radar.
Saída: figuras/geometria_feixe_faixa.txt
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
TRECHOS = [(a, a + 2) for a in range(-8, 12, 2)]   # km a leste do aeroporto
HORAS = ("132404", "133004", "133604")
SAIDA = open(AQUI / "figuras" / "geometria_feixe_faixa.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def main():
    pr("# geometria: centro do trecho na faixa (0,8 km ao norte da reta)")
    pr("trecho_km", "dist_radar_km", "azimute", "fração_u(sen az)", "fração_v(cos az)")
    for a, b in TRECHOS:
        xc = ar.AX + (a + b) / 2
        yc = np.polyval(B, xc) + 0.8
        az = math.degrees(math.atan2(xc, yc)) % 360
        pr(f"{a:+d} a {b:+d}", f"{math.hypot(xc, yc):.1f}", f"{az:.0f}°", f"{math.sin(math.radians(az)):+.2f}",
           f"{math.cos(math.radians(az)):+.2f}")
    for h in HORAS:
        s, _, Vq, vn, _, _ = ar.v_qc(h, 0)
        x, y, r = ar.geom(s, Vq.shape[1])
        dist = (y - np.polyval(B, x)) / math.hypot(1, B[0])
        xa = x - ar.AX
        pr(f"# {h[:2]}:{h[2:4]} UTC, 0,5°, Nyquist {vn:.1f} m/s")
        pr("trecho_km", "n", "Vr_p10", "Vr_mediana", "Vr_p90", "u_que_explica_a_mediana")
        for a, b in TRECHOS:
            m = (dist >= .4) & (dist <= 1.2) & (xa >= a) & (xa < b) & np.isfinite(Vq)
            if m.sum() < 5:
                pr(f"{a:+d} a {b:+d}", int(m.sum()), "", "", "", "")
                continue
            v = Vq[m]
            sen = np.sin(np.arctan2(x[m], y[m])).mean()
            med = np.median(v)
            u = f"{med / sen:+.1f}" if abs(sen) > .3 else "feixe quase N-S"
            pr(f"{a:+d} a {b:+d}", int(m.sum()), f"{np.percentile(v, 10):+.1f}", f"{med:+.1f}",
               f"{np.percentile(v, 90):+.1f}", u)


if __name__ == "__main__":
    main()
