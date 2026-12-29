"use strict";
/* Aba Programas sociais: gasto, quem recebe, estados e comparação com G20 e BRICS */
let socProg = "bolsa", socMet = "pessoas", socUf = "SP", socCmp = "pobreza", socGrupo = "g20";
const PROGRAMAS = {
  bolsa: ["Bolsa Família", "Dinheiro todo mês para famílias de baixa renda. Pede vacina em dia e crianças na escola."],
  bpc: ["BPC", "Um salário mínimo por mês para idosos a partir de 65 anos e pessoas com deficiência, de baixa renda."],
  seguro: ["Seguro-desemprego", "Parcelas para quem perdeu o emprego com carteira. Inclui o seguro pago a pescadores quando a pesca é proibida."],
  abono: ["Abono salarial (PIS/Pasep)", "Até um salário mínimo por ano para trabalhadores com carteira que ganham pouco."],
  assistencia: ["Rede de assistência social", "Outros gastos do governo federal com assistência, como apoio aos centros de atendimento das cidades."],
};
/* Lista de países de cada grupo; no G20 a União Europeia entra como bloco quando a fonte só traz o bloco */
const grupoPaises = g => g === "g20" ? D.mundo.g20 : Object.entries(D.brics?.paises || {}).filter(([, p]) => p.grupo === "membro").map(([k]) => k);
const nomePais = k => k === "EUU" ? "União Europeia" : D.mundo.nomes[k] || D.brics?.paises[k]?.nome || k;
const GRUPOS = [["g20", "G20"], ["brics", "BRICS"]];
function socDados() {
  const Z = D.social; if (Z.pronto) return Z;
  const p = S().ipca_mes.pontos, ix = {}; let n = 1;
  for (const [d, v] of p) { n *= 1 + v / 100; ix[d.slice(0, 7)] = n; }
  const fim = p.at(-1)[0].slice(0, 7), ate = Object.keys(Z.gasto.bolsa).sort().at(-1);
  /* 12 meses em reais do último mês, já sem a inflação */
  const doze = (k, m) => soma12(Object.fromEntries(Object.entries(Z.gasto[k]).map(([x, v]) => [x, v * (ix[ate] || ix[fim]) / (ix[x] || ix[fim])])), m);
  const T = Object.fromEntries(Object.keys(Z.gasto).map(k => [k, [soma12(Z.gasto[k], ate), doze(k, ate), doze(k, mesesAntes(ate, 12))]]));
  const pib = Z.pib?.[ate] ?? Object.values(Z.pib || {}).at(-1);
  const anos = [...new Set(Object.keys(Z.gasto.bolsa).map(m => m.slice(0, 4)))].filter(a => Z.gasto.bolsa[a + "-12"] != null);
  const real = (k, a) => Object.entries(Z.gasto[k]).filter(([m]) => m.startsWith(a)).reduce((s, [m, v]) => s + v * (ix[ate] || ix[fim]) / (ix[m] || ix[fim]), 0);
  return Object.assign(Z, { pronto: 1, ate, T, pibRS: pib, anos, real, soma: i => Object.keys(PROGRAMAS).reduce((s, k) => s + T[k][i], 0) });
}
function socialResumo() {
  if (!D.social?.gasto || !D.social.serie || !D.estados) return null;
  const Z = socDados(), f = Z.serie.familias, m = ult(f);
  return `O Bolsa Família chegou a ${nf(f[m] / 1e6, 1)} milhões de famílias em ${mesAno(m)}. Os programas sociais custaram ${valor(Z.soma(0), "R$ mi")} em 12 meses${Z.pibRS ? `, ou ${nf(Z.soma(0) / Z.pibRS * 100, 1)}% do PIB` : ""}.`;
}
/* Comparação entre países de um grupo, usada nas duas abas novas */
const barrasPaises = (tit, dados, fmt, nota) => { const it = dados.filter(i => i.valor != null).sort((a, b) => b.valor - a.valor); return barras({ titulo: tit, linha: 25, fmt, itens: it.map(i => ({ nome: nomePais(i.k), valor: i.valor, extra: i.extra, destaque: i.k === "BRA" })) }); };
function social() {
  const tit = h("h1", {}, "Programas sociais"); if (!D.social?.gasto || !D.social.serie || !D.estados) return [tit, vazio()];
  const Z = socDados(), Q = Z.serie, { T, ate } = Z, bi = v => valor(v, "R$ mi"), mi = (v, c = 1) => nf(v / 1e6, c) + " mi", us = Object.keys(D.estados.ufs), nomes = u => D.estados.ufs[u].nome, pop = D.seguranca?.populacao || {};
  const mf = ult(Q.familias), mb = ult(Q.bpc), mc = ult(Q.cadastro), ano = m => mesesAntes(m, 12), var12 = (s, m) => muda(s[m], s[ano(m)]), medio = m => Q.valor[m] / Q.familias[m], brasil = us.reduce((s, u) => s + (pop[u] || 0), 0);
  const kp = (t, s, m, f = v => mi(v)) => cartaz(`${t}, ${mesAno(m)}`, f(s[m]), ...seta(var12(s, m), 0));
  const out = [tit, h("p", {}, socialResumo()),
    irPara([["soc-gasto", "Quanto se gasta"], ["soc-bolsa", "Bolsa Família"], ["soc-bpc", "BPC e Cadastro Único"], ["soc-uf", "Estado por estado"], ["soc-mundo", "G20 e BRICS"]]),
    h("div", { class: "grade kpi" }, kp("Famílias no Bolsa Família", Q.familias, mf), kp("Pessoas nessas famílias", Q.pessoas, mf), cartaz("Valor médio por família", valor(medio(mf), "R$", 0), ...seta(muda(medio(mf), medio(ano(mf))), 0)), kp("Pessoas que recebem o BPC", Q.bpc, mb),
      cartaz("Bolsa Família em 12 meses", bi(T.bolsa[0]), ...seta(muda(T.bolsa[1], T.bolsa[2]), 0)), cartaz("BPC em 12 meses", bi(T.bpc[0]), ...seta(muda(T.bpc[1], T.bpc[2]), 0)), kp("Famílias no Cadastro Único", Q.cadastro, mc), Z.pibRS ? cartaz("Peso no PIB", nf(Z.soma(0) / Z.pibRS * 100, 2) + "%", "os cinco programas somados") : null),
    h("p", { class: "fraco peq" }, `As setas mostram a mudança em um ano. Nos gastos, já sem a inflação, até ${mesAno(ate)}.`)];
  /* gasto */
  const P = PROGRAMAS[socProg], tot = T.total[0], inss = T.inss_urbano[0] + T.inss_rural[0];
  out.push(h("h2", { id: "soc-gasto" }, "Quanto se gasta"), h("p", {}, `De cada R$ 100 que o governo federal gastou em 12 meses, sem contar a dívida, ${nf(Z.soma(0) / tot * 100, 0)} foram para estes programas e ${nf(inss / tot * 100, 0)} para aposentadorias e pensões do INSS.`),
    h("div", { class: "grade dois" }, bloco("Gasto por programa", `12 meses até ${mesAno(ate)}. O INSS é previdência, não programa social: aparece para comparar.`, barras({ titulo: "Gasto por programa", corResto: "var(--s1)", fmt: bi, itens: [...Object.entries(PROGRAMAS).map(([k, p]) => ({ nome: p[0], valor: T[k][0], extra: `${pctS(muda(T[k][1], T[k][2]))} em um ano, sem a inflação` })), { nome: "INSS rural", valor: T.inss_rural[0], extra: "aposentadorias e pensões do campo" }, { nome: "INSS urbano", valor: T.inss_urbano[0], extra: "aposentadorias e pensões da cidade" }].sort((a, b) => b.valor - a.valor) })),
      h("section", { class: "cartao" }, h("h3", {}, "Ano a ano"), h("div", { class: "filtros" }, seletor("Programa", Object.entries(PROGRAMAS).map(([k, p]) => [k, p[0]]), socProg, v => { socProg = v; desenhar(false); })), h("p", { class: "fraco peq" }, P[1] + ` Em reais de ${mesAno(ate)}, já sem a inflação.` + (socProg === "bolsa" ? " Em 2020 e 2021, o Auxílio Emergencial entrou no lugar para muitas famílias e não está nesta linha. Inclui o Auxílio Brasil." : "")),
        linhas({ titulo: P[0], rotulos: Z.anos, zero: true, altura: 230, fmt: bi, series: [{ nome: P[0], cor: "var(--s1)", valores: Z.anos.map(a => Z.real(socProg, a)) }] }))),
    h("p", { class: "fraco peq" }, "O Tesouro não publica nesta tabela, em separado, programas como Pé-de-Meia, auxílio para o gás, Farmácia Popular e Minha Casa Minha Vida. Por isso eles não aparecem aqui."));
  /* Bolsa Família */
  const curto = m => mesAno(m).replace("/20", "/"), desde = "2015-01", ms = Object.keys(Q.familias).filter(m => m >= desde), todos = []; for (let m = desde; m <= mf; m = mesesAntes(m, -1)) todos.push(m);
  const mv = todos.filter(m => m >= "2023-03" && Q.valor[m]);
  out.push(h("h2", { id: "soc-bolsa" }, "Bolsa Família"), h("p", {}, `Em ${mesAno(mf)} foram pagos ${valor(Q.valor[mf] / 1e6, "R$ mi")} a ${mi(Q.familias[mf])} de famílias, com ${mi(Q.pessoas[mf])} de pessoas${brasil ? `: ${nf(Q.pessoas[mf] / brasil * 100, 0)} em cada 100 brasileiros` : ""}. ${Q.criancas?.[mf] ? `Há ${mi(Q.criancas[mf])} de benefícios extras para crianças de até 6 anos.` : ""}`),
    h("div", { class: "grade dois" }, bloco("Famílias atendidas, por mês", "O Auxílio Brasil, de nov/2021 a fev/2023, não está nesta base: por isso a falha na linha.", linhas({ titulo: "Famílias atendidas", rotulos: todos.map(curto), tickX: r => r.startsWith("jan") ? "20" + r.slice(4) : "", altura: 240, zero: true, fmt: v => mi(v), series: [{ nome: "Famílias", cor: "var(--s1)", valores: todos.map(m => Q.familias[m] ?? null) }] })),
      bloco("Valor médio por família", "Por mês, desde a volta do programa em março de 2023, sem descontar a inflação.", linhas({ titulo: "Valor médio", rotulos: mv.map(curto), tickX: r => r.startsWith("jan") ? "20" + r.slice(4) : "", altura: 240, zero: true, fmt: v => valor(v, "R$", 0), series: [{ nome: "Valor médio", cor: "var(--s1)", valores: mv.map(medio) }] }))));
  /* BPC e cadastro */
  const rot = m => m.endsWith("-12") ? m.slice(0, 4) : mesAno(m).replace("/20", "/"), a12 = s => Object.keys(s).filter(m => m.endsWith("-12") && m >= "2012-12").sort(), comUlt = s => [...new Set([...a12(s), ult(s)])];
  out.push(h("h2", { id: "soc-bpc" }, "BPC e Cadastro Único"), h("p", {}, `O BPC paga ${valor(Q.bpc_valor[mb] / Q.bpc[mb], "R$", 0)} em média a ${mi(Q.bpc[mb])} de pessoas. O Cadastro Único reúne ${mi(Q.cadastro[mc])} de famílias e é a porta de entrada dos programas; ${nf(Q.cadastro_baixa[mc] / Q.cadastro[mc] * 100, 0)}% delas vivem com até meio salário mínimo por pessoa.`),
    h("div", { class: "grade dois" }, bloco("Pessoas que recebem o BPC", "Em dezembro de cada ano e no último mês disponível.", linhas({ titulo: "BPC", rotulos: comUlt(Q.bpc).map(rot), zero: true, altura: 230, fmt: v => mi(v), series: [{ nome: "Pessoas", cor: "var(--s1)", valores: comUlt(Q.bpc).map(m => Q.bpc[m]) }] })),
      bloco("Famílias no Cadastro Único", "Em dezembro de cada ano e no último mês disponível.", linhas({ titulo: "Cadastro Único", rotulos: comUlt(Q.cadastro).map(rot), zero: true, altura: 230, fmt: v => mi(v), series: [{ nome: "Todas", cor: "var(--s1)", valores: comUlt(Q.cadastro).map(m => Q.cadastro[m]) }, { nome: "Até meio salário por pessoa", cor: "var(--s2)", valores: comUlt(Q.cadastro).map(m => Q.cadastro_baixa[m] ?? null) }] }))));
  /* estados */
  const U = (k, u, i = 0) => Z.ufs[k].v[u][i], tem = Object.keys(pop).length === 27;
  const M = { pessoas: ["População no Bolsa Família", u => U("pessoas", u) / pop[u] * 100, "%", 1, mf, "Parte da população que vive em família atendida."], valor: ["Bolsa Família por habitante", u => U("valor", u) / pop[u], "R$", 0, mf, "Valor pago no mês dividido por todos os moradores do estado."], medio: ["Valor médio por família", u => U("valor", u) / U("familias", u), "R$", 0, mf, "Valor pago no mês dividido pelas famílias atendidas."], bpc: ["População com BPC", u => U("bpc", u) / pop[u] * 100, "%", 1, mb, "Pessoas que recebem, em relação à população."], cadastro: ["População no Cadastro Único", u => U("cadastro_pessoas", u) / pop[u] * 100, "%", 1, mc, "Pessoas cadastradas, em relação à população."] };
  if (tem) {
    const [nm, fn, un, casas, mes, ex] = M[socMet], fv = v => un === "%" ? nf(v, casas) + "%" : valor(v, "R$", casas), E = { metricas: { t: { nome: nm, unidade: un === "%" ? "%" : "R$", casas, bom: 0 } }, ufs: Object.fromEntries(us.map(u => [u, { nome: nomes(u), m: { t: [fn(u)] } }])) }, ord = (f, u) => [...us].sort((a, b) => f(b) - f(a)).indexOf(u) + 1;
    const as = D.contas?.estados?.[socUf]?.areas.find(a => a[0] === "Assistência social"), pc = D.contas?.estados?.[socUf]?.periodo;
    out.push(h("h2", { id: "soc-uf" }, "Estado por estado"), h("div", { class: "filtros" }, seletor("Mostrar", Object.entries(M).map(([k, m]) => [k, m[0]]), socMet, v => { socMet = v; desenhar(false); }), seletor("Estado", [...us].sort((a, b) => nomes(a).localeCompare(nomes(b))).map(u => [u, nomes(u)]), socUf, v => { socUf = v; desenhar(false); })),
      D.mapa ? h("section", { class: "cartao" }, h("h3", {}, `Mapa: ${nm}`), h("p", { class: "fraco peq" }, `${ex} ${mesAno(mes)}. Toque em um estado para ver a ficha.`), mapaBrasil("t", socUf, u => { socUf = u; desenhar(false); document.getElementById("soc-ficha")?.scrollIntoView({ behavior: "smooth" }); }, E)) : null,
      h("h3", { id: "soc-ficha", style: "margin-top:24px" }, nomes(socUf)),
      h("div", { class: "grade kpi" }, cartaz("Famílias no Bolsa Família", nf(U("familias", socUf), 0), ...seta(muda(U("familias", socUf), U("familias", socUf, 1)), 0)), cartaz("Pago no mês", valor(U("valor", socUf) / 1e6, "R$ mi"), `${valor(M.medio[1](socUf), "R$", 0)} por família`), cartaz("População no programa", nf(M.pessoas[1](socUf), 1) + "%", `${ord(M.pessoas[1], socUf)}º lugar entre os 27`), cartaz("Recebem o BPC", nf(U("bpc", socUf), 0), ...seta(muda(U("bpc", socUf), U("bpc", socUf, 1)), 0)), cartaz("BPC pago no mês", valor(U("bpc_valor", socUf) / 1e6, "R$ mi"), mesAno(mb)), cartaz("Famílias no Cadastro Único", nf(U("cadastro", socUf), 0), ...seta(muda(U("cadastro", socUf), U("cadastro", socUf, 1)), 0)), as ? cartaz("Gasto do próprio estado com assistência", bi(as[1]), `jan–${MES[pc[1] - 1]} de ${pc[0]}`) : null),
      h("h3", { style: "margin-top:24px" }, "Todos os estados"), tabela(["Estado", "Famílias no Bolsa Família", "Em um ano", "População no programa", "Valor médio", "População com BPC", "População no Cadastro Único"], [...us].sort((a, b) => fn(b) - fn(a)).map(u => [nomes(u), nf(U("familias", u), 0), pctZ(muda(U("familias", u), U("familias", u, 1))), nf(M.pessoas[1](u), 1) + "%", valor(M.medio[1](u), "R$", 0), nf(M.bpc[1](u), 1) + "%", nf(M.cadastro[1](u), 1) + "%"])),
      h("p", { class: "fraco peq" }, `Bolsa Família e Cadastro Único de ${mesAno(mf)}; BPC de ${mesAno(mb)}. Ordem pelo que está escolhido em “Mostrar”.`));
  }
  /* mundo */
  const C = { pobreza: ["Pobreza", "Pessoas que vivem com menos de US$ 8,30 por dia, medida do Banco Mundial para países de renda média alta.", -1], extrema: ["Pobreza extrema", "Pessoas que vivem com menos de US$ 3 por dia, medida do Banco Mundial.", -1], gini: ["Desigualdade de renda", "Índice de Gini: 0 seria renda igual para todos; 100, tudo com uma pessoa só.", -1], cobertura: ["Alcance dos programas sociais", "Parte da população atendida por programas de assistência, segundo pesquisas nas casas. Muitos países não informam.", 1] }, W = Z.mundo?.[socCmp];
  if (W?.BRA && D.mundo && D.brics) { const c = C[socCmp], l = grupoPaises(socGrupo).filter(k => W[k]).map(k => ({ k, valor: W[k][1], extra: "ano: " + W[k][0] })), pos = 1 + l.filter(i => i.valor > W.BRA[1]).length, fora = grupoPaises(socGrupo).filter(k => !W[k]).map(nomePais);
    out.push(h("h2", { id: "soc-mundo" }, "Brasil no G20 e no BRICS"), h("div", { class: "filtros" }, seletor("Comparar", Object.entries(C).map(([k, v]) => [k, v[0]]), socCmp, v => { socCmp = v; desenhar(false); }), seletor("Grupo", GRUPOS, socGrupo, v => { socGrupo = v; desenhar(false); }, false)),
      bloco(`${c[0]} no ${socGrupo === "g20" ? "G20" : "BRICS"}`, `${c[1]} O Brasil tem o ${pos}º maior número entre ${l.length} países. Os anos variam; toque na barra para ver.${fora.length ? ` Sem dado: ${fora.join(", ")}.` : ""}`, barrasPaises(c[0], l, v => nf(v, 1) + (socCmp === "gini" ? "" : "%")))); }
  out.push(h("p", { class: "fraco peq", style: "margin-top:12px" }, "Fontes: ", elo("gastos, Tesouro Nacional", "https://www.tesourotransparente.gov.br/ckan/dataset/resultado-do-tesouro-nacional"), "; ", elo("famílias, BPC e Cadastro Único, Ministério do Desenvolvimento Social", "https://aplicacoes.mds.gov.br/sagi/vis/data3/"), "; ", elo("países, Banco Mundial", "https://data.worldbank.org"), "; população, IBGE; PIB, Banco Central."));
  return out;
}
