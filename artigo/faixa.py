# -*- coding: utf-8 -*-
"""Faixa de danos (queda de NDVI nas árvores perenes), com o mesmo traço em todas as figuras do artigo.

De 0,25 a 1,25 km ao norte da reta da trilha do radar (satelite/figuras/sentinel2/arvores_perenes.txt).
Medida de 8 km a oeste até o aeroporto (linha contínua). A leste é só o prolongamento da mesma faixa, sem medida (tracejada).
"""
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.lines import Line2D

TRILHA = [(-15.5, -10.1), (-4.51, -9.55), (8.7, -10.2)]  # km do radar, 10:24, 10:30 e 10:36
B, A = np.polyfit(*zip(*TRILHA), 1)
XA = -4.55  # aeroporto, km a leste do radar
SUL, NORTE, OESTE, LESTE = .25, 1.25, -8.0, 13.25  # LESTE: posição do núcleo às 10:36
COR = "#ffe600"
CASCA = [pe.Stroke(linewidth=2.9, foreground="black"), pe.Normal()]


def reta(x):
    return A + B * np.asarray(x, float)


def desenhar(ax, f=lambda x, y: (x, y), leste=None, lw=1.4, z=7):
    """f converte km do radar em coordenadas do eixo; leste: até quantos km do aeroporto vai o prolongamento."""
    pf = [pe.Stroke(linewidth=lw + 1.3, foreground="black"), pe.Normal()]
    o, e = XA + OESTE, XA
    x = np.array([e, o, o, e, e] if not leste else [e, o, o, e])
    y = reta(x) + np.array([SUL, SUL, NORTE, NORTE, SUL][:len(x)])
    ax.plot(*f(x, y), color=COR, lw=lw, path_effects=pf, zorder=z, solid_joinstyle="miter", scalex=False, scaley=False)
    if leste:
        x = np.array([e, XA + leste])
        for d in (SUL, NORTE):
            ax.plot(*f(x, reta(x) + d), color=COR, lw=lw, ls=(0, (3.5, 2.2)), path_effects=pf, zorder=z, dash_capstyle="butt", scalex=False, scaley=False)


def perfil(ax):
    ax.axvspan(SUL, NORTE, color=COR, alpha=.3, lw=0, zorder=0)


def rotulo(pt):
    return "Faixa de danos" if pt else "Damage swath"


def rotulo_leste(pt):
    return "Prolongamento da faixa, sem medida" if pt else "Extension of the swath, not measured"


def marca(leste=False):
    return Line2D([], [], color=COR, lw=1.4, ls=(0, (3.5, 2.2)) if leste else "-", path_effects=CASCA)
