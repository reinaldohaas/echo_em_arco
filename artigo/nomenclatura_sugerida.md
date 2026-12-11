# Nomenclatura sugerida (artigo de Chapecó e produtos do radar-sc)

Proposta: usar em português o termo descritivo e, na primeira ocorrência, o termo internacional e a sigla, como já é feito com
"explosão descendente (downburst)". Depois da primeira vez, a sigla basta. O critério de radar é o usado em
`radar-sc/produto_bbb.py` e `radar-sc/diagnostico_tempestades.py`. Referências a conferir antes de citar estão marcadas com (conferir).

## 0. Avisos e possibilidades (o que vai ao público)

Princípio: o aviso usa só o que o radar mede diretamente, com município e hora prevista de chegada, e não afirma o tipo de vento.
Um radar só não separa rotação de cisalhamento linear, e o vento em linha reta é de 10 a 15 vezes mais comum que o tornado nos
sistemas quase lineares (Ashley et al., 2019: cerca de 15 relatos de vento severo para 1 de tornado em QLCS). Para concluir que
Chapecó foi vento em linha reta foi preciso examinar dados que não existem durante o evento (danos, drone, satélite); por isso,
em tempo real, o tipo fica como possibilidade.

| Termo do produto | Critério (por trecho de 30 km da linha) | É aviso? |
|---|---|---|
| aviso de vento forte | ≥ 50 km² com velocidade radial ≥ 25 m/s (90 km/h) até 1 km acima do radar | sim |
| aviso de granizo | MESH ≥ 15 mm no trecho | sim |
| granizo em crescimento | complemento do aviso de granizo: eco de 50 dBZ acima da isoterma de −20 °C | sim (qualifica o aviso) |
| possibilidade de tornado | cisalhamento azimutal ciclônico ≥ 40 m/s em ≥ 3 elevações até 3 km, em dois volumes seguidos; sempre acompanhado de "vento em linha reta mais provável" | **não**: orienta o levantamento de danos (direção de queda das árvores), não o público |
| chegada | deslocamento do eco (correlação entre volumes) aplicado à borda dianteira do trecho; municípios a até 15 km da trajetória e a até 60 min | acompanha os avisos |

No evento de 4/11/2026: aviso de vento forte às 10:00 com chegada prevista ao aeroporto às 10:28 (a linha chegou às 10:30);
aviso de granizo para Palmitos às 9:30, com chegada prevista às 10:09 (o núcleo passou por Palmitos às 10:12); possibilidade
de tornado só às 10:30, sobre o aeroporto, sem antecedência. Figura: `radar/figuras/avisos_trechos.png`.

**Termos retirados da saída do produto** (ficam só na camada técnica do CSV ou na discussão do artigo): "possível mesovórtice
QLCS", "CC baixo compatível com detritos", "rotação a vigiar", "vento em linha reta provável", "3IM favorável",
"supercélula provável" e "possível supercélula". Eram rótulos de tipo, e o tipo não se decide com um radar só em tempo real.

## 1. Tornados e rotação (camada técnica e discussão)

| Português (proposto) | Internacional | O que é / critério no radar | Referência |
|---|---|---|---|
| tornado supercelular | supercell tornado | tornado gerado por supercélula com mesociclone | Lemon e Doswell (1979) |
| tornado QLCS | QLCS tornado | tornado em sistema convectivo quase linear (linha ou eco em arco), sem supercélula. **Substitui "tornado de linha" e "tornado de sistema convectivo quase linear"** | Trapp et al. (2005) |
| mesovórtice QLCS | QLCS mesovortex | vórtice de 2–10 km nos 3 km mais baixos da linha. Com um radar só, o cisalhamento azimutal ciclônico não se separa do cisalhamento linear da borda da linha: no texto, "cisalhamento azimutal ciclônico localizado" (termo do artigo); no produto, só "possibilidade de tornado" | Weisman e Trapp (2003); Atkins et al. (2004) |
| mesociclone | mesocyclone | corrente ascendente em rotação, persistente, em níveis médios (aqui: ΔV ≥ 30 m/s, ≥ 3 elevações, ≥ 3 km de espessura, ≥ 3 volumes) | busca_mesociclone.py |
| assinatura de vórtice tornádico | tornado vortex signature (TVS) | cisalhamento azimutal forte e estreito entre feixes vizinhos, em várias elevações | (conferir limiar) |
| assinatura de detritos | tornado debris signature (TDS) | Z ≥ 45 dBZ, ρhv < 0,80 e ZDR < 0,5 dB **junto de um vórtice demonstrado**. Com um radar só o vórtice não se demonstra, e o vento em linha reta também ergue detritos: dizer "CC baixo com Z alto", sem "TDS" | Ryzhkov et al. (2005) |
| CC baixo junto da rotação | — | coluna técnica (ρhv < 0,85, \|ZDR\| < 1,5 dB); **não chamar de TDS**: inclui granizo em fusão | — |
| vórtice de extremidade | bookend vortex | vórtice de 20–40 km na ponta da linha; no Hemisfério Sul o ciclônico fica na ponta sul | Weisman (1993) (conferir) |
| controle anticiclônico | — | contagem de rotações anticiclônicas com os mesmos critérios; se é parecida com a ciclônica, o sinal é cisalhamento da borda, não rotação | — |

## 2. Vento em linha reta

| Português (proposto) | Internacional | O que é / critério | Referência |
|---|---|---|---|
| vento em linha reta | straight-line wind | vento danoso sem rotação; a possibilidade mais provável nos QLCS | Ashley et al. (2019) |
| explosão descendente | downburst | corrente descendente que se espalha no solo | Fujita (1985) |
| microexplosão / macroexplosão | microburst / macroburst | explosão descendente com dano em menos / mais de 4 km | Fujita (1985) |
| jato de influxo traseiro | rear-inflow jet (RIJ) | já usado no artigo; manter, com a sigla | Smull e Houze (1987) |
| entalhe de influxo traseiro | rear-inflow notch (RIN) | reentrância de eco fraco atrás do ápice, sinal do RIJ | Przybylinski (1995) (conferir) |
| frente de rajada | gust front | borda da piscina fria | — |
| piscina fria | cold pool | ar frio da corrente descendente; velocidade C | Rotunno et al. (1988) |
| derecho | derecho | faixa extensa de vento danoso de um mesmo sistema; critério original ≥ 400 km de comprimento, revisado para ~650 km × 100 km | Johns e Hirt (1987); Corfidi et al. (2016) (conferir números) |
| vento forte perto do solo | — | critério do aviso: \|V\| ≥ 25 m/s (≈ 50 kt, limiar de vento severo do NWS) até 1 km | — |

## 3. Estrutura da tempestade (camada técnica)

| Português (proposto) | Internacional | Critério | Referência |
|---|---|---|---|
| eco em arco | bow echo | linha com flecha da borda dianteira; no produto, ≥ 8 km | Fujita (1978); Przybylinski (1995) |
| ápice do arco | bow apex | trecho de maior avanço da borda dianteira | — |
| sistema convectivo quase linear | quasi-linear convective system (QLCS) | linha com L ≥ 60 km e L/W ≥ 3 | Trapp et al. (2005) |
| região de eco fraco limitada | bounded weak echo region (BWER) | buraco de Z < 30 dBZ a 2–6 km fechado por ≥ 40 dBZ, com ≥ 45 dBZ acima | Lemon e Doswell (1979) |
| eco em gancho | hook echo | apêndice de eco em baixos níveis junto da rotação; no produto só há indicador grosseiro | — |
| método dos três ingredientes | three-ingredients method (3IM) | (1) cisalhamento de 0–3 km normal à linha ≥ 30 kt; (2) piscina fria e cisalhamento equilibrados ou com leve domínio do cisalhamento; (3) surto ou arco (RIJ). Descreve o ambiente; não muda o aviso | Schaumann e Przybylinski (2012) |
| perfil VAD | velocity–azimuth display (VAD) | perfil de vento pelo ajuste senoidal da velocidade radial em anéis | Browning e Wexler (1968) |

## 4. Granizo e chuva

| Português (proposto) | Internacional | Critério | Referência |
|---|---|---|---|
| tamanho máximo esperado de granizo | maximum expected size of hail (MESH) | integral da refletividade acima de 0 °C (isotermas de 0 e −20 °C a 4,9 e 7,4 km neste evento) | Witt et al. (1998) |
| razão diferencial de granizo | hail differential reflectivity (HDR) | Z − f(ZDR) | Aydin et al. (1986) |
| aviso de granizo | — | MESH ≥ 15 mm no trecho, com chegada aos municípios | — |
| granizo em crescimento | — | eco de 50 dBZ acima de −20 °C: o núcleo ainda está crescendo (útil para operações antigranizo) | — |
| núcleo de granizo | hail core | região com MESH ≥ 10 mm seguida volume a volume, com deslocamento e chegada (figura `radar/figuras/nucleos_granizo.png`) | — |
| granizo grande | large hail | ≥ 2 cm (ESSL) ou ≥ 2,5 cm (NWS, "severe hail"); dizer qual se usa | (conferir) |
| chuva intensa em 1 h | — | no produto: ≥ 30 mm/h (forte ≥ 50) | — |

## 5. Mudanças sugeridas no texto do artigo

1. Hipótese S: "tornado de sistema convectivo quase linear, ou QLCS" → "tornado QLCS (tornado de sistema convectivo quase linear)" na primeira vez, e "tornado QLCS" depois.
2. "mesovortice" (sem acento) → "mesovórtice QLCS", só na discussão; nos avisos propostos, "possibilidade de tornado".
3. CC baixo junto do aeroporto: não chamá-lo de TDS (falta o vórtice demonstrado, e o vento reto também ergue detritos).
4. 3IM e VAD na discussão, como descrição do ambiente: não confirmam nem afastam tornado e não entram nos avisos.
5. Usar a sigla RIJ junto de "jato de influxo traseiro" na primeira ocorrência.
6. Seção de avisos propostos: dois avisos (vento forte e granizo) com hora de chegada, e a possibilidade de tornado sem aviso, sempre com "vento em linha reta mais provável". Sem números de probabilidade.
