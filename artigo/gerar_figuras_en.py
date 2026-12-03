# -*- coding: utf-8 -*-
r"""Figuras do artigo com textos em inglês, para a versão em inglês (RBMet).

Roda os scripts originais sem alterá-los: intercepta Figure.savefig, traduz os textos da figura,
salva só as figuras do artigo em artigo/figuras_en/ a 300 dpi e ignora as demais.
No fim, junta os painéis Z e CC (Figura 2) num único arquivo, como a revista pede.

Uso (a partir da raiz do repositório):  python artigo/gerar_figuras_en.py [nome ...]
nomes: echotop, campos, gancho, granizo, mapa (padrão: todos).
Os scripts originais também regravam seus CSV e TXT em radar/figuras e satelite/figuras, com o mesmo conteúdo.
"""
import pathlib
import runpy
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.figure
import matplotlib.pyplot as plt
import matplotlib.text
import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "artigo" / "figuras_en"
DPI = 300

# arquivo original -> (número da figura no artigo, nome de saída)
ALVOS = {
    "echotop_painel.png": "fig1_echotop_goes19.png",
    "campo_Z.png": "fig2a_reflectivity.png",
    "campo_CC.png": "fig2b_copolar_correlation.png",
    "campo_V.png": "fig3_radial_velocity.png",
    "gancho_baixos_niveis.png": "fig4_low_level_reflectivity.png",
    "granizo_fusao.png": "fig5_hydrometeor_classes.png",
    "corte_aeroporto_fusao_detritos.png": "fig6_airport_cross_section.png",
    "mapa_danos_trilha.png": "fig7_track_damage_map.png",
}

SCRIPTS = {
    "echotop": RAIZ / "satelite" / "compor_echotop_satelite.py",
    "campos": RAIZ / "radar" / "figuras_video.py",
    "gancho": RAIZ / "radar" / "analise_bwer_gancho_granizo.py",
    "granizo": RAIZ / "radar" / "analise_granizo_fusao.py",
    "mapa": RAIZ / "radar" / "mapa_danos_trilha.py",
    "corte": RAIZ / "radar" / "corte_aeroporto_fusao_detritos.py",
}

# substituições aplicadas em ordem (frases longas antes das curtas)
TRADUCOES = [
    # Figura 1
    ("Altitude do topo de 40 dBZ (km)", "40 dBZ echo-top altitude (km)"),
    ("Altitude do topo (km)", "Echo-top altitude (km)"),
    ("Topo de 40 dBZ: radar ", "Radar "),  # o título em inglês mais longo invadia o painel vizinho
    # Figuras 2 e 3
    ("km a leste do radar", "km east of the radar"),
    ("km ao norte do radar", "km north of the radar"),
    ("Velocidade radial corrigida (m/s)", "Unfolded radial velocity (m s$^{-1}$)"),
    ("Refletividade diferencial (dB)", "Differential reflectivity (dB)"),
    ("Refletividade (dBZ)", "Reflectivity (dBZ)"),
    ("Correlação copolar", "Copolar correlation"),
    # Figura 4
    ("Z em baixos níveis seguindo o núcleo (+), para exame de eco em gancho. ★ aeroporto",
     "Low-level Z following the core (+), to look for a hook echo. ★ airport"),
    # Figura 5
    ("Granizo seco ou graupel denso (acima da fusão)", "Dry hail or dense graupel (above melting level)"),
    ("Granizo em fusão ou chuva com granizo", "Melting hail or rain with hail"),
    ("Chuva intensa de gotas grandes", "Heavy rain of large drops"),
    ("Hora local (núcleo extrapolado fora de 10:30–10:36)", "Local time (core extrapolated outside 10:30–10:36)"),
    ("Altura acima do radar (km)", "Height above the radar (km)"),
    ("% dos gates com Z ≥ 50 dBZ, em 6 km da trilha", "% of gates with Z ≥ 50 dBZ within 6 km of the track"),
    ("Faixa ciano: nível de fusão estimado pela banda brilhante (3,0–4,1 km acima do radar). Linha pontilhada: passagem no aeroporto. Classes por limiares simples.",
     "Cyan band: melting level from the bright band (3.0–4.1 km above radar). Dotted line: airport passage. Simple-threshold classes."),
    # Figura 6
    ("Reta ajustada à trilha do radar (rumo ", "Line fitted to the radar track (heading "),
    ("núcleo de CC baixo", "low-CC core"),
    ("cisalhamento", "shear"),
    ("Pista do aeroporto", "Airport runway"),
    ("Zoom: área dos danos relatados", "Zoom: area of reported damage"),
    ("Rio Uruguai", "Uruguay River"),
    ("Rios, córregos e lajeados", "Rivers and streams"),
    ("Limites de bairros com danos mais severos (Defesa Civil)", "Neighbourhoods with the most severe damage (Civil Defense)"),
    ("Esplanada: antenas derrubadas (fonte não atribuída)", "Esplanada: antennas toppled (unattributed source)"),
    ("Região: trilha medida pelo radar", "Region: track measured by the radar"),
    ("Chapecó, 04/11/2026: bairros indicam área aproximada, não a faixa real de destruição. Geometria © OpenStreetMap",
     "Chapecó, 4 Nov 2026: neighbourhoods indicate an approximate area, not the actual damage swath. Geometry © OpenStreetMap contributors"),
    # Figura 6 (corte vertical sobre o aeroporto)
    ("Corte vertical sobre o aeroporto. Faixa ciano: fusão (3,0–4,1 km). Pontos brancos: Z ≥ 45 dBZ e CC < 0,85. Cinza: acima do feixe mais alto.",
     "Vertical cross-section over the airport. Cyan band: melting layer (3.0–4.1 km). White dots: Z ≥ 45 dBZ and CC < 0.85. Grey: above the highest beam."),
    ("ZDR corrigido (dB)", "Corrected ZDR (dB)"),
    ("Distância do radar no azimute ", "Range from the radar along azimuth "),
    ("aeroporto", "airport"),
]
# nomes próprios que podem ficar em português
NOMES = ("Chapecó", "Esplanada", "Palmital", "Seminário", "Universitário", "Lajeado Ferreira")
MARCAS = ("ã", "ç", "õ", "ê", "é", "á", "í", "ó", "ú", " do ", " da ", " de ", " em ", " sobre ")

_savefig = matplotlib.figure.Figure.savefig
gerados = []


def traduzir(s):
    for pt, en in TRADUCOES:
        s = s.replace(pt, en)
    return s


def savefig_en(self, fname, *a, **k):
    nome = pathlib.Path(str(fname)).name
    if nome not in ALVOS:
        return None
    textos = []
    for t in self.findobj(matplotlib.text.Text):
        s = t.get_text()
        if s:
            novo = traduzir(s)
            if novo != s:
                t.set_text(novo)
            textos.append(novo)
    k["dpi"] = DPI
    destino = SAIDA / ALVOS[nome]
    _savefig(self, destino, *a, **k)
    resto = sorted({s for s in textos if any(m in _sem_nomes(s) for m in MARCAS)})
    gerados.append(destino.name)
    print(f"[ok] {destino.name}  ({self.get_figwidth() * DPI:.0f} x {self.get_figheight() * DPI:.0f} px)", flush=True)
    for s in resto:
        print(f"     ainda em português? {s!r}", flush=True)
    return None


def _sem_nomes(s):
    for n in NOMES:
        s = s.replace(n, "")
    return s


def juntar_figura2():
    a, b = SAIDA / ALVOS["campo_Z.png"], SAIDA / ALVOS["campo_CC.png"]
    if not (a.exists() and b.exists()):
        return
    A, B = plt.imread(a), plt.imread(b)
    w = max(A.shape[1], B.shape[1])
    pad = lambda m: np.pad(m, ((0, 0), (0, w - m.shape[1]), (0, 0)), constant_values=1)
    M = np.vstack([pad(A), pad(B)])
    fig = plt.figure(figsize=(w / DPI, M.shape[0] / DPI), dpi=DPI)
    fig.figimage(M, 0, 0)
    for y, rot in ((0.985, "(a)"), (0.985 - A.shape[0] / M.shape[0], "(b)")):
        fig.text(0.006, y, rot, color="white", fontsize=14, fontweight="bold", va="top")
    destino = SAIDA / "fig2_reflectivity_copolar_correlation.png"
    _savefig(fig, destino, dpi=DPI)
    plt.close(fig)
    print(f"[ok] {destino.name}  ({w} x {M.shape[0]} px), painéis (a) Z e (b) CC", flush=True)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    matplotlib.figure.Figure.savefig = savefig_en
    escolha = sys.argv[1:] or list(SCRIPTS)
    for nome in escolha:
        script = SCRIPTS[nome]
        print(f"== {nome}: {script.relative_to(RAIZ)}", flush=True)
        sys.path.insert(0, str(script.parent))
        matplotlib.rcdefaults()  # um script (figuras_video) muda as cores do texto para fundo escuro
        runpy.run_path(str(script), run_name="__main__")
        plt.close("all")
    matplotlib.figure.Figure.savefig = _savefig
    juntar_figura2()


if __name__ == "__main__":
    main()
