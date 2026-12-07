# -*- coding: utf-8 -*-
r"""O CC baixo sobre o aeroporto às 13:30 UTC é granizo ou detritos?

Gates a menos de 4 km do aeroporto, da elevação de 0,5° a 3,1°, em três grupos:
  CC baixo    CC < 0,85 e Z >= 35 dBZ;
  chuva       CC >= 0,95 e Z >= 50 dBZ;
  núcleo      Z >= 55 dBZ, qualquer CC.
Para cada grupo: número de gates e medianas de Z, CC, ZDR (corrigido do viés de 0,6 dB) e KDP. Altura do feixe acima do radar (radar a 822 m,
aeroporto ~170 m abaixo).
Granizo em fusão misturado com chuva baixa o CC (0,85–0,95 na banda S) onde Z é mais alto e aparece na coluna até o solo;
detritos dão CC < 0,8 com Z moderado e ZDR baixo e ruidoso, perto do solo.
Saída: figuras/cc_baixo_granizo.txt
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
H = "133004"
SAIDA = open(AQUI / "figuras" / "cc_baixo_granizo.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def main():
    pr("elev", "alt_km_acima_radar", "grupo", "n", "Z", "CC", "ZDR", "KDP")
    for idx in range(6):
        s = ar.volume(H, "dBZ")[idx]
        az = np.asarray(s["azimuths"], "f8")
        f = {}
        for v in ("dBZ", "RhoHV", "ZDR", "KDP"):
            sv = ar.volume(H, v)[idx]
            ia = np.array([int(np.abs(((np.asarray(sv["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in az])
            f[v] = sv["data"][ia].astype("f8") - (.6 if v == "ZDR" else 0)
        nb = min(x.shape[1] for x in f.values())
        f = {k: v[:, :nb] for k, v in f.items()}
        rs = (np.arange(nb) + .5) * s["rstep_km"]
        r = rs * math.cos(math.radians(s["ele_deg"]))
        X = np.sin(np.radians(az))[:, None] * r[None, :] - ar.AX
        Y = np.cos(np.radians(az))[:, None] * r[None, :] - ar.AY
        perto = np.hypot(X, Y) < 4
        alt = ar.alt_radar(rs, s["ele_deg"])[int(np.median(np.nonzero(perto)[1]))]
        grupos = {"CC baixo": perto & (f["RhoHV"] < .85) & (f["dBZ"] >= 35),
                  "chuva": perto & (f["RhoHV"] >= .95) & (f["dBZ"] >= 50),
                  "núcleo Z>=55": perto & (f["dBZ"] >= 55)}
        for g, m in grupos.items():
            med = [f"{np.nanmedian(f[k][m]):.2f}" if m.sum() else "" for k in ("dBZ", "RhoHV", "ZDR", "KDP")]
            pr(f"{s['ele_deg']:.1f}", f"{alt:.2f}", g, int(m.sum()), *med)


if __name__ == "__main__":
    main()
