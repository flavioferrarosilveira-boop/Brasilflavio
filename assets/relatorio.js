"use strict";
/* Aba Relatório final: junta todas as abas, dá uma nota por área e escreve a conclusão.
   Nada aqui é texto fixo sobre o país: cada frase sai dos dados do dia. */
const relNota = l => l.length ? Math.round((l.reduce((s, x) => s + x.s, 0) / l.length + 1) * 50) : null;
const relSinal = (v, lim, bom = 1) => v == null || isNaN(v) ? null : Math.abs(v) < lim ? 0 : v * bom > 0 ? 1 : -1;
const relFaixa = n => n >= 60 ? 2 : n >= 40 ? 1 : 0;
const relTerco = (pos, n) => pos <= n / 3 ? 1 : pos > n * 2 / 3 ? -1 : 0;
const relMin = t => /^(PIB|IBC|IPCA|Selic|Bolsa|BRICS|G20)/.test(t) ? t : t[0].toLowerCase() + t.slice(1);
/* posição do Brasil entre os países do G20 que têm o dado; 1º é o melhor */
function relPos(vals, bom) {
  const l = grupo().filter(p => vals[p] != null).sort((a, b) => bom * (vals[b] - vals[a])), i = l.indexOf("BRA");
  return i < 0 || l.length < 10 ? null : { pos: i + 1, n: l.length, s: relTerco(i + 1, l.length) };
}
function relTestes() {
  const I = S(), M = D.mundo, A = [];
  /* n: situação (contra meta, lei ou G20). d: direção (contra um ano antes) */
  const area = (nome, aba, monta) => {
    const t = [], n = (nm, tx, s) => { if (s != null) t.push({ tipo: "n", nm, tx, s }); }, d = (nm, tx, s) => { if (s != null) t.push({ tipo: "d", nm, tx, s }); };
    const g20 = (nm, vals, bom, fmt) => { const p = relPos(vals, bom); if (p) n(nm, `${fmt(vals.BRA)}, ${p.pos}º lugar entre ${p.n} países do G20`, p.s); };
    const fmi = (k, nm) => { const m = M?.metricas[k]; if (m) g20(nm, Object.fromEntries(grupo().map(p => [p, doAno(m, p)?.[1]])), m.bom, v => `${valor(v, m.unidade, m.casas)} na estimativa do FMI para ${M.ano_ref}`); };
    const med = (nm, v, l, bom, lim, f) => { if (l.length > 8) { const m = l.reduce((s, x) => s + x, 0) / l.length; n(nm, `${f(v)}; a média de dez anos é ${f(m)}`, relSinal(v - m, lim, bom)); } };
    /* contra a média do próprio Brasil em dez anos */
    const hist = (...ks) => ks.forEach(k => { const x = I[k], p = x.pontos, u = p.at(-1), de = `${u[0].slice(0, 4) - 10}${u[0].slice(4)}`; if (p[0][0] <= de) med(x.nome + ", contra a própria média", u[1], p.filter(q => q[0] > de).map(q => q[1]), x.bom, x.comp?.limiar ?? .2, v => valorComp(x, v)); });
    const ind = (...ks) => ks.forEach(k => { const x = I[k], c = x?.comp, s = { melhor: 1, estavel: 0, pior: -1 }[c?.sinal]; if (s != null) d(x.nome, `${valorComp(x, c.atual)}; era ${valorComp(x, c.anterior)} um ano antes`, s); });
    const partes = [];
    for (const f of monta({ n, d, g20, fmi, ind, hist, med })) try { f(); } catch { partes.push(1); } /* fonte ausente: o teste sai da conta */
    if (t.length) A.push({ nome, aba, t, n: relNota(t.filter(x => x.tipo === "n")), d: relNota(t.filter(x => x.tipo === "d")) });
  };
  const um = (a, b, f) => `${f(a)}; era ${f(b)} um ano antes`, pc = v => valor(v, "%", 1);
  area("Crescimento", "ano", ({ n, fmi, ind, hist }) => [() => fmi("crescimento", "Crescimento do PIB"), () => fmi("pib_pc_ppc", "PIB por pessoa, pelo poder de compra"), () => hist("pib_4t"),
    () => { const v = I.confianca.pontos.at(-1)[1]; n("Confiança do consumidor", `${nf(v, 1)} pontos; acima de 100 é otimismo`, relSinal(v - 100, 1)); }, () => ind("pib_4t", "ibcbr", "confianca")]);
  area("Investimento", "indicadores", ({ g20, ind, hist }) => [() => hist("investimento"), () => { const m = M.metricas.investimento, v = Object.fromEntries(grupo().map(p => [p, doAno(m, p)?.[1]])); v.BRA = I.investimento.pontos.at(-1)[1]; g20("Quanto do PIB é investido", v, 1, pc); }, () => ind("investimento", "fbcf")]);
  area("Setores e commodities", "setores", ({ n, d }) => [
    () => { for (const x of D.setores.pib.itens.filter(i => !i.pai || i.nome === "Indústria de transformação")) d(x.nome, `${x.cresc > 0 ? "+" : ""}${pc(x.cresc)} em um ano`, relSinal(x.cresc, .2)); },
    () => { const s = D.commodities.safra.itens, k = Object.keys(s).find(x => x.startsWith("Cereais")), v = muda(...s[k]); d("Colheita de grãos", `${nf(s[k][0] / 1e6, 0)} milhões de toneladas, ${pctS(v)} em um ano`, relSinal(v, 1)); },
    () => { const p = D.commodities.petroleo, a = soma12(p.producao, p.ate), b = soma12(p.producao, mesesAntes(p.ate, 12)), v = muda(a, b); d("Produção de petróleo em 12 meses", pctS(v) + " em um ano", relSinal(v, 1)); },
    () => { const l = Object.values(comDados().I).filter(i => i.posto?.[0]), t = l.filter(i => i.posto[0] <= 3).length, f = t / l.length; n("Peso no mundo", `entre os 3 maiores produtores em ${t} de ${l.length} commodities`, f >= 1 / 3 ? 1 : f >= 1 / 6 ? 0 : -1); }]);
  area("Preços", "inflacao", ({ n, d, fmi, ind, hist }) => [() => hist("ipca_12m"), () => { const v = I.ipca_12m.pontos.at(-1)[1], [a, b] = I.ipca_12m.meta; n("Inflação e a meta", `${valor(v, "%", 2)}; a faixa aceita vai ${v > b ? "só até" : "de " + pc(a) + " a"} ${pc(b)}`, v > b || v < a ? -1 : 1); },
    () => fmi("inflacao", "Inflação do ano"), () => ind("ipca_12m"), () => { const g = D.inflacao.grupos.find(x => x.nome.startsWith("Alimenta")); d("Preço dos alimentos", `${pctS(g.ano)} em 12 meses; era ${pctS(g.ano_ant)}`, relSinal(g.ano - g.ano_ant, .2, -1)); }]);
  area("Juros, crédito e mercado", "mercado", ({ n, d, ind, hist }) => [() => hist("inadimplencia", "endividamento"), () => { const g = AGENCIAS.map(a => D.mercado.notas.find(x => x.agencia === a)?.degraus).filter(x => x != null), ok = g.filter(x => x <= 0).length; if (g.length) n("Selo de bom pagador", `${ok} de ${g.length} grandes agências dão o selo ao Brasil`, ok === g.length ? 1 : ok ? 0 : -1); },
    () => ind("selic", "inadimplencia", "endividamento"), () => { const j = D.mercado.juros.prefixado; d("Juro que o governo paga por 10 anos", um(j.taxa, j.taxa_antes, pc), relSinal(j.taxa - j.taxa_antes, .2, -1)); }, () => { const b = contaBolsa(); d("Bolsa em 12 meses", pctS(b.em12), relSinal(b.em12, 1)); }]);
  area("Emprego e renda", "emprego", ({ d, fmi, ind, hist }) => [() => hist("desemprego"), () => fmi("desemprego", "Desemprego no ano"), () => ind("desemprego", "emprego_formal", "renda"),
    () => { const X = D.caged.setor, p = X.periodo, s = a => Object.entries(X.serie).filter(([k]) => k.startsWith(a) && k.slice(4) <= p.slice(4)).reduce((t, [, v]) => t + v, 0), a = s(p.slice(0, 4)), b = s(String(p.slice(0, 4) - 1)); d("Vagas com carteira criadas no ano", `${vagas(a)}; era ${vagas(b)} no mesmo período`, Math.abs(a - b) < Math.abs(b) * .03 ? 0 : a > b ? 1 : -1); }]);
  area("Contas do governo", "gastos", ({ n, fmi, ind, hist }) => [() => hist("divida_bruta", "nominal"), () => fmi("divida", "Dívida bruta, pela conta do FMI"), () => { const v = I.primario.pontos.at(-1)[1]; n("Arrecada mais do que gasta, sem os juros?", `${v < 0 ? "não" : "sim"}: ${valor(v, "%", 2)} do PIB`, relSinal(v, .05)); }, () => ind("primario", "nominal", "divida_bruta", "juros_divida", "arrecadacao")]);
  area("Comércio e dinheiro de fora", "comercio", ({ n, fmi, ind, hist }) => [() => hist("conta_corrente"), () => fmi("conta", "Saldo com o exterior"), () => { const p = Object.fromEntries(I.importacoes.pontos.map(([m, v]) => [m.slice(0, 7), v])), k = I.reservas.pontos.at(-1)[1] / (soma12(p, ult(p)) / 12); n("Reservas em dólar", `pagam ${nf(k, 0)} meses de importação; o mínimo costuma ser 3`, k >= 3 ? 1 : -1); }, () => ind("exportacoes", "balanca", "conta_corrente", "idp", "reservas")]);
  area("Pobreza, fome e desigualdade", "pobreza", ({ d, g20, med }) => [() => { const s = D.pobreza.brasil.pobreza, y = Object.keys(s).sort(); med("Pobreza, contra a própria média", s[y.at(-1)], y.slice(-10).map(a => s[a]), -1, .5, pc); }, () => { const m = D.social.mundo, v = k => Object.fromEntries(Object.entries(m[k]).map(([p, x]) => [p, x[1]])); g20("Pobreza, Banco Mundial", v("pobreza"), -1, pc); g20("Desigualdade (Gini), Banco Mundial", v("gini"), -1, x => nf(x, 1)); },
    () => { for (const [k, nm, lim, c] of [["pobreza", "Pessoas na pobreza", .2, 1], ["extrema", "Pessoas na extrema pobreza", .2, 1], ["fome", "Pessoas com fome", .2, 1], ["gini", "Desigualdade (Gini), IBGE", .002, 3]]) { const s = D.pobreza.brasil[k], y = Object.keys(s).sort(), [b, a] = y.slice(-2), f = v => nf(v, c) + (c === 1 ? "%" : ""); d(nm, `${f(s[a])} em ${a}; era ${f(s[b])} em ${b}`, relSinal(s[a] - s[b], lim, -1)); } }]);
  area("Segurança", "seguranca", ({ d, g20, med }) => [() => { const Z = segDados(), q = Z.anualDe("mortes"), l = Object.keys(q).sort().filter(a => a <= Z.ate.slice(0, 4) - 1).slice(-10).map(a => q[a]), v = Z.T.mortes.BR[0]; med("Mortes violentas, contra a própria média", v, l, -1, v * .02, x => nf(x, 0)); }, () => g20("Homicídios por 100 mil habitantes, ONU", Object.fromEntries(Object.entries(D.seguranca.mundo).map(([p, x]) => [p, x[ult(x)]])), -1, v => nf(v, 1)),
    () => { const T = segDados().T; for (const k of ["mortes", "feminicidio", "roubo_veiculo", "estupros"]) { const v = muda(...T[k].BR); d(CRIME[k][0] + ", 12 meses", `${nf(T[k].BR[0], 0)}, ${pctS(v)} em um ano`, relSinal(v, 1, -1)); } }]);
  area("Estados", "contas", ({ n, d }) => [() => { const l = Object.values(contasBase().ufs).filter(u => u.c), neg = l.filter(u => u.m.resultado[0] < 0).length, fora = l.filter(u => u.c.alertas.some(a => a === "folha acima do limite da lei" || a === "dívida acima do limite")).length; n("Estados no vermelho", `${neg} de ${l.length} gastaram mais do que arrecadaram no ano`, neg <= l.length / 3 ? 1 : neg > l.length * 2 / 3 ? -1 : 0); n("Estados fora da lei de gastos", `${fora} de ${l.length} passaram do limite de dívida ou de salários`, !fora ? 1 : fora <= l.length / 3 ? 0 : -1); },
    () => { const r = Object.values(D.estados.ufs).map(u => u.m.renda_pc).filter(x => x?.[0] && x[1]), q = i => Math.max(...r.map(x => x[i])) / Math.min(...r.map(x => x[i])), s = r.filter(x => muda(...x) > 1).length; d("Distância entre o mais rico e o mais pobre", `${nf(q(0), 1)} vezes; era ${nf(q(1), 1)}`, relSinal(q(0) - q(1), .05, -1)); d("Estados em que a renda subiu", `${s} de ${r.length}`, relTerco(r.length - s, r.length)); }]);
  area("Turismo", "turismo", ({ d }) => [() => { const t = contaTurismo(); d("Turistas estrangeiros no ano", `${nf(t.total / 1e6, 2)} milhões, ${pctS(muda(t.total, t.antes))}`, relSinal(muda(t.total, t.antes), 1)); d("Gasto deles no Brasil, 12 meses", `${valor(t.rec12, "US$ mi")}, ${pctS(muda(t.rec12, t.recA))}`, relSinal(muda(t.rec12, t.recA), 1)); }]);
  area("Peso no mundo", "mundo", ({ d, fmi }) => [() => fmi("pib", "Tamanho da economia"), () => { const a = String(+M.ano_ref - 5), r = rankPib(a); if (r) d("Posição entre as maiores economias", `${M.posicao_brasil}ª em ${M.ano_ref}; era ${r}ª em ${a}`, Math.sign(r - M.posicao_brasil)); }]);
  return A;
}
const REL_N = ["fraca", "média", "boa"], REL_D = ["piorando", "sem direção única", "melhorando"], REL_C = ["pior", "estavel", "melhor"], REL_I = ["▼ ", "● ", "▲ "];
const relSelo = (n, l, r) => n == null ? null : h("span", { class: "sinal " + REL_C[relFaixa(n)] }, `${r}: ${REL_I[relFaixa(n)]}${l[relFaixa(n)]}`);
function relConta() {
  const A = relTestes(), med = k => { const l = A.filter(a => a[k] != null); return l.length ? Math.round(l.reduce((s, a) => s + a[k], 0) / l.length) : null; };
  for (const a of A) a.m = [a.n, a.d].filter(x => x != null).reduce((s, x, _, l) => s + x / l.length, 0);
  return { A, n: med("n"), d: med("d"), testes: A.reduce((s, a) => s + a.t.length, 0), ord: [...A].sort((a, b) => b.m - a.m) };
}
/* por que o resultado é este: cada frase só aparece se os números do dia a confirmam */
function relPorques() {
  const I = S(), u = k => I[k]?.pontos.at(-1)[1], sg = k => I[k]?.comp?.sinal, P = [], tenta = f => { try { const x = f(); if (x) P.push(x); } catch { /* sem o dado, sem a frase */ } }, p1 = v => valor(v, "%", 1);
  tenta(() => { const j = u("juros_divida"), n = -u("nominal"), p = u("primario"); return n > 0 && ["O rombo é quase todo de juros.", `Somando tudo, o setor público fica ${p1(n)} do PIB no vermelho em 12 meses. Os juros da dívida custam ${p1(j)} do PIB, e nas outras contas ${p < 0 ? "faltam" : "sobram"} ${p1(Math.abs(p))}.`, j / n > .7]; });
  tenta(() => { const r = ((1 + u("selic") / 100) / (1 + u("ipca_12m") / 100) - 1) * 100; return [r > 5 ? "O dinheiro está muito caro." : r > 0 ? "O juro está acima da inflação." : "O juro está abaixo da inflação.", `A Selic está em ${valor(u("selic"), "%", 2)}. Descontada a inflação, sobram ${p1(r)} ao ano para quem empresta${r > 5 ? ". Isso segura os preços, mas também o crédito e as obras" : ""}.`]; });
  tenta(() => { const a = sg("desemprego") !== "pior" && sg("renda") !== "pior", b = sg("inadimplencia") === "pior" || sg("endividamento") === "pior"; return a && b ? ["Há trabalho, mas as famílias estão apertadas.", `O desemprego é de ${p1(u("desemprego"))} e a renda média é de ${valor(u("renda"), "R$", 0)}. Mesmo assim, as famílias devem ${p1(u("endividamento"))} do que ganham em um ano, e ${p1(u("inadimplencia"))} do crédito está atrasado.`] : !a ? ["O trabalho perdeu força.", `O desemprego é de ${p1(u("desemprego"))} e a renda média é de ${valor(u("renda"), "R$", 0)}.`] : ["O trabalho sustenta as famílias.", `O desemprego é de ${p1(u("desemprego"))}, e as dívidas não pioraram.`]; });
  tenta(() => { const f = u("fbcf"), c = u("pib_4t"); return f < c ? ["O país cresce sem se preparar para crescer mais.", `O PIB subiu ${p1(c)}, mas o investimento em máquinas e obras ${f < 0 ? "caiu" : "subiu só"} ${p1(Math.abs(f))}.`, c > 0] : ["O investimento cresce mais que a economia.", `Máquinas e obras subiram ${p1(f)}, contra ${p1(c)} do PIB. Isso abre espaço para crescer mais adiante.`]; });
  tenta(() => { const Z = comDados(), v = Z.cesta("export", "agora") / Z.tot("export", "agora") * 100, t = D.setores.pib.itens.find(i => i.nome === "Indústria de transformação").cresc; return v > 50 && ["O exterior compra natureza, não fábrica.", `As commodities são ${nf(v, 0)}% das exportações, enquanto a indústria de transformação ${t < 0 ? "encolheu" : "cresceu"} ${p1(Math.abs(t))} em um ano.`]; });
  tenta(() => { const s = D.pobreza.brasil.pobreza, y = Object.keys(s).sort(), [b, a] = y.slice(-2), g = relPos(Object.fromEntries(Object.entries(D.social.mundo.gini).map(([p, x]) => [p, x[1]])), -1), cai = s[a] < s[b]; return [cai ? "A pobreza cai, mas a distância continua." : "A pobreza parou de cair.", `${p1(s[a])} dos brasileiros viviam na pobreza em ${a}, contra ${p1(s[b])} em ${b}. ${g ? `Na desigualdade, o Brasil é o ${g.n - g.pos + 1}º mais desigual entre ${g.n} países do G20 com dado.` : ""}`, !cai || !g || g.s < 1]; });
  return P.filter(x => x[2] !== false);
}
/* o que o mercado espera, pela pesquisa Focus */
function relFuturo() {
  const F = D.focus?.itens; if (!F) return [];
  const a = String(Math.min(...Object.keys(F.pib.anos))), b = String(+a + 1), z = Object.keys(F.pib.anos).sort().at(-1), L = [];
  for (const [k, lim] of [["pib", .1], ["ipca", .1], ["selic", .1], ["divida", .5], ["primario", .05]]) { const x = F[k]; if (!x) continue; const de = x.anos[a] != null ? [a, x.anos[a]] : k === "selic" ? ["hoje", S().selic.pontos.at(-1)[1]] : null; if (!de || x.anos[b] == null) continue; const c = relSinal(x.anos[b] - de[1], lim, x.bom), f = v => valor(v, x.unidade, x.casas); L.push([x.nome, `${f(de[1])} (${de[0]})`, f(x.anos[b]), x.anos[z] == null ? "–" : f(x.anos[z]), c]); }
  return [a, b, z, L];
}
function relMudou() {
  const H = D.historico || []; if (H.length < 2) return null;
  const n = H.at(-1), lim = new Date(new Date(n.data) - 7 * 864e5).toISOString().slice(0, 10), v = H.find(x => x.data >= lim), I = S();
  return { de: v.data, nota: [v.nota, n.nota], l: Object.keys(n.v).filter(k => I[k] && v.v[k] != null && v.v[k] !== n.v[k]).map(k => [I[k], v.v[k], n.v[k]]).filter(([x, p, q]) => valor(p, x.unidade, x.casas) !== valor(q, x.unidade, x.casas)) };
}
function relTitulo(R) { return `Situação ${REL_N[relFaixa(R.n)]}, ${REL_D[relFaixa(R.d)]}`; }
function relatorioResumo() {
  if (!D.indicadores || !D.mundo) return null;
  const R = relConta(); if (R.n == null || R.d == null) return null;
  return `${relTitulo(R)}. O melhor resultado está em ${relMin(R.ord[0].nome)}; o pior, em ${relMin(R.ord.at(-1).nome)}.`;
}
function relatorio() {
  const tit = h("h1", {}, "Relatório final: como está o Brasil"); if (!D.indicadores || !D.mundo) return [tit, vazio()];
  const R = relConta(); if (R.n == null || R.d == null) return [tit, vazio()];
  const { A, ord } = R, topo = ord.slice(0, 3), fim = ord.slice(-3).reverse(), T = relPensadores(), PQ = relPorques(), [a, b, z, F] = relFuturo(), mu = relMudou(), g = D.status?.gerado_em;
  const chave = (x, s) => { const l = x.t.filter(q => q.s === s); return l.length ? `${relMin(l[0].nm)}: ${l[0].tx}` : ""; }, link = x => h("a", { href: "#" + x.aba }, x.nome);
  const lista = (l, s) => h("ul", { class: "lista umacol" }, l.map(x => h("li", {}, h("div", {}, h("b", {}, link(x)), chave(x, s) && h("div", { class: "fraco peq" }, chave(x, s).replace(/^./, c => c.toUpperCase()) + ".")))));
  const conta = s => A.reduce((t, x) => t + x.t.filter(q => q.s === s).length, 0), [bons, neutros, ruins] = [conta(1), conta(0), conta(-1)];
  const parte = (k, v, t) => v ? h("span", { class: k, style: `flex:${v}`, title: t }, String(v)) : null;
  const barra = (n, t) => h("div", { class: "regua" }, h("div", {}, h("span", {}, t), h("b", {}, `${n} de 100`)), h("div", { class: "trilho" }, h("i", { style: `width:${n}%` })));
  const abre = { 22: "O Brasil está bem e segue melhorando.", 21: "O Brasil está bem, mas sem direção única.", 20: "O Brasil está bem, mas começou a piorar.", 12: "O Brasil está no meio do caminho e melhora.", 11: "O Brasil está no meio do caminho: avança em algumas áreas e recua em outras.", 10: "O Brasil está no meio do caminho e perde terreno.", "02": "O Brasil está em situação difícil, mas melhora.", "01": "O Brasil está em situação difícil e ainda sem direção única.", "00": "O Brasil está em situação difícil e piora." }[`${relFaixa(R.n)}${relFaixa(R.d)}`];
  const pior = F?.filter(x => x[4] < 0).map(x => relMin(x[0])), melhor = F?.filter(x => x[4] > 0).map(x => relMin(x[0]));
  const otim = T.filter(x => x.s > 0).map(x => x.nome), pess = T.filter(x => x.s < 0).map(x => x.nome);
  const semNota = [["O dinheiro público", gastosResumo], ["Programas sociais", socialResumo], ["O valor do real", moedaResumo], ["Commodities", commoditiesResumo], ["Energia", energiaResumo], ["BRICS", bricsResumo]].map(([n, f]) => { try { return [n, f()]; } catch { return [n]; } }).filter(x => x[1]);
  return [tit, h("p", { class: "fraco" }, `Escrito automaticamente com os dados de ${g ? `${dt(g.slice(0, 10))}, às ${g.slice(11, 16)}` : "hoje"}. Quando um número muda, o texto e as notas mudam junto.`),
    h("section", { class: "cartao veredito" }, h("div", {}, h("span", { class: "fraco" }, "Conclusão"), h("div", { class: "grande menor" }, abre), h("p", {}, `De ${R.testes} testes em ${A.length} áreas, ${bons} deram bom resultado, ${neutros} ficaram no meio e ${ruins} deram mau resultado.`)),
      h("div", {}, barra(R.n, "Situação hoje"), h("p", { class: "fraco peq" }, "Contra metas, leis, o G20 e a média do Brasil em dez anos."), barra(R.d, "Direção"), h("p", { class: "fraco peq" }, "Contra um ano antes. Em cada régua, 50 é o meio."),
        h("div", { class: "partes" }, parte("melhor", bons, "Bons"), parte("estavel", neutros, "No meio"), parte("pior", ruins, "Ruins")), h("div", { class: "legenda" }, [["#0a7f1c", "Bons"], ["#6d6d6d", "No meio"], ["#c42f30", "Ruins"]].map(([c, t]) => h("span", {}, h("i", { class: "q", style: `background:${c}` }), t))))),
    irPara([["rel-porque", "Por que está assim"], ["rel-areas", "Nota por área"], ["rel-futuro", "Próximos anos"], ["rel-pensa", "O que diriam os economistas"], ["rel-metodo", "Como é feito"]]),
    h("div", { class: "grade dois" }, bloco("Onde o Brasil vai melhor", "As três áreas com maior nota.", lista(topo, 1)), bloco("Por onde o governante deveria começar", "As três áreas com menor nota.", lista(fim, -1))),
    h("h2", { id: "rel-porque" }, "Por que está assim"), h("div", { class: "grade dois" }, PQ.map(([t, x]) => h("section", { class: "cartao" }, h("h3", {}, t), h("p", {}, x)))),
    mu ? [h("h2", {}, `O que mudou desde ${dt(mu.de)}`), mu.l.length ? tabela(["Indicador", "Antes", "Agora"], mu.l.map(([x, p, q]) => [x.nome, valor(p, x.unidade, x.casas), valor(q, x.unidade, x.casas)])) : h("p", {}, "Nenhum dos indicadores nacionais mudou nesses dias. A maioria sai uma vez por mês.")] : null,
    h("h2", { id: "rel-areas" }, "Nota por área"), h("p", { class: "fraco" }, "Da melhor para a pior. Toque em uma área para ver os testes."),
    h("div", { class: "areas" }, ord.map(x => h("details", { class: "cartao" }, h("summary", {}, h("b", {}, x.nome), h("span", { class: "selos" }, relSelo(x.n, REL_N, "Situação"), relSelo(x.d, REL_D, "Direção"))),
      h("ul", { class: "lista umacol" }, x.t.map(q => h("li", {}, h("span", {}, h("span", { class: "sinal " + REL_C[q.s + 1] }, REL_I[q.s + 1]), q.nm), h("span", {}, q.tx)))), h("p", {}, h("a", { href: "#" + x.aba }, "Abrir a aba completa"))))),
    h("details", { class: "cartao", style: "margin-top:16px" }, h("summary", {}, h("b", {}, "Números que entram sem nota")), h("p", { class: "fraco peq" }, "Subir ou descer aqui pode ser bom ou ruim, por isso não contam na conclusão."), semNota.map(([n, t]) => h("p", {}, h("b", {}, n + ". "), t))),
    F?.length ? [h("h2", { id: "rel-futuro" }, "Próximos anos"), h("p", {}, `Os analistas ouvidos pelo Banco Central ${melhor.length ? `esperam melhora de ${a} para ${b} em ${nomes(melhor)}` : `não esperam melhora de ${a} para ${b} em nenhum destes itens`}${pior.length ? `${melhor.length ? " e" : ", mas esperam"} piora em ${nomes(pior)}` : ""}.`),
      tabela(["Previsão", "Agora", b, z, `De ${a} para ${b}`], F.map(x => [x[0], x[1], x[2], x[3], h("span", { class: "sinal " + REL_C[(x[4] ?? 0) + 1] }, ["▼ piora", "● igual", "▲ melhora"][(x[4] ?? 0) + 1])]))] : null,
    h("h2", { id: "rel-pensa" }, "O que os grandes economistas veriam no Brasil de hoje"), h("p", {}, `${otim.length ? `Veriam mais motivos para elogiar: ${nomes(otim)}. ` : ""}${pess.length ? `Veriam mais motivos para criticar: ${nomes(pess)}.` : ""}`),
    h("p", { class: "fraco peq" }, "É um exercício: aplicamos a ideia central de cada um aos números de hoje. Não são frases ditas por eles, e outros estudiosos poderiam ler de outro jeito."),
    Object.entries(ECO_ONDE).map(([k, n]) => [h("h3", { style: "margin-top:20px" }, n), h("section", { class: "cartao" }, h("ul", { class: "lista umacol" }, T.filter(p => p.g === k).map(p => { const [c, t] = relHumor(p); return h("li", {}, h("div", {}, h("b", {}, p.nome), " ", h("span", { class: "sinal " + c }, t), h("div", { class: "fraco peq" }, relLeitura(p)))); })))]),
    h("p", { style: "margin-top:16px" }, h("a", { class: "botao", href: "#economistas" }, "Ver a análise completa e todos os prêmios Nobel")),
    h("h2", { id: "rel-metodo" }, "Como o relatório é feito"), h("p", {}, "Cada teste vale 100 quando é bom, 50 quando fica no meio e 0 quando é ruim. A nota da área é a média dos testes, e a nota do país é a média das áreas, todas com o mesmo peso. De 60 para cima é boa; de 40 a 59, média; abaixo de 40, fraca."),
    h("p", {}, "A situação compara o Brasil com metas oficiais, com limites da lei, com a própria média em dez anos e com o G20. No G20, o primeiro terço dos países é bom e o último é ruim. A direção compara com um ano antes, e no peso no mundo com cinco anos antes."),
    h("p", { class: "fraco" }, `A nota da Visão geral (${D.indicadores.nota}) é outra: mede só a direção de ${Object.values(D.indicadores.contagem).reduce((s, v) => s + v, 0)} indicadores da economia. Ficam sem nota os municípios, porque o PIB deles sai com anos de atraso, e as leis, que o painel lista mas não julga. Alguns dados comparáveis entre países têm um ou mais anos de atraso; o ano de cada um está na aba da área.`)];
}
