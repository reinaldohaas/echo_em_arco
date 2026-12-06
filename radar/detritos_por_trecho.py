# -*- coding: utf-8 -*-
r"""Onde aparece a assinatura de CC baixo (Z >= 45 dBZ e CC < 0,85) ao longo da faixa de dano do Sentinel-2?

Testa se os detritos vêm da área construída (telhados, aeroporto) ou da mata derrubada a oeste do aeroporto.
Conta os gates a 0,5°, 0,9° e 1,3° em três trechos da faixa (de 0 a 2 km ao norte da reta da trilha do radar):
  mata_oeste  de 8 a 1 km a oeste do aeroporto (mata derrubada no Sentinel-2)
  aeroporto   de 1 km a oeste a 2 km a leste do aeroporto
  urbano      de 2 a 12 km a leste do aeroporto (bairros citados pela Defesa Civil)
Saída: figuras/detritos_por_trecho.txt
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
HORAS = ("131804", "132404", "133004", "133604", "134204")
TRILHA = [(-15.5, -10.1), (-4.51, -9.55), (8.7, -10.2)]  # km do radar (mapa_danos_trilha.py)
B = np.polyfit([p[0] for p in TRILHA], [p[1] for p in TRILHA], 1)
TRECHOS = {"mata_oeste": (-8, -1), "aeroporto": (-1, 2), "urbano": (2, 12)}
SAIDA = open(AQUI / "figuras" / "detritos_por_trecho.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def main():
    pr("hora_UTC", "elev", *(f"{k}_n_detritos" for k in TRECHOS), *(f"{k}_n_Z45" for k in TRECHOS))
    for h in HORAS:
        z, cc = ar.volume(h, "dBZ"), ar.volume(h, "RhoHV")
        for idx in range(min(3, len(z), len(cc))):
            sz, sc = z[idx], cc[idx]
            az = np.radians(np.asarray(sz["azimuths"], "f8"))
            nb = min(sz["data"].shape[1], sc["data"].shape[1])
            r = (np.arange(nb) + .5) * sz["rstep_km"] * math.cos(math.radians(sz["ele_deg"]))
            X = np.sin(az)[:, None] * r[None, :]
            Y = np.cos(az)[:, None] * r[None, :]
            Z = sz["data"][:, :nb].astype("f8")
            # CC no mesmo azimute (os raios dos dois campos podem diferir em ordem)
            ia = np.array([int(np.abs(((np.asarray(sc["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in np.degrees(az)])
            C = sc["data"][ia, :nb].astype("f8")
            dist = (Y - np.polyval(B, X)) / math.hypot(1, B[0])
            xa = X - ar.AX
            base = (dist >= 0) & (dist <= 2) & (Z >= 45)
            det = base & (C < .85)
            nd = [int((det & (xa >= a) & (xa < b)).sum()) for a, b in TRECHOS.values()]
            nz = [int((base & (xa >= a) & (xa < b)).sum()) for a, b in TRECHOS.values()]
            pr(f"{h[:2]}:{h[2:4]}", sz["ele_deg"], *nd, *nz)


if __name__ == "__main__":
    main()
