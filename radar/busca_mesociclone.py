# -*- coding: utf-8 -*-
r"""Há mesociclone em níveis médios? Busca objetiva, 04/11/2026, 12:30-13:54 UTC, de 20 a 110 km do radar.

Nos gates com Z >= 30 dBZ e altura de 1,5 a 8 km acima do radar, calcula-se o cisalhamento azimutal por mínimos quadrados em
5 km de arco x 2,5 km de alcance. As diferenças de V são tomadas em relação ao gate central e reduzidas ao intervalo de
Nyquist, de modo que o resultado não depende da correção de aliasing (vale enquanto a diferença na janela for menor que Vn,
de 20,8 a 31,3 m/s). No Hemisfério Sul, rotação ciclônica é horária, e V diminui com o azimute. Núcleo: gates contíguos com |cis.| >= 5e-3 1/s,
área de 4 a 80 km2, alongamento <= 3, e diferença de velocidade (P95 - P5) / 2 >= 15 m/s em 4 km de raio.
Coluna: núcleos do mesmo volume a <= 4 km na horizontal (corrigidos do movimento), cobrindo >= 3 km na vertical.
Persistência: colunas em volumes seguidos a <= 6 km da posição prevista, por >= 3 volumes (12 min). O sinal anticiclônico passa
pelos mesmos critérios e serve de controle. Verificação: com um 3o argumento "VMAX,RAIO,x,y", soma-se a V um vórtice ciclônico de
Rankine (m/s, km; posição às 13:12, levado pelo movimento da linha), para ver se a busca o encontraria.
Uso: busca_mesociclone.py [cisalhamento] [Vrot] [vórtice]. Saída: figuras/busca_mesociclone.txt.
"""
import datetime as dt
import pathlib
import sys
import warnings

import numpy as np
from scipy.ndimage import label, uniform_filter

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402
import analise_velocidade as av  # noqa: E402

warnings.simplefilter("ignore")
ar.RMAX = 110.0
LIM, VROT = float(sys.argv[1]) if len(sys.argv) > 1 else 5e-3, float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
INJ = [float(q) for q in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
UX, UY = .0404 * .9987, -.0404 * .05
saida = open(AQUI / "figuras" / "busca_mesociclone.txt", "a" if len(sys.argv) > 1 else "w", encoding="utf-8")


def pr(*a):
    print(*a, flush=True)
    print(*a, file=saida, flush=True)


def suavizar(V, vn):
    """Média circular 3x3 (fase da velocidade), que não sofre com a dobra; exige 5 gates válidos."""
    ok = np.isfinite(V)
    f = np.where(ok, np.exp(1j * np.pi * np.where(ok, V, 0) / vn), 0)
    m = uniform_filter(f.real, 3, mode="wrap") + 1j * uniform_filter(f.imag, 3, mode="wrap")
    n = uniform_filter(ok.astype(float), 3, mode="wrap") * 9
    return np.where((n > 4.5) & (np.abs(m) * 9 / np.maximum(n, 1) > .6), np.angle(m) * vn / np.pi, np.nan)


def dobra(d, vn):
    return (d + vn) % (2 * vn) - vn


def cis(V, vn, az, r, dr):
    daz = np.radians(np.median(np.diff(az)))
    out = np.full(V.shape, np.nan)
    nr = max(1, int(round(2.5 / dr)) | 1)
    for k0 in range(0, V.shape[1], 20):
        sl = slice(k0, min(k0 + 20, V.shape[1]))
        if r[sl][-1] < 18:
            continue
        n = int(np.clip(round(2.5 / (r[sl].mean() * daz)), 2, 20))
        e = slice(max(0, k0 - nr), min(V.shape[1], k0 + 20 + nr))
        W = V[:, e]
        s0 = s1 = s2 = sv = sv1 = 0
        for d in range(-n, n + 1):
            w = dobra(np.roll(W, -d, 0) - W, vn)
            o = np.isfinite(w).astype(float)
            w = np.where(o > 0, w, 0)
            s0, s1, s2, sv, sv1 = s0 + o, s1 + o * d, s2 + o * d * d, sv + w, sv1 + w * d
        b = (s0 * sv1 - s1 * sv) / (s0 * s2 - s1 ** 2)
        b[s0 < .7 * (2 * n + 1)] = np.nan
        ok = np.isfinite(b).astype(float)
        c = uniform_filter(ok, size=(1, nr))
        b = np.where(c >= .5, uniform_filter(np.where(ok > 0, b, 0), size=(1, nr)) / np.maximum(c, .01), np.nan)
        out[:, sl] = b[:, sl.start - e.start: sl.stop - e.start] / (r[sl][None] * daz * 1000)
    return out


def main():
    horas = [h for h in ar.horas() if "1230" <= h[:4] <= "1354"]
    colunas = {1: [], -1: []}
    for h in horas:
        nuc = {1: [], -1: []}
        t0 = dt.datetime.strptime("20261104" + h, "%Y%m%d%H%M%S")
        tf = ar.tempos_fatias(h)
        nz = 0
        for idx in range(len(ar.volume(h, "V"))):
            s = ar.volume(h, "V")[idx]
            V = ar.campo(s)
            vn = av.nyquist(ar.VOL / f"20261104{h}00V.vol", idx)
            ele = s["ele_deg"]
            x, y, r = ar.geom(s, V.shape[1])
            r1 = s["ranges_km"][:V.shape[1]]
            alt = ar.alt_radar(r1, ele)
            faixa = (alt >= 1.5) & (alt <= 8) & (r1 >= 20)
            if not faixa.any():
                continue
            Z = ar.campo(ar.volume(h, "dBZ")[idx])
            Z = Z[:V.shape[0]] if Z.shape[0] >= V.shape[0] else np.pad(Z, ((0, V.shape[0] - Z.shape[0]), (0, 0)), constant_values=np.nan)
            if INJ:
                d = (tf[idx][0] - dt.datetime(2026, 11, 4, 13, 12)).total_seconds()
                ex, ey = x - INJ[2] - UX * d, y - INJ[3] - UY * d
                R = np.hypot(ex, ey)
                vt = INJ[0] * np.where(R < INJ[1], R / INJ[1], INJ[1] / np.maximum(R, .01))
                V = dobra(V + vt * (ey * x - ex * y) / np.maximum(R * r, .01), vn)  # horário: (u, v) = vt (ey, -ex) / R
            Vs = suavizar(V, vn)
            C = cis(Vs, vn, s["azimuths"], r1, s["rstep_km"])
            C[:, ~faixa] = np.nan
            C[~(Z >= 30)] = np.nan
            nz += int(np.isfinite(C).sum())
            area = r1 * np.radians(np.median(np.diff(s["azimuths"]))) * s["rstep_km"]
            d = (tf[idx][0] - t0).total_seconds()
            for sg in (1, -1):  # 1 = ciclônico (horário)
                rot, k = label(-sg * C >= LIM)
                for q in range(1, k + 1):
                    i, j = np.nonzero(rot == q)
                    A = area[j].sum()
                    if not 4 <= A <= 80:
                        continue
                    px, py = x[i, j], y[i, j]
                    ev = np.linalg.eigvalsh(np.cov(px, py))
                    if np.sqrt(ev[1] / max(ev[0], 1e-6)) > 3:
                        continue
                    cx, cy = px.mean(), py.mean()
                    viz = Vs[(np.hypot(x - cx, y - cy) <= 4) & np.isfinite(Vs)]
                    viz = dobra(viz - np.angle(np.exp(1j * np.pi * viz / vn).mean()) * vn / np.pi, vn)
                    vr = (np.percentile(viz, 95) - np.percentile(viz, 5)) / 2
                    if vr >= VROT:
                        nuc[sg].append((cx - UX * d, cy - UY * d, float(ar.alt_radar(np.hypot(cx, cy), ele)), vr, float(np.nanmax(np.abs(C[i, j])) * 1e3)))
        for c in nuc[1] if not INJ else []:
            pr(f"     núcleo ciclônico: x {c[0]:.0f} y {c[1]:.0f} km, {c[2]:.1f} km acima do radar, Vrot {c[3]:.0f} m/s")
        for sg in (1, -1):
            N = nuc[sg][:]
            while N:
                g = [N.pop(0)]
                mudou = True
                while mudou:
                    mudou = False
                    for c in N[:]:
                        if min(np.hypot(c[0] - u[0], c[1] - u[1]) for u in g) <= 4:
                            g.append(c)
                            N.remove(c)
                            mudou = True
                a = np.array(g)
                if np.ptp(a[:, 2]) >= 3:
                    colunas[sg].append((t0, a[:, 0].mean(), a[:, 1].mean(), a[:, 2].min(), a[:, 2].max(), a[:, 3].max(), a[:, 4].max(), len(g)))
        pr(h[:4], "gates analisados", nz, "| núcleos cicl./anticicl.", len(nuc[1]), len(nuc[-1]), "| colunas >= 3 km", sum(c[0] == t0 for c in colunas[1]), sum(c[0] == t0 for c in colunas[-1]))
        ar._cache.clear()
    for sg, nome in ((1, "ciclônico"), (-1, "anticiclônico")):
        tr = []
        for c in colunas[sg]:
            for q in tr:
                u = q[-1]
                d = (c[0] - u[0]).total_seconds()
                if 0 < d <= 400 and np.hypot(u[1] + UX * d - c[1], u[2] + UY * d - c[2]) <= 6:
                    q.append(c)
                    break
            else:
                tr.append([c])
        pr(f"\n{nome}: {len(colunas[sg])} colunas, {sum(len(q) >= 2 for q in tr)} trilhas com >= 2 volumes, {sum(len(q) >= 3 for q in tr)} com >= 3")
        for q in tr:
            for c in q:
                pr("  *" if len(q) >= 3 else "   ", len(q), c[0].strftime("%H:%M"), f"x {c[1]:.0f} y {c[2]:.0f} km | {c[3]:.1f}-{c[4]:.1f} km | Vrot {c[5]:.0f} m/s | cis {c[6]:.1f}e-3 | n {c[7]} | aeroporto {np.hypot(c[1] + 4.54, c[2] + 9.45):.0f} km")

pr(f"\n=== limiar {LIM} 1/s, Vrot {VROT} m/s, vórtice somado: {INJ}")
main()
