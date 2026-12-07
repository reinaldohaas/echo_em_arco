# -*- coding: utf-8 -*-
r"""Junta modelo.html com as medidas de arco.json (extrair_arco.py) e grava eco_em_arco.html. Eixos em km do aeroporto."""
import csv
import json
import math
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "radar"))
import analise_rotacao as ar  # noqa: E402

km = lambda lon, lat: [round((lon - ar.RAD_LON) * 111.32 * math.cos(math.radians(ar.RAD_LAT)) - ar.AX, 2),  # noqa: E731
                       round((lat - ar.RAD_LAT) * 111.132 - ar.AY, 2)]
A = json.loads((AQUI / "arco.json").read_text(encoding="utf-8"))
TRILHA = [(-15.5, -10.1), (-4.51, -9.55), (8.7, -10.2)]
with open(AQUI.parent / "radar/figuras/mapa_danos_medidas.csv", encoding="utf-8") as f:
    bairros = [[b["bairro"], *km(float(b["lon"]), float(b["lat"]))] for b in csv.DictReader(f)]
dados = {"v": {h: {"b": v["borda"], "p": v["apice"], "f": v["flecha"], "c": v["corda"]} for h, v in A.items()},
         "lat": [v["x_lat_aeroporto"] for v in A.values()], "g": A["1330"]["gates"], "n": bairros,
         "t": [round(float(c), 4) for c in np.polyfit([p[0] - ar.AX for p in TRILHA], [p[1] - ar.AY for p in TRILHA], 1)],
         "r": [round(-ar.AX, 2), round(-ar.AY, 2)], "e": km(-52.63583, -27.08528)}
html = (AQUI / "modelo.html").read_text(encoding="utf-8").replace("/*DADOS*/", json.dumps(dados, ensure_ascii=False, separators=(",", ":")))
(AQUI / "eco_em_arco.html").write_text(html, encoding="utf-8", newline="\n")
print(len(html), {k: dados[k] for k in ("lat", "n", "t", "r", "e")})
