"use strict";
const D = {}, ABAS = [["resumo", "Visão geral"], ["ano", "Este ano × ano anterior"], ["futuro", "Próximos 4 anos"], ["estados", "Estados"],
  ["mundo", "Brasil × 10 maiores"], ["indicadores", "Indicadores"], ["leis", "Leis e atos"], ["fontes", "Fontes e método"]];
const MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const nf = (v, c = 0) => (Math.abs(v) < 0.5 * 10 ** -c ? 0 : v).toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
const ESC = { "R$ mi": ["R$ ", 1e6], "US$ mi": ["US$ ", 1e6], "R$ bi": ["R$ ", 1e9], "US$ bi": ["US$ ", 1e9], "vínculos": ["", 1], "habitantes": ["", 1] };
function valor(v, un, c = 1) {
  if (v === null || v === undefined) return "–";
  if (ESC[un]) {
    const [pre, k] = ESC[un], x = v * k, a = Math.abs(x), [d, n] = a >= 1e12 ? [1e12, " tri"] : a >= 1e9 ? [1e9, " bi"] : a >= 1e6 ? [1e6, " mi"] : a >= 1e4 ? [1e3, " mil"] : [1, ""];
    return (x < 0 ? "−" : "") + pre + nf(a / d, a / d >= 100 || d === 1 ? 0 : d === 1e12 ? 2 : 1) + n;
  }
  const t = nf(Math.abs(v), c), m = v < 0 && +t.replace(/\D/g, "") ? "−" : "";
  if (un === "R$" || un === "US$") return m + un + " " + t;
  if (un === "US$ PPC") return m + "US$ " + t;
  if (un.startsWith("%")) return m + t + "%";
  return m + t;
}
const dt = d => { const [a, m, x] = d.split("-"); return `${x}/${m}/${a}`; };
const per = (d, f) => { const [a, m] = d.split("-"); return f === "A" ? a : f === "T" ? `${(+m + 2) / 3}º tri ${a}` : f === "D" ? dt(d) : `${MES[m - 1]}/${a}`; };
const perIbge = (p, f) => !p ? "–" : f === "T" ? `${+p.slice(4)}º tri ${p.slice(0, 4)}` : f === "Y" ? `jan–${MES[+p.slice(4) - 1]} ${p.slice(0, 4)}` : p.length > 4 ? `${MES[+p.slice(4) - 1]}/${p.slice(0, 4)}` : p;
const SETA = { melhor: "▲ melhorou", pior: "▼ piorou", estavel: "● estável", neutro: "" };
const variacao = c => (c.variacao > 0 ? "+" : c.variacao < 0 ? "−" : "") + nf(Math.abs(c.variacao), c.unidade_variacao === "p.p." ? 2 : 1) + (c.unidade_variacao === "%" ? "%" : " p.p.");
const sinal = (c, comNome = true) => !c ? h("span", { class: "sinal neutro" }, "sem comparação") : h("span", { class: "sinal " + c.sinal }, (comNome && SETA[c.sinal] ? SETA[c.sinal] + " " : "") + variacao(c));
const vazio = t => h("div", { class: "vazio" }, t || "Estes dados ainda não foram coletados. A próxima coleta automática preenche esta parte.");
const S = () => D.indicadores?.series || {};
const nomes = (a) => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " e " + a.at(-1);
const seletor = (rot, ops, atual, muda) => h("label", {}, rot, h("select", { onchange: e => muda(e.target.value) }, ops.map(([v, t]) => h("option", { value: v, selected: v === atual }, t))));

/* ---------- Visão geral ---------- */
function resumo() {
  const I = D.indicadores;
  if (!I) return [h("h1", {}, "Como está a economia do Brasil"), vazio()];
  const c = I.contagem, tot = c.melhor + c.estavel + c.pior, ss = Object.values(S()).filter(x => x.peso && x.comp);
  const lista = k => ss.filter(x => x.comp.sinal === k).sort((a, b) => b.peso - a.peso);
  const parte = (k, t) => c[k] ? h("span", { class: k, style: `flex:${c[k]}`, title: t }, String(c[k])) : null;
  const cartao = (tit, k, nada) => h("section", { class: "cartao" }, h("h3", {}, tit), lista(k).length ? h("ul", { class: "lista" }, lista(k).map(x =>
    h("li", {}, h("span", {}, x.nome), h("span", {}, valorComp(x, x.comp.atual), h("br"), sinal(x.comp, false))))) : h("p", { class: "fraco" }, nada));
  const kpis = ["pib_12m", "pib_pc", "pib_4t", "ipca_12m", "selic", "desemprego", "arrecadacao", "divida_bruta", "balanca", "idp", "renda", "dolar"].filter(k => S()[k]);
  const out = [h("section", { class: "cartao veredito" },
    h("div", {}, h("span", { class: "fraco" }, "A economia do Brasil está"), h("div", { class: "grande" }, ({ "Avançando": "avançando", "Piorando": "piorando", "Sinais mistos": "com sinais mistos" })[I.veredito] || "sem dados suficientes"),
      h("p", {}, `${c.melhor} de ${tot} indicadores estão melhores que há um ano; ${c.pior} pioraram. ` + frasePrincipal(lista) + fraseMeta())),
    h("div", {}, h("div", { class: "num" }, `${I.nota} de 100`), h("div", { class: "fraco peq" }, "Nota de direção: 100 se tudo melhorou, 0 se tudo piorou"),
      h("div", { class: "partes" }, parte("melhor", "Melhoraram"), parte("estavel", "Estáveis"), parte("pior", "Pioraram")),
      h("div", { class: "legenda" }, [["melhor", "#0a7f1c", "Melhoraram"], ["estavel", "#6d6d6d", "Estáveis"], ["pior", "#c42f30", "Pioraram"]].map(([, cor, t]) => h("span", {}, h("i", { class: "q", style: `background:${cor}` }), t))))),
  h("div", { class: "grade dois" }, cartao("O que melhorou em um ano", "melhor", "Nenhum indicador melhorou."), cartao("O que piorou em um ano", "pior", "Nenhum indicador piorou.")),
  h("h2", {}, "Números principais"), h("p", { class: "fraco" }, "Valor mais recente de cada fonte e variação sobre o mesmo período do ano anterior."),
  h("div", { class: "grade kpi" }, kpis.map(k => {
    const x = S()[k], p = x.pontos.at(-1), soma = x.tipo === "soma" && x.comp;
    return h("a", { class: "cartao", href: "#indicadores", style: "text-decoration:none" }, h("span", { class: "fraco peq" }, x.nome),
      h("span", { class: "num" }, soma ? valorComp(x, x.comp.atual) : valor(p[1], x.unidade, x.casas)),
      h("span", { class: "fraco peq" }, soma ? rotuloPeriodo(x, x.comp.ano) : per(p[0], x.freq)), sinal(x.comp, x.comp?.sinal !== "neutro"), faisca(mensal(x).slice(-13).map(q => q[1])));
  }))];
  const m = mundoResumo();
  if (m) out.push(h("h2", {}, "No mundo"), h("p", {}, m));
  const e = estadosResumo();
  if (e) out.push(h("h2", {}, "Nos estados"), h("p", {}, e));
  const atos = (D.atos?.atos || []).filter(a => a.relevancia >= 2 && (a.origem === "Congresso" || a.titulo.trim().endsWith(a.data.slice(0, 4)))).slice(0, 4);
  if (atos.length) out.push(h("h2", {}, "Últimas decisões com efeito econômico"), h("section", { class: "cartao", style: "margin-top:12px" }, atos.map(ato)));
  return out;
}
function frasePrincipal(lista) {
  const a = lista("melhor").slice(0, 2).map(x => x.nome.toLowerCase().replace("pib", "PIB").replace("ipca", "IPCA").replace("ibc-br", "IBC-Br"));
  const b = lista("pior").slice(0, 2).map(x => x.nome.toLowerCase().replace("pib", "PIB").replace("ipca", "IPCA").replace("ibc-br", "IBC-Br"));
  return (a.length ? "O que mais ajuda: " + nomes(a) + ". " : "") + (b.length ? "O que mais preocupa: " + nomes(b) + "." : "");
}
function fraseMeta() {
  const x = S().ipca_12m; if (!x?.meta) return "";
  const v = x.pontos.at(-1)[1], [a, b] = x.meta;
  return ` A inflação está ${v > b ? "acima do teto" : v < a ? "abaixo do piso" : "dentro da faixa"} da meta (${valor(a, "%", 1)} a ${valor(b, "%", 1)}).`;
}
const valorComp = (x, v) => valor(v, x.unidade, x.casas);
function rotuloPeriodo(x, ano) {
  const c = x.comp;
  if (c.modo === "ponto") return per(ano === c.ano ? c.data : c.data_anterior, x.freq);
  const [a, b] = c.meses;
  return (c.modo === "media" ? "média " : "") + (a === b ? MES[a - 1] : `${MES[a - 1]}–${MES[b - 1]}`) + " " + ano;
}
/* reduz séries diárias a um ponto por mês (o último do mês) */
function mensal(x) {
  if (x.freq !== "D") return x.pontos;
  const m = new Map(); x.pontos.forEach(p => m.set(p[0].slice(0, 7), p[1]));
  return [...m].map(([k, v]) => [k + "-01", v]);
}

/* ---------- Ano contra ano ---------- */
let anoSel = "ipca_12m";
function ano() {
  const ss = Object.entries(S()).filter(([, x]) => x.comp);
  if (!ss.length) return [h("h1", {}, "Este ano contra o ano anterior"), vazio()];
  if (!S()[anoSel]?.comp) anoSel = ss[0][0];
  const x = S()[anoSel], a = x.comp.ano, pts = mensal(x), n = x.freq === "T" ? 4 : x.freq === "A" ? 0 : 12;
  const pega = y => Array.from({ length: n }, (_, i) => { const m = x.freq === "T" ? i * 3 + 1 : i + 1; return pts.find(p => p[0].startsWith(`${y}-${String(m).padStart(2, "0")}`))?.[1] ?? null; });
  const graf = n ? linhas({ titulo: x.nome, rotulos: n === 4 ? ["1º tri", "2º tri", "3º tri", "4º tri"] : MES, fmt: v => valor(v, x.unidade, x.casas), zero: x.zero,
    series: [{ nome: String(a), cor: "var(--s1)", valores: pega(a) }, { nome: String(a - 1), cor: "var(--s2)", valores: pega(a - 1) }] })
    : linhas({ titulo: x.nome, rotulos: pts.map(p => p[0].slice(0, 4)), fmt: v => valor(v, x.unidade, x.casas), series: [{ nome: x.nome, cor: "var(--s1)", valores: pts.map(p => p[1]) }] });
  const grupos = [...new Set(ss.map(([, x]) => x.grupo))];
  return [h("h1", {}, "Este ano contra o ano anterior"),
    h("p", { class: "fraco" }, "Cada indicador é comparado com o mesmo período do ano anterior. O ano usado é o do dado mais recente, que varia conforme a fonte divulga."),
    h("div", { class: "filtros" }, seletor("Indicador no gráfico", ss.map(([k, x]) => [k, x.nome]), anoSel, v => { anoSel = v; desenhar(false); })),
    h("section", { class: "cartao" }, h("div", { class: "gtop" }, h("h3", {}, x.nome), sinal(x.comp)), h("p", { class: "fraco peq" }, x.explica + (x.freq === "D" ? " Último valor de cada mês." : "")), graf),
    h("h2", {}, "Quadro completo"),
    h("div", { class: "rolar" }, h("table", {}, h("thead", {}, h("tr", {}, ["Indicador", "Agora", "Ano anterior", "Variação", "Leitura", "Ano anterior inteiro"].map(t => h("th", { scope: "col" }, t)))),
      grupos.map(g => h("tbody", {}, h("tr", {}, h("th", { colspan: 6, scope: "rowgroup", style: "padding-top:22px;color:var(--tinta)" }, g)),
        ss.filter(([, x]) => x.grupo === g).map(([, x]) => h("tr", {}, h("td", {}, x.nome, x.reais && h("span", { class: "fraco peq" }, " (corrigida pela inflação)")),
          h("td", {}, valorComp(x, x.comp.atual), h("br"), h("span", { class: "fraco peq" }, rotuloPeriodo(x, x.comp.ano))),
          h("td", {}, valorComp(x, x.comp.anterior), h("br"), h("span", { class: "fraco peq" }, rotuloPeriodo(x, x.comp.ano - 1))),
          h("td", {}, variacao(x.comp)), h("td", {}, h("span", { class: "sinal " + x.comp.sinal }, SETA[x.comp.sinal] || "sem julgamento")),
          h("td", {}, x.comp.ano_anterior_cheio != null ? valorComp(x, x.comp.ano_anterior_cheio) : "–")))))))];
}

/* ---------- Próximos 4 anos ---------- */
function futuro() {
  const out = [h("h1", {}, "Os próximos 4 anos"), h("p", { class: "fraco" }, "O que o mercado e o FMI esperam e, com o passar dos dias, o quanto a realidade se aproxima ou se afasta disso.")];
  const F = D.focus, y0 = new Date().getFullYear(), B = D.focus_base;
  const anos = F ? [...new Set(Object.values(F.itens).flatMap(i => Object.keys(i.anos)))].filter(a => +a >= y0 && +a <= y0 + 4).sort() : [];
  if (F) {
    out.push(h("h2", {}, "O que o mercado espera"), h("p", { class: "fraco" }, `Mediana das projeções de bancos e consultorias no Boletim Focus, do Banco Central. Coleta mais recente: ${dt(Object.values(F.itens)[0].data)}.`),
      h("div", { class: "grade dois" }, ["pib", "ipca", "selic", "divida"].filter(k => F.itens[k]).map(k => {
        const i = F.itens[k], as = anos.filter(a => i.anos[a] != null), v = as.map(a => i.anos[a]), d = v.at(-1) - v[0];
        const t = Math.abs(d) < .1 ? "Praticamente igual" : (d * i.bom > 0 ? "▲ Tende a melhorar" : "▼ Tende a piorar");
        return h("section", { class: "cartao" }, h("div", { class: "gtop" }, h("h3", {}, i.nome), h("span", { class: "sinal " + (Math.abs(d) < .1 ? "estavel" : d * i.bom > 0 ? "melhor" : "pior") }, t + " até " + as.at(-1))),
          linhas({ titulo: i.nome, rotulos: as, fmt: x => valor(x, i.unidade, i.casas), altura: 170, series: [{ nome: "Projeção", cor: "var(--s1)", valores: v }] }));
      })),
      tabela(["Projeção do mercado", ...anos], Object.values(F.itens).map(i => [h("span", {}, i.nome, h("span", { class: "fraco peq" }, i.unidade.startsWith("% ") ? ` (${i.unidade})` : "")), ...anos.map(a => valor(i.anos[a], i.unidade, i.casas))])));
    if (B) {
      const igual = B.data === D.focus.gerado_em.slice(0, 10);
      out.push(h("h2", {}, "A previsão mudou?"), h("p", { class: "fraco" }, `Compara a projeção de hoje com a de ${dt(B.data)}, quando este acompanhamento começou.` + (igual ? " Hoje é o ponto de partida, por isso ainda não há mudança." : "")),
        igual ? "" : tabela(["Mudança desde o início", ...anos], Object.entries(F.itens).map(([k, i]) => [i.nome, ...anos.map(a => {
          const b = B.itens[k]?.anos[a], n = i.anos[a]; if (b == null || n == null) return "–";
          const d = n - b; if (Math.abs(d) < .005) return "igual";
          return h("span", { class: "sinal " + (!i.bom ? "neutro" : d * i.bom > 0 ? "melhor" : "pior") }, (d > 0 ? "▲ +" : "▼ −") + nf(Math.abs(d), 2));
        })])));
    }
  } else out.push(vazio("As projeções do Boletim Focus ainda não foram coletadas."));
  const M = D.mundo, c = M?.metricas.crescimento;
  if (c && Object.keys(c.paises.BRA || {}).some(a => +a > y0)) {
    const as = Object.keys(c.paises.BRA).filter(a => +a >= y0 - 5 && +a <= y0 + 4).sort(), out10 = grupo().filter(p => p !== "BRA");
    out.push(h("h2", {}, "Vamos crescer mais que as grandes economias?"), h("section", { class: "cartao", style: "margin-top:12px" },
      h("p", { class: "fraco peq" }, `Crescimento real do PIB. De ${y0} em diante, projeção do FMI.`),
      linhas({ titulo: "Crescimento do PIB", rotulos: as, zero: true, fmt: v => valor(v, "%", 1), series: [{ nome: "Brasil", cor: "var(--s1)", valores: as.map(a => c.paises.BRA[a] ?? null) },
        { nome: "Média das outras grandes economias", cor: "var(--s2)", valores: as.map(a => { const v = out10.map(p => c.paises[p]?.[a]).filter(x => x != null); return v.length ? v.reduce((q, w) => q + w) / v.length : null; }) }] })));
  }
  const H = D.historico || [];
  if (H.length) {
    const b = H[0], u = H.at(-1), dias = H.length;
    out.push(h("h2", {}, "Diário do acompanhamento"), h("p", { class: "fraco" }, `O painel guarda uma fotografia por dia. O marco zero é ${dt(b.data)}; já são ${dias} ${dias === 1 ? "dia registrado" : "dias registrados"}.`));
    if (dias > 1) out.push(h("section", { class: "cartao" }, h("h3", {}, "Nota de direção, dia a dia"), linhas({ titulo: "Nota de direção", rotulos: H.map(x => x.data), rotuloLongo: dt, tickX: r => r.slice(8) + "/" + r.slice(5, 7), fmt: v => nf(v), series: [{ nome: "Nota", cor: "var(--s1)", valores: H.map(x => x.nota) }] })));
    out.push(tabela(["Desde o marco zero", "Marco zero", "Hoje"], Object.keys(u.v).filter(k => S()[k] && b.v[k] != null).map(k => [S()[k].nome, valor(b.v[k], S()[k].unidade, S()[k].casas), valor(u.v[k], S()[k].unidade, S()[k].casas)])));
  }
  return out;
}

/* ---------- Estados ---------- */
const GRADE = { RR: [3, 1], AP: [4, 1], AM: [2, 2], PA: [3, 2], MA: [4, 2], CE: [5, 2], RN: [6, 2], AC: [1, 3], RO: [2, 3], TO: [3, 3], PI: [4, 3], PE: [5, 3], PB: [6, 3], MT: [2, 4], GO: [3, 4], BA: [4, 4], SE: [5, 4], AL: [6, 4],
  MS: [2, 5], DF: [3, 5], MG: [4, 5], ES: [5, 5], SP: [3, 6], RJ: [4, 6], PR: [3, 7], SC: [3, 8], RS: [3, 9] };
let ufMet = "renda_pc", ufSel = "SP";
const varUf = (m, v) => !v || v[0] == null || v[1] == null || !v[1] ? null : m.tipo === "taxa" ? v[0] - v[1] : (v[0] / v[1] - 1) * 100;
const txVar = (m, x) => x === null ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + nf(Math.abs(x), 1) + (m.tipo === "taxa" ? " p.p." : "%");
function estadosResumo() {
  const E = D.estados, m = E?.metricas.renda_pc; if (!m) return null;
  const o = Object.values(E.ufs).filter(u => u.m.renda_pc?.[0] != null).sort((a, b) => a.m.renda_pc[0] - b.m.renda_pc[0]);
  if (o.length < 6) return null;
  const f = u => `${u.nome} (${valor(u.m.renda_pc[0], "R$", 0)})`;
  return `Os três estados mais pobres pela renda por pessoa são ${nomes(o.slice(0, 3).map(f))}. Os três mais ricos são ${nomes(o.slice(-3).reverse().map(f))}. A renda do primeiro é ${nf(o.at(-1).m.renda_pc[0] / o[0].m.renda_pc[0], 1)} vezes a do último (${perIbge(m.periodo, m.freq)}).`;
}
function estados() {
  const E = D.estados, tit = h("h1", {}, "Como estão os estados");
  if (!E || !Object.keys(E.metricas).length) return [tit, vazio()];
  if (!E.metricas[ufMet]) ufMet = Object.keys(E.metricas)[0];
  const m = E.metricas[ufMet], us = Object.entries(E.ufs), com = us.filter(([, u]) => u.m[ufMet]?.[0] != null).sort((a, b) => b[1].m[ufMet][0] - a[1].m[ufMet][0]);
  const faixa = {}; com.forEach(([k], i) => faixa[k] = 5 - Math.floor(i * 5 / com.length));
  const mapa = h("div", { class: "mapa" }, us.map(([k, u]) => {
    const f = faixa[k], v = u.m[ufMet]?.[0], mostra = e => { const r = e.currentTarget.getBoundingClientRect(); dica.mostra(r.right, r.top, u.nome, [{ valor: valor(v, m.unidade, m.casas) }]); };
    return h("button", { style: `grid-column:${GRADE[k][0]};grid-row:${GRADE[k][1]};` + (f ? `background:var(--r${f});color:var(--rt${f})` : "background:var(--grade);color:var(--tinta2)"), "aria-pressed": String(k === ufSel),
      "aria-label": `${u.nome}: ${valor(v, m.unidade, m.casas)}`, onclick: () => { ufSel = k; desenhar(false); }, onpointerenter: mostra, onfocus: mostra, onpointerleave: () => dica.some(), onblur: () => dica.some() }, k);
  }));
  const u = E.ufs[ufSel], pos = k => us.filter(([, x]) => x.m[k]?.[0] != null).sort((a, b) => (E.metricas[k].bom < 0 ? 1 : -1) * (a[1].m[k][0] - b[1].m[k][0])).findIndex(([q]) => q === ufSel) + 1;
  const ficha = h("section", { class: "cartao" }, h("h3", {}, u.nome), h("p", { class: "fraco peq" }, `${u.regiao}. ${u.nota == null ? "" : `Nota de direção ${u.nota} de 100, com ${u.n_sinais} indicadores.`}`),
    h("ul", { class: "lista" }, Object.entries(E.metricas).filter(([k]) => u.m[k]?.[0] != null).map(([k, q]) => {
      const cr = q.tipo === "crescimento", x = cr ? u.m[k][0] : varUf(q, u.m[k]), c = x === null || !q.bom || Math.abs(x) < (q.tipo === "taxa" ? .3 : 1) ? "estavel" : x * q.bom > 0 ? "melhor" : "pior";
      return h("li", {}, h("span", {}, q.nome, h("br"), h("span", { class: "fraco peq" }, `${pos(k)}º de ${us.filter(([, z]) => z.m[k]?.[0] != null).length} · ${perIbge(q.periodo, q.freq)}`)), h("span", {}, valor(u.m[k][0], q.unidade, q.casas), h("br"), h("span", { class: "sinal " + c }, x === null ? "" : cr ? { melhor: "▲ crescendo", pior: "▼ caindo", estavel: "● estável" }[c] : (c === "melhor" ? "▲ " : c === "pior" ? "▼ " : "") + txVar(q, x))));
    })));
  const pobres = E.metricas.renda_pc ? us.filter(([, x]) => x.m.renda_pc?.[0] != null).sort((a, b) => a[1].m.renda_pc[0] - b[1].m.renda_pc[0]).slice(0, 10) : [];
  const col = Object.entries(E.metricas);
  return [tit, h("p", {}, estadosResumo() || ""),
    h("div", { class: "filtros" }, seletor("Indicador", Object.entries(E.metricas).map(([k, x]) => [k, x.nome]), ufMet, v => { ufMet = v; desenhar(false); }),
      seletor("Estado", us.map(([k, x]) => [k, x.nome]).sort((a, b) => a[1].localeCompare(b[1])), ufSel, v => { ufSel = v; desenhar(false); })),
    h("div", { class: "grade" }, h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, `${m.explica} ${perIbge(m.periodo, m.freq)}. Toque em um estado para ver a ficha.`), mapa,
      h("div", { class: "legenda", style: "justify-content:center" }, h("span", {}, "menor"), h("span", {}, [1, 2, 3, 4, 5].map(i => h("i", { class: "q", style: `background:var(--r${i});margin-right:2px` }))), h("span", {}, "maior"))), ficha),
    h("div", { class: "grade" }, h("section", { class: "cartao" }, h("h3", {}, "Ranking: " + m.nome.replace(/^[A-ZÁ](?=[a-zé])/, c => c.toLowerCase())), h("div", { style: "margin-top:12px" }, barras({ titulo: m.nome, linha: 24, fmt: v => valor(v, m.unidade, m.casas), itens: com.map(([k, x]) => ({ nome: x.nome, valor: x.m[ufMet][0], destaque: k === ufSel, extra: varUf(m, x.m[ufMet]) === null ? "" : txVar(m, varUf(m, x.m[ufMet])) + " sobre o ano anterior" })) }))),
      pobres.length ? h("section", { class: "cartao" }, h("h3", {}, "Os dez estados mais pobres"), h("p", { class: "fraco peq" }, "Pela renda domiciliar por pessoa. Eles estão avançando?"), h("ul", { class: "lista" }, pobres.map(([, x]) => {
        const v = varUf(E.metricas.renda_pc, x.m.renda_pc);
        return h("li", {}, h("span", {}, x.nome, h("br"), h("span", { class: "fraco peq" }, x.regiao)), h("span", {}, valor(x.m.renda_pc[0], "R$", 0), h("br"), h("span", { class: "sinal " + (v > 1 ? "melhor" : v < -1 ? "pior" : "estavel") }, v === null ? "" : (v > 1 ? "▲ " : v < -1 ? "▼ " : "") + txVar(E.metricas.renda_pc, v) + " em um ano")));
      }))) : null),
    h("h2", {}, "Todos os estados, lado a lado"), tabela(["Estado", ...col.map(([, x]) => x.nome), "Nota de direção"], us.sort((a, b) => a[1].nome.localeCompare(b[1].nome)).map(([, x]) => [x.nome, ...col.map(([k, q]) => valor(x.m[k]?.[0], q.unidade, q.casas)), x.nota == null ? "–" : String(x.nota)]))];
}

/* ---------- Mundo ---------- */
let munMet = "pib";
const grupo = () => { const M = D.mundo; return M.top10.includes("BRA") ? M.top10 : [...M.top10, "BRA"]; };
/* último ano comum: para projeções do FMI, o ano de referência; para dados observados, o mais recente de cada país */
const doAno = (m, p) => { const x = m.paises[p]; if (!x) return null; const r = D.mundo.ano_ref; if (m.fonte.startsWith("FMI")) return x[r] != null ? [r, x[r]] : null; const a = Object.keys(x).sort().at(-1); return a ? [a, x[a]] : null; };
function rankPib(a) { const p = D.mundo.metricas.pib.paises; return Object.keys(p).filter(k => p[k][a] != null).sort((x, y) => p[y][a] - p[x][a]).indexOf("BRA") + 1; }
function mundoResumo() {
  const M = D.mundo, c = M?.metricas.crescimento; if (!M || !c) return null;
  const b = doAno(c, "BRA"), o = grupo().filter(p => p !== "BRA").map(p => doAno(c, p)?.[1]).filter(x => x != null);
  if (!b || !o.length) return null;
  const med = o.reduce((q, w) => q + w) / o.length, ant = String(+M.ano_ref - 5), r0 = rankPib(ant), ganha = o.filter(x => b[1] > x).length;
  return `O Brasil é a ${M.posicao_brasil}ª maior economia do mundo em ${M.ano_ref}` + (r0 ? (r0 > M.posicao_brasil ? `, subindo da ${r0}ª posição em ${ant}` : r0 < M.posicao_brasil ? `, caindo da ${r0}ª posição em ${ant}` : `, a mesma posição de ${ant}`) : "") +
    `. O PIB cresce ${valor(b[1], "%", 1)}, contra ${valor(med, "%", 1)} na média das outras grandes economias, e supera ${ganha} das ${o.length}.`;
}
function mundo() {
  const M = D.mundo, tit = h("h1", {}, "O Brasil diante das 10 maiores economias");
  if (!M) return [tit, vazio()];
  if (!M.metricas[munMet]) munMet = "pib";
  const m = M.metricas[munMet], g = grupo(), fmt = v => valor(v, m.unidade, m.casas);
  const it = g.map(p => [p, doAno(m, p)]).filter(x => x[1]).sort((a, b) => b[1][1] - a[1][1]);
  const y = new Date().getFullYear(), as = [...new Set(g.flatMap(p => Object.keys(m.paises[p] || {})))].filter(a => +a >= y - 10 && +a <= y + 4).sort();
  const viz = { BRA: "var(--s1)" }, comp = munCmp in M.nomes && munCmp !== "BRA" && g.includes(munCmp) ? munCmp : g.find(p => p !== "BRA");
  const cresc = M.metricas.crescimento?.paises, acum = p => { let f = 1; for (let a = +M.ano_ref - 4; a <= +M.ano_ref; a++) { const v = cresc?.[p]?.[a]; if (v == null) return null; f *= 1 + v / 100; } return (f - 1) * 100; };
  const ac = g.map(p => ({ nome: M.nomes[p], valor: acum(p), destaque: p === "BRA" })).filter(x => x.valor !== null).sort((a, b) => b.valor - a.valor);
  return [tit, h("p", {}, mundoResumo() || ""),
    h("div", { class: "filtros" }, seletor("Indicador", Object.entries(M.metricas).map(([k, x]) => [k, x.nome]), munMet, v => { munMet = v; desenhar(false); }),
      seletor("Comparar com", g.filter(p => p !== "BRA").map(p => [p, M.nomes[p]]), comp, v => { munCmp = v; desenhar(false); })),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, m.fonte.startsWith("FMI") ? `${m.fonte}, ${M.ano_ref}` : `${m.fonte}, último ano de cada país`),
      barras({ titulo: m.nome, fmt, itens: it.map(([p, v]) => ({ nome: M.nomes[p], valor: v[1], destaque: p === "BRA", extra: "ano " + v[0] })) })),
      h("section", { class: "cartao" }, h("h3", {}, `Brasil e ${M.nomes[comp]} ao longo do tempo`), h("p", { class: "fraco peq" }, m.unidade + (m.fonte.startsWith("FMI") ? `. De ${y} em diante, projeção do FMI.` : "")),
        linhas({ titulo: m.nome, rotulos: as, fmt, altura: 260, zero: m.unidade.startsWith("%"), series: ["BRA", comp].map((p, i) => ({ nome: M.nomes[p], cor: i ? "var(--s2)" : viz.BRA, valores: as.map(a => m.paises[p]?.[a] ?? null) })) }))),
    ac.length ? h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Quem mais cresceu em 5 anos"), h("p", { class: "fraco peq" }, `Crescimento real acumulado do PIB, ${+M.ano_ref - 4} a ${M.ano_ref}.`), barras({ titulo: "Crescimento acumulado", fmt: v => valor(v, "%", 1), itens: ac })) : null,
    h("h2", {}, "Posição do Brasil em cada indicador"), h("p", { class: "fraco" }, `1º é o melhor entre as ${g.length} economias comparadas. No Gini, alguns países medem consumo e não renda, o que reduz o número.`),
    tabela(["Indicador", "Brasil", "Posição", "Melhor do grupo"], Object.values(M.metricas).map(q => {
      const o = g.map(p => [p, doAno(q, p)]).filter(x => x[1]).sort((a, b) => q.bom * (b[1][1] - a[1][1])), i = o.findIndex(x => x[0] === "BRA");
      return i < 0 ? null : [q.nome + (q.unidade.startsWith("% ") ? ` (${q.unidade})` : ""), valor(o[i][1][1], q.unidade, q.casas), `${i + 1}º de ${o.length}`, `${M.nomes[o[0][0]]}, ${valor(o[0][1][1], q.unidade, q.casas)}`];
    }).filter(Boolean))];
}
let munCmp = "CHN";

/* ---------- Indicadores ---------- */
let anosVer = 5;
function indicadores() {
  const ss = Object.values(S());
  if (!ss.length) return [h("h1", {}, "Todos os indicadores"), vazio()];
  return [h("h1", {}, "Todos os indicadores"), h("div", { class: "filtros" }, seletor("Período", [["2", "2 anos"], ["5", "5 anos"], ["10", "10 anos"]], String(anosVer), v => { anosVer = +v; desenhar(false); })),
    [...new Set(ss.map(x => x.grupo))].map(g => [h("h2", {}, g), h("div", { class: "grade" }, ss.filter(x => x.grupo === g).map(x => {
      const min = (+x.pontos.at(-1)[0].slice(0, 4) - (x.freq === "A" ? Math.max(5, anosVer) : anosVer)) + x.pontos.at(-1)[0].slice(4), p = mensal(x).filter(q => q[0] >= min), u = x.pontos.at(-1);
      return h("section", { class: "cartao" }, h("div", { class: "gtop" }, h("h3", {}, x.nome), sinal(x.comp)),
        h("div", { class: "num" }, valor(u[1], x.unidade, x.casas), h("span", { class: "fraco peq", style: "font-weight:400" }, ` ${x.unidade.startsWith("% ") ? x.unidade.slice(2) + ", " : ""}${per(u[0], x.freq)}`)),
        h("p", { class: "fraco peq" }, x.explica),
        linhas({ titulo: x.nome, rotulos: p.map(q => q[0]), fmt: v => valor(v, x.unidade, x.casas), zero: x.zero, faixa: x.meta, altura: 180, rotuloLongo: d => per(d, x.freq === "D" ? "M" : x.freq),
          tickX: (d, i) => x.freq === "A" || d.slice(5, 7) === "01" ? d.slice(0, 4) : "", series: [{ nome: x.nome, cor: "var(--s1)", valores: p.map(q => q[1]) }] }),
        h("a", { class: "fraco peq", href: x.url, target: "_blank", rel: "noopener" }, x.fonte));
    }))])];
}

/* ---------- Leis e atos ---------- */
let fTema = "", fOrigem = "", fBusca = "", fRel = "1", nAtos = 40;
function ato(a) {
  return h("article", { class: "ato" }, h("div", { class: "fraco peq" }, `${dt(a.data)} · ${a.origem} · ${a.orgao}`),
    h("h3", {}, h("a", { href: a.url, target: "_blank", rel: "noopener" }, a.titulo)), h("p", { class: "peq" }, a.resumo),
    h("p", { class: "peq" }, h("span", { class: "etiqueta" }, a.tema), a.origem === "Congresso" && h("span", { class: "etiqueta" }, a.tipo), h("b", {}, "Pode afetar: "), a.afeta.join(", ") + ". ", h("span", { class: "fraco" }, a.pista || a.canal)));
}
function leis() {
  const A = D.atos?.atos, tit = h("h1", {}, "Leis e atos que mexem com a economia");
  if (!A?.length) return [tit, vazio()];
  const limpo = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), alvo = h("section", { class: "cartao" });
  const lista = () => {
    const v = A.filter(a => (!fTema || a.tema === fTema) && (!fOrigem || a.origem === fOrigem) && a.relevancia >= +fRel && (!fBusca || limpo(a.titulo + " " + a.resumo + " " + a.orgao).includes(limpo(fBusca))));
    alvo.replaceChildren(h("p", { class: "fraco peq" }, `${v.length} ${v.length === 1 ? "ato encontrado" : "atos encontrados"}`), ...v.slice(0, nAtos).map(ato),
      v.length > nAtos ? h("p", {}, h("button", { onclick: () => { nAtos += 40; lista(); } }, "Mostrar mais")) : "");
  };
  lista();
  const uni = k => [...new Set(A.map(a => a[k]))].sort((a, b) => a.localeCompare(b)).map(t => [t, t]);
  return [tit, h("p", { class: "fraco" }, "Diário Oficial da União e Congresso, filtrados por tema econômico. O tema e o efeito são apontados automaticamente por palavras-chave: servem para saber o que ler, não substituem a leitura do ato."),
    h("div", { class: "filtros" }, seletor("Tema", [["", "Todos os temas"], ...uni("tema")], fTema, v => { fTema = v; lista(); }), seletor("Origem", [["", "Todas"], ...uni("origem")], fOrigem, v => { fOrigem = v; lista(); }),
      seletor("Importância", [["1", "Todos os atos"], ["2", "Leis, MPs, decretos e votações"], ["3", "Só leis e MPs"]], fRel, v => { fRel = v; lista(); }),
      h("label", {}, "Buscar", h("input", { type: "search", value: fBusca, placeholder: "ex.: combustíveis", oninput: e => { fBusca = e.target.value; lista(); } }))), alvo];
}

/* ---------- Fontes ---------- */
function fontes() {
  const f = D.status?.fontes || [], ruins = f.filter(x => !x.ok);
  const p = Object.values(S()).filter(x => x.peso);
  return [h("h1", {}, "Fontes e método"),
    h("h2", {}, "Como a nota é calculada"), h("p", {}, "Cada indicador é comparado com o mesmo período do ano anterior. Melhorou vale 100, ficou estável vale 50, piorou vale 0. A nota é a média, com peso maior para PIB, inflação, emprego e contas públicas. A partir de 60 o país está avançando; entre 40 e 59 os sinais são mistos; abaixo de 40 está piorando."),
    h("p", {}, "A nota mede direção, não nível: um país com dívida alta pode ter nota boa se a dívida estiver caindo. O dólar e as importações aparecem sem julgamento, porque subir pode ser bom ou ruim. Valores marcados como corrigidos pela inflação usam o IPCA."),
    p.length ? tabela(["Indicador", "Peso", "Melhora quando", "Estável se variar menos de"], p.map(x => [x.nome, String(x.peso), x.bom > 0 ? "sobe" : x.bom < 0 ? "cai" : "–", x.comp ? nf(x.comp.limiar, 1) + (x.comp.unidade_variacao === "%" ? "%" : " p.p.") : "–"])) : null,
    h("h2", {}, "Limites"), h("p", {}, "O painel é atualizado duas vezes por dia, mas cada indicador só muda quando o órgão divulga: o dólar é diário, a inflação é mensal, o PIB é trimestral e o PIB dos estados sai com cerca de dois anos de atraso."),
    h("h2", {}, "Situação da última coleta"), h("p", { class: "fraco" }, f.length ? `${f.length - ruins.length} de ${f.length} coletas funcionaram. Quando uma fonte falha, o painel mantém o último dado válido.` : "Nenhuma coleta registrada."),
    f.length ? tabela(["Fonte", "Situação", "Detalhe"], [...ruins, ...f.filter(x => x.ok)].map(x => [x.fonte, h("span", { class: "sinal " + (x.ok ? "melhor" : "pior") }, x.ok ? "✓ certa" : "✕ falhou"), x.detalhe.length > 70 ? x.detalhe.slice(0, 70) + "…" : x.detalhe])) : null];
}

const TELAS = { resumo, ano, futuro, estados, mundo, indicadores, leis, fontes };
function desenhar(topo = true) {
  const id = TELAS[location.hash.slice(1)] ? location.hash.slice(1) : "resumo", main = document.getElementById("conteudo"), y = scrollY;
  dica.some();
  document.getElementById("abas").replaceChildren(...ABAS.map(([k, t]) => h("a", { href: "#" + k, "aria-current": k === id ? "page" : null }, t)));
  const at = document.querySelector("#abas [aria-current]"), nav = document.getElementById("abas");
  nav.scrollLeft = at.offsetLeft - nav.offsetLeft - (nav.clientWidth - at.offsetWidth) / 2;
  if (!topo) main.style.minHeight = main.offsetHeight + "px";
  main.replaceChildren(...TELAS[id]().flat(3).filter(Boolean));
  if (topo) { main.style.minHeight = ""; scrollTo(0, 0); } else scrollTo(0, y);
}
addEventListener("hashchange", () => desenhar());
(async () => {
  await Promise.all(["indicadores", "estados", "mundo", "focus", "focus_base", "atos", "historico", "status"].map(async n => {
    try { const r = await fetch(`data/${n}.json`, { cache: "no-cache" }); if (r.ok) D[n] = await r.json(); } catch { /* a tela avisa que falta o dado */ }
  }));
  const g = D.status?.gerado_em;
  document.getElementById("atualizado").textContent = g ? `Atualizado em ${dt(g.slice(0, 10))} às ${g.slice(11, 16)}` : "";
  desenhar();
})();
