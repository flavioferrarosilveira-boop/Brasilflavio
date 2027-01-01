"use strict";
/* Aba Religião: Censo do IBGE, sempre com pessoas de 10 anos ou mais. */
const REL_GRUPO = { catolica: "Católicos", evangelica: "Evangélicos", sem: "Sem religião", espirita: "Espíritas", afro: "Umbanda e candomblé", indigena: "Tradições indígenas", outras: "Outras religiões", naodisse: "Não declararam", naosabe: "Não sabem" };
/* famílias: [título, [[código, nome]], aviso] */
const REL_LISTA = [
  ["Católicas", [["95263", "Apostólica Romana"], ["100430", "Apostólica Brasileira"], ["2803", "Ortodoxa"]]],
  ["Evangélicas", [["121096", "Sem dizer qual igreja"], ["95265", "Pentecostais"], ["95264", "De missão (históricas)"], ["igreja_indigena", "Igrejas evangélicas indígenas"]], "Não compare os dois anos aqui. Em 2022, os entrevistadores não foram orientados a perguntar qual era a igreja, e muita gente ficou só como “evangélica”. Isso pode explicar a queda dos pentecostais. O mesmo problema pode ter aumentado um pouco as “outras religiosidades cristãs”."],
  ["Outras cristãs", [["12891", "Outras religiosidades cristãs"], ["2824", "Testemunhas de Jeová"], ["100423", "Mórmons (Santos dos Últimos Dias)"]]],
  ["Afro-brasileiras", [["2829", "Umbanda"], ["2828", "Candomblé"], ["12883", "Outras afro-brasileiras"]]],
  ["Espíritas e espiritualistas", [["2826", "Espírita"], ["95267", "Espiritualista"]]],
  ["Judaísmo e islamismo", [["100424", "Judaísmo"], ["100426", "Islamismo"]]],
  ["Orientais", [["95269", "Budismo"], ["100428", "Igreja Messiânica Mundial"], ["100429", "Outras novas religiões orientais"], ["95270", "Outras orientais"], ["100425", "Hinduísmo"]]],
  ["Indígenas, ayahuasca e esotéricas", [["95273", "Tradições esotéricas"], ["95274", "Tradições indígenas"], ["ayahuasca", "Ayahuasca (Santo Daime e outras)"]]],
  ["Sem religião", [["12884", "Sem religião, sem outra definição"], ["12885", "Ateus"], ["12886", "Agnósticos"]]],
  ["Outras respostas", [["12888", "Mal definida ou não determinada"], ["12889", "Mais de uma religião"], ["95275", "Outras religiosidades"], ["2837", "Não declararam"], ["12890", "Não sabem"]]]];
const REL_IGREJAS = { 100409: "Assembleia de Deus", 99741: "Batista", 99746: "Congregação Cristã do Brasil", 99745: "Universal do Reino de Deus", 100411: "Evangelho Quadrangular", 100407: "Adventista", 100403: "Luterana", 100404: "Presbiteriana", 100413: "Deus é Amor", 100414: "Maranata", 100405: "Metodista", 100410: "O Brasil para Cristo", 12882: "Comunidade Evangélica", 100412: "Casa da Bênção", 100406: "Congregacional", 100415: "Nova Vida", 99748: "Outras pentecostais", 99743: "Outras de missão", 12881: "Renovada, sem dizer qual" };
let relMet = "catolica", relUf = "";
const relGente = v => v == null ? "–" : v >= 1e6 ? `${nf(v / 1e6, 1)} ${v < 1.95e6 ? "milhão" : "milhões"}` : v >= 1e3 ? `${nf(v / 1e3, v < 9950 ? 1 : 0)} mil` : nf(v, 0);
const relCurto = v => relGente(v).replace(/ milh(ão|ões)/, " mi");
const relPct = (g, k) => g[k] == null ? null : g[k] / g.total * 100;
function religiao() {
  const X = D.religiao, tit = h("h1", {}, "As religiões do Brasil");
  if (!X || !D.estados) return [tit, vazio()];
  const a = X.ano, B = X.brasil[a], A = X.brasil["2010"], p1 = v => valor(v, "%", 1), pc = (g, k) => p1(relPct(g, k)), anos = Object.keys(X.brasil).sort(), T = X.detalhe;
  /* 2022 em detalhe: o que o IBGE publica vem dele; o resto, da reportagem */
  const d22 = T && { ...T.pessoas, 95263: B.catolica, 2826: B.espirita, 95274: B.indigena, 2837: B.naodisse, 12890: B.naosabe, 121096: T.partes[121096] / 100 * B.total, 12884: B.sem - T.pessoas[12885] - T.pessoas[12886] };
  const d10 = X.detalhe2010, sobra = T && B.outras - ["100430", "2803", "12891", "2824", "100423", "95267", "100424", "100425", "95269", "100426", "95273", "ayahuasca", "12889"].reduce((s, k) => s + T.pessoas[k], 0);
  const kpi = k => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, `${REL_GRUPO[k]}, ${a}`), h("span", { class: "num" }, pc(B, k)), h("span", { class: "fraco peq" }, `${relGente(B[k])}. Eram ${pc(A, k)} em 2010`));
  const E = { metricas: {}, ufs: {} };
  for (const k of ["catolica", "evangelica", "sem", "espirita", "afro", "indigena", "outras"]) E.metricas[k] = { nome: REL_GRUPO[k], unidade: "%", casas: 1, alto: "Onde a parte é maior" };
  for (const [k, u] of Object.entries(D.estados.ufs)) E.ufs[k] = { nome: u.nome, x: X.uf[k], m: Object.fromEntries(Object.keys(E.metricas).map(q => [q, [X.uf[k] ? relPct(X.uf[k], q) : null, null]])) };
  const us = Object.entries(E.ufs).filter(([, u]) => u.x), u = E.ufs[relUf], escolhe = k => { relUf = k; desenhar(false); }, topo = k => us.reduce((m, q) => q[1].m[k][0] > m[1].m[k][0] ? q : m)[1];
  const mais = us.filter(([, q]) => q.x.evangelica > q.x.catolica).map(([, q]) => q.nome).sort(), c = topo("catolica"), e = topo("evangelica"), s = topo("sem");
  const quadro = (titulo, q) => h("section", { class: "cartao" }, h("h3", {}, titulo), tabela(["", "Católicos", "Evangélicos", "Sem religião"], Object.entries(q).map(([n, g]) => [n[0].toUpperCase() + n.slice(1), pc(g, "catolica"), pc(g, "evangelica"), pc(g, "sem")]), "estreita"));
  const idades = Object.keys(X.idade), cor = { catolica: "var(--s1)", evangelica: "var(--s2)", sem: "var(--s3)" };
  return [tit,
    h("p", {}, `No Censo de ${a}, ${pc(B, "catolica")} dos brasileiros se disseram católicos e ${pc(B, "evangelica")}, evangélicos. Outros ${pc(B, "sem")} não têm religião.`),
    h("p", { class: "fraco peq" }, `São pessoas de 10 anos ou mais, porque o IBGE só fez a pergunta a elas em ${a}. Os anos anteriores estão na mesma idade, para a comparação ser justa.`),
    irPara([["rel-todas", "Todas as religiões"], ["rel-estados", "Nos estados"], ["rel-quem", "Quem segue cada uma"]]),
    h("div", { class: "grade kpi" }, ["catolica", "evangelica", "sem", "afro"].map(kpi)),
    h("div", { class: "grade dois", style: "margin-top:16px" },
      h("section", { class: "cartao" }, h("h3", {}, "Como mudou desde 2000"), h("p", { class: "fraco peq" }, "Parte da população de 10 anos ou mais."), linhas({ titulo: "Religião no Brasil", rotulos: anos, rotuloLongo: q => "Censo de " + q, tickX: q => q, zero: true, altura: 280, fmt: p1, series: ["catolica", "evangelica", "sem"].map(k => ({ nome: REL_GRUPO[k], cor: cor[k], valores: anos.map(q => relPct(X.brasil[q], k)) })) }),
        h("p", { class: "fraco peq" }, `Em 1991, contando também as crianças, os católicos eram ${pc(X.todas1991, "catolica")} e os evangélicos, ${pc(X.todas1991, "evangelica")}.`)),
      h("section", { class: "cartao" }, h("h3", {}, `O Brasil em ${a}`), h("p", { class: "fraco peq" }, "Os grupos publicados pelo IBGE."), barras({ titulo: "Religião", corResto: "var(--s1)", fmt: p1, itens: Object.keys(REL_GRUPO).filter(k => B[k] != null).map(k => ({ nome: REL_GRUPO[k], valor: relPct(B, k), extra: relGente(B[k]) })).sort((x, y) => y.valor - x.valor) }))),
    h("h2", { id: "rel-todas" }, "Todas as religiões"),
    h("p", {}, `Quantas pessoas seguem cada uma, em ${a} e em 2010. “Mi” é milhão. O traço mostra que o número não foi publicado.`),
    h("div", { class: "grade dois" }, REL_LISTA.map(([nome, itens, aviso]) => h("section", { class: "cartao" }, h("h3", {}, nome), tabela(["", String(a), "2010"], itens.map(([k, n]) => [n, relCurto(d22?.[k]), relCurto(d10[k])]), "estreita"), aviso && h("p", { class: "fraco peq", style: "margin-top:12px" }, aviso)))),
    sobra > 0 && h("p", { class: "fraco peq", style: "margin-top:16px" }, `Em ${a}, cerca de ${relGente(sobra)} pessoas estão em religiões menores sem número separado, como a Messiânica e outras orientais, a Legião da Boa Vontade e as respostas mal definidas.`),
    h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "As igrejas evangélicas, uma a uma, em 2010"), h("p", { class: "fraco peq" }, `É o último número por igreja. O IBGE decidiu não publicar o de ${a}, por causa das respostas genéricas. Outros ${relGente(d10[121096])} não disseram a igreja.`),
      barras({ titulo: "Igrejas evangélicas em 2010", corResto: "var(--s2)", fmt: relGente, itens: Object.entries(REL_IGREJAS).map(([k, n]) => ({ nome: n, valor: d10[k] })).sort((x, y) => y.valor - x.valor) })),
    h("h2", { id: "rel-estados" }, "Nos estados"),
    h("p", {}, `${c.nome} tem a maior parte de católicos (${p1(c.m.catolica[0])}). ${e.nome} tem a maior parte de evangélicos (${p1(e.m.evangelica[0])}), e ${s.nome}, a de pessoas sem religião (${p1(s.m.sem[0])}).` + (mais.length ? ` Os evangélicos já são mais que os católicos em ${mais.length} ${mais.length > 1 ? "estados" : "estado"}: ${mais.join(", ").replace(/, ([^,]*)$/, " e $1")}.` : "")),
    h("div", { class: "filtros" }, seletor("Religião no mapa", Object.entries(E.metricas).map(([k, q]) => [k, q.nome]), relMet, v => { relMet = v; desenhar(false); }), seletor("Estado", us.map(([k, q]) => [k, q.nome]).sort((x, y) => x[1].localeCompare(y[1])), relUf, escolhe)),
    h("section", { class: "cartao" }, h("h3", {}, `${REL_GRUPO[relMet]}, ${a}`), h("p", { class: "fraco peq" }, `Parte da população de cada estado. No país: ${pc(B, relMet)}. Toque em um estado para ver o detalhe.`), D.mapa ? mapaBrasil(relMet, relUf, escolhe, E) : null),
    so(u, "Escolha um estado para ver as religiões dele.", () => [h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, `As religiões em ${u.nome}`), h("p", { class: "fraco peq" }, `Em 2010, os católicos eram ${pc(X.uf2010[relUf], "catolica")}, os evangélicos, ${pc(X.uf2010[relUf], "evangelica")}, e os sem religião, ${pc(X.uf2010[relUf], "sem")}.`),
      barras({ titulo: "Religião em " + u.nome, corResto: "var(--s1)", fmt: p1, itens: Object.keys(REL_GRUPO).filter(k => u.x[k] != null).map(k => ({ nome: REL_GRUPO[k], valor: relPct(u.x, k), extra: relGente(u.x[k]) })).sort((x, y) => y.valor - x.valor) }))]),
    h("h2", { id: "rel-quem" }, "Quem segue cada uma"),
    h("p", {}, `Entre quem tem 80 anos ou mais, ${pc(X.idade["80 ou mais"], "catolica")} são católicos. Entre os jovens de 20 a 24, são ${pc(X.idade["20 a 24"], "catolica")}, e ${pc(X.idade["20 a 24"], "sem")} não têm religião.`),
    h("div", { class: "grade dois" },
      h("section", { class: "cartao" }, h("h3", {}, "Por idade"), linhas({ titulo: "Religião por idade", rotulos: idades, rotuloLongo: q => q + " anos", tickX: q => idades.indexOf(q) % 3 === 0 ? q : "", zero: true, altura: 280, fmt: p1, series: ["catolica", "evangelica", "sem"].map(k => ({ nome: REL_GRUPO[k], cor: cor[k], valores: idades.map(q => relPct(X.idade[q], k)) })) })),
      quadro("Por sexo e por cor ou raça", { ...X.sexo, ...X.cor })),
    h("div", { style: "margin-top:16px" }, quadro("Por estudo, a partir de 25 anos", X.estudo)),
    h("h2", {}, "De onde vêm os números"),
    h("p", {}, `O Censo vai às casas de todo o país, mais ou menos a cada dez anos. A religião é perguntada a uma parte delas, e o IBGE calcula o total. Por isso estes números só mudam no próximo Censo.`),
    T && h("p", {}, "Para 2022, o IBGE publica só os grupos grandes. Os números de cada religião menor, como budistas, judeus e ateus, são arredondados e saíram em reportagem da Folha de S.Paulo, feita com os dados detalhados do IBGE."),
    divFonte(["IBGE, Censo 2022", "https://sidra.ibge.gov.br/tabela/9537"], ["IBGE, Censo 2010", "https://sidra.ibge.gov.br/tabela/1206"], ["IBGE, Censo 2000", "https://sidra.ibge.gov.br/tabela/2103"], ...(T ? [["Folhapress, no Jornal de Brasília", T.fonte]] : []))];
}
