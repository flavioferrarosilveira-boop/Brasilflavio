"use strict";
/* Aba Empresas e a parte "Mulheres e homens" da aba Emprego. Pares sempre na ordem [homens, mulheres]. */
const HM = [["Homens", "var(--s3)"], ["Mulheres", "var(--s2)"]], reais = v => valor(v, "R$", 0), pct1 = v => valor(v, "%", 1);
const menos = p => (1 - p[1] / p[0]) * 100; /* quanto as mulheres recebem a menos */
const mil = v => v == null ? "–" : v >= 1e6 ? `${nf(v / 1e6, 1)} mi` : v >= 1e4 ? `${nf(v / 1e3, 0)} mil` : nf(v, 0);
const linhasHM = (t, serie, fmt, desde = 0) => { const k = Object.keys(serie).sort().slice(desde); return linhas({ titulo: t, rotulos: k, rotuloLongo: q => perIbge(q, "T"), tickX: q => q.endsWith("01") ? q.slice(0, 4) : "", altura: 260, fmt, series: HM.map(([nome, cor], i) => ({ nome, cor, valores: k.map(q => serie[q][i]) })) }); };
function generoResumo() {
  const G = D.genero; if (!G?.pnad) return null;
  const t = ult(G.pnad.salario), s = G.pnad.salario[t], d = menos(s);
  return `As mulheres ganham em média ${reais(s[1])} por mês, e os homens, ${reais(s[0])}. ` + (d > 0 ? `Elas recebem ${pct1(d)} a menos.` : `Elas recebem ${pct1(-d)} a mais.`);
}
function genero() {
  const G = D.genero, P = G?.pnad, V = G?.vagas, E = D.empresas?.porte; if (!P) return [];
  const t = ult(P.salario), s = P.salario[t], q = k => P[k][ult(P[k])], antes = P.salario[`${t.slice(0, 4) - 1}${t.slice(4)}`], ini = Object.keys(P.salario).sort()[0], pp = v => `${nf(Math.abs(v), 1)} ponto${Math.abs(v) >= 1.95 ? "s" : ""}`;
  const out = [h("h2", { id: "emp-genero" }, "Mulheres e homens"), h("p", {}, generoResumo() + (antes ? ` Um ano antes, a diferença era de ${pct1(menos(antes))}.` : ""))];
  out.push(h("div", { class: "grade kpi" }, cartaz("Salário das mulheres", reais(s[1]), `${nf(s[1] / s[0] * 100, 0)}% do salário dos homens`), cartaz("Salário dos homens", reais(s[0]), perIbge(t, "T")), cartaz("Desemprego das mulheres", pct1(q("desemprego")[1]), `homens: ${pct1(q("desemprego")[0])}`), cartaz("Mulheres trabalhando", mil(q("ocupados")[1] * 1000), `homens: ${mil(q("ocupados")[0] * 1000)}`)));
  if (V) {
    const p = V.periodo, a = V.anos[p], b = V.anos[p - 100], quem = x => x[1] > x[0] ? "das mulheres" : "dos homens", sal = V.admissao;
    out.push(h("h3", { style: "margin-top:20px" }, "Quem ganhou mais vagas com carteira"), h("p", {}, `De ${JANA(p)}, o saldo ${quem(a)} foi o maior: ${vagas(a[1])} vagas para elas e ${vagas(a[0])} para eles.` + (V.mes ? ` Só em ${perIbge(p, "M")}: ${vagas(V.mes[1])} para elas e ${vagas(V.mes[0])} para eles.` : "")),
      tabela(["Contratações menos demissões", "Mulheres", "Homens", "Parte das mulheres"], [[`Jan–${MES[+p.slice(4) - 1]} de ${p.slice(0, 4)}`, a], b && [`Jan–${MES[+p.slice(4) - 1]} de ${p.slice(0, 4) - 1}`, b], ...Object.keys(V.anos).filter(k => k.endsWith("12") && k !== p).sort().reverse().map(k => [`Ano de ${k.slice(0, 4)}`, V.anos[k]]), V.mes && [`Só ${perIbge(p, "M")}`, V.mes]].filter(Boolean).map(([n, x]) => [n, vagas(x[1]), vagas(x[0]), x[0] > 0 && x[1] > 0 ? `${nf(x[1] / (x[0] + x[1]) * 100, 0)}%` : "–"])),
      h("p", { class: "fraco peq", style: "margin-top:8px" }, "O relatório do Ministério só publica o saldo por sexo. Por isso, ainda não dá para dizer aqui quantas mulheres e quantos homens foram contratados e demitidos, em separado."),
      sal && h("p", {}, `Quem foi contratado em ${perIbge(p, "M")} entrou ganhando ${reais(sal[1])}, se mulher, e ${reais(sal[0])}, se homem: ${pct1(menos(sal))} a menos para elas.`));
  }
  out.push(h("div", { class: "grade dois" }, bloco("Salário médio", "Todos os trabalhos, com e sem carteira, já sem a inflação.", linhasHM("Salário médio de homens e mulheres", P.salario, reais)), bloco("Desemprego", "De cada 100 pessoas que trabalham ou procuram trabalho.", linhasHM("Desemprego de homens e mulheres", P.desemprego, pct1))));
  const dif = (k, bom) => { const x = q(k), d = x[1] - x[0]; return [pct1(x[1]), pct1(x[0]), `${d > 0 ? "+" : "−"}${pp(d)}`]; }, ho = q("horas"), ca = q("casa");
  out.push(h("h3", { style: "margin-top:20px" }, "Lado a lado"), tabela(["No trabalho", "Mulheres", "Homens", "Diferença delas"], [["Trabalham ou procuram trabalho", ...dif("participacao")], ["Desemprego", ...dif("desemprego")], ["Sem carteira ou sem registro", ...dif("informal")], ["Horas de trabalho pago por semana", nf(ho[1], 1), nf(ho[0], 1), `${ho[1] > ho[0] ? "+" : "−"}${nf(Math.abs(ho[1] - ho[0]), 1)} horas`], ca && [`Horas cuidando da casa e da família por semana (${ult(P.casa)})`, nf(ca[1], 1), nf(ca[0], 1), `${ca[1] > ca[0] ? "+" : "−"}${nf(Math.abs(ca[1] - ca[0]), 1)} horas`]].filter(Boolean)),
    ca && h("p", { style: "margin-top:10px" }, `Elas trabalham ${nf(ho[0] - ho[1], 1)} horas a menos no emprego e ${nf(ca[1] - ca[0], 1)} horas a mais em casa. Por hora paga, recebem cerca de ${pct1((1 - (s[1] / ho[1]) / (s[0] / ho[0])) * 100)} a menos que eles.`));
  if (E) {
    const l = Object.entries(E.setores).filter(([, x]) => x.salario_sexo.every(Boolean)).map(([k, x]) => [k, menos(x.salario_sexo), x]).sort((a, b) => b[1] - a[1]), par = l.map(([k, , x]) => [k, x.empregados[1] / (x.empregados[0] + x.empregados[1]) * 100]).sort((a, b) => b[1] - a[1]), inv = l.filter(x => x[1] < 0);
    out.push(h("div", { class: "grade dois" }, bloco("Quanto elas ganham a menos em cada setor", `Só empregados de empresas, em ${E.ano}.` + (inv.length ? ` Número negativo: elas ganham mais.` : ""), barras({ titulo: "Diferença de salário por setor", fmt: pct1, corResto: "var(--s2)", itens: l.map(([nome, v]) => ({ nome, valor: v })) })),
      bloco("Parte de mulheres em cada setor", `De cada 100 empregados de empresas, em ${E.ano}.`, barras({ titulo: "Parte de mulheres por setor", fmt: v => nf(v, 0) + "%", corResto: "var(--s2)", itens: par.map(([nome, v]) => ({ nome, valor: v })) }))));
  }
  const uf = Object.entries(P.salario_uf).map(([k, x]) => [D.estados?.ufs[k]?.nome || k, menos(x), x]).sort((a, b) => b[1] - a[1]);
  out.push(h("details", { class: "cartao", style: "margin-top:16px" }, h("summary", {}, h("b", {}, "Diferença de salário em cada estado")), h("p", {}, `A maior diferença está em ${uf[0][0]} (${pct1(uf[0][1])} a menos para elas) e a menor em ${uf.at(-1)[0]} (${pct1(Math.abs(uf.at(-1)[1]))} ${uf.at(-1)[1] < 0 ? "a mais" : "a menos"}).`), tabela(["Estado", "Mulheres", "Homens", "Elas ganham"], uf.map(([n, d, x]) => [n, reais(x[1]), reais(x[0]), `${pct1(Math.abs(d))} ${d < 0 ? "a mais" : "a menos"}`]))),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "A comparação é entre médias: não desconta profissão, cargo, estudo nem horas. Mostra o tamanho da distância, não a causa. Fontes: IBGE, ", elo("salário", "https://sidra.ibge.gov.br/tabela/5436"), ", ", elo("desemprego e participação", "https://sidra.ibge.gov.br/tabela/4093"), ", ", elo("horas em casa", "https://sidra.ibge.gov.br/tabela/10566"), " e ", elo("cadastro de empresas", "https://sidra.ibge.gov.br/tabela/7528"), V && ["; ", elo("Ministério do Trabalho, Novo Caged", V.pagina), " (vagas)"], "."));
  return out;
}

/* ---------- Empresas ---------- */
let empresaUF = "";
const PORTE_G = { MEI: ["Microempreendedor individual (MEI)", "Quem trabalha por conta própria, com imposto simplificado"], Micro: ["Microempresa", "Menor faixa de faturamento, fora o MEI"], Pequena: ["Empresa de pequeno porte", "Faixa seguinte de faturamento"], Demais: ["Média, grande e outras", "O governo junta médias, grandes e tipos sem porte, como cooperativas"] };
const PORTE_I = { Micro: "até 9 pessoas", Pequena: "10 a 49 pessoas", "Média": "50 a 249 pessoas", Grande: "250 pessoas ou mais" };
const mapaSoma = (f = m => m.br) => { const M = D.empresas.mapa.meses; return [0, 1].map(i => Object.values(M).reduce((s, m) => s + f(m)[i], 0)); };
function empresasResumo() {
  const M = D.empresas?.mapa; if (!M) return null;
  const [a, f] = M.meses[M.mes].br;
  return `Em ${perIbge(M.mes, "M")}, abriram ${mil(a)} empresas e fecharam ${mil(f)}: ${nf(f / a * 100, 0)} fechadas para cada 100 abertas. O país tem ${mil(M.meses[M.mes].br[2])} de empresas ativas.`.replace(/ mi de/, " milhões de");
}
function empresas() {
  const X = D.empresas, M = X?.mapa, P = X?.porte, W = X?.vida, tit = h("h1", {}, "Empresas que abrem e fecham");
  if (!M && !P && !W) return [tit, vazio()];
  const out = [tit, h("p", {}, empresasResumo()), irPara([M && ["em-abre", "Abrem e fecham"], (P || M?.porte) && ["em-porte", "Por porte"], W && ["em-vida", "Quem nasce e quem morre"], M && ["em-uf", "Por estado"], M && ["em-cid", "Cidades"], P && ["em-setor", "Por setor"]].filter(Boolean))];
  const sinal = v => (v > 0 ? "+" : v < 0 ? "−" : "") + mil(Math.abs(v));
  if (M) {
    const ms = Object.keys(M.meses).sort(), [A, F] = mapaSoma(), u = M.meses[M.mes].br, mei = M.porte ? M.porte.MEI / Object.values(M.porte).reduce((a, b) => a + b, 0) * 100 : null;
    out.push(h("h2", { id: "em-abre" }, "Quantas abrem e quantas fecham"), h("div", { class: "grade kpi" }, cartaz("Abertas no mês", mil(u[0]), perIbge(M.mes, "M")), cartaz("Fechadas no mês", mil(u[1]), perIbge(M.mes, "M")), cartaz("Saldo no mês", sinal(u[0] - u[1]), "abertas menos fechadas"), cartaz("Empresas ativas", mil(u[2]), mei ? `${nf(mei, 0)}% são MEI` : perIbge(M.mes, "M"))),
      h("div", { style: "margin-top:16px" }, tabela(["Mês", "Abertas", "Fechadas", "Saldo", "Fechadas para cada 100 abertas"], [...ms].reverse().map(k => { const [a, f] = M.meses[k].br; return [perIbge(k, "M"), nf(a, 0), nf(f, 0), vagas(a - f), nf(f / a * 100, 0)]; }).concat(ms.length > 1 ? [[`Soma de ${ms.length} meses`, nf(A, 0), nf(F, 0), vagas(A - F), nf(F / A * 100, 0)]] : []))),
      h("p", { class: "fraco peq", style: "margin-top:8px" }, `A conta inclui o MEI, que é a maioria. Por isso abrir e fechar é tão comum. O governo publica estas planilhas desde ${perIbge(ms[0], "M")}, então ainda não dá para comparar com um ano antes.`));
  }
  if (P || M?.porte) out.push(h("h2", { id: "em-porte" }, "Micro, pequena, média e grande"));
  if (P) {
    const T = P.total, l = Object.entries(P.portes), pe = (a, b) => `${nf(a / b * 100, a / b < .01 ? 1 : 0)}%`, g = P.portes.Grande, mi = P.portes.Micro;
    out.push(h("p", {}, `Pelo número de pessoas, as micro são ${pe(mi.empresas, T.empresas)} das empresas e ocupam ${pe(mi.pessoas, T.pessoas)} dos trabalhadores. As grandes são só ${pe(g.empresas, T.empresas)}, mas ocupam ${pe(g.pessoas, T.pessoas)} e pagam ${nf(g.salario / mi.salario, 1)} vezes o salário das micro.`),
      tabela(["Porte", "Empresas", "Parte do total", "Pessoas ocupadas", "Parte do total", "Salário médio", "Salário delas", "Salário deles"], l.map(([k, x]) => [h("span", {}, h("b", {}, k), h("br"), h("span", { class: "fraco peq" }, PORTE_I[k])), nf(x.empresas, 0), pe(x.empresas, T.empresas), mil(x.pessoas), pe(x.pessoas, T.pessoas), reais(x.salario), reais(x.salario_sexo[1]), reais(x.salario_sexo[0])])),
      h("p", { class: "fraco peq", style: "margin-top:8px" }, `Fotografia do IBGE no fim de ${P.ano}. Só conta empresas com atividade comprovada, por isso a maior parte dos MEI fica de fora.`));
  }
  if (M?.porte) {
    const t = Object.values(M.porte).reduce((a, b) => a + b, 0), dn = k => { const d = M.donos?.[k]; return d ? `${nf(d[1] / (d[0] + d[1]) * 100, 0)}%` : "–"; };
    out.push(h("h3", { style: "margin-top:20px" }, "Pelo registro no governo"), h("p", { class: "fraco peq" }, `Aqui o porte é o que o dono declarou, pelo faturamento, e o MEI entra. ${perIbge(M.porte_mes, "M")}.`),
      tabela(["Porte declarado", "Empresas ativas", "Parte do total", "Ligadas a mulheres"], Object.entries(PORTE_G).map(([k, [n, e]]) => [h("span", {}, h("b", {}, n), h("br"), h("span", { class: "fraco peq" }, e)), nf(M.porte[k], 0), `${nf(M.porte[k] / t * 100, 0)}%`, dn(k)])));
  }
  if (W) {
    const Y = W.tamanho, am = ult(Y.Total.morrem), an = ult(Y.Total.nascem), F = ["1 a 9", "10 a 49", "50 ou mais"], NOME = { "1 a 9": "Micro (1 a 9 empregados)", "10 a 49": "Pequena (10 a 49)", "50 ou mais": "Média e grande (50 ou mais)", Total: "Todas" }, tx = (f, q, y) => Y[f][q][y] / Y[f].total[y] * 100;
    const co = Object.keys(W.sobrevive).sort(), c5 = co.find(k => W.sobrevive[k].Total?.[4] != null);
    out.push(h("h2", { id: "em-vida" }, "Quais nascem e quais morrem, por porte"), h("p", {}, `Entre as empresas com empregados, as menores morrem mais. Em ${am}, fecharam ${nf(tx("1 a 9", "morrem", am), 1)} de cada 100 micro, ${nf(tx("10 a 49", "morrem", am), 1)} de cada 100 pequenas e ${nf(tx("50 ou mais", "morrem", am), 1)} de cada 100 médias e grandes.`),
      tabela(["Porte", `Nasceram em ${an}`, `Nasceram em ${am}`, `Morreram em ${am}`, "Mortes para cada 100 nascimentos"], [...F, "Total"].map(f => [NOME[f], nf(Y[f].nascem[an], 0), nf(Y[f].nascem[am], 0), nf(Y[f].morrem[am], 0), nf(Y[f].morrem[am] / Y[f].nascem[am] * 100, 0)])),
      h("div", { class: "grade dois" }, bloco("Nascimentos e mortes por ano", "Empresas com pelo menos um empregado.", (() => { const k = Object.keys(Y.Total.nascem).sort(); return linhas({ titulo: "Nascimentos e mortes de empresas", rotulos: k, altura: 260, fmt: mil, series: [{ nome: "Nasceram", cor: "var(--s1)", valores: k.map(y => Y.Total.nascem[y]) }, { nome: "Morreram", cor: "var(--s2)", valores: k.map(y => Y.Total.morrem[y] ?? null) }] }); })()),
        c5 && bloco("Quantas continuam abertas", `De cada 100 que nasceram em ${c5}, quantas ainda funcionavam anos depois.`, linhas({ titulo: "Sobrevivência das empresas", rotulos: ["Início", "1 ano", "2 anos", "3 anos", "4 anos", "5 anos"], altura: 260, fmt: v => nf(v, 0) + "%", series: F.map((f, i) => ({ nome: NOME[f], cor: ["var(--s2)", "var(--s1)", "var(--s3)"][i], valores: [100, ...W.sobrevive[c5][f]] })) }))),
      h("p", { class: "fraco peq" }, `O IBGE só confirma uma morte quando a empresa passa dois anos sem voltar. Por isso as mortes vão até ${am} e os nascimentos até ${an}.`));
  }
  if (M) {
    const nome = k => D.estados?.ufs[k]?.nome || k, pop = k => D.estados?.ufs[k]?.m.populacao?.[0], us = Object.keys(M.ufs), l = us.map(k => { const [a, f] = mapaSoma(m => m.ufs[k]); return [k, a, f, f / a * 100, pop(k) ? M.ufs[k][2] / pop(k) * 1000 : null]; }), x = l.find(q => q[0] === empresaUF), u = M.ufs[empresaUF], ord = [...l].sort((a, b) => a[3] - b[3]), n = Object.keys(M.meses).length;
    out.push(h("h2", { id: "em-uf" }, "Por estado"), h("p", {}, `Nos últimos ${n} meses, ${nome(ord[0][0])} teve a melhor conta: ${nf(ord[0][3], 0)} fechadas para cada 100 abertas. A pior foi a de ${nome(ord.at(-1)[0])}: ${nf(ord.at(-1)[3], 0)}.`), h("div", { class: "filtros" }, seletor("Estado", us.map(k => [k, nome(k)]).sort((a, b) => a[1].localeCompare(b[1])), empresaUF, v => { empresaUF = v; desenhar(false); })),
      so(x, "Escolha um estado para ver os números dele.", () => h("div", { class: "grade kpi" }, cartaz(`Abertas em ${n} meses`, mil(x[1]), nome(empresaUF)), cartaz(`Fechadas em ${n} meses`, mil(x[2]), `${nf(x[3], 0)} para cada 100 abertas`), cartaz("Empresas ativas", mil(u[2]), x[4] ? `${nf(x[4], 0)} por mil habitantes` : ""), u[3] ? cartaz("Tempo para abrir", `${nf(u[3], 0)} horas`, `média de ${perIbge(M.mes, "M")}`) : null)),
      h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Fechadas para cada 100 abertas"), h("p", { class: "fraco peq" }, "Quanto menor, melhor. Acima de 100, mais empresas fecham do que abrem."), barras({ titulo: "Fechadas para cada 100 abertas", linha: 24, corResto: semDestaque(empresaUF), fmt: v => nf(v, 0), itens: ord.map(q => ({ nome: nome(q[0]), valor: q[3], destaque: q[0] === empresaUF })) })),
      h("h2", { id: "em-cid" }, "Cidades com mais empresas"), tabela(["Cidade", "Empresas ativas", "Abertas no mês", "Fechadas no mês"], Object.entries(M.cidades).map(([k, v]) => [k, nf(v[2], 0), nf(v[0], 0), nf(v[1], 0)])));
  }
  if (P) {
    const vs = W?.setor || {}, l = Object.entries(P.setores).sort((a, b) => b[1].empresas - a[1].empresas), r = Object.entries(vs).filter(([, v]) => v.nascem && v.morrem).map(([k, v]) => [k, v.morrem / v.nascem * 100]).sort((a, b) => b[1] - a[1]);
    out.push(h("h2", { id: "em-setor" }, "Por setor"), r.length ? h("p", {}, `Em ${W.ano_setor}, a relação mais difícil foi em ${relMin(r[0][0])}: ${nf(r[0][1], 0)} empresas mortas para cada 100 que nasceram. A melhor foi em ${relMin(r.at(-1)[0])}: ${nf(r.at(-1)[1], 0)}.`) : null,
      tabela(["Setor", `Empresas em ${P.ano}`, "Pessoas ocupadas", "Salário médio", ...(r.length ? [`Mortes para cada 100 nascimentos em ${W.ano_setor}`] : [])], l.map(([k, v]) => [k, nf(v.empresas, 0), mil(v.pessoas), reais(v.salario), ...(r.length ? [vs[k]?.nascem && vs[k]?.morrem ? nf(vs[k].morrem / vs[k].nascem * 100, 0) : "–"] : [])])));
  }
  out.push(h("p", { class: "fraco peq", style: "margin-top:12px" }, "As duas fontes contam coisas diferentes: o governo conta todo registro ativo; o IBGE conta empresas que mostraram atividade. Por isso os totais não batem. Fontes: ", M && [elo("Ministério do Empreendedorismo, Mapa de Empresas", M.pagina), "; "], "IBGE, ", elo("Cadastro Central de Empresas", "https://sidra.ibge.gov.br/tabela/7528"), ", ", elo("nascimentos e mortes", "https://sidra.ibge.gov.br/tabela/9924"), " e ", elo("sobrevivência", "https://sidra.ibge.gov.br/tabela/9949"), "."));
  return out;
}
