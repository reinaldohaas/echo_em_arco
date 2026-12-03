# -*- coding: utf-8 -*-
r"""Havia granizo? Onde ele derretia? 04/11/2026, 13:00–13:54 UTC.

Nível de fusão (corte_vertical_hidrometeoros.py, perfis QVP): banda brilhante a ~3,0 km acima do radar depois do
evento e 3,1–4,1 km antes; aqui usamos a faixa de 3,0 a 4,1 km. ZDR corrigido do viés medido em chuva fraca (0,6 dB).

Classes, só em gates com Z >= 50 dBZ (limiares de leitura, inspirados em classificadores polarimétricos de banda S,
não um classificador validado):
  GS  granizo seco ou graupel denso: acima de 4,1 km, ZDRc <= 0,5 dB, CC >= 0,93
  GF  granizo em fusão ou chuva com granizo: abaixo de 4,1 km, ZDRc <= 1,0 dB, CC de 0,85 a 0,97
  CH  chuva intensa de gotas grandes: abaixo de 3,0 km, ZDRc >= 1,5 dB, CC >= 0,97
  AN  CC < 0,85 (anômalo: detritos, granizo grande molhado ou não meteorológico)
Duas regiões: disco de 6 km seguindo o núcleo (posição extrapolada fora de 13:30–13:36) e todo o domínio de 5 a 60 km.
Saídas: figuras/granizo_fusao.csv, granizo_fusao_saida.txt, granizo_fusao.png.
"""
import csv
import datetime as dt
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
import analise_rotacao_checagens as ck  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
FIG = AQUI / "figuras"
VIES_ZDR = 0.6
ZF_BAIXO, ZF_ALTO = 3.0, 4.1
BANDAS = np.arange(0, 8.01, .5)
HORAS = ["130005", "130605", "131205", "131804", "132404", "133004", "133604", "134204", "134804", "135404"]
SAIDA = open(FIG / "granizo_fusao_saida.txt", "w", encoding="utf-8")


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def classes(Z, D, C, al):
    Dc = D - VIES_ZDR
    forte = np.isfinite(Z) & (Z >= 50)
    return {
        "GS": forte & (al >= ZF_ALTO) & (Dc <= .5) & (C >= .93),
        "GF": forte & (al < ZF_ALTO) & (Dc <= 1.0) & (C >= .85) & (C < .97),
        "CH": forte & (al < ZF_BAIXO) & (Dc >= 1.5) & (C >= .97),
        "AN": forte & (C < .85),
        "forte": forte,
    }


def main():
    linhas = []
    tops = []
    for h in HORAS:
        n_el = len(ar.volume(h, "dBZ"))
        acum = {r: {k: np.zeros(len(BANDAS) - 1, int) for k in ("GS", "GF", "CH", "AN", "forte")} for r in ("trilha", "dominio")}
        dz = {r: [[] for _ in range(len(BANDAS) - 1)] for r in ("trilha", "dominio")}
        for idx in range(n_el):
            sz = ar.volume(h, "dBZ")[idx]
            Z = ar.campo(sz)
            D, C = ar.campo(ar.volume(h, "ZDR")[idx]), ar.campo(ar.volume(h, "RhoHV")[idx])
            n = min(Z.shape[1], D.shape[1], C.shape[1])
            Z, D, C = Z[:, :n], D[:, :n], C[:, :n]
            x, y, r = ar.geom(sz, n)
            al = ar.alt_radar(np.broadcast_to(sz["ranges_km"][:n][None, :], Z.shape), sz["ele_deg"])
            cl = classes(Z, D, C, al)
            xc, yc, _ = ck.pos_nucleo(h, idx)
            regioes = {"trilha": (np.hypot(x - xc, y - yc) <= 6), "dominio": (r >= 5) & (r <= 60)}
            for nome, m in regioes.items():
                for b in range(len(BANDAS) - 1):
                    mb = m & (al >= BANDAS[b]) & (al < BANDAS[b + 1])
                    for k in acum[nome]:
                        acum[nome][k][b] += int((cl[k] & mb).sum())
                    sel = cl["forte"] & mb & (C >= .9)
                    dz[nome][b] += list((D - VIES_ZDR)[sel])
            gs = cl["GS"] & (r >= 5) & (r <= 60)
            if gs.any():
                for i, j in zip(*np.nonzero(gs)):
                    tops.append((h, sz["ele_deg"], float(al[i, j]), float(x[i, j]), float(y[i, j]), float(Z[i, j]), float(D[i, j] - VIES_ZDR), float(C[i, j]),
                                 float(np.hypot(x[i, j] - xc, y[i, j] - yc))))
        for nome in ("trilha", "dominio"):
            for b in range(len(BANDAS) - 1):
                f = acum[nome]["forte"][b]
                q = dz[nome][b]
                linhas.append({"hora": f"{h[:2]}:{h[2:4]}", "regiao": nome, "base_km": BANDAS[b], "n_Z50": int(f),
                               "GS": int(acum[nome]["GS"][b]), "GF": int(acum[nome]["GF"][b]), "CH": int(acum[nome]["CH"][b]), "AN": int(acum[nome]["AN"][b]),
                               "ZDRc_med_Z50": round(float(np.median(q)), 2) if q else ""})
        for v in ("dBZ", "ZDR", "RhoHV", "KDP", "W", "V"):
            ar._cache.pop((h, v), None)

    with open(FIG / "granizo_fusao.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    pr("[1] por hora e região: gates com Z>=50 e, entre eles, GS (acima de 4,1 km), GF (abaixo de 4,1 km), CH, AN; e alturas")
    for h in HORAS:
        for nome in ("trilha", "dominio"):
            q = [l for l in linhas if l["hora"] == f"{h[:2]}:{h[2:4]}" and l["regiao"] == nome]
            tot = {k: sum(l[k] for l in q) for k in ("n_Z50", "GS", "GF", "CH", "AN")}
            alt = {k: [l["base_km"] for l in q if l[k] > 0] for k in ("GS", "GF", "AN")}
            pr(f"{h[:2]}:{h[2:4]}", nome, *[f"{k}={v}" for k, v in tot.items()],
               "GS em " + (f"{min(alt['GS']):.1f}–{max(alt['GS']) + .5:.1f} km" if alt["GS"] else "—"),
               "GF em " + (f"{min(alt['GF']):.1f}–{max(alt['GF']) + .5:.1f} km" if alt["GF"] else "—"))
    pr("[2] perfil do ZDR corrigido (mediana, Z>=50, CC>=0,9) na trilha, por camada de 0,5 km; colunas = horas")
    pr("base_km", *[h[:4] for h in HORAS])
    for b in BANDAS[:-1]:
        pr(b, *[next((l["ZDRc_med_Z50"] for l in linhas if l["hora"] == f"{h[:2]}:{h[2:4]}" and l["regiao"] == "trilha" and l["base_km"] == b), "") for h in HORAS])
    pr(f"[3] gates GS (granizo seco/graupel denso acima de {ZF_ALTO} km) no domínio: {len(tops)}")
    for t in sorted(tops, key=lambda t: -t[5])[:25]:
        pr(*[t[0][:4], t[1], round(t[2], 1), round(t[3], 1), round(t[4], 1), t[5], round(t[6], 2), round(t[7], 2), round(t[8], 1)])
    perto = [t for t in tops if t[8] <= 10]
    pr(f"    a menos de 10 km da trilha: {len(perto)}; horas: {sorted(set(t[0][:4] for t in perto))}")

    fig, eixos = plt.subplots(1, 3, figsize=(18, 6.2), constrained_layout=True, sharey=True)
    hh = [dt.datetime.strptime(h, "%H%M%S") for h in HORAS]
    xs = np.arange(len(HORAS))
    for ax, (k, tit) in zip(eixos, (("GS", "Granizo seco ou graupel denso (acima da fusão)"), ("GF", "Granizo em fusão ou chuva com granizo"), ("CH", "Chuva intensa de gotas grandes"))):
        M = np.full((len(BANDAS) - 1, len(HORAS)), np.nan)
        for j, h in enumerate(HORAS):
            for b in range(len(BANDAS) - 1):
                l = next(l for l in linhas if l["hora"] == f"{h[:2]}:{h[2:4]}" and l["regiao"] == "trilha" and l["base_km"] == BANDAS[b])
                if l["n_Z50"] >= 5:
                    M[b, j] = 100 * l[k] / l["n_Z50"]
        pc = ax.pcolormesh(np.arange(len(HORAS) + 1) - .5, BANDAS, M, cmap="magma", vmin=0, vmax=60, shading="flat")
        ax.axhspan(ZF_BAIXO, ZF_ALTO, color="cyan", alpha=.15)
        ax.axhline(ZF_BAIXO, color="cyan", ls="--", lw=1)
        ax.axhline(ZF_ALTO, color="cyan", ls="--", lw=1)
        ax.axvline(HORAS.index("133004"), color="white", ls=":", lw=1.5)
        ax.set_xticks(xs, [f"{(x - dt.timedelta(hours=3)):%H:%M}" for x in hh], rotation=45)
        ax.set_title(tit, fontweight="bold", fontsize=11)
        ax.set_xlabel("Hora local (núcleo extrapolado fora de 10:30–10:36)")
    eixos[0].set_ylabel("Altura acima do radar (km)")
    fig.colorbar(pc, ax=eixos, shrink=.85, label="% dos gates com Z ≥ 50 dBZ, em 6 km da trilha")
    fig.suptitle("Faixa ciano: nível de fusão estimado pela banda brilhante (3,0–4,1 km acima do radar). Linha pontilhada: passagem no aeroporto. Classes por limiares simples.", fontweight="bold")
    fig.savefig(FIG / "granizo_fusao.png", dpi=115)


if __name__ == "__main__":
    main()
