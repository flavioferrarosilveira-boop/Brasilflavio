"use strict";
/* Visão geral: termômetro da vida do brasileiro. Cada item vale de 0 (pior mês desde 2016) a 100 (melhor mês); a nota é a média simples. */
const TERMO_INICIO = "2016-02";
const termoFaixa = n => n >= 60 ? "boa" : n >= 40 ? "regular" : "ruim";
const termoPct = (l, q) => { const o = [...l].sort((a, b) => a - b); return o[Math.round((o.length - 1) * q)]; };
/* mortes violentas no Brasil: total do ano até 2024 e soma móvel de 12 meses depois */
function termoMortes(meses) {
  if (!D.seguranca?.meses || !D.estados) return null;
  const Z = segDados(), A = Z.anualDe("mortes"), soma = m => { let s = 0; for (let i = 0; i < 12; i++) { const q = mesesAntes(m, i), M = Z.meses[q.slice(0, 4)]; if (!M) return null; for (const k of PARTES.mortes) for (const u of Z.us) s += M[k]?.[u]?.[+q.slice(5) - 1] || 0; } return s; };
  return Object.fromEntries(meses.filter(m => m <= Z.ate).map(m => [m, soma(m) ?? A[m.slice(0, 4)]]).filter(x => x[1]));
}
function termoConta() {
  const I = S(), ip = D.moeda?.series.ipca.pontos, mn = D.moeda?.series.minimo.pontos, pb = D.pobreza?.brasil.pobreza; if (!ip) return null;
  const ix = precosDesde(ip), fim = ult(ix), meses = Object.keys(ix).sort().filter(m => m >= TERMO_INICIO), de = k => I[k] && Object.fromEntries(I[k].pontos.map(([m, v]) => [m.slice(0, 7), v]));
  const real = mn && Object.fromEntries(meses.filter(m => mn[m]).map(m => [m, mn[m] * ix[fim] / ix[m]]));
  /* pesquisa anual: o valor vale para todos os meses do ano */
  const anual = p => p && Object.fromEntries(meses.filter(m => p[m.slice(0, 4)] != null).map(m => [m, p[m.slice(0, 4)]]));
  const itens = [["Desemprego", de("desemprego"), -1, v => valor(v, "%", 1), "emprego"], ["Renda do trabalho", de("renda"), 1, v => valor(v, "R$", 0), "emprego"], ["Inflação em 12 meses", de("ipca_12m"), -1, v => valor(v, "%", 1), "inflacao"], ["Salário mínimo", real, 1, v => valor(v, "R$", 0), "moeda"],
    ["Dívida das famílias", de("endividamento"), -1, v => `${valor(v, "%", 1)} da renda`, "indicadores"], ["Contas em atraso", de("inadimplencia"), -1, v => `${valor(v, "%", 1)} do crédito`, "indicadores"], ["Pobreza", anual(pb), -1, v => `${valor(v, "%", 1)} das pessoas`, "pobreza", 1],
    ["Saúde: tempo de vida", anual(D.vida?.saude?.BR), 1, v => `${nf(v, 1)} anos, em média`, "", 1], ["Educação: jovem no ensino médio", anual(D.vida?.educacao?.BR), 1, v => `${valor(v, "%", 1)} de 15 a 17 anos`, "", 1], ["Segurança: mortes violentas", termoMortes(meses), -1, v => `${nf(v, 0)} em 12 meses`, "seguranca"]].filter(x => x[1]).map(([nome, pts, bom, fmt, aba, anual]) => {
    let u = null; const v = meses.map(m => u = pts[m] ?? u), ok = v.filter(x => x != null), a = Math.min(...ok), b = Math.max(...ok);
    return { nome, fmt, aba, anual, valores: v, ate: ult(Object.fromEntries(meses.filter(m => pts[m] != null).map(m => [m, 1]))), notas: v.map(x => x == null || a === b ? null : (bom > 0 ? x - a : b - x) / (b - a) * 100) };
  }).filter(x => x.notas.at(-1) != null && x.notas.at(-13) != null);
  if (itens.length < 5) return null;
  const linha = meses.map((_, i) => itens.every(x => x.notas[i] != null) ? itens.reduce((s, x) => s + x.notas[i], 0) / itens.length : null);
  /* cenários: cada item repete, em 12 meses, um dos seus anos ruins (10%), um ano comum (metade) ou um dos bons (90%), sem passar de 0 a 100 */
  const cen = q => itens.reduce((s, x) => { const d = x.notas.slice(12).map((v, i) => v - x.notas[i]).filter((v, i) => x.notas[i] != null); return s + Math.max(0, Math.min(100, x.notas.at(-1) + termoPct(d, q))); }, 0) / itens.length;
  return { meses, itens, linha, hoje: linha.at(-1), antes: linha.at(-13), cenarios: { ruim: cen(.1), meio: cen(.5), bom: cen(.9) } };
}
function termometroBloco() {
  const T = termoConta(); if (!T) return [];
  const n = Math.round(T.hoje), a = Math.round(T.antes), dif = n - a, rumo = dif >= 3 ? "melhorando" : dif <= -3 ? "piorando" : "parada", fx = termoFaixa(n), ultimo = T.meses.at(-1);
  const mud = x => x.notas.at(-1) - x.notas.at(-13), nomes2 = l => l.map(x => x.nome.replace(/:.*/, "").toLowerCase()).join(" e "), alto = T.itens.filter(x => x.notas.at(-1) >= 60).sort((x, y) => y.notas.at(-1) - x.notas.at(-1)).slice(0, 2), baixo = T.itens.filter(x => x.notas.at(-1) < 40).sort((x, y) => x.notas.at(-1) - y.notas.at(-1)).slice(0, 2);
  const fut = Array.from({ length: 12 }, (_, i) => mesesAntes(ultimo, -(i + 1))), rot = [...T.meses, ...fut], k = T.meses.length - 1, C = T.cenarios, ramo = v => rot.map((_, i) => i < k ? null : T.hoje + (v - T.hoje) * (i - k) / 12);
  const F = D.focus?.itens, ano = String(+ultimo.slice(0, 4) + 1), pe = F?.pib?.anos, ie = F?.ipca?.anos, cen = (t, v, tx) => h("li", {}, h("span", {}, t, h("br"), h("span", { class: "fraco peq" }, tx)), h("b", {}, `${Math.round(v)} de 100`));
  const mk = (v, t, forte) => h("div", { class: "termo-marca" + (forte ? " forte" : ""), style: `left:${v}%` }, h("b", {}, t));
  return [h("h2", { id: "termometro" }, "Termômetro: a vida do brasileiro está melhorando?"),
    h("section", { class: "cartao" }, h("div", { class: "termo-topo" }, h("div", {}, h("span", { class: "fraco" }, "Hoje a situação está"), h("div", { class: "termo-grande" }, `${fx}, ${rumo === "parada" ? "mas parada".replace(fx === "ruim" ? "mas " : "", fx === "ruim" ? "e " : "") : (fx === "boa") === (rumo === "melhorando") ? `e ${rumo}` : `mas ${rumo}`}`)),
      h("div", {}, h("div", { class: "num" }, `${n} de 100`), h("div", { class: "fraco peq" }, `Era ${a} um ano antes`))),
      h("div", { class: "termo", role: "img", "aria-label": `Nota ${n} de 100. Um ano antes, ${a}.` }, h("div", { class: "termo-barra" }, h("span", { class: "pior", style: "flex:40" }, "Ruim"), h("span", { class: "estavel", style: "flex:20" }, "Regular"), h("span", { class: "melhor", style: "flex:40" }, "Boa")), mk(n, "Hoje", true)),
      h("p", {}, (alto.length ? `Ajuda: ${nomes2(alto)}. ` : "") + (baixo.length ? `Atrapalha: ${nomes2(baixo)}.` : "")),
      h("p", { class: "fraco peq" }, "A nota seria 0 com tudo no pior ponto desde 2016, e 100 com tudo no melhor. Ela compara o Brasil com ele mesmo, não com outros países.")),
    h("div", { class: "grade dois", style: "margin-top:16px" }, bloco("A linha desde 2016 e os próximos 12 meses", `Nota do termômetro até ${mesAno(ultimo)} e três caminhos possíveis.`,
      linhas({ titulo: "Termômetro da vida do brasileiro", rotulos: rot, faixa: [0, 100], altura: 280, fmt: v => nf(v, 0), rotuloLongo: m => mesAno(m) + (m > ultimo ? ", cenário" : ""), tickX: m => m.endsWith("-01") ? m.slice(0, 4) : "", series: [{ nome: "Até hoje", cor: "var(--s3)", valores: rot.map((_, i) => i <= k ? T.linha[i] : null) }, { nome: "Otimista", cor: "#0a7f1c", valores: ramo(C.bom) }, { nome: "Ano comum", cor: "var(--s2)", valores: ramo(C.meio) }, { nome: "Pessimista", cor: "#c42f30", valores: ramo(C.ruim) }] }), h("ul", { class: "lista", style: "margin-top:14px" }, cen("Cenário otimista", C.bom, "Cada item repete um dos seus melhores anos"), cen("Ano comum", C.meio, "Cada item muda o que costuma mudar em um ano"), cen("Cenário pessimista", C.ruim, "Cada item repete um dos seus piores anos"))),
      bloco("O que entra na nota", "Do melhor para o pior. A mudança é sobre um ano antes.", h("ul", { class: "lista" }, [...T.itens].sort((x, y) => y.notas.at(-1) - x.notas.at(-1)).map(x => { const m = mud(x), s = x.anual && x.ate.slice(0, 4) < ultimo.slice(0, 4) ? ["estavel", "Sem dado novo"] : Math.abs(m) < 3 ? ["estavel", "Parado"] : m > 0 ? ["melhor", "Melhorou"] : ["pior", "Piorou"];
        return h("li", {}, h("span", {}, x.aba ? h("a", { href: "#" + x.aba }, x.nome) : x.nome, h("br"), h("span", { class: "fraco peq" }, `${x.fmt(x.valores.at(-1))}, ${x.anual ? x.ate.slice(0, 4) : mesAno(x.ate)}`)), h("span", { style: "text-align:right" }, `${Math.round(x.notas.at(-1))} de 100`, h("br"), h("span", { class: "sinal " + s[0] }, s[1]))); })))),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Os cenários são contas com o que já aconteceu desde 2016, não uma previsão oficial. " + (pe?.[ano] != null && ie?.[ano] != null ? `Para ${ano}, o mercado ouvido pelo Banco Central espera crescimento de ${valor(pe[ano], "%", 1)} e inflação de ${valor(ie[ano], "%", 1)}. ` : "") + "Todos os itens têm o mesmo peso. Renda e salário mínimo já descontam a inflação. Pobreza, saúde e educação saem uma vez por ano, e o último valor vale até sair o próximo. Saúde é a esperança de vida estimada pelo IBGE. Educação é a parte dos jovens de 15 a 17 anos que está no ensino médio; não mede se aprenderam. Segurança soma homicídios, feminicídios, latrocínios e outras mortes violentas. Fontes: IBGE, Banco Central e Ministério da Justiça."),
    ...termoEstados()];
}
/* nota de cada estado: 0 é o pior estado e 100 é o melhor em cada item; média simples dos seis */
let termoUf = "SP";
const TERMO_CORES = { 1: ["#c42f30", "#fff", "Ruim"], 2: ["#f2c200", "#0b0b0b", "Regular"], 3: ["#0a7f1c", "#fff", "Boa"] };
function termoNotasUf() {
  const E = D.estados?.ufs, P = D.pobreza?.estados, V = D.vida; if (!E || !P || !V?.saude || !V.educacao || !D.seguranca?.meses) return null;
  const Z = segDados(), us = Object.keys(E), no = o => o && Object.keys(o).length ? o[ult(o)] : null, ano = o => ult(o.SP);
  const itens = [["Desemprego", u => E[u].m.desemprego?.[0], -1, v => valor(v, "%", 1), "último trimestre"], ["Renda do trabalho", u => E[u].m.salario?.[0], 1, v => valor(v, "R$", 0), "último trimestre"], ["Pobreza", u => no(P[u]?.pobreza), -1, v => `${valor(v, "%", 1)} das pessoas`, ult(P.SP.pobreza)],
    ["Saúde: tempo de vida", u => no(V.saude[u]), 1, v => `${nf(v, 1)} anos`, ano(V.saude)], ["Educação: jovem no ensino médio", u => no(V.educacao[u]), 1, v => valor(v, "%", 1), ano(V.educacao)], ["Segurança: mortes violentas", u => Z.taxa("mortes", u), -1, v => `${nf(v, 1)} por 100 mil`, `12 meses até ${mesAno(Z.ate)}`]].map(([nome, f, bom, fmt, quando]) => {
    const v = Object.fromEntries(us.map(u => [u, f(u)])), l = Object.values(v); if (l.some(x => x == null || isNaN(x))) return null;
    const a = Math.min(...l), b = Math.max(...l), o = [...us].sort((x, y) => bom * (v[y] - v[x]));
    return { nome, fmt, quando, v, notas: Object.fromEntries(us.map(u => [u, (bom > 0 ? v[u] - a : b - v[u]) / (b - a) * 100])), pos: u => o.findIndex(q => v[q] === v[u]) + 1 };
  });
  if (itens.includes(null)) return null;
  return { us, itens, nota: Object.fromEntries(us.map(u => [u, Math.round(itens.reduce((s, x) => s + x.notas[u], 0) / itens.length)])) };
}
function termoEstados() {
  const N = termoNotasUf(); if (!N || !D.mapa) return [];
  const E = D.estados.ufs, o = [...N.us].sort((a, b) => N.nota[b] - N.nota[a]), nm = u => E[u].nome, q = f => N.us.filter(u => termoFaixa(N.nota[u]) === f).length, escolhe = u => { termoUf = u; desenhar(false); };
  const B = { metricas: { termo: { nome: "Termômetro por estado", unidade: "", casas: 0, bom: 1, alto: "Onde a vida está melhor", faixas: v => v >= 60 ? 3 : v >= 40 ? 2 : 1, cores: TERMO_CORES } }, ufs: Object.fromEntries(N.us.map(u => [u, { nome: nm(u), m: { termo: [N.nota[u]] } }])) };
  const lin = n => { const f = TERMO_CORES[n >= 60 ? 3 : n >= 40 ? 2 : 1]; return h("div", { class: "termo-mini" }, h("i", { style: `width:${Math.max(2, n)}%;background:${f[0]}` })); };
  return [h("h3", { id: "termo-uf", style: "margin-top:24px" }, "Onde a vida está melhor"), h("p", {}, `${nm(o[0])} tem a maior nota, ${N.nota[o[0]]} de 100, e ${nm(o.at(-1))} tem a menor, ${N.nota[o.at(-1)]}. São ${q("boa")} estados na faixa boa, ${q("regular")} na regular e ${q("ruim")} na ruim.`),
    h("section", { class: "cartao" }, h("h3", {}, "Mapa do termômetro"), h("p", { class: "fraco peq" }, "Toque em um estado para ver a nota dele."), mapaBrasil("termo", termoUf, escolhe, B), h("details", { style: "margin-top:12px" }, h("summary", {}, "Ver a nota dos 27"), tabela(["Estado", "Nota", ...N.itens.map(x => x.nome.replace(/:.*/, ""))], o.map(u => [nm(u), String(N.nota[u]), ...N.itens.map(x => x.fmt(x.v[u]).replace(" das pessoas", "").replace(" por 100 mil", ""))])))),
    h("section", { class: "cartao", style: "margin-top:16px" }, h("div", { class: "filtros" }, seletor("Estado", [...N.us].map(u => [u, nm(u)]).sort((a, b) => a[1].localeCompare(b[1], "pt-BR")), termoUf, escolhe)), h("div", { class: "num", style: "margin-top:12px" }, `${nm(termoUf)}: ${N.nota[termoUf]} de 100`), h("p", { class: "fraco peq" }, `Situação ${termoFaixa(N.nota[termoUf])}, ${o.findIndex(u => N.nota[u] === N.nota[termoUf]) + 1}º lugar entre 27.`),
      h("ul", { class: "lista" }, N.itens.map(x => h("li", {}, h("span", { style: "flex:1" }, x.nome, h("br"), h("span", { class: "fraco peq" }, `${x.fmt(x.v[termoUf])}, ${x.quando}`), lin(x.notas[termoUf])), h("span", {}, `${x.pos(termoUf)}º lugar`))))),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Aqui a régua é outra: em cada item, 0 é o pior estado e 100 é o melhor. Por isso a nota compara os estados entre si e não deve ser comparada com a nota do Brasil. Uma nota “boa” não quer dizer que não haja problemas. Inflação, salário mínimo, dívida e contas em atraso ficam de fora, porque o painel não tem um número comparável para cada estado.")];
}
