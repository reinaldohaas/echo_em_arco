# -*- coding: utf-8 -*-
r"""Corte vertical sobre o aeroporto: onde o gelo derrete e onde está o núcleo de CC baixo (possível assinatura de detritos).

Pseudo-RHI no azimute do aeroporto (206°), com todas as elevações do volume, às 13:24, 13:30 e 13:36 UTC.
Não depende do ajuste de movimento: é a geometria real dos feixes (largura de 1° desenhada).
 - Faixa de fusão: 3,0–4,1 km acima do radar (banda brilhante, corte_vertical_hidrometeoros.py).
 - Pontos brancos: gates com Z >= 45 dBZ e CC < 0,85 (critério usado para o núcleo; candidato a detritos).
 - Área cinza no alto: acima do feixe mais alto (19,5°), sem amostragem.
 - ZDR corrigido do viés de 0,6 dB.
Saídas: figuras/corte_aeroporto_fusao_detritos.png e corte_aeroporto_fusao_detritos.txt (coluna a ±2 km do aeroporto).
"""
import math
import pathlib
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
FIG = AQUI / "figuras"
HORAS = ("132404", "133004", "133604")
VIES_ZDR = 0.6
ZF_BAIXO, ZF_ALTO = 3.0, 4.1
FEIXE = 1.0
ALC = 32.0
AZ_AERO = math.degrees(math.atan2(ar.AX, ar.AY)) % 360
R_AERO = math.hypot(ar.AX, ar.AY)
VARS = {
    "dBZ": ("turbo", 10, 70, "Z (dBZ)"),
    "ZDR": ("RdYlBu_r", -1, 4, "ZDR corrigido (dB)"),
    "RhoHV": ("viridis", .6, 1, "CC"),
    "KDP": ("magma", -1, 5, "KDP (° km$^{-1}$)"),
}
SAIDA = open(FIG / "corte_aeroporto_fusao_detritos.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def raio(s, nb):
    azs = np.asarray(s["azimuths"])
    i = int(np.abs(((azs - AZ_AERO + 180) % 360) - 180).argmin())
    return i, float(azs[i])


def main():
    pr(f"azimute do aeroporto {AZ_AERO:.1f}°, distância {R_AERO:.2f} km; fusão {ZF_BAIXO}–{ZF_ALTO} km acima do radar")
    fig, eixos = plt.subplots(len(HORAS), len(VARS), figsize=(21, 11.5), sharex=True, sharey=True, constrained_layout=True)
    pcs = {}
    for lin, h in enumerate(HORAS):
        vols = {v: ar.volume(h, v) for v in VARS}
        n_el = min(len(vols[v]) for v in VARS)
        topo = 0.0
        pr(f"[{h[:2]}:{h[2:4]} UTC] ele | alt_km | n gates a ±2 km do aeroporto | Z max | ZDRc med (Z>=40) | CC min | CC med (Z>=40) | KDP med (Z>=40) | gates Z>=45 e CC<0,85")
        for idx in range(n_el):
            s = vols["dBZ"][idx]
            ele = s["ele_deg"]
            nb = min(int(ALC / s["rstep_km"]), *(vols[v][idx]["data"].shape[1] for v in VARS))
            i, az = raio(s, nb)
            dados = {}
            for v in VARS:
                sv = vols[v][idx]
                j = int(np.abs(((np.asarray(sv["azimuths"]) - az + 180) % 360) - 180).argmin())
                dados[v] = sv["data"][j, :nb].astype("f8")
            dados["ZDR"] = dados["ZDR"] - VIES_ZDR
            borda = np.arange(nb + 1) * s["rstep_km"]
            xg = borda * math.cos(math.radians(ele))
            Y = np.vstack([ar.alt_radar(borda, ele - FEIXE / 2), ar.alt_radar(borda, ele + FEIXE / 2)])
            X = np.vstack([xg, xg])
            for col, (v, (cm, a, b, _)) in enumerate(VARS.items()):
                pcs[v] = eixos[lin, col].pcolormesh(X, Y, np.ma.masked_invalid(dados[v])[None, :], cmap=cm, vmin=a, vmax=b, shading="flat")
            rc = (np.arange(nb) + .5) * s["rstep_km"]
            xc, yc = rc * math.cos(math.radians(ele)), ar.alt_radar(rc, ele)
            det = (dados["dBZ"] >= 45) & (dados["RhoHV"] < .85)
            for col in range(len(VARS)):
                eixos[lin, col].plot(xc[det], yc[det], "o", ms=2.6, mfc="white", mec="black", mew=.4, zorder=5)
            perto = np.abs(xc - R_AERO) <= 2
            z40 = perto & (dados["dBZ"] >= 40)
            md = lambda q: round(float(np.nanmedian(q)), 2) if q.size and np.isfinite(q).any() else "nd"
            pr(ele, round(float(np.nanmedian(yc[perto])), 2), int(perto.sum()), round(float(np.nanmax(dados["dBZ"][perto])), 1),
               md(dados["ZDR"][z40]), round(float(np.nanmin(dados["RhoHV"][perto])), 3), md(dados["RhoHV"][z40]), md(dados["KDP"][z40]), int((det & perto).sum()))
            topo = max(topo, ele)
        r = np.linspace(0, ALC, 200)
        teto = ar.alt_radar(r, topo + FEIXE / 2)
        for col, (v, (_, _, _, rot)) in enumerate(VARS.items()):
            ax = eixos[lin, col]
            ax.set_facecolor("#e5e7eb")
            ax.fill_between(r * math.cos(math.radians(topo)), teto, 9, color="#9ca3af", zorder=3)
            ax.axhspan(ZF_BAIXO, ZF_ALTO, color="cyan", alpha=.18, zorder=2)
            ax.axhline(ZF_BAIXO, color="#0891b2", ls="--", lw=1, zorder=2)
            ax.axhline(ZF_ALTO, color="#0891b2", ls="--", lw=1, zorder=2)
            ax.axvline(R_AERO, color="black", ls=":", lw=1.3, zorder=4)
            ax.set_xlim(0, ALC)
            ax.set_ylim(0, 8)
            if lin == 0:
                ax.set_title(rot, fontweight="bold")
            if lin == len(HORAS) - 1:
                ax.set_xlabel(f"Distância do radar no azimute {AZ_AERO:.0f}° (km)")
            if col == 0:
                ax.set_ylabel(f"{h[:2]}:{h[2:4]} UTC ({int(h[:2]) - 3}:{h[2:4]} local)\nAltura acima do radar (km)")
            ax.annotate("aeroporto", (R_AERO, 7.6), xytext=(4, 0), textcoords="offset points", fontsize=9, zorder=6)
    for col, v in enumerate(VARS):
        fig.colorbar(pcs[v], ax=eixos[:, col], orientation="horizontal", shrink=.85, pad=.01, label=VARS[v][3])
    fig.suptitle("Corte vertical sobre o aeroporto. Faixa ciano: fusão (3,0–4,1 km). Pontos brancos: Z ≥ 45 dBZ e CC < 0,85. Cinza: acima do feixe mais alto.", fontweight="bold")
    fig.savefig(FIG / "corte_aeroporto_fusao_detritos.png", dpi=110)
    pr("figura", FIG / "corte_aeroporto_fusao_detritos.png")


if __name__ == "__main__":
    main()
