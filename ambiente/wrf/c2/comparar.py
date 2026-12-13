# -*- coding: utf-8 -*-
r"""Compara uma rodada do WRF (d03) com o radar de Chapecó, pelos critérios do LEIA.md.

A mesma medida da linha é aplicada ao modelo (REFD_MAX) e ao radar (máximo da coluna), na grade do d03 (1 km), com mediana 3x3: pixels >= 45 dBZ, unidos quando
a falha é de até 2 km; comprimento = maior distância entre dois pontos do objeto; flecha = quanto a borda leste avança além da reta
entre as suas pontas (positiva: convexa para leste).
A C0, sem linha em arco, também passa no critério 1 por pouco (100 a 120 km; radar, 200 a 275 km). Por isso foi acrescentado, antes de ver a C2,
o FSS (Roberts e Lean, 2008) de 45 dBZ contra o radar: 0 = nenhuma coincidência, 1 = perfeita, com vizinhança de 20 e 40 km.
Uso: python ambiente\wrf\c2\comparar.py <recorte_2d_d03.nc> <nome> <figura.png>
"""
import math
import os
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import shapefile
from matplotlib.collections import LineCollection
from scipy.ndimage import binary_closing, label, median_filter, uniform_filter
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.distance import pdist

RAIZ = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "radar"))
from leitor_vol_chapeco import ler_volume_rainbow, polar_para_latlon  # noqa: E402

EST = (-52.635, -27.085)   # estação do INMET e da Epagri em Chapecó
K = 111.2
arq, nome, fig_out = sys.argv[1:4]
D = netCDF4.Dataset(arq)
J = (slice(30, 270), slice(150, 450)) if len(D.dimensions["west_east"]) == 450 else (slice(None), slice(None))  # d03 da C3: mesma janela da C1 e da C2


def le(v, t):
    return np.ma.getdata(D[v][(t, *J)])


T = [b"".join(t).decode()[11:16] for t in D["Times"][:]]
MIN = np.array([int(t[:2]) * 60 + int(t[3:]) for t in T])
LO, LA = le("XLONG", 0), le("XLAT", 0)
X, Y = (LO - EST[0]) * K * math.cos(math.radians(27.085)), (LA - EST[1]) * K
R = np.hypot(X, Y)
RAD_T = sorted(p.name[8:12] for p in (RAIZ / "radar/dados_chp_vol").glob("*dBZ.vol"))


def radar(hm):
    v = ler_volume_rainbow(next((RAIZ / "radar/dados_chp_vol").glob(f"20261104{hm}*dBZ.vol")))
    m = np.full(X.shape, -99.)
    for s in v["slices"]:
        la, lo, _ = polar_para_latlon(v["lat0"], v["lon0"], s["azimuths"], s["ranges_km"], s["ele_deg"])
        x, y = (lo - EST[0]) * K * math.cos(math.radians(27.085)), (la - EST[1]) * K
        ok = s["ranges_km"] >= 5
        d, i = cKDTree(np.c_[x[:, ok].ravel(), y[:, ok].ravel()]).query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=2.5)
        z = np.append(np.nan_to_num(s["data"][:, ok], nan=-99).ravel(), -99)
        m = np.maximum(m, z[i].reshape(X.shape))
    return m


def linha(z):
    """Maior objeto a até 40 km da estação: comprimento, distância, flecha (km)."""
    z = median_filter(z, 3)
    b = np.pad(z >= 45, 5)
    lab, n = label(binary_closing(b, np.ones((3, 3)))[5:-5, 5:-5], np.ones((3, 3)))
    best = (0., np.nan, np.nan)
    for k in range(1, n + 1):
        o = (lab == k) & (z >= 45)
        if o.sum() < 30 or R[o].min() > 40:
            continue
        p = np.c_[X[o], Y[o]]
        c = pdist(p[ConvexHull(p).vertices]).max()
        if c <= best[0]:
            continue
        fl = np.nan
        li = np.where(o.any(1))[0]
        if len(li) > 20:
            e = np.array([[X[j][o[j]].max(), Y[j][o[j]].max()] for j in li])
            w = max(3, len(e) // 10)
            a, f = np.median(e[:w], 0), np.median(e[-w:], 0)
            dx = e[:, 0] - (a[0] + (f[0] - a[0]) * (e[:, 1] - a[1]) / (f[1] - a[1]))
            fl = np.median(dx[len(dx) // 3: 2 * len(dx) // 3]) * abs(f[1] - a[1]) / math.hypot(*(f - a))
        best = (c, R[o].min(), fl)
    return best


print(nome, T[0], T[-1], "grade", X.shape, f"x {X.min():.0f} a {X.max():.0f} km, y {Y.min():.0f} a {Y.max():.0f} km")
print("Critério 1: comprimento, distância mínima e flecha (km)")
for fonte, tt in ((nome, [t for t, m in zip(T, MIN) if 765 <= m <= 900]), ("radar", [t for t in RAD_T if "1254" <= t <= "1436"])):
    for t in tt:
        z = le("REFD_MAX", T.index(t)) if fonte == nome else radar(t)
        c, d, f = linha(z)
        print(f"  {fonte:6s} {t}  comp {c:5.0f}  dist {d:4.0f}  flecha {f:5.0f}  área>=45 {(z >= 45).sum():6d} km²  {'passa' if c >= 100 and f > 0 else ''}")
print("FSS de 45 dBZ contra o radar (vizinhança de 20 e 40 km)")
for t in [t for t in RAD_T if "1300" <= t <= "1400"]:
    j = int(np.abs(MIN - int(t[:2]) * 60 - int(t[2:])).argmin())
    o, m = (median_filter(z, 3) >= 45 for z in (radar(t), le("REFD_MAX", j)))
    f = []
    for n in (21, 41):
        a, b = uniform_filter(o.astype(float), n), uniform_filter(m.astype(float), n)
        f.append(1 - ((a - b) ** 2).mean() / ((a ** 2).mean() + (b ** 2).mean()))
    print(f"  {t} (modelo {T[j]}): {f[0]:.2f}  {f[1]:.2f}")
h = np.where((MIN > 780) & (MIN <= 840))[0]
w = le("WSPD10MAX", h)
v = np.where(R <= 40, w, 0)
i = np.unravel_index(v.argmax(), v.shape)
ii = np.unravel_index(R.argmin(), R.shape)
print(f"Critério 2: vento máximo a 10 m até 40 km, 13-14 UTC: {v.max():.1f} m/s às {T[h[i[0]]]}, a ({X[i[1:]]:.0f}, {Y[i[1:]]:.0f}) km da estação; "
      f"p99 {np.percentile(w.max(0)[R <= 40], 99):.1f}; até 10 km da estação {w[:, R <= 10].max():.1f}")
va = le("WSPD10MAX", slice(None))
for a, b in ((750, 780), (780, 840), (840, 900), (900, 1020)):
    s = (MIN > a) & (MIN <= b)
    if s.any():
        print(f"   {a // 60}:{a % 60:02d}-{b // 60}:{b % 60:02d}: até 40 km {va[s][:, R <= 40].max():.1f}; todo o d03 {va[s][:, 8:-8, 8:-8].max():.1f} m/s")
T2 = le("T2", slice(None)) - 273.15
s = np.where((MIN >= 770) & (MIN <= 870))[0]
q = np.zeros(X.shape)
for k in s:   # maior queda em até 30 min, com a queda terminando entre 13:00 e 14:00 ou pouco depois
    for j in s[(MIN[s] > MIN[k]) & (MIN[s] <= MIN[k] + 30) & (MIN[s] >= 780) & (MIN[s] <= 850)]:
        q = np.maximum(q, T2[k] - T2[j])
print(f"Critério 3: queda de T2 em 30 min na estação {q[ii]:.1f} °C; mediana até 40 km {np.median(q[R <= 40]):.1f}; máxima {q[R <= 40].max():.1f}; área com >= 5 °C {(q[R <= 40] >= 5).mean() * 100:.0f}%")
print("  T2 na estação:", " ".join(f"{T[k]}={T2[k][ii]:.1f}" for k in range(len(T)) if 750 <= MIN[k] <= 930 and MIN[k] % 15 == 0))

N = os.path.expanduser("~/.local/share/cartopy/shapefiles/natural_earth/cultural/")


def bordas(f):
    L = []
    for s in shapefile.Reader(N + f).iterShapes():
        if s.points and not (s.bbox[0] > -50 or s.bbox[2] < -56 or s.bbox[1] > -25 or s.bbox[3] < -29):
            p = list(s.parts) + [len(s.points)]
            L += [np.array(s.points)[a:b, :2] for a, b in zip(p, p[1:])]
    return L


PR, PA = bordas("ne_10m_admin_1_states_provinces_lines.shp"), bordas("ne_10m_admin_0_boundary_lines_land.shp")
plt.rcParams["font.size"] = 12
H = ["1300", "1318", "1330", "1342", "1400"]
fig, ex = plt.subplots(2, 5, figsize=(22, 8.6), constrained_layout=True, sharex=True, sharey=True)
ang = np.linspace(0, 2 * np.pi, 100)
for k, hm in enumerate(H):
    j = int(np.abs(MIN - int(hm[:2]) * 60 - int(hm[2:])).argmin())
    for a, z, t in ((ex[0, k], radar(hm), f"Radar, {hm[:2]}:{hm[2:]} UTC"), (ex[1, k], le("REFD_MAX", j), f"WRF {nome}, {T[j]} UTC")):
        c = a.pcolormesh(LO, LA, np.ma.masked_less(z, 10), cmap="turbo", vmin=10, vmax=70, rasterized=True)
        a.add_collection(LineCollection(PR, colors="0.3", lw=1))
        a.add_collection(LineCollection(PA, colors="k", lw=2.2))
        a.plot(EST[0] + 40 / K / math.cos(math.radians(27.085)) * np.cos(ang), EST[1] + 40 / K * np.sin(ang), "k--", lw=1)
        a.plot(*EST, "k^", ms=7, mec="w")
        for x, y, s_ in ((-52.6, -26.83, "Chapecó"), (-51.6, -26.95, "SC"), (-52.3, -28.0, "RS"), (-52.3, -26.2, "PR"), (-53.95, -26.9, "Argentina")):
            if LO.min() < x < LO.max() and LA.min() < y < LA.max():
                a.text(x, y, s_, ha="center", va="center", fontsize=10, path_effects=[pe.withStroke(linewidth=2.5, foreground="w")])
        a.set(xlim=(LO.min(), LO.max()), ylim=(LA.min(), LA.max()), title=t, aspect=1 / math.cos(math.radians(27)))
        a.xaxis.set_major_formatter(lambda v, p: f"{-v:.1f}°O".replace(".", ","))
        a.yaxis.set_major_formatter(lambda v, p: f"{-v:.1f}°S".replace(".", ","))
        a.xaxis.set_major_locator(plt.MultipleLocator(1))
fig.colorbar(c, ax=ex, shrink=.7, label="Refletividade máxima na coluna (dBZ)")
fig.supxlabel("Triângulo: estação de Chapecó. Tracejado: raio de 40 km. Linha grossa: fronteira entre países. Linha fina: divisa de estado.", fontsize=12)
fig.savefig(fig_out, dpi=90)
