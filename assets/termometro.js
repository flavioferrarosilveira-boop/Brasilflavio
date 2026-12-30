"use strict";
/* Visão geral: termômetro da vida do brasileiro, com o IDH da ONU, e os sinais mensais do painel. Nos sinais, cada item vale de 0 (pior mês desde 2016) a 100 (melhor mês); a nota é a média simples. */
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
  return { meses, itens, linha, hoje: linha.at(-1), antes: linha.at(-13) };
}
/* sinais do mês a mês: a nota do próprio painel, que muda antes do IDH e inclui o que ele não mede */
function termoMes() {
  const T = termoConta(); if (!T) return null;
  const ultimo = T.meses.at(-1), mud = x => x.notas.at(-1) - x.notas.at(-13);
  return h("details", { id: "termo-mes", style: "margin-top:16px" }, h("summary", {}, "Ver os sinais do mês a mês, com emprego, segurança e dívidas"),
    h("p", { class: "fraco", style: "margin-top:10px" }, `O IDH sai uma vez por ano e não mede emprego nem segurança. Por isso o painel também acompanha ${T.itens.length} sinais. A média deles é ${Math.round(T.hoje)} de 100, contra ${Math.round(T.antes)} um ano antes. Zero seria tudo no pior ponto desde 2016.`),
    h("div", { class: "grade dois" }, bloco("A média dos sinais desde 2016", `Até ${mesAno(ultimo)}. É uma conta deste painel, não da ONU.`, linhas({ titulo: "Média dos sinais", rotulos: T.meses, faixa: [0, 100], altura: 280, fmt: v => nf(v, 0), rotuloLongo: mesAno, tickX: m => m.endsWith("-01") ? m.slice(0, 4) : "", series: [{ nome: "Média dos sinais", cor: "var(--s3)", valores: T.linha }] })),
      bloco("Cada sinal", "Do melhor para o pior. A mudança é sobre um ano antes.", h("ul", { class: "lista" }, [...T.itens].sort((x, y) => y.notas.at(-1) - x.notas.at(-1)).map(x => { const m = mud(x), s = x.anual && x.ate.slice(0, 4) < ultimo.slice(0, 4) ? ["estavel", "Sem dado novo"] : Math.abs(m) < 3 ? ["estavel", "Parado"] : m > 0 ? ["melhor", "Melhorou"] : ["pior", "Piorou"];
        return h("li", {}, h("span", {}, x.aba ? h("a", { href: "#" + x.aba }, x.nome) : x.nome, h("br"), h("span", { class: "fraco peq" }, `${x.fmt(x.valores.at(-1))}, ${x.anual ? x.ate.slice(0, 4) : mesAno(x.ate)}`)), h("span", { style: "text-align:right" }, `${Math.round(x.notas.at(-1))} de 100`, h("br"), h("span", { class: "sinal " + s[0] }, s[1]))); })))),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Todos os sinais têm o mesmo peso. Renda e salário mínimo já descontam a inflação. Educação é a parte dos jovens de 15 a 17 anos que está no ensino médio; não mede se aprenderam. Segurança soma homicídios, feminicídios, latrocínios e outras mortes violentas. Fontes: IBGE, Banco Central e Ministério da Justiça."));
}
/* IDH: faixas oficiais da ONU */
const IDH_FAIXAS = [[.8, "muito alto", "melhor"], [.7, "alto", "alto"], [.55, "médio", "estavel"], [0, "baixo", "pior"]];
const idhFaixa = v => IDH_FAIXAS.find(f => v >= f[0]);
function termometroBloco() {
  const X = D.idh, B = X?.paises?.BRA; if (!B || !D.mundo || !D.brics) return [termoMes(), ...termoEstados()].filter(Boolean);
  const ano = String(X.ano), P = X.paises, v = B.idh[ano], ant = B.idh[X.ano - 1], n3 = x => nf(x, 3), fx = idhFaixa(v), acima = IDH_FAIXAS[IDH_FAIXAS.indexOf(fx) - 1];
  const G = { g20: grupoPaises("g20"), brics: grupoPaises("brics") }, com = g => G[g].filter(k => P[k]?.idh[ano] != null), media = (g, f) => { const l = G[g].map(k => P[k] && f(P[k])); return l.every(x => x != null) ? l.reduce((s, x) => s + x, 0) / l.length : null; };
  const pos = g => 1 + com(g).filter(k => P[k].idh[ano] > v).length, dif = Math.round((v - ant) * 1000) / 1000;
  /* cenários: em 5 anos, repetir uma das melhores, a comum ou uma das piores mudanças de 5 anos das últimas duas décadas */
  const N = 5, mud = Array.from({ length: 21 - N }, (_, i) => X.ano - i).map(a => B.idh[a] - B.idh[a - N]).filter(x => !isNaN(x)), C = [["Otimista", .9, "#0a7f1c"], ["Ritmo comum", .5, "var(--s2)"], ["Pessimista", .1, "#c42f30"]].map(([nome, q, cor]) => ({ nome, cor, fim: Math.min(1, v + termoPct(mud, q)) }));
  const anos = Object.keys(B.idh).filter(a => +a >= 2000).sort(), rot = [...anos, ...Array.from({ length: N }, (_, i) => String(X.ano + i + 1))], k = anos.length - 1, fim = rot.at(-1);
  const min = .3, reg = x => (x - min) / (1 - min) * 100, faixa = (cls, a, b, t) => h("span", { class: cls, style: `flex:${Math.round((b - a) * 100)}` }, t), mk = (x, t, forte) => h("div", { class: "termo-marca" + (forte ? " forte" : ""), style: `left:${reg(x)}%` }, h("b", {}, t));
  const partes = [["Tempo de vida", "vida", x => `${nf(x, 1)} anos`], ["Anos de estudo dos adultos", "estudo", x => nf(x, 1)], ["Estudo esperado das crianças", "esperado", x => `${nf(x, 1)} anos`], ["Renda por pessoa no ano", "renda", x => `US$ ${nf(x, 0)}`]];
  const bar = (g, t) => bloco(`Brasil no ${t}`, `IDH de ${ano}. O Brasil é o ${pos(g)}º entre ${com(g).length} países. Média do grupo: ${n3(media(g, x => x.idh[ano]))}.`, barras({ titulo: `IDH no ${t}`, linha: 25, fmt: n3, itens: com(g).sort((a, b) => P[b].idh[ano] - P[a].idh[ano]).map(q => ({ nome: nomePais(q), valor: P[q].idh[ano], destaque: q === "BRA", extra: `${P[q].pos}º do mundo, desenvolvimento ${idhFaixa(P[q].idh[ano])[1]}` })) }));
  return [h("h2", { id: "termometro" }, "Termômetro: a vida do brasileiro está melhorando?"),
    h("section", { class: "cartao" }, h("div", { class: "termo-topo" }, h("div", {}, h("span", { class: "fraco" }, "Pela régua da ONU, o desenvolvimento do Brasil é"), h("div", { class: "termo-grande" }, `${fx[1]}, ${dif >= .001 ? "e melhorou" : dif <= -.001 ? "mas piorou" : "e ficou parado"}`)),
      h("div", {}, h("div", { class: "num" }, `IDH ${n3(v)}`), h("div", { class: "fraco peq" }, `Em ${ano}. Era ${n3(ant)} um ano antes`))),
      h("div", { class: "termo", role: "img", "aria-label": `IDH do Brasil: ${n3(v)}, faixa ${fx[1]}.` }, h("div", { class: "termo-barra" }, faixa("pior", min, .55, "Baixo"), faixa("estavel", .55, .7, "Médio"), faixa("alto", .7, .8, "Alto"), faixa("melhor", .8, 1, "Muito alto")), mk(v, "Brasil", true)),
      h("p", {}, `O Brasil está em ${B.pos}º lugar entre ${X.total} países. A média do mundo é ${n3(P.MUNDO.idh[ano])}.` + (acima ? ` Faltam ${n3(acima[0] - v)} para a faixa “${acima[1]}”.` : "") + (B.desigual ? ` Descontando a desigualdade, a nota do Brasil cai para ${n3(B.desigual)}.` : "")),
      h("p", { class: "fraco peq" }, "O IDH é o Índice de Desenvolvimento Humano, da ONU. Vai de 0 a 1 e junta saúde, educação e renda. Segurança não entra.")),
    h("div", { class: "grade dois", style: "margin-top:16px" }, bar("g20", "G20"), bar("brics", "BRICS")),
    h("div", { class: "grade dois", style: "margin-top:16px" }, bloco(`O IDH do Brasil até ${fim}`, `Dados da ONU até ${ano} e três caminhos possíveis depois.`,
      linhas({ titulo: "IDH do Brasil", rotulos: rot, faixa: [.65, .85], altura: 260, fmt: n3, fmtEixo: x => nf(x, 2), rotuloLongo: a => a + (a > ano ? ", cenário" : ""), tickX: a => a % 5 === 0 ? a : "", series: [{ nome: "Brasil", cor: "var(--s3)", valores: rot.map(a => B.idh[a] ?? null) }, ...C.map(c => ({ nome: c.nome, cor: c.cor, valores: rot.map((_, i) => i < k ? null : v + (c.fim - v) * (i - k) / N) }))] }),
      h("p", { style: "margin-top:12px" }, `Em ${fim}: ${n3(C[0].fim)} no cenário otimista, ${n3(C[1].fim)} no ritmo comum e ${n3(C[2].fim)} no pessimista.`), h("p", { class: "fraco peq" }, `Os cenários repetem mudanças que o Brasil já teve em ${N} anos, desde ${X.ano - 20}. Não são previsão da ONU.`)),
      bloco("O que entra na nota", `Brasil e a média simples dos países de cada grupo, ${ano}.`, tabela(["", "Brasil", "G20", "BRICS"], partes.map(([t, c, f]) => [t, ...[B[c], media("g20", x => x[c]), media("brics", x => x[c])].map(x => x == null ? "–" : f(x))]), "estreita"),
        h("p", { class: "fraco peq", style: "margin-top:10px" }, "A renda está em dólares ajustados pelo custo de vida. “Estudo esperado” é quantos anos uma criança deve estudar se nada mudar."))),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, `O G20 aparece com os 19 países, sem os blocos. Brasil, China, Índia e outros estão nos dois grupos. A cada relatório, a ONU revisa também os anos anteriores. Fonte: `, elo("Pnud, relatório de desenvolvimento humano", "https://hdr.undp.org/data-center/human-development-index"), "."),
    termoMes(), ...termoEstados()];
}
/* nota de cada estado: 0 é o pior estado e 100 é o melhor em cada item; média simples dos seis */
let termoUf = "";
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
  return [h("h3", { id: "termo-uf", style: "margin-top:24px" }, "Onde a vida está melhor, por estado"), h("p", {}, `${nm(o[0])} tem a maior nota, ${N.nota[o[0]]} de 100, e ${nm(o.at(-1))} tem a menor, ${N.nota[o.at(-1)]}. São ${q("boa")} estados na faixa boa, ${q("regular")} na regular e ${q("ruim")} na ruim.`),
    h("section", { class: "cartao" }, h("h3", {}, "Mapa da nota dos estados"), h("p", { class: "fraco peq" }, "Toque em um estado para ver a nota dele."), mapaBrasil("termo", termoUf, escolhe, B), h("details", { style: "margin-top:12px" }, h("summary", {}, "Ver a nota dos 27"), tabela(["Estado", "Nota", ...N.itens.map(x => x.nome.replace(/:.*/, ""))], o.map(u => [nm(u), String(N.nota[u]), ...N.itens.map(x => x.fmt(x.v[u]).replace(" das pessoas", "").replace(" por 100 mil", ""))])))),
    h("section", { class: "cartao", style: "margin-top:16px" }, h("div", { class: "filtros" }, seletor("Estado", [...N.us].map(u => [u, nm(u)]).sort((a, b) => a[1].localeCompare(b[1], "pt-BR")), termoUf, escolhe)), !termoUf ? h("p", { class: "fraco", style: "margin-top:12px" }, "Escolha um estado ou toque no mapa para ver a nota de cada item.") : [h("div", { class: "num", style: "margin-top:12px" }, `${nm(termoUf)}: ${N.nota[termoUf]} de 100`), h("p", { class: "fraco peq" }, `Situação ${termoFaixa(N.nota[termoUf])}, ${o.findIndex(u => N.nota[u] === N.nota[termoUf]) + 1}º lugar entre 27.`),
      h("ul", { class: "lista" }, N.itens.map(x => h("li", {}, h("span", { style: "flex:1" }, x.nome, h("br"), h("span", { class: "fraco peq" }, `${x.fmt(x.v[termoUf])}, ${x.quando}`), lin(x.notas[termoUf])), h("span", {}, `${x.pos(termoUf)}º lugar`))))]),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Esta nota é do painel, não é o IDH. Em cada item, 0 é o pior estado e 100 é o melhor. Ela só compara os estados entre si. Uma nota “boa” não quer dizer que não haja problemas. Inflação, salário mínimo, dívida e contas em atraso ficam de fora, porque o painel não tem um número comparável para cada estado.")];
}
