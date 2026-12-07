# -*- coding: utf-8 -*-
r"""Sondagem de Foz (04/11/2026 12 UTC) com a superfície observada em Chapecó, 30 min antes da linha.

Superfície: METAR de SBCH das 13 UTC (25/24 °C, 360° 16 kt com rajada de 36 kt; item 22 do checklist), a ~654 m de altitude.
Acima de 1000 m ao nível do mar, o perfil observado em Foz, 250 km a noroeste. É uma estimativa: o ar em altitude sobre
Chapecó pode ser outro. Os METAR arredondam a 1 °C, por isso a faixa de Td (23 a 24 °C) e T (25 a 26 °C).
Td de 21 °C é o limite baixo: o do ar de Foz na mesma altitude (~650 m), caso o Td do METAR esteja alto demais.
Uso: python ambiente\sondagem_modificada.py CAMINHO_DO_METPACK  (depois de sondagem_foz.py)
Saída: ambiente/figuras/sondagem_modificada.txt
"""
import pathlib
import sys

import numpy as np
from metpy.units import units

import sondagem_foz as sf

AQUI = pathlib.Path(__file__).resolve().parent
CHAVES = ("SBCAPE", "SBCIN", "MLCAPE", "MLCIN", "MUCAPE", "DCAPE", "w_max_DCAPE", "dThetaE_K", "LCL_m", "shear_0-1km", "shear_0-3km",
          "shear_0-6km", "vento_3-6km", "Z0C_m", "ZTw0_m")

if __name__ == "__main__":
    d, _, ok, fonte = sf.getsounding_wyoming(83827, 2026, 11, 4, 12, src="BUFR", pasta_saida=str(AQUI / "sondagens" / "83827_20261104_12"))
    d = d[np.all(np.isfinite(d[:, [0, 1, 2, 3, 6, 7]]), axis=1)]
    alto = d[d[:, 1] >= 1000]
    ps = float(np.exp(np.interp(654, d[:, 1], np.log(d[:, 0]))))
    with open(AQUI / "figuras" / "sondagem_modificada.txt", "w", encoding="utf-8") as fh:
        for t, td in ((25, 24), (25, 23), (26, 23), (25, 21)):
            sup = np.full((1, d.shape[1]), np.nan)
            sup[0, [0, 1, 2, 3, 6, 7]] = ps, 654, t, td, 360, 16
            r = sf.indices(*sf.perfil(np.vstack([sup, alto])))
            for f in (sys.stdout, fh):
                print(f"superfície {ps:.0f} hPa {t}/{td} °C: " + "; ".join(f"{k} {r[k]:.0f}" for k in CHAVES), file=f, flush=True)
