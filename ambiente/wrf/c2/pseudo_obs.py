# -*- coding: utf-8 -*-
r"""Observações sintéticas de T e umidade para o observation nudging do d02 da C2 (OBS_DOMAIN201), de 10 em 10 min.

Convecção: coluna com a temperatura da parcela mais instável do ERA5 e ar saturado, do NCL a 300 hPa, nas células de 9 km com
  - raios do GLM (GOES-19): NMIN ou mais em 10 min, das 02:30 às 12:30 UTC;
  - radar de Chapecó, das 12:00 às 12:30: refletividade máxima >= 40 dBZ entre 5 e 9 km acima do radar (acima da fusão), até 180 km. Nessa
    área e nesse período, o radar substitui o GLM.
Céu limpo: T e umidade do ERA5 de 800 a 300 hPa, a cada 27 km, onde o topo de 10,3 µm está acima de -10 °C num raio de 40 km
  e não houve raio a menos de 60 km em 30 min. Serve para impedir convecção que não existiu.
Não entram a velocidade radial, as estações nem a refletividade depois das 12:30: ficam para verificar a rodada.
C3: só os núcleos (8 raios ou mais em 10 min; radar >= 45 dBZ), porque a C2 ficou com o dobro da área de 45 dBZ do radar.
Uso: python ambiente\wrf\c2\pseudo_obs.py [C3]. Saída: dados/OBS_DOMAIN201 (C3: dados/C3/OBS_DOMAIN201) e pseudo_obs.png
"""
import math
import pathlib
import sys

import eccodes as ec
import numpy as np
from scipy.ndimage import distance_transform_edt, minimum_filter

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path[:0] = [str(AQUI), str(RAIZ / "radar"), str(RAIZ / "satelite")]
import montar  # noqa: E402

DADOS = AQUI / "dados"
C3 = "C3" in sys.argv[1:]
NMIN, ZMIN, SAIDA = (8, 45, "C3/OBS_DOMAIN201") if C3 else (2, 40, "OBS_DOMAIN201")
PC = [900, 850, 800, 750, 700, 650, 600, 550, 500, 450, 400, 350, 300]
PL = [800, 700, 600, 500, 400, 300]
RAD = (-52.60374, -27.04879)


def es(t):
    return 6.1078 * np.exp(17.2693882 * (t - 273.16) / (t - 35.86))  # a mesma fórmula do rh2r do WRF


def ei(t):
    return 6.1078 * np.exp(21.8745584 * (t - 273.16) / (t - 7.66))


def ler_era5():
    """d[(nome, nível, hora)] com latitude crescente; grade de 0,25°."""
    d, g = {}, None
    for arq in ("era5_pressure_20261104.grib", "era5_surface_20261104.grib"):
        with open(DADOS / arq, "rb") as f:
            while (h := ec.codes_grib_new_from_file(f)) is not None:
                n = ec.codes_get(h, "shortName")
                if n in ("t", "r", "sp"):
                    ni, nj = ec.codes_get(h, "Ni"), ec.codes_get(h, "Nj")
                    if g is None:
                        g = (ec.codes_get(h, "longitudeOfFirstGridPointInDegrees"), ec.codes_get(h, "latitudeOfLastGridPointInDegrees"))
                        g = ((g[0] + 180) % 360 - 180, g[1])
                    d[n, ec.codes_get(h, "level") if n != "sp" else 0, ec.codes_get(h, "validityTime") // 100] = ec.codes_get_values(h).reshape(nj, ni)[::-1]
                ec.codes_release(h)
    return d, g


def parcela(p, t, r):
    """Temperatura da parcela mais instável (maior theta-e entre a superfície e 700 hPa) em PC; NaN abaixo do NCL."""
    q = .622 * r * es(t) / 100 / (p - r * es(t) / 100)
    td = 243.5 / (17.67 / np.log(np.maximum(q * p / (.622 + q), 1e-3) / 6.112) - 1) + 273.15
    tl = 1 / (1 / (td - 56) + np.log(t / td) / 800) + 56
    the = t * (1000 / p) ** (.2854 * (1 - .28 * q)) * np.exp((3376 / tl - 2.54) * q * (1 + .81 * q))
    k = int(np.argmax(np.where(p >= 700, the, 0)))
    pl = p[k] * (tl[k] / t[k]) ** 3.496
    out, T, P = np.full(len(PC), np.nan), tl[k], pl
    for i, alvo in enumerate(PC):
        if alvo > pl:
            continue
        while P > alvo:
            dp = min(2., P - alvo)
            ws = .622 * es(T) / (P - es(T))
            T -= dp * (287 * T + 2.5e6 * ws) / (P * (1004 + 2.5e6 ** 2 * ws * .622 / (287 * T * T)))
            P -= dp
        out[i] = T
    return out


def umidade(t):
    """UR em relação à água: 100% acima de 0 °C, saturação em relação ao gelo abaixo de -20 °C."""
    f = np.clip((273.16 - t) / 20, 0, 1)
    return 100 * (1 - f + f * ei(t) / es(t))


def radar(hm, X, Y):
    from leitor_vol_chapeco import ler_volume_rainbow
    cx, cy = montar.IDA.transform(*RAD)
    m = np.zeros(X.shape)
    for s in ler_volume_rainbow(next((RAIZ / "radar" / "dados_chp_vol").glob(f"20261104{hm}*dBZ.vol")))["slices"]:
        e, r = math.radians(s["ele_deg"]), np.asarray(s["ranges_km"])
        a = np.radians(s["azimuths"])[:, None]
        z = r * math.sin(e) + r ** 2 / 16990
        ok = (np.nan_to_num(s["data"], nan=-99) >= ZMIN) & (z >= 5) & (z <= 9) & (r >= 15) & (r <= 180)
        x, y = cx + 1000 * (r * math.cos(e) * np.sin(a))[ok], cy + 1000 * (r * math.cos(e) * np.cos(a))[ok]
        np.add.at(m, (((y - Y[0, 0]) / 9000 + .5).astype(int), ((x - X[0, 0]) / 9000 + .5).astype(int)), 1)
    return m >= 5, np.hypot(X - cx, Y - cy) <= 180e3


def bloco(minuto, lo, la, tipo, niveis):
    L = [f" 20261104{int(minuto) // 60:02d}{int(minuto) % 60:02d}00", f"  {la:9.4f} {lo:9.4f} ", f"  {tipo:<40s}   {'PSEUDO OBS':<40s}   ",
         f"  {'FM-35 TEMP':<16s}  {tipo:<16s}  {0.:8.0f}  {'T':>4s}  {'F':>4s}  {len(niveis):5d}"]
    v = -888888.
    for p, t, r in niveis:
        L.append(" " + "".join(f"{a:11.3f} {b:11.3f} " for a, b in ((p * 100, 0), (v, v), (t, 0), (v, v), (v, v), (r, 0))))
    return L


def main():
    import rosenfeld_desenvolvimento as rd
    D, (lon0, lat0) = ler_era5()
    xs, ys = montar.IDA.transform(*montar.SO2)
    X, Y = np.meshgrid(xs + 9000 * (np.arange(163) + .5), ys + 9000 * (np.arange(107) + .5))
    LO, LA = montar.lonlat(X, Y)
    I, J = np.rint((LO - lon0) * 4).astype(int), np.rint((LA - lat0) * 4).astype(int)
    F = np.load(DADOS / "glm.npz")["flashes"]
    fx, fy = montar.IDA.transform(F[:, 1].astype(float), F[:, 2].astype(float))
    ci, cj = np.floor((fx - xs) / 9000).astype(int), np.floor((fy - ys) / 9000).astype(int)
    ok = (ci >= 0) & (ci < 163) & (cj >= 0) & (cj < 107)

    def raios(a, b):
        m = np.zeros(X.shape)
        k = ok & (F[:, 0] >= a) & (F[:, 0] < b)
        np.add.at(m, (cj[k], ci[k]), 1)
        return m

    niv = np.array(sorted({k[1] for k in D if k[0] == "t" and k[1] >= 100}, reverse=True), float)
    memo, L, quadros = {}, [], {}
    print("UTC | células com convecção (raios, radar) | colunas de céu limpo | níveis")
    for m in range(150, 751, 10):
        h = min(round(m / 60), 18)
        conv = raios(m - 5, m + 5) >= NMIN
        nr = 0
        if m >= 720:
            ec_, dentro = radar(f"12{(m - 720) // 6 * 6:02d}", X, Y)
            conv = np.where(dentro, ec_, conv)
            nr = int((ec_ & dentro).sum())
        tb = rd.infravermelho(308, h)
        tb = tb[np.clip(np.rint((-20 - LA) / .04).astype(int), 0, 375), np.clip(np.rint((LO + 66) / .04).astype(int), 0, 500)]
        perto = raios(m - 30, m + 30) >= 1
        limpo = (minimum_filter(tb, 9) > -10) & ((distance_transform_edt(~perto) if perto.any() else np.full(X.shape, 99)) > 6.7) & ~conv
        grade = np.zeros(X.shape, bool)
        grade[1::3, 1::3] = True
        limpo &= grade
        n = 0
        for j, i in np.argwhere(conv | limpo):
            a, b = J[j, i], I[j, i]
            c = (h, a, b, bool(conv[j, i]))
            if c not in memo:
                sp = D["sp", 0, h][a, b] / 100
                if c[3]:
                    s = niv < sp
                    t, r = (np.array([D[v, int(k), h][a, b] for k in niv[s]]) for v in "tr")
                    tp, te = parcela(niv[s], t, np.clip(r, 1, 100)), np.interp(PC, niv[s][::-1], t[::-1])
                    memo[c] = [(p, max(x, y), umidade(max(x, y))) for p, x, y in zip(PC, tp, te) if np.isfinite(x) and p < sp - 20]
                else:
                    memo[c] = [(p, D["t", p, h][a, b], float(np.clip(D["r", p, h][a, b], 1, 100) if D["t", p, h][a, b] > 250.16 else np.clip(D["r", p, h][a, b], 1, 100) * ei(D["t", p, h][a, b]) / es(D["t", p, h][a, b]))) for p in PL] if sp > 850 else []
            if memo[c]:
                L += bloco(m, LO[j, i], LA[j, i], "CONVECCAO" if c[3] else "CEU LIMPO", memo[c])
                n += len(memo[c])
        quadros[m] = (conv, limpo, tb)
        print(f"{m // 60:02d}:{m % 60:02d} | {conv.sum()} ({conv.sum() - nr}, {nr}) | {limpo.sum()} | {n}", flush=True)
    (DADOS / SAIDA).parent.mkdir(exist_ok=True)
    (DADOS / SAIDA).write_text("\n".join(L) + "\n", newline="\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ex = plt.subplots(4, 3, figsize=(16, 15), constrained_layout=True)
    for ax, m in zip(ex.flat, (180, 210, 240, 270, 300, 360, 420, 480, 540, 600, 660, 750)):
        c, l, tb = quadros[m]
        ax.pcolormesh(LO, LA, tb, cmap="gray_r", vmin=-90, vmax=20)
        ax.plot(LO[l], LA[l], ".", color="tab:blue", ms=1.5)
        ax.plot(LO[c], LA[c], "s", color="red", ms=1.6)
        ax.plot(*montar.CHAPECO, "y^", mec="k")
        ax.set_title(f"{m // 60:02d}:{m % 60:02d} UTC")
    fig.savefig((DADOS / SAIDA).parent / "pseudo_obs.png", dpi=80)
    return memo


if __name__ == "__main__":
    main()
