# -*- coding: utf-8 -*-
r"""Figura 5 do artigo: do que é feito o eco forte (Z >= 50 dBZ) em cada altura, antes e depois de a linha chegar ao aeroporto.

Usa radar/figuras/granizo_fusao.csv (analise_granizo_fusao.py), região "trilha" (6 km em torno do núcleo). Soma os gates dos
volumes de cada período; mostra só camadas com 20 gates ou mais. ZDR: mediana de cada volume (5 gates ou mais); a linha é a
mediana dos volumes e a faixa, o mínimo e o máximo.
Saídas: artigo/figuras_pt/fig5_hidrometeoros.png e artigo/figuras_en/fig5_hydrometeor_classes.png (17,2 cm, 400 dpi).
"""
import csv
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
ANTES, DEPOIS = ("13:06", "13:12", "13:18", "13:24"), ("13:30", "13:36", "13:42", "13:48")
COR = {"GS": "#2b6cb0", "GF": "#e08a1e", "CH": "#2f8f5b", "nc": "#e3e5e8"}
TXT = {
    "pt": {"a": "(a) 10:06 a 10:24\nantes do aeroporto", "b": "(b) 10:30 a 10:48\ndo aeroporto em diante", "c": "(c) ZDR do eco forte",
           "GS": "granizo seco ou graupel", "GF": "granizo derretendo ou chuva com granizo", "CH": "chuva de gotas grandes", "nc": "outros",
           "x": "Parcela do eco forte (%)", "y": "Altura acima do radar (km)", "z": "ZDR corrigido (dB)", "f": "fusão", "l": ("10:06–10:24", "10:30–10:48")},
    "en": {"a": "(a) 10:06 to 10:24\nbefore the airport", "b": "(b) 10:30 to 10:48\nfrom the airport onward", "c": "(c) ZDR of the strong echo",
           "GS": "dry hail or graupel", "GF": "melting hail or rain with hail", "CH": "big-drop rain", "nc": "other",
           "x": "Share of the strong echo (%)", "y": "Height above radar (km)", "z": "Corrected ZDR (dB)", "f": "melting", "l": ("10:06–10:24", "10:30–10:48")}}
with open(AQUI.parent / "radar/figuras/granizo_fusao.csv", encoding="utf-8") as f:
    L = [r for r in csv.DictReader(f) if r["regiao"] == "trilha"]
B = np.arange(0, 8, .5)


def soma(horas, k, b):
    return sum(int(r[k]) for r in L if r["hora"] in horas and float(r["base_km"]) == b)


for lang, t in TXT.items():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(6.77, 3.9), sharey=True, gridspec_kw={"width_ratios": [1, 1, .85]})
    for a, horas, n in zip(ax, (ANTES, DEPOIS), "ab"):
        for b in B:
            tot = soma(horas, "n_Z50", b)
            if tot < 20:
                continue
            x = 0
            for k in ("GS", "GF", "CH", "nc"):
                v = 100 - x if k == "nc" else 100 * soma(horas, k, b) / tot
                a.barh(b + .25, v, .42, left=x, color=COR[k])
                x += v
            if lang == "pt":
                print(n, b, tot, *(round(100 * soma(horas, k, b) / tot) for k in ("GS", "GF", "CH", "AN")))
        a.set(xlim=(0, 100), xlabel=t["x"], xticks=[0, 25, 50, 75, 100])
        a.set_title(t[n], fontsize=8.5, loc="left")
    for horas, c, r in zip((ANTES, DEPOIS), ("#111827", "#b3261e"), t["l"]):
        q = [(b + .25, [float(l["ZDRc_med_Z50"]) for l in L if l["hora"] in horas and float(l["base_km"]) == b and int(l["n_Z50"]) >= 5 and l["ZDRc_med_Z50"]]) for b in B]
        q = [(h, v) for h, v in q if len(v) >= 2]
        h = [p[0] for p in q]
        ax[2].fill_betweenx(h, [min(p[1]) for p in q], [max(p[1]) for p in q], color=c, alpha=.15, lw=0)
        ax[2].plot([np.median(p[1]) for p in q], h, "-o", ms=3, lw=1.5, color=c, label=r)
    ax[2].set(xlabel=t["z"])
    ax[2].set_xticks([0, .5, 1, 1.5], ["0", "0,5", "1,0", "1,5"] if lang == "pt" else ["0", "0.5", "1.0", "1.5"])
    ax[2].set_title(t["c"], fontsize=8.5, loc="left")
    ax[2].legend(frameon=False, fontsize=7.5, loc="upper right")
    for i, a in enumerate(ax):
        a.axhspan(3.0, 4.1, color="#38bdf8", alpha=.16, lw=0, zorder=0)
        for y in (3.0, 4.1):
            a.axhline(y, color="#0369a1", lw=.8, ls="--")
    ax[2].text(.03, 3.55, t["f"], transform=ax[2].get_yaxis_transform(), ha="left", va="center", color="#0369a1", fontsize=8)
    ax[0].set(ylim=(0, 7.5), ylabel=t["y"])
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=COR[k]) for k in COR], [t[k] for k in COR], ncol=4, loc="lower center", frameon=False, fontsize=7.5, columnspacing=1.2, handlelength=1.2)
    fig.tight_layout(rect=(0, .06, 1, 1))
    fig.savefig(AQUI / ("figuras_pt/fig5_hidrometeoros.png" if lang == "pt" else "figuras_en/fig5_hydrometeor_classes.png"), dpi=400)
