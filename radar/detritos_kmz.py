# -*- coding: utf-8 -*-
r"""KMZ dos gates com CC baixo (CC < 0,85 e Z >= 35 dBZ) para conferir no Google Earth, sem recorte em torno da trilha.

Volumes de 13:18 a 13:48 UTC, elevações de 0,5°, 0,9° e 1,3°, até 30 km do aeroporto. Cada gate cai numa de três pastas:
  candidatos      CC baixo que não é eco fixo nem contaminação perto do radar (cor pela hora);
  perto do radar  a menos de 9 km do radar num volume com chuva forte sobre ele (mais de 300 gates Z >= 45 de 3 a 9 km):
                  radome molhado e campo próximo, não detritos (cinza);
  eco fixo        o mesmo azimute (±1°) e alcance (±1 gate) já tinha CC < 0,85 às 13:12, antes de a linha chegar (preto).
O nome traz elevação, altura do feixe (radar a 822 m), CC e ZDR. Pontos à altitude do feixe, ligados ao solo.
O radar mostra onde havia fragmentos no ar, não onde caíram.
Saída: figuras/detritos_radar.kmz
"""
import math
import pathlib
import sys
import warnings
import zipfile
from xml.sax.saxutils import escape

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
RAD = (-52.60374, -27.04879, 822.0)
KX, KY = 111.32 * math.cos(math.radians(RAD[1])), 111.132
REF = "131205"   # antes de a linha chegar: define o eco fixo
HORAS = {"131804": "ff00ffff", "132404": "ff00aaff", "133004": "ff0000ff", "133604": "ffff00ff",
         "134204": "ffff8800", "134804": "ff00ff00"}  # aabbggrr: amarelo, laranja, vermelho, magenta, azul, verde
NOMES_COR = "amarelo 13:18, laranja 13:24, vermelho 13:30, magenta 13:36, azul 13:42, verde 13:48 UTC"


def campos(h, idx):
    sz, sc, sd = (ar.volume(h, v)[idx] for v in ("dBZ", "RhoHV", "ZDR"))
    az = np.asarray(sz["azimuths"], "f8")
    nb = min(sz["data"].shape[1], sc["data"].shape[1], sd["data"].shape[1])
    ia = lambda s: np.array([int(np.abs(((np.asarray(s["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in az])  # noqa: E731
    return sz, az, nb, sz["data"][:, :nb].astype("f8"), sc["data"][ia(sc), :nb].astype("f8"), sd["data"][ia(sd), :nb].astype("f8")


def fixo(idx):
    """Conjunto (azimute inteiro, gate) com CC < 0,85 e Z >= 20 no volume de referência, com vizinhos."""
    _, az, nb, Z, C, _ = campos(REF, idx)
    s = set()
    for i, j in zip(*np.nonzero((C < .85) & (Z >= 20))):
        a = int(round(az[i])) % 360
        for da in (-1, 0, 1):
            for dj in (-1, 0, 1):
                s.add(((a + da) % 360, j + dj))
    return s


def ponto(lon, lat, alt, nome, estilo):
    return (f"<Placemark><name>{escape(nome)}</name><styleUrl>#{estilo}</styleUrl><Point><altitudeMode>absolute</altitudeMode>"
            f"<extrude>1</extrude><coordinates>{lon:.6f},{lat:.6f},{alt:.0f}</coordinates></Point></Placemark>")


def main():
    grupos = {"cand": [], "radar": [], "fixo": []}
    totais = {"cand": 0, "radar": 0, "fixo": 0}
    for idx in range(3):
        ref = fixo(idx)
        for h in HORAS:
            sz, az, nb, Z, C, D = campos(h, idx)
            el = sz["ele_deg"]
            rs = (np.arange(nb) + .5) * sz["rstep_km"]
            r = rs * math.cos(math.radians(el))
            alt = rs * math.sin(math.radians(el)) + rs ** 2 / (2 * 4 / 3 * 6371) + RAD[2] / 1000
            X = np.sin(np.radians(az))[:, None] * r[None, :]
            Y = np.cos(np.radians(az))[:, None] * r[None, :]
            R = np.broadcast_to(r[None, :], Z.shape)
            sobre_radar = int(((Z >= 45) & (R > 3) & (R < 9)).sum()) > 300
            sel = (C < .85) & (Z >= 35) & (R > 3) & (np.hypot(X - ar.AX, Y - ar.AY) <= 30)
            marcas = {"cand": [], "radar": [], "fixo": []}
            for i, j in zip(*np.nonzero(sel)):
                if (int(round(az[i])) % 360, j) in ref:
                    g, est = "fixo", "fixo"
                elif sobre_radar and R[i, j] < 9:
                    g, est = "radar", "radar"
                else:
                    g, est = "cand", f"h{h}"
                nome = f"{h[:2]}:{h[2:4]} {el:.1f}° {1000 * alt[j]:.0f} m CC {C[i, j]:.2f} ZDR {D[i, j]:.1f}"
                marcas[g].append(ponto(RAD[0] + X[i, j] / KX, RAD[1] + Y[i, j] / KY, 1000 * alt[j], nome, est))
            for g, m in marcas.items():
                totais[g] += len(m)
                if m:
                    grupos[g].append(f"<Folder><name>{escape(f'{h[:2]}:{h[2:4]} UTC, {el:.1f}° ({len(m)} gates)')}</name>"
                                     f"<visibility>{1 if g == 'cand' else 0}</visibility>{''.join(m)}</Folder>")
            print(f"{h[:2]}:{h[2:4]} {el:.1f}°: candidatos {len(marcas['cand'])}, perto do radar {len(marcas['radar'])}, "
                  f"eco fixo {len(marcas['fixo'])}", flush=True)
    estilo = lambda nome, cor, esc: (f'<Style id="{nome}"><IconStyle><color>{cor}</color><scale>{esc}</scale><Icon><href>'  # noqa: E731
                                     "http://maps.google.com/mapfiles/kml/shapes/shaded_dot.png</href></Icon></IconStyle>"
                                     f"<LabelStyle><scale>0</scale></LabelStyle><LineStyle><color>{cor}</color></LineStyle></Style>")
    estilos = "".join(estilo(f"h{h}", c, 0.5) for h, c in HORAS.items()) + estilo("radar", "ff999999", 0.35) + estilo("fixo", "ff202020", 0.35)
    pastas = (f"<Folder><name>Candidatos a detritos ({totais['cand']} gates)</name><open>1</open>{''.join(grupos['cand'])}</Folder>"
              f"<Folder><name>Perto do radar com chuva forte sobre ele: contaminação ({totais['radar']} gates)</name>"
              f"<visibility>0</visibility>{''.join(grupos['radar'])}</Folder>"
              f"<Folder><name>Eco fixo, já presente às 13:12 ({totais['fixo']} gates)</name>"
              f"<visibility>0</visibility>{''.join(grupos['fixo'])}</Folder>")
    radar = (f"<Placemark><name>Radar</name><Point><coordinates>{RAD[0]},{RAD[1]},0</coordinates></Point></Placemark>")
    kml = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           f"<name>{escape(f'Chapecó 04/11/2026: gates com CC < 0,85 e Z ≥ 35 dBZ ({NOMES_COR})')}</name>"
           + estilos + radar + pastas + "</Document></kml>")
    destino = AQUI / "figuras" / "detritos_radar.kmz"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("doc.kml", kml)
    print(totais, "em", destino)


if __name__ == "__main__":
    main()
