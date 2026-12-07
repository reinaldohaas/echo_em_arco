# -*- coding: utf-8 -*-
r"""Radiossondagens de 4/11/2026 perto de Chapecó, com a análise de Emanuel do tarefa-meso (a do granizo gigante).

Foz do Iguaçu (SBFI, 83827) é a mais próxima do evento. As demais servem de comparação e entram só se o Wyoming as tiver.
Para cada sondagem: os índices de gfs_ambiente.py (MetPy) e, para Foz, o Skew-T e as matrizes de flutuabilidade do
programa wyoming.f de Kerry Emanuel (metpack do repositório reinaldohaas/tarefa-meso).
O DCAPE vem do MetPy; o do wyoming.f não é usado.
Uso: python ambiente\sondagem_foz.py CAMINHO_DO_METPACK
Saída: ambiente/figuras/sondagens.txt e ambiente/sondagens/<estação>_<data>/
"""
import math
import pathlib
import sys
import time

import numpy as np
from metpy.units import units

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, sys.argv[1])
from getsounding_wyoming import getsounding_wyoming  # noqa: E402
from gfs_ambiente import indices  # noqa: E402
from skewt import skewt  # noqa: E402
from tcon_emanuel import tcon_emanuel  # noqa: E402

CHAPECO = (-27.134, -52.66)
ESTACOES = {83827: ("Foz do Iguaçu", -25.60, -54.49), 83840: ("Curitiba", -25.53, -49.17),
            83899: ("Florianópolis", -27.67, -48.55), 83971: ("Porto Alegre", -29.99, -51.17),
            83937: ("Santa Maria", -29.72, -53.70), 83928: ("Uruguaiana", -29.78, -57.03),
            87155: ("Resistencia", -27.45, -59.05)}
HORAS = ((2026, 11, 4, 0), (2026, 11, 4, 12))
CHAVES = ("SBCAPE", "SBCIN", "MLCAPE", "MLCIN", "MUCAPE", "MUCIN", "DCAPE", "w_max_DCAPE", "dThetaE_K", "PW_mm", "LCL_m", "Z0C_m",
          "ZTw0_m", "LR75_Kkm", "shear_0-1km", "shear_0-3km", "shear_0-6km", "vento_3-6km", "dir_3-6km", "vmax_0-6km", "z_vmax_m")


def km(a, b):
    return math.hypot((a[0] - b[0]) * 111.1, (a[1] - b[1]) * 111.3 * math.cos(math.radians((a[0] + b[0]) / 2)))


def perfil(d):
    """Colunas do Wyoming -> entradas de indices(): ordena, tira níveis repetidos e afina para ~5 hPa."""
    d = d[np.all(np.isfinite(d[:, [0, 1, 2, 3, 6, 7]]), axis=1)]
    d = d[np.argsort(-d[:, 0])]
    fica, ult = [], None
    for k, p in enumerate(d[:, 0]):
        if ult is None or ult - p >= 5:
            fica.append(k)
            ult = p
    d = d[fica]
    vel = d[:, 7] / 1.943844
    u, v = -vel * np.sin(np.radians(d[:, 6])), -vel * np.cos(np.radians(d[:, 6]))
    return (d[:, 0] * units.hPa, (d[:, 1] - d[0, 1]) * units.m, d[:, 2] * units.degC, np.minimum(d[:, 3], d[:, 2]) * units.degC,
            u * units("m/s"), v * units("m/s"))


def main():
    with open(AQUI / "figuras" / "sondagens.txt", "w", encoding="utf-8") as fh:
        def pr(*a):
            print(*a, flush=True)
            print(*a, file=fh, flush=True)
        for est, (nome, la, lo) in ESTACOES.items():
            for a, m, d, h in HORAS:
                pasta = AQUI / "sondagens" / f"{est}_{a}{m:02d}{d:02d}_{h:02d}"
                pasta.mkdir(parents=True, exist_ok=True)
                for _ in range(4):
                    dados, _h, ok, fonte = getsounding_wyoming(est, a, m, d, h, src="BUFR", pasta_saida=str(pasta))
                    if ok:
                        break
                    time.sleep(8)
                rot = f"{nome} ({est}), {d:02d}/{m:02d}/{a} {h:02d} UTC, a {km(CHAPECO, (la, lo)):.0f} km de Chapecó"
                if not ok:
                    pr(f"\n## {rot}: sem dados")
                    continue
                P, Z, T, Td, U, V = perfil(dados)
                pr(f"\n## {rot}; {len(P)} níveis, {P.m[0]:.0f} a {P.m[-1]:.0f} hPa; superfície T {T.m[0]:.1f} Td {Td.m[0]:.1f}")
                try:
                    r = indices(P, Z, T, Td, U, V)
                    pr("  " + "; ".join(f"{k} {r[k]:.1f}" for k in CHAVES))
                except Exception as e:  # noqa: BLE001
                    pr("  índices falharam:", type(e).__name__, e)
                pr("  z_km: T Td vento dir | " + " | ".join(
                    f"{z / 1000:.1f}: {np.interp(z, Z.m, T.m):.1f} {np.interp(z, Z.m, Td.m):.1f} "
                    f"{math.hypot(np.interp(z, Z.m, U.m), np.interp(z, Z.m, V.m)):.0f} "
                    f"{math.degrees(math.atan2(-np.interp(z, Z.m, U.m), -np.interp(z, Z.m, V.m))) % 360:.0f}"
                    for z in (0, 250, 500, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 8000) if z <= Z.m[-1]))
                if est == 83827:
                    bom = np.all(np.isfinite(dados[:, [0, 2, 4]]), axis=1)
                    skewt(dados[bom, 0], dados[bom, 2], dados[bom, 4] / 100, title=rot, savepath=str(pasta / "skewt.png"))
                    c = tcon_emanuel(str(pasta), rot)["cape"]
                    i, j = int(np.argmax(c[:, 5])), int(np.argmax(c[:, 6]))
                    pr(f"  Emanuel: CAPE reversível superfície {c[0, 5]:.0f}, máx {c[i, 5]:.0f} (origem {c[i, 0]:.0f} hPa); "
                       f"pseudoadiabática superfície {c[0, 6]:.0f}, máx {c[j, 6]:.0f} (origem {c[j, 0]:.0f} hPa)")


if __name__ == "__main__":
    main()
