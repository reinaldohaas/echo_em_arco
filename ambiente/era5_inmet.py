# -*- coding: utf-8 -*-
r"""ERA5 horário e estações automáticas do INMET em 4/11/2026: ambiente em Chapecó e intensidade da piscina fria.

1. INMET: extrai o dia 4/11 das estações a até 260 km e mede, em cada uma, a passagem da linha (queda de T, salto de pressão, rajada).
2. ERA5 contra INMET às 12 e 13 UTC, com T corrigida para a altitude da estação (6,5 K/km; Td 2 K/km).
3. ERA5 no ponto de Foz contra a radiossonda das 12 UTC.
4. ERA5 em Chapecó: índices de hora em hora e, às 13 UTC, com a superfície corrigida (correção linear até zero a 1 km do solo).
Os valores do INMET são brutos e horários: a linha das 14 UTC resume 13:00 a 14:00. A pressão não tem a maré diurna retirada.
Velocidade teórica da piscina fria: C = raiz(2·Δp/ρ), com Δp hidrostático.
5. Origem do ar frio: θe na superfície depois da linha contra o θe dos perfis (Foz 12 UTC e ERA5 em Chapecó 13 UTC). Com mistura,
   parte do ar veio de mais alto que o nível indicado.
Uso: python ambiente\era5_inmet.py 2026.zip  (zip de portal.inmet.gov.br/dadoshistoricos)
Saída: ambiente/figuras/era5_inmet.txt e ambiente/figuras/inmet_20261104.csv
"""
import collections
import math
import pathlib
import sys
import zipfile

import eccodes
import metpy.calc as mpcalc
import numpy as np
from metpy.units import units

from gfs_ambiente import indices

AQUI = pathlib.Path(__file__).resolve().parent
AERO = (-27.134, -52.66, 654)
COL = dict(chuva=2, p=3, pmax=4, pmin=5, t=7, td=8, tmax=9, tmin=10, dir=16, raj=17, vel=18)
fh = open(AQUI / "figuras" / "era5_inmet.txt", "w", encoding="utf-8") if __name__ == "__main__" else sys.stdout


def pr(*a):
    for f in (sys.stdout, fh):
        print(*a, file=f, flush=True)


def km(la, lo):
    return math.hypot((la - AERO[0]) * 111.1, (lo - AERO[1]) * 99.1)


def num(s):
    return float(s.replace(",", ".")) if s.strip() else math.nan


def inmet(caminho):
    est = {}
    with zipfile.ZipFile(caminho) as z, open(AQUI / "figuras" / "inmet_20261104.csv", "w", encoding="utf-8", newline="\n") as csv:
        csv.write("estacao;nome;lat;lon;alt_m;hora_UTC;" + ";".join(COL) + "\n")
        for n in z.namelist():
            if not n.upper().endswith(".CSV") or "INMET_S_" not in n:
                continue
            ls = z.read(n).decode("latin1").splitlines()
            nome, cod, la, lo, alt = (ls[k].split(";")[1] for k in (2, 3, 4, 5, 6))
            la, lo, alt = num(la), num(lo), num(alt)
            if km(la, lo) > 260:
                continue
            d = {}
            for l in ls:
                if l.startswith("2026/11/04"):
                    v = l.split(";")
                    d[int(v[1][:2])] = {k: num(v[c]) for k, c in COL.items()}
                    csv.write(f"{cod};{nome};{la};{lo};{alt};{v[1][:2]};" + ";".join(v[c] for c in COL.values()) + "\n")
            est[cod] = (nome, la, lo, alt, d)
    return est


def era5():
    c = collections.defaultdict(dict)
    lat = lon = None
    for nome in ("era5_surface_20261104.grib", "era5_pressure_20261104.grib"):
        with open(AQUI / "wrf" / "era5" / nome, "rb") as f:
            while (g := eccodes.codes_grib_new_from_file(f)) is not None:
                h = eccodes.codes_get(g, "validityTime") // 100
                ni, nj = eccodes.codes_get(g, "Ni"), eccodes.codes_get(g, "Nj")
                niv = eccodes.codes_get(g, "level") if "pressure" in nome else 0
                c[h][(eccodes.codes_get(g, "shortName"), niv)] = eccodes.codes_get_values(g).reshape(nj, ni)
                if lat is None:
                    lat = eccodes.codes_get_array(g, "latitudes").reshape(nj, ni)[:, 0]
                    lon = eccodes.codes_get_array(g, "longitudes").reshape(nj, ni)[0]
                    lon = np.where(lon > 180, lon - 360, lon)
                eccodes.codes_release(g)
    return c, lat, lon


def perfil(c, j, i, dt=0.0, dtd=0.0):
    """Perfil do solo para cima; dt e dtd somam à superfície e caem a zero em 1 km."""
    ps = c[("sp", 0)][j, i] / 100
    niv = sorted((n for (s, n) in c if s == "t" and n and 100 <= n < ps - 3), reverse=True)
    todos = sorted((n for (s, n) in c if s == "z" and n), reverse=True)
    zs = float(np.interp(-math.log(ps), [-math.log(n) for n in todos], [c[("z", n)][j, i] / 9.80665 for n in todos]))
    g = lambda s: np.array([c[(s, n)][j, i] for n in niv])  # noqa: E731
    z = np.concatenate([[0], g("z") / 9.80665 - zs])
    t = np.concatenate([[c[("2t", 0)][j, i]], g("t")]) - 273.15
    td = np.concatenate([[c[("2d", 0)][j, i] - 273.15],
                         mpcalc.dewpoint_from_relative_humidity(g("t") * units.K, np.clip(g("r"), 1, 100) * units.percent).to("degC").m])
    peso = np.clip(1 - z / 1000, 0, 1)
    t, td = t + dt * peso, td + dtd * peso
    u, v = np.concatenate([[c[("10u", 0)][j, i]], g("u")]), np.concatenate([[c[("10v", 0)][j, i]], g("v")])
    return (np.concatenate([[ps], niv]) * units.hPa, z * units.m, t * units.degC, np.minimum(t, td) * units.degC,
            u * units("m/s"), v * units("m/s")), zs


def main():
    est = inmet(sys.argv[1])
    pr("# 1. INMET, hora da maior rajada entre 10 e 17 UTC, e a mudança em relação à hora anterior")
    pr("  est   nome                    km  lat     lon     hora  T_antes Td_antes Tmin   dT   p_antes pmax  dpico  dp_1h  rajada dir chuva")
    for cod, (nome, la, lo, alt, d) in sorted(est.items(), key=lambda e: e[1][2]):
        hs = [h for h in range(11, 18) if h in d and h - 1 in d and not math.isnan(d[h]["raj"])]
        if not hs:
            continue
        h = max(hs, key=lambda x: d[x]["raj"])
        a, b = d[h - 1], d[h]
        pr(f"  {cod} {nome[:22]:22s} {km(la, lo):4.0f} {la:7.2f} {lo:7.2f} {h - 1:02d}-{h:02d} {a['t']:6.1f} {a['td']:7.1f} {b['tmin']:6.1f} "
           f"{b['tmin'] - a['t']:6.1f} {a['p']:7.1f} {b['pmax']:6.1f} {b['pmax'] - a['p']:5.1f} {b['p'] - a['p']:6.1f} "
           f"{b['raj']:6.1f} {b['dir']:4.0f} {b['chuva']:5.1f}")
    pr("\n  C = raiz(2 dp / 1,08): " + "; ".join(f"{dp} hPa -> {math.sqrt(200 * dp / 1.08):.0f} m/s" for dp in (3, 4, 5, 6.5)))

    c, lat, lon = era5()
    ponto = lambda la, lo: (int(np.abs(lat - la).argmin()), int(np.abs(lon - lo).argmin()))  # noqa: E731
    pr("\n# 2. ERA5 menos INMET (T e Td levados à altitude da estação), estações a até 170 km")
    vies = {}
    for cod, (nome, la, lo, alt, d) in sorted(est.items(), key=lambda e: km(e[1][1], e[1][2])):
        if km(la, lo) > 170 or alt < 50:
            continue
        s = f"  {cod} {nome[:20]:20s} {km(la, lo):4.0f} km"
        for h in (9, 11, 12, 13):
            j, i = ponto(la, lo)
            (P, Z, T, Td, U, V), zs = perfil(c[h], j, i)
            o = d.get(h)
            if not o or math.isnan(o["t"]):
                s += f" | {h}: -"
                continue
            e = (T.m[0] + 0.0065 * (zs - alt) - o["t"], Td.m[0] + 0.002 * (zs - alt) - o["td"])
            vies[cod, h] = e
            s += f" | {h}: obs {o['t']:.1f}/{o['td']:.1f} dif {e[0]:+.1f}/{e[1]:+.1f}"
        pr(s)

    pr("\n# 3. ERA5 no ponto de Foz, 12 UTC, índices (comparar com sondagens.txt)")
    ch = ("SBCAPE", "SBCIN", "MLCAPE", "MLCIN", "MUCAPE", "DCAPE", "dThetaE_K", "PW_mm", "LCL_m", "ZTw0_m", "shear_0-1km", "shear_0-3km",
          "shear_0-6km", "vento_3-6km", "dir_3-6km", "vmax_0-6km", "z_vmax_m", "V850", "V700", "V500")
    mostra = lambda r: "; ".join(f"{k} {r[k]:.0f}" for k in ch)  # noqa: E731
    pf, zs = perfil(c[12], *ponto(-25.60, -54.49))
    pr("  " + mostra(indices(*pf)))
    pr("  z_km T Td vento dir | " + " | ".join(
        f"{z / 1000:.1f}: {np.interp(z, pf[1].m, pf[2].m):.1f} {np.interp(z, pf[1].m, pf[3].m):.1f} "
        f"{math.hypot(np.interp(z, pf[1].m, pf[4].m), np.interp(z, pf[1].m, pf[5].m)):.0f} "
        f"{math.degrees(math.atan2(-np.interp(z, pf[1].m, pf[4].m), -np.interp(z, pf[1].m, pf[5].m))) % 360:.0f}"
        for z in (0, 500, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 8000)))

    pr("\n# 4. ERA5 em Chapecó, hora a hora")
    j, i = ponto(*AERO[:2])
    for h in range(6, 17):
        pf, zs = perfil(c[h], j, i)
        pr(f"  {h:02d} UTC (solo {zs:.0f} m, {pf[2].m[0]:.1f}/{pf[3].m[0]:.1f} °C, {math.hypot(pf[4].m[0], pf[5].m[0]):.0f} m/s): " + mostra(indices(*pf)))
    pr("\n  às 13 UTC, com a superfície corrigida:")
    base, zs = perfil(c[13], j, i)
    for t, td in ((23, 20.5), (24, 21), (25, 21), (25, 22), (25, 24)):
        pf, _ = perfil(c[13], j, i, t - base[2].m[0], td - base[3].m[0])
        pr(f"  {t}/{td}: " + mostra(indices(*pf)))
    pr("\n  transecto oeste-leste na latitude do aeroporto, 13 UTC (lon: T/Td MLCAPE MUCAPE DCAPE V3-6km V700)")
    for lo in np.arange(-56, -49.9, 0.5):
        pf, _ = perfil(c[13], *ponto(AERO[0], lo))
        r = indices(*pf)
        pr(f"  {lo:6.1f}: {pf[2].m[0]:.1f}/{pf[3].m[0]:.1f} {r['MLCAPE']:5.0f} {r['MUCAPE']:5.0f} {r['DCAPE']:5.0f} {r['vento_3-6km']:4.0f} {r['V700']:4.0f}")

    pr("\n# 5. θe na superfície antes e depois da linha, e altura (km acima do solo) em que os perfis têm o θe de depois")
    te = lambda p, a, b: mpcalc.equivalent_potential_temperature(p * units.hPa, a * units.degC, b * units.degC).m  # noqa: E731
    perfis = {"ERA5 Foz 12": perfil(c[12], *ponto(-25.60, -54.49))[0], "ERA5 Chapecó 13": base}
    for n, pf in perfis.items():
        e = te(pf[0].m, pf[2].m, pf[3].m)
        pr(f"  {n}: θe por km: " + " ".join(f"{z / 1000:.1f}:{np.interp(z, pf[1].m, e):.0f}" for z in range(0, 8001, 500)))
    for cod, a, b in (("B846", 13, 14), ("A854", 12, 13), ("A876", 14, 15), ("A859", 15, 16)):
        x, y = est[cod][4][a], est[cod][4][b]
        e1, e2 = te(x["p"], x["t"], x["td"]), te(y["p"], y["t"], y["td"])
        s = []
        for n, pf in perfis.items():
            e = te(pf[0].m, pf[2].m, pf[3].m)
            k = np.nonzero(e <= e2)[0]
            s.append(f"{n}: {pf[1].m[k[0]] / 1000:.1f} km" if len(k) else f"{n}: nenhum nível")
        pr(f"  {cod} {est[cod][0]}: antes {e1:.0f} K, depois {e2:.0f} K, queda {e1 - e2:.0f} K; " + "; ".join(s))


if __name__ == "__main__":
    main()
