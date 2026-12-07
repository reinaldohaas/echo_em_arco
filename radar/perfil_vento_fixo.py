# -*- coding: utf-8 -*-
r"""O vento atrás da linha às 13:30 UTC era mesmo mais forte embaixo? Teste com geometria fixa.

A caixa de teste_microexplosao_2.py acompanha o núcleo (~8 km para leste em 200 s, de 0,5° a 5,1°), e o azimute médio gira.
Um vento horizontal uniforme já produz, então, um perfil de velocidade radial que decresce com a altura.
 A. Caixa móvel: azimute médio, mediana observada e mediana que um vento uniforme daria (ajustado só a 0,5°).
 B. Caixas fixas no solo, atrás da linha em todas as varreduras: mediana da velocidade radial por elevação.
 C. Vento (u, v) ajustado por mínimos quadrados em cada elevação, com o resíduo.
 D. Vento (u, v) ajustado à velocidade BRUTA, com o resíduo dobrado no intervalo de Nyquist: não usa a correção de aliasing.
    Setor largo atrás da linha (azimutes de 200° a 300°, de 8 a 25 km, a oeste de x = -8 km). Mostra também o melhor ajuste
    com velocidade até 30 m/s, para ver se um vento fraco explicaria os dados.
Nas caixas fixas, as varreduras mais altas são até ~200 s mais tardias: altura e tempo continuam misturados. Por isso B é
repetido no volume seguinte (13:36), que mostra a variação da mesma caixa em 6 min.
Saída: figuras/perfil_vento_fixo.txt
"""
import pathlib
import sys
import warnings

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import analise_rotacao as ar  # noqa: E402
import analise_rotacao_checagens as ck  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
SAIDA = open(AQUI / "figuras" / "perfil_vento_fixo.txt", "w", encoding="utf-8")
CAIXAS = {"movel_0,5°": (-13, -7, -13.2, -5.2), "oeste": (-16, -10, -13, -7), "larga": (-20, -8, -18, -2), "az 225-235, 10-18 km": None}


def pr(*a):
    print(*a, sep="\t", flush=True)
    print(*a, sep="\t", file=SAIDA, flush=True)


def ajuste(az, v):
    A = np.c_[np.sin(az), np.cos(az)]
    (u, w), *_ = np.linalg.lstsq(A, v, rcond=None)
    return u, w, float(np.std(v - A @ [u, w])), float(np.linalg.cond(A))


def main():
    H = "133004"
    pr("# A. caixa móvel, 13:30: ele alt_km az_medio V_mediana | V de um vento uniforme ajustado a 0,5°")
    uv = None
    for idx in range(8):
        s, V, Vq, *_ = ar.v_qc(H, idx)
        x, y, r = ar.geom(s, V.shape[1])
        xc, yc, _ = ck.pos_nucleo(H, idx)
        m = (x - xc >= -8) & (x - xc <= -2) & (np.abs(y - yc) <= 4) & np.isfinite(Vq)
        az = np.arctan2(x, y)
        if uv is None:
            uv = ajuste(az[m], Vq[m])
            pr(f"ajuste a 0,5°: u {uv[0]:.1f} v {uv[1]:.1f} m/s, resíduo {uv[2]:.1f}")
        pr(s["ele_deg"], f"{ar.alt_radar(float(np.median(r[m])), s['ele_deg']):.2f}", f"{np.degrees(np.median(az[m])) % 360:.0f}", f"{np.median(Vq[m]):.1f}",
           f"{np.median(uv[0] * np.sin(az[m]) + uv[1] * np.cos(az[m])):.1f}", f"V a 240°/27,6: {np.median(27.6 * (np.sin(np.radians(60)) * np.sin(az[m]) + .5 * np.cos(az[m]))):.1f}")
    for h in (H, "133604"):
        for nome, c in CAIXAS.items():
            pr(f"# B. {h[:4]}, caixa fixa {nome} {c or ''}: ele seg alt_km n az | V_med p10 p90 | com_dobra | C. u v veloc dir resíduo cond")
            t0 = None
            for idx in range(10):
                s, V, Vq, *_ = ar.v_qc(h, idx)
                x, y, r = ar.geom(s, V.shape[1])
                az = np.arctan2(x, y)
                g = np.degrees(az) % 360
                cx = (g >= 225) & (g <= 235) & (r >= 10) & (r <= 18) if c is None else (x >= c[0]) & (x <= c[1]) & (y >= c[2]) & (y <= c[3])
                m = cx & np.isfinite(Vq)
                if m.sum() < 30:
                    continue
                hh, mm, ss = map(float, s["time"].split(":"))
                t = hh * 3600 + mm * 60 + ss
                t0 = t0 or t
                u, v, res, cond = ajuste(az[m], Vq[m])
                pr(s["ele_deg"], f"{t - t0:.0f}", f"{ar.alt_radar(float(np.median(r[m])), s['ele_deg']):.2f}", int(m.sum()), f"{np.median(g[m]):.0f}", f"{np.median(Vq[m]):.1f}",
                   f"{np.percentile(Vq[m], 10):.1f}", f"{np.percentile(Vq[m], 90):.1f}", f"{np.mean(np.abs(Vq[m] - V[m]) > 1):.2f}",
                   f"{u:.1f}", f"{v:.1f}", f"{np.hypot(u, v):.1f}", f"{np.degrees(np.arctan2(-u, -v)) % 360:.0f}", f"{res:.1f}", f"{cond:.1f}")
    U, W = np.meshgrid(np.arange(-70, 70.5, 1.0), np.arange(-70, 70.5, 1.0))
    for h in (H, "133604", "134204"):
        pr(f"# D. {h[:4]}, ajuste à velocidade bruta: ele seg alt_km n Vn | veloc dir resíduo_mediano | melhor com até 30 m/s: veloc dir resíduo_mediano")
        t0 = None
        for idx in range(11):
            s, V, Vq, vn, *_ = ar.v_qc(h, idx)
            x, y, r = ar.geom(s, V.shape[1])
            az = np.arctan2(x, y)
            g = np.degrees(az) % 360
            m = (g >= 200) & (g <= 300) & (r >= 8) & (r <= 25) & (x < -8) & np.isfinite(V)
            hh, mm, ss = map(float, s["time"].split(":"))
            t0 = t0 or hh * 3600 + mm * 60 + ss
            if m.sum() < 200:
                continue
            k = np.random.default_rng(0).choice(int(m.sum()), min(1500, int(m.sum())), replace=False)
            a, v = az[m][k], V[m][k]
            ce = np.cos(np.radians(s["ele_deg"]))
            J = np.empty(U.shape)
            for i in range(U.shape[0]):
                d = v[:, None] - ce * (np.sin(a)[:, None] * U[i] + np.cos(a)[:, None] * W[i])
                J[i] = np.median(np.abs((d + vn) % (2 * vn) - vn), axis=0)
            sp = np.hypot(U, W)
            out = []
            for lim in (60, 30):
                i = np.unravel_index(np.argmin(np.where(sp <= lim, J, 99)), J.shape)
                out += [f"{sp[i]:.0f}", f"{np.degrees(np.arctan2(-U[i], -W[i])) % 360:.0f}", f"{J[i]:.1f}", "|"]
            pr(s["ele_deg"], f"{hh * 3600 + mm * 60 + ss - t0:.0f}", f"{ar.alt_radar(float(np.median(r[m])), s['ele_deg']):.2f}", int(m.sum()), f"{vn:.1f}", "|", *out)


if __name__ == "__main__":
    main()
