# Rodadas C1 e C2 do WRF (Chapecó, 04/11/2026)

A C0 não reproduziu a linha em arco. No GOES-19, a convecção que deu origem ao sistema surgiu às 03 UTC em 28,6°S 63,8°O, na borda do d01 da C0 (64,0°O) e fora do d02 (58,6°O).

- **C1:** mesma física da C0, com a grade estendida para oeste. Separa o efeito da grade.
- **C2:** C1 com *observation nudging* de temperatura e umidade no d02, das 02:30 às 12:30 UTC. As posições da convecção vêm dos raios do GLM (GOES-19) e, das 12:00 às 12:30, da refletividade do radar de Chapecó. Em céu limpo, o modelo é puxado para o ERA5, para impedir tempestades que não existiram. Depois das 12:30, previsão livre.

Não entram na assimilação a velocidade radial, as estações e a refletividade depois das 12:30. Elas servem para verificar.

## Critérios, definidos antes de rodar

A rodada reproduz a linha em arco se, na previsão livre:
1. uma linha com refletividade de 45 dBZ ou mais e pelo menos 100 km de comprimento, convexa para leste, passar a até 40 km de Chapecó entre 13:00 e 14:00 UTC;
2. o vento máximo a 10 m, até 40 km da cidade, for de 25 m/s ou mais nesse intervalo (observado: rajada de 35,1 m/s);
3. a temperatura a 2 m cair 5 °C ou mais na passagem (observado: 24,4 para 16,7 °C).

O jato de influxo traseiro será comparado com o perfil de vento do radar (27 m/s perto do solo e 42 a 45 m/s entre 1,6 e 2,5 km) só se o critério 1 for atendido. Com 1 km de grade, a rodada não resolve tornado. A forma da linha não é prova independente, porque a posição da convecção foi assimilada.

## Resultado da C2

A C2 não reproduziu a linha em arco (`comparar.py`, 13:00 a 14:00 UTC). Passou no critério 1 só pelo número, porque as tempestades espalhadas no norte do RS se juntam numa mancha; a área de 45 dBZ ou mais foi o dobro da do radar. Falhou no 2 (22,5 m/s) e no 3 (1,9 °C). A C0 também passa no critério 1 por pouco, e por isso foi acrescentado, antes de ver a C2, o FSS de 45 dBZ contra o radar (às 13:30, vizinhança de 20 km: C0 0,21; C2 0,28).

Diagnóstico pela teoria RKW: a piscina fria da C2 (C de 17 a 25 m/s) é parecida com a observada (cerca de 24 m/s), mas o cisalhamento de 0 a 2,5 km na direção em que a linha real avançava foi de 19 m/s, contra 29 no perfil do radar às 13:00. A 2 km acima do radar, o vento de norte foi de 21 m/s na C2 e 8 m/s no radar.

## C3

C2 com três mudanças:
1. **Vento:** *spectral nudging* de u e v para o ERA5 no d01 e no d02, só em ondas de cerca de 480 km ou mais, até 12:00 UTC, com rampa até 12:30.
2. **Aquecimento só nos núcleos:** 8 raios ou mais em 10 min (na C2, 2) e radar de 45 dBZ ou mais (na C2, 40).
3. **d03 maior:** 450 x 300 km, 150 km a mais para oeste, de 12:30 a 16:00.

O vento do radar não é assimilado e continua servindo para verificar. Como são três mudanças juntas, a C3 não separa o efeito de cada uma.

Critérios, definidos antes de rodar: os três da C2, mais
4. FSS de 45 dBZ às 13:30 (vizinhança de 20 km) de 0,50 ou mais;
5. a 2 km acima do radar, às 13:00, componente de norte do vento com erro de até 5 m/s, e ΔU de 0 a 2,5 km, na direção de 70°, de 24 m/s ou mais.

Reproduz o arco se atender a 1, 2, 3 e 4 e o mapa confirmar. Se atender só ao 5, o vento foi corrigido e não bastou.

## Teste local

d01 e um d02 menor, no norte da Argentina, de 00 a 07 UTC, com e sem assimilação. Percentual de raios do GLM a até 15 km de refletividade de 40 dBZ ou mais no modelo: às 03:30, 98% com e 21% sem; às 05:00, 92% e 24%; às 07:00, 99% e 75%. A área com 40 dBZ ou mais às 07:00 foi de 57 mil km² com e 26 mil km² sem. Os raios são os mesmos que foram assimilados: o teste mostra que a assimilação funciona, não que a previsão acerta. Sem assimilação, a grade maior já forma convecção no norte da Argentina, a partir das 01:30.

## Arquivos

`baixar_dados.py` (ERA5 e GLM), `pseudo_obs.py` (OBS_DOMAIN201), `montar.py` (namelists), `comparar.py` (rodada contra o radar), `ordem_chapeco_wrf_c1_c2.txt`. Os dados ficam em `dados/`, fora do Git.
