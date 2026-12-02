# -*- coding: utf-8 -*-
r"""Gera a animação dedicada ao Overshooting Top (topo penetrante) no GOES-19 sobre Chapecó (04/11/2026).

Integra três visões sincronizadas quadro a quadro (12:00 a 14:50 UTC / 09:00 a 11:50 BRT):
  1. GOES-19 Canal 13 (Infravermelho 10,3 µm, 2 km, paralaxe corrigida para 14 km):
     - Temperatura de brilho do topo de nuvem (Tb, °C), contorno de -80 °C e candidatos objetivos a
       Overshooting Top (Bedka et al., 2010: mínimo local Tb <= -58 °C e contraste >= 6,5 K abaixo da bigorna),
       além do ponto de maior contraste/menor Tb em até 40 km do Aeroporto de Chapecó.
  2. GOES-19 Canal 2 (Visível 0,64 µm, 0,5 km, paralaxe corrigida para 14 km):
     - Textura borbulhante de alta resolução dos topos penetrantes (overshooting tops) e sombras na bigorna,
       com contorno dos aglomerados de alta rugosidade (desvio-padrão da refletância filtrada) e posição
       do núcleo do radar de Chapecó (40,4 m/s).
  3. Série Temporal Sincronizada (09:00–11:50 BRT):
     - Evolução de Tb mínima em até 40 km de Chapecó (mostrando o resfriamento de -78,9 °C às 10:00 BRT até
       -85,0 °C às 10:20 BRT durante o pulso da corrente ascendente, seguido de aquecimento no colapso às 10:30 BRT)
       e série do contraste térmico (Delta Tb em K) frente ao limiar de 6,5 K.

Saídas:
  - satelite/figuras/overshoot_animacao.mp4
  - satelite/figuras/overshoot_animacao.gif
  - assets/radar_v2/overshoot_animacao.mp4 (para exibição direta em index.html)
  - assets/radar_v2/overshoot_painel_1320_1330.png (quadro-destaque de 10:20 e 10:30 BRT)
"""
import csv
import datetime as dt
import math
import pathlib
import re
import shutil
import subprocess
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import netCDF4
import numpy as np
from scipy.ndimage import convolve, label, minimum_filter, uniform_filter

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import plotar_goes19 as g  # noqa: E402
from teste_overshoot import DT, H_TOPO, KM_LAT, anel, paralaxe  # noqa: E402

CURL = r"C:\Windows\System32\curl.exe"
FFMPEG = r"C:\Users\haas\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe"
if not pathlib.Path(FFMPEG).exists():
    FFMPEG = "ffmpeg"

B = "https://noaa-goes19.s3.amazonaws.com"
DEST_VIS = AQUI / "dados_goes19_vis"
FIG = AQUI / "figuras"
QUADROS_DIR = FIG / "overshoot_quadros"
ASSETS_V2 = RAIZ / "assets" / "radar_v2"

RAIO_VIS = 0.75
RADAR = (-52.60374, -27.04879)
COS = math.cos(math.radians(RADAR[1]))
# Cinemática do núcleo medida pelo radar às 13:30:06 UTC (40,4 m/s para leste)
UX, UY, X0, Y0 = 0.0404 * 0.9987, -0.0404 * 0.05, -4.9, -9.2
LAG_S = 360  # Em -27° de latitude, a varredura do disco completo passa ~6 min após o início do arquivo


def pos_nucleo_radar(hhmm: str):
    """Retorna (lon, lat) da trilha linear do núcleo do radar no instante em que o GOES-19 varre Chapecó."""
    seg = (int(hhmm[:2]) * 3600 + int(hhmm[2:]) * 60 + LAG_S) - (13 * 3600 + 30 * 60 + 6)
    # Extrapola apenas na janela próxima à passagem (12:50 a 14:00 UTC)
    if abs(seg) > 4200:
        return None
    x, y = X0 + UX * seg, Y0 + UY * seg
    return RADAR[0] + x / (111.32 * COS), RADAR[1] + y / 111.132


def garantir_recortes_visiveis(horarios_hhmm):
    """Garante que os recortes do Canal 2 (0,5 km) existam em satelite/dados_goes19_vis/."""
    DEST_VIS.mkdir(exist_ok=True)
    faltantes = [h for h in horarios_hhmm if not (DEST_VIS / f"recorte_{h}.npz").exists()]
    if not faltantes:
        return
    print(f"[GOES-19 Visível] Baixando {len(faltantes)} recortes via byte-range: {faltantes}", flush=True)
    chaves = []
    for hh in sorted(set(h[:2] for h in faltantes)):
        r = subprocess.run(
            [CURL, "-sS", "-f", "-m", "60", f"{B}/?list-type=2&prefix=ABI-L2-CMIPF/2026/308/{hh}/OR_ABI-L2-CMIPF-M6C02"],
            capture_output=True, text=True, check=True,
        )
        chaves.extend(re.findall(r"<Key>([^<]+)</Key>", r.stdout))

    lons = np.linspace(g.AERO[0] - RAIO_VIS * 1.2, g.AERO[0] + RAIO_VIS * 1.2, 800)
    lats = np.linspace(g.AERO[1] - RAIO_VIS, g.AERO[1] + RAIO_VIS, 600)
    mlon, mlat = np.meshgrid(lons, lats)

    for alvo in faltantes:
        arq = DEST_VIS / f"recorte_{alvo}.npz"
        if arq.exists():
            continue
        k = next((k for k in chaves if f"_s2026308{alvo}" in k), None)
        if not k:
            continue
        t0 = time.time()
        with netCDF4.Dataset(f"{B}/{k}#mode=bytes") as ds:
            p0 = ds["goes_imager_projection"]
            p = {
                "rq": float(p0.semi_major_axis),
                "rp": float(p0.semi_minor_axis),
                "h": float(p0.perspective_point_height) + float(p0.semi_major_axis),
                "lon0": math.radians(float(p0.longitude_of_projection_origin)),
            }
            fx, fy = g.latlon_para_fixa(mlon, mlat, p)
            x, y = ds["x"], ds["y"]
            x0, dx = float(x[0]), float(x[1] - x[0])
            y0, dy = float(y[0]), float(y[1] - y[0])
            ix, iy = np.rint((fx - x0) / dx).astype(int), np.rint((fy - y0) / dy).astype(int)
            i0, i1, j0, j1 = iy.min(), iy.max() + 1, ix.min(), ix.max() + 1
            d = np.ma.filled(ds["CMI"][i0:i1, j0:j1].astype("f8"), np.nan)
            v = d[iy - i0, ix - j0]
        np.savez_compressed(arq, lons=lons, lats=lats, v=v)
        print(f"   recorte_{alvo}.npz salvo em {time.time() - t0:.1f}s", flush=True)


def calcular_textura_visivel(lons, lats, v):
    """Calcula o desvio-padrão local (janela 5 km) após filtro passa-alta (15 km) para destacar topos borbulhantes."""
    v_clean = np.nan_to_num(v, nan=float(np.nanmedian(v)))
    dx = (lons[1] - lons[0]) * 111.2 * COS
    dy = (lats[1] - lats[0]) * 111.2
    hp = v_clean - uniform_filter(v_clean, size=(max(1, int(15 / dy)), max(1, int(15 / dx))))
    n = (max(1, int(5 / dy)), max(1, int(5 / dx)))
    tex = np.sqrt(np.maximum(uniform_filter(hp ** 2, size=n) - uniform_filter(hp, size=n) ** 2, 0))
    return tex


def processar_dados_ir(arqs_ir, dlon, dlat):
    """Lê todos os arquivos do Canal 13 (10,3 µm) e calcula os candidatos a Overshooting Top e estatísticas."""
    dados_ir = []
    for arq in arqs_ir:
        lons, lats, tc = g.ler(arq)
        t = g.horario(arq.name)
        hhmm = t.strftime("%H%M")
        dx = (lons[1] - lons[0]) * KM_LAT * math.cos(math.radians(27))
        dy = (lats[1] - lats[0]) * KM_LAT
        A = anel(dx, dy)
        bigorna = (tc <= -48).astype("f4")
        soma = convolve(np.where(tc <= -48, tc, 0).astype("f4"), A, mode="constant")
        n = convolve(bigorna, A, mode="constant")
        media = np.where(n >= 0.67 * A.sum(), soma / np.maximum(n, 1), np.nan)
        contraste = media - tc
        minimos = tc == minimum_filter(tc, size=int(8 / dx) | 1)
        ot = minimos & (tc <= -58) & (contraste >= DT)

        ml, mla = np.meshgrid(lons + dlon, lats + dlat)
        dist = np.hypot((ml - g.AERO[0]) * KM_LAT * math.cos(math.radians(27)), (mla - g.AERO[1]) * KM_LAT)
        perto40 = dist <= 40

        # Mínimo térmico absoluto em até 40 km de Chapecó
        tc_perto = np.where(perto40, tc, np.nan)
        idx_min = np.unravel_index(np.nanargmin(tc_perto), tc.shape)
        tmin_40 = float(tc[idx_min])
        lon_tmin, lat_tmin = float(ml[idx_min]), float(mla[idx_min])

        # Maior contraste térmico (anomalia de overshoot) em até 40 km de Chapecó
        cand = np.where(minimos & perto40 & np.isfinite(contraste), contraste, np.nan)
        idx_c = np.unravel_index(np.nanargmax(cand), cand.shape)
        dt_max_40 = float(cand[idx_c])
        tb_dt_max = float(tc[idx_c])
        lon_dt, lat_dt = float(ml[idx_c]), float(mla[idx_c])

        dados_ir.append({
            "t_utc": t,
            "t_brt": t - dt.timedelta(hours=3),
            "hhmm": hhmm,
            "lons_corr": lons + dlon,
            "lats_corr": lats + dlat,
            "tc": tc,
            "contraste": contraste,
            "ot_mask": ot,
            "ot_lons": ml[ot],
            "ot_lats": mla[ot],
            "tmin_40": tmin_40,
            "lon_tmin": lon_tmin,
            "lat_tmin": lat_tmin,
            "dt_max_40": dt_max_40,
            "tb_dt_max": tb_dt_max,
            "lon_dt": lon_dt,
            "lat_dt": lat_dt,
            "n_ot_40": int((ot & perto40).sum()),
            "n_ot_total": int(ot.sum()),
        })
    return dados_ir


def renderizar_quadros(dados_ir, dlon, dlat):
    QUADROS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_V2.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "figure.facecolor": "#070b14",
        "axes.facecolor": "#0f172a",
        "text.color": "#f8fafc",
        "axes.labelcolor": "#e2e8f0",
        "xtick.color": "#cbd5e1",
        "ytick.color": "#cbd5e1",
        "axes.edgecolor": "#334155",
        "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    })

    # Eixo temporal para o gráfico inferior (em horas BRT decimais)
    tempos_brt = [d["t_brt"].hour + (d["t_brt"].minute + 6) / 60.0 for d in dados_ir]
    labels_brt = [f"{(d['t_brt'] + dt.timedelta(minutes=6)):%H:%M}" for d in dados_ir]
    serie_tmin = [d["tmin_40"] for d in dados_ir]
    serie_dt = [d["dt_max_40"] for d in dados_ir]

    quadros_salvos = []

    for idx, d in enumerate(dados_ir):
        hhmm = d["hhmm"]
        if not (DEST_VIS / f"recorte_{hhmm}.npz").exists():
            continue
        t_var_utc = d["t_utc"] + dt.timedelta(minutes=6)
        t_var_brt = d["t_brt"] + dt.timedelta(minutes=6)

        fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
        gs = GridSpec(
            2, 2, figure=fig,
            width_ratios=[1.08, 1.0],
            height_ratios=[1.35, 0.85],
            left=0.045, right=0.965, bottom=0.065, top=0.865,
            wspace=0.15, hspace=0.25,
        )

        # Cabeçalho Principal
        fig.text(
            0.045, 0.952,
            f"GOES-19 · EVOLUÇÃO DE OVERSHOOTING TOPS SOBRE CHAPECÓ (04/11/2026)",
            fontsize=17.5, fontweight="bold", color="#f8fafc",
        )
        fig.text(
            0.045, 0.916,
            f"Início do disco: {d['t_utc']:%H:%M} UTC  |  Passagem da varredura em Chapecó (-27,1°): ~{t_var_utc:%H:%M} UTC ({t_var_brt:%H:%M} BRT)  |  Paralaxe corrigida (topo 14 km)",
            fontsize=12, color="#38bdf8", fontweight="bold",
        )

        # Destaque de status no topo direito
        if hhmm == "1320":
            badge_txt = "10:20–10:26 BRT · PICO DA CORRENTE ASCENDENTE (Tb mín = -84,7 °C)"
            badge_col = "#22d3ee"
        elif hhmm == "1330":
            badge_txt = "10:30–10:36 BRT · PASSAGEM NO AEROPORTO (Overshoot ΔTb = 6,6 K | 212 km²)"
            badge_col = "#f43f5e"
        elif hhmm in ("1300", "1310"):
            badge_txt = "INTENSIFICAÇÃO E RESFRIAMENTO RÁPIDO DO TOPO (-79 → -85 °C)"
            badge_col = "#fbbf24"
        elif hhmm in ("1340", "1350"):
            badge_txt = "AQUECIMENTO DO TOPO APÓS O COLAPSO DESCENDENTE EM CHAPECÓ"
            badge_col = "#34d399"
        else:
            badge_txt = f"MONITORAMENTO DE MESOESCALA · {d['n_ot_total']} OTs NA REGIÃO"
            badge_col = "#94a3b8"

        fig.text(
            0.965, 0.952, badge_txt,
            fontsize=11.5, fontweight="bold", color="#070b14", ha="right", va="center",
            bbox=dict(boxstyle="round,pad=0.42", fc=badge_col, ec="none"),
        )

        # =========================================================================
        # 1. PAINEL SUPERIOR ESQUERDO: Canal 13 (IR 10,3 µm) + Detecção Bedka et al.
        # =========================================================================
        ax_ir = fig.add_subplot(gs[0, 0])
        lons_c, lats_c, tc = d["lons_corr"], d["lats_corr"], d["tc"]
        im_ir = ax_ir.imshow(
            tc,
            extent=(lons_c[0], lons_c[-1], lats_c[0], lats_c[-1]),
            origin="lower", cmap=g.ESCALA, vmin=-90, vmax=-30, interpolation="nearest", zorder=1,
        )
        # Contorno de -80 °C (núcleo estratosférico muito frio)
        try:
            ax_ir.contour(lons_c, lats_c, tc, levels=[-80], colors="#22d3ee", linewidths=1.5, zorder=3)
        except Exception:
            pass
        g.contornos(ax_ir)

        # Círculo tracejado de 40 km ao redor do Aeroporto de Chapecó
        th = np.linspace(0, 2 * np.pi, 181)
        ax_ir.plot(
            g.AERO[0] + (40 / (111.2 * COS)) * np.cos(th),
            g.AERO[1] + (40 / 111.2) * np.sin(th),
            ls="--", lw=1.1, color="#f8fafc", alpha=0.7, zorder=4, label="Raio de 40 km (Chapecó)",
        )

        # Candidatos a Overshooting Top (Bedka et al. 2010: dT >= 6,5 K)
        if len(d["ot_lons"]) > 0:
            ax_ir.plot(
                d["ot_lons"], d["ot_lats"], "o",
                mfc="none", mec="#000000", ms=14, mew=2.8, zorder=6,
            )
            ax_ir.plot(
                d["ot_lons"], d["ot_lats"], "o",
                mfc="none", mec="#fde047", ms=14, mew=1.6, zorder=7,
                label="Overshooting Top (ΔTb ≥ 6,5 K)",
            )

        # Ponto de maior contraste térmico em até 40 km de Chapecó
        ax_ir.plot(
            d["lon_dt"], d["lat_dt"], "s",
            mfc="none", mec="#22d3ee", ms=13, mew=2.0, zorder=8,
            label=f"Maior contraste <40 km: ΔTb = {d['dt_max_40']:.1f} K ({d['tb_dt_max']:.1f} °C)",
        )

        # Posição do núcleo do radar se na janela
        p_nuc = pos_nucleo_radar(hhmm)
        if p_nuc:
            ax_ir.plot(p_nuc[0], p_nuc[1], "D", color="#38bdf8", mec="black", ms=8, zorder=8, label="Núcleo do radar (trilha)")

        # Aeroporto de Chapecó
        ax_ir.plot(*g.AERO, "^", color="#f43f5e", mec="white", ms=11, mew=1.2, zorder=9, label="Aeroporto de Chapecó")
        ax_ir.annotate(
            "Chapecó", g.AERO, xytext=(7, 5), textcoords="offset points",
            fontsize=10, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.2", fc="#be123c", ec="none", alpha=0.9), zorder=10,
        )

        ax_ir.set_xlim(g.AERO[0] - 1.45, g.AERO[0] + 1.45)
        ax_ir.set_ylim(g.AERO[1] - 1.05, g.AERO[1] + 1.05)
        ax_ir.set_aspect(1 / COS)
        ax_ir.set_title(
            f"A) GOES-19 Canal 13 (IR 10,3 µm) · Tb mín (<40 km) = {d['tmin_40']:.1f} °C",
            fontsize=13, fontweight="bold", color="#f8fafc", pad=8,
        )
        ax_ir.set_xlabel("Longitude (°O)", fontsize=10)
        ax_ir.set_ylabel("Latitude (°S)", fontsize=10)
        ax_ir.legend(loc="lower left", fontsize=8.8, framealpha=0.85, facecolor="#090d16", edgecolor="#334155")
        cb_ir = fig.colorbar(im_ir, ax=ax_ir, shrink=0.92, pad=0.015)
        cb_ir.set_label("Temperatura de brilho Tb (°C)", fontsize=10)

        # =========================================================================
        # 2. PAINEL SUPERIOR DIREITO: Canal 2 (Visível 0,64 µm, 0,5 km) + Textura
        # =========================================================================
        ax_vis = fig.add_subplot(gs[0, 1])
        arq_vis = DEST_VIS / f"recorte_{hhmm}.npz"
        if arq_vis.exists():
            qv = np.load(arq_vis)
            v_lons, v_lats, v_ref = qv["lons"] + dlon, qv["lats"] + dlat, qv["v"]
            vmin_vis = float(np.nanpercentile(v_ref, 2))
            vmax_vis = float(np.nanpercentile(v_ref, 99.8))
            im_vis = ax_vis.imshow(
                v_ref,
                extent=(v_lons[0], v_lons[-1], v_lats[0], v_lats[-1]),
                origin="lower", cmap="gray", vmin=vmin_vis, vmax=vmax_vis,
                interpolation="bilinear", zorder=1,
            )
            # Calcula textura de alta frequência para contornar os topos borbulhantes (overshooting tops)
            tex = calcular_textura_visivel(v_lons, v_lats, v_ref)
            lim_tex = np.percentile(tex, 96.5)
            try:
                ax_vis.contour(
                    v_lons, v_lats, uniform_filter(tex, size=5),
                    levels=[lim_tex], colors="#f59e0b", linewidths=1.35, alpha=0.9, zorder=4,
                )
            except Exception:
                pass
            ax_vis.plot([], [], color="#f59e0b", lw=1.6, label="Textura borbulhante de Overshoot (p96,5)")
        else:
            # Fallback caso algum horário extremo não tenha recorte visível
            im_vis = ax_vis.imshow(
                tc,
                extent=(lons_c[0], lons_c[-1], lats_c[0], lats_c[-1]),
                origin="lower", cmap="Greys_r", vmin=-90, vmax=-45, interpolation="bilinear", zorder=1,
            )

        g.contornos(ax_vis)

        # Sobrepõe candidatos do Canal 13 no Visível
        if len(d["ot_lons"]) > 0:
            ax_vis.plot(
                d["ot_lons"], d["ot_lats"], "o",
                mfc="none", mec="#fde047", ms=15, mew=2.0, zorder=6,
            )
            ax_vis.plot([], [], "o", mfc="none", mec="#fde047", ms=9, mew=1.8, label="Candidato OT Canal 13 (ΔTb ≥ 6,5 K)")

        if p_nuc:
            ax_vis.plot(
                p_nuc[0], p_nuc[1], "o",
                mfc="none", mec="#22d3ee", ms=22, mew=2.5, zorder=8,
            )
            ax_vis.plot([], [], "o", mfc="none", mec="#22d3ee", ms=9, mew=2.0, label="Posição do núcleo do radar (40,4 m/s)")

        ax_vis.plot(*g.AERO, "^", color="#f43f5e", mec="white", ms=12, mew=1.2, zorder=9, label="Aeroporto de Chapecó")
        ax_vis.annotate(
            "Aeroporto", g.AERO, xytext=(-10, -22), textcoords="offset points",
            ha="right", fontsize=10.5, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.2", fc="#be123c", ec="none", alpha=0.9), zorder=10,
        )

        ax_vis.set_xlim(g.AERO[0] - 0.65, g.AERO[0] + 0.75)
        ax_vis.set_ylim(g.AERO[1] - 0.48, g.AERO[1] + 0.48)
        ax_vis.set_aspect(1 / COS)
        ax_vis.set_title(
            f"B) GOES-19 Canal 2 (Visível 0,64 µm · 0,5 km) · Topos Borbulhantes e Sombras",
            fontsize=13, fontweight="bold", color="#f8fafc", pad=8,
        )
        ax_vis.set_xlabel("Longitude (°O)", fontsize=10)
        ax_vis.set_ylabel("Latitude (°S)", fontsize=10)
        ax_vis.legend(loc="lower left", fontsize=8.8, framealpha=0.85, facecolor="#090d16", edgecolor="#334155")
        cb_vis = fig.colorbar(im_vis, ax=ax_vis, shrink=0.92, pad=0.015)
        cb_vis.set_label("Refletância (0,64 µm)", fontsize=10)

        # =========================================================================
        # 3. PAINEL INFERIOR (LARGURA TOTAL): Série Temporal do Ciclo do Overshoot
        # =========================================================================
        ax_ts = fig.add_subplot(gs[1, :])
        ax_ts2 = ax_ts.twinx()

        # Faixa de impacto no aeroporto (10:28 a 10:34 BRT)
        ax_ts.axvspan(10 + 24 / 60.0, 10 + 36 / 60.0, color="#f43f5e", alpha=0.18, zorder=1)
        ax_ts.axvline(10.5, color="#f43f5e", ls="--", lw=1.8, zorder=2)
        ax_ts.text(
            10.37, -73.0, "Impacto no Aeroporto (10:30 BRT)\nColapso descendente / rajada 126 km/h",
            color="#fda4af", fontsize=9.5, fontweight="bold", va="top", ha="right",
            bbox=dict(boxstyle="round,pad=0.22", fc="#090d16", ec="#f43f5e", alpha=0.88), zorder=7,
        )

        # Curva 1: Temperatura mínima do topo em até 40 km de Chapecó (eixo Y invertido: mais frio para cima!)
        ax_ts.plot(
            tempos_brt, serie_tmin, "o-",
            color="#22d3ee", lw=2.8, ms=7, zorder=5,
            label="Tb mínima em até 40 km de Chapecó (°C — eixo invertido: mais frio = topo mais alto)",
        )
        ax_ts.plot(tempos_brt[idx], serie_tmin[idx], "o", color="#ffffff", mec="#22d3ee", ms=13, mew=3, zorder=8)

        # Anotação no pico de resfriamento (13:20 UTC / 10:26 BRT varredura)
        idx_pico = int(np.argmin(serie_tmin))
        ax_ts.annotate(
            f"Pico do Updraft: {serie_tmin[idx_pico]:.1f} °C\n(disco 10:20 BRT / varredura ~10:26)",
            (tempos_brt[idx_pico], serie_tmin[idx_pico]),
            xytext=(-135, -28), textcoords="offset points",
            fontsize=9.5, fontweight="bold", color="#22d3ee",
            arrowprops=dict(arrowstyle="->", color="#22d3ee", lw=1.4),
            bbox=dict(boxstyle="round,pad=0.25", fc="#090d16", ec="#22d3ee", alpha=0.92),
            zorder=9,
        )

        # Curva 2: Maior contraste térmico do Overshoot (Delta Tb em K)
        ax_ts2.plot(
            tempos_brt, serie_dt, "s--",
            color="#fbbf24", lw=2.2, ms=6.5, alpha=0.9, zorder=4,
            label="Contraste térmico máx. do Overshoot ΔTb (K, <40 km)",
        )
        ax_ts2.axhline(DT, color="#fbbf24", ls=":", lw=1.3, alpha=0.75)
        ax_ts2.text(
            tempos_brt[0] + 0.03, DT + 0.18, "Limiar objetivo de Bedka et al. (2010): ΔTb = 6,5 K",
            color="#fbbf24", fontsize=9, fontweight="bold",
        )
        ax_ts2.plot(tempos_brt[idx], serie_dt[idx], "s", color="#ffffff", mec="#fbbf24", ms=12, mew=2.8, zorder=8)

        # Cursor vertical do quadro atual
        ax_ts.axvline(tempos_brt[idx], color="#ffffff", lw=2.2, alpha=0.85, zorder=6)

        ax_ts.set_ylim(-71.5, -87.0)  # Invertido: -87 °C no topo!
        ax_ts2.set_ylim(2.5, 9.5)
        ax_ts.set_xlim(tempos_brt[0] - 0.08, tempos_brt[-1] + 0.08)
        ax_ts.set_xticks(tempos_brt)
        ax_ts.set_xticklabels(labels_brt, fontsize=9.5)
        ax_ts.set_xlabel("Horário local aproximado da varredura sobre Chapecó (BRT = UTC−3)", fontsize=10.5, fontweight="bold")
        ax_ts.set_ylabel("Tb mínima < 40 km (°C, mais frio no alto)", fontsize=10.5, color="#22d3ee", fontweight="bold")
        ax_ts2.set_ylabel("Contraste do Overshoot ΔTb (K)", fontsize=10.5, color="#fbbf24", fontweight="bold")
        ax_ts.grid(alpha=0.22, color="#64748b")
        ax_ts.set_title(
            "C) Ciclo Termodinâmico do Topo Penetrante (Overshooting Top): Resfriamento até 10:20 BRT (−85,0 °C) Seguido de Colapso e Aquecimento às 10:30 BRT",
            fontsize=12.5, fontweight="bold", color="#f8fafc", pad=8,
        )

        # Legenda unificada
        h1, l1 = ax_ts.get_legend_handles_labels()
        h2, l2 = ax_ts2.get_legend_handles_labels()
        ax_ts.legend(h1 + h2, l1 + l2, loc="lower right", fontsize=9, framealpha=0.9, facecolor="#090d16", edgecolor="#334155")

        out_frame = QUADROS_DIR / f"ot_{len(quadros_salvos):02d}.png"
        fig.savefig(out_frame, dpi=100, facecolor=fig.get_facecolor())
        plt.close(fig)
        quadros_salvos.append(out_frame)
        print(f"   Quadro {len(quadros_salvos)} renderizado: {hhmm} UTC ({out_frame.name})", flush=True)

        # Salvar também o quadro de 13:30 UTC como imagem estática de referência
        if hhmm == "1330":
            shutil.copyfile(out_frame, FIG / "overshoot_painel_completo_1330.png")
            shutil.copyfile(out_frame, ASSETS_V2 / "overshoot_painel_completo_1330.png")

    return quadros_salvos


def codificar_video_e_gif(quadros):
    mp4_out = FIG / "overshoot_animacao.mp4"
    gif_out = FIG / "overshoot_animacao.gif"
    assets_mp4 = ASSETS_V2 / "overshoot_animacao.mp4"

    # Vídeo MP4 suave (1,25 fps -> ~14,4 segundos para os 18 quadros, segurando bem a leitura)
    subprocess.run(
        [
            FFMPEG, "-y", "-loglevel", "error",
            "-framerate", "1.25",
            "-i", str(QUADROS_DIR / "ot_%02d.png"),
            "-vf", "fps=24,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-movflags", "+faststart",
            str(mp4_out),
        ],
        check=True,
    )
    shutil.copyfile(mp4_out, assets_mp4)

    # GIF animado otimizado com paleta
    subprocess.run(
        [
            FFMPEG, "-y", "-loglevel", "error",
            "-framerate", "1.25",
            "-i", str(QUADROS_DIR / "ot_%02d.png"),
            "-vf", "scale=1280:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=192[p];[s1][p]paletteuse=dither=bayer",
            str(gif_out),
        ],
        check=True,
    )
    print(f"[OK] Vídeo salvo em: {mp4_out} e {assets_mp4}")
    print(f"[OK] GIF salvo em:   {gif_out}")


def main():
    arqs_ir = sorted(g.DADOS.glob("OR_ABI-L2-CMIPF-M6C13_*.nc"))
    if not arqs_ir:
        raise SystemExit(f"Nenhum arquivo GOES-19 C13 encontrado em {g.DADOS}")

    dlon, dlat = paralaxe(*g.AERO, h=H_TOPO)
    print(f"Paralaxe calculada para {H_TOPO:.0f} km em Chapecó: dlon={dlon:+.4f}°, dlat={dlat:+.4f}°", flush=True)

    dados_ir = processar_dados_ir(arqs_ir, dlon, dlat)
    quadros = renderizar_quadros(dados_ir, dlon, dlat)
    codificar_video_e_gif(quadros)


if __name__ == "__main__":
    main()
