# -*- coding: utf-8 -*-
r"""Perfis temperatura do topo x raio efetivo (T-re), no método de Rosenfeld et al. (2008), com o GOES-19. 04/11/2026.

1. Refletância solar em 3,9 µm: R = (L7 - B7(T13)) / (Esun·mu0/pi - B7(T13)), com T13 como temperatura do topo.
2. re: R é comparada com uma tabela calculada aqui (Mie + DISORT, nuvem opaca, distribuição gama com variância 0,1),
   com índice de refração da água acima de -38 °C. Rosenfeld et al. usam uma tabela semelhante; para gelo, o valor é um re
   equivalente de esferas. Não há correção do vapor acima da nuvem.
3. Só pixels opacos: COD >= 15 (produto da NOAA) e T13 <= 283 K.
4. Para cada 1 °C, mediana e percentil 15 de re. Tg = temperatura mais quente a partir da qual re do percentil deixa de
   crescer com a altura (máximo do perfil, dentro de 1 µm); Rg = re em Tg.
Também calcula o perfil com o re da própria NOAA (produto CPS, 2,2 µm), como comparação independente.
Uso: perfil_tre.py [HHMM ...] imprime os perfis (gera a tabela na primeira vez). resumo_tre.py grava figuras/resumo_tre.txt.
"""
import math
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
DAD = AQUI / "dados_goes19_tre"
LON0, LAT0 = -52.6496, -27.1338
RE = np.array([4, 5, 6, 7, 8, 10, 12, 14, 17, 20, 24, 28, 32, 36, 40, 45, 50.])
SZA = np.arange(20, 71, 5.)
RAZ = np.arange(0, 181, 15.)
VZA = np.arange(30, 51, 5.)
M_AGUA, M_GELO = 1.357 - .00380j, 1.365 - .00730j  # 3,9 µm; Hale e Querry (1973) e Warren e Brandt (2008), aproximados


def tabela(m):
    import miepython
    from PythonicDISORT.pydisort import pydisort
    from PythonicDISORT.subroutines import interpolate
    lam, ve, nq = 3.9, .1, 32
    mu, w = np.polynomial.legendre.leggauss(1200)
    T = np.zeros((len(RE), len(SZA), len(VZA), len(RAZ)), "f4")
    for i, re in enumerate(RE):
        rr = np.linspace(.15 * re, 2.8 * re, 70)
        n = rr ** ((1 - 3 * ve) / ve) * np.exp(-rr / (re * ve))
        ext = sca = 0
        P = np.zeros_like(mu)
        for r, nn in zip(rr, n):
            x = 2 * math.pi * r / lam
            qe, qs, _, _ = miepython.efficiencies_mx(m, x)
            f = miepython.i_unpolarized(m, x, mu, norm="one")
            ext, sca = ext + nn * r * r * qe, sca + nn * r * r * qs
            P += nn * r * r * qs * f
        P *= 2 / (P * w).sum()
        chi = np.array([.5 * (w * P * np.polynomial.legendre.Legendre.basis(k)(mu)).sum() for k in range(400)])
        print(f"re {re:.0f}: albedo {sca / ext:.4f} g {chi[1]:.3f}", flush=True)
        for j, sz in enumerate(SZA):
            m0 = math.cos(math.radians(sz)) + 1e-4
            *_, u = pydisort(60., sca / ext, nq, np.clip(chi, 0, 1), m0, 1., 0., NLeg=nq, NFourier=nq, f_arr=float(chi[nq]), NT_cor=True)
            U = interpolate(u)
            T[i, j] = np.asarray(U(np.cos(np.radians(VZA)), 0., np.radians(RAZ))).reshape(len(VZA), len(RAZ)) * math.pi / m0
    return T


def sol(hm, lon, lat):
    h = int(hm[:2]) + (int(hm[2:]) + 6) / 60  # a varredura passa em -27° cerca de 6 min após o início
    d = 308 + h / 24
    g = 2 * math.pi * (d - 1) / 365
    dec = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    H = np.radians((h * 60 + eq + 4 * lon) / 4 - 180)
    la = np.radians(lat)
    cz = np.sin(la) * math.sin(dec) + np.cos(la) * math.cos(dec) * np.cos(H)
    az = np.arctan2(-np.sin(H) * math.cos(dec), math.sin(dec) * np.cos(la) - math.cos(dec) * np.sin(la) * np.cos(H))
    return cz, az


def navegar(x, y):
    X, Y = np.meshgrid(x, y)
    rq, rp, h, l0 = 6378137., 6356752.31414, 42164160., math.radians(-75.2)
    a = np.sin(X) ** 2 + np.cos(X) ** 2 * (np.cos(Y) ** 2 + (rq / rp) ** 2 * np.sin(Y) ** 2)
    b = -2 * h * np.cos(X) * np.cos(Y)
    rs = (-b - np.sqrt(b * b - 4 * a * (h * h - rq * rq))) / (2 * a)
    sx, sy, sz = rs * np.cos(X) * np.cos(Y), -rs * np.sin(X), rs * np.cos(X) * np.sin(Y)
    lat = np.arctan((rq / rp) ** 2 * sz / np.hypot(h - sx, sy))
    lon = l0 - np.arctan(sy / (h - sx))
    dl = l0 - lon
    cb = np.cos(lat) * np.cos(dl)
    vza = np.arctan2(np.sqrt(1 - cb ** 2), cb - rq / h)
    vaz = np.arctan2(np.sin(dl), -np.sin(lat) * np.cos(dl))
    return np.degrees(lon), np.degrees(lat), vza, vaz


def cod_na_grade(q):
    """O COD da NOAA vem em 4 km: repete cada valor nos 2x2 pixels de 2 km, com os mesmos índices de baixar_tre.py."""
    import baixar_tre as b
    p = {"rq": 6378137., "rp": 6356752.31414, "h": 42164160., "lon0": math.radians(-75.2)}
    lo, la = np.meshgrid(np.linspace(b.JAN[0], b.JAN[1], 60), np.linspace(b.JAN[2], b.JAN[3], 60))
    fx, fy = b.g.latlon_para_fixa(lo, la, p)
    d, o = 5.6e-5, .151844
    jj = np.rint((q["x"] + o) / d).astype(int) // 2 - int(((fx + o - d / 2) / (2 * d)).min())
    ii = np.rint((o - q["y"]) / d).astype(int) // 2 - int(((o - d / 2 - fy) / (2 * d)).min())
    c = q["cod"]
    return c[np.clip(ii, 0, c.shape[0] - 1)][:, np.clip(jj, 0, c.shape[1] - 1)]


def ESOL(q):
    """Irradiância solar no canal 7 (mW m-2 / cm-1): corpo negro de 5650 K a 1 UA. O arquivo da NOAA traz o campo vazio."""
    return math.pi * float(q["planck_fk1"]) / (math.exp(float(q["planck_fk2"]) / 5650) - 1) * (6.957e8 / 1.496e11) ** 2


def carregar(hm, T, Tg):
    from scipy.interpolate import RegularGridInterpolator as RG
    q = np.load(DAD / f"{hm}.npz")
    lon, lat, vza, vaz = navegar(q["x"], q["y"])
    cz, saz = sol(hm, lon, lat)
    B = lambda t: float(q["planck_fk1"]) / (np.exp(float(q["planck_fk2"]) / (float(q["planck_bc1"]) + float(q["planck_bc2"]) * t)) - 1)  # noqa: E731
    bt = B(q["T13"])
    au = float(q["earth_sun_distance_anomaly_in_AU"])
    R = (q["L7"] - bt) / (ESOL(q) * cz / (math.pi * au ** 2) - bt)
    # no DISORT, phi é a direção de propagação: 0 = espalhamento para a frente; sol e satélite do mesmo lado dão 180
    raz = np.degrees(np.abs((saz - vaz + math.pi) % (2 * math.pi) - math.pi))
    raz = 180 - raz
    sz, vz = np.clip(np.degrees(np.arccos(cz)), SZA[0], SZA[-1]), np.clip(np.degrees(vza), VZA[0], VZA[-1])
    out = []
    for tab in (T, Tg):
        pilha = np.stack([RG((SZA, VZA, RAZ), tab[i])((sz, vz, raz)) for i in range(len(RE))])
        re = np.full(R.shape, np.nan)
        for i in range(len(RE) - 1):  # R diminui com re
            m = (R <= pilha[i]) & (R > pilha[i + 1])
            re[m] = (RE[i] + (RE[i + 1] - RE[i]) * (pilha[i] - R) / (pilha[i] - pilha[i + 1]))[m]
        re[R <= pilha[-1]] = RE[-1]
        re[R > pilha[0]] = RE[0]
        out.append(re)
    tc = q["T13"] - 273.15
    re = np.where(tc > -38, out[0], out[1])
    return dict(lon=lon, lat=lat, tc=tc, R=R, re=re, re_agua=out[0], cod=cod_na_grade(q), cps=q["cps"], fase=q["fase"], sza=np.degrees(np.arccos(cz)), raz=raz, vza=np.degrees(vza))


def perfil(tc, re, pct, nmin=12):
    ts = np.arange(10, -81, -1)
    v = np.full(len(ts), np.nan)
    for k, t in enumerate(ts):
        m = (np.abs(tc - t) <= 1) & np.isfinite(re)
        if m.sum() >= nmin:
            v[k] = np.percentile(re[m], pct)
    return ts, v


def glaciacao(ts, v):
    """Primeira temperatura, descendo, em que o perfil suavizado chega a 1 µm do seu máximo entre 0 e -45 °C."""
    s = np.array([np.nanmean(v[max(0, k - 1): k + 2]) if np.isfinite(v[k]) else np.nan for k in range(len(v))])
    m = (ts <= 0) & (ts >= -45) & np.isfinite(s)
    if m.sum() < 20:
        return np.nan, np.nan
    k = np.nonzero(m & (s >= np.nanmax(s[m]) - 1))[0][0]
    return int(ts[k]), float(s[k])


def tabelas():
    arq = DAD / "tabela_re.npz"
    if not arq.exists():
        np.savez(arq, agua=tabela(M_AGUA), gelo=tabela(M_GELO))
    q = np.load(arq)
    return q["agua"], q["gelo"]


if __name__ == "__main__":
    Ta, Tge = tabelas()
    print("R(re) água, SZA 35, VZA 40, RAZ 90:", np.round(Ta[:, 3, 2, 6], 3))
    print("R(re) gelo:", np.round(Tge[:, 3, 2, 6], 3))
    for hm in sys.argv[1:] or ["1200", "1300", "1330"]:
        d = carregar(hm, Ta, Tge)
        k = np.hypot(d["lon"] - LON0, d["lat"] - LAT0).argmin()
        print(hm, "Chapecó: sza %.0f vza %.0f raz %.0f" % tuple(d[c].flat[k] for c in ("sza", "vza", "raz")))
        op = (d["cod"] >= 15) & (d["tc"] <= 10)
        for t in range(5, -80, -5):
            m = op & (np.abs(d["tc"] - t) <= 2.5)
            if m.sum() > 20:
                print(f"  {t:4d} n {m.sum():6d} R {np.nanmedian(d['R'][m]):.3f} re39 p15/50 {np.nanpercentile(d['re'][m], 15):.1f}/{np.nanmedian(d['re'][m]):.1f} cps p15/50 {np.nanpercentile(d['cps'][m], 15):.1f}/{np.nanmedian(d['cps'][m]):.1f} fase {np.bincount(np.nan_to_num(d['fase'][m], nan=9).astype(int), minlength=6)[:6]}")
