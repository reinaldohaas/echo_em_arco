# -*- coding: utf-8 -*-
r"""A faixa de queda de NDVI de 2026 já aparecia em outros anos, no mesmo período (out. → nov.)?

Se aparece em anos sem o temporal, é relevo ou uso do solo (colheita na mesma época), não dano do dia 4/11/2026.
Uso:
  python satelite\faixa_outros_anos.py listar 2025          lista as cenas de 1/10 a 30/11 com a fração limpa no trecho
  python satelite\faixa_outros_anos.py perfil ANTES DEPOIS ...  perfis para pares de datas (AAAA-MM-DD AAAA-MM-DD ...)
Perfil: trecho rural de 8 a 1 km a oeste do aeroporto, fração de pixels com ΔNDVI < −0,15 em tiras de 250 m paralelas
à reta da trilha do radar, em todos os pixels e nos pixels com NDVI >= 0,80 na cena de antes (vegetação densa).
Saída: satelite/figuras/sentinel2/faixa_outros_anos.txt (acrescenta)
Requer o venv com rasterio.
"""
import json
import math
import pathlib
import sys
import urllib.request

import numpy as np
from pyproj import Transformer

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import sentinel2_rastro as s2  # noqa: E402

SAIDA = AQUI / "figuras" / "sentinel2" / "faixa_outros_anos.txt"


def pr(*a):
    print(*a, flush=True)
    with open(SAIDA, "a", encoding="utf-8") as fh:
        print(*a, file=fh)


def geometria(w, h, lim):
    tr = Transformer.from_crs("EPSG:4326", s2.CRS_UTM, always_xy=True)
    tx, ty = tr.transform([s2.RAD[0] + x / s2.KX for _, x, _ in s2.TRILHA], [s2.RAD[1] + y / s2.KY for _, _, y in s2.TRILHA])
    ax_, _ = tr.transform(*s2.AERO)
    b = np.polyfit(tx, ty, 1)
    X, Y = np.meshgrid(lim[0] + (np.arange(w) + .5) * s2.RES, lim[3] - (np.arange(h) + .5) * s2.RES)
    return (Y - np.polyval(b, X)) / math.hypot(1, b[0]) / 1000.0, (X - ax_) / 1000.0


def listar(ano):
    q = {"collections": ["sentinel-2-l2a"], "bbox": list(s2.BBOX), "datetime": f"{ano}-10-01T00:00:00Z/{ano}-11-30T23:59:59Z", "limit": 100}
    r = urllib.request.Request(s2.STAC + "/search", json.dumps(q).encode(), {"Content-Type": "application/json"})
    feats = json.load(urllib.request.urlopen(r, timeout=60))["features"]
    datas = sorted({f["properties"]["datetime"][:10] for f in feats})
    transf, w, h, lim = s2.grade()
    dist, xk = geometria(w, h, lim)
    trecho = (xk >= -8) & (xk <= -1) & (dist >= -3) & (dist < 4)
    pr(f"# cenas de {ano}: fração limpa (SCL 4–7) no trecho de 8 a 1 km a oeste, de −3 a +4 km da trilha")
    for d in datas:
        scl = s2.ler(s2.itens(d), "scl", transf, w, h, lim, nearest=True)
        cob = np.isfinite(scl[trecho]).mean()
        limpo = np.isin(scl[trecho], (4, 5, 6, 7)).mean()
        pr(d, f"cobertura {cob:.2f}", f"limpo {limpo:.2f}")


def perfil(antes, depois):
    transf, w, h, lim = s2.grade()
    dist, xk = geometria(w, h, lim)
    dd = {}
    for d in (antes, depois):
        dd[d] = {k: s2.ler(s2.itens(d), k, transf, w, h, lim, nearest=(k == "scl")) for k in ("red", "nir", "scl")}
    nd = {d: (v["nir"] - v["red"]) / (v["nir"] + v["red"]) for d, v in dd.items()}
    ok = np.isin(dd[antes]["scl"], (4, 5, 6, 7)) & np.isin(dd[depois]["scl"], (4, 5, 6, 7))
    dnd = np.where(ok, nd[depois] - nd[antes], np.nan)
    trecho = (xk >= -8) & (xk <= -1) & np.isfinite(dnd)
    densa = nd[antes] >= .80
    pr(f"\n# {antes} → {depois}: fração com ΔNDVI < −0,15, de 8 a 1 km a oeste do aeroporto")
    pr("dist_km  n_todos  perda_todos  n_densa  perda_densa")
    for d0 in np.arange(-3, 4, .25):
        m = trecho & (dist >= d0) & (dist < d0 + .25)
        md = m & densa
        pr(f"{d0 + .125:+.3f}  {int(m.sum()):6d}  {np.mean(dnd[m] < -.15) if m.sum() else float('nan'):.3f}  "
           f"{int(md.sum()):6d}  {np.mean(dnd[md] < -.15) if md.sum() > 50 else float('nan'):.3f}")
    faixa = trecho & (dist >= .5) & (dist < 1.25)
    fundo = trecho & (((dist >= -3) & (dist < -.5)) | ((dist >= 2) & (dist < 4)))
    for nome, m in (("todos", None), ("densa", densa)):
        f_ = faixa if m is None else faixa & m
        g_ = fundo if m is None else fundo & m
        a, z = np.mean(dnd[f_] < -.15), np.mean(dnd[g_] < -.15)
        pr(f"RESUMO {antes}→{depois} {nome}: faixa {a:.3f} ({int(f_.sum())} px), fundo {z:.3f} ({int(g_.sum())} px), razão {a / max(z, 1e-9):.1f}")


if __name__ == "__main__":
    if sys.argv[1] == "listar":
        for ano in sys.argv[2:]:
            listar(ano)
    else:
        for i in range(2, len(sys.argv), 2):
            perfil(sys.argv[i], sys.argv[i + 1])
