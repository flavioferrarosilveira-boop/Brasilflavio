"use strict";
/* Partes profundas do Relatório final: projeções para 1 e 4 anos, contas por lente e a análise de cada área.
   Os cálculos pesados vêm prontos de data/projecoes.json (scripts/projecoes.py); aqui eles viram texto. */
const MES_L = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
const pjQuando = k => { const [a, m] = D.projecoes.alvos[k].split("-"); return `${MES_L[m - 1]} de ${a}`; };
const pjCurto = k => { const [a, m] = D.projecoes.alvos[k].split("-"); return `${MES[m - 1]}/${a}`; };
const pjItem = id => D.projecoes?.itens.find(x => x.id === id);
/* valor com a unidade do item; contagens grandes viram milhões */
function pjV(x, v) {
  if (v == null) return "–";
  if (["vínculos", "famílias", "pessoas"].includes(x.unidade)) return `${nf(v / 1e6, 1)} milhões`;
  if (x.unidade === "GWh") return `${nf(v / 1e3, 0)} mil GWh`;
  if (x.unidade === "mi de barris") return `${nf(v / 1e3, 2)} bilhão de barris`.replace("bilhão", v / 1e3 >= 2 ? "bilhões" : "bilhão");
  return valor(v, x.unidade, x.casas);
}
const pjFaixa = (x, p) => p.min == null ? "" : `${pjV(x, p.min)} a ${pjV(x, p.max)}`;
const pjLargo = p => p.min != null && p.max > 0 && p.min >= 0 && p.max > p.min * 4;
/* chance de o número ir para o lado bom; null quando subir não é bom nem ruim */
const pjBom = (x, p) => !x.bom || p?.sobe == null ? null : x.bom > 0 ? p.sobe : 1 - p.sobe;
const pjSinal = b => b == null ? null : b >= .6 ? 1 : b <= .4 ? -1 : 0;
const PJ_T = ["▼ tende a piorar", "● sem direção clara", "▲ tende a melhorar"];
const pjSelo = b => { const s = pjSinal(b); return s == null ? h("span", { class: "sinal neutro" }, "sem julgamento") : h("span", { class: "sinal " + REL_C[s + 1] }, PJ_T[s + 1]); };
function pjMelhor(x, p) { /* de onde saiu o número */
  return { igual: "valor de hoje, porque nenhum método errou menos", estatistica: "média de quatro métodos", mercado: "previsão do mercado", media: "métodos e mercado, meio a meio", conta: "conta da dívida e mercado" }[p.usa] + (p.metade ? ", junto com o mercado" : p.conta != null && p.usa !== "conta" ? ", junto com a conta da dívida" : "");
}
function pjQuadro(l) {
  return h("div", { class: "projs" }, l.map(x => h("div", { class: "proj" }, h("b", {}, x.nome), h("div", {}, h("span", { class: "fraco peq" }, "Hoje"), h("strong", {}, pjV(x, (x.h["1"] || x.h["4"]).igual))),
    ["1", "4"].map(k => { const p = x.h[k]; return h("div", {}, h("span", { class: "fraco peq" }, pjCurto(k)), p ? [h("strong", {}, pjV(x, p.valor)), p.min != null && h("span", { class: "fraco peq" }, pjFaixa(x, p)), pjLargo(p) && h("span", { class: "fraco peq" }, "(incerteza muito grande)"), x.bom ? pjSelo(pjBom(x, p)) : null] : h("span", { class: "fraco peq" }, "história curta demais")); }))));
}
/* histórico e leque da projeção, em passos de três meses (ou de um ano) */
function pjGrafico(x) {
  const n = m => +m.slice(0, 4) * 12 + +m.slice(5, 7) - 1, un = k => `${Math.floor(k / 12)}-${String(k % 12 + 1).padStart(2, "0")}`, S0 = x.serie, passo = S0.length > 1 ? n(S0.at(-1)[0]) - n(S0.at(-2)[0]) : 3, fim = n(S0.at(-1)[0]), v0 = S0.at(-1)[1], tem = Object.fromEntries(S0), H = [];
  for (let m = n(S0[0][0]); m <= fim; m += passo) H.push([un(m), tem[un(m)] ?? null]); /* mês sem dado vira um vão */
  const pts = [[fim, v0, v0, v0], ...["1", "4"].filter(k => x.h[k]).map(k => [n(x.h[k].alvo), x.h[k].valor, x.h[k].min, x.h[k].max])];
  const em = (m, i) => { for (let j = 1; j < pts.length; j++) if (m <= pts[j][0]) { const [a, b] = [pts[j - 1], pts[j]]; return a[i] == null || b[i] == null ? null : a[i] + (b[i] - a[i]) * (m - a[0]) / (b[0] - a[0]); } return pts.at(-1)[i]; };
  const fut = []; for (let m = fim + passo; m < pts.at(-1)[0] + passo; m += passo) fut.push(m);
  const rot = [...H.map(p => p[0]), ...fut.map(un)], vazioH = H.slice(0, -1).map(() => null), linha = i => [...vazioH, v0, ...fut.map(m => em(m, i))];
  return linhas({ titulo: x.nome, rotulos: rot, altura: 200, fmt: v => pjV(x, v), tickX: r => passo >= 12 || r.slice(5) <= "03" ? r.slice(0, 4) : "", rotuloLongo: r => `${MES[+r.slice(5) - 1]}/${r.slice(0, 4)}`,
    series: [{ nome: "Aconteceu", cor: "var(--s1)", valores: [...H.map(p => p[1]), ...fut.map(() => null)] }, { nome: "Projeção", cor: "var(--s2)", valores: linha(1) }, { nome: "Mínimo provável", cor: "var(--tinta2)", muda: true, valores: linha(2) }, { nome: "Máximo provável", cor: "var(--tinta2)", muda: true, valores: linha(3) }] });
}
/* ---------- onde o Brasil estará ---------- */
function pjConta(k) {
  const l = D.projecoes.itens.filter(x => x.h[k] && x.bom).map(x => [x, pjBom(x, x.h[k])]).filter(q => q[1] != null), c = s => l.filter(q => pjSinal(q[1]) === s).sort((a, b) => s * (b[1] - a[1]));
  return { sobe: c(1), cai: c(-1), meio: c(0), n: l.length };
}
/* o título segue os números que mais pesam na vida do país, não a contagem geral */
const PJ_MAIN = ["pib", "ipca", "selic", "desemprego", "renda", "divida", "nominal", "pobreza"], pjNome = x => relMin(x.nome.split(",")[0]);
function pjTitulo(k) {
  const l = PJ_MAIN.map(pjItem).filter(x => x?.h[k]).map(x => pjSinal(pjBom(x, x.h[k]))), c = s => l.filter(x => x === s).length, [a, b, z] = [c(1), c(-1), c(0)], v = (n, um, dois) => `${n || "nenhum"} ${n > 1 ? dois : um}`;
  return `Dos ${l.length} números principais, ${v(a, "tende a melhorar", "tendem a melhorar")}, ${v(b, "tende a piorar", "tendem a piorar")} e ${v(z, "não tem direção clara", "não têm direção clara")}.`;
}
function pjFrase(k) {
  const F = [], t = f => { try { const x = f(); if (x) F.push(x); } catch { /* sem o dado, sem a frase */ } }, p = id => { const x = pjItem(id); return [x, x.h[k], pjV(x, x.h[k].valor), pjSinal(pjBom(x, x.h[k]))]; };
  t(() => { const [, q, v, s] = p("pib"); return s === 0 ? `A economia pode crescer perto de ${v} em um ano, sem direção clara.` : `A economia deve crescer ${v} em um ano, ${s < 0 ? "menos" : "mais"} que os ${valor(q.igual, "%", 1)} de hoje.`; });
  t(() => { const [, q, v] = p("ipca"), [a, b] = S().ipca_12m.meta; return `A inflação deve ficar em ${v}, ${q.valor > b ? `acima do teto da meta, que é ${valor(b, "%", 1)}` : q.valor < a ? "abaixo do piso da meta" : "dentro da meta"}, e a Selic em ${p("selic")[2]}.`; });
  t(() => { const [, q, v, s] = p("desemprego"); return s === 0 ? `O desemprego pode ficar perto de ${v}, também sem direção clara.` : `O desemprego deve ${s < 0 ? "subir" : "cair"} para ${v}.`; });
  t(() => { const [, q, v] = p("divida"); return `A dívida do governo deve ${q.valor > q.igual ? "subir" : "cair"} de ${valor(q.igual, "%", 1)} para ${v} do PIB.`; });
  t(() => { const [x, q, v, s] = p("pobreza"); return s === 0 ? `A pobreza não tem direção clara: a conta dá ${v}, contra ${pjV(x, q.igual)} hoje, com muita incerteza.` : `A pobreza deve ${s > 0 ? "cair" : "subir"} de ${pjV(x, q.igual)} para ${v}, com muita incerteza.`; });
  return F.join(" ");
}
function pjCartao(k) {
  const c = pjConta(k), ids = ["pib", "ipca", "selic", "desemprego", "divida", "dolar", "pobreza"].map(pjItem).filter(x => x?.h[k]);
  const lis = (l, t) => l.length ? h("p", {}, h("b", {}, t + " "), nomes(l.slice(0, 5).map(q => pjNome(q[0]))) + (l.length > 5 ? `, entre outros (${l.length} no total)` : "") + ".") : null;
  return h("section", { class: "cartao" }, h("h3", {}, k === "1" ? `Daqui a um ano: ${pjQuando(k)}` : `Daqui a quatro anos: ${pjQuando(k)}`), h("p", {}, h("b", {}, pjTitulo(k))), h("p", {}, pjFrase(k)),
    h("div", { class: "partes" }, [["melhor", c.sobe], ["estavel", c.meio], ["pior", c.cai]].map(([s, l]) => l.length ? h("span", { class: s, style: `flex:${l.length}` }, String(l.length)) : null)), h("p", { class: "fraco peq" }, `Somando todos os ${c.n} números: ${c.sobe.length} tendem a melhorar, ${c.meio.length} não têm direção clara e ${c.cai.length} tendem a piorar.`),
    h("ul", { class: "lista umacol" }, ids.map(x => h("li", {}, h("span", {}, x.nome), h("span", {}, h("b", {}, pjV(x, x.h[k].valor)), x.h[k].min != null && h("span", { class: "fraco peq" }, h("br"), `entre ${pjFaixa(x, x.h[k]).replace(" a ", " e ")}`))))), lis(c.sobe, "Tendem a melhorar:"), lis(c.cai, "Tendem a piorar:"));
}
const PJ_CH = [["meta", "Inflação dentro da meta"], ["recessao", "Economia encolhendo em 12 meses"], ["selic10", "Selic abaixo de 10%"], ["desemprego7", "Desemprego acima de 7%"], ["primario", "Governo no azul, sem contar os juros"], ["dolar6", "Dólar acima de R$ 6"]];
function pjChances() {
  const C = D.projecoes.chances, v = D.projecoes.divida, pc = x => x == null ? "–" : x < .05 ? "menos de 5%" : x > .95 ? "mais de 95%" : `${Math.round(x * 20) * 5}%`;
  const l = PJ_CH.filter(([k]) => C["1"][k] != null || C["4"][k] != null).map(([k, t]) => [t, pc(C["1"][k]), pc(C["4"][k])]);
  if (v) l.push([`Dívida acima de 100% do PIB no fim de ${v.anos.at(-1)}`, "–", pc(v.acima100)]);
  return tabela(["O que pode acontecer", pjCurto("1"), pjCurto("4")], l);
}
/* ---------- cinco lentes ---------- */
function pjLentes() {
  const P = D.projecoes, L = P.lentes, V = P.divida, G = [], p1 = v => valor(v, "%", 1), p2 = v => valor(v, "%", 2), lente = (t, sub, fs) => { const l = fs.map(f => { try { return f(); } catch { return null; } }).filter(Boolean); if (l.length) G.push(h("section", { class: "cartao" }, h("h3", {}, t), h("p", { class: "fraco peq" }, sub), l.map(([a, b]) => h("p", {}, h("b", {}, a + " "), b)))); };
  lente("Econômica", "Como emprego, preços, juros e produção se ligam.", [
    () => { const x = L.hiato; return [x.valor < -.5 ? "Há folga na economia." : x.valor > .5 ? "A economia está acima do seu ritmo normal." : "A economia está no seu ritmo normal.", `A atividade está ${p1(Math.abs(x.valor))} ${x.valor < 0 ? "abaixo" : "acima"} da tendência. ${x.valor < -.5 ? "Isso costuma segurar os preços." : x.valor > .5 ? "Isso costuma empurrar os preços." : ""}`]; },
    () => { const x = L.taylor, d = x.selic - x.regra; return [d > 1 ? "O juro está acima do que a regra pede." : d < -1 ? "O juro está abaixo do que a regra pede." : "O juro está perto do que a regra pede.", `A regra de Taylor junta inflação esperada, meta e folga da economia. Com o juro real médio de dez anos (${p1(x.neutro)}), ela daria uma Selic de ${p1(x.regra)}. A de hoje é ${p2(x.selic)}.`]; },
    () => { const x = L.okun; return [pjItem("pib").h["1"].mercado < x.parado ? "O crescimento previsto não segura o emprego." : "O crescimento previsto segura o emprego.", `No histórico, o desemprego parava de subir quando a economia crescia ${p1(x.parado)} ao ano. O mercado espera ${p1(pjItem("pib").h["1"].mercado)} daqui a um ano. O crescimento explica ${nf(x.r2 * 100, 0)}% das mudanças do desemprego.`]; },
    () => { const x = L.trabalho_pobreza; return ["Emprego e pobreza andam juntos.", `Em ${x.anos} anos, cada ponto a mais de desemprego veio com ${nf(Math.abs(x.efeito), 1)} ponto ${x.efeito > 0 ? "a mais" : "a menos"} de pobreza. Isso explica ${nf(x.r2 * 100, 0)}% das mudanças; o resto vem de programas sociais, salários e preços.`]; }]);
  lente("Matemática", "O que acontece se a conta continuar rodando.", [
    () => { const d = V.juro - V.crescimento; return [d > 0 ? "A dívida corre mais que a economia." : "A economia corre mais que a dívida.", `O governo deve pagar ${p1(V.juro)} de juro ao ano, e o PIB em reais deve crescer ${p1(V.crescimento)}. ${d > 0 ? "Com essa diferença, a dívida cresce sozinha." : "Com isso, a dívida pesa menos com o tempo."}`]; },
    () => { const f = V.primario_estavel - V.primario_previsto; return [f > 0 ? "Falta economia para parar a dívida." : "O esforço previsto já para a dívida.", `Para a dívida não subir, o governo precisaria ${V.primario_estavel >= 0 ? "economizar" : "ter no máximo um rombo de"} ${p1(Math.abs(V.primario_estavel))} do PIB por ano, sem os juros. O mercado espera, em média, ${p1(V.primario_previsto)}.`]; },
    () => [`O PIB dobraria em ${L.dobrar.anos} anos.`, `É o tempo no ritmo que o mercado espera, ${p1(L.dobrar.crescimento)} ao ano. A 3% ao ano, seriam 23 anos.`]]);
  lente("Contábil", "De onde vem e para onde vai o dinheiro.", [
    () => { const I = S(), a = -I.nominal.pontos.at(-1)[1], b = -I.primario.pontos.at(-1)[1], j = I.juros_divida.pontos.at(-1)[1]; return ["O balanço do governo.", `O resultado final é um ${a > 0 ? "rombo" : "saldo"} de ${p1(Math.abs(a))} do PIB em 12 meses. Juros: ${p1(j)}. Todo o resto: ${b > 0 ? "rombo" : "saldo"} de ${p1(Math.abs(b))}. De cada R$ 100 de rombo, ${valor(Math.min(100, j / a * 100), "R$", 0)} são juros.`]; },
    () => { const x = L.poupanca; return x.governo < 0 && ["Quem paga o rombo.", `As contas do país sempre fecham. O governo precisa de ${p1(-x.governo)} do PIB. Famílias e empresas cobrem ${p1(x.privado)}, e o exterior, ${p1(x.exterior)}. Esse dinheiro deixa de ir para fábricas e obras.`]; },
    () => { const x = L.liquida; return ["Dívida menos reservas.", `A dívida bruta é de ${p1(x.bruta)} do PIB. As reservas em dólar valem ${p1(x.reservas)}. Descontadas, sobram ${p1(x.resta)}.`]; },
    () => { const Z = socDados(), j = S().juros_divida.pontos.at(-1)[1], s = Z.soma(0) / Z.pibRS * 100; return ["Juros contra programas sociais.", `Os juros custam ${p1(j)} do PIB e os programas sociais, ${p1(s)}: ${nf(j / s, 1)} vezes.`]; }]);
  lente("Financeira", "O que os preços do mercado contam.", [
    () => { const x = L.implicita, m = S().ipca_12m.meta[1]; return [x.inflacao > m ? "O investidor não acredita na meta." : "O investidor acredita na meta.", `Dois títulos do governo que vencem em ${x.vence}, um com taxa fixa e outro ligado à inflação, embutem inflação média de ${p1(x.inflacao)} ao ano. Parte disso é prêmio pelo risco.`]; },
    () => [L.implicita.real > 6 ? "Emprestar ao governo rende muito." : "O juro real do governo.", `O título ligado à inflação paga ${p1(L.implicita.real)} ao ano acima dela. Um projeto privado precisa render mais que isso para valer a pena.`],
    () => { const x = L.risco; return ["Risco e retorno da Bolsa.", `Em um ano, a Bolsa rendeu ${pctS(x.retorno)}, e a Selic média, ${p1(x.selic)}. No caminho, a Bolsa chegou a cair ${p1(Math.abs(x.queda))}. Desde ${x.de.slice(0, 4)}, um ano em cada vinte teve queda de ${p1(Math.abs(x.ruim))} ou mais.`]; },
    () => [`R$ 100 parados valerão R$ ${nf(L.poder.vale, 0)}.`, `É o poder de compra em quatro anos com a inflação que o mercado espera, ${p1(L.poder.inflacao)} no total.`]]);
  lente("Estatística", "Quanto do futuro dá para enxergar.", [
    () => { const l = P.itens.filter(x => x.h["1"]?.erro && x.h["1"].erro_igual), g = l.filter(x => x.h["1"].erro < x.h["1"].erro_igual * .9).length, l4 = P.itens.filter(x => x.h["4"]?.erro && x.h["4"].erro_igual), g4 = l4.filter(x => x.h["4"].erro < x.h["4"].erro_igual * .9).length; return ["Testamos antes de confiar.", `Em ${g} de ${l.length} números, a previsão de um ano errou pelo menos 10% menos do que dizer “fica igual”. Em quatro anos, isso vale para ${g4} de ${l4.length}.`]; },
    () => { const x = pjItem("ipca").h["1"]; return ["O tamanho do erro.", `A previsão de inflação para um ano errou, em média, ${nf(x.erro, 1)} ponto, em ${x.testes} anos testados.`]; },
    () => ["Milhares de futuros.", `Sorteamos ${nf(V.sorteios)} caminhos para a dívida, com choques iguais aos que o país viveu de ${V.historia[0]} a ${V.historia[1]}. Em ${nf(V.cai * 100, 0)}% deles a dívida termina menor que no começo.`]]);
  return h("div", { class: "grade dois" }, G);
}
function pjDivida() {
  const V = D.projecoes.divida; if (!V) return null;
  const rot = [String(V.inicio[0]), ...V.anos], com = l => [V.inicio[1], ...l], pc = v => valor(v, "%", 1), S0 = pjItem("divida")?.serie.filter(p => p[0].endsWith("-12") || p[0].endsWith("-10")) || [];
  const hist = Object.fromEntries(S0.filter(p => p[0].slice(0, 4) < V.inicio[0]).map(p => [p[0].slice(0, 4), p[1]])), ah = Object.keys(hist).sort(), nulo = ah.map(() => null);
  return [h("h2", { id: "rel-divida" }, "A conta que mais pesa: a dívida"), h("p", {}, `Dívida de amanhã = dívida de hoje, mais os juros, menos o que o governo economiza, dividida pelo crescimento da economia. Com as previsões do mercado, ela sai de ${pc(V.inicio[1])} do PIB no fim de ${V.inicio[0]} para ${pc(V.base.at(-1))} em ${V.anos.at(-1)}.`),
    h("div", { class: "grade dois" }, bloco("Caminho provável da dívida", "Em parte do PIB. Oito em cada dez caminhos sorteados ficam entre o mínimo e o máximo.", linhas({ titulo: "Dívida bruta em parte do PIB", rotulos: [...ah, ...rot], fmt: pc, series: [{ nome: "Aconteceu", cor: "var(--s1)", valores: [...ah.map(a => hist[a]), V.inicio[1], ...V.anos.map(() => null)] }, { nome: "Conta com as previsões do mercado", cor: "var(--s2)", valores: [...nulo, ...com(V.base)] }, { nome: "Mínimo provável", cor: "var(--tinta2)", muda: true, valores: [...nulo, ...com(V.p10)] }, { nome: "Máximo provável", cor: "var(--tinta2)", muda: true, valores: [...nulo, ...com(V.p90)] }] })),
      bloco(`E se? A dívida no fim de ${V.anos.at(-1)}`, "Cada linha muda uma coisa e mantém o resto.", barras({ titulo: "Dívida em cada cenário, em parte do PIB", fmt: pc, itens: V.cenarios.map(([nome, v], i) => ({ nome, valor: v, destaque: !i })) })))];
}
/* ---------- análise de cada área ---------- */
const relExtremos = (l, n = 2) => { const o = [...l].sort((a, b) => b[1] - a[1]); return [o.slice(0, n), o.slice(-n).reverse()]; };
const relLista = l => nomes(l.map(([a, v]) => `${relMin(a)} (${pctS(v)})`));
/* cada item: textos com números do dia e, por último, o que decide o resultado */
const RELAREA = {
  "Crescimento": [L => `A economia cresceu ${L.p1(L.u("pib_4t"))} em um ano. Por pessoa, o Brasil produz ${L.c("ppc")[1]}.`, L => `As famílias estão ${L.t("confianca", "confiantes", "com medo de gastar", "divididas")}: ${L.c("confianca")[1]}. ${L.t("invest", "O investimento também cresce, o que ajuda a manter o ritmo.", "O investimento cai, e isso tira força do crescimento futuro.", "O investimento está parado.")}`, "Juro, confiança e investimento decidem se a economia ganha ou perde ritmo."],
  "Investimento": [L => `O país investe ${L.c("taxa")[1]}. Máquinas, obras e inovação variaram ${L.c("invest")[1]}.`, L => `Descontada a inflação, o juro básico é de ${L.c("juro")[1]}, e ${L.t("juro", "o crédito não impede novas obras", "muitos projetos não se pagam", "o crédito pesa nas novas obras")}. De fora, chegaram ${L.c("idp")[1]}.`, "Juro menor, regras estáveis e obras públicas são o que costuma destravar o investimento."],
  "Setores e commodities": [() => { const l = D.setores.pib.itens.filter(i => i.pai || i.nome === "Agropecuária").map(i => [i.nome, i.cresc]), [a, b] = relExtremos(l, 3), c = l.filter(i => i[1] > .2).length; return `Crescem ${c} de ${l.length} setores. Os que mais sobem: ${relLista(a)}. Os que menos sobem ou mais caem: ${relLista(b)}.`; },
    () => { const f = k => relExtremos(D.setores[k].itens.map(i => [i.nome, i.valor])); const [ia, ib] = f("industria"), [sa, sb] = f("servicos"), [ca, cb] = f("comercio"); return `Na indústria, o destaque é ${relLista(ia.slice(0, 1))} e a maior queda, ${relLista(ib.slice(0, 1))}. Nos serviços, ${relLista(sa.slice(0, 1))} e ${relLista(sb.slice(0, 1))}. No comércio, ${relLista(ca.slice(0, 1))} e ${relLista(cb.slice(0, 1))}.`; }, () => commoditiesResumo(), "O campo depende do clima e dos preços lá fora. A indústria depende do juro, do dólar e da concorrência de importados."],
  "Preços": [() => { const g = [...D.inflacao.grupos].sort((a, b) => b.contrib - a.contrib), t = D.inflacao.geral; return `Os preços subiram ${L2(t.ano)} em 12 meses; um ano antes eram ${L2(t.ano_ant)}. Os grupos que mais pesaram: ${nomes(g.slice(0, 3).map(x => `${relMin(x.nome)} (${nf(x.contrib, 1)} ponto)`))}. O que menos pesou: ${relMin(g.at(-1).nome)}.`; }, L => `Comida para casa: ${L.c("alimentos")[1]}. Isso ${L.t("alimentos", "alivia", "aperta", "não muda")} mais quem ganha pouco.`, "Alimentos, dólar, energia e a confiança na meta decidem a inflação."],
  "Juros, crédito e mercado": [L => `Descontada a inflação, o juro básico é de ${L.c("juro")[1]}. As famílias devem ${L.c("endiv")[1]}, e o crédito atrasado é de ${L.c("inad")[1]}.`, () => mercadoResumo(), "A dívida pública e a inflação esperada decidem até onde o juro pode cair."],
  "Moeda": [() => moedaResumo(), L => `O dinheiro que circula e o PIB em reais variaram, nessa ordem, ${L.c("m2")[1]}. ${L.t("m2", "O dinheiro não corre à frente da economia.", "O dinheiro corre à frente da economia, o que pode virar inflação.", "Os dois andam juntos.")}`, "O juro daqui comparado ao dos Estados Unidos, o preço das commodities e as contas do governo mexem com o dólar."],
  "Emprego e renda": [L => `O desemprego é de ${L.c("desemp")[1]}. A renda média é de ${L.c("renda")[1]}, já sem a inflação.`, L => `Vagas com carteira no ano: ${L.c("vagas")[1]}. ${L.t("vagas", "O ritmo de contratação aumentou.", "O ritmo de contratação caiu, sinal de que o mercado de trabalho pode esfriar.", "O ritmo de contratação é parecido.")}`, () => { const s = D.caged.setor.setores.map(x => [x.nome, x.doze]).sort((a, b) => b[1] - a[1]); return `Em 12 meses, quem mais contratou foi ${relMin(s[0][0])} (${vagas(s[0][1])}). Na outra ponta está ${relMin(s.at(-1)[0])} (${vagas(s.at(-1)[1])}).`; }, L => `As mulheres recebem ${L.c("mulheres")[1]}.`, "O crescimento decide as vagas, e a produção por trabalhador decide o salário."],
  "Contas do governo": [() => gastosResumo(), L => `Contando os juros, o resultado é de ${L.c("nominal")[1]}. A dívida está em ${L.c("divida")[1]}. A arrecadação é de ${L.c("arrec")[1]}.`, () => { const G = D.gastos, l = G.areas.filter(a => a.valor[0] > 15000 && a.valor[1] > 5000).map(a => [a.nome, muda(a.valor[0], a.valor[1] * G.inflacao)]), [a, b] = relExtremos(l); return `Entre as áreas grandes, as que mais cresceram além da inflação foram ${relLista(a)}. As que menos cresceram ou mais caíram: ${relLista(b)}.`; }, "Aposentadorias, juros e gastos obrigatórios tomam quase todo o orçamento. Sobra pouco para mudar o rumo rápido."],
  "Assistência social": [() => socialResumo(), () => { const Z = D.social.serie, m = ult(Z.pessoas), b = ult(Z.bpc), v = ult(Z.valor), c = ult(Z.cadastro_baixa); return `O Bolsa Família atende ${nf(Z.pessoas[m] / 1e6, 1)} milhões de pessoas e paga em média ${valor(Z.valor[v] / Z.familias[v], "R$", 0)} por família. O BPC paga um salário mínimo a ${nf(Z.bpc[b] / 1e6, 1)} milhões de idosos pobres e pessoas com deficiência. O Cadastro Único tem ${nf(Z.cadastro_baixa[c] / 1e6, 1)} milhões de famílias de baixa renda.`; },
    () => { const Z = D.social.serie, f = k => { const m = ult(Z[k]); return muda(Z[k][m], Z[k][mesesAntes(m, 12)]); }, a = f("familias"), b = f("bpc"); return `Em um ano, o número de famílias no Bolsa Família mudou ${pctS(a)} e o de pessoas no BPC, ${pctS(b)}. ${b > a + 1 ? "O BPC cresce mais rápido. Ele é obrigatório e sobe junto com o salário mínimo." : ""}`; },
    () => { const b = relBeneficio(), L = D.projecoes?.lentes.poder; return `O benefício médio do Bolsa Família ${b.v < -.5 ? "perdeu" : b.v > .5 ? "ganhou" : "manteve"} ${Math.abs(b.v) <= .5 ? "o poder de compra" : `${valor(Math.abs(b.v), "%", 1)} do poder de compra`} em um ano. ${L ? `Se ficar sem reajuste por quatro anos, cada R$ 100 comprarão o que hoje custa ${valor(L.vale, "R$", 0)}.` : ""}`; },
    () => { const P = pjItem("bpc")?.h["4"], s = pjItem("minimo")?.h["4"]; return P && s && `No BPC, dá para fazer a conta: com ${nf(P.valor / 1e6, 1)} milhões de pessoas e salário mínimo de ${valor(s.valor, "R$", 0)} em dinheiro de hoje, o custo em ${pjCurto("4")} seria de ${valor(P.valor * s.valor * 12 / 1e6, "R$ mi")} por ano. Hoje, seria de ${valor(P.igual * s.igual * 12 / 1e6, "R$ mi")}.`; },
    "O número de famílias depende do emprego e do pente-fino nos cadastros. O valor do benefício depende de decisão do governo e do Congresso, que nenhum modelo prevê."],
  "Pobreza, fome e desigualdade": [() => pobrezaResumo(), L => `Desigualdade: ${L.c("gini")[1]}. Diferença de renda entre o estado mais rico e o mais pobre: ${L.c("regional")[1]}.`, () => { const x = D.projecoes.lentes.trabalho_pobreza, d = pjItem("desemprego").h["1"], v = (d.valor - d.igual) * x.efeito; return `Se o desemprego for para ${valor(d.valor, "%", 1)}, a relação do passado sugere ${nf(Math.abs(v), 1)} ponto ${v > 0 ? "a mais" : "a menos"} de pobreza, antes de contar os programas sociais.`; }, "Emprego, salário mínimo e programas sociais são o que mais mexe com a pobreza."],
  "Serviços públicos": [() => { const G = D.gastos, f = n => { const a = G.areas.find(x => x.nome === n); return a && `${relMin(n)}, ${valor(a.valor[0], "R$ mi")} (${pctS(muda(a.valor[0], a.valor[1] * G.inflacao))})`; }; return `Gasto federal de janeiro a ${MES_L[G.mes - 1]} de ${G.ano}, com a mudança além da inflação: ${nomes(["Saúde", "Educação", "Segurança pública", "Transporte", "Ciência e tecnologia", "Saneamento"].map(f).filter(Boolean))}.`; }, "Estes números mostram dinheiro gasto, não qualidade. Estados e prefeituras pagam a maior parte da escola básica, da polícia e do posto de saúde. O site ainda não mede notas dos alunos nem filas."],
  "Comércio e dinheiro de fora": [L => `No ano, as exportações somam ${L.c("export")[1]}, e o saldo do comércio é de ${L.c("saldo")[1]}.`, L => `Somando serviços e lucros enviados, o país fica com ${valor(L.u("conta_corrente"), "%", 1)} do PIB nas trocas com o mundo. O investimento estrangeiro é de ${L.c("idp")[1]}, e as reservas ${L.c("reservas")[1]}.`, "Preço da soja, do petróleo e do minério, o ritmo da China e o dólar decidem o saldo."],
  "Segurança": [() => segurancaResumo(), () => { const T = segDados().T, f = k => `${relMin(CRIME[k][0])} (${pctS(muda(...T[k].BR))})`; return `Outros crimes em 12 meses: ${nomes(["feminicidio", "estupros", "roubo_veiculo", "furto_veiculo", "carga"].map(f))}.`; }, "Disputas entre facções, trabalho das polícias dos estados e envelhecimento da população pesam na queda ou na alta."],
  "Estados": [() => contasResumo(), L => `Diferença de renda por pessoa entre o estado mais rico e o mais pobre: ${L.c("regional")[1]}. ${L.t("regional", "A distância diminuiu.", "A distância aumentou.", "A distância não mudou.")}`, "Repasses federais, folha de pagamento e acordos de dívida com a União definem a folga de cada governador."],
  "Energia": [() => energiaResumo(), "Chuva nos reservatórios, linhas de transmissão e consumo das casas e das fábricas decidem o preço da luz."],
  "Turismo": [() => turismoResumo(), "Dólar, segurança e número de voos decidem quantos turistas chegam."],
  "Peso no mundo": [() => { const M = D.mundo, a = +M.ano_ref, r = y => rankPib(String(y)), pp = y => M.metricas.pib_pc_ppc.paises.BRA[y]; return `O Brasil é a ${M.posicao_brasil}ª maior economia em ${a}. Pelas previsões do FMI, seria a ${r(a + 1)}ª em ${a + 1} e a ${r(a + 4)}ª em ${a + 4}. O PIB por pessoa, pelo poder de compra, iria de ${valor(pp(a), "US$ PPC", 0)} para ${valor(pp(a + 1), "US$ PPC", 0)} e ${valor(pp(a + 4), "US$ PPC", 0)}, sem descontar a inflação em dólar.`; }, () => bricsResumo(), "O crescimento comparado ao dos outros e o valor do real definem a posição."],
};
const L2 = v => valor(v, "%", 2);
/* benefício médio do Bolsa Família e quanto ele mudou em um ano além da inflação */
function relBeneficio() {
  const Z = D.social.serie, m = ult(Z.valor), a = mesesAntes(m, 12), f = x => Z.valor[x] / Z.familias[x];
  return { hoje: f(m), antes: f(a), v: muda(f(m), f(a) * (1 + S().ipca_12m.pontos.at(-1)[1] / 100)) };
}
function relTextoArea(nome, L) {
  return (RELAREA[nome] || []).map(f => { try { const t = typeof f === "string" ? f : f(L); return t && !/NaN|undefined|null|Infinity/.test(t) ? [t.trim(), typeof f === "string"] : null; } catch { return null; } }).filter(Boolean);
}
function relArea(x, L) {
  const pj = D.projecoes?.itens.filter(i => i.area === x.nome) || [], um = k => { const l = pj.map(i => pjBom(i, i.h[k])).filter(v => v != null); return l.length ? l.reduce((a, b) => a + b, 0) / l.length : null; }, a = um("1"), b = um("4");
  const corpo = h("div", {}), det = h("details", { class: "cartao" }, h("summary", {}, h("b", {}, x.nome), h("span", { class: "selos" }, !x.t.length && h("span", { class: "sinal neutro" }, "Sem nota: gastar mais pode ser bom ou ruim"), relSelo(x.n, REL_N, "Situação"), relSelo(x.d, REL_D, "Último ano"), a != null && h("span", {}, h("span", { class: "fraco peq" }, "Em 1 ano: "), pjSelo(a)), b != null && h("span", {}, h("span", { class: "fraco peq" }, "Em 4 anos: "), pjSelo(b)))), corpo);
  /* só monta ao abrir: são dezoito áreas com gráficos */
  det.addEventListener("toggle", () => { if (!det.open || corpo.firstChild) return;
    const g = pj.find(i => i.bom && i.h["4"]) || pj[0];
    corpo.append(...[h("h4", {}, "Como está"), ...relTextoArea(x.nome, L).map(([t, fixo]) => fixo ? h("p", {}, h("b", {}, "O que decide o futuro: "), t) : h("p", {}, t)),
      ...(pj.length ? [h("h4", {}, "Para onde vai"), pjQuadro(pj), h("p", { class: "fraco peq" }, "Embaixo de cada projeção está a faixa provável: o intervalo que teria acertado oito em cada dez vezes no passado."), h("h4", {}, g.nome), pjGrafico(g)] : x.nome === "Peso no mundo" ? [] : [h("p", { class: "fraco peq" }, "Sem projeção: a história disponível é curta demais para testar uma previsão.")]),
      x.t.length && h("h4", {}, "Os testes da nota"), x.t.length && h("ul", { class: "lista umacol" }, x.t.map(q => h("li", {}, h("span", {}, h("span", { class: "sinal " + REL_C[q.s + 1] }, REL_I[q.s + 1]), q.nm), h("span", {}, q.tx)))), h("p", {}, h("a", { href: "#" + x.aba }, "Abrir a aba completa"))].filter(Boolean));
  });
  return det;
}
/* quanto a previsão errou no passado, contra quem dissesse que nada muda */
function pjAcerto() {
  const f = (x, p) => p?.erro == null || p.erro_igual == null ? null : [p.erro, p.erro_igual], t = (x, p, v) => p.erro_em === "%" ? `${nf(v, 1)}%` : x.unidade.startsWith("%") ? `${nf(v, 1)} ponto${v >= 1.95 ? "s" : ""}` : pjV(x, v), cel = (x, k) => { const p = x.h[k], e = f(x, p); return e ? `${t(x, p, e[0])} contra ${t(x, p, e[1])}` : "–"; };
  const g = x => { const e = f(x, x.h["1"]); return e ? 1 - e[0] / e[1] : -9; }, l = D.projecoes.itens.filter(x => f(x, x.h["1"])).sort((a, b) => g(b) - g(a));
  return h("details", { class: "cartao" }, h("summary", {}, h("b", {}, "Quanto cada previsão errou no passado")), h("p", { class: "fraco peq" }, "Primeiro o erro médio da previsão; depois, o de quem dissesse “fica igual a hoje”. Se os dois são iguais, a previsão não ajuda, e usamos o valor de hoje."),
    tabela(["Número", "Em 1 ano", "Em 4 anos", "Como foi feita"], l.map(x => [x.nome, cel(x, "1"), cel(x, "4"), pjMelhor(x, x.h["1"])])));
}
/* números do dia já com o sinal (bom, médio, ruim), usados nos textos de cada área */
function relBase() {
  const I = S(), u = k => I[k].pontos.at(-1)[1], sg = k => ({ melhor: 1, estavel: 0, pior: -1 })[I[k].comp.sinal], p1 = v => valor(v, "%", 1), va = k => `${valorComp(I[k], I[k].comp.atual)} (${variacao(I[k].comp)} em um ano)`;
  const g20 = (vals, bom) => relPos(vals, bom), fmi = k => { const m = D.mundo.metricas[k]; return Object.fromEntries(grupo().map(p => [p, doAno(m, p)?.[1]])); }, bm = k => Object.fromEntries(Object.entries(D.social.mundo[k]).map(([p, x]) => [p, x[1]]));
  const pob = k => { const s = D.pobreza.brasil[k], [b, a] = Object.keys(s).sort().slice(-2); return [`${p1(s[a])} em ${a} (era ${p1(s[b])} em ${b})`, relSinal(s[a] - s[b], .2, -1)]; }, area = n => { const G = D.gastos, v = G.areas.find(a => a.nome === n).valor, x = muda(v[0], v[1] * G.inflacao); return [`${valor(v[0], "R$ mi")} de jan a ${MES[G.mes - 1]} de ${G.ano} (${pctS(x)}, sem a inflação)`, relSinal(x, 1)]; };
  const real = () => ((1 + u("selic") / 100) / (1 + u("ipca_12m") / 100) - 1) * 100, foco = k => { const a = D.focus.itens[k].anos, y = Object.keys(a).sort(); return [a[y[0]], a[y[1]], y[0], y[1]]; };
  const f = {
    ppc: () => { const v = fmi("pib_pc_ppc"), p = g20(v, 1); return ["PIB por pessoa", `${valor(v.BRA, "US$ PPC", 0)}, ${p.pos}º lugar entre ${p.n} países do G20`, p.s, "a alta produção por pessoa", "a baixa produção por pessoa"]; },
    renda: () => ["Renda média do trabalho", va("renda"), sg("renda"), "o salário que sobe", "o salário que cai"],
    export: () => ["Exportações no ano", va("exportacoes"), sg("exportacoes"), "o mercado maior lá fora", "o mercado menor lá fora"],
    saldo: () => ["Balança comercial no ano", va("balanca"), sg("balanca"), "o saldo maior nas trocas com o mundo", "o saldo menor nas trocas com o mundo"],
    idp: () => ["Investimento estrangeiro no ano", va("idp"), sg("idp"), "o dinheiro de fora que chega às empresas", "o dinheiro de fora que diminui"],
    divida: () => ["Dívida bruta do governo", va("divida_bruta") + ", em % do PIB", sg("divida_bruta"), "a dívida pública em queda", "a dívida pública em alta"],
    nominal: () => ["Resultado do governo, com juros", `${valor(u("nominal"), "%", 2)} do PIB`, relSinal(u("nominal"), .5), "as contas no azul", "o governo que gasta bem mais do que arrecada"],
    arrec: () => ["Arrecadação federal", va("arrecadacao"), sg("arrecadacao"), "a arrecadação em alta", "a arrecadação em queda"],
    juro: () => { const r = real(); return ["Juro básico acima da inflação", `${p1(r)} ao ano (Selic de ${valor(u("selic"), "%", 2)})`, r > 5 ? -1 : r > 3 ? 0 : 1, "o crédito a preço razoável", "o crédito caro demais"]; },
    alimentos: () => { const c = D.inflacao.casa, g = D.inflacao.geral.ano; return ["Comida para casa", `${pctS(c)} em 12 meses, contra ${pctS(g)} da inflação geral`, relSinal(c - g, .2, -1), "a comida que sobe menos que os outros preços", "a comida que sobe mais que os outros preços"]; },
    m2: () => { const c = contaMoeda(), m = c.doze("m2"), p = c.doze("pib"); return ["Dinheiro na economia (M2) e PIB em reais", `${pctS(m)} e ${pctS(p)} em um ano`, relSinal(m - p, .5, -1), "o dinheiro que não cresce mais que a economia", "o dinheiro que cresce mais que a economia"]; },
    desemp: () => ["Desemprego", va("desemprego"), sg("desemprego"), "o desemprego em queda", "o desemprego em alta"],
    vagas: () => { const X = D.caged.setor, p = X.periodo, s = a => Object.entries(X.serie).filter(([k]) => k.startsWith(a) && k.slice(4) <= p.slice(4)).reduce((t, [, v]) => t + v, 0), a = s(p.slice(0, 4)), b = s(String(p.slice(0, 4) - 1)); return ["Vagas com carteira criadas no ano", `${vagas(a)} até ${perIbge(p, "M")} (era ${vagas(b)})`, Math.abs(a - b) < Math.abs(b) * .03 ? 0 : a > b ? 1 : -1, "mais vagas criadas que no ano anterior", "menos vagas criadas que no ano anterior"]; },
    invest: () => ["Investimento em máquinas e obras", `${pctS(u("fbcf"))} em um ano`, relSinal(u("fbcf"), .2), "o investimento em alta", "o investimento em queda"],
    taxa: () => { const m = D.mundo.metricas.investimento, v = Object.fromEntries(grupo().map(p => [p, doAno(m, p)?.[1]])); v.BRA = u("investimento"); const p = g20(v, 1); return ["Parte do PIB que é investida", `${p1(v.BRA)}, ${p.pos}º lugar entre ${p.n} países do G20`, p.s, "um país que investe muito", "um país que investe pouco"]; },
    gini: () => { const v = bm("gini"), p = g20(v, -1); return ["Desigualdade (Gini)", `${nf(v.BRA, 1)}, ${p.n - p.pos + 1}º mais desigual entre ${p.n} países do G20`, p.s, "a riqueza bem dividida", "a riqueza mal dividida"]; },
    regional: () => { const r = Object.values(D.estados.ufs).map(x => x.m.renda_pc).filter(x => x?.[0] && x[1]), q = i => Math.max(...r.map(x => x[i])) / Math.min(...r.map(x => x[i])); return ["Renda do estado mais rico e do mais pobre", `${nf(q(0), 1)} vezes (era ${nf(q(1), 1)})`, relSinal(q(0) - q(1), .05, -1), "os estados que se aproximam", "os estados que se afastam"]; },
    endiv: () => ["Dívida das famílias", `${p1(u("endividamento"))} da renda de um ano (era ${p1(I.endividamento.comp.anterior)})`, sg("endividamento"), "as famílias menos endividadas", "as famílias mais endividadas"],
    inad: () => ["Crédito atrasado", va("inadimplencia"), sg("inadimplencia"), "o calote em queda", "o calote em alta"],
    confianca: () => ["Confiança do consumidor", `${nf(u("confianca"), 1)} pontos; acima de 100 é otimismo`, relSinal(u("confianca") - 100, 1), "a família confiante", "a família com medo de gastar"],
    reservas: () => { const p = Object.fromEntries(I.importacoes.pontos.map(([m, v]) => [m.slice(0, 7), v])), k = u("reservas") / (soma12(p, ult(p)) / 12); return ["Reservas em dólar", `pagam ${nf(k, 0)} meses de importação`, k >= 3 ? 1 : -1, "o bom colchão de dólares", "o colchão de dólares pequeno"]; },
    mulheres: () => { const s = D.genero.pnad.salario, t = Object.keys(s).sort(), a = s[t.at(-1)], b = s[t.at(-5)], q = x => x[1] / x[0] * 100; return ["Salário das mulheres", `${nf(q(a), 0)}% do salário dos homens no ${perIbge(t.at(-1).slice(0, 4) + t.at(-1).slice(4), "T")} (era ${nf(q(b), 0)}%)`, q(a) >= 95 ? 1 : -1, "mulheres e homens com salários parecidos", "as mulheres que ganham menos que os homens"]; },
  };
  const visto = {}, c = k => { if (!(k in visto)) { try { const x = f[k](); visto[k] = x[2] == null || /NaN|undefined/.test(x[1]) ? null : [...x, k]; } catch { visto[k] = null; } } return visto[k]; };
  /* t: escolhe a frase conforme o sinal do dia; sem o dado, a explicação inteira é omitida */
  const t = (k, bom, ruim, meio) => { const x = c(k); if (!x) throw 0; return x[2] > 0 ? bom : x[2] < 0 ? ruim : meio ?? ruim; };
  return { c, t, u, p1, real };
}
