# -*- coding: utf-8 -*-
r"""ERA5 horário de 4/11/2026, 00 a 18 UTC, para a rodada do WRF do evento de Chapecó (d01: 67–39 °O, 37–17 °S).

Mesmas variáveis e níveis do baixar_era5_oeste.py do projeto Floripa, para o mesmo Vtable e o mesmo METGRID.TBL.
Uso: python ambiente\wrf\baixar_era5.py  (chave do CDS no ~/.cdsapirc)
Saída: ambiente/wrf/era5/
"""
import pathlib

import cdsapi

SAIDA = pathlib.Path(__file__).resolve().parent / "era5"
COMUM = {"product_type": "reanalysis", "year": "2026", "month": "11", "day": ["04"],
         "time": [f"{h:02d}:00" for h in range(19)], "area": [-17, -67, -37, -39], "data_format": "grib"}
NIVEIS = "1 2 3 5 7 10 20 30 50 70 100 125 150 175 200 225 250 300 350 400 450 500 550 600 650 700 750 775 800 825 850 875 900 925 950 975 1000".split()
SUPERFICIE = ["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_dewpoint_temperature", "2m_temperature",
              "sea_ice_cover", "land_sea_mask", "mean_sea_level_pressure", "snow_depth", "skin_temperature",
              "surface_pressure", "sea_surface_temperature"] + [f"soil_temperature_level_{i}" for i in range(1, 5)] \
    + [f"volumetric_soil_water_layer_{i}" for i in range(1, 5)]
PEDIDOS = {"era5_surface_20261104.grib": ("reanalysis-era5-single-levels", {"variable": SUPERFICIE}),
           "era5_pressure_20261104.grib": ("reanalysis-era5-pressure-levels", {
               "variable": ["geopotential", "temperature", "relative_humidity", "u_component_of_wind", "v_component_of_wind"],
               "pressure_level": NIVEIS})}

if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    c = cdsapi.Client()
    for nome, (base, extra) in PEDIDOS.items():
        alvo = SAIDA / nome
        if not alvo.exists():
            parcial = alvo.with_suffix(".parcial")
            c.retrieve(base, {**COMUM, **extra}, str(parcial))
            parcial.rename(alvo)
        print(alvo, alvo.stat().st_size // 2 ** 20, "MB", flush=True)
