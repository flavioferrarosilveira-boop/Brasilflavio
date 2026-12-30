"use strict";
/* Visão geral: termômetro da vida do brasileiro. Cada item vale de 0 (pior mês desde 2016) a 100 (melhor mês); a nota é a média simples. */
const TERMO_INICIO = "2016-02";
const termoFaixa = n => n >= 60 ? "boa" : n >= 40 ? "regular" : "ruim";
const termoPct = (l, q) => { const o = [...l].sort((a, b) => a - b); return o[Math.round((o.length - 1) * q)]; };
function termoConta() {
  const I = S(), ip = D.moeda?.series.ipca.pontos, mn = D.moeda?.series.minimo.pontos, pb = D.pobreza?.brasil.pobreza; if (!ip) return null;
  const ix = precosDesde(ip), fim = ult(ix), meses = Object.keys(ix).sort().filter(m => m >= TERMO_INICIO), de = k => I[k] && Object.fromEntries(I[k].pontos.map(([m, v]) => [m.slice(0, 7), v]));
  const real = mn && Object.fromEntries(meses.filter(m => mn[m]).map(m => [m, mn[m] * ix[fim] / ix[m]])), anual = pb && Object.fromEntries(meses.filter(m => pb[m.slice(0, 4)] != null).map(m => [m, pb[m.slice(0, 4)]]));
  const itens = [["Desemprego", de("desemprego"), -1, v => valor(v, "%", 1), "emprego"], ["Renda do trabalho", de("renda"), 1, v => valor(v, "R$", 0), "emprego"], ["Inflação em 12 meses", de("ipca_12m"), -1, v => valor(v, "%", 1), "inflacao"], ["Salário mínimo", real, 1, v => valor(v, "R$", 0), "moeda"],
    ["Dívida das famílias", de("endividamento"), -1, v => `${valor(v, "%", 1)} da renda`, "indicadores"], ["Contas em atraso", de("inadimplencia"), -1, v => `${valor(v, "%", 1)} do crédito`, "indicadores"], ["Pobreza", anual, -1, v => `${valor(v, "%", 1)} das pessoas`, "pobreza"]].filter(x => x[1]).map(([nome, pts, bom, fmt, aba]) => {
    let u = null; const v = meses.map(m => u = pts[m] ?? u), ok = v.filter(x => x != null), a = Math.min(...ok), b = Math.max(...ok);
    return { nome, fmt, aba, valores: v, ate: ult(Object.fromEntries(meses.filter(m => pts[m] != null).map(m => [m, 1]))), notas: v.map(x => x == null || a === b ? null : (bom > 0 ? x - a : b - x) / (b - a) * 100) };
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
  const mud = x => x.notas.at(-1) - x.notas.at(-13), nomes2 = l => l.map(x => x.nome.toLowerCase()).join(" e "), alto = T.itens.filter(x => x.notas.at(-1) >= 60).sort((x, y) => y.notas.at(-1) - x.notas.at(-1)).slice(0, 2), baixo = T.itens.filter(x => x.notas.at(-1) < 40).sort((x, y) => x.notas.at(-1) - y.notas.at(-1)).slice(0, 2);
  const fut = Array.from({ length: 12 }, (_, i) => mesesAntes(ultimo, -(i + 1))), rot = [...T.meses, ...fut], k = T.meses.length - 1, C = T.cenarios, ramo = v => rot.map((_, i) => i < k ? null : T.hoje + (v - T.hoje) * (i - k) / 12);
  const F = D.focus?.itens, ano = String(+ultimo.slice(0, 4) + 1), pe = F?.pib?.anos, ie = F?.ipca?.anos, cartC = (t, v, tx) => cartaz(t, `${Math.round(v)} de 100`, tx);
  const mk = (v, t, forte) => h("div", { class: "termo-marca" + (forte ? " forte" : ""), style: `left:${v}%` }, h("b", {}, t));
  return [h("h2", { id: "termometro" }, "Termômetro: a vida do brasileiro está melhorando?"),
    h("section", { class: "cartao" }, h("div", { class: "termo-topo" }, h("div", {}, h("span", { class: "fraco" }, "Hoje a situação está"), h("div", { class: "termo-grande" }, `${fx}, ${rumo === "parada" ? "mas parada".replace(fx === "ruim" ? "mas " : "", fx === "ruim" ? "e " : "") : (fx === "boa") === (rumo === "melhorando") ? `e ${rumo}` : `mas ${rumo}`}`)),
      h("div", {}, h("div", { class: "num" }, `${n} de 100`), h("div", { class: "fraco peq" }, `Era ${a} um ano antes`))),
      h("div", { class: "termo", role: "img", "aria-label": `Nota ${n} de 100. Um ano antes, ${a}.` }, h("div", { class: "termo-barra" }, h("span", { class: "pior", style: "flex:40" }, "Ruim"), h("span", { class: "estavel", style: "flex:20" }, "Regular"), h("span", { class: "melhor", style: "flex:40" }, "Boa")), mk(n, "Hoje", true)),
      h("p", {}, (alto.length ? `Ajuda: ${nomes2(alto)}. ` : "") + (baixo.length ? `Atrapalha: ${nomes2(baixo)}.` : "")),
      h("p", { class: "fraco peq" }, "A nota seria 0 com tudo no pior ponto desde 2016, e 100 com tudo no melhor. Ela compara o Brasil com ele mesmo, não com outros países.")),
    h("div", { class: "grade dois", style: "margin-top:16px" }, bloco("A linha desde 2016 e os próximos 12 meses", `Nota do termômetro até ${mesAno(ultimo)} e três caminhos possíveis.`,
      linhas({ titulo: "Termômetro da vida do brasileiro", rotulos: rot, faixa: [0, 100], altura: 280, fmt: v => nf(v, 0), rotuloLongo: m => mesAno(m) + (m > ultimo ? ", cenário" : ""), tickX: m => m.endsWith("-01") ? m.slice(0, 4) : "", series: [{ nome: "Até hoje", cor: "var(--s3)", valores: rot.map((_, i) => i <= k ? T.linha[i] : null) }, { nome: "Otimista", cor: "#0a7f1c", valores: ramo(C.bom) }, { nome: "Ano comum", cor: "var(--s2)", valores: ramo(C.meio) }, { nome: "Pessimista", cor: "#c42f30", valores: ramo(C.ruim) }] })),
      bloco("O que entra na nota", "Do melhor para o pior. A mudança é sobre um ano antes.", h("ul", { class: "lista" }, [...T.itens].sort((x, y) => y.notas.at(-1) - x.notas.at(-1)).map(x => { const m = mud(x), s = x.nome === "Pobreza" && x.ate.slice(0, 4) < ultimo.slice(0, 4) ? ["estavel", "Sem dado novo"] : Math.abs(m) < 3 ? ["estavel", "Parado"] : m > 0 ? ["melhor", "Melhorou"] : ["pior", "Piorou"];
        return h("li", {}, h("span", {}, h("a", { href: "#" + x.aba }, x.nome), h("br"), h("span", { class: "fraco peq" }, `${x.fmt(x.valores.at(-1))}, ${x.nome === "Pobreza" ? x.ate.slice(0, 4) : mesAno(x.ate)}`)), h("span", { style: "text-align:right" }, `${Math.round(x.notas.at(-1))} de 100`, h("br"), h("span", { class: "sinal " + s[0] }, s[1]))); })))),
    h("div", { class: "grade kpi tres", style: "margin-top:16px" }, cartC("Cenário otimista", C.bom, "Cada item repete um dos seus melhores anos"), cartC("Ano comum", C.meio, "Cada item muda o que costuma mudar em um ano"), cartC("Cenário pessimista", C.ruim, "Cada item repete um dos seus piores anos")),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Os cenários são contas com o que já aconteceu desde 2016, não uma previsão oficial. " + (pe?.[ano] != null && ie?.[ano] != null ? `Para ${ano}, o mercado ouvido pelo Banco Central espera crescimento de ${valor(pe[ano], "%", 1)} e inflação de ${valor(ie[ano], "%", 1)}. ` : "") + "Todos os itens têm o mesmo peso. Renda e salário mínimo já descontam a inflação. A pobreza sai uma vez por ano, e o último valor vale até sair o próximo. Saúde, educação e segurança não entram. Fontes: IBGE e Banco Central.")];
}
