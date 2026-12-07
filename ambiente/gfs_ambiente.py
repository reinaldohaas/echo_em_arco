# -*- coding: utf-8 -*-
r"""Ambiente de 4/11/2026 em Chapecó pela análise do GFS 0,25°: que motor o ambiente oferecia ao vento de superfície?

Sem sondagem no dia, usa a análise das 12 UTC (f000, antes de a linha chegar às 13:30 UTC) e as previsões de 1 e 2 h
da mesma rodada, do bucket público noaa-gfs-bdp-pds (AWS). Baixa só as mensagens necessárias, por intervalo de bytes
do índice .idx: HGT, TMP, RH, UGRD e VGRD em níveis de pressão, e campos de superfície.
Para o ponto de grade mais próximo do aeroporto e para os vizinhos num raio de ~1°, calcula com MetPy:
  CAPE e CIN de superfície, da camada misturada (100 hPa) e da parcela mais instável; DCAPE (Gilmore e Wicker 1998);
  nível de congelamento e de bulbo úmido zero; água precipitável; taxa de variação de 700 a 500 hPa; déficit de
  θe entre a superfície e o mínimo em 700–400 hPa; cisalhamento 0–1, 0–3 e 0–6 km; vento médio de 3 a 6 km e
  máximo abaixo de 6 km; vento em 850, 700 e 500 hPa.
Compara com a rajada de 35 m/s (126 km/h) e com o deslocamento da linha, ~40 m/s para leste (radar).
  √(2·DCAPE) é um teto para a velocidade da corrente descendente, sem mistura nem arrasto.
Uso: python ambiente\gfs_ambiente.py
Saída: ambiente/figuras/gfs_ambiente.txt e ambiente/figuras/gfs_sondagem_chapeco.png; dados em ambiente/dados_gfs/
Requer eccodes, eccodeslib e metpy.
"""
import math
import pathlib
import urllib.request

import eccodes
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import metpy.calc as mpcalc
import numpy as np
from metpy.plots import SkewT
from metpy.units import units

AQUI = pathlib.Path(__file__).resolve().parent
DADOS = AQUI / "dados_gfs"
FIG = AQUI / "figuras"
BASE = "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20261104/{c:02d}/atmos/gfs.t{c:02d}z.pgrb2.0p25.f{f:03d}"
AERO = (-52.66, -27.134)      # lon, lat do aeroporto de Chapecó (aprox.)
NIVEIS = [1000, 975, 950, 925, 900, 850, 800, 750, 700, 650, 600, 550, 500, 450, 400, 350, 300, 250, 200, 150, 100]
VARS_P = ("HGT", "TMP", "RH", "UGRD", "VGRD")
VARS_S = {("PRES", "surface"), ("HGT", "surface"), ("TMP", "2 m above ground"), ("DPT", "2 m above ground"),
          ("UGRD", "10 m above ground"), ("VGRD", "10 m above ground"), ("GUST", "surface"),
          ("CAPE", "surface"), ("CIN", "surface"), ("PWAT", "entire atmosphere (considered as a single layer)")}
RAJADA, DESLOC = 35.0, 40.0
SAIDA = None


def pr(*a):
    print(*a, flush=True)
    print(*a, file=SAIDA, flush=True)


def baixar(fh, ciclo=12):
    destino = DADOS / f"gfs.t{ciclo:02d}z.f{fh:03d}.recorte.grib2"
    if destino.exists():
        return destino
    url = BASE.format(c=ciclo, f=fh)
    idx = urllib.request.urlopen(url + ".idx", timeout=60).read().decode().splitlines()
    linhas = [l.split(":") for l in idx]
    pedacos = []
    for i, l in enumerate(linhas):
        var, niv = l[3], l[4]
        quer = (var in VARS_P and niv.endswith(" mb") and niv.split()[0] in {str(n) for n in NIVEIS}) or (var, niv) in VARS_S
        if quer:
            ini = int(l[1])
            fim = int(linhas[i + 1][1]) - 1 if i + 1 < len(linhas) else ""
            pedacos.append((ini, fim))
    with open(destino, "wb") as fh_:
        for ini, fim in pedacos:
            req = urllib.request.Request(url, headers={"Range": f"bytes={ini}-{fim}"})
            fh_.write(urllib.request.urlopen(req, timeout=120).read())
    print(f"{ciclo:02d}z f{fh:03d}: {len(pedacos)} mensagens em {destino.name}")
    return destino


def transecto(ciclo, fh):
    """Índices ao longo da latitude do aeroporto, de 57 a 50 °O (a linha vinha de oeste a ~40 m/s)."""
    c, lat, lon = ler(baixar(fh, ciclo), -53.5, AERO[1], raio=3.6)
    j = int(np.abs(lat - AERO[1]).argmin())
    pr(f"\n## transecto em {lat[j]:.2f}°, {ciclo:02d} UTC + {fh} h (válido {ciclo + fh:02d} UTC); aeroporto em {AERO[0]}°")
    pr("  lon     MLCAPE MUCAPE  DCAPE dThetaE  PW_mm  LCL_m sh0-6 V3-6km dir3-6 V500  rajada_mod")
    for i in range(len(lon)):
        if abs((lon[i] * 2) - round(lon[i] * 2)) > 1e-6:
            continue
        try:
            r = indices(*sondagem(c, j, i)[:6])
        except Exception as e:  # noqa: BLE001
            pr(f"  {lon[i]:6.2f} erro {e}")
            continue
        pr(f"  {lon[i]:6.2f} {r['MLCAPE']:6.0f} {r['MUCAPE']:6.0f} {r['DCAPE']:6.0f} {r['dThetaE_K']:7.1f} "
           f"{r['PW_mm']:6.1f} {r['LCL_m']:6.0f} {r['shear_0-6km']:5.1f} {r['vento_3-6km']:6.1f} {r['dir_3-6km']:6.0f} "
           f"{r['V500']:5.1f} {c[('gust', 'surface', 0)][j, i]:6.1f}")


def ler(caminho, lon0, lat0, raio=1.0):
    """Devolve {(shortName, typeOfLevel, level): matriz} recortada num quadrado de ±raio graus, e as coordenadas."""
    campos, lat, lon = {}, None, None
    with open(caminho, "rb") as f:
        while True:
            g = eccodes.codes_grib_new_from_file(f)
            if g is None:
                break
            try:
                ni, nj = eccodes.codes_get(g, "Ni"), eccodes.codes_get(g, "Nj")
                v = eccodes.codes_get_values(g).reshape(nj, ni)
                if lat is None:
                    la = eccodes.codes_get_array(g, "latitudes").reshape(nj, ni)[:, 0]
                    lo = eccodes.codes_get_array(g, "longitudes").reshape(nj, ni)[0, :]
                    lo = np.where(lo > 180, lo - 360, lo)
                    jj = np.nonzero(np.abs(la - lat0) <= raio)[0]
                    ii = np.nonzero(np.abs(lo - lon0) <= raio)[0]
                    lat, lon = la[jj], lo[ii]
                k = (eccodes.codes_get(g, "shortName"), eccodes.codes_get(g, "typeOfLevel"), eccodes.codes_get(g, "level"))
                campos[k] = v[np.ix_(jj, ii)]
            finally:
                eccodes.codes_release(g)
    return campos, lat, lon


def sondagem(c, j, i):
    """Perfil no ponto (j, i): p, z, T, Td, u, v, do solo para cima, só níveis acima da superfície."""
    ps = c[("sp", "surface", 0)][j, i] / 100
    zs = c[("orog", "surface", 0)][j, i]
    p, z, t, rh, u, v = [], [], [], [], [], []
    for n in NIVEIS:
        if n >= ps - 5:
            continue
        p.append(n)
        z.append(c[("gh", "isobaricInhPa", n)][j, i])
        t.append(c[("t", "isobaricInhPa", n)][j, i] - 273.15)
        rh.append(c[("r", "isobaricInhPa", n)][j, i])
        u.append(c[("u", "isobaricInhPa", n)][j, i])
        v.append(c[("v", "isobaricInhPa", n)][j, i])
    t2 = c[("2t", "heightAboveGround", 2)][j, i] - 273.15
    d2 = c[("2d", "heightAboveGround", 2)][j, i] - 273.15
    u10, v10 = c[("10u", "heightAboveGround", 10)][j, i], c[("10v", "heightAboveGround", 10)][j, i]
    P = np.array([ps] + p) * units.hPa
    Z = (np.array([zs + 2] + z) - zs) * units.m           # altura acima do solo
    T = np.array([t2] + t) * units.degC
    Td = np.concatenate([[d2], mpcalc.dewpoint_from_relative_humidity(np.array(t) * units.degC,
                                                                        np.clip(rh, 1, 100) * units.percent).m]) * units.degC
    U = np.array([u10] + u) * units("m/s")
    V = np.array([v10] + v) * units("m/s")
    return P, Z, T, Td, U, V, zs


def interp_z(Z, X, alvo):
    return float(np.interp(alvo, Z.m, X))


def indices(P, Z, T, Td, U, V):
    r = {}
    perfil = mpcalc.parcel_profile(P, T[0], Td[0])
    r["SBCAPE"], r["SBCIN"] = (x.m for x in mpcalc.cape_cin(P, T, Td, perfil))
    r["MLCAPE"], r["MLCIN"] = (x.m for x in mpcalc.mixed_layer_cape_cin(P, T, Td, depth=100 * units.hPa))
    r["MUCAPE"], r["MUCIN"] = (x.m for x in mpcalc.most_unstable_cape_cin(P, T, Td))
    dc, _, _ = mpcalc.downdraft_cape(P, T, Td)
    r["DCAPE"] = dc.m
    lcl_p, _ = mpcalc.lcl(P[0], T[0], Td[0])
    r["LCL_m"] = float(np.interp(lcl_p.m, P.m[::-1], Z.m[::-1]))
    r["PW_mm"] = mpcalc.precipitable_water(P, Td).to("mm").m
    Tw = mpcalc.wet_bulb_temperature(P, T, Td)
    r["Z0C_m"] = float(np.interp(0, -T.m, Z.m))
    r["ZTw0_m"] = float(np.interp(0, -Tw.m, Z.m))
    t7, t5 = np.interp(700, P.m[::-1], T.m[::-1]), np.interp(500, P.m[::-1], T.m[::-1])
    z7, z5 = np.interp(700, P.m[::-1], Z.m[::-1]), np.interp(500, P.m[::-1], Z.m[::-1])
    r["LR75_Kkm"] = (t7 - t5) / ((z5 - z7) / 1000)
    te = mpcalc.equivalent_potential_temperature(P, T, Td).m
    meio = (P.m <= 700) & (P.m >= 400)
    r["dThetaE_K"] = te[0] - te[meio].min()
    for a, b in ((0, 1000), (0, 3000), (0, 6000)):
        du = interp_z(Z, U.m, b) - interp_z(Z, U.m, a)
        dv = interp_z(Z, V.m, b) - interp_z(Z, V.m, a)
        r[f"shear_{a // 1000}-{b // 1000}km"] = math.hypot(du, dv)
    zz = np.arange(3000, 6001, 250)
    um, vm = np.mean([interp_z(Z, U.m, x) for x in zz]), np.mean([interp_z(Z, V.m, x) for x in zz])
    r["vento_3-6km"] = math.hypot(um, vm)
    r["dir_3-6km"] = (math.degrees(math.atan2(-um, -vm))) % 360
    zz = np.arange(0, 6001, 100)
    vel = np.hypot([interp_z(Z, U.m, x) for x in zz], [interp_z(Z, V.m, x) for x in zz])
    r["vmax_0-6km"], r["z_vmax_m"] = float(vel.max()), float(zz[vel.argmax()])
    for n in (850, 700, 500):
        uu, vv = np.interp(n, P.m[::-1], U.m[::-1]), np.interp(n, P.m[::-1], V.m[::-1])
        r[f"V{n}"] = math.hypot(uu, vv)
        r[f"dir{n}"] = math.degrees(math.atan2(-uu, -vv)) % 360
    r["w_max_DCAPE"] = math.sqrt(2 * max(r["DCAPE"], 0))
    return r


def main():
    global SAIDA
    DADOS.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    SAIDA = open(FIG / "gfs_ambiente.txt", "w", encoding="utf-8")
    pr("# GFS 0,25°, rodada de 4/11/2026 12 UTC; ponto de grade mais próximo do aeroporto de Chapecó e vizinhos (±1°)")
    pr(f"# rajada observada {RAJADA:.0f} m/s; deslocamento da linha ~{DESLOC:.0f} m/s para leste (radar)")
    chaves = ["SBCAPE", "SBCIN", "MLCAPE", "MLCIN", "MUCAPE", "DCAPE", "w_max_DCAPE", "LCL_m", "PW_mm", "Z0C_m",
              "ZTw0_m", "LR75_Kkm", "dThetaE_K", "shear_0-1km", "shear_0-3km", "shear_0-6km", "vento_3-6km",
              "dir_3-6km", "vmax_0-6km", "z_vmax_m", "V850", "dir850", "V700", "dir700", "V500", "dir500"]
    for fh in (0, 1, 2):
        c, lat, lon = ler(baixar(fh), *AERO)
        j0, i0 = int(np.abs(lat - AERO[1]).argmin()), int(np.abs(lon - AERO[0]).argmin())
        pr(f"\n## {12 + fh:02d} UTC (f{fh:03d}); ponto de grade {lat[j0]:.2f}, {lon[i0]:.2f}; "
           f"rajada do modelo no ponto {c[('gust', 'surface', 0)][j0, i0]:.1f} m/s")
        P, Z, T, Td, U, V, zs = sondagem(c, j0, i0)
        r = indices(P, Z, T, Td, U, V)
        for k in chaves:
            pr(f"  {k:14s} {r[k]:8.1f}")
        if fh == 0:
            pr("  perfil: p_hPa  z_m(acima do solo)  T  Td  vento_m/s  dir")
            for k in range(len(P)):
                pr(f"  {P.m[k]:6.0f} {Z.m[k]:7.0f} {T.m[k]:6.1f} {Td.m[k]:6.1f} {math.hypot(U.m[k], V.m[k]):5.1f} "
                   f"{math.degrees(math.atan2(-U.m[k], -V.m[k])) % 360:5.0f}")
            fig = plt.figure(figsize=(8, 9))
            sk = SkewT(fig, rotation=45)
            sk.plot(P, T, "r", lw=2)
            sk.plot(P, Td, "g", lw=2)
            sk.plot(P, mpcalc.parcel_profile(P, T[0], Td[0]).to("degC"), "k--", lw=1)
            sk.plot_barbs(P, U.to("knots"), V.to("knots"))
            sk.ax.set_ylim(1000, 150)
            sk.ax.set_xlim(-30, 40)
            sk.ax.set_title(f"GFS 0,25° análise 04/11/2026 12 UTC, {lat[j0]:.2f}, {lon[i0]:.2f} (Chapecó)\n"
                            f"MLCAPE {r['MLCAPE']:.0f} J/kg, DCAPE {r['DCAPE']:.0f} J/kg, cis. 0–6 km {r['shear_0-6km']:.0f} m/s",
                            fontsize=11)
            fig.savefig(FIG / "gfs_sondagem_chapeco.png", dpi=130, bbox_inches="tight")
            plt.close(fig)
            # vizinhos: dispersão dos índices no quadrado de ±1°
            vals = {k: [] for k in ("MLCAPE", "DCAPE", "shear_0-6km", "vento_3-6km", "V700", "vmax_0-6km")}
            for j in range(len(lat)):
                for i in range(len(lon)):
                    try:
                        rr = indices(*sondagem(c, j, i)[:6])
                    except Exception:  # noqa: BLE001
                        continue
                    for k in vals:
                        vals[k].append(rr[k])
            pr(f"  vizinhos ±1° ({len(vals['DCAPE'])} pontos): p10 / mediana / p90")
            for k, v in vals.items():
                pr(f"    {k:14s} {np.percentile(v, 10):7.1f} {np.median(v):7.1f} {np.percentile(v, 90):7.1f}")
    for ciclo, fh in ((6, 0), (6, 6), (12, 0), (12, 2)):
        transecto(ciclo, fh)
    SAIDA.close()


if __name__ == "__main__":
    main()
