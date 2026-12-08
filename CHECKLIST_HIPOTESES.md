# Checklist de hipóteses: Chapecó, 04/11/2026

## Introdução

Argumentos baseados na literatura são válidos; opiniões, não. A ciência é feita de dados, assim como uma casa é feita de tijolos. Mas um monte de dados não é ciência, assim como um monte de tijolos não é uma casa. A imagem é de Henri Poincaré, em *A ciência e a hipótese*.

Por isso, este checklist conta observações e as interpreta pelo que elas podem separar entre as hipóteses, segundo a literatura citada. Afirmações sem dado publicado ou referência ficam fora da contagem, venham de quem vierem.

## Pré-avaliação

Pré-avaliação com radar, satélite, vídeos e fotos publicados. Vídeo e foto não substituem o levantamento de campo.

**Resultado:** contando só dados observados, 11 itens favorecem vento linear e nenhum favorece tornado supercelular; 9 pesam contra ele, um deles forte (sem BWER). O CC anômalo e o cisalhamento são neutros. Nenhum item é decisivo, e vários não são independentes. A contagem não é uma probabilidade e não se aplica a tornado de sistema linear, que não é descartado.

**Esses itens não distinguem microexplosão de outros mecanismos de vento linear.** A literatura documenta vento linear severo em linha em arco ligado ao jato traseiro e a mesovórtices, sem exigir microexplosão (Atkins et al. 2005; Wakimoto et al. 2006b). O que apontaria diretamente para a descida, o item 9, é fraco.

## Hipóteses

- **L. Vento forte em linha reta:** vento danoso não tornádico da linha em arco, por explosões descendentes (*downbursts*, entre elas a microexplosão), jato de influxo traseiro ou frente de rajada, com ou sem reforço de mesovórtices. Até 6 dez. 2026, a matriz usava no lugar dela M (microexplosão), caso mais restrito, cuja escala de menos de 4 km não foi demonstrada.
- **T. Tornado supercelular (definição do autor):** vórtice na superfície, gerado por supercélula com mesociclone, causando os danos principais.
- **S. Tornado de QLCS:** vórtice na superfície dentro de um sistema convectivo quase linear (QLCS: linha de instabilidade ou eco em arco), sem supercélula. Fica fora da contagem principal e não é descartado por estes dados.
- **TL. Supercélula e vento em linha reta:** só pode ocorrer se houver supercélula e vento em linha reta (definição do autor).
- **SL. Vento em linha reta e tornado de QLCS:** só pode ocorrer se houver vento em linha reta e tornado de QLCS (definição do autor).

As siglas L, T, S, TL e SL são deste trabalho, não uma nomenclatura estabelecida. Os termos por trás delas são os da literatura: tornado de supercélula, tornado de QLCS (Trapp et al. 2005; Ashley et al. 2019) e explosão descendente (*downburst*), que inclui a microexplosão. TL e SL não têm nome próprio. A matriz se inspira na análise de hipóteses concorrentes (Heuer 1999).

Uma combinação das duas fica fora da contagem porque nenhum dado aqui mostra um vórtice na superfície. Ela não é impossível: Atkins et al. (2005) documentam, na mesma linha em arco, uma faixa de vento linear de ~8 km por 50 km e cinco tornados F0–F1.

O termo "microexplosão" exige saída de ar com menos de 4 km; acima disso, é "macroexplosão" (Fujita e Wakimoto, conforme [NWS](https://www.weather.gov/ohx/downbursts)). Os bairros mais atingidos chegam a ~5 km do aeroporto, e a tempestade se desloca a 40 m/s. Sem mapa de danos, "*downburst*" é o termo mais seguro.

## Checklist

Peso: **F** = forte, **M** = médio, **f** = fraco. Só o item 24 recebeu peso forte, por classificação do autor, e só contra T. "—" = não ajuda a separar.

| # | Evidência | Fonte | L | T | Literatura e ressalva |
|---|---|---|---|---|---|
| 1 | Nenhum funil visível nas câmeras do aeroporto até 10:29:39, quando a chuva encobre a vista | Vídeo | a favor f | contra f | Sem referência específica; a chuva pode esconder um funil |
| 2 | Cortina larga de chuva chega ao solo às 10:29:27–33 | Vídeo | — | — | Só mostra a chuva. Perdeu o peso que tinha, por falta de critério na literatura |
| 3 | Vento severo por pelo menos ~1 min: destroços às 10:30:31, palmeiras dobradas às 10:31:29 | Vídeo | a favor M | contra M | Vento danoso de macroexplosão dura 2–5 min (NWS). A 40 m/s, 1 min equivale a ~2,4 km. A câmera não mede vento |
| 4 | Palmeiras dobradas para o mesmo lado de 10:31:14 a 10:31:29 | Vídeo | a favor f | contra f | Só ~15 s, numa câmera. A direção do vento segue a dos danos só de forma indireta |
| 5 | Dano espalhado em volta do aeroporto; carros ainda em fileiras e muitas árvores de pé | Drone | a favor M | contra f | Compatível com faixa larga de vento linear (Atkins et al. 2005). Imagens oblíquas e amostradas |
| 6 | Faixa contínua de queda de NDVI, com ~0,75 km de largura a meia altura e ~1 km no total nas árvores perenes (~0,6 km a meia altura no recorte todo; 0,4 a 1,2 km ao norte da reta do radar), por pelo menos 6 km a oeste do aeroporto, ausente nos mesmos meses de 2024 e 2025; nos pixels com NDVI PlanetScope ≥ 0,80, 42% da faixa perderam NDVI, contra 0,6% fora dela; nas árvores perenes (NDVI ≥ 0,70 de janeiro a outubro), 41% contra 0,7% | Sentinel-2 e PlanetScope (`satelite/sentinel2_rastro.py`, `satelite/faixa_outros_anos.py`, `satelite/planet/planet_floresta.py`, `satelite/planet/planet_colheita.py`) | a favor f | contra f | Ligada ao evento: no mesmo trecho e na mesma época, 2024 quase não tem perda e 2025 tem perda espalhada, sem faixa (razão faixa/fundo de 0,2–0,4 e 1,4–1,7, contra 6,5 em 2026, e 57 na vegetação densa). Dentro da faixa o dano aparece talhão por talhão, mas os limites norte e sul cortam os talhões. A causa pode ser vento ou granizo, que o NDVI não separa; a perda cresceu de 33% em 09/11 para 45% em 12/11 (folhas danificadas secando ou limpeza), e a máscara NDVI ≥ 0,80 não separa mata de lavoura densa. A perda nas árvores perenes mostra que a colheita não é a única causa (`satelite/figuras/sentinel2/arvores_perenes.txt`). Se for vento, a largura pesa: em média, a largura da trilha cresce com a intensidade (Brooks 2004), e 0,75 a 1 km de dano contínuo indicaria tornado forte, que exigiria a estrutura supercelular ausente (itens 24, 25 e 27); o dano visto é da ordem de EF1 (item 19), e tornados de sistemas lineares tendem a ser fracos (Trapp et al. 2005). A faixa dessa largura por ≥ 6 km também se ajusta mal ao desenho de uma única microexplosão e melhor ao vento da linha em arco. Peso fraco: a causa é incerta, a largura depende do limiar de NDVI, e 10 m de resolução não mostram o sentido de queda |
| 7 | Bairros citados ficam a leste do aeroporto, alinhados com o núcleo do radar | Mapa e radar | — | — | Confirma a trilha, não o mecanismo |
| 8 | Coluna de ZDR às 10:12–10:18 e topos mais frios até 10:20 | Radar e satélite | — | — | Indica corrente ascendente forte (Kumjian e Ryzhkov 2008, citação indireta). *Overshoots* se associam tanto a vento danoso quanto a tornados (Bedka et al. 2010). Antes era a favor de L; agora é neutro |
| 9 | Z perto do solo: 58, 59,5 e 58 dBZ com CC ≥ 0,90 | Radar | a favor f | — | Microexplosão úmida tem refletividade alta (Atkins e Wakimoto 1991), mas não há descida nítida de um máximo |
| 10 | Vento atrás da linha aumenta com a altura: às 10:30, com vento uniforme ajustado aos dados brutos (azimutes 200–300°, 8–25 km), de 27 m/s a 0,17 km acima do radar para 40 m/s a 1,2 km e 42–45 m/s de 1,6 a 2,5 km, de oeste-sudoeste; repete-se às 10:36 e 10:42 | Radar (`radar/perfil_vento_fixo.py`) | — | — | Compatível com jato de influxo traseiro elevado (Smull e Houze 1987), que pode alimentar tanto rajadas lineares quanto mesovórtices (Trapp e Weisman 2003). Até 7 dez. 2026 o item dizia o contrário (27 m/s a 130 m e 18 m/s a 810 m) e favorecia L com peso médio: era artefato de projeção, porque a caixa de medida mudava de azimute com a elevação, e um vento uniforme de 27,6 m/s de 240° o reproduz |
| 11 | Às 10:30, em 2 km e sem *gates* dobrados, o cisalhamento junto ao aeroporto está entre os maiores da varredura até ~0,7 km acima do radar; não se mantém às 10:24 nem às 10:36 | Radar (`radar/teste_reconciliacao.py`) | — | — | Vórtices tornádicos são mais fortes em 0–3 km e se intensificam antes do tornado (Atkins et al. 2005), mas mesovórtices também acompanham vento linear (Wakimoto et al. 2006b). Radar único não separa rotação de cisalhamento. Antes era a favor de L; o teste com controle único tirou esse peso |
| 12 | Forma de linha em arco | Radar | a favor f | — | 18% dos tornados dos EUA vieram de sistemas lineares, com mais F1 e menos F2–F3 que os de células (Trapp et al. 2005) |
| 13 | CC anômalo (≈ 0,74, ZDR corrigido ≈ −0,25 dB, KDP baixo), só neste núcleo | Radar | — | — | Neutro por decisão do autor da análise: os destroços ocorreriam nas duas hipóteses. Fica dentro dos limiares de detritos a 0,5° (Z > 45 dBZ, CC < 0,80, ZDR < 0,5 dB), mas o critério também exige vórtice, aqui não demonstrado (Ryzhkov et al. 2005, citação indireta). Assinaturas ocorrem mais perto do radar e sobre área urbana (Van Den Broeke e Jauernic 2014). Em granizo, CC cai a ~0,8 (Balakrishnan e Zrnić 1990, citação indireta). Não encontrei estudo que documente assinatura assim sem tornado |
| 14 | Telhas e chapas "enroladas e retorcidas" | Defesa Civil de Chapecó | fora | fora | Não encontrei critério na literatura que ligue isso à rotação |
| 15 | Rotação e assinatura de mesovórtice relatadas pela Defesa Civil | Imprensa | fora | fora | Produtos não publicados. Mesovórtice também ocorre com vento linear (Wakimoto et al. 2006b) |
| 16 | Confirmação oficial de tornado | Defesa Civil de SC | fora | fora | Sem dados publicados; o relatório ressalva que nem todos os bairros foram atingidos diretamente |
| 17 | Outro tornado relatado em Xanxerê às 10:48 | Defesa Civil de SC | fora | fora | Sem dados publicados; não diz respeito a este caso |
| 18 | Rajada de 35,1 m/s (126 km/h) na estação A895 do INMET, entre 10:00 e 11:00, com pressão subindo até 6,5 hPa e sem queda (mínima de 929,1 hPa, contra 929,3 antes). Depois, 29,1 m/s em Joaçaba (11–12 h) e 36,4 m/s em Caçador (12–13 h), a 109 e 170 km a leste; antes, 28,0 m/s em Caibi, 60 km a oeste (10–11 h). Entre elas, Concórdia teve só 19,1 m/s. Rajada de 93 km/h na estação da Defesa Civil | INMET, dados brutos horários (`ambiente/era5_inmet.py`); Epagri/Ciram, para Caibi e Concórdia (`ambiente/epagri.py`); imprensa, para os 93 km/h | — | — | Neutro: as medidas ficam fora da faixa de dano, e um vento da escala da linha não exclui um vórtice no aeroporto. A escolha é conservadora, porque um peso só aumentaria L. A A895 fica ~6 km a norte-nordeste do aeroporto e ~5 km ao norte da trilha do núcleo: a rajada não vem da faixa de ~0,6 km (item 6). Vento de 28 m/s ou mais em quatro estações, em pulsos, ao longo de ~230 km favorece um mecanismo da escala da linha, e não exclui vórtice ou *downburst* embutido. A medida não é do aeroporto, e a resolução horária não exclui queda de pressão breve em outro ponto |
| 19 | Danos vistos: coberturas e estruturas leves de aço; nada varrido até a base | Vídeo e fotos | — | — | Painéis arrancados de edifício metálico: 155 km/h, faixa de 125–195 ([guia EF do Canadá](https://www.canada.ca/en/environment-climate-change/services/seasonal-weather-hazards/publications/enhanced-fujita-scale-damage-indicators/chapter-21.html)). A escala não separa os mecanismos. Não vi apoio para F2–F3 |
| 20 | **Direção de queda de árvores e estruturas** | Falta | ? | ? | **É o teste mais direto:** queda convergente indica tornado, divergente indica *downburst* (NWS 2007). Pode ser ambíguo (Rodríguez et al.), e dano de tornado pode estar dentro do de *downburst* (NWS 2007) |
| 21 | **Vento no aeroporto durante a passagem** | Falta | ? | ? | O último METAR é de 10:00 local (item 22). Queda brusca de pressão junto ao pico de vento indica tornado (Karstens et al. 2010, citação indireta) |
| 22 | METAR de 10:00 local: 16 kt de 360°, rajada de 36 kt (30 e 67 km/h), 25/24 °C | METAR | — | — | É 30 min antes da passagem. O Td de 24 °C não tem apoio nas estações vizinhas (Nonoai, a 28 km, 23,9/21,2 °C na mesma hora) nem na da Epagri em Chapecó (24,4 °C e Td de ~20 °C). Ar seco em níveis médios sobre camada úmida em baixos níveis é típico de microexplosão úmida (Atkins e Wakimoto 1991); base baixa favorece tornado significativo em supercélulas (Rasmussen e Blanchard 1998, citação indireta) |
| 23 | **Perfil de $\theta_e$ (temperatura potencial equivalente) sobre Chapecó.** Há só estimativas: diferença de 30 K na sondagem de Foz do Iguaçu (12 UTC, 250 km a noroeste); em Chapecó, 11 K no ERA5 bruto das 13 UTC e de 17 a 25 K com a superfície medida pela Epagri | Falta o perfil local (`ambiente/sondagem_foz.py`, `ambiente/era5_inmet.py`, `ambiente/epagri.py`) | ? | ? | Com a superfície medida, a diferença passa dos 13 K, mas fica dos dois lados dos 20 K, por isso o item continua faltando. Diferença acima de 20 K entre a superfície e o mínimo em altura marcou dias de microexplosão úmida; abaixo de 13 K, dias sem elas (Atkins e Wakimoto 1991). Região e época diferentes |
| 24 | Sem BWER: em 11 volumes de 10:00 a 11:00, um único candidato, de 1 km², a 16 km da trilha | Radar (`radar/analise_bwer_gancho_granizo.py`) | a favor f | contra F | Classificação do autor, para T: BWER é assinatura de corrente ascendente forte em supercélulas ([NWS](https://www.weather.gov/media/lmk/soo/Supercell_Structure.pdf)). Critério simples, grade de 1 km; exclui 10 km em volta do radar |
| 25 | Sem eco em gancho evidente a 0,5° e 1,3°, de 10:12 a 10:36; só uma pequena saliência na borda da linha às 10:24 | Radar (`radar/figuras/gancho_baixos_niveis.png`) | a favor f | contra f | Classificação do autor: a presença de gancho não garante tornado ([NWS](https://forecast.weather.gov/glossary.php?word=ECHO)), e a ausência não exclui tornado em sistema linear. Exame visual, sem critério automático |
| 26 | Granizo grande não sustentado, mas há granizo pequeno ou graupel: MESH de 6,5–14,1 mm até 10 km da trilha, de 10:12 a 10:24; máximo da área de 15,5–22,8 mm. HDR ≥ 15 dB em 4% a 21% dos gates com Z ≥ 55 dBZ, de 0,5° a 1,3° (0% a 3% sem a correção do ZDR), o que indica granizo misturado à chuva, não o tamanho. De 10:06 a 10:24, gelo denso acima da fusão (4–8 km acima do radar; Z até 62,5 dBZ, ZDR corrigido ≈ 0, CC 0,95–0,99). Ele derrete entre 3,0 e 4,1 km, onde o ZDR sobe para 1,0–1,6 dB; perto do solo, o ZDR de 0,5–0,9 dB com Z ≥ 50 dBZ indica chuva misturada com gelo parcialmente derretido a partir das 10:30 | Radar (`radar/figuras/granizo_mesh.csv`, `radar/figuras/granizo_indicadores.csv`) | a favor f | contra f | Classificação do autor: granizo pequeno ou misturado à chuva continua possível. Usa 0 °C a 4,9 km e −20 °C a 7,4 km de altitude (sondagem de Foz do Iguaçu e banda brilhante), e a coluna é truncada perto do radar. Às 10:30, ZDR e CC baixos não separam granizo de detritos. Fórmulas de HDR e MESH a conferir nos originais. Classes por limiares simples, não um classificador validado (`radar/analise_granizo_fusao.py`). A fusão do gelo resfria o ar e pode reforçar a descida, o que é compatível com microexplosão úmida; isso é inferência |
| 27 | Sem supercélula isolada: o núcleo está dentro de uma linha em arco, sem gancho nem BWER evidentes | Radar | a favor f | contra f | Classificação do autor. Não é independente dos itens 12, 24 e 25. Mesociclone não demonstrado; radar único não separa rotação de cisalhamento (item 11). 18% dos tornados dos EUA vieram de sistemas lineares (Trapp et al. 2005) |
| 28 | Taxa de base em sistemas lineares, EUA, 1996–2017: 76.839 relatos de vento severo para 5.154 de tornado, ~15 para 1. Em vento significativo, 6.360 para 2.899 tornados EF1 ou mais, ~2 para 1. Por sistema, 79% têm vento severo e 33%, tornado | Literatura (Ashley et al. 2019, tabela 2) | fora | fora | Probabilidade prévia, não observação deste caso. Conta relatos, não microexplosões, e inclui macroexplosões e jato traseiro. Não encontrei contagem de microexplosões em sistemas convectivos nem climatologia comparável para o Brasil. Compara L com S. O autor indica Wakimoto (2001) como referência da ordem de grandeza |

| Contagem (só dados: itens 1–13 e 24–27) | A favor | Contra |
|---|---|---|
| **L** | 11 (2 M, 9 f) | 0 |
| **T** | 0 | 9 (1 F, 1 M, 7 f) |

Os itens 14 a 17 ficam fora da contagem porque são relatos ou avaliações sem dados publicados. Os itens 24 a 27 foram classificados pelo autor a favor de L e contra T, com peso fraco, exceto o item 24, forte contra T; não são independentes entre si nem do item 12. A contagem não se aplica a S: a ausência de supercélula, gancho e BWER não pesa contra um tornado de sistema linear. O item 28 é taxa de base, não dado do evento, e fica fora da contagem; ele favorece vento linear sobre S antes de olhar os dados deste caso. Os itens 1 a 6 são observações visuais, sem medida de vento. Os pesos são julgamento meu, aplicado à literatura citada.

## Matriz das cinco hipóteses

Os 28 aspectos valem para todas as hipóteses. Cada linha tem um estado em cada coluna, e cada hipótese soma 28. As colunas T e L repetem as do checklist; S, TL e SL foram classificadas para o artigo com a mesma regra. Regra dos mistos, do autor: TL exige supercélula e vento em linha reta; SL exige vento em linha reta e tornado de QLCS. Um efeito explicado por L, mas contrário ao tornado isolado (itens 3 a 6), é neutro no misto, porque não dá apoio ao tornado; os demais itens a favor de L valem para os dois. A falta de um sinal do tornado ou da supercélula pesa contra o misto.

"—" = observado, mas não separa; "fora" = relato sem dados publicados ou taxa de base; "falta" = dado ainda não disponível.

| # | Aspecto | T | S | L | TL | SL |
|---|---|---|---|---|---|---|
| 1 | Sem funil nas câmeras | contra f | contra f | a favor f | contra f | contra f |
| 2 | Cortina de chuva | — | — | — | — | — |
| 3 | Vento severo por ~1 min | contra M | contra M | a favor M | — | — |
| 4 | Palmeiras para o mesmo lado | contra f | contra f | a favor f | — | — |
| 5 | Dano espalhado, carros em fileiras | contra f | contra f | a favor M | — | — |
| 6 | Faixa de 0,75 a 1 km ligada ao evento (vento ou granizo) | contra f | contra f | a favor f | — | — |
| 7 | Bairros alinhados com o núcleo | — | — | — | — | — |
| 8 | Coluna de ZDR e topos frios | — | — | — | — | — |
| 9 | Z de ~58 dBZ perto do solo | — | — | a favor f | a favor f | a favor f |
| 10 | Vento atrás da linha aumenta com a altura | — | — | — | — | — |
| 11 | Cisalhamento localizado às 10:30 | — | a favor f | — | — | a favor f |
| 12 | Linha em arco | — | a favor f | a favor f | a favor f | a favor f |
| 13 | CC anômalo | — | — | — | — | — |
| 14 | Telhas enroladas e retorcidas | fora | fora | fora | fora | fora |
| 15 | Rotação relatada pela Defesa Civil | fora | fora | fora | fora | fora |
| 16 | Confirmação oficial de tornado | fora | fora | fora | fora | fora |
| 17 | Tornado relatado em Xanxerê | fora | fora | fora | fora | fora |
| 18 | Rajadas de 93 e 126 km/h; vento forte até Caçador | — | — | — | — | — |
| 19 | Danos em estruturas leves de aço | — | — | — | — | — |
| 20 | Direção de queda | falta | falta | falta | falta | falta |
| 21 | Vento no aeroporto na passagem | falta | falta | falta | falta | falta |
| 22 | METAR de 10:00 | — | — | — | — | — |
| 23 | Perfil de $\theta_e$ | falta | falta | falta | falta | falta |
| 24 | Sem BWER | contra F | a favor f | a favor f | contra F | a favor f |
| 25 | Sem eco em gancho | contra f | a favor f | a favor f | contra f | a favor f |
| 26 | Granizo grande não sustentado; granizo pequeno derretendo | contra f | — | a favor f | contra f | a favor f |
| 27 | Sem supercélula isolada | contra f | a favor f | a favor f | contra f | a favor f |
| 28 | Taxa de base | fora | fora | fora | fora | fora |

| Hipótese | A favor | Contra | Neutros | Fora | Faltam | Total |
|---|---|---|---|---|---|---|
| **T** | 0 | 9 (1 F, 1 M, 7 f) | 11 | 5 | 3 | 28 |
| **S** | 5 (5 f) | 5 (1 M, 4 f) | 10 | 5 | 3 | 28 |
| **L** | 11 (2 M, 9 f) | 0 | 9 | 5 | 3 | 28 |
| **TL** | 2 (2 f) | 5 (1 F, 4 f) | 13 | 5 | 3 | 28 |
| **SL** | 7 (7 f) | 1 (1 f) | 12 | 5 | 3 | 28 |

**Leitura:** T e TL têm um requisito sem apoio, a supercélula, que foi procurada e não foi encontrada. L tem mais apoio que SL: os itens 3 a 6 favorecem L e são neutros para SL, o item 1 é a favor de L e contra SL, e só o item 11 é a favor de SL e neutro para L. A faixa do Sentinel-2 (item 6) não aparece em 2024 nem em 2025, então está ligada ao evento. Se for vento, a largura favorece vento em linha reta e pesa contra T e S; como pode ser granizo, o peso é fraco. Os dados atuais não distinguem vento em linha reta sem tornado de vento em linha reta com tornado de QLCS embutido.

- **Requisitos:** T e TL dependem de supercélula, não demonstrada. O vórtice na superfície, requisito de S, segue sem medida direta. Um misto só pode ser tão provável quanto o menos provável dos seus requisitos.
- **Busca de supercélula (fora da contagem, não é independente dos itens 12, 24, 25 e 27):**
  - Radar: nenhuma coluna de rotação em dois volumes seguidos, de 1,5 a 8 km acima do radar e de 20 a 110 km. Dos 11 vórtices sintéticos de 20 m/s e 2,5 km de raio, pelo menos 7 foram encontrados; um mesociclone mais fraco ou a menos de 20 km pode ter escapado. Com limites mais frouxos, uma coluna dura dois volumes e nenhuma dura três (`radar/busca_mesociclone.py`).
  - Satélite: topos com textura de *overshooting*, sem V frio, anel frio ou pluma acima da bigorna sobre Chapecó, em exame visual. Pesa contra a supercélula sem excluí-la (Bedka et al. 2018).
  - Método de Rosenfeld et al. (2008): inconclusivo em todo o desenvolvimento do sistema. A convecção surgiu por volta da 0:00 local no norte da Argentina e cresceu à noite, quando o método não funciona. Com sol a 20° ou mais (a partir das 7:10), houve 491 pixels com topo entre 0 e −38 °C até 200 km, 90% de gelo, e nenhum depois das 9:00: não formam um perfil de torres (`satelite/rosenfeld_desenvolvimento.py`, `satelite/perfil_tre.py`, `satelite/resumo_tre.py`).
- **Mistos:** a contagem não penaliza complexidade: SL precisa de vento em linha reta e de tornado no mesmo lugar e hora, e isso não é registrado. A coincidência não é impossível (Atkins et al. 2005).
- **Mecanismo dentro de L:** os itens não separam explosão descendente de jato de influxo traseiro; o mais direto para a descida, o 9, é fraco. O item 18 (rajadas até Caçador) favorece vento da escala da linha, mas foi mantido neutro.
- **Fora e faltantes:** os itens 14 a 17 e 28 ficam fora; os itens 20, 21 e 23 faltam em todas as hipóteses, porque são dados ainda não disponíveis (direção de queda, vento no aeroporto e perfil de θe). O item 28 é taxa de base e favorece L sobre S antes de olhar o caso.
- **Item 13 (CC anômalo):** continua neutro. A assinatura acompanha a área construída, não a faixa de queda de NDVI (`radar/detritos_por_trecho.py`), o que reforça que são detritos; e a altura dos fragmentos (~0,9 km acima do solo) pede corrente ascendente forte perto do solo. Essa corrente pode ser um vórtice ou a frente de rajada da própria linha, por isso o item não separa as hipóteses. Sem o limiar de Z ≥ 45 dBZ e sem o recorte em torno da trilha (CC < 0,85 e Z ≥ 35 dBZ, excluindo eco fixo e o entorno do radar com chuva forte sobre ele), o sinal das 13:30 UTC fica na borda dianteira da linha, com 80% dos gates entre 7 km a oeste e 3 km a leste do aeroporto, e aparece num único volume: um campo largo, não uma bolha compacta presa a um vórtice. A menos de 4 km do aeroporto, a 0,5°, são 135 gates, CC mediano 0,74 e ZDR corrigido mediano −0,25 dB. Às 13:36 e 13:42 o CC baixo forma um anel de até 9 km em volta do radar (radome molhado e campo próximo), que não é detrito; ao longo da trilha a leste, fora do anel, quase não há candidatos (`radar/detritos_kmz.py`, `radar/cc_baixo_mapa.py`, `radar/figuras/detritos_radar.kmz`). Granizo explica mal o sinal: os gates com CC < 0,85 perto do aeroporto têm Z moderado (48,5–50 dBZ), CC de 0,74–0,79 e ZDR abaixo da chuva vizinha, enquanto os de Z ≥ 55 dBZ têm CC baixo a 0,5°, valores intermediários a 0,9° e 1,3° (CC 0,87–0,92, ZDR 0,4–0,6 dB, mistura com gelo possível) e passam a chuva de gotas grandes a partir de 1,8°; na banda S, CC abaixo de 0,9 é raro mesmo em granizo com mais de 50 mm (Ortega et al. 2016), e granizo grande não foi indicado. Detritos de vento linear se ajustam melhor; granizo ou detritos, o sinal não indica tornado (`radar/cc_baixo_granizo.py`).
- **Novas imagens de drone:** podem mostrar a direção de queda (item 20) e ajudar a separar L de S e SL. Não mudariam a avaliação de T e TL, que dependem de uma supercélula não encontrada.
- **O que separa L de SL:** a direção de queda (item 20): divergência geral, com ou sem faixa estreita convergente dentro dela (NWS 2007).

## O motor do vento: estações, sondagem e ERA5

Esta seção não entra na contagem. É a leitura atual, a testar com o WRF.

- **Origem do ar:** com a passagem da linha, o $\theta_e$ caiu 16 K em Nonoai e em Frederico Westphalen, para 337–338 K. Nos perfis do ERA5, esse valor só aparece a partir de 3,2 a 3,5 km acima do solo. Com mistura, parte do ar veio de mais alto.
- **Vento em altura:** às 13 UTC, o ERA5 tem 30 m/s em 700 hPa e 36 m/s a 4,6 km sobre Chapecó.
- **Motor acoplado:** o resfriamento por evaporação e fusão faz o ar descer, e ele traz o vento que já tinha em altura. Só a piscina fria não basta: a subida de 3 hPa uma hora depois corresponde a ~24 m/s.
- **Em Chapecó, o ar veio de mais alto:** a temperatura caiu de 24,4 para 16,7 °C, e o $\theta_e$, de 352 para 328–333 K, perto do mínimo da sondagem de Foz (~327 K). Nonoai, a 28 km, ficou com 337 K e só 15,4 m/s. A descida mais profunda e menos misturada, no mesmo lugar do vento forte, favorece um *downburst* embutido na linha.
- **Posição no arco:** às 10:30, o ápice estava ~60 km a noroeste do aeroporto (37 a 66 km entre 10:18 e 10:30), e Chapecó ficava no flanco direito. A flecha do arco cresceu de 31 km (10:00) para 52 km (10:30) e 82 km (10:54). Em simulações do Hemisfério Norte, os mesovórtices se formam sobretudo ao norte do ápice (Weisman e Trapp 2003), o que, espelhado, é o lado direito. O espelhamento é inferência, e a posição não prova um mesovórtice (`didatico/extrair_arco.py`).
- **Em aberto:** isso não é prova. Caçador teve vento mais forte (36,4 m/s) com $\theta_e$ mais alto (337–338 K), e o ápice do arco ou um mesovórtice continuam possíveis.
- **Ressalvas:** antes da linha, o ERA5 estava ~4 °C frio em Chapecó e ~3 °C nas estações vizinhas. A umidade da Epagri é média horária, por isso o $\theta_e$ aparece em faixa. Dados e contas em `ambiente/figuras/era5_inmet.txt` e `ambiente/figuras/epagri.txt`.

## O que foi visto em cada vídeo

Vi ~40 quadros, sem áudio, e não cada segundo. Os horários são os do relógio gravado na imagem.

**[Portal Chapecó, câmeras do aeroporto](https://www.youtube.com/watch?v=cgaVfPKLRAg):**

| Hora | Posição no vídeo | O que aparece |
|---|---|---|
| 10:28:31 | 4:00 | Base escura se aproximando; ainda sem chuva na pista |
| 10:29:05–10:29:33 | 4:34–5:02 | Cortina larga e escura até o solo; nenhum funil definido |
| 10:30:01 | 5:30 | Chuva na lente; visibilidade caindo |
| 10:30:31 | 6:00 | Objetos pequenos voando no quadro |
| 10:30:46 | 6:15 | Vegetação quase apagada pela chuva e por borrifos |
| 10:31:14–10:31:29 | 6:43–7:00 | Palmeiras muito dobradas para o mesmo lado |
| ~10:31:40 | ~7:10 | Câmeras desconectam |

**[UOL](https://www.youtube.com/watch?v=atSH8aWnl8I):** apresenta uma câmera de rua como "início do tornado", mas os quadros que vi mostram a rua normal (0:25) e depois o ar branco com destroços (0:34), sem funil. As imagens de drone (1:30) mostram o dano em torno do aeroporto.

**[Terra, imagens aéreas](https://www.youtube.com/watch?v=gcCoru4QoiE) e [Terra, reportagem](https://www.youtube.com/watch?v=c2NQdpkxo1Q):** coberturas destruídas, estrutura metálica leve sobre um telhado e chapas dobradas.

**Miniaturas em `assets/jornais/`:** aeronave tombada dentro de um hangar sem cobertura (CBN) e estrutura leve arrancada diante do terminal (Metrópoles). Não indicam direção de vento por si só.

Não assisti a todos os vídeos publicados. Algum outro pode mostrar um funil.

## O que resolveria

1. **Direção de queda** de árvores, postes e estruturas, georreferenciada ao longo da trilha.
2. **Imagens de drone da Defesa Civil**, ainda não publicadas: mostram a largura da faixa e possíveis marcas curvas no solo.
3. **Série de vento e pressão do aeroporto e das estações**, de preferência de 1 minuto. Nos boletins públicos consultados, não há METAR nem SPECI de SBCH entre 13:00 UTC de 04/11 e 12:00 UTC de 05/11; depois, o vento e a temperatura vêm como `/////`. Os dados horários do INMET já foram obtidos (item 18); e os da Epagri também; a série de 1 minuto da A895 ainda não.
4. **Perfil de $\theta_e$ sobre Chapecó**, porque as estimativas atuais não decidem (item 23), para aplicar o teste de Atkins e Wakimoto (1991).
5. **Produtos de radar da Defesa Civil** que sustentam a rotação relatada.
6. **Outras câmeras com relógio**: a direção dos objetos voando em várias delas permitiria medir o giro do vento.

## Literatura

**Lidos no texto ou no documento:**

- Bedka, K., et al., 2010: Objective satellite-based detection of overshooting tops using infrared window channel brightness temperature gradients. *J. Appl. Meteor. Climatol.* [PDF](https://www.ssec.wisc.edu/~jasono/papers/bedka_jamc_feb2010.pdf). Critério conferido: ≥ 6,5 K abaixo da bigorna e ≤ 215 K (−58 °C).
- Wakimoto, R. M., H. V. Murphey, C. A. Davis e N. T. Atkins, 2006b: High winds generated by bow echoes. Part II. *Mon. Wea. Rev.* [PDF](https://training.weather.gov/wdtd/courses/rac/severe/multicell-severity/story_content/external_files/Wakimoto2_2006.pdf).
- NWS Grand Rapids, 2007: [Storm Damage Survey Training](https://www.weather.gov/media/grr/brochures/INVEST2007.pdf). Material de treinamento, não artigo.
- Environment and Climate Change Canada (ECCC): [guia de indicadores da escala EF, edifícios metálicos](https://www.canada.ca/en/environment-climate-change/services/seasonal-weather-hazards/publications/enhanced-fujita-scale-damage-indicators/chapter-21.html).
- Rodríguez, O., et al.: [resposta aos revisores](https://nhess.copernicus.org/preprints/nhess-2019-294/nhess-2019-294-AR1.pdf) do manuscrito sobre levantamento de danos de vento (*NHESS*). Documento de revisão; resume Bech et al. (2009).

- Brooks, H. E., 2004: On the relationship of tornado path length and width to intensity. *Wea. Forecasting*, 19, 310–319. Volume e páginas conferidos no Crossref.
- Ortega, K. L.; Krause, J. M.; Ryzhkov, A. V., 2016: Polarimetric radar characteristics of melting hail. Part III. *J. Appl. Meteor. Climatol.*, 55, 829–848.
- Smull, B. F.; Houze, R. A., 1987: Rear inflow in squall lines with trailing stratiform precipitation. *Mon. Wea. Rev.*, 115, 2869–2889. Texto completo não lido.

- Ashley, W. S., A. M. Haberlie e J. Strohm, 2019: A climatology of quasi-linear convective systems and their hazards in the United States. *Wea. Forecasting*. [PDF](https://chubasco.niu.edu/pubs/Ashley%20et%20al.%202019%20WAF.pdf). Tabela 2 e seções de vento e tornado conferidas.

**Lidos só no resumo:**

- Atkins, N. T., et al., 2005: Damaging surface wind mechanisms within the 10 June 2003 Saint Louis bow echo during BAMEX. *Mon. Wea. Rev.* [doi:10.1175/mwr2973.1](https://doi.org/10.1175/mwr2973.1)
- Atkins, N. T., e R. M. Wakimoto, 1991: Wet microburst activity over the southeastern United States. *Wea. Forecasting*, 6, 470–482. [doi](https://doi.org/10.1175/1520-0434(1991)006<0470:wmaots>2.0.co;2)
- Trapp, R. J., et al., 2005: Tornadoes from squall lines and bow echoes. Part I. *Wea. Forecasting*. [doi:10.1175/waf-835.1](https://doi.org/10.1175/waf-835.1)
- Van Den Broeke, M. S., e S. T. Jauernic, 2014: Spatial and temporal characteristics of polarimetric tornadic debris signatures. *J. Appl. Meteor. Climatol.* [doi:10.1175/jamc-d-14-0094.1](https://doi.org/10.1175/jamc-d-14-0094.1)
- Weisman, M. L., e R. J. Trapp, 2003: Low-level mesovortices within squall lines and bow echoes. Part I. *Mon. Wea. Rev.*, 131, 2779–2803. [PDF](https://www.weather.gov/media/lmk/soo/QLCS_MVs_Part1_Weisman-Trapp.pdf)
- Wakimoto, R. M., et al., 2006a: High winds generated by bow echoes. Part I. *Mon. Wea. Rev.* [doi:10.1175/mwr3215.1](https://doi.org/10.1175/mwr3215.1)

**Citação indireta (original não lido; conferir antes de publicar):**

- Balakrishnan e Zrnić (1990), CC em núcleos de granizo: [revisão que cita o trabalho](https://caps.ou.edu/reu/reu04/finalpapers/Rowe-finalpaper.pdf).
- Fujita (1985), Fujita e Wakimoto (1981) e Wakimoto (1985), definições: [NWS](https://www.weather.gov/ohx/downbursts).
- Karstens et al. (2010), *Mon. Wea. Rev.*, medidas perto do solo em tornados: [registro bibliográfico](https://works.bepress.com/william_gallus/39/); a coincidência entre queda de pressão e pico de vento vem de [pôster do mesmo grupo](https://meteor.geol.iastate.edu/~ckarsten/portfolio/projects/Twistex_Poster.pdf).
- Aydin et al. (1986), HDR, e Witt et al. (1998), MESH: fórmulas escritas de memória, sem consultar os originais; conferir antes de publicar.
- Wakimoto, R. M., 2001: Convectively driven high wind events. *Severe Convective Storms*, Meteor. Monogr., 28, 255–298. Referência indicada pelo autor para a ordem de grandeza; o capítulo não foi lido aqui, e o trecho precisa ser conferido. [Registro](https://link.springer.com/chapter/10.1007/978-1-935704-06-5_7).
- Kumjian e Ryzhkov (2008), assinaturas polarimétricas: [registro](https://pure.psu.edu/en/publications/polarimetric-signatures-in-supercell-thunderstorms).
- Rasmussen e Blanchard (1998), altura de base: [artigo que cita o trabalho](https://origin-east-www-spc.woc.noaa.gov/publications/craven/baseclim.pdf).
- Ryzhkov et al. (2005), *J. Appl. Meteor.*, 44, limiares de detritos: [pôster que cita o trabalho](https://ams.confex.com/ams/94Annual/webprogram/Handout/Paper234221/AMS_Poster_2014_DebrisSignatures.pdf).

## Fontes dos dados e reportagens

- [ND+: tornado atinge Chapecó](https://ndmais.com.br/tempo/tornado-atinge-chapeco-provoca-destruicao-e-suspende-operacoes-no-aeroporto/)
- [ND+: novas imagens](https://ndmais.com.br/tempo/novas-imagens-mostram-cenario-devastador-apos-tornado-atingir-chapeco/)
- [ND+: decreto e 126,4 km/h](https://ndmais.com.br/tempo/tornado-com-ventos-de-1264-km-h-deixa-mais-de-2-mil-registros-de-destruicao-e-provoca-situacao-de-emergencia-em-chapeco/)
- [ClicRDC: Defesa Civil confirma tornado](https://clicrdc.com.br/tempo/defesa-civil-confirma-tornado-em-chapeco-e-identifica-segundo-fenomeno-em-xanxere/)
- [Folha Desbravador: Relatório Técnico 1008/2026](https://folhadesbravador.com.br/clima/chapeco-registra-rajadas-de-126-km-h-e-danos-compativeis-com-tornado-defesa-civil-contabiliza-24-mil-ocorrencias)
- [CenárioMT: Chapecó e Xanxerê](https://cenariomt.com.br/clima/tornados-atingem-chapeco-e-xanxere-em-18-minutos/)
- [CREA-SC: estimativa F2–F3](https://portal.crea-sc.org.br/tornados-em-santa-catarina-alertam-para-seguranca-estrutural/)
- [CNN Brasil: imagens](https://www.cnnbrasil.com.br/nacional/sul/sc/imagens-mostram-tornado-se-formando-e-atravessando-chapeco/)
- Estações automáticas do INMET, 2026: [dados históricos](https://portal.inmet.gov.br/dadoshistoricos); extrato do dia em `ambiente/figuras/inmet_20261104.csv`
- Estações da Epagri: [Dados Ambientais de Santa Catarina Epagri/Ciram 2024](https://ciram.epagri.sc.gov.br/dadosambientaispublicos/), com cadastro; os dados brutos não são redistribuídos aqui
- METAR de SBCH: [NOAA Aviation Weather](https://aviationweather.gov/api/data/metar?ids=SBCH&format=raw&hours=72), conferido com [IEM](https://mesonet.agron.iastate.edu/request/download.phtml) e [Ogimet](https://www.ogimet.com/metars.phtml)
- Imagem dos tijolos: [Henri Poincaré, citações na Britannica](https://www.britannica.com/quotes/Henri-Poincare)
- Coordenadas dos bairros: [Nominatim/OpenStreetMap](https://nominatim.openstreetmap.org/)
