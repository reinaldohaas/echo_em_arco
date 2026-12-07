# -*- coding: utf-8 -*-
r"""Figuras 1, 2, 3, 4, 6, 7 e 11 do artigo, desenhadas no tamanho final (17,2 cm, 400 dpi, letras de 7 a 8 pt), em português e inglês.

Os dados e critérios são os dos scripts originais (compor_echotop_satelite.py, analise_bwer_gancho_granizo.py,
corte_aeroporto_fusao_detritos.py e mapa_danos_trilha.py); aqui só muda o desenho. Horários locais (UTC-3).
Uso: python artigo/figuras_radar.py [1 2 3 4 6 7 11]
"""
import datetime as dt
import json
import math
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "radar"), str(RAIZ / "satelite")]
import analise_bwer_gancho_granizo as bw  # noqa: E402
import mapa_danos_trilha as mp  # noqa: E402
import faixa  # noqa: E402
from leitor_vol_chapeco import ler_volume_rainbow  # noqa: E402

VOL = RAIZ / "radar" / "dados_chp_vol"
LARG = 6.77
AX, AY = -4.54, -9.45  # aeroporto, km a partir do radar
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": .6,
                     "xtick.major.width": .6, "ytick.major.width": .6, "xtick.major.size": 2.5, "ytick.major.size": 2.5})
BR = dict(boxstyle="round,pad=.12", fc="white", ec="none", alpha=.85)
GRAU = lambda x, y: (mp.RAD[0] + np.asarray(x) / mp.KX, mp.RAD[1] + np.asarray(y) / mp.KY)  # km do radar em graus


def seta(ax, pt, dx, dy):
    """Escala regional: a faixa (8 km por 1 km) fica menor que o símbolo do aeroporto e é só apontada."""
    x = faixa.XA + faixa.OESTE / 2
    ax.annotate(faixa.rotulo(pt), GRAU(x, faixa.reta(x) + .75), xytext=(dx, dy), textcoords="offset points", ha="center", va="center", fontsize=6.5, zorder=30,
                bbox=dict(boxstyle="round,pad=.2", fc=faixa.COR, ec="black", lw=.5), arrowprops=dict(arrowstyle="-|>", lw=.8, color="black", shrinkA=0, shrinkB=1, mutation_scale=7))


def salvar(fig, pt, en, lang):
    d = RAIZ / "artigo" / ("figuras_pt" if lang == "pt" else "figuras_en") / (pt if lang == "pt" else en)
    fig.savefig(d, dpi=400)
    plt.close(fig)
    print("[ok]", d.name, flush=True)


def vol(h, var):
    return ler_volume_rainbow(next(VOL.glob(f"20261104{h}*{var}.vol")))["slices"]


def fig1():
    import compor_echotop_satelite as et
    g = et.g
    lons, lats, dist, az = et.grade()
    goes = []
    for a in sorted(g.DADOS.glob("OR_ABI-L2-CMIPF-M6C13_*.nc")):
        glo, gla, tb = g.ler(a)
        goes.append((g.horario(a.name), tb))
    quadros = []
    for h in ("1230", "1300", "1318", "1330", "1354", "1430"):
        arq = next(VOL.glob(f"20261104{h}*dBZ.vol"))
        tr = et.t_radar(arq)
        tb = min(goes, key=lambda c: abs(c[0] + dt.timedelta(minutes=6) - tr - dt.timedelta(minutes=3)))[1]
        quadros.append((tr - dt.timedelta(hours=3), tb, et.echo_top(arq, dist, az)[0][40]))
    for lang, rot in (("pt", "Altitude do topo de 40 dBZ (km)"), ("en", "40 dBZ echo-top altitude (km)")):
        fig, ex = plt.subplots(2, 3, figsize=(LARG, 5.05), sharex=True, sharey=True, constrained_layout=True)
        for n, (ax, (t, tb, e40)) in enumerate(zip(ex.flat, quadros)):
            im = et.desenhar(ax, lons, lats, e40, glo, gla, tb)
            for ln in ax.lines:  # traços mais finos no tamanho final; sem os limites municipais
                if ln.get_linewidth() < .3:
                    ln.set_visible(False)
                elif ln.get_marker() == "^":
                    ln.set_markersize(5)
                    ln.set_markeredgewidth(.6)
                else:
                    ln.set_linewidth(.6)
            seta(ax, lang == "pt", -22, 36)
            ax.tick_params(labelsize=7)
            ax.set_xticks([-55, -54, -53, -52, -51], ["55°W" if lang == "en" else "55°O", "54°", "53°", "52°", "51°"])
            ax.set_yticks([-29, -28, -27, -26], ["29°S", "28°", "27°", "26°"])
            ax.set_title(f"({'abcdef'[n]}) {t:%H:%M}", loc="left", fontweight="bold")
        fig.colorbar(im, ax=ex, orientation="horizontal", shrink=.6, aspect=40, pad=.02, label=rot)
        salvar(fig, "fig1_echotop_goes19.png", "fig1_echotop_goes19.png", lang)


def campos():
    """Campos de 13:30 UTC a 0,5°; contorno: Z >= 45 dBZ e CC < 0,85."""
    import analise_rotacao as ar
    s, V, Vq, *_ = ar.v_qc("133004", 0)
    Z, C = [ar.campo(ar.volume("133004", v)[0]) for v in ("dBZ", "RhoHV")]
    x, y, _ = ar.geom(s, V.shape[1])
    return x, y, Z, C, Vq


def painel(ax, x, y, dado, Z, C, cor, pt, **k):
    pc = ax.pcolormesh(x, y, np.ma.masked_invalid(dado)[:-1, :-1], shading="flat", rasterized=True, **k)
    ax.contour(x, y, np.where((Z >= 45) & (C < .85), 1.0, 0.0), levels=[.5], colors=cor, linewidths=.8)
    ax.plot(AX, AY, "*", color="yellow", mec="black", mew=.6, ms=10, zorder=5)
    faixa.desenhar(ax, z=4)
    ax.set(xlim=(AX - 13, AX + 13), ylim=(AY - 7, AY + 7), aspect="equal", facecolor="#e5e7eb", ylabel="km ao norte do radar" if pt else "km north of the radar")
    for e in (ax.xaxis, ax.yaxis):
        e.set_major_formatter(lambda v, _: f"{v:g}".replace("-", "−"))
    return pc


def fig2():
    x, y, Z, C, _ = campos()
    for lang in ("pt", "en"):
        pt = lang == "pt"
        fig, ex = plt.subplots(2, 1, figsize=(LARG * .9, 6.3), sharex=True, constrained_layout=True)
        a = painel(ex[0], x, y, Z, Z, C, "white", pt, cmap="turbo", vmin=20, vmax=70)
        b = painel(ex[1], x, y, C, Z, C, "black", pt, cmap="viridis", vmin=.5, vmax=1)
        fig.colorbar(a, ax=ex[0], shrink=.9, pad=.01, label="Refletividade (dBZ)" if pt else "Reflectivity (dBZ)")
        fig.colorbar(b, ax=ex[1], shrink=.9, pad=.01, label="Correlação copolar" if pt else "Copolar correlation", format=lambda v, _: f"{v:.1f}".replace(".", "," if pt else "."))
        ex[0].legend([faixa.marca()], [faixa.rotulo(pt)], loc="lower left", fontsize=7, framealpha=.9)
        ex[0].set_title("(a)", loc="left", fontweight="bold")
        ex[1].set_title("(b)", loc="left", fontweight="bold")
        ex[1].set_xlabel("km a leste do radar" if pt else "km east of the radar")
        salvar(fig, "fig2_refletividade_cc.png", "fig2_reflectivity_copolar_correlation.png", lang)


def fig3():
    x, y, Z, C, V = campos()
    for lang in ("pt", "en"):
        pt = lang == "pt"
        fig, ax = plt.subplots(figsize=(LARG * .9, 3.3), constrained_layout=True)
        a = painel(ax, x, y, V, Z, C, "black", pt, cmap="RdBu_r", vmin=-50, vmax=50)
        fig.colorbar(a, ax=ax, shrink=.9, pad=.01, label="Velocidade radial (m s$^{-1}$)" if pt else "Radial velocity (m s$^{-1}$)", format=lambda v, _: f"{v:.0f}".replace("-", "−"))
        ax.legend([faixa.marca()], [faixa.rotulo(pt)], loc="lower left", fontsize=7, framealpha=.9)
        ax.set_xlabel("km a leste do radar" if pt else "km east of the radar")
        salvar(fig, "fig3_velocidade_radial.png", "fig3_radial_velocity.png", lang)


def fig4():
    H = ("1312", "1318", "1324", "1330", "1336")
    V = {h: vol(h, "dBZ") for h in H}
    for lang in ("pt", "en"):
        fig, ex = plt.subplots(2, 5, figsize=(LARG, 3.0), sharex=True, sharey=True, constrained_layout=True)
        for c, h in enumerate(H):
            for li, idx in enumerate((0, 2)):
                s, ax = V[h][idx], ex[li, c]
                nb = int(bw.ALC / s["rstep_km"])
                az = np.radians(s["azimuths"])[:, None]
                r = s["ranges_km"][:nb][None, :] * math.cos(math.radians(s["ele_deg"]))
                d = (dt.datetime.fromisoformat(f"{s['date']}T{s['time']}") - bw.T0).total_seconds()
                px, py = bw.X0 + bw.UX * d, bw.Y0 + bw.UY * d
                pc = ax.pcolormesh(r * np.sin(az) - px, r * np.cos(az) - py, np.ma.masked_invalid(s["data"][:, :nb])[:-1, :-1], cmap="turbo", vmin=10, vmax=70, shading="flat", rasterized=True)
                faixa.desenhar(ax, lambda x, y, px=px, py=py: (x - px, y - py), lw=.8, z=3)
                ax.plot(0, 0, "+", color="black", ms=9, mew=2.6)
                ax.plot(0, 0, "+", color="white", ms=8, mew=1.3)
                if abs(AX - px) < 18 and abs(AY - py) < 18:
                    ax.plot(AX - px, AY - py, "*", color="yellow", mec="black", mew=.5, ms=7)
                ax.set(xlim=(-18, 18), ylim=(-18, 18), xticks=[-10, 0, 10], yticks=[-10, 0, 10], aspect="equal")
                if li == 0:
                    ax.set_title(f"{int(h[:2]) - 3}:{h[2:]}", fontweight="bold")
                if c == 0:
                    ax.set_ylabel(f"{s['ele_deg']}°".replace(".", "," if lang == "pt" else "."), fontweight="bold", fontsize=8)
        fig.supxlabel("Distância ao núcleo (km)" if lang == "pt" else "Distance from the core (km)", fontsize=7.5)
        fig.colorbar(pc, ax=ex, shrink=.85, aspect=30, pad=.01, label="Z (dBZ)")
        fig.legend([faixa.marca()], [faixa.rotulo(lang == "pt")], loc="outside lower right", frameon=False, fontsize=7)
        salvar(fig, "fig4_refletividade_baixos_niveis.png", "fig4_low_level_reflectivity.png", lang)


def fig6():
    H = ("1324", "1330", "1336")
    VARS = {"dBZ": ("turbo", 10, 70, "Z (dBZ)", [10, 30, 50, 70]), "ZDR": ("RdYlBu_r", -1, 4, None, [-1, 0, 1, 2, 3, 4]), "RhoHV": ("viridis", .6, 1, "CC", [.6, .7, .8, .9, 1]), "KDP": ("magma", -1, 5, "KDP (° km$^{-1}$)", [-1, 1, 3, 5])}
    ALC, FX = 20.0, .5
    azA, rA = math.degrees(math.atan2(AX, AY)) % 360, math.hypot(AX, AY)
    alt = lambda r, e: r * np.sin(np.radians(e)) + r ** 2 / (2 * 8495)
    perto = lambda s, az: int(np.abs(((np.asarray(s["azimuths"]) - az + 180) % 360) - 180).argmin())
    # distâncias em que o corte cruza a faixa de danos
    ux, uy = AX / rA, AY / rA
    fx = sorted((faixa.A + d) / (uy - faixa.B * ux) for d in (faixa.SUL, faixa.NORTE))
    print("corte cruza a faixa de", np.round(fx, 2), "km do radar")
    vs = {h: {v: vol(h, v) for v in VARS} for h in H}
    for lang in ("pt", "en"):
        fig, ex = plt.subplots(3, 4, figsize=(LARG, 5.0), sharex=True, sharey=True, constrained_layout=True)
        pcs = {}
        for li, h in enumerate(H):
            topo = 0
            for idx in range(min(len(q) for q in vs[h].values())):
                s = vs[h]["dBZ"][idx]
                e = s["ele_deg"]
                nb = min(int(ALC / math.cos(math.radians(e)) / s["rstep_km"]) + 1, *(vs[h][v][idx]["data"].shape[1] for v in VARS))
                az = float(s["azimuths"][perto(s, azA)])
                D = {v: vs[h][v][idx]["data"][perto(vs[h][v][idx], az), :nb].astype("f8") for v in VARS}
                D["ZDR"] -= .6
                b = np.arange(nb + 1) * s["rstep_km"]
                X = np.vstack([b, b]) * math.cos(math.radians(e))
                Y = np.vstack([alt(b, e - FX), alt(b, e + FX)])
                rc = (b[:-1] + b[1:]) / 2
                det = (D["dBZ"] >= 45) & (D["RhoHV"] < .85)
                for c, (v, q) in enumerate(VARS.items()):
                    pcs[v] = ex[li, c].pcolormesh(X, Y, np.ma.masked_invalid(D[v])[None, :], cmap=q[0], vmin=q[1], vmax=q[2], rasterized=True)
                    ex[li, c].plot(rc[det] * math.cos(math.radians(e)), alt(rc, e)[det], "o", ms=1.9, mfc="white", mec="black", mew=.35, zorder=5)
                topo = max(topo, e)
            r = np.linspace(0, ALC / math.cos(math.radians(topo)), 100)
            for c in range(4):
                ax = ex[li, c]
                ax.set_facecolor("#e5e7eb")
                ax.fill_between(r * math.cos(math.radians(topo)), alt(r, topo + FX), 9, color="#9ca3af", zorder=3, lw=0)
                for y in (3.0, 4.1):
                    ax.axhline(y, color="black", ls="--", lw=.7, zorder=4)
                ax.axvline(rA, color="black", ls=":", lw=.9, zorder=4)
                ax.fill_between(fx, 0, .22, fc=faixa.COR, ec="black", lw=.6, zorder=7)
                ax.set(xlim=(0, ALC), ylim=(0, 6), xticks=[0, 5, 10, 15, 20], yticks=[0, 2, 4, 6])
            ex[li, 0].text(.04, .93, f"{int(h[:2]) - 3}:{h[2:]}", transform=ex[li, 0].transAxes, va="top", fontweight="bold", fontsize=8.5, zorder=8)
        ex[0, 0].text(.4, 3.55, "fusão" if lang == "pt" else "melting", va="center", fontsize=7, zorder=8)
        ex[0, 1].text(rA - .5, 5.75, "aeroporto" if lang == "pt" else "airport", ha="right", va="top", fontsize=7, zorder=8)
        fig.supylabel("Altura acima do radar (km)" if lang == "pt" else "Height above radar (km)", fontsize=7.5)
        for c, (v, q) in enumerate(VARS.items()):
            ex[2, c].set_xlabel("Distância do radar (km)" if lang == "pt" else "Range (km)")
            fig.colorbar(pcs[v], ax=ex[:, c], orientation="horizontal", shrink=.92, aspect=16, pad=.02, ticks=q[4], format=lambda x, _: f"{x:g}".replace("-", "−").replace(".", "," if lang == "pt" else "."), label=q[3] or ("ZDR corrigido (dB)" if lang == "pt" else "Corrected ZDR (dB)"))
        salvar(fig, "fig6_corte_aeroporto.png", "fig6_airport_cross_section.png", lang)


def fig7():
    """Cores: azul = água; cinza = ruas; castanho tracejado = limite de bairro; laranja = bairros com danos."""
    E = [e for a in ("osm.json", "bairros.json") for e in json.load(open(mp.OSM.with_name(a), encoding="utf-8"))["elements"]]
    R = json.load(open(mp.OSM.with_name("ruas.json"), encoding="utf-8"))["elements"]
    AGUA, RUA, VIA, LIM, DANO, TR = "#2b7bd6", "#b4b4b4", "#6b6b6b", "#8a5a2b", "#f28e2b", "#c0143c"
    pts, pol = {}, {}
    for e in E:
        t = e.get("tags", {})
        n = t.get("name")
        if n in mp.SEVEROS and (t.get("place") or t.get("admin_level") == "10"):
            if mp.centro(e):
                pts.setdefault(n, mp.centro(e))
            if e["type"] == "relation" and mp.aneis(e):
                pol[n] = mp.aneis(e)
    bairros = [e for e in R if e["type"] == "relation"]
    b, a = np.polyfit([p[1] for p in mp.TRILHA], [p[2] for p in mp.TRILHA], 1)
    OFF = {"Palmital dos Fundos": (0, 9), "Quedas do Palmital": (0, -9), "Palmital": (0, 8), "Universitário": (0, -8), "Seminário": (0, -8), "Esplanada": (0, 8)}
    ZX, ZY = (-52.685, -52.575), (-27.155, -27.085)
    grandes = ("motorway", "trunk", "primary")
    for lang in ("pt", "en"):
        pt = lang == "pt"
        fig, ex = plt.subplots(2, 1, figsize=(LARG * .86, 7.7), constrained_layout=True, gridspec_kw=dict(height_ratios=[1, 1]))
        for ax, xl, yl, zoom in ((ex[0], (-52.80, -52.48), (-27.25, -27.03), 0), (ex[1], ZX, ZY, 1)):
            for e in R:
                t = e["tags"]
                if "highway" in t:
                    g = t["highway"].split("_")[0] in grandes
                    menor = t["highway"] in ("residential", "unclassified", "living_street")
                    if menor and not zoom:
                        continue
                    ax.plot([p["lon"] for p in e["geometry"]], [p["lat"] for p in e["geometry"]], color=VIA if g else RUA, lw=(1.3 if zoom else 1) if g else .35 if menor or not zoom else .7, zorder=2 if g else 1)
            for e in E:
                t = e.get("tags", {})
                if t.get("waterway") in ("river", "stream") and e.get("geometry") and (zoom or t["waterway"] == "river"):
                    ax.plot([p["lon"] for p in e["geometry"]], [p["lat"] for p in e["geometry"]], color=AGUA, lw=1.5 if t["waterway"] == "river" else .8, zorder=3)
                if t.get("aeroway") == "runway":
                    ax.plot([p["lon"] for p in e["geometry"]], [p["lat"] for p in e["geometry"]], color="black", lw=3.2 if zoom else 2, zorder=5, solid_capstyle="butt")
            if zoom:
                for e in bairros:
                    for r in mp.aneis(e):
                        ax.plot(*np.array(r).T, color=LIM, ls=(0, (4, 2)), lw=.7, zorder=3)
            for n in mp.SEVEROS:
                for r in pol.get(n, []):
                    q = np.array(r)
                    ax.plot(q[:, 0], q[:, 1], color=DANO, lw=1.8 if zoom else 1, zorder=4)
                    if len(pol[n]) == 1:
                        ax.fill(q[:, 0], q[:, 1], color=DANO, alpha=.25, lw=0, zorder=1.5)
            faixa.desenhar(ax, mp.ll, leste=faixa.LESTE, lw=1.6 if zoom else 1, z=5.5)
            x = np.array([-30, 22])
            ax.plot(*mp.ll(x, a + b * x), "--", color=TR, lw=1.3, zorder=6)
            for h, px, py, _ in mp.TRILHA:
                lo, la = mp.ll(px, py)
                if xl[0] < lo < xl[1]:
                    ax.plot(lo, la, "D", color="white" if h == "13:24" else TR, ms=5.5, mec=TR if h == "13:24" else "white", mew=1.3 if h == "13:24" else .6, zorder=8)
                    ax.annotate(f"{int(h[:2]) - 3}:{h[3:]}", (lo, la), xytext=(0, -13), textcoords="offset points", ha="center", color="#881337", fontweight="bold", zorder=9, bbox=BR)
            ax.set(xlim=xl, ylim=yl, aspect=1 / math.cos(math.radians(27.13)))
            f = (lambda v, _: f"{abs(v):.2f}°".replace(".", ",")) if pt else (lambda v, _: f"{abs(v):.2f}°")
            ax.xaxis.set_major_formatter(lambda v, _, f=f, o="O" if pt else "W": f(v, 0) + o)
            ax.yaxis.set_major_formatter(lambda v, _, f=f: f(v, 0) + "S")
            ax.set_xticks([-52.68, -52.66, -52.64, -52.62, -52.60, -52.58] if zoom else [-52.8, -52.7, -52.6, -52.5])
            ax.set_yticks([-27.14, -27.12, -27.10] if zoom else [-27.25, -27.2, -27.15, -27.1, -27.05])
            km = 5 if not zoom else 1
            x0, y0 = xl[0] + .04 * (xl[1] - xl[0]), yl[0] + .05 * (yl[1] - yl[0])
            ax.plot([x0, x0 + km / mp.KX], [y0, y0], color="black", lw=2, zorder=9, solid_capstyle="butt")
            ax.annotate(f"{km} km", (x0 + km / mp.KX / 2, y0), xytext=(0, 3), textcoords="offset points", ha="center", zorder=9, bbox=BR)
        ex[0].plot(*mp.RAD, "^", color="black", ms=6, zorder=8)
        ex[0].annotate("Radar", mp.RAD, xytext=(7, 0), textcoords="offset points", va="center", fontweight="bold", zorder=9, bbox=BR)
        ex[0].annotate("CHAPECÓ", (-52.6155, -27.092), ha="center", va="center", fontsize=9, fontweight="bold", zorder=9, bbox=BR)
        ex[0].annotate("Aeroporto" if pt else "Airport", (-52.667, -27.1335), xytext=(-3, 15), textcoords="offset points", ha="right", zorder=9, bbox=BR)
        ex[0].annotate("Rio Uruguai" if pt else "Uruguay River", (-52.735, -27.236), color=AGUA, fontweight="bold", zorder=9, bbox=BR)
        ex[0].add_patch(plt.Rectangle((ZX[0], ZY[0]), ZX[1] - ZX[0], ZY[1] - ZY[0], fill=False, ec="black", lw=.9, zorder=7))
        ex[0].annotate("(b)", (ZX[1], ZY[1]), xytext=(-2, 3), textcoords="offset points", ha="right", fontweight="bold", zorder=9)
        ex[0].set_title("(a) Trilha medida pelo radar" if pt else "(a) Track measured by the radar", loc="left", fontweight="bold")
        ex[1].set_title("(b) Cidade de Chapecó e área dos danos relatados" if pt else "(b) City of Chapecó and area of reported damage", loc="left", fontweight="bold")
        ex[1].annotate("Centro" if pt else "City centre", (-52.6155, -27.1005), ha="center", va="center", fontsize=8.5, fontweight="bold", zorder=9, bbox=BR)
        for n, (lo, la) in pts.items():
            ex[1].plot(lo, la, "o", color="#7c2d12", ms=3.2, zorder=6)
            ex[1].annotate(n, (lo, la), xytext=OFF[n], textcoords="offset points", ha="center", va="center", zorder=7, fontsize=7, bbox=BR)
        ex[1].annotate("Pista do\naeroporto" if pt else "Airport\nrunway", (-52.6765, -27.1315), xytext=(0, 0), textcoords="offset points", ha="center", va="center", zorder=8, bbox=BR)
        ex[1].annotate("Lajeado Ferreira", (-52.654, -27.141), xytext=(-48, -13), textcoords="offset points", ha="center", color=AGUA, zorder=8, arrowprops=dict(arrowstyle="-", lw=.6, color=AGUA), bbox=BR)
        L = [("--", TR, 1.4, "Reta ajustada à trilha", "Line fitted to the track"), ("-", AGUA, 1.5, "Rios e lajeados", "Rivers and streams"), ("-", VIA, 1.4, "Rodovias e avenidas", "Highways and main avenues"),
             ("-", RUA, 1, "Outras ruas", "Other streets"), ((0, (4, 2)), LIM, 1, "Divisão de bairros", "Neighbourhood limits"), ("-", DANO, 2, "Bairros com danos mais severos", "Most severely damaged areas")]
        M = [plt.Line2D([], [], ls="", marker="D", ms=5.5, color=c, mec=e, mew=w) for c, e, w in (("white", TR, 1.3), (TR, "white", .6))]
        fig.legend([plt.Line2D([], [], ls=q[0], color=q[1], lw=q[2]) for q in L] + M + [faixa.marca(), faixa.marca(True)], [q[3] if pt else q[4] for q in L] + (["Máximo de cisalhamento (10:24)", "Núcleo de CC baixo"] if pt else ["Shear maximum (10:24)", "Low-CC core"]) + [faixa.rotulo(pt), faixa.rotulo_leste(pt)], ncol=3, loc="outside lower center", frameon=False, fontsize=7)
        salvar(fig, "fig7_trilha_danos.png", "fig7_track_damage_map.png", lang)


def fig11():
    """Satélite: visível, infravermelho, raio efetivo e perfil T-re (satelite/perfil_tre.py)."""
    import perfil_tre as p
    import shapefile
    from teste_overshoot import paralaxe
    import plotar_goes19 as g
    dl, da = paralaxe(*g.AERO)
    Ta, Tg = p.tabelas()
    d = p.carregar("1330", Ta, Tg)
    lo, la = d["lon"] + dl, d["lat"] + da
    D = np.hypot((lo - p.LON0) * 99, (la - p.LAT0) * 111.2)
    v = np.load(RAIZ / "satelite" / "dados_goes19_vis" / "recorte_1330.npz")
    q = 1 / math.cos(math.radians(27.1))
    for lang in ("pt", "en"):
        pt = lang == "pt"
        fig, ex = plt.subplots(2, 2, figsize=(LARG, 6.0), constrained_layout=True)
        a, b, c, e = ex.flat
        a.imshow(v["v"], extent=(v["lons"][0] + dl, v["lons"][-1] + dl, v["lats"][0] + da, v["lats"][-1] + da), origin="lower", cmap="gray", vmin=np.nanpercentile(v["v"], 1), vmax=np.nanpercentile(v["v"], 99.8), aspect=q)
        im = b.pcolormesh(lo, la, d["tc"], cmap="turbo_r", vmin=-85, vmax=-50, rasterized=True)
        fig.colorbar(im, ax=b, shrink=.85, label="°C", extend="both")
        im = c.pcolormesh(lo, la, np.where(d["cod"] >= 15, d["re"], np.nan), cmap="viridis", vmin=10, vmax=30, rasterized=True)
        fig.colorbar(im, ax=c, shrink=.85, label="µm", extend="both", ticks=range(10, 31, 5))
        for ax, r in ((a, .66), (b, 2.4), (c, 2.4)):
            for s in shapefile.Reader(str(g.SHP / "BR_Estados.shp")).shapes():
                P = np.array(s.points)
                for i, j in zip(s.parts, list(s.parts[1:]) + [len(P)]):
                    ax.plot(P[i:j, 0], P[i:j, 1], color="#ffd400" if ax is a else "black", lw=.6)
            if ax is a:
                faixa.desenhar(ax, GRAU, lw=.8, z=8)
            else:
                seta(ax, pt, -32, -34)
            ax.plot(*g.AERO, "^", color="white", mec="black", ms=6, zorder=9)
            ax.set(xlim=(g.AERO[0] - r * 1.08, g.AERO[0] + r * 1.08), ylim=(g.AERO[1] - r, g.AERO[1] + r), aspect=q)
            f = (lambda v, _: f"{abs(v):.1f}°".replace(".", ",")) if pt else (lambda v, _: f"{abs(v):.1f}°")
            ax.xaxis.set_major_formatter(lambda v, _, f=f, o="O" if pt else "W": f(v, 0) + o)
            ax.yaxis.set_major_formatter(lambda v, _, f=f: f(v, 0) + "S")
            ax.locator_params(nbins=4)
        a.legend([faixa.marca()], [faixa.rotulo(pt)], loc="lower left", fontsize=6.5, framealpha=.9)
        ok = (d["cod"] >= 15) & (D <= 200)
        e.axhspan(-38, 0, color="#f5d9a8", lw=0, zorder=0)
        e.plot(d["re"][ok], d["tc"][ok], ".", color="#9aa4b2", ms=1, alpha=.35, rasterized=True, zorder=1)
        ts, m = p.perfil(d["tc"][ok], d["re"][ok], 50)
        _, m15 = p.perfil(d["tc"][ok], d["re"][ok], 15)
        e.plot(m, ts, color="#1f4e9c", lw=1.8, label="Mediana" if pt else "Median")
        e.plot(m15, ts, color="#1f4e9c", lw=1.2, ls="--", label="Percentil 15" if pt else "15th percentile")
        for x, sx, y, sy, cor, mk, n in ((27.7, 6.4, -33.5, 3.9, "#c0143c", "s", "Tornado F1 ou mais" if pt else "Tornado F1 or stronger"), (32.8, 2.5, -25.7, 6.5, "#2e7d32", "o", "Sem tempo severo" if pt else "Non-severe")):
            e.errorbar(x, y, sy, sx, color=cor, marker=mk, ms=5, lw=1, capsize=2, label=n)
        e.text(4.6, -19, "Faixa que o método usa:\nnenhum pixel" if pt else "Range used by the\nmethod: no pixels", va="center", fontsize=7)
        e.set(xlim=(4, 42), ylim=(5, -88), xlabel="Raio efetivo (µm)" if pt else "Effective radius (µm)", ylabel="Temperatura do topo (°C)" if pt else "Cloud-top temperature (°C)")
        e.legend(fontsize=6.5, loc="center left", bbox_to_anchor=(0, .58), frameon=False)
        for ax, s in zip(ex.flat, ("(a) Visível (0,64 µm)", "(b) Infravermelho (10,3 µm)", "(c) Raio efetivo no topo (3,9 µm)", "(d) Perfil T–re até 200 km") if pt else ("(a) Visible (0.64 µm)", "(b) Infrared (10.3 µm)", "(c) Cloud-top effective radius (3.9 µm)", "(d) T–re profile within 200 km")):
            ax.set_title(s, loc="left", fontweight="bold")
        salvar(fig, "fig11_satelite_tre.png", "fig11_satellite_tre.png", lang)


if __name__ == "__main__":
    for n in sys.argv[1:] or ["1", "2", "3", "4", "6", "7", "11"]:
        globals()["fig" + n]()
