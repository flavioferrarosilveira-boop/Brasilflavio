"use strict";
/* Aba Cesta básica: Dieese nas 27 capitais, comparada com o salário mínimo, e o custo da comida em outros países. */
let cestaUf = "", dietaMed = "ppc";
const CAPITAL = { AC: "Rio Branco", AL: "Maceió", AP: "Macapá", AM: "Manaus", BA: "Salvador", CE: "Fortaleza", DF: "Brasília", ES: "Vitória", GO: "Goiânia", MA: "São Luís", MG: "Belo Horizonte", MS: "Campo Grande", MT: "Cuiabá", PA: "Belém", PB: "João Pessoa", PE: "Recife", PI: "Teresina", PR: "Curitiba", RJ: "Rio de Janeiro", RN: "Natal", RO: "Porto Velho", RR: "Boa Vista", RS: "Porto Alegre", SC: "Florianópolis", SE: "Aracaju", SP: "São Paulo", TO: "Palmas" };
/* horas do mês usadas para achar o valor da hora do mínimo (o Decreto 13.219/2026 muda a conta em 2027) */
const horasMes = m => m < "2027-01" ? 220 : m < "2028-01" ? 210 : 200;
/* cor do mapa: parte do salário mínimo líquido que a cesta leva */
const cestaFaixa = p => p < 50 ? 3 : p < 60 ? 2 : 1;
const media12 = l => l.every(x => x) && l.length === 12 ? l.reduce((s, x) => s + x, 0) / 12 : null;
function cestaBloco(soFrase) {
  const C = D.vida?.cesta, mn = D.moeda?.series.minimo.pontos; if (!C || !mn || !D.estados) return null;
  const us = Object.keys(C), nm = u => D.estados.ufs[u].nome, meses = [...new Set(us.flatMap(u => Object.keys(C[u])))].sort().filter(m => mn[m]), fim = meses.filter(m => us.every(u => C[u][m])).at(-1); if (!fim) return null;
  /* o desconto do INSS de quem ganha um mínimo era de 8% até fevereiro de 2020 e hoje é de 7,5% */
  const liq = m => mn[m] * (m < "2020-03" ? .92 : .925), media = (l, m) => { const v = l.map(u => C[u][m]); return v.every(x => x) ? v.reduce((s, x) => s + x, 0) / v.length : null; }, pct = (v, m) => v / liq(m) * 100;
  /* na linha do Brasil só entram as capitais pesquisadas o tempo todo, para a média não mudar quando entra cidade nova */
  const fixas = us.filter(u => meses.filter(m => !C[u][m]).length <= 1), li = meses.filter(m => m <= fim), ant = mesesAntes(fim, 12), a = media(us, fim), b = media(us, ant), o = [...us].sort((x, y) => C[y][fim] - C[x][fim]), nec = D.vida.necessario || {}, un = ult(nec);
  const cidade = CAPITAL[cestaUf], v = C[cestaUf]?.[fim], va = C[cestaUf]?.[ant], p1 = x => valor(x, "%", 1), lu = li.map(m => C[cestaUf]?.[m] ?? null), faltas = lu.filter(x => x == null).length;
  const frase = `Em ${perIbge(fim.replace("-", ""), "M")}, a cesta básica custou em média ${valor(a, "R$", 2)} nas 27 capitais. Ela levou ${p1(pct(a, fim))} do salário mínimo, já descontado o INSS.` + (b ? ` Um ano antes, levava ${p1(pct(b, ant))}.` : "");
  if (soFrase) return frase;
  const ano12 = meses.filter(m => m > ant && m <= fim), med = u => media12(ano12.map(m => C[u][m])), R = x => valor(x, "R$", 2), escolhe = u => { cestaUf = u; desenhar(false); }, conta = f => us.filter(u => cestaFaixa(pct(C[u][fim], fim)) === f).length;
  const mapa = D.mapa && h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Mapa: quanto a cesta leva do salário mínimo"), h("p", { class: "fraco peq" }, `${mesAno(fim)}. Verde é bom: menos de 50% do salário. Amarelo é normal: de 50% a menos de 60%. Vermelho é ruim: 60% ou mais.`),
    h("p", {}, `São ${conta(3)} estados no verde, ${conta(2)} no amarelo e ${conta(1)} no vermelho.`),
    mapaBrasil("cesta", cestaUf, escolhe, { metricas: { cesta: { nome: "Cesta básica no salário mínimo", unidade: "%", casas: 1, bom: -1, alto: "Onde pesa mais", faixas: cestaFaixa, cores: { 1: ["#c42f30", "#fff", "Ruim"], 2: ["#f2c200", "#0b0b0b", "Normal"], 3: ["#0a7f1c", "#fff", "Bom"] } } }, ufs: Object.fromEntries(us.map(u => [u, { nome: nm(u), m: { cesta: [pct(C[u][fim], fim)] } }])) }),
    h("p", { style: "margin-top:12px" }, cestaUf ? `${nm(cestaUf)}: a cesta custa ${R(v)}, ou ${p1(pct(v, fim))} do salário mínimo. A média dos últimos 12 meses é ${R(med(cestaUf))}.` : "Toque em um estado para ver o preço dele."),
    h("details", { open: "", style: "margin-top:12px" }, h("summary", {}, "Preço, média de 12 meses e variação dos 27 estados"), tabela(["Estado", mesAno(fim), "Média 12 meses", "Do mínimo", "Em um ano"], o.map(u => [nm(u), valor(C[u][fim], "R$", 0), med(u) ? valor(med(u), "R$", 0) : "–", p1(pct(C[u][fim], fim)), C[u][ant] ? pctS(muda(C[u][fim], C[u][ant])) : "–"]), "estreita")),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Os limites de 50% e 60% foram definidos por este painel, não pelo Dieese. São fixos, para o mapa mostrar melhora ou piora com o tempo. O salário é o mínimo nacional, já sem o INSS."));
  return [h("p", {}, frase),
    h("div", { class: "grade kpi" }, cartaz("Média das capitais", valor(a, "R$", 2), b ? `${pctS(muda(a, b))} em um ano, com a inflação` : null), cartaz("Mais cara", valor(C[o[0]][fim], "R$", 2), `${CAPITAL[o[0]]}: ${p1(pct(C[o[0]][fim], fim))} do mínimo`), cartaz("Mais barata", valor(C[o.at(-1)][fim], "R$", 2), `${CAPITAL[o.at(-1)]}: ${p1(pct(C[o.at(-1)][fim], fim))} do mínimo`),
      un && cartaz("Salário mínimo necessário", valor(nec[un], "R$", 0), `Conta do Dieese para 4 pessoas. O real é ${valor(mn[un] ?? mn[ult(mn)], "R$", 0)}`)),
    mapa,
    h("div", { class: "grade dois", style: "margin-top:16px" }, bloco("Preço da cesta em cada estado", `Em reais, ${mesAno(fim)}. É o preço na capital. Toque na barra para ver o peso no salário mínimo.`, barras({ titulo: "Preço da cesta básica por estado", linha: 23, corResto: semDestaque(cestaUf), fmt: x => valor(x, "R$", 2), itens: o.map(u => ({ nome: nm(u), valor: C[u][fim], destaque: u === cestaUf, extra: `${CAPITAL[u]}: ${p1(pct(C[u][fim], fim))} do salário mínimo` })) })),
      bloco("A cesta e o salário mínimo desde 2016", "Em reais de cada mês, sem descontar a inflação.", h("div", { class: "filtros" }, seletor("Estado", [...us].map(u => [u, nm(u)]).sort((x, y) => x[1].localeCompare(y[1], "pt-BR")), cestaUf, u => { cestaUf = u; desenhar(false); })),
        linhas({ titulo: "Cesta básica e salário mínimo", rotulos: li, altura: 280, zero: true, fmt: x => valor(x, "R$", 0), rotuloLongo: mesAno, tickX: m => m.endsWith("-01") ? m.slice(0, 4) : "", series: [{ nome: "Salário mínimo", cor: "var(--s3)", valores: li.map(m => mn[m]) }, cidade && { nome: `Cesta em ${cidade}`, cor: "var(--s2)", valores: lu }, { nome: "Cesta, média do Brasil", cor: "var(--s1)", valores: li.map(m => media(fixas, m)) }].filter(Boolean) }),
        !cidade ? h("p", { class: "fraco", style: "margin-top:12px" }, "Escolha um estado para ver o preço na capital dele.") : h("p", { style: "margin-top:12px" }, `Em ${cidade}, a cesta custa ${valor(v, "R$", 2)}, ou ${p1(pct(v, fim))} do mínimo.${va ? ` Um ano antes, eram ${p1(pct(va, ant))}.` : ""} Quem ganha um mínimo trabalha ${nf(v / mn[fim] * horasMes(fim), 0)} horas para pagar.`),
        cidade && faltas > 1 ? h("p", { class: "fraco peq" }, `O Dieese ficou um tempo sem pesquisar ${cidade}, por isso a linha tem falhas.`) : null)),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, `A cesta tem os alimentos que um adulto consome em um mês. O preço é o da capital, não o do estado inteiro. No gráfico, a média do Brasil usa as ${fixas.length} capitais pesquisadas o tempo todo; no texto, usa as 27. Fontes: `, elo("Dieese", "https://www.dieese.org.br/cesta/"), " e Banco Central.")];
}
function cestaResumo() {
  const f = cestaBloco(true), X = dietaConta(), p = X?.P("ppc", "BRA"); if (!f) return null;
  const acima = p ? ["sul", "mercosul", "g20", "brics"].filter(g => X.media("ppc", g) < p).map(g => X.G[g][0]) : [];
  return f + (acima.length ? ` Mesmo corrigindo pelo custo de vida, comer bem custa mais aqui do que na média destes grupos: ${nomes(acima)}.` : p ? " Corrigindo pelo custo de vida, comer bem custa menos aqui do que na média da América do Sul, do Mercosul, do G20 e do BRICS." : "");
}
/* custo da alimentação saudável (Banco Mundial e FAO), em dólares com paridade do poder de compra */
function dietaConta() {
  const T = D.dieta; if (!T || !D.mundo || !D.brics || !D.mercosul) return null;
  const ano = String(T.ano), S = T.series, G = { sul: ["América do Sul", T.sul], mercosul: ["Mercosul", Object.keys(D.mercosul.paises).filter(p => D.mercosul.paises[p].grupo === "membro")], g20: ["G20", grupoPaises("g20")], brics: ["BRICS", grupoPaises("brics")] };
  /* parte da renda: custo de um ano dividido pela renda média por pessoa, os dois na mesma paridade */
  const P = (k, p, a = ano) => k === "parte" ? (S.ppc[p]?.[a] && S.renda[p]?.[a] ? S.ppc[p][a] * 365 / S.renda[p][a] * 100 : null) : S[k][p]?.[a] ?? null;
  const media = (k, g, a = ano) => { const l = G[g][1].filter(p => P(k, p) != null).map(p => P(k, p, a)); return l.length && l.every(x => x != null) ? l.reduce((s, x) => s + x, 0) / l.length : null; };
  return { ano, S, G, P, media };
}
function dietaBloco() {
  const X = dietaConta(); if (!X?.P("ppc", "BRA")) return [];
  const { ano, S, G, P, media } = X, us = v => "US$ " + nf(v, 2), pc = v => nf(v, 1) + "%", M = { ppc: ["Quanto custa por dia", us, "Dólares por pessoa, por dia, com a paridade do poder de compra."], parte: ["Quanto pesa na renda", pc, "Custo de um ano dividido pela renda média por pessoa do país."], sem: ["Quem não consegue pagar", pc, "Parte da população sem dinheiro para uma alimentação saudável."] };
  const [nome, fmt, sub] = M[dietaMed], gs = Object.keys(G), b = P(dietaMed, "BRA"), dia = P("local", "BRA"), sn = P("sem_n", "BRA");
  const graf = g => { const l = G[g][1].filter(p => P(dietaMed, p) != null), fora = G[g][1].filter(p => P(dietaMed, p) == null);
    return bloco(`${G[g][0]}: ${nome.toLowerCase()}`, `O Brasil tem o ${1 + l.filter(p => P(dietaMed, p) > b).length}º maior número entre ${l.length} países. Média: ${fmt(media(dietaMed, g))}.${fora.length ? ` Sem dado: ${nomes(fora.map(nomePais))}.` : ""}`, barrasPaises(nome, l.map(k => ({ k, valor: P(dietaMed, k) })), fmt)); };
  const partes = [["Grãos, pão e raízes", "graos"], ["Carne, leite e ovos", "animal"], ["Feijão, castanhas e sementes", "feijao"], ["Verduras e legumes", "verduras"], ["Frutas", "frutas"], ["Óleos", "oleos"]].filter(x => S[x[1]]?.BRA), aP = partes.length && ult(S[partes[0][1]].BRA);
  const mediaP = (k, g) => { const v = G[g][1].map(p => S[k][p]?.[aP]).filter(x => x != null); return v.reduce((s, x) => s + x, 0) / v.length; };
  const anos = Object.keys(S.ppc.BRA).sort(), cor = { g20: "var(--s3)", brics: "var(--s4)", sul: "var(--s2)" };
  return [h("h2", { id: "cesta-paises" }, "O Brasil e os outros países"),
    h("p", {}, `Cada país tem a sua cesta básica, com itens e quantidades diferentes, então a do Dieese não serve para comparar. Para isso existe uma conta do Banco Mundial e da FAO: quanto custa por dia a alimentação saudável mais barata de cada lugar. No Brasil, em ${ano}, eram ${valor(dia, "R$", 2)} por pessoa, ou ${valor(dia * 365 / 12, "R$", 0)} por mês.`),
    h("p", { class: "fraco" }, "A paridade do poder de compra resolve a diferença de preços: um dólar corrigido por ela compra a mesma quantidade de coisas em todos os países. Assim dá para ver onde a comida é cara de verdade, e não só onde a moeda é fraca."),
    h("div", { class: "grade kpi" }, cartaz("Alimentação saudável no Brasil", us(P("ppc", "BRA")), `por dia, com a paridade. No mundo: ${us(P("ppc", "MUNDO"))}`), cartaz("Peso na renda média", pc(P("parte", "BRA")), `Média do G20: ${pc(media("parte", "g20"))}`), cartaz("Não conseguem pagar", pc(P("sem", "BRA")), `${nf(sn, 1)} milhões de brasileiros. No mundo: ${pc(P("sem", "MUNDO"))}`)),
    h("div", { class: "filtros" }, seletor("Comparar", Object.entries(M).map(([k, v]) => [k, v[0]]), dietaMed, v => { dietaMed = v; desenhar(false); })), h("p", { class: "fraco peq" }, `${sub} Dados de ${ano}.`),
    h("div", { class: "grade dois" }, graf("sul"), graf("mercosul")), h("div", { class: "grade dois", style: "margin-top:16px" }, graf("g20"), graf("brics")),
    h("div", { class: "grade dois", style: "margin-top:16px" }, bloco(`${nome} desde ${anos[0]}`, `${sub} Médias simples dos países.${dietaMed === "ppc" ? " O valor inclui a inflação em dólar." : ""}`, linhas({ titulo: nome, rotulos: anos, altura: 280, zero: true, fmt, series: [{ nome: "Brasil", cor: "var(--s1)", valores: anos.map(a => P(dietaMed, "BRA", a)) }, ...["sul", "g20", "brics"].map(g => ({ nome: G[g][0], cor: cor[g], valores: anos.map(a => media(dietaMed, g, a)) }))] })),
      bloco("O Brasil e a média de cada grupo", `Dados de ${ano}.`, tabela(["", "Por dia", "Da renda", "Não pagam"], [["Brasil", us(P("ppc", "BRA")), pc(P("parte", "BRA")), pc(P("sem", "BRA"))], ...gs.map(g => [G[g][0], us(media("ppc", g)), pc(media("parte", g)), pc(media("sem", g))])], "estreita"),
        partes.length ? [h("h3", { style: "margin-top:20px" }, "O que encarece o prato"), h("p", { class: "fraco peq" }, `Custo por dia de cada grupo de alimento, com a paridade. O último dado é de ${aP}.`), tabela(["", "Brasil", "Am. do Sul", "G20"], partes.map(([t, k]) => [t, ...[S[k].BRA[aP], mediaP(k, "sul"), mediaP(k, "g20")].map(us)]), "estreita")] : null)),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "A alimentação saudável soma 2.330 calorias por dia e segue as recomendações de saúde, sempre com os itens mais baratos do lugar. Ela é diferente da cesta do Dieese, que tem produtos e quantidades fixos. O peso na renda usa a renda nacional por pessoa e é conta deste painel. Fonte: ", elo("Banco Mundial e FAO, Food Prices for Nutrition", "https://www.worldbank.org/en/programs/icp/brief/foodpricesfornutrition"), ".")];
}
function cesta() { const c = cestaBloco(), p = dietaBloco(); return [h("h1", {}, "Cesta básica"), ...(c || (p.length ? [] : [vazio()])), ...p]; }
