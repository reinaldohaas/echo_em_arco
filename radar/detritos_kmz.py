# -*- coding: utf-8 -*-
r"""KMZ dos gates com assinatura de detritos (Z >= 45 dBZ e CC < 0,85) para conferir no Google Earth.

Um ponto por gate, de 13:24 a 13:42 UTC, nas elevações de 0,5°, 0,9° e 1,3°, até 15 km da trilha.
Cor pela hora; o nome traz elevação, altura do feixe acima do solo (radar a 822 m, aeroporto a ~650 m) e CC.
Mostra onde o radar viu fragmentos no ar, não onde caíram: a 40 m/s, o núcleo anda 2,4 km por minuto.
Saída: figuras/detritos_radar.kmz
"""
import math
import pathlib
import sys
import warnings
import zipfile

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
RAD = (-52.60374, -27.04879, 822.0)
KX, KY = 111.32 * math.cos(math.radians(RAD[1])), 111.132
HORAS = {"132404": "ff00ffff", "133004": "ff0000ff", "133604": "ffff00ff", "134204": "ffff8800"}  # aabbggrr
TRILHA = [(-15.5, -10.1), (-4.51, -9.55), (8.7, -10.2)]
B = np.polyfit([p[0] for p in TRILHA], [p[1] for p in TRILHA], 1)


def main():
    pastas, n = [], 0
    for h, cor in HORAS.items():
        z, cc = ar.volume(h, "dBZ"), ar.volume(h, "RhoHV")
        for idx in range(min(3, len(z), len(cc))):
            sz, sc = z[idx], cc[idx]
            el = sz["ele_deg"]
            az = np.asarray(sz["azimuths"], "f8")
            nb = min(sz["data"].shape[1], sc["data"].shape[1])
            rs = (np.arange(nb) + .5) * sz["rstep_km"]                      # distância oblíqua, km
            r = rs * math.cos(math.radians(el))
            alt = rs * math.sin(math.radians(el)) + rs ** 2 / (2 * 4 / 3 * 6371) + RAD[2] / 1000  # km acima do mar
            X = np.sin(np.radians(az))[:, None] * r[None, :]
            Y = np.cos(np.radians(az))[:, None] * r[None, :]
            ia = np.array([int(np.abs(((np.asarray(sc["azimuths"]) - a + 180) % 360) - 180).argmin()) for a in az])
            Z = sz["data"][:, :nb].astype("f8")
            C = sc["data"][ia, :nb].astype("f8")
            dist = (Y - np.polyval(B, X)) / math.hypot(1, B[0])
            sel = (Z >= 45) & (C < .85) & (np.abs(dist) <= 4) & (X > -20) & (X < 15)
            marcas = []
            for i, j in zip(*np.nonzero(sel)):
                lon, lat = RAD[0] + X[i, j] / KX, RAD[1] + Y[i, j] / KY
                marcas.append(f"<Placemark><name>{h[:2]}:{h[2:4]} {el:.1f}° {1000 * alt[j]:.0f} m CC {C[i, j]:.2f}</name>"
                              f"<styleUrl>#h{h}</styleUrl><Point><altitudeMode>absolute</altitudeMode><extrude>1</extrude>"
                              f"<coordinates>{lon:.6f},{lat:.6f},{1000 * alt[j]:.0f}</coordinates></Point></Placemark>")
            n += len(marcas)
            pastas.append(f"<Folder><name>{h[:2]}:{h[2:4]} UTC, {el:.1f}° ({len(marcas)} gates)</name>{''.join(marcas)}</Folder>")
            print(f"{h[:2]}:{h[2:4]} {el:.1f}°: {len(marcas)} gates", flush=True)
    estilos = "".join(f'<Style id="h{h}"><IconStyle><color>{c}</color><scale>0.5</scale><Icon><href>'
                      "http://maps.google.com/mapfiles/kml/shapes/shaded_dot.png</href></Icon></IconStyle>"
                      f"<LabelStyle><scale>0</scale></LabelStyle><LineStyle><color>{c}</color></LineStyle></Style>"
                      for h, c in HORAS.items())
    kml = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
           "<name>Chapecó 04/11/2026: gates com Z ≥ 45 dBZ e CC &lt; 0,85 (amarelo 13:24, vermelho 13:30, "
           "magenta 13:36, azul 13:42 UTC)</name>" + estilos + "".join(pastas) + "</Document></kml>")
    destino = AQUI / "figuras" / "detritos_radar.kmz"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("doc.kml", kml)
    print(n, "gates em", destino)


if __name__ == "__main__":
    main()
