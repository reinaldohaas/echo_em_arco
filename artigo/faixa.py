# -*- coding: utf-8 -*-
"""Faixa de danos: as duas linhas de satelite/planet/faixa_dano.kmz, projetadas nas coordenadas de cada figura do artigo.

As linhas são paralelas à reta da trilha do radar, 0,4 e 1,2 km ao norte dela, retas em UTM 22S como no KMZ.
A queda de NDVI foi medida de 8 km a oeste até o aeroporto; a leste, as linhas só indicam o alinhamento.
Nas figuras de radar, a projeção é azimutal equidistante centrada no radar.
"""
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.lines import Line2D
from pyproj import Transformer

# extremos oeste e leste de cada linha no KMZ (longitude, latitude)
LINHAS = (((-52.821761, -27.133720), (-52.478268, -27.135482)),  # 0,4 km ao norte da reta
          ((-52.821644, -27.126501), (-52.478173, -27.128262)))  # 1,2 km ao norte da reta
RAD = (-52.60374, -27.04879)
COR = "#ffe600"
_KM = Transformer.from_crs("EPSG:4326", f"+proj=aeqd +lat_0={RAD[1]} +lon_0={RAD[0]} +datum=WGS84 +units=km", always_xy=True)
_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32722", always_xy=True)


def km_radar(lo, la):
    return _KM.transform(lo, la)


def utm(lo, la):
    return _UTM.transform(lo, la)


def linhas():
    """As duas bordas, com 50 pontos cada, em longitude e latitude."""
    for (o, e) in LINHAS:
        (x0, y0), (x1, y1) = utm(*o), utm(*e)
        yield _UTM.transform(np.linspace(x0, x1, 50), np.linspace(y0, y1, 50), direction="INVERSE")


def desenhar(ax, f=lambda lo, la: (lo, la), lw=.8, z=7, casca=.7):
    """f projeta longitude e latitude no eixo."""
    for lo, la in linhas():
        ax.plot(*f(lo, la), color=COR, lw=lw, path_effects=[pe.Stroke(linewidth=lw + casca, foreground="black"), pe.Normal()], zorder=z, scalex=False, scaley=False)


def no_corte(x, y):
    """Distâncias ao radar (km) em que a direção (x, y) cruza as duas linhas."""
    r = []
    for lo, la in linhas():
        X, Y = km_radar(lo, la)
        k = np.interp(0, (c := X * y - Y * x) * np.sign(c[-1] - c[0]), np.arange(len(X)))
        r.append(float(np.hypot(np.interp(k, np.arange(len(X)), X), np.interp(k, np.arange(len(X)), Y))))
    return sorted(r)


def rotulo(pt):
    return "Faixa de danos" if pt else "Damage swath"


def marca():
    return Line2D([], [], color=COR, lw=1, path_effects=[pe.Stroke(linewidth=1.7, foreground="black"), pe.Normal()])
