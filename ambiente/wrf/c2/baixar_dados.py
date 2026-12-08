# -*- coding: utf-8 -*-
r"""Dados das rodadas C1 e C2 do WRF: ERA5 de 04/11/2026 numa área maior e raios do GLM (GOES-19), 02:30 a 13:00 UTC.

Uso: python ambiente\wrf\c2\baixar_dados.py era5 | glm
Saída: ambiente/wrf/c2/dados/ (fora do Git)
"""
import concurrent.futures as cf
import pathlib
import re
import subprocess
import sys
import tempfile
import threading

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
DADOS = AQUI / "dados"
CURL, B = r"C:\Windows\System32\curl.exe", "https://noaa-goes19.s3.amazonaws.com"
TRAVA = threading.Lock()
AREA = [-15, -74, -40, -38]


def era5():
    import cdsapi
    import baixar_era5 as b
    c = cdsapi.Client()
    for nome, (base, extra) in b.PEDIDOS.items():
        alvo = DADOS / nome
        if not alvo.exists():
            p = alvo.with_suffix(".parcial")
            c.retrieve(base, {**b.COMUM, "area": AREA, **extra}, str(p))
            p.rename(alvo)
        print(alvo, alvo.stat().st_size // 2 ** 20, "MB", flush=True)


def um(chave):
    import netCDF4
    with tempfile.TemporaryDirectory() as d:
        t = pathlib.Path(d) / "g.nc"
        subprocess.run([CURL, "-sS", "-f", "-m", "120", "--retry", "5", "-o", str(t), f"{B}/{chave}"], check=True)
        with TRAVA, netCDF4.Dataset(t) as ds:  # a biblioteca não aceita leituras simultâneas
            lo, la = ds["flash_lon"][:].filled(np.nan), ds["flash_lat"][:].filled(np.nan)
            ok = (ds["flash_quality_flag"][:] == 0) & (lo > -70) & (lo < -46) & (la > -36) & (la < -20)
    h = re.search(r"_s2026308(\d\d)(\d\d)(\d\d)", chave)
    m = int(h[1]) * 60 + int(h[2]) + int(h[3]) / 60
    return np.column_stack([np.full(ok.sum(), m), lo[ok], la[ok]])


def glm():
    ks = []
    for h in range(2, 13):
        r = subprocess.run([CURL, "-sS", "-f", "-m", "60", f"{B}/?list-type=2&prefix=GLM-L2-LCFA/2026/308/{h:02d}/"], capture_output=True, text=True, check=True).stdout
        ks += re.findall(r"<Key>([^<]+)</Key>", r)
    print(len(ks), "arquivos", flush=True)
    with cf.ThreadPoolExecutor(12) as ex:
        A = np.vstack(list(ex.map(um, ks)))
    A = A[np.argsort(A[:, 0])]
    np.savez_compressed(DADOS / "glm.npz", flashes=A.astype("f4"))
    print("raios por hora:", np.histogram(A[:, 0], np.arange(120, 781, 60))[0], flush=True)


if __name__ == "__main__":
    DADOS.mkdir(exist_ok=True)
    globals()[sys.argv[1]]()
