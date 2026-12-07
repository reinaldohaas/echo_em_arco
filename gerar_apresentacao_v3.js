// Apresentação v3 do evento de Chapecó, com roteiro para a voz clonada no vlab.
//   node gerar_apresentacao_v3.js
// Gera echo_em_arco_v3.pptx e roteiro-echo_em_arco_v3.json. O vlab sobrepõe a legenda no fim de cada slide,
// por isso o conteúdo termina em y = 6,3".
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const NOME = "echo_em_arco_v3";
const COR = { fundo: "0B1220", painel: "16233A", texto: "F1F5F9", suave: "A9B8CC", ambar: "FBBF24", ciano: "3ECBE8", coral: "FF6B5B", verde: "4ADE80" };
const F = { z: "radar/figuras/video/campo_Z.png", cc: "radar/figuras/video/campo_CC.png", v: "radar/figuras/video/campo_V.png" };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Microexplosão ou tornado em Chapecó?";
pres.author = "Reinaldo Haas";
pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
pres.defineSlideMaster({
  title: "CONTEUDO",
  background: { color: COR.fundo },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.25, w: 12.33, h: 0.85, fontFace: "Arial", fontSize: 32, bold: true, color: COR.texto, align: "left", valign: "middle", margin: 0 }, text: "" } }],
});

function encaixar(arq, wPx, hPx, x, y, w, h) {
  const e = Math.min(w / wPx, h / hPx);
  const iw = wPx * e, ih = hPx * e;
  return { path: arq, x: x + (w - iw) / 2, y: y + (h - ih) / 2, w: iw, h: ih };
}
function texto(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, fontFace: "Arial", color: COR.texto, margin: 0 }, o)); }
function cartao(s, x, y, w, h, cor) { s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.1, fill: { color: cor || COR.painel }, line: { color: cor || COR.painel } }); }
function fonte(s, t) { texto(s, t, { x: 0.5, y: 6.02, w: 12.33, h: 0.3, fontSize: 11, color: COR.suave }); }
function numero(s, x, y, w, valor, rotulo, cor, tam) {
  cartao(s, x, y, w, 1.55);
  texto(s, valor, { x: x + 0.2, y: y + 0.12, w: w - 0.4, h: 0.75, fontSize: tam || 36, bold: true, color: cor });
  texto(s, rotulo, { x: x + 0.2, y: y + 0.85, w: w - 0.4, h: 0.6, fontSize: 14, color: COR.texto });
}
const FALAS = [];
function novo(titulo, fala) {
  const s = pres.addSlide({ masterName: "CONTEUDO" });
  s.addText(titulo, { placeholder: "title" });
  s.addNotes(fala);
  FALAS.push(fala);
  return s;
}

// 1
let s = novo("Microexplosão ou tornado em Chapecó?",
  "Em quatro de novembro de dois mil e vinte e seis, ventos fortes destruíram hangares e telhados em Chapecó. A Defesa Civil confirmou tornado. Esta apresentação examina vinte e oito aspectos do evento, com dados brutos do radar, satélite, vídeos e literatura. A conclusão antecipada é esta: a microexplosão é a hipótese principal, mas o caso não está fechado.");
s.addImage(encaixar("assets/jornais/reportagem_05_siFvd4jKE3s.jpg", 1280, 720, 0.5, 1.25, 7.6, 4.6));
texto(s, "04/11/2026, 10:30 local", { x: 8.5, y: 1.3, w: 4.33, h: 0.4, fontSize: 18, color: COR.ambar, bold: true });
texto(s, [{ text: "28", options: { fontSize: 72, bold: true, color: COR.ciano, breakLine: true } }, { text: "aspectos analisados", options: { fontSize: 18, color: COR.texto } }], { x: 8.5, y: 1.85, w: 4.33, h: 1.7 });
texto(s, "Hipótese principal: microexplosão. O caso não está fechado.", { x: 8.5, y: 3.85, w: 4.33, h: 1.4, fontSize: 22, bold: true });
fonte(s, "Imagem: reprodução de reportagem em vídeo. Horários locais (UTC−3).");

// 2
s = novo("Cinco hipóteses, com requisitos claros",
  "São cinco hipóteses. T é o tornado supercelular. S é o tornado de linha, dentro de um sistema convectivo quase linear, como a linha de instabilidade ou o eco em arco. M é a explosão descendente, ou microexplosão. As duas últimas são condicionais: T M só ocorre se houver supercélula e microexplosão, e S M, se houver microexplosão e tornado de linha. Um misto nunca é mais provável que o menos provável dos seus requisitos.");
[["T", "Tornado supercelular", "Exige supercélula e tornado", COR.coral], ["S", "Tornado de QLCS", "Exige vórtice na superfície dentro da linha, sem supercélula", COR.ambar], ["M", "Explosão descendente", "Ar descendente que diverge no solo; microexplosão se < 4 km", COR.ciano]].forEach((h, i) => {
  const x = 0.5 + i * 4.17;
  cartao(s, x, 1.35, 3.99, 2.3);
  texto(s, h[0], { x: x + 0.25, y: 1.45, w: 1, h: 0.8, fontSize: 44, bold: true, color: h[3] });
  texto(s, h[1], { x: x + 0.25, y: 2.25, w: 3.5, h: 0.4, fontSize: 18, bold: true });
  texto(s, h[2], { x: x + 0.25, y: 2.68, w: 3.5, h: 0.85, fontSize: 15, color: COR.suave });
});
[["TM", "Só se houver supercélula e microexplosão"], ["SM", "Só se houver microexplosão e tornado de QLCS"]].forEach((h, i) => {
  const x = 0.5 + i * 6.25;
  cartao(s, x, 3.9, 6.08, 1.3);
  texto(s, h[0], { x: x + 0.25, y: 4.05, w: 1.3, h: 1, fontSize: 36, bold: true, color: COR.verde, valign: "middle" });
  texto(s, h[1], { x: x + 1.55, y: 4.05, w: 4.3, h: 1, fontSize: 18, valign: "middle" });
});
fonte(s, "QLCS: sistema convectivo quase linear (linha de instabilidade ou eco em arco). Siglas deste trabalho; termos da literatura: Trapp et al. (2005), Fujita.");

// 3
s = novo("O radar mostra uma linha em arco",
  "O radar mostra uma linha em arco cruzando o oeste catarinense. O topo de quarenta decibéis zê desenha esse arco, sobretudo às dez e cinquenta e quatro. Perto de Chapecó, o radar não alcança toda a coluna: a elevação máxima limita a altura medida. Por isso, a queda aparente do topo sobre o aeroporto não permite afirmar colapso.");
s.addImage(encaixar("satelite/figuras/echotop_painel.png", 2210, 1300, 0.5, 1.15, 8.0, 4.8));
cartao(s, 8.8, 1.3, 4.03, 4.5);
texto(s, "Echo Top de 40 dBZ", { x: 9.05, y: 1.45, w: 3.55, h: 0.4, fontSize: 18, bold: true, color: COR.ciano });
texto(s, [{ text: "Arco nítido às 10:54", options: { bullet: true, breakLine: true } }, { text: "Máximos de 12,1 a 15,0 km, a 40–130 km do radar", options: { bullet: true, breakLine: true } }, { text: "Perto do aeroporto, o radar só alcança cerca de 4,4 a 5,7 km", options: { bullet: true, breakLine: true } }, { text: "Colapso não pode ser afirmado", options: { bullet: true, bold: true } }], { x: 9.05, y: 1.95, w: 3.55, h: 3.7, fontSize: 16, paraSpaceAfter: 10, valign: "top" });
fonte(s, "Radar de Chapecó (SDC/SC) e GOES-19, canal 13.");

// 4
s = novo("Às 10:30, um núcleo anômalo sobre o aeroporto",
  "Às dez e meia, um núcleo compacto passou exatamente sobre o aeroporto, com refletividade de até sessenta e cinco decibéis zê. A correlação copolar cai para cerca de zero vírgula sete, e a refletividade diferencial fica perto de zero. É o único núcleo intenso assim até sessenta quilômetros. Isso é compatível com detritos ou com granizo em fusão. Detritos não são argumento contra microexplosão, pois vento linear forte também pode erguê-los.");
s.addImage(encaixar(F.z, 1650, 870, 0.5, 1.2, 4.75, 2.55));
s.addImage(encaixar(F.cc, 1650, 870, 0.5, 3.8, 4.75, 2.2));
numero(s, 5.6, 1.25, 3.5, "65,5 dBZ", "Refletividade máxima", COR.coral);
numero(s, 9.33, 1.25, 3.5, "CC ≈ 0,7", "Correlação copolar no núcleo", COR.ambar);
cartao(s, 5.6, 3.05, 7.23, 2.8);
texto(s, "Granizo em fusão ou detritos", { x: 5.85, y: 3.2, w: 6.7, h: 0.45, fontSize: 20, bold: true, color: COR.ciano });
texto(s, [{ text: "Único núcleo assim entre 45 com Z ≥ 55 dBZ", options: { bullet: true, breakLine: true } }, { text: "Detritos não provam tornado", options: { bullet: true, breakLine: true } }, { text: "Detritos não são argumento contra microexplosão: vento linear forte também pode erguê-los", options: { bullet: true, bold: true } }], { x: 5.85, y: 3.7, w: 6.75, h: 2.0, fontSize: 16, paraSpaceAfter: 8, valign: "top" });
fonte(s, "Elevação de 0,5°, feixe a cerca de 280 m do solo. A estrela marca o aeroporto.");

// 5
s = novo("O vento aumenta com a altura; o salto é ambíguo",
  "Atrás da linha, o vento aumenta com a altura, o que é compatível com um jato traseiro elevado. Esse jato pode alimentar rajadas em linha reta e também mesovórtices. Às dez e meia, há um salto de vento localizado até cerca de setecentos metros acima do radar. Ele não se mantém seis minutos antes nem depois. Um único radar não separa rotação de cisalhamento, então esse sinal continua ambíguo.");
s.addImage(encaixar(F.v, 1650, 870, 0.5, 1.2, 7.4, 4.75));
numero(s, 8.2, 1.25, 4.63, "27 → 40 m/s", "Vento ajustado atrás da linha, de 0,2 para 1,2 km", COR.ciano);
numero(s, 8.2, 3.0, 4.63, "≈ 0,7 km", "Altura do salto localizado, às 10:30", COR.ambar);
texto(s, "Radar único não separa rotação de cisalhamento.", { x: 8.2, y: 4.8, w: 4.63, h: 0.95, fontSize: 18, bold: true });
fonte(s, "Velocidade corrigida do aliasing. Só a componente radial é observada.");

// 6
s = novo("Sem supercélula, gancho nem BWER evidentes",
  "Uma supercélula clássica teria eco em gancho e região de eco fraco limitado, o BWER. Procuramos os dois nos volumes de dez às onze horas. Encontramos um único candidato a BWER, de um quilômetro quadrado, fora da trilha, e nenhum gancho evidente. Não há supercélula isolada: o núcleo está dentro da linha. Esse é o argumento mais forte contra tornado supercelular, com a ressalva de que o teste não alcança a coluna sobre o aeroporto.");
s.addImage(encaixar("radar/figuras/gancho_baixos_niveis.png", 2205, 945, 0.5, 1.2, 12.33, 3.3));
[["BWER", "1 candidato em 11 volumes: 1 km², a 16 km da trilha", COR.coral], ["Eco em gancho", "Nenhum evidente, de 10:12 a 10:36", COR.ambar], ["Supercélula", "Núcleo dentro da linha em arco", COR.ciano]].forEach((h, i) => {
  const x = 0.5 + i * 4.17;
  cartao(s, x, 4.62, 3.99, 1.3);
  texto(s, h[0], { x: x + 0.2, y: 4.7, w: 3.6, h: 0.4, fontSize: 18, bold: true, color: h[2] });
  texto(s, h[1], { x: x + 0.2, y: 5.12, w: 3.6, h: 0.7, fontSize: 14 });
});
fonte(s, "Figura em UTC (10:30 local = 13:30 UTC). Critério simples para BWER e exame visual do gancho; o teste não alcança a coluna sobre o aeroporto.");

// 7
s = novo("Granizo pequeno derretia entre 3 e 4 km",
  "Havia granizo? O radar mostra gelo denso, provavelmente granizo pequeno ou graupel, entre quatro e oito quilômetros de altura antes da passagem. Ele derretia entre três e quatro quilômetros, onde a refletividade diferencial aumenta. Perto do solo, a partir das dez e meia, aparece chuva misturada com gelo parcialmente derretido. O índice MESH, de oito a quinze milímetros, indica granizo pequeno: granizo grande continua sem apoio. A fusão desse gelo resfria o ar e pode reforçar a corrente descendente.");
s.addImage(encaixar("radar/figuras/granizo_fusao.png", 2070, 713, 0.5, 1.2, 9.0, 3.1));
numero(s, 9.75, 1.2, 3.08, "3,0–4,1 km", "Fusão, pela banda brilhante", COR.ciano, 26);
numero(s, 9.75, 2.95, 3.08, "6,5–14,1 mm", "MESH perto da trilha", COR.ambar, 26);
cartao(s, 0.5, 4.6, 12.33, 1.3);
texto(s, [{ text: "Acima da fusão: gelo denso a 4–8 km, ZDR ≈ 0, de 10:06 a 10:24", options: { bullet: true, breakLine: true } }, { text: "Perto do solo: chuva com gelo parcialmente derretido a partir das 10:30", options: { bullet: true, breakLine: true } }, { text: "Granizo grande sem apoio; a fusão pode reforçar a descida (inferência)", options: { bullet: true, bold: true } }], { x: 0.75, y: 4.67, w: 11.9, h: 1.18, fontSize: 15, paraSpaceAfter: 2, valign: "middle" });
fonte(s, "Alturas acima do radar; horários locais na figura. Limiares simples, não um classificador validado; MESH com isotermas assumidas.");

// 8
s = novo("Trilha quase reta para leste, a 40 m/s",
  "O núcleo avançou para leste a cerca de quarenta metros por segundo, quase em linha reta, entre dez e meia e dez e trinta e seis. Os bairros citados pela Defesa Civil ficam ao longo dessa trilha. Uma reportagem cita outro sentido, de nordeste para sudoeste, e falta o mapa oficial. Trilha reta descreve o deslocamento, não o padrão do vento.");
s.addImage(encaixar("radar/figuras/mapa_danos_trilha.png", 2185, 1012, 0.5, 1.2, 9.2, 4.3));
numero(s, 9.9, 1.25, 2.93, "13 km", "Em 6 min, medidos pelo radar", COR.ciano);
cartao(s, 9.9, 3.0, 2.93, 2.8);
texto(s, "Trilha reta não indica vento em linha reta. Falta o mapa oficial.", { x: 10.1, y: 3.15, w: 2.55, h: 2.5, fontSize: 18, bold: true, valign: "top" });
fonte(s, "Figura em UTC (10:30 local = 13:30 UTC). Bairros indicam área aproximada, não a faixa de dano. Geometria: © colaboradores do OpenStreetMap.");

// 8b
s = novo("A faixa do temporal vista do espaço",
  "As imagens do satélite Sentinel-2 mostram o rastro. Comparando vinte de outubro com doze de novembro, aparece uma faixa de queda de vegetação logo ao norte da trilha do radar, com cerca de seiscentos metros de largura, por pelo menos seis quilômetros a oeste do aeroporto. Nos mesmos meses de 2024 e 2025 essa faixa não existe: ela é do temporal. Dentro dela o dano aparece talhão por talhão, mas os limites da faixa cortam os talhões. A causa pode ser vento ou granizo, e o satélite não separa os dois. Se for vento, um tornado com essa largura seria, em geral, forte, e exigiria a supercélula que o radar não mostra. A faixa entra com peso fraco a favor do vento da linha em arco. Só a direção de queda das árvores decide.");
s.addImage(encaixar("assets/sentinel2/falsa_antes.jpg", 2150, 600, 0.5, 1.2, 8.6, 2.4));
s.addImage(encaixar("assets/sentinel2/falsa_depois.jpg", 2150, 600, 0.5, 3.65, 8.6, 2.4));
texto(s, "20/10 (antes)", { x: 0.6, y: 1.25, w: 2.2, h: 0.35, fontSize: 14, bold: true, color: COR.texto, fill: { color: COR.fundo } });
texto(s, "12/11 (depois)", { x: 0.6, y: 3.7, w: 2.2, h: 0.35, fontSize: 14, bold: true, color: COR.texto, fill: { color: COR.fundo } });
numero(s, 9.35, 1.2, 3.48, "0,75–1 km", "Largura da faixa, por pelo menos 6 km; ausente em 2024 e 2025", COR.ciano, 30);
numero(s, 9.35, 2.9, 3.48, "6,5×", "Perda de NDVI na faixa × fora dela; vento ou granizo", COR.ambar, 26);
texto(s, "Falsa-cor: vegetação em vermelho. Copernicus Sentinel-2 (ESA). NDVI ≥ 0,80 no PlanetScope de 27/10 inclui lavoura densa.", { x: 9.35, y: 4.6, w: 3.48, h: 1.4, fontSize: 12, color: COR.suave, valign: "top" });

// 9
s = novo("Taxa de base: vento severo é mais relatado",
  "A literatura ajuda a pesar as hipóteses. Em sistemas lineares nos Estados Unidos, há cerca de quinze relatos de vento severo para cada relato de tornado. Nos eventos mais fortes, essa razão cai para cerca de dois para um. São relatos, não contagem de microexplosões, e não há climatologia comparável para o Brasil. Por isso, a taxa de base fica fora da contagem.");
numero(s, 0.5, 1.4, 6.08, "~15 para 1", "Relatos de vento severo por relato de tornado", COR.ciano);
numero(s, 6.75, 1.4, 6.08, "~2 para 1", "Vento significativo por tornado EF1 ou mais", COR.ambar);
cartao(s, 0.5, 3.25, 12.33, 2.55);
texto(s, [{ text: "Conta relatos, não microexplosões; inclui macroexplosões e jato traseiro", options: { bullet: true, breakLine: true } }, { text: "Dados dos EUA, 1996–2017; sem climatologia comparável para o Brasil", options: { bullet: true, breakLine: true } }, { text: "Probabilidade prévia, fora da contagem", options: { bullet: true, bold: true } }], { x: 0.8, y: 3.45, w: 11.7, h: 2.15, fontSize: 20, paraSpaceAfter: 10, valign: "top" });
fonte(s, "Ashley et al. (2019), tabela 2. Wakimoto (2001), indicado pelo autor para a ordem de grandeza, ainda a conferir.");

// 10
s = novo("A contagem: M à frente, T sem apoio",
  "Contando as evidências, o tornado supercelular tem zero a favor e nove contra. O misto com supercélula também depende de um requisito sem apoio. A microexplosão tem doze a favor e nenhum contra; o misto com tornado de linha tem doze a favor e um contra. A faixa do satélite, que só existe em 2026, pesa de leve contra os tornados e a favor do vento descendente. A contagem não é probabilidade: os pesos são julgamento, e vários itens não são independentes. As classificações de S, T M e S M ainda são preliminares.");
const cab = (t) => ({ text: t, options: { bold: true, color: COR.fundo, fill: { color: COR.ciano }, fontSize: 16, align: "left" } });
const cel = (t, c, b) => ({ text: t, options: { color: c || COR.texto, bold: !!b, fill: { color: COR.painel }, fontSize: 16 } });
s.addTable([
  [cab("Hipótese"), cab("A favor"), cab("Contra")],
  [cel("M: microexplosão", COR.texto, true), cel("12 (3 médios, 9 fracos)", COR.verde, true), cel("0", COR.verde, true)],
  [cel("SM: microexplosão e tornado de QLCS", COR.texto, true), cel("12 (3 médios, 9 fracos)", COR.verde), cel("1 (fraco)")],
  [cel("S: tornado de QLCS", COR.texto, true), cel("5 (fracos)"), cel("5 (1 médio, 4 fracos)")],
  [cel("TM: supercélula e microexplosão", COR.texto, true), cel("7 (3 médios, 4 fracos)"), cel("5 (2 fortes, 3 fracos)", COR.coral)],
  [cel("T: tornado supercelular", COR.texto, true), cel("0", COR.coral, true), cel("9 (1 forte, 1 médio, 7 fracos)", COR.coral, true)],
], { x: 0.5, y: 1.3, w: 12.33, colW: [5.33, 3.5, 3.5], rowH: 0.56, border: { type: "solid", color: COR.fundo, pt: 2 }, fontFace: "Arial", valign: "middle" });
texto(s, "Pesos são julgamento; a contagem não é probabilidade e vários itens não são independentes.", { x: 0.5, y: 4.95, w: 12.33, h: 0.8, fontSize: 18, bold: true });
fonte(s, "Dos 28 aspectos, 17 entram nesta contagem. S, TM e SM: classificação preliminar, a confirmar pelo autor.");

// 11
s = novo("O que falta para encerrar o caso",
  "O que separa microexplosão pura de microexplosão com tornado? Faltam três dados: a direção de queda das árvores e estruturas, o vento no aeroporto durante a passagem e o perfil de temperatura potencial equivalente. Até lá, a microexplosão é a hipótese principal, e o tornado de linha não está descartado. Isto é ciência, não veredito: o código e os resultados estão no GitHub, para qualquer pessoa usar e refutar.");
[["1", "Direção de queda", "Árvores e estruturas, georreferenciadas ao longo da trilha", COR.ambar], ["2", "Vento no aeroporto", "Série de vento e pressão durante a passagem", COR.ciano], ["3", "Perfil de θe", "Sondagem ou reanálise do dia", COR.verde]].forEach((h, i) => {
  const x = 0.5 + i * 4.17;
  cartao(s, x, 1.35, 3.99, 2.55);
  texto(s, h[0], { x: x + 0.25, y: 1.45, w: 1, h: 0.75, fontSize: 40, bold: true, color: h[3] });
  texto(s, h[1], { x: x + 0.25, y: 2.25, w: 3.5, h: 0.4, fontSize: 20, bold: true });
  texto(s, h[2], { x: x + 0.25, y: 2.72, w: 3.5, h: 1.0, fontSize: 15, color: COR.suave });
});
texto(s, "Isto é ciência, não veredito.", { x: 0.5, y: 4.2, w: 12.33, h: 0.7, fontSize: 32, bold: true, color: COR.ambar });
texto(s, "Código e resultados: github.com/reinaldohaas/echo_em_arco", { x: 0.5, y: 4.95, w: 12.33, h: 0.5, fontSize: 18 });
fonte(s, "Prof. Reinaldo Haas, UFSC. Narração com voz clonada por computador.");

const roteiro = FALAS.map((fala, i) => ({ slide: i + 1, imagem: `slide_${String(i + 1).padStart(3, "0")}.png`, texto_fala: fala, texto_original: fala, texto_exibicao: fala }));
fs.writeFileSync(`roteiro-${NOME}.json`, JSON.stringify(roteiro, null, 1), "utf8");
pres.writeFile({ fileName: `${NOME}.pptx` }).then(() => console.log(`${NOME}.pptx com ${FALAS.length} slides, ${FALAS.join(" ").split(/\s+/).length} palavras`));
