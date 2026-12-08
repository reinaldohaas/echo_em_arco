# -*- coding: utf-8 -*-
r"""Recorta do arquivo público da NOAA os campos do GOES-19 usados nos perfis T-re (satelite/perfil_tre.py).

04/11/2026, 09:30–14:00 UTC, a cada 10 min: radiância do canal 7 (3,9 µm), temperatura de brilho do canal 13 (10,3 µm) e
os produtos da NOAA de fase (ACTP), espessura óptica (COD) e raio efetivo (CPS), todos na grade fixa de 2 km. Baixa cada
disco completo numa pasta temporária, recorta a janela e apaga. Grava satelite/dados_goes19_tre/HHMM.npz.
"""
import math
import pathlib
import re
import subprocess
import sys
import tempfile
import time

import netCDF4
import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import plotar_goes19 as g  # noqa: E402

CURL = r"C:\Windows\System32\curl.exe"
B = "https://noaa-goes19.s3.amazonaws.com"
DEST = AQUI / "dados_goes19_tre"
JAN = (-58.5, -48.5, -31.0, -24.0)
PROD = {"L7": ("ABI-L1b-RadF", "ABI-L1b-RadF-M6C07", "Rad"), "T13": ("ABI-L2-CMIPF", "ABI-L2-CMIPF-M6C13", "CMI"),
        "fase": ("ABI-L2-ACTPF", "ABI-L2-ACTPF-M6", "Phase"), "cod": ("ABI-L2-CODF", "ABI-L2-CODF-M6", "COD"),
        "cps": ("ABI-L2-CPSF", "ABI-L2-CPSF-M6", "PSD")}
HORAS = ["0930", "0940", "0950"] + [f"{h:02d}{m:02d}" for h in (10, 11, 12, 13) for m in range(0, 60, 10)] + ["1400"]
if len(sys.argv) > 1:  # permite dividir o download em processos
    HORAS = [h for h in HORAS if h[:3] in sys.argv[1:]]


def listar(pasta, pref, hh):
    r = subprocess.run([CURL, "-sS", "-f", "-m", "60", f"{B}/?list-type=2&prefix={pasta}/2026/308/{hh}/OR_{pref}"],
                       capture_output=True, text=True, check=True)
    return re.findall(r"<Key>([^<]+)</Key>", r.stdout)


def main():
    DEST.mkdir(exist_ok=True)
    cache = {}
    for hm in HORAS:
        arq = DEST / f"{hm}.npz"
        if arq.exists():
            continue
        out = {}
        for nome, (pasta, pref, var) in PROD.items():
            k = (nome, hm[:2])
            if k not in cache:
                cache[k] = listar(pasta, pref, hm[:2])
            chave = [c for c in cache[k] if re.search(rf"_s2026308{hm}", c)]
            if not chave:
                print(hm, nome, "ausente", flush=True)
                continue
            for tent in range(4):
                try:
                    tmp = pathlib.Path(tempfile.gettempdir()) / f"tre_{hm}_{nome}.nc"
                    subprocess.run([CURL, "-sS", "-f", "-m", "300", "--retry", "3", "-o", str(tmp), f"{B}/{chave[0]}"], check=True)
                    with netCDF4.Dataset(tmp) as ds:
                        x, y = ds["x"], ds["y"]
                        x0, dx, y0, dy = float(x[0]), float(x[1] - x[0]), float(y[0]), float(y[1] - y[0])
                        p0 = ds["goes_imager_projection"]
                        p = {"rq": float(p0.semi_major_axis), "rp": float(p0.semi_minor_axis), "lon0": math.radians(float(p0.longitude_of_projection_origin)),
                             "h": float(p0.perspective_point_height) + float(p0.semi_major_axis)}
                        lo, la = np.meshgrid(np.linspace(JAN[0], JAN[1], 60), np.linspace(JAN[2], JAN[3], 60))
                        fx, fy = g.latlon_para_fixa(lo, la, p)
                        j, i = (fx - x0) / dx, (fy - y0) / dy
                        i0, i1, j0, j1 = int(i.min()), int(i.max()) + 2, int(j.min()), int(j.max()) + 2
                        v = [w for w in (var, "CPS", "PSD", "COD", "Phase") if w in ds.variables][0]
                        out[nome] = np.ma.filled(ds[v][i0:i1, j0:j1].astype("f4"), np.nan)
                        if nome == "L7":
                            for c in ("planck_fk1", "planck_fk2", "planck_bc1", "planck_bc2", "esun", "earth_sun_distance_anomaly_in_AU"):
                                out[c] = float(ds[c][...])
                            out["x"], out["y"] = np.array(x[j0:j1], "f8"), np.array(y[i0:i1], "f8")
                    tmp.unlink()
                    break
                except (OSError, subprocess.CalledProcessError) as e:
                    print(hm, nome, "tentativa", tent + 1, e, flush=True)
                    time.sleep(3)
        print(hm, {k: getattr(v, "shape", None) for k, v in out.items() if hasattr(v, "shape")}, flush=True)
        if set(PROD) <= set(out):
            np.savez_compressed(arq, **out)


if __name__ == "__main__":
    main()
