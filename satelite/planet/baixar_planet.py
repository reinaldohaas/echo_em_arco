# -*- coding: utf-8 -*-
r"""Busca e baixa cenas Planet (PlanetScope) sobre a faixa de dano de 04/11/2026 em Chapecó.

A chave fica só na variável de ambiente PL_API_KEY; nada é gravado em disco.
Uso (PowerShell, na raiz do repositório):
    $env:PL_API_KEY = Read-Host -AsSecureString "Chave Planet" | ForEach-Object { [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($_)) }
    python satelite\planet\baixar_planet.py listar      # só lista as cenas candidatas (não gasta cota)
    python satelite\planet\baixar_planet.py baixar      # pede e baixa a melhor de antes e as duas melhores de depois
    python satelite\planet\baixar_planet.py baixar ID1 ID2 ...   # pede e baixa as cenas indicadas
    python satelite\planet\baixar_planet.py oeste       # pede a cena de antes que mais cobre o trecho oeste da faixa
Saídas em satelite/planet/ (GeoTIFF recortados pela área; o .gitignore mantém as imagens fora do Git):
    candidatos.txt  lista das cenas PlanetScope e SkySat encontradas
    <data>_<id>/    arquivos de cada pedido
O pedido usa o pacote analytic_sr_udm2 (reflectância de superfície + máscara UDM2), recortado pela área; só cenas com acesso na conta são escolhidas.
"""
import json
import os
import pathlib
import sys
import time

import requests

AQUI = pathlib.Path(__file__).resolve().parent
AOI = json.loads((AQUI / "aoi_faixa_sentinel2.geojson").read_text(encoding="utf-8"))
GEOM = next(f["geometry"] for f in AOI["features"] if f["properties"]["nome"] == "trilha_completa")
PERIODOS = {"antes": ("2026-10-25T00:00:00Z", "2026-11-04T12:00:00Z"),   # o evento foi às 13:30 UTC de 04/11
            "depois": ("2026-11-04T14:00:00Z", "2026-11-20T00:00:00Z")}  # antes do vendaval de 20/11
DATA_API = "https://api.planet.com/data/v1/quick-search"
ORDERS = "https://api.planet.com/compute/ops/orders/v2"


def sessao():
    chave = os.environ.get("PL_API_KEY", "").strip()
    if not chave:
        sys.exit("Defina a variável de ambiente PL_API_KEY antes de rodar (veja o cabeçalho do script).")
    s = requests.Session()
    s.auth = (chave, "")
    return s


def buscar(s, tipo, ini, fim, nuvem=0.2):
    filtro = {"type": "AndFilter", "config": [
        {"type": "GeometryFilter", "field_name": "geometry", "config": GEOM},
        {"type": "DateRangeFilter", "field_name": "acquired", "config": {"gte": ini, "lte": fim}},
        {"type": "RangeFilter", "field_name": "cloud_cover", "config": {"lte": nuvem}},
    ]}
    r = s.post(DATA_API, json={"item_types": [tipo], "filter": filtro})
    r.raise_for_status()
    itens, pagina = [], r.json()
    while True:
        itens += pagina["features"]
        prox = pagina["_links"].get("_next")
        if not prox:
            break
        pagina = s.get(prox).json()
    return itens


OESTE = next(f["geometry"] for f in AOI["features"] if f["properties"]["nome"] == "faixa_oeste_aeroporto")


def cobertura_oeste(f):
    """Fração do trecho oeste (mata derrubada) coberta pela cena."""
    from shapely.geometry import shape
    a = shape(OESTE)
    return shape(f["geometry"]).intersection(a).area / a.area


def oeste(s):
    """Pede a cena de antes, com acesso, que mais cobre o trecho oeste da faixa."""
    ini, fim = PERIODOS["antes"]
    itens = [f for f in buscar(s, "PSScene", ini, fim) if acesso(f)]
    itens.sort(key=lambda f: (round(cobertura_oeste(f), 2), nota(f)), reverse=True)
    for f in itens:
        print(f"{f['id']}\tcobre {100 * cobertura_oeste(f):.0f}% do trecho oeste\tclaro {f['properties'].get('clear_percent')}%")
    ja = {p.name.split("_3B_")[0] for p in AQUI.glob("*/PSScene/*_AnalyticMS_SR_clip.tif")}
    novos = [f for f in itens if f["id"] not in ja and cobertura_oeste(f) > 0.5]
    if not novos:
        sys.exit("Nenhuma cena nova com acesso cobre mais da metade do trecho oeste.")
    print("pedindo", novos[0]["id"], flush=True)
    pedir_e_baixar(s, [novos[0]["id"]])


ASSETS = ("ortho_analytic_4b_sr", "ortho_udm2")


def acesso(f):
    """True se a conta pode baixar os assets do pedido (campo _permissions da busca)."""
    perm = f.get("_permissions", [])
    return all(any(p.startswith(f"assets.{a}:download") for p in perm) for a in ASSETS)


def nota(f):
    p = f["properties"]
    return (p.get("clear_percent", 100 * (1 - p.get("cloud_cover", 1))), -abs(p.get("view_angle", 0)))


def listar(s):
    linhas, escolha = [], {}
    for per, (ini, fim) in PERIODOS.items():
        for tipo in ("PSScene", "SkySatCollect"):
            itens = sorted(buscar(s, tipo, ini, fim), key=nota, reverse=True)
            linhas.append(f"== {per} {tipo}: {len(itens)} cenas")
            for f in itens:
                p = f["properties"]
                linhas.append(f"{f['id']}\t{p['acquired'][:16]}\tnuvem {p.get('cloud_cover')}\tclaro {p.get('clear_percent')}%\t"
                              f"gsd {p.get('gsd')}\tângulo {p.get('view_angle')}\t{p.get('instrument', '')}\t"
                              f"{'ACESSO' if acesso(f) else 'sem acesso'}")
            if tipo == "PSScene":
                escolha[per] = [f["id"] for f in itens if acesso(f)]
                linhas.append(f"   com acesso: {len(escolha[per])}")
    texto = "\n".join(linhas)
    (AQUI / "candidatos.txt").write_text(texto + "\n", encoding="utf-8")
    print(texto)
    return escolha


def pedir_e_baixar(s, ids):
    corpo = {"name": "chapeco_2026-11-04",
             "products": [{"item_ids": ids, "item_type": "PSScene", "product_bundle": "analytic_sr_udm2"}],  # RGB sai da própria SR
             "tools": [{"clip": {"aoi": GEOM}}]}
    r = s.post(ORDERS, json=corpo)
    if r.status_code >= 400:
        sys.exit(f"Pedido recusado ({r.status_code}): {r.text[:500]}")
    oid = r.json()["id"]
    print("pedido", oid, flush=True)
    while True:
        o = s.get(f"{ORDERS}/{oid}").json()
        print("estado:", o["state"], flush=True)
        if o["state"] in ("success", "partial"):
            break
        if o["state"] in ("failed", "cancelled"):
            sys.exit(json.dumps(o.get("error_hints") or o, ensure_ascii=False)[:1000])
        time.sleep(30)
    for res in o["_links"]["results"]:
        nome = res["name"]
        destino = AQUI / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        with s.get(res["location"], stream=True) as d:
            d.raise_for_status()
            with open(destino, "wb") as fh:
                for bloco in d.iter_content(1 << 20):
                    fh.write(bloco)
        print("baixado", destino.relative_to(AQUI), flush=True)


def main():
    s = sessao()
    modo = sys.argv[1] if len(sys.argv) > 1 else "listar"
    if modo == "listar":
        listar(s)
    elif modo == "baixar":
        ids = sys.argv[2:]
        if not ids:
            esc = listar(s)
            ids = esc["antes"][:1] + esc["depois"][:2]
            print("escolhidas:", ids, flush=True)
        if ids:
            pedir_e_baixar(s, ids)
    elif modo == "oeste":
        oeste(s)
    else:
        sys.exit("modo deve ser listar, baixar ou oeste")


if __name__ == "__main__":
    main()
