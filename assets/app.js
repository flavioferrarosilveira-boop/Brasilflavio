"use strict";
const D = {}, ABAS = [["resumo", "Visão geral"], ["inflacao", "Inflação"], ["emprego", "Emprego"], ["setores", "Setores"], ["gastos", "Gasto do governo"], ["contas", "Contas dos estados"], ["pobreza", "Pobreza e fome"], ["mercado", "Bolsa e risco-país"], ["ano", "Este ano × ano anterior"], ["futuro", "Próximos 4 anos"], ["estados", "Estados"], ["municipios", "Municípios"],
  ["comercio", "Comércio exterior"], ["brics", "BRICS"], ["mercosul", "Mercosul"], ["cesta", "Cesta básica"], ["salario", "Salário mínimo"], ["reforma", "Reforma tributária"], ["moeda", "Moeda"], ["turismo", "Turismo"], ["mundo", "Brasil no G20"], ["indicadores", "Indicadores"], ["seguranca", "Segurança"], ["social", "Programas sociais"], ["commodities", "Commodities"], ["relatorio", "Relatório final"], ["bancos", "FMI e Banco Mundial"], ["empresas", "Empresas"], ["arrecadacao", "Arrecadação"], ["aeroespacial", "Aeroespacial"], ["divida", "Dívida pública"], ["religiao", "Religião"]];
/* Menu: Visão geral e Estrutura do governo primeiro, o resto em ordem alfabética, e leis e fontes no fim */
ABAS.splice(1, ABAS.length, ["estrutura", "Estrutura do governo"], ...ABAS.slice(1).sort((a, b) => a[1].localeCompare(b[1], "pt-BR")), ["assembleias", "Leis nos estados"], ["leis", "Leis e atos"], ["fontes", "Fontes"]);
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
const seletor = (rot, ops, atual, muda, comBandeira = true) => {
  const nomeDe = v => ops.find(o => o[0] === v)?.[1], b = h("i", { class: "bsel" }), poe = v => b.replaceChildren(...[comBandeira && bandeira(nomeDe(v))].filter(Boolean));
  poe(atual);
  /* sem escolha feita, a lista abre em "Escolha…" e nada vem marcado */
  const vago = !ops.some(o => o[0] === atual);
  return h("label", {}, h("span", {}, rot, b), h("select", { onchange: e => { poe(e.target.value); muda(e.target.value); } }, vago && h("option", { value: "", disabled: true, selected: true }, "Escolha…"), ops.map(([v, t]) => h("option", { value: v, selected: v === atual }, t))));
};

/* mostra o detalhe só depois que a pessoa escolhe */
const so = (escolha, aviso, f) => escolha ? f() : h("section", { class: "cartao escolha" }, aviso);
const semDestaque = escolha => escolha ? "" : "var(--s1)";
const SOBRE = { religiao: "Todas as religiões, segundo o Censo do IBGE", estrutura: "Presidente, ministros e Supremo, com fotos", divida: "Tamanho, juros, donos e efeito na economia", reforma: "O que muda, quando e quanto se paga", salario: "Evolução, inflação, cesta e outros países", mercosul: "Nossos negócios e como anda o bloco", cesta: "Por estado, no salário mínimo e em outros países", arrecadacao: "Tributos, autarquias, petróleo, estatais e mais", empresas: "Quantas abrem, quantas fecham e o porte", bancos: "O que eles preveem: melhora ou piora", relatorio: "Como o Brasil está e onde estará em 1 e 4 anos", social: "Bolsa Família, BPC, quem recebe e quanto custa", commodities: "Produção, consumo, comércio e reservas", seguranca: "Crimes, investimento, presídios e cidades", municipios: "Cidades mais ricas e em alta, por estado", brics: "O peso do Brasil, membros e parceiros", moeda: "O real, a inflação e o dólar", turismo: "Estrangeiros aqui e brasileiros lá fora", assembleias: "Projetos em algumas assembleias", mercado: "Ibovespa, nota de crédito e juros do governo", pobreza: "Quem vive com menos, em cada estado", emprego: "Contratações, demissões, mulheres e homens", inflacao: "Alimentos, luz, gasolina e cada produto", setores: "Energia, combustíveis, indústria, campo e serviços", gastos: "Presidência, Congresso, Justiça e ministérios", aeroespacial: "Foguetes, satélites e bases: quanto se gasta", contas: "Dívida, salários, ICMS e investimento", ano: "O que mudou em um ano", futuro: "Projeções até 2030", estados: "Mapa, ricos e pobres", comercio: "Importação e exportação", mundo: "Posição entre os países", indicadores: "Todos os gráficos", leis: "Diário Oficial e Congresso", fontes: "De onde vêm os números" };

/* ---------- Visão geral ---------- */
function resumo() {
  const I = D.indicadores;
  if (!I) return [h("h1", {}, "Como está a economia do Brasil"), vazio()];
  const c = I.contagem, tot = c.melhor + c.estavel + c.pior, ss = Object.values(S()).filter(x => x.peso && x.comp);
  const lista = k => ss.filter(x => x.comp.sinal === k).sort((a, b) => b.peso - a.peso);
  const parte = (k, t) => c[k] ? h("span", { class: k, style: `flex:${c[k]}`, title: t }, String(c[k])) : null;
  const cartao = (tit, k, nada) => h("section", { class: "cartao" }, h("h3", {}, tit), lista(k).length ? h("ul", { class: "lista" }, lista(k).map(x =>
    h("li", {}, h("span", {}, x.nome), h("span", {}, valorComp(x, x.comp.atual), h("br"), sinal(x.comp, false))))) : h("p", { class: "fraco" }, nada));
  const kpis = ["pib_12m", "pib_pc", "pib_4t", "ipca_12m", "selic", "desemprego", "arrecadacao", "divida_bruta", "exportacoes", "importacoes", "balanca", "idp", "renda", "dolar"].filter(k => S()[k]);
  const out = [h("section", { class: "cartao veredito" },
    h("div", {}, h("span", { class: "fraco" }, "A economia do Brasil está"), h("div", { class: "grande" }, ({ "Avançando": "avançando", "Piorando": "piorando", "Sinais mistos": "com sinais mistos" })[I.veredito] || "sem dados suficientes"),
      h("p", {}, `${c.melhor} de ${tot} indicadores estão melhores que há um ano; ${c.pior} pioraram. ` + frasePrincipal(lista) + fraseMeta()), h("p", {}, h("a", { class: "botao", href: "#relatorio" }, "Ler o relatório final"))),
    h("div", {}, h("div", { class: "num" }, `${I.nota} de 100`), h("div", { class: "fraco peq" }, "Nota de direção: 100 se tudo melhorou, 0 se tudo piorou"),
      h("div", { class: "partes" }, parte("melhor", "Melhoraram"), parte("estavel", "Estáveis"), parte("pior", "Pioraram")),
      h("div", { class: "legenda" }, [["melhor", "#0a7f1c", "Melhoraram"], ["estavel", "#6d6d6d", "Estáveis"], ["pior", "#c42f30", "Pioraram"]].map(([, cor, t]) => h("span", {}, h("i", { class: "q", style: `background:${cor}` }), t))))),
  ...noticiasBloco(),
  ...termometroBloco(),
  cestaResumo() && [h("h2", { id: "cesta-resumo" }, "Cesta básica e salário mínimo"), h("p", {}, cestaResumo(), " ", h("a", { href: "#cesta" }, "Ver por estado e comparar com outros países"))],
  h("h2", {}, "Escolha o que quer ver"), h("nav", { class: "atalhos", "aria-label": "Partes do painel" }, ABAS.slice(1).map(([k, t]) => h("a", { href: "#" + k }, h("b", {}, t), h("span", {}, SOBRE[k])))),
  h("div", { class: "grade dois" }, cartao("O que melhorou em um ano", "melhor", "Nenhum indicador melhorou."), cartao("O que piorou em um ano", "pior", "Nenhum indicador piorou.")),
  h("h2", {}, "Números principais"), h("p", { class: "fraco" }, "Valor mais recente de cada fonte e variação sobre o mesmo período do ano anterior."),
  h("div", { class: "grade kpi" }, kpis.map(k => {
    const x = S()[k], p = x.pontos.at(-1), soma = x.tipo === "soma" && x.comp;
    return h("a", { class: "cartao", href: "#indicadores", style: "text-decoration:none" }, h("span", { class: "fraco peq" }, x.nome),
      h("span", { class: "num" }, soma ? valorComp(x, x.comp.atual) : valor(p[1], x.unidade, x.casas)),
      h("span", { class: "fraco peq" }, soma ? rotuloPeriodo(x, x.comp.ano) : per(p[0], x.freq)), sinal(x.comp, x.comp?.sinal !== "neutro"), faisca(mensal(x).slice(-13).map(q => q[1])));
  }))];
  const ir = inflacaoResumo();
  if (ir) out.push(h("h2", {}, "Na inflação"), h("p", {}, ir, " ", h("a", { href: "#inflacao" }, "Ver a inflação por grupo e produto")));
  const er = empregoResumo();
  if (er) out.push(h("h2", {}, "No emprego com carteira"), h("p", {}, er, " ", h("a", { href: "#emprego" }, "Ver por setor e por estado")));
  const st = setoresResumo();
  if (st) out.push(h("h2", {}, "Nos setores"), h("p", {}, st), h("div", { class: "grade kpi tres" }, D.setores.pib.itens.filter(i => !i.pai).map(cartaoSetor)), h("p", { style: "margin-top:12px" }, h("a", { href: "#setores" }, "Ver todos os setores")));
  const ar = arrecadacaoResumo();
  if (ar) out.push(h("h2", {}, "Na arrecadação"), h("p", {}, ar, " ", h("a", { href: "#arrecadacao" }, "Ver de onde vem o dinheiro")));
  const gs = gastosResumo();
  if (gs) out.push(h("h2", {}, "No gasto do governo"), h("p", {}, gs, " ", h("a", { href: "#gastos" }, "Ver o gasto por área")));
  const ct = contasResumo();
  if (ct) out.push(h("h2", {}, "Nas contas dos estados"), h("p", {}, ct, " ", h("a", { href: "#contas" }, "Ver as contas de cada estado")));
  const pr = pobrezaResumo();
  if (pr) out.push(h("h2", {}, "Na pobreza e na fome"), h("p", {}, pr, " ", h("a", { href: "#pobreza" }, "Ver por estado")));
  const me = mercadoResumo();
  if (me) out.push(h("h2", {}, "Na Bolsa e no risco do país"), h("p", {}, me, " ", h("a", { href: "#mercado" }, "Ver a Bolsa e a nota do Brasil")));
  for (const [k, nome, fn, ver] of [["estrutura", "Quem governa", estruturaResumo, "Ver a árvore do governo, com fotos"], ["setores", "Na energia e nos combustíveis", energiaResumo, "Ver energia, combustíveis e todos os setores"], ["moeda", "No valor do real", moedaResumo, "Ver a moeda e o poder de compra"], ["brics", "No BRICS", bricsResumo, "Ver o Brasil no BRICS"], ["divida", "Na dívida pública", dividaResumo, "Ver como a dívida afeta a economia"], ["salario", "No salário mínimo", salarioResumo, "Ver a evolução e os outros países"], ["reforma", "Na reforma tributária", reformaResumo, "Ver o que muda e quando"], ["mercosul", "No Mercosul", mercosulResumo, "Ver os negócios com o Mercosul"], ["turismo", "No turismo", turismoResumo, "Ver o turismo"], ["seguranca", "Na segurança", segurancaResumo, "Ver crimes e investimento em segurança"], ["social", "Nos programas sociais", socialResumo, "Ver programas sociais"], ["commodities", "Nas commodities", commoditiesResumo, "Ver commodities e recursos naturais"]]) {
    const frase = fn();
    if (frase) out.push(h("h2", {}, nome), h("p", {}, frase, " ", h("a", { href: "#" + k }, ver)));
  }
  const m = mundoResumo();
  if (m) out.push(h("h2", {}, "No mundo"), h("p", {}, m));
  const e = estadosResumo();
  if (e) out.push(h("h2", {}, "Nos estados"), h("p", {}, e), D.mapa ? h("section", { class: "cartao" }, h("h3", {}, "Mapa da riqueza por pessoa"), h("p", { class: "fraco peq" }, `Renda domiciliar mensal por pessoa, ${D.estados.metricas.renda_pc.periodo}. Toque em um estado para abrir a ficha.`),
    mapaBrasil("renda_pc", null, k => { ufSel = k; ufMet = "renda_pc"; location.hash = "estados"; })) : null);
  const atos = (D.atos?.atos || []).filter(a => a.relevancia >= 2 && (a.origem !== "Diário Oficial" || a.titulo.trim().endsWith(a.data.slice(0, 4)))).slice(0, 4);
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
let anoSel = "";
function ano() {
  const ss = Object.entries(S()).filter(([, x]) => x.comp);
  if (!ss.length) return [h("h1", {}, "Este ano contra o ano anterior"), vazio()];
  if (!S()[anoSel]?.comp) anoSel = "";
  const quadro = () => {
  const x = S()[anoSel], a = x.comp.ano, pts = mensal(x), n = x.freq === "T" ? 4 : x.freq === "A" ? 0 : 12;
  const pega = y => Array.from({ length: n }, (_, i) => { const m = x.freq === "T" ? i * 3 + 1 : i + 1; return pts.find(p => p[0].startsWith(`${y}-${String(m).padStart(2, "0")}`))?.[1] ?? null; });
  const graf = n ? linhas({ titulo: x.nome, rotulos: n === 4 ? ["1º tri", "2º tri", "3º tri", "4º tri"] : MES, fmt: v => valor(v, x.unidade, x.casas), zero: x.zero,
    series: [{ nome: String(a), cor: "var(--s1)", valores: pega(a) }, { nome: String(a - 1), cor: "var(--s2)", valores: pega(a - 1) }] })
    : linhas({ titulo: x.nome, rotulos: pts.map(p => p[0].slice(0, 4)), fmt: v => valor(v, x.unidade, x.casas), series: [{ nome: x.nome, cor: "var(--s1)", valores: pts.map(p => p[1]) }] });
  return h("section", { class: "cartao" }, h("div", { class: "gtop" }, h("h3", {}, x.nome), sinal(x.comp)), h("p", { class: "fraco peq" }, x.explica + (x.freq === "D" ? " Último valor de cada mês." : "")), graf);
  };
  const grupos = [...new Set(ss.map(([, x]) => x.grupo))];
  return [h("h1", {}, "Este ano contra o ano anterior"),
    h("p", { class: "fraco" }, "Cada indicador é comparado com o mesmo período do ano anterior. O ano usado é o do dado mais recente, que varia conforme a fonte divulga."),
    h("div", { class: "filtros" }, seletor("Indicador no gráfico", ss.map(([k, x]) => [k, x.nome]), anoSel, v => { anoSel = v; desenhar(false); })),
    so(anoSel, "Escolha um indicador para ver o gráfico. O quadro completo está logo abaixo.", quadro),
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
    out.push(h("h2", {}, "Vamos crescer mais que o G20?"), h("section", { class: "cartao", style: "margin-top:12px" },
      h("p", { class: "fraco peq" }, `Crescimento real do PIB. De ${y0} em diante, projeção do FMI.`),
      linhas({ titulo: "Crescimento do PIB", rotulos: as, zero: true, fmt: v => valor(v, "%", 1), series: [{ nome: "Brasil", cor: "var(--s1)", valores: as.map(a => c.paises.BRA[a] ?? null) },
        { nome: "Média dos outros países do G20", cor: "var(--s2)", valores: as.map(a => { const v = out10.map(p => c.paises[p]?.[a]).filter(x => x != null); return v.length ? v.reduce((q, w) => q + w) / v.length : null; }) }] })));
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
/* rótulos fora do mapa (estados pequenos do litoral): posição vertical na coluna à direita */
const FORA = ["RN", "PB", "PE", "AL", "SE", "ES", "RJ"];
function mapaBrasil(met, sel, aoTocar, E = D.estados) {
  const G = D.mapa, m = E.metricas[met], caixa = h("div", { class: "mapa" });
  const com = Object.entries(E.ufs).filter(([, u]) => u.m[met]?.[0] != null).sort((a, b) => b[1].m[met][0] - a[1].m[met][0]);
  const pos = {}, faixa = {}, lim = {};
  com.forEach(([k, u], i) => { const v = u.m[met][0], f = m.faixas ? m.faixas(v) : 5 - Math.floor(i * 5 / com.length); pos[k] = i + 1; faixa[k] = f; (lim[f] ??= []).push(v); });
  /* m.faixas e m.cores: faixas fixas com cor e nome próprios (termômetro); sem elas, cinco grupos iguais */
  const fmt = v => valor(v, m.unidade, m.casas), cor = f => m.cores ? m.cores[f][0] : `var(--r${f})`, tinta = f => m.cores ? m.cores[f][1] : `var(--rt${f})`;
  const desenha = () => {
    const L = caixa.clientWidth, dir = 40, esc = (L - dir) / G.w, A = G.h * esc, fs = L < 420 ? 10.5 : 13;
    const svg = s("svg", { viewBox: `0 0 ${L} ${A}`, height: A, role: "group", "aria-label": "Mapa do Brasil: " + m.nome });
    const terra = s("g", { transform: `scale(${esc})` }), rot = s("g", { "pointer-events": "none" });
    for (const [k, g] of Object.entries(G.ufs)) {
      const u = E.ufs[k], v = u.m[met]?.[0], f = faixa[k];
      const p = s("path", { d: g.d, fill: f ? cor(f) : "var(--grade)", tabindex: 0, role: "button", "aria-pressed": String(k === sel), class: k === sel ? "uf sel" : "uf", "vector-effect": "non-scaling-stroke",
        "aria-label": `${u.nome}: ${fmt(v)}${pos[k] ? `, ${pos[k]}º de ${com.length}` : ""}` });
      const mostra = e => { const r = p.getBoundingClientRect(); dica.mostra(e.clientX || r.right, e.clientY || r.top, u.nome, [{ valor: fmt(v), nome: pos[k] ? `· ${pos[k]}º de ${com.length}` : "" }]); };
      p.addEventListener("pointermove", mostra); p.addEventListener("focus", mostra);
      p.addEventListener("pointerleave", () => dica.some()); p.addEventListener("blur", () => dica.some());
      p.addEventListener("click", () => aoTocar(k));
      p.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); aoTocar(k); } });
      terra.append(p);
      let [x, y] = g.c.map(q => q * esc);
      if (FORA.includes(k)) continue;
      if (k === "GO") { x -= 13 * esc; y += 12 * esc; }
      if (k === "TO") y += 6 * esc;
      if (k === "DF") rot.append(s("text", { x, y: y + 4, "text-anchor": "middle", class: "uft halo", style: `font-size:${fs}px` }, k));
      else rot.append(s("text", { x, y: y + 4, "text-anchor": "middle", class: "uft", style: `font-size:${fs}px;fill:${f ? tinta(f) : "var(--tinta2)"}` }, k));
    }
    /* o estado escolhido vai por último para o contorno não ficar escondido pelos vizinhos */
    const atual = terra.querySelector(".sel"); if (atual) terra.append(atual);
    let antes = -99;
    FORA.forEach(k => {
      const [x, y] = G.ufs[k].c.map(q => q * esc), ty = Math.max(y, antes + fs + 2); antes = ty;
      const tx = k === "ES" || k === "RJ" ? x + (k === "RJ" ? 38 : 34) * Math.max(esc, .8) : L - 26;
      rot.append(s("path", { d: `M${x} ${y}L${tx - 4} ${ty}`, stroke: "var(--tinta2)", "stroke-width": 1, fill: "none" }), s("circle", { cx: x, cy: y, r: 1.8, fill: "var(--tinta2)" }),
        s("text", { x: tx, y: ty + 4, class: "uft", style: `font-size:${fs}px;fill:var(--tinta)` }, k));
    });
    svg.append(terra, rot); caixa.replaceChildren(svg);
  };
  let larg = 0;
  new ResizeObserver(() => { if (caixa.clientWidth && caixa.clientWidth !== larg) { larg = caixa.clientWidth; desenha(); } }).observe(caixa);
  const alto = m.alto ? m.alto : m.unidade === "%" || m.bom < 0 ? "Maiores valores" : { renda_pc: "Os estados mais ricos, por pessoa", pib: "Os estados mais ricos, no total", pib_pc: "Os estados mais ricos, por pessoa" }[met] || "Os primeiros colocados";
  return h("div", { class: "mapalado" }, caixa, h("div", {}, h("h4", {}, alto),
    h("ol", { class: "ricos" }, com.slice(0, 7).map(([k, u]) => h("li", {}, h("button", { onclick: () => aoTocar(k) }, h("i", { style: `background:${cor(faixa[k])}` }), h("span", {}, u.nome), h("b", {}, fmt(u.m[met][0])))))),
    h("h4", {}, "Cores do mapa"), h("ul", { class: "cores" }, [5, 4, 3, 2, 1].filter(f => lim[f]).map(f => h("li", {}, h("i", { style: `background:${cor(f)}` }),
      `${m.cores ? m.cores[f][2] + ": " : ""}${fmt(Math.min(...lim[f]))} a ${fmt(Math.max(...lim[f]))}`))), com.length < 27 && h("p", { class: "fraco peq" }, "Estados em cinza não têm este dado.")));
}
let ufMet = "renda_pc", ufSel = "";
const varUf = (m, v) => !v || v[0] == null || v[1] == null || !v[1] ? null : m.tipo === "taxa" ? v[0] - v[1] : (v[0] - v[1]) / Math.abs(v[1]) * 100;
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
  const u = E.ufs[ufSel], pos = k => us.filter(([, x]) => x.m[k]?.[0] != null).sort((a, b) => (E.metricas[k].bom < 0 ? 1 : -1) * (a[1].m[k][0] - b[1].m[k][0])).findIndex(([q]) => q === ufSel) + 1;
  const ficha = so(u, "Escolha um estado para ver os números dele.", () => h("section", { class: "cartao" }, h("h3", {}, u.nome), h("p", { class: "fraco peq" }, `${u.regiao}. ${u.nota == null ? "" : `Nota de direção ${u.nota} de 100, com ${u.n_sinais} indicadores.`}`),
    h("ul", { class: "lista" }, Object.entries(E.metricas).filter(([k]) => u.m[k]?.[0] != null).map(([k, q]) => {
      const cr = q.tipo === "crescimento", x = cr ? u.m[k][0] : varUf(q, u.m[k]), c = x === null || !q.bom || Math.abs(x) < (q.tipo === "taxa" ? .3 : 1) ? "estavel" : x * q.bom > 0 ? "melhor" : "pior";
      return h("li", {}, h("span", {}, q.nome, h("br"), h("span", { class: "fraco peq" }, `${pos(k)}º de ${us.filter(([, z]) => z.m[k]?.[0] != null).length} · ${perIbge(q.periodo, q.freq)}`)), h("span", {}, valor(u.m[k][0], q.unidade, q.casas), h("br"), h("span", { class: "sinal " + c }, x === null ? "" : cr ? { melhor: "▲ crescendo", pior: "▼ caindo", estavel: "● estável" }[c] : (c === "melhor" ? "▲ " : c === "pior" ? "▼ " : "") + txVar(q, x))));
    }))));
  const pobres = E.metricas.renda_pc ? us.filter(([, x]) => x.m.renda_pc?.[0] != null).sort((a, b) => a[1].m.renda_pc[0] - b[1].m.renda_pc[0]).slice(0, 10) : [];
  const col = Object.entries(E.metricas);
  return [tit, h("p", {}, estadosResumo() || ""),
    h("div", { class: "filtros" }, seletor("Indicador", Object.entries(E.metricas).map(([k, x]) => [k, x.nome]), ufMet, v => { ufMet = v; desenhar(false); }),
      seletor("Estado", us.map(([k, x]) => [k, x.nome]).sort((a, b) => a[1].localeCompare(b[1])), ufSel, v => { ufSel = v; desenhar(false); })),
    h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, `${m.explica} ${perIbge(m.periodo, m.freq)}. Toque em um estado para ver a ficha.`),
      D.mapa ? mapaBrasil(ufMet, ufSel, k => { ufSel = k; desenhar(false); }) : null),
    h("div", { class: "grade" }, h("section", { class: "cartao" }, h("h3", {}, "Todos em ordem: " + m.nome.replace(/^[A-ZÁ](?=[a-zé])/, c => c.toLowerCase())), h("div", { style: "margin-top:12px" }, barras({ titulo: m.nome, linha: 24, corResto: semDestaque(ufSel), fmt: v => valor(v, m.unidade, m.casas), itens: com.map(([k, x]) => ({ nome: x.nome, valor: x.m[ufMet][0], destaque: k === ufSel, extra: varUf(m, x.m[ufMet]) === null ? "" : txVar(m, varUf(m, x.m[ufMet])) + " sobre o ano anterior" })) }))), ficha,
      pobres.length ? h("section", { class: "cartao" }, h("h3", {}, "Os dez estados mais pobres"), h("p", { class: "fraco peq" }, "Pela renda domiciliar por pessoa. Eles estão avançando?"), h("ul", { class: "lista" }, pobres.map(([, x]) => {
        const v = varUf(E.metricas.renda_pc, x.m.renda_pc);
        return h("li", {}, h("span", {}, x.nome, h("br"), h("span", { class: "fraco peq" }, x.regiao)), h("span", {}, valor(x.m.renda_pc[0], "R$", 0), h("br"), h("span", { class: "sinal " + (v > 1 ? "melhor" : v < -1 ? "pior" : "estavel") }, v === null ? "" : (v > 1 ? "▲ " : v < -1 ? "▼ " : "") + txVar(E.metricas.renda_pc, v) + " em um ano")));
      }))) : null),
    h("h2", {}, "Todos os estados, lado a lado"), tabela(["Estado", ...col.map(([, x]) => x.nome), "Nota de direção"], us.sort((a, b) => a[1].nome.localeCompare(b[1].nome)).map(([, x]) => [x.nome, ...col.map(([k, q]) => valor(x.m[k]?.[0], q.unidade, q.casas)), x.nota == null ? "–" : String(x.nota)]))];
}

/* ---------- Inflação ---------- */
let infGrupo = "", infBusca = "";
const DIA = ["Arroz", "Feijão - carioca (rajado)", "Café moído", "Leite longa vida", "Ovo de galinha", "Frango em pedaços", "Contrafilé", "Pão francês", "Óleo de soja", "Tomate", "Gasolina", "Etanol", "Ônibus urbano", "Energia elétrica residencial", "Gás de botijão", "Aluguel residencial", "Taxa de água e esgoto", "Plano de saúde", "Acesso à internet", "Ensino fundamental"];
const pctS = (v, c = 1) => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + nf(Math.abs(v), c) + "%";
function inflacaoResumo() {
  const I = D.inflacao; if (!I) return null;
  const [a, b] = I.grupos, g = I.geral;
  return `Os preços subiram ${valor(g.ano, "%", 2)} em 12 meses: o que custava R$ 100 agora custa R$ ${nf(100 + g.ano, 2)}. Quem mais pesou foi ${a.nome.toLowerCase()} (${pctS(a.ano)}), responsável por ${nf(a.contrib / g.ano * 100, 0)}% da alta, seguido de ${b.nome.toLowerCase()} (${pctS(b.ano)}).`;
}
function inflacao() {
  const I = D.inflacao, tit = h("h1", {}, "O que está pesando no bolso");
  if (!I) return [tit, vazio()];
  const g = I.geral, quando = perIbge(I.periodo, "M"), G = I.grupos, sel = G.find(x => x.nome === infGrupo), meses = Object.keys(g.serie);
  const cor = v => v > g.ano ? "pior" : v < 0 ? "melhor" : "estavel", nota = v => h("span", { class: "sinal " + cor(v) }, (v > 0 ? "▲ " : v < 0 ? "▼ " : "") + pctS(v));
  /* produtos com peso mínimo no orçamento, para a lista não ser tomada por itens que quase ninguém compra */
  const P = I.produtos.filter(x => x[4] >= .03).sort((a, b) => b[3] - a[3]), dia = DIA.map(n => I.produtos.find(x => x[0] === n)).filter(Boolean).sort((a, b) => b[3] - a[3]);
  const lim = x => x[0].replace(" - carioca (rajado)", " carioca").replace(" residencial", "").replace("Taxa de água", "Água"), lista = l => h("ul", { class: "lista" }, l.map(x => h("li", {}, h("span", {}, lim(x), h("br"), h("span", { class: "fraco peq" }, x[1])), nota(x[3]))));
  const achados = h("div"), semAcento = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const procura = () => { const q = semAcento(infBusca.trim()); if (q.length < 2) return achados.replaceChildren(h("p", { class: "fraco peq" }, `${I.produtos.length} produtos e serviços. Digite pelo menos duas letras.`));
    const r = I.produtos.filter(x => semAcento(x[0]).includes(q)); achados.replaceChildren(r.length ? tabela(["Produto", "No mês", "Em 12 meses"], r.slice(0, 40).map(x => [x[0], pctS(x[2]), nota(x[3])])) : h("p", { class: "fraco" }, "Nenhum produto com esse nome na lista do IBGE.")); };
  procura();
  const casa = I.casa;
  return [tit, h("p", {}, inflacaoResumo()),
    h("div", { class: "grade kpi" }, [["Inflação em 12 meses", valor(g.ano, "%", 2), `era ${valor(g.ano_ant, "%", 2)} um ano antes`], ["Inflação do mês", valor(g.mes, "%", 2), quando], ["Comida para casa", pctS(casa), casa > g.ano ? "subiu mais que a média" : "subiu menos que a média"], ["Meta do governo", "3%", g.ano > 4.5 ? "passou do teto de 4,5%" : g.ano < 1.5 ? "abaixo do piso de 1,5%" : "dentro da margem de 1,5% a 4,5%"]].map(([a, b, c]) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, a), h("span", { class: "num" }, b), h("span", { class: "fraco peq" }, c)))),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, "Quanto cada grupo subiu"), h("p", { class: "fraco peq" }, `12 meses até ${quando}. Em verde, quem subiu mais que a média de ${valor(g.ano, "%", 2)}.`), barras({ titulo: "Alta por grupo", fmt: v => valor(v, "%", 1), itens: [...G].sort((a, b) => b.ano - a.ano).map(x => ({ nome: x.nome, valor: x.ano, destaque: x.ano > g.ano, extra: `no mês ${pctS(x.mes, 2)}` })) })),
      h("section", { class: "cartao" }, h("h3", {}, "Quanto cada grupo pesou"), h("p", { class: "fraco peq" }, `Parte de cada grupo nos ${valor(g.ano, "%", 2)}, em pontos percentuais. Junta a alta com o tamanho do gasto no orçamento das famílias.`), barras({ titulo: "Peso na inflação", fmt: v => nf(v, 2), corResto: "var(--s1)", itens: G.map(x => ({ nome: x.nome, valor: x.contrib, extra: `${nf(x.peso, 0)}% do orçamento das famílias` })) }))),
    h("h2", {}, "Preços do dia a dia"), h("p", { class: "fraco" }, "Mudança em 12 meses. Em vermelho, o que subiu mais que a inflação; em verde, o que ficou mais barato."),
    h("section", { class: "cartao" }, h("div", { class: "grade dois", style: "margin:0" }, lista(dia.slice(0, Math.ceil(dia.length / 2))), lista(dia.slice(Math.ceil(dia.length / 2))))),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, "O que mais subiu"), lista(P.slice(0, 10))), h("section", { class: "cartao" }, h("h3", {}, "O que mais caiu"), lista(P.filter(x => x[3] < 0).slice(-10).reverse()))),
    h("h2", {}, "Procure um produto"), h("section", { class: "cartao" }, h("input", { type: "search", placeholder: "Exemplo: café, gasolina, aluguel", "aria-label": "Procurar produto", value: infBusca, style: "width:100%;margin-bottom:12px", oninput: e => { infBusca = e.target.value; procura(); } }), achados),
    h("h2", {}, "Nos últimos três anos"), h("div", { class: "filtros" }, seletor("Grupo", G.map(x => [x.nome, x.nome]), infGrupo, v => { infGrupo = v; desenhar(false); })),
    so(sel, "Escolha um grupo para comparar com a inflação geral.", () => h("section", { class: "cartao" }, h("h3", {}, `${sel.nome} e inflação geral`), h("p", { class: "fraco peq" }, "Alta acumulada em 12 meses."), linhas({ titulo: sel.nome, rotulos: meses, rotuloLongo: p => perIbge(p, "M"), tickX: p => p.endsWith("01") ? p.slice(0, 4) : "", zero: true, fmt: v => valor(v, "%", 1), altura: 240, series: [{ nome: sel.nome, cor: "var(--s2)", valores: meses.map(p => sel.serie[p]) }, { nome: "Inflação geral", cor: "var(--s1)", valores: meses.map(p => g.serie[p]) }] }))),
    h("h2", {}, "Onde os preços sobem mais"), h("section", { class: "cartao" }, h("p", { class: "fraco peq" }, `Inflação em 12 meses nas ${I.regioes.length} regiões pesquisadas pelo IBGE. Em verde, acima da média do país.`), barras({ titulo: "Inflação por região", fmt: v => valor(v, "%", 2), itens: I.regioes.map(([n, v, c]) => ({ nome: n, valor: v, destaque: v > g.ano, extra: c == null ? "" : `comida para casa ${pctS(c)}` })) })),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "O IPCA mede os preços para famílias com renda de 1 a 40 salários mínimos. Fonte: ", h("a", { href: "https://sidra.ibge.gov.br/tabela/7060", target: "_blank", rel: "noopener" }, "IBGE, tabela 7060"), ". As listas de maiores altas e quedas deixam de fora itens com menos de 0,03% do orçamento.")];
}

/* ---------- Emprego com carteira ---------- */
let empMet = "mil", empSel = "";
const vagas = v => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + nf(Math.abs(v), 0), milhoes = v => v >= 1e6 ? nf(v / 1e6, 1) + " mi" : nf(v, 0);
const JANA = p => p.slice(4) === "01" ? `janeiro de ${p.slice(0, 4)}` : `janeiro a ${new Date(2020, +p.slice(4) - 1, 1).toLocaleDateString("pt-BR", { month: "long" })} de ${p.slice(0, 4)}`;
function empregoResumo() {
  const X = D.caged?.setor; if (!X) return null;
  const s = X.serie, p = X.periodo, ano = a => Object.entries(s).filter(([k]) => k.slice(0, 4) === String(a) && k.slice(4) <= p.slice(4)).reduce((t, [, v]) => t + v, 0);
  const a = ano(+p.slice(0, 4)), b = ano(p.slice(0, 4) - 1), d = (a / b - 1) * 100;
  return `De ${JANA(p)}, o país ${a >= 0 ? "criou" : "perdeu"} ${nf(Math.abs(a), 0)} vagas com carteira` + (a > 0 && b > 0 ? `, ${nf(Math.abs(d), 0)}% ${d < 0 ? "a menos" : "a mais"} que no mesmo período do ano anterior. ` : ". ") + `Em ${perIbge(p, "M")}, o saldo foi de ${vagas(s[p])}.`;
}
function emprego() {
  const X = D.caged?.setor, M = D.caged?.mte, tit = h("h1", {}, "Contratações e demissões com carteira");
  if (!X) return [tit, vazio()];
  const p = X.periodo, s = X.serie, ms = Object.keys(s), doze = ms.slice(11).map((k, i) => [k, ms.slice(i, i + 12).reduce((t, q) => t + s[q], 0)]);
  const mud = (a, b) => { if (a == null || b == null) return null; const c = Math.abs(a - b) < Math.abs(b) * .03 ? "estavel" : a > b ? "melhor" : "pior"; return h("span", { class: "sinal " + c }, `${{ melhor: "▲ mais", pior: "▼ menos", estavel: "● parecido" }[c]}: era ${vagas(b)}`); };
  const gen = genero(), out = [tit, h("p", {}, empregoResumo()), gen.length ? irPara([["emp-genero", "Mulheres e homens"], ["emp-setor", "Por setor"], ["emp-uf", "Por estado"]]) : null], kpi = (a, b, c) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, a), h("span", { class: "num" }, b), c);
  const G = M?.grandes, B = M?.estados.BR;
  out.push(h("div", { class: "grade kpi" }, kpi("Trabalhadores com carteira", nf(X.estoque / 1e6, 1) + " mi", h("span", { class: "fraco peq" }, perIbge(p, "M"))),
    B && [kpi("Contratações no ano", milhoes(B.ano[0]), h("span", { class: "fraco peq" }, B.ano_ant ? `era ${milhoes(B.ano_ant[0])}` : "")), kpi("Demissões no ano", milhoes(B.ano[1]), h("span", { class: "fraco peq" }, B.ano_ant ? `era ${milhoes(B.ano_ant[1])}` : "")),
      M.salario.BR && kpi("Salário de quem foi contratado", valor(M.salario.BR[0], "R$", 0), h("span", { class: "fraco peq" }, `${pctS(M.salario.BR[1])} no mês, sem a inflação`))]),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, "Vagas em cada mês"), h("p", { class: "fraco peq" }, "Contratações menos demissões. Dezembro é sempre negativo, porque acabam os contratos de fim de ano."), barras({ titulo: "Vagas por mês", fmt: vagas, corResto: "var(--s1)", itens: ms.slice(-13).map(k => ({ nome: perIbge(k, "M"), valor: s[k] })) })),
      h("section", { class: "cartao" }, h("h3", {}, "Vagas criadas em 12 meses"), h("p", { class: "fraco peq" }, "Soma dos últimos 12 meses. Tira o efeito da época do ano e mostra a tendência."), linhas({ titulo: "Vagas em 12 meses", rotulos: doze.map(x => x[0]), rotuloLongo: k => perIbge(k, "M"), tickX: k => k.endsWith("01") ? k.slice(0, 4) : "", zero: true, altura: 330, fmt: v => nf(v / 1e6, 1) + " mi", series: [{ nome: "Vagas", cor: "var(--s1)", valores: doze.map(x => x[1]) }] }))),
    gen, h("h2", { id: "emp-setor" }, "Por setor"), h("p", { class: "fraco" }, `Vagas criadas de ${JANA(p)}.`),
    h("section", { class: "cartao" }, h("ul", { class: "lista" }, [...X.setores].sort((a, b) => b.ano[0] - a.ano[0]).map(i => h("li", {}, h("span", {}, i.nome, h("br"), h("span", { class: "fraco peq" }, `${perIbge(p, "M")}: ${vagas(i.mes)}`)), h("span", {}, vagas(i.ano[0]), h("br"), mud(...i.ano)))))));
  if (!M) return [...out, h("p", { class: "fraco" }, "O relatório por estado do Ministério do Trabalho ainda não foi lido.")];
  out.push(h("p", { class: "fraco", style: "margin-top:16px" }, "Quem contratou e quem demitiu no ano:"), tabela(["Setor", "Contratações", "Demissões", "Saldo"], Object.entries(G).filter(([k]) => k !== "BR").sort((a, b) => b[1].ano[2] - a[1].ano[2]).map(([k, x]) => [k, nf(x.ano[0], 0), nf(x.ano[1], 0), vagas(x.ano[2])])));
  const pop = k => D.contas?.estados[k]?.populacao, por = (v, k) => v == null || !pop(k) ? null : v / pop(k) * 1000;
  const metricas = {
    mil: ["Vagas criadas no ano, por mil habitantes", "Compara estados grandes e pequenos de forma justa.", 1, (x, k) => [por(x.ano[2], k), por(x.ano_ant?.[2], k)]],
    ano: ["Vagas criadas no ano", "Contratações menos demissões.", 0, x => [x.ano[2], x.ano_ant?.[2] ?? null]],
    mes: ["Vagas criadas no mês", "Contratações menos demissões no último mês.", 0, x => [x.mes[2], null]],
    adm: ["Contratações no ano", "Pessoas contratadas com carteira.", 0, x => [x.ano[0], x.ano_ant?.[0] ?? null]],
    sal: ["Salário de quem foi contratado", "Salário médio de entrada no último mês.", 0, (x, k) => [M.salario[k]?.[0] ?? null, null]] };
  const BB = { metricas: {}, ufs: {} };
  for (const [k, [nome, explica, casas]] of Object.entries(metricas)) BB.metricas[k] = { nome, explica, casas, unidade: k === "sal" ? "R$" : "", tipo: "valor", bom: 1 };
  for (const [k, u] of Object.entries(D.estados.ufs)) { const x = M.estados[k]; BB.ufs[k] = { nome: u.nome, x, m: x ? Object.fromEntries(Object.entries(metricas).map(([q, f]) => [q, f[3](x, k)])) : {} }; }
  if (!Object.values(BB.ufs).some(u => u.m.mil?.[0] != null)) { delete BB.metricas.mil; if (empMet === "mil") empMet = "ano"; }
  const m = BB.metricas[empMet], us = Object.entries(BB.ufs).filter(([, u]) => u.x), u = BB.ufs[empSel], x = u?.x, sal = M.salario[empSel], escolhe = k => { empSel = k; desenhar(false); }, cx = v => valor(v, m.unidade, m.casas);
  out.push(h("h2", { id: "emp-uf" }, "Por estado"), h("div", { class: "filtros" }, seletor("O que comparar", Object.entries(BB.metricas).map(([k, q]) => [k, q.nome]), empMet, v => { empMet = v; desenhar(false); }), seletor("Estado", us.map(([k, q]) => [k, q.nome]).sort((a, b) => a[1].localeCompare(b[1])), empSel, escolhe)),
    h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, `${m.explica} Dados até ${perIbge(M.periodo, "M")}. Toque em um estado para ver o detalhe.`), D.mapa ? mapaBrasil(empMet, empSel, escolhe, BB) : null),
    so(x, "Escolha um estado para ver os números dele.", () => [h("h3", { style: "margin-top:20px" }, u.nome), h("div", { class: "grade kpi" }, kpi("Saldo no ano", vagas(x.ano[2]), mud(x.ano[2], x.ano_ant?.[2])), kpi("Contratações no ano", nf(x.ano[0], 0), h("span", { class: "fraco peq" }, `Demissões: ${nf(x.ano[1], 0)}`)), kpi(`Saldo em ${perIbge(M.periodo, "M")}`, vagas(x.mes[2]), h("span", { class: "fraco peq" }, `${nf(x.mes[0], 0)} entraram, ${nf(x.mes[1], 0)} saíram`)), sal && kpi("Salário de entrada", valor(sal[0], "R$", 0), h("span", { class: "fraco peq" }, `${pctS(sal[1])} no mês, sem a inflação`)))]),
    h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Todos em ordem: " + m.nome.toLowerCase()), h("div", { style: "margin-top:12px" }, barras({ titulo: m.nome, linha: 24, corResto: semDestaque(empSel), fmt: cx, itens: us.filter(([, q]) => q.m[empMet][0] != null).sort((a, b) => b[1].m[empMet][0] - a[1].m[empMet][0]).map(([k, q]) => ({ nome: q.nome, valor: q.m[empMet][0], destaque: k === empSel })) }))),
    h("h2", {}, "Todos os estados, lado a lado"), tabela(["Estado", "Contratações no ano", "Demissões no ano", "Saldo no ano", "Um ano antes", "Saldo no mês", "Salário de entrada"], [...us].sort((a, b) => a[1].nome.localeCompare(b[1].nome)).map(([k, q]) => [q.nome, nf(q.x.ano[0], 0), nf(q.x.ano[1], 0), vagas(q.x.ano[2]), vagas(q.x.ano_ant?.[2]), vagas(q.x.mes[2]), M.salario[k] ? valor(M.salario[k][0], "R$", 0) : "–"])),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "Só conta emprego com carteira; quem trabalha por conta própria ou sem registro não aparece aqui. O mês mais recente costuma ser revisado depois, quando empresas enviam dados atrasados. Fontes: ", h("a", { href: M.pagina, target: "_blank", rel: "noopener" }, "Ministério do Trabalho, Novo Caged"), " (estados, contratações e demissões) e ", h("a", { href: "https://www3.bcb.gov.br/sgspub/", target: "_blank", rel: "noopener" }, "Banco Central, séries 28763 a 28772"), " (vagas por setor e por mês)."));
  return out;
}

/* ---------- Setores ---------- */
let setRamo = "";
const ritmo = i => { const d = i.cresc - i.cresc_ant; return Math.abs(d) < .2 ? ["estavel", "● mesmo ritmo"] : d > 0 ? ["melhor", "▲ acelerou"] : ["pior", "▼ desacelerou"]; };
const cartaoSetor = i => { const [c, t] = ritmo(i); return h("a", { class: "cartao", href: "#setores", style: "text-decoration:none" }, h("h3", {}, i.nome), h("span", { class: "num" }, `${i.cresc > 0 ? "+" : ""}${valor(i.cresc, "%", 1)}`), h("span", { class: "sinal " + c }, `${t}: era ${valor(i.cresc_ant, "%", 1)}`), h("span", { class: "fraco peq" }, `${valor(i.peso, "%", 1)} da economia, ${valor(i.valor, "R$ mi")} em um ano`)); };
const RAMOS = { industria: "Indústria", servicos: "Serviços", comercio: "Comércio", safra: "Safra do campo", pecuaria: "Carnes, leite e ovos" };
function setoresResumo() {
  const P = D.setores?.pib; if (!P) return null;
  /* ramos finais: agropecuária mais as divisões de indústria e serviços */
  const r = P.itens.filter(i => (i.pai || i.nome === "Agropecuária") && i.contrib !== null).sort((a, b) => b.contrib - a.contrib);
  const f = i => `${i.nome.toLowerCase()} (${valor(i.cresc, "%", 1)})`, cai = r.filter(i => i.cresc < 0).reverse(), zero = r.filter(i => i.cresc === 0);
  return `Quem mais puxou a economia em um ano: ${nomes(r.slice(0, 3).map(f))}. ` + (cai.length ? `${cai.length > 1 ? "Encolheram" : "Encolheu"}: ${nomes(cai.map(f))}. ` : "Nenhum setor encolheu. ") + (zero.length ? `Parados: ${nomes(zero.map(i => i.nome.toLowerCase()))}.` : "");
}
function setores() {
  const X = D.setores, tit = h("h1", {}, "A economia por setor");
  if (!X) return [tit, vazio()];
  const P = X.pib, g = P.itens.filter(i => !i.pai), quando = perIbge(P.periodo, "T"), pc = v => valor(v, "%", 1);
  const cores = ["var(--s3)", "var(--s2)", "var(--s1)"], tris = Object.keys(g[0].serie), E = X.emprego, dp = p => (p[0] / p[1] - 1) * 100, sg = v => (v > 0 ? "+" : v < 0 ? "−" : "") + nf(Math.abs(v), 1) + "%";
  const linha = (i, sub) => { const [c, t] = ritmo(i); return h("tr", {}, h("td", { style: sub ? "padding-left:18px" : "font-weight:600" }, i.nome), h("td", {}, valor(i.valor, "R$ mi")), h("td", {}, pc(i.peso)), h("td", {}, pc(i.cresc)), h("td", {}, pc(i.cresc_ant)), h("td", {}, h("span", { class: "sinal " + c }, t)), h("td", {}, (i.contrib > 0 ? "+" : i.contrib < 0 ? "−" : "") + nf(Math.abs(i.contrib), 2) + " p.p.")); };
  let ramo;
  if (!setRamo) ramo = null;
  else if (setRamo === "pecuaria" && D.ramos?.pecuaria) {
    const p = D.ramos.pecuaria;
    ramo = [h("p", { class: "fraco peq" }, `Quatro trimestres até o ${perIbge(p.periodo, "T")}, contra os quatro anteriores. Carnes em peso de carcaça.`),
      tabela(["Produto", "Produção", "Um ano antes", "Mudança"], p.itens.map(i => [i.nome, ...i.doze.map(v => `${nf(v, 1)} ${i.unidade}`), h("span", { class: "sinal " + (Math.abs(dp(i.doze)) < 1 ? "estavel" : dp(i.doze) > 0 ? "melhor" : "pior") }, sg(dp(i.doze)))]))];
  } else if (setRamo === "pecuaria") ramo = [vazio()];
  else if (setRamo === "safra") {
    const s = X.safra, ton = v => nf(v / 1e6, 1) + " mi t";
    ramo = [h("p", { class: "fraco peq" }, `Estimativa do IBGE em ${perIbge(s.periodo, "M")} para a safra de ${s.periodo.slice(0, 4)}, contra a estimativa do mesmo mês do ano anterior.`),
      tabela(["Produto", "Safra atual", "Safra anterior", "Mudança"], s.itens.map(i => [i.nome, ton(i.ton[0]), i.ton[1] ? ton(i.ton[1]) : "–", i.ton[1] ? h("span", { class: "sinal " + (Math.abs(dp(i.ton)) < 1 ? "estavel" : dp(i.ton) > 0 ? "melhor" : "pior") }, sg(dp(i.ton))) : "–"]))];
  } else {
    const r = X[setRamo], it = [...r.itens].sort((a, b) => b.valor - a.valor), n = it.filter(i => i.valor > 0).length;
    ramo = [h("p", { class: "fraco peq" }, `${{ industria: "Produção", servicos: "Volume de serviços", comercio: "Volume de vendas" }[setRamo]}, ${perIbge(r.periodo, "Y")} contra os mesmos meses do ano anterior. ${n} de ${it.length} ramos cresceram. Em verde, quem cresceu.`),
      barras({ titulo: RAMOS[setRamo], fmt: pc, itens: it.map(i => ({ nome: i.nome, valor: i.valor, destaque: i.valor > 0 })) })];
  }
  return [tit, h("p", {}, setoresResumo()), irPara([["energia", "Energia elétrica"], ["combustiveis", "Petróleo e combustíveis"], ["ramos", "Indústria, comércio, serviços e campo"], ["tamanho", "O tamanho de 68 atividades"], ["divisoes", "Emprego e salário por atividade"]]),
    h("div", { class: "grade kpi tres" }, g.map(cartaoSetor)),
    h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Crescimento dos três grandes setores"), h("p", { class: "fraco peq" }, `Crescimento real em quatro trimestres, até o ${quando}.`),
      linhas({ titulo: "Crescimento por setor", rotulos: tris, rotuloLongo: p => perIbge(p, "T"), tickX: p => p.endsWith("01") ? p.slice(0, 4) : "", zero: true, fmt: pc, altura: 250, series: g.map((i, k) => ({ nome: i.nome, cor: cores[k], valores: tris.map(t => i.serie[t] ?? null) })) })),
    h("h2", {}, "Raio-x de cada setor"), h("p", { class: "fraco" }, `Quatro trimestres até o ${quando}. A contribuição mostra quanto cada setor somou ao crescimento: um setor pequeno que cresce muito pode puxar mais que um grande parado.`),
    h("div", { class: "rolar" }, h("table", {}, h("thead", {}, h("tr", {}, ["Setor", "Valor em um ano", "Peso", "Cresceu", "Um ano antes", "Ritmo", "Contribuição"].map(t => h("th", { scope: "col" }, t)))), h("tbody", {}, g.map(i => [linha(i), ...P.itens.filter(f => f.pai === i.nome).map(f => linha(f, true))]).flat()))),
    energiaSetor(), combustivelSetor(),
    h("h2", { id: "ramos" }, "Dentro de cada ramo"), h("div", { class: "filtros" }, seletor("Ramo", Object.entries(RAMOS), setRamo, v => { setRamo = v; desenhar(false); })), so(setRamo, "Escolha um ramo para ver os produtos e as atividades dele.", () => h("section", { class: "cartao" }, h("h3", {}, RAMOS[setRamo]), ramo)),
    h("h2", {}, "Emprego e salário por setor"), h("p", { class: "fraco" }, `${perIbge(E.periodo, "T")} contra o mesmo trimestre do ano anterior. Inclui trabalho com e sem carteira; o salário já desconta a inflação.`),
    tabela(["Setor", "Trabalhadores", "Em um ano", "Salário médio", "Em um ano"], [...E.itens].sort((a, b) => b.pessoas[0] - a.pessoas[0]).map(i => [i.nome, nf(i.pessoas[0] / 1000, 1) + " mi", ...[i.pessoas, i.renda].flatMap((p, k) => { const v = dp(p), el = h("span", { class: "sinal " + (Math.abs(v) < 1 ? "estavel" : v > 0 ? "melhor" : "pior") }, sg(v)); return k ? [valor(p[0], "R$", 0), el] : [el]; })])),
    atividadesSetor(),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "Fonte: IBGE, tabelas ", [1846, 5932, 8888, 8688, 8883, 6588, 5434, 5442, 9510, 1092, 1093, 1094, 1086, 7524].flatMap((t, k) => [k ? ", " : "", h("a", { href: `https://sidra.ibge.gov.br/tabela/${t}`, target: "_blank", rel: "noopener" }, String(t))]), "; ", elo("PIB por atividade, IBGE", D.atividades68?.url || "https://www.ibge.gov.br"), "; ", elo("geração de energia, ONS", "https://dados.ons.org.br/dataset/balanco-energia-subsistema"), "; consumo de energia, Banco Central (1402 a 1405); ", elo("petróleo e combustíveis, ANP", "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos"), ".")];
}

/* ---------- Gasto do governo ---------- */
let gasArea = "";
const reaisDe = (G, p) => p[1] ? (p[0] / (p[1] * G.inflacao) - 1) * 100 : null; /* variação já sem a inflação */
const txReal = v => v === null ? "novo" : v > 300 ? "mais que triplicou" : (v > 0 ? "+" : v < 0 ? "−" : "") + nf(Math.abs(v), 1) + "%";
function gastosResumo() {
  const G = D.gastos; if (!G) return null;
  const t = G.total[0], cem = n => { const a = G.areas.find(x => x.nome === n); return a ? "R$ " + nf(a.valor[0] / t * 100, 0) : "–"; };
  return `De cada R$ 100 gastos pelo governo federal, ${cem("Previdência")} vão para a Previdência, ${cem("Dívida: juros e amortização")} para a dívida, ${cem("Saúde")} para a saúde e ${cem("Educação")} para a educação.`;
}
function gastos() {
  const G = D.gastos, tit = h("h1", {}, "Para onde vai o dinheiro do governo");
  if (!G) return [tit, vazio()];
  const us = v => valor(v, "R$ mi"), t = G.total[0], quando = `jan–${MES[G.mes - 1]} ${G.ano}`, nat = n => G.natureza.find(x => x.nome === n), A = G.areas;
  if (!A.some(a => a.nome === gasArea)) gasArea = "";
  const kpi = (n, p) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, n), h("span", { class: "num" }, us(p[0])), h("span", { class: "fraco peq" }, `${nf(p[0] / t * 100, 1)}% do total`), h("span", { class: "sinal neutro" }, `${txReal(reaisDe(G, p))} acima da inflação`.replace(/^−(.*) acima da inflação/, "−$1 descontada a inflação").replace("mais que triplicou acima da inflação", "mais que triplicou")));
  const barra = l => l.map(a => ({ nome: a.nome, valor: a.valor[0], destaque: a.nome === gasArea, extra: `${nf(a.valor[0] / t * 100, 1)}% do total; ${txReal(reaisDe(G, a.valor))} em um ano, sem a inflação` }));
  const area = A.find(a => a.nome === gasArea), juros = nat("Juros da dívida"), inv = nat("Investimentos");
  const J = S().juros_divida;
  return [tit, h("p", {}, gastosResumo() + (juros && inv && inv.valor[0] ? ` Só em juros foram ${us(juros.valor[0])}, ${nf(juros.valor[0] / inv.valor[0], 0)} vezes o que foi para investimentos (${us(inv.valor[0])}).` : "")),
    h("p", { class: "fraco peq" }, `Gasto federal de janeiro a ${new Date(2020, G.mes - 1, 1).toLocaleDateString("pt-BR", { month: "long" })} de ${G.ano}: ${us(t)}. O Tesouro publica a cada dois meses. Inclui o pagamento da dívida, mas não a parte trocada por dívida nova.`),
    orcAncoras().length ? irPara([...orcAncoras(), ["gas-area", "Por área"]]) : null,
    h("div", { class: "grade kpi" }, ["Previdência", "Saúde", "Educação"].map(n => kpi(n, A.find(a => a.nome === n).valor)), juros && kpi("Juros da dívida", juros.valor)),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, "Por área"), h("p", { class: "fraco peq" }, `As 15 maiores, ${quando}.${gasArea ? " Em verde, a área escolhida abaixo." : ""}`), barras({ titulo: "Gasto por área", corResto: semDestaque(gasArea), fmt: us, itens: barra(A.slice(0, 15)) })),
      h("section", { class: "cartao" }, h("h3", {}, "Por tipo de gasto"), h("p", { class: "fraco peq" }, `O mesmo dinheiro, visto de outro jeito, ${quando}.`), barras({ titulo: "Gasto por tipo", fmt: us, corResto: "var(--s1)", itens: barra([...G.natureza].sort((a, b) => b.valor[0] - a.valor[0])) }))),
    J ? h("section", { class: "cartao", style: "margin-top:16px" }, h("div", { class: "gtop" }, h("h3", {}, "Peso dos juros no PIB"), sinal(J.comp)), h("p", { class: "fraco peq" }, "Juros pagos por todo o setor público (União, estados, municípios e estatais) em 12 meses, como parte do PIB. Fonte: Banco Central."),
      linhas({ titulo: "Juros da dívida, % do PIB", rotulos: J.pontos.slice(-120).map(p => p[0]), rotuloLongo: d => per(d, "M"), tickX: d => d.slice(5, 7) === "01" ? d.slice(0, 4) : "", fmt: v => valor(v, "%", 1), zero: true, series: [{ nome: "Juros", cor: "var(--s1)", valores: J.pontos.slice(-120).map(p => p[1]) }] })) : null,
    ...gastosTudo(),
    h("h2", { id: "gas-area" }, "Dentro de cada área"), h("div", { class: "filtros" }, seletor("Área", A.map(a => [a.nome, a.nome]), gasArea, v => { gasArea = v; desenhar(false); })),
    so(area, "Escolha uma área para ver no que o dinheiro foi gasto.", () => h("section", { class: "cartao" }, h("h3", {}, area.nome), h("p", { class: "fraco peq" }, `${us(area.valor[0])} gastos, ${nf(area.valor[0] / area.previsto * 100, 0)}% do previsto para o ano inteiro.`), barras({ titulo: area.nome, fmt: us, corResto: "var(--s1)", itens: area.programas.map(([n, v, b]) => ({ nome: n, valor: v, extra: `${txReal(reaisDe(G, [v, b]))} em um ano, sem a inflação` })) }))),
    h("h2", {}, "Todas as áreas"), h("p", { class: "fraco" }, "A mudança já desconta a inflação. Aumento de gasto não é bom nem ruim por si só, por isso não há cor. Parte da diferença pode ser só a data do pagamento, sobretudo na dívida."),
    tabela(["Área", "Gasto", "De cada R$ 100", "Um ano antes", "Mudança real", "Já usou do previsto"], A.map(a => [a.nome, us(a.valor[0]), "R$ " + nf(a.valor[0] / t * 100, 2), us(a.valor[1]), txReal(reaisDe(G, a.valor)), a.previsto ? nf(a.valor[0] / a.previsto * 100, 0) + "%" : "–"])),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, h("a", { href: "https://siconfi.tesouro.gov.br", target: "_blank", rel: "noopener" }, "Tesouro Nacional, Siconfi (relatório RREO, anexos 1 e 2)"))];
}

/* ---------- Contas dos estados ---------- */
let conMet = "divida";
/* v: [atual, um ano antes]; tudo como parte da receita para comparar estados de tamanhos diferentes */
const CONTAS = {
  divida: ["Dívida", "%", 0, "taxa", -1, "Dívida líquida como parte da receita de um ano. O limite da lei é 200%. Negativo quer dizer que o estado tem mais dinheiro guardado que dívida.", c => c.divida?.pct],
  pessoal: ["Gasto com servidores", "%", 1, "taxa", -1, "Folha do Executivo, com aposentados, como parte da receita de um ano. O limite da lei é 49%, ou 48,6% onde há tribunal de contas dos municípios.", c => c.pessoal?.pct],
  resultado: ["Sobra ou falta de dinheiro", "%", 1, "taxa", 1, "Receita menos despesa no ano, sem contar a dívida, como parte da receita. Negativo quer dizer que gastou mais do que arrecadou.", c => c.primario.map((v, i) => v == null || !c.receita[i] ? null : v / c.receita[i] * 100)],
  investimento: ["Investimento", "%", 1, "taxa", 1, "Obras e equipamentos como parte da receita do ano.", c => c.investimento.map((v, i) => v == null || !c.receita[i] ? null : v / c.receita[i] * 100)],
  icms: ["ICMS por habitante", "R$", 0, "valor", 1, "Principal imposto dos estados, somado em 12 meses e dividido pela população. O ano anterior está corrigido pela inflação.", c => c.icms.map((v, i) => v == null || !c.populacao ? null : v * 1e6 / c.populacao * (i ? c.inflacao : 1))],
  fpe: ["Dependência de Brasília", "%", 0, "taxa", -1, "Quanto da receita vem do Fundo de Participação dos Estados, repassado pela União.", c => c.fpe.map((v, i) => v == null || !c.rcl[i] ? null : v / c.rcl[i] * 100)]
};
function contasBase() {
  const metricas = {}, ufs = {};
  for (const [k, [nome, unidade, casas, tipo, bom, explica]] of Object.entries(CONTAS)) metricas[k] = { nome, unidade, casas, tipo, bom, explica };
  for (const [k, u] of Object.entries(D.estados.ufs)) { const c = D.contas.estados[k]; ufs[k] = { nome: u.nome, regiao: u.regiao, c, m: c ? Object.fromEntries(Object.entries(CONTAS).map(([q, x]) => [q, x[6](c) || [null, null]])) : {} }; }
  return { metricas, ufs };
}
function contasResumo() {
  if (!D.contas || !D.estados) return null;
  const l = Object.values(contasBase().ufs).filter(u => u.c), n = (t, f) => { const x = l.filter(f).map(u => u.nome); return x.length ? `${t}: ${nomes(x)}. ` : ""; };
  const neg = l.filter(u => u.m.resultado[0] < 0).length;
  return n("Gastam com servidores mais do que a lei permite", u => u.c.alertas.includes("folha acima do limite da lei")) + n("Dívida acima do limite", u => u.c.alertas.includes("dívida acima do limite")) + `${neg} dos ${l.length} estados gastaram mais do que arrecadaram no ano, sem contar a dívida.`;
}
function contas() {
  const tit = h("h1", {}, "As contas de cada estado");
  if (!D.contas || !D.estados) return [tit, vazio()];
  const B = contasBase(), m = B.metricas[conMet], us = Object.entries(B.ufs).filter(([, u]) => u.c), us$ = v => valor(v, "R$ mi");
  if (!B.ufs[ufSel]?.c) ufSel = "";
  const com = us.filter(([, u]) => u.m[conMet][0] != null).sort((a, b) => b[1].m[conMet][0] - a[1].m[conMet][0]), u = B.ufs[ufSel], c = u?.c;
  const mudou = (k, q) => { const x = varUf(B.metricas[k], q.m[k]); if (x === null) return null; const r = Math.abs(x) < (B.metricas[k].tipo === "taxa" ? .3 : 1) ? "estavel" : x * B.metricas[k].bom > 0 ? "melhor" : "pior"; return h("span", { class: "sinal " + r }, (r === "estavel" ? "● " : x > 0 ? "▲ " : "▼ ") + txVar(B.metricas[k], x)); };
  const fim = c && `${MES[c.periodo[1] - 1]}/${c.periodo[0]}`, atras = us.filter(([, x]) => x.c.periodo.join() !== us.map(q => q[1].c.periodo).sort((a, b) => b[0] - a[0] || b[1] - a[1])[0].join());
  const alerta = us.filter(([, x]) => x.c.alertas.length).sort((a, b) => b[1].c.alertas.length - a[1].c.alertas.length || b[1].m.pessoal[0] - a[1].m.pessoal[0]);
  const real = p => txReal(reaisDe(c, p)), escolhe = k => { ufSel = k; desenhar(false); };
  return [tit, h("p", {}, contasResumo()),
    h("div", { class: "filtros" }, seletor("O que comparar", Object.entries(B.metricas).map(([k, x]) => [k, x.nome]), conMet, v => { conMet = v; desenhar(false); }), seletor("Estado", us.map(([k, x]) => [k, x.nome]).sort((a, b) => a[1].localeCompare(b[1])), ufSel, escolhe)),
    h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, `${m.explica} Toque em um estado para ver as contas dele.`), D.mapa ? mapaBrasil(conMet, ufSel, escolhe, B) : null),
    so(u, "Escolha um estado para ver os números dele.", () => [h("h2", {}, u.nome), h("p", { class: "fraco" }, c.alertas.length ? `Atenção: ${nomes(c.alertas)}. ` : "Dentro dos limites da lei para dívida e servidores. ", `Contas até ${fim}` + (c.divida ? `; dívida e servidores até ${MES[c.divida.periodo[1] - 1]}/${c.divida.periodo[0]}.` : ".")),
    h("div", { class: "grade kpi" }, Object.entries(B.metricas).map(([k, x]) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, x.nome), h("span", { class: "num" }, valor(u.m[k][0], x.unidade, x.casas)), mudou(k, u))),
      h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, "Receita em 12 meses"), h("span", { class: "num" }, us$(c.rcl[0])), h("span", { class: "sinal neutro" }, `${real(c.rcl)} sem a inflação`)),
      h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, "Pagou de dívida no ano"), h("span", { class: "num" }, us$(c.servico_divida[0])), h("span", { class: "sinal neutro" }, `${real(c.servico_divida)} sem a inflação`)))]),
    h("div", { class: u ? "grade dois" : "", style: "margin-top:16px" }, u && h("section", { class: "cartao" }, h("h3", {}, `Para onde vai o dinheiro: ${u.nome}`), c.areas.length ? [h("p", { class: "fraco peq" }, `As 12 maiores áreas, jan–${MES[c.periodo[1] - 1]} ${c.periodo[0]}. Total de ${us$(c.gasto[0])}.`), barras({ titulo: "Gasto por área", fmt: us$, corResto: "var(--s1)", itens: c.areas.slice(0, 12).map(([n, v, b]) => ({ nome: n.replace("estados e municípios", "municípios"), valor: v, extra: `${nf(v / c.gasto[0] * 100, 1)}% do total; ${real([v, b])} em um ano, sem a inflação` })) })] : h("p", { class: "fraco" }, "O relatório de gasto por área deste estado veio incompleto.")),
      h("section", { class: "cartao" }, h("h3", {}, "Todos em ordem: " + m.nome.replace(/^[A-Z](?=[a-z])/, x => x.toLowerCase())), h("div", { style: "margin-top:12px" }, barras({ titulo: m.nome, linha: 24, corResto: semDestaque(ufSel), fmt: v => valor(v, m.unidade, m.casas), itens: com.map(([k, x]) => ({ nome: x.nome, valor: x.m[conMet][0], destaque: k === ufSel })) })))),
    h("h2", {}, "Estados em alerta"), alerta.length ? h("section", { class: "cartao" }, h("ul", { class: "lista" }, alerta.map(([, x]) => h("li", {}, h("span", {}, x.nome, h("br"), h("span", { class: "fraco peq" }, nomes(x.c.alertas).replace(/^./, q => q.toUpperCase()))), h("span", {}, `Servidores ${valor(x.m.pessoal[0], "%", 1)}`, h("br"), h("span", { class: "fraco peq" }, `Dívida ${valor(x.m.divida[0], "%", 0)}`)))))) : h("p", {}, "Nenhum estado perto dos limites da lei."),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, "Folha: alerta a partir de 90% do limite, prudencial a partir de 95%. Acima do prudencial, a lei proíbe dar aumento e criar cargos."),
    h("h2", {}, "Todos os estados, lado a lado"), tabela(["Estado", ...Object.values(B.metricas).map(x => x.nome), "Receita em 12 meses"], [...us].sort((a, b) => a[1].nome.localeCompare(b[1].nome)).map(([, x]) => [x.nome, ...Object.entries(B.metricas).map(([k, q]) => valor(x.m[k][0], q.unidade, q.casas)), us$(x.c.rcl[0])])),
    atras.length ? h("p", { class: "fraco peq", style: "margin-top:10px" }, `Com relatório mais antigo que os demais: ${nomes(atras.map(([, x]) => `${x.nome} (${MES[x.c.periodo[1] - 1]}/${x.c.periodo[0]})`))}.`) : null,
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "Os números são declarados pelos próprios estados ao Tesouro Nacional: contas a cada dois meses, dívida e folha a cada quatro. Um estado pode pagar pouca dívida porque negociou uma pausa com a União, e não porque deve pouco. Fonte: ", h("a", { href: "https://siconfi.tesouro.gov.br", target: "_blank", rel: "noopener" }, "Siconfi, relatórios RREO e RGF"), ".")];
}

/* ---------- Bolsa e risco do país ---------- */
let bolsaPer = "ano";
const AGENCIAS = ["Moody's", "Standard & Poor's", "Fitch"];
const diaBr = d => d.split("-").reverse().join("/");
const selo = g => g == null ? "" : g <= 0 ? "tem o selo de bom pagador" : g === 1 ? "falta 1 degrau para o selo de bom pagador" : `faltam ${g} degraus para o selo de bom pagador`;
function contaBolsa() {
  const B = D.mercado?.bolsa; if (!B) return null;
  const dias = Object.keys(B.diario).sort(), u = dias.at(-1), v = B.diario[u], var_ = a => a ? (v / a - 1) * 100 : null;
  const ha12 = dias.filter(d => d <= `${u.slice(0, 4) - 1}${u.slice(4)}`).at(-1), topo = dias.reduce((a, d) => B.diario[d] > B.diario[a] ? d : a, dias[0]);
  const saltos = dias.slice(1).map((d, k) => [d, (B.diario[d] / B.diario[dias[k]] - 1) * 100]).sort((p, q) => p[1] - q[1]);
  return { u, v, dias, topo, tombo: saltos[0], pulo: saltos.at(-1), noDia: var_(B.diario[dias.at(-2)]), noAno: var_(B.mensal[`${u.slice(0, 4) - 1}-12`]), em12: var_(B.diario[ha12]), doTopo: var_(B.diario[topo]) };
}
function mercadoResumo() {
  const b = contaBolsa(), J = D.mercado?.juros?.prefixado, N = D.mercado?.notas; if (!b || !J || !N) return null;
  const f = AGENCIAS.map(a => N.find(n => n.agencia === a)?.degraus), sem = f.every(g => g > 0);
  return `A Bolsa fechou em ${nf(b.v, 0)} pontos em ${diaBr(b.u)}, ${b.noAno < 0 ? "queda" : "alta"} de ${nf(Math.abs(b.noAno), 1)}% no ano. Para pegar dinheiro emprestado por cerca de 10 anos, o governo paga ${nf(J.taxa, 1)}% ao ano, ${Math.abs(J.taxa - J.taxa_antes) < .1 ? "praticamente o mesmo que" : J.taxa > J.taxa_antes ? "mais que os " + nf(J.taxa_antes, 1) + "% de" : "menos que os " + nf(J.taxa_antes, 1) + "% de"} um ano antes. ${sem ? "Nenhuma das três grandes agências dá ao Brasil o selo de bom pagador." : "Pelo menos uma das três grandes agências dá ao Brasil o selo de bom pagador."}`;
}
function mercado() {
  const X = D.mercado, tit = h("h1", {}, "Bolsa e risco-país"), b = contaBolsa();
  if (!X || !b || !X.juros || !X.notas) return [tit, vazio()];
  const P = X.juros.prefixado, I = X.juros.ipca, B = X.bolsa, um = v => `${v > 0 ? "+" : ""}${nf(v, 1)}%`;
  const cart = (t, n, s, c) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, t), h("span", { class: "num" }, n), h("span", { class: c ? "sinal " + c : "fraco peq" }, s));
  const cor = v => Math.abs(v) < .05 ? "estavel" : v > 0 ? "melhor" : "pior", seta = v => v > 0 ? "▲ " : "▼ ";
  const jur = J => { const d = J.taxa - J.taxa_antes; return [`${nf(J.taxa, 2)}%`, `${Math.abs(d) < .1 ? "●" : d > 0 ? "▲" : "▼"} era ${nf(J.taxa_antes, 2)}% um ano antes`, Math.abs(d) < .1 ? "estavel" : d > 0 ? "pior" : "melhor"]; };
  const curto = bolsaPer === "ano", rot = curto ? b.dias : Object.keys(B.mensal).sort(), val = curto ? B.diario : B.mensal, mm = m => perIbge(m.replace("-", ""), "M");
  const pri = new Set(rot.filter((d, k) => k && (curto ? d.slice(5, 7) !== rot[k - 1].slice(5, 7) && d.slice(5, 7) % 3 === 1 : d.endsWith("-01") && d.slice(0, 4) % 4 === 2)));
  const anual = m => m.endsWith("-01") && m.slice(0, 4) % 4 === 2 ? m.slice(0, 4) : "", mj = Object.keys(P.mensal).sort(), E = X.embi || {}, me = Object.keys(E).sort();
  const ult = [...new Set(X.notas.map(n => n.agencia))].map(a => X.notas.find(n => n.agencia === a));
  const grandes = AGENCIAS.map(a => ult.find(n => n.agencia === a)).filter(Boolean), outras = ult.filter(n => !AGENCIAS.includes(n.agencia));
  const mudancas = X.notas.filter(n => AGENCIAS.includes(n.agencia) && /eleva|rebaix/i.test(n.acao));
  const porAno = [...new Set(Object.keys(B.mensal).map(m => m.slice(0, 4)))].sort().filter(a => B.mensal[`${a - 1}-12`]).slice(-10).map(a => { const f = B.mensal[`${a}-12`] ?? Object.entries(B.mensal).filter(([m]) => m.startsWith(a)).sort().at(-1)[1]; return { nome: a === b.u.slice(0, 4) ? `${a}, até agora` : a, valor: (f / B.mensal[`${a - 1}-12`] - 1) * 100 }; }).reverse();
  return [tit, h("p", {}, mercadoResumo()),
    h("h2", {}, "Bolsa de valores"), h("p", { class: "fraco" }, "O Ibovespa mede o preço das ações mais negociadas do país. Sobe quando os investidores apostam em lucros maiores ou juros menores."),
    h("div", { class: "grade kpi" }, cart(`Ibovespa em ${diaBr(b.u)}`, nf(b.v, 0), `${seta(b.noDia)}${um(b.noDia)} no dia`, cor(b.noDia)), cart("No ano", um(b.noAno), "desde o fim do ano passado"), cart("Em 12 meses", um(b.em12), "sem descontar a inflação"), cart("Maior nível em um ano", nf(B.diario[b.topo], 0), `em ${diaBr(b.topo)}; hoje está ${nf(Math.abs(b.doTopo), 1)}% abaixo`)),
    h("p", { class: "fraco peq", style: "margin-top:10px" }, `Dias mais fortes do último ano: maior queda em ${diaBr(b.tombo[0])} (${um(b.tombo[1])}) e maior alta em ${diaBr(b.pulo[0])} (${um(b.pulo[1])}).`),
    h("div", { class: "filtros" }, seletor("Período", [["ano", "Último ano, dia a dia"], ["longo", `Desde ${rot[0] && Object.keys(B.mensal).sort()[0].slice(0, 4)}, mês a mês`]], bolsaPer, v => { bolsaPer = v; desenhar(false); })),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, "Ibovespa, em pontos"), h("p", { class: "fraco peq" }, curto ? "Fechamento de cada dia." : "Fechamento de cada mês."), linhas({ titulo: "Ibovespa", rotulos: rot, rotuloLongo: d => curto ? diaBr(d) : mm(d), tickX: d => pri.has(d) ? curto ? mm(d.slice(0, 7)) : d.slice(0, 4) : "", altura: 300, fmt: v => nf(v, 0), series: [{ nome: "Ibovespa", cor: "var(--s1)", valores: rot.map(d => val[d]) }] })),
      h("section", { class: "cartao" }, h("h3", {}, "Quanto a Bolsa rendeu em cada ano"), h("p", { class: "fraco peq" }, "Variação do Ibovespa, sem descontar a inflação."), barras({ titulo: "Bolsa por ano", corResto: "var(--s1)", fmt: um, itens: porAno }))),
    h("h2", {}, "A nota de crédito do Brasil"), h("p", { class: "fraco" }, "Agências dão notas à capacidade do governo de pagar o que deve. Acima de um certo degrau, o país ganha o selo de bom pagador (grau de investimento), que atrai fundos estrangeiros e barateia o crédito."),
    h("div", { class: "grade kpi" }, grandes.map(n => cart(n.agencia, n.nota, `${selo(n.degraus)}. Avaliação de ${diaBr(n.data)}`, n.degraus > 0 ? "" : "melhor"))),
    outras.length > 0 && h("p", { class: "fraco peq", style: "margin-top:10px" }, "Outras agências: " + outras.map(n => `${n.agencia} ${n.nota} (${selo(n.degraus)})`).join("; ") + "."),
    h("h3", { style: "margin-top:18px" }, `Quando as três grandes mudaram a nota, desde ${X.notas.at(-1).data.slice(0, 4)}`),
    tabela(["Agência", "Data", "Nova nota", "Mudança"], mudancas.map(n => [n.agencia, diaBr(n.data), n.nota, /eleva/i.test(n.acao) ? "subiu" : "caiu"])),
    h("h2", {}, "Quanto o governo paga para pegar emprestado"), h("p", { class: "fraco" }, "É o termômetro do risco que muda todo dia. Quando quem empresta desconfia das contas públicas ou espera mais inflação, cobra mais juros."),
    h("div", { class: "grade kpi" }, cart(`Juro fixo, título de ${P.vence}`, ...jur(P)), cart(`Juro acima da inflação, título de ${I.vence}`, ...jur(I))),
    h("section", { class: "cartao", style: "margin-top:14px" }, h("h3", {}, "Juros dos títulos de cerca de 10 anos"), h("p", { class: "fraco peq" }, `Por cento ao ano, último dia de cada mês, até ${diaBr(P.data)}. Usa sempre o título que vence mais perto de 10 anos.`), linhas({ titulo: "Juros de 10 anos", rotulos: mj, rotuloLongo: mm, tickX: anual, zero: true, altura: 300, fmt: v => valor(v, "%", 2), fmtEixo: v => valor(v, "%", 0), series: [{ nome: "Juro fixo", cor: "var(--s1)", valores: mj.map(m => P.mensal[m] ?? null) }, { nome: "Juro acima da inflação", cor: "var(--s2)", valores: mj.map(m => I.mensal[m] ?? null) }] })),
    me.length > 0 && h("h2", {}, "O antigo índice de risco-país"), me.length > 0 && h("p", { class: "fraco" }, `O EMBI+, que os jornais chamavam de risco-Brasil, deixou de ser publicado em julho de 2024. O último valor foi ${nf(E[me.at(-1)], 0)} pontos: o Brasil pagava ${nf(E[me.at(-1)] / 100, 1)} pontos percentuais a mais de juros que os Estados Unidos. Fica aqui como história, não como dado de hoje.`),
    me.length > 0 && h("section", { class: "cartao" }, h("h3", {}, "Risco-Brasil (EMBI+), série encerrada"), h("p", { class: "fraco peq" }, "Em pontos, fim de cada mês, de 2000 a julho de 2024. Quanto maior, mais arriscado o país parecia."), linhas({ titulo: "EMBI+", rotulos: me, rotuloLongo: mm, tickX: anual, zero: true, altura: 260, fmt: v => nf(v, 0), series: [{ nome: "Risco-Brasil", cor: "var(--s1)", valores: me.map(m => E[m]) }] })),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "Isto é informação, não recomendação de investimento. Fontes: ", [["B3", "https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/indice-ibovespa-ibovespa-estatisticas-historicas.htm"], ["notas de crédito, Tesouro Nacional", "https://www.tesourotransparente.gov.br/consultas/historico-da-classificacao-de-risco-da-divida"], ["taxas do Tesouro Direto", "https://www.tesourotransparente.gov.br/ckan/dataset/taxas-dos-titulos-ofertados-pelo-tesouro-direto"], ["Ipeadata", "http://www.ipeadata.gov.br/"]].flatMap(([n, u], k) => [k ? ", " : "", h("a", { href: u, target: "_blank", rel: "noopener" }, n)]), ".")];
}

/* ---------- Pobreza e fome ---------- */
let pobMet = "pobreza", pobSel = "";
const POBREZA = {
  pobreza: ["Pessoas na pobreza", "%", 1, 1, "Parte da população que vive com menos de US$ 8,30 por dia, ajustados pelo custo de vida"],
  extrema: ["Pessoas na extrema pobreza", "%", 1, .5, "Parte da população que vive com menos de US$ 3 por dia, ajustados pelo custo de vida"],
  fome: ["Pessoas que passam fome", "%", 1, .5, "Pessoas em casas onde faltou comida até para as crianças ou alguém ficou o dia todo sem comer. O IBGE chama de insegurança alimentar grave"],
  inseguranca: ["Pessoas com dificuldade para comer bem", "%", 1, 1, "Qualquer grau de insegurança alimentar, da preocupação de faltar comida até a fome"],
  gini: ["Desigualdade de renda (Gini)", "", 3, .005, "Vai de 0, todos com a mesma renda, a 1, tudo com uma pessoa só"] };
/* linhas em reais por pessoa por mês, divulgadas pelo IBGE para 2025 */
const LINHA_2025 = { pobreza: 773, extrema: 279 };
const doisUltimos = s => { const a = Object.keys(s).sort(); return [s[a.at(-1)], s[a.at(-2)] ?? null]; }, anoFim = s => Object.keys(s).sort().at(-1);
function pobrezaResumo() {
  const X = D.pobreza; if (!X) return null;
  const B = X.brasil, [a, b] = doisUltimos(B.pobreza), [f, g] = doisUltimos(B.fome), l = Object.entries(X.estados).map(([k, x]) => [D.estados?.ufs[k]?.nome || k, x.pobreza[anoFim(B.pobreza)]]).sort((p, q) => q[1] - p[1]);
  const pct = v => valor(v, "%", 1), rumo = (n, o) => Math.abs(n - o) < .1 ? "o mesmo que" : n < o ? "menos que os" : "mais que os";
  return `Em ${anoFim(B.pobreza)}, ${pct(a)} dos brasileiros viviam na pobreza, ${rumo(a, b)} ${pct(b)} do ano anterior. Maior taxa: ${l[0][0]} (${pct(l[0][1])}). Menor: ${l.at(-1)[0]} (${pct(l.at(-1)[1])}). A fome atingia ${pct(f)} da população em ${anoFim(B.fome)}, ${rumo(f, g)} ${pct(g)} de um ano antes.`;
}
function pobreza() {
  const X = D.pobreza, tit = h("h1", {}, "Pobreza e fome");
  if (!X || !D.estados) return [tit, vazio()];
  const B = X.brasil, BB = { metricas: {}, ufs: {} };
  for (const [k, [nome, unidade, casas, , explica]] of Object.entries(POBREZA)) BB.metricas[k] = { nome, unidade, casas, explica, tipo: "taxa", bom: -1 };
  for (const [k, u] of Object.entries(D.estados.ufs)) { const x = X.estados[k]; BB.ufs[k] = { nome: u.nome, x, m: x ? Object.fromEntries(Object.keys(POBREZA).map(q => [q, doisUltimos(x[q])])) : {} }; }
  const m = BB.metricas[pobMet], us = Object.entries(BB.ufs).filter(([, u]) => u.x), u = BB.ufs[pobSel], fmt = (k, v) => valor(v, POBREZA[k][1], POBREZA[k][2]), escolhe = k => { pobSel = k; desenhar(false); };
  const mudou = (k, [a, b]) => { if (a == null || b == null) return null; const d = a - b, c = Math.abs(d) < POBREZA[k][3] ? "estavel" : d < 0 ? "melhor" : "pior"; return h("span", { class: "sinal " + c }, `${c === "estavel" ? "●" : d > 0 ? "▲" : "▼"} era ${fmt(k, b)}`); };
  const kpi = (k, p, ano) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, `${POBREZA[k][0]}, ${ano}`), h("span", { class: "num" }, fmt(k, p[0])), mudou(k, p));
  const populacao = D.contas ? us.reduce((t, [k]) => t + (D.contas.estados[k]?.populacao || 0), 0) : 0, gente = v => populacao > 2e8 ? `mais de ${nf(Math.floor(v / 100 * populacao / 1e6), 0)} milhões de pessoas` : "";
  const aP = anoFim(B.pobreza), aF = anoFim(B.fome), anos = Object.keys(B.pobreza).sort(), linha = aP === "2025" ? ` Em 2025, isso era R$ ${LINHA_2025.pobreza} por pessoa por mês; na extrema pobreza, R$ ${LINHA_2025.extrema}.` : "";
  const [bfA, bfB] = doisUltimos(X.bolsa_familia), F = X.fome_brasil, desig = Object.entries(X.idade), nE = us.filter(([, q]) => q.m.pobreza[0] - q.m.pobreza[1] <= -.95).length, pE = us.filter(([, q]) => q.m.pobreza[0] - q.m.pobreza[1] >= .95).length;
  return [tit, h("p", {}, pobrezaResumo()),
    h("p", { class: "fraco peq" }, `Pobreza: menos de US$ 8,30 por dia, a linha usada pelo Banco Mundial e pelo IBGE.${linha}`),
    h("div", { class: "grade kpi" }, kpi("pobreza", doisUltimos(B.pobreza), aP), kpi("extrema", doisUltimos(B.extrema), anoFim(B.extrema)), kpi("fome", doisUltimos(B.fome), aF),
      h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, `Casas com Bolsa Família, ${anoFim(X.bolsa_familia)}`), h("span", { class: "num" }, nf(bfA / 1000, 1) + " mi"), h("span", { class: "fraco peq" }, `era ${nf(bfB / 1000, 1)} mi`))),
    populacao > 2e8 && h("p", { class: "fraco peq", style: "margin-top:10px" }, `Na pobreza estão ${gente(B.pobreza[aP])}. A fome atinge ${gente(B.fome[aF])}.`),
    h("div", { class: "filtros" }, seletor("O que comparar", Object.entries(BB.metricas).map(([k, q]) => [k, q.nome]), pobMet, v => { pobMet = v; desenhar(false); }), seletor("Estado", us.map(([k, q]) => [k, q.nome]).sort((a, b) => a[1].localeCompare(b[1])), pobSel, escolhe)),
    h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, `${m.explica}. Dados de ${anoFim(B[pobMet])}. Média do país: ${fmt(pobMet, doisUltimos(B[pobMet])[0])}. Toque em um estado para ver o detalhe.`), D.mapa ? mapaBrasil(pobMet, pobSel, escolhe, BB) : null),
    so(u, "Escolha um estado para ver os números dele.", () => [h("h2", {}, u.nome), h("div", { class: "grade kpi" }, Object.keys(POBREZA).map(k => kpi(k, u.m[k], anoFim(u.x[k]))))]),
    h("div", { class: u ? "grade dois" : "", style: "margin-top:16px" }, u && h("section", { class: "cartao" }, h("h3", {}, `Pobreza em ${u.nome} e no país`), h("p", { class: "fraco peq" }, "Parte da população abaixo da linha de pobreza."), linhas({ titulo: "Pobreza", rotulos: anos, rotuloLongo: a => a, tickX: a => (a - anos[0]) % 3 === 0 ? a : "", zero: true, altura: 300, fmt: v => valor(v, "%", 1), series: [{ nome: u.nome, cor: "var(--s2)", valores: anos.map(a => u.x.pobreza[a] ?? null) }, { nome: "Brasil", cor: "var(--s1)", valores: anos.map(a => B.pobreza[a] ?? null) }] })),
      h("section", { class: "cartao" }, h("h3", {}, "Todos em ordem: " + m.nome.toLowerCase().replace("gini", "Gini")), h("div", { style: "margin-top:12px" }, barras({ titulo: m.nome, linha: 24, corResto: semDestaque(pobSel), fmt: v => fmt(pobMet, v), itens: us.filter(([, q]) => q.m[pobMet][0] != null).sort((a, b) => b[1].m[pobMet][0] - a[1].m[pobMet][0]).map(([k, q]) => ({ nome: q.nome, valor: q.m[pobMet][0], destaque: k === pobSel })) })))),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, "Pobreza por idade"), h("p", { class: "fraco peq" }, `Brasil, ${aP}. Em verde, acima da média do país.`), barras({ titulo: "Pobreza por idade", fmt: v => valor(v, "%", 1), itens: desig.map(([n, v]) => ({ nome: n, valor: v, destaque: v > B.pobreza[aP] })) })),
      h("section", { class: "cartao" }, h("h3", {}, "A fome ao longo dos anos"), h("p", { class: "fraco peq" }, "Brasil, parte da população. O IBGE só mediu nestes anos."), barras({ titulo: "Fome", corResto: "var(--s1)", fmt: v => valor(v, "%", 1), itens: Object.keys(F.grave).sort().map(a => ({ nome: a, valor: F.grave[a], extra: `${valor(F.qualquer[a], "%", 1)} com alguma dificuldade` })) }))),
    h("h2", {}, "Todos os estados, lado a lado"), h("p", { class: "fraco" }, `Em um ano, a pobreza caiu pelo menos 1 ponto em ${nE} estados e ${pE ? `subiu pelo menos 1 ponto em ${pE}` : "não subiu tanto em nenhum"}.`),
    tabela(["Estado", "Pobreza", "Um ano antes", "Extrema pobreza", "Fome", "Dificuldade para comer bem", "Gini"], [...us].sort((a, b) => b[1].m.pobreza[0] - a[1].m.pobreza[0]).map(([, q]) => [q.nome, fmt("pobreza", q.m.pobreza[0]), fmt("pobreza", q.m.pobreza[1]), ...["extrema", "fome", "inseguranca", "gini"].map(k => fmt(k, q.m[k][0]))])),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "São pesquisas por amostra, feitas uma vez por ano. Em estados pequenos, uma mudança pequena pode ser só margem de erro. Fonte: IBGE, tabelas ", [5877, 5817, 9552, 6665, 6826, 7435, 7449].flatMap((t, k) => [k ? ", " : "", h("a", { href: `https://sidra.ibge.gov.br/tabela/${t}`, target: "_blank", rel: "noopener" }, String(t))]), ".")];
}

/* ---------- Comércio exterior ---------- */
let comFluxo = "import";
function comercio() {
  const C = D.comercio, tit = h("h1", {}, "Comércio exterior"), X = S().exportacoes, M = S().importacoes;
  if (!C) return [tit, vazio()];
  const [e, i] = ["export", "import"].map(f => C.fluxos[f].total), quando = `jan–${MES[C.mes - 1]} ${C.ano}`, us = v => valor(v, "US$ mi", 0);
  const dif = p => (p[0] - p[1]) / Math.abs(p[1]) * 100, pct = p => p[1] ? (dif(p) > 0 ? "+" : "−") + nf(Math.abs(dif(p)), 1) + "%" : "novo", sal = [e[0] - i[0], e[1] - i[1]];
  const kpi = (n, p, d) => h("div", { class: "cartao" }, h("span", { class: "fraco peq" }, n), h("span", { class: "num" }, us(p[0])), h("span", { class: "fraco peq" }, quando), h("span", { class: "sinal neutro" }, `${pct(p)} em um ano`), h("span", { class: "fraco peq" }, d));
  const mesCheio = new Date(2020, C.mes - 1, 1).toLocaleDateString("pt-BR", { month: "long" });
  const F = C.fluxos[comFluxo], nome = comFluxo === "import" ? "importações" : "exportações", total = F.total[0];
  const lista = (o, n) => Object.entries(o).sort((a, b) => b[1][0] - a[1][0]).slice(0, n).map(([k, p]) => ({ nome: k, valor: p[0], extra: `${nf(p[0] / total * 100, 1)}% das ${nome}, ${pct(p)} em um ano` }));
  const soma12 = x => x.pontos.map((p, k) => k < 11 ? null : [p[0], x.pontos.slice(k - 11, k + 1).reduce((q, w) => q + w[1], 0)]).filter(Boolean).slice(-72);
  const sx = X && soma12(X), sm = M && soma12(M), cor = comFluxo === "import" ? "var(--s2)" : "var(--s1)";
  const uf = Object.entries(C.fluxos.export.estados).filter(([k]) => Object.values(D.estados?.ufs || {}).some(u => u.nome === k)).map(([k, p]) => [k, p, C.fluxos.import.estados[k] || [0, 0]]).sort((a, b) => b[2][0] - a[2][0]);
  const maior = Object.entries(C.fluxos.import.paises).sort((a, b) => b[1][0] - a[1][0])[0];
  return [tit, h("p", {}, `${C.mes > 1 ? "De janeiro a " + mesCheio : "Em janeiro"} de ${C.ano}, o Brasil importou ${us(i[0])} e exportou ${us(e[0])}: ${sal[0] >= 0 ? "sobraram" : "faltaram"} ${us(Math.abs(sal[0]))}. A maior origem das importações é ${maior[0]}, com ${nf(maior[1][0] / i[0] * 100, 0)}% do total.`),
    h("div", { class: "grade kpi tres" }, kpi("Importações", i, "O que o Brasil compra de fora"), kpi("Exportações", e, "O que o Brasil vende para fora"), kpi("Saldo comercial", sal, "Exportações menos importações")),
    sx && sm ? h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Importações e exportações em 12 meses"), h("p", { class: "fraco peq" }, "Soma dos últimos 12 meses, pelo Banco Central, que ajusta os dados da alfândega e por isso difere um pouco dos outros números desta página."),
      linhas({ titulo: "Importações e exportações em 12 meses", rotulos: sx.map(p => p[0]), rotuloLongo: d => "12 meses até " + per(d, "M"), tickX: d => d.slice(5, 7) === "01" ? d.slice(0, 4) : "", fmt: us, series: [{ nome: "Exportações", cor: "var(--s1)", valores: sx.map(p => p[1]) }, { nome: "Importações", cor: "var(--s2)", valores: sx.map(p => sm.find(q => q[0] === p[0])?.[1] ?? null) }] })) : null,
    h("h2", {}, "De onde, para onde e o quê"), h("div", { class: "filtros" }, seletor("Ver", [["import", "Importações"], ["export", "Exportações"]], comFluxo, v => { comFluxo = v; desenhar(false); })),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, comFluxo === "import" ? "De quem o Brasil compra" : "Para quem o Brasil vende"), h("p", { class: "fraco peq" }, quando), barras({ titulo: "Países", fmt: us, corResto: cor, itens: lista(F.paises, 12) })),
      h("section", { class: "cartao" }, h("h3", {}, comFluxo === "import" ? "O que o Brasil compra" : "O que o Brasil vende"), h("p", { class: "fraco peq" }, quando), barras({ titulo: "Produtos", fmt: us, corResto: cor, itens: lista(F.produtos, 12) }))),
    h("h2", {}, "Importação e exportação por estado"), h("p", { class: "fraco" }, `${quando}, da maior para a menor importação. A importação conta no estado da empresa que compra, não onde o produto é usado.`),
    tabela(["Estado", "Importou", "Em um ano", "Exportou", "Em um ano", "Saldo"], uf.map(([k, x, m]) => [k, us(m[0]), pct(m), us(x[0]), pct(x), us(x[0] - m[0])])),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, h("a", { href: "https://comexstat.mdic.gov.br", target: "_blank", rel: "noopener" }, "MDIC, Comex Stat"))];
}

/* ---------- Mundo ---------- */
let munMet = "pib";
const grupo = () => D.mundo.g20;
/* último ano comum: para projeções do FMI, o ano de referência; para dados observados, o mais recente de cada país */
const doAno = (m, p) => { const x = m.paises[p]; if (!x) return null; const r = D.mundo.ano_ref; if (m.fonte.startsWith("FMI")) return x[r] != null ? [r, x[r]] : null; const a = Object.keys(x).sort().at(-1); return a ? [a, x[a]] : null; };
function rankPib(a) { const p = D.mundo.metricas.pib.paises; return Object.keys(p).filter(k => k !== "EU" && p[k][a] != null).sort((x, y) => p[y][a] - p[x][a]).indexOf("BRA") + 1; }
function mundoResumo() {
  const M = D.mundo, c = M?.metricas.crescimento; if (!M || !c) return null;
  const b = doAno(c, "BRA"), o = grupo().filter(p => p !== "BRA").map(p => doAno(c, p)?.[1]).filter(x => x != null);
  if (!b || !o.length) return null;
  const med = o.reduce((q, w) => q + w) / o.length, ant = String(+M.ano_ref - 5), r0 = rankPib(ant), ganha = o.filter(x => b[1] > x).length;
  return `O Brasil é a ${M.posicao_brasil}ª maior economia do mundo em ${M.ano_ref}` + (r0 ? (r0 > M.posicao_brasil ? `, subindo da ${r0}ª posição em ${ant}` : r0 < M.posicao_brasil ? `, caindo da ${r0}ª posição em ${ant}` : `, a mesma posição de ${ant}`) : "") +
    `. O PIB cresce ${valor(b[1], "%", 1)}, contra ${valor(med, "%", 1)} na média dos outros países do G20, e mais que ${ganha} dos ${o.length}.`;
}
function mundo() {
  const M = D.mundo, tit = h("h1", {}, "O Brasil no G20");
  if (!M) return [tit, vazio()];
  if (!M.metricas[munMet]) munMet = "pib";
  const m = M.metricas[munMet], g = grupo(), fmt = v => valor(v, m.unidade, m.casas);
  const it = [...g, "EU"].map(p => [p, doAno(m, p)]).filter(x => x[1]).sort((a, b) => b[1][1] - a[1][1]);
  const y = new Date().getFullYear(), as = [...new Set(g.flatMap(p => Object.keys(m.paises[p] || {})))].filter(a => +a >= y - 10 && +a <= y + (m.fonte.startsWith("FMI") ? 4 : 0)).sort();
  const viz = { BRA: "var(--s1)" }, comp = munCmp in M.nomes && munCmp !== "BRA" && [...g, "EU"].includes(munCmp) ? munCmp : "";
  const cresc = M.metricas.crescimento?.paises, acum = p => { let f = 1; for (let a = +M.ano_ref - 4; a <= +M.ano_ref; a++) { const v = cresc?.[p]?.[a]; if (v == null) return null; f *= 1 + v / 100; } return (f - 1) * 100; };
  const ac = g.map(p => ({ nome: M.nomes[p], valor: acum(p), destaque: p === "BRA" })).filter(x => x.valor !== null).sort((a, b) => b.valor - a.valor);
  return [tit, h("p", {}, mundoResumo() || ""), h("p", { class: "fraco peq" }, "O G20 tem 19 países, a União Europeia e a União Africana. As posições e médias usam os 19 países; a União Europeia aparece só como referência, para não contar duas vezes Alemanha, França e Itália. A União Africana não tem dados próprios no FMI."),
    h("div", { class: "filtros" }, seletor("Indicador", Object.entries(M.metricas).map(([k, x]) => [k, x.nome]), munMet, v => { munMet = v; desenhar(false); }),
      seletor("Comparar com", [...g, "EU"].filter(p => p !== "BRA").map(p => [p, M.nomes[p]]).sort((a, b) => a[1].localeCompare(b[1])), comp, v => { munCmp = v; desenhar(false); })),
    h("div", { class: "grade dois" }, h("section", { class: "cartao" }, h("h3", {}, m.nome), h("p", { class: "fraco peq" }, m.fonte.startsWith("FMI") ? `${m.fonte}, ${M.ano_ref}` : `${m.fonte}, último ano de cada país`),
      barras({ titulo: m.nome, fmt, itens: it.map(([p, v]) => ({ nome: M.nomes[p], valor: v[1], destaque: p === "BRA", extra: "ano " + v[0] })) })),
      h("section", { class: "cartao" }, h("h3", {}, comp ? `Brasil e ${M.nomes[comp]} ao longo do tempo` : "Brasil ao longo do tempo"), h("p", { class: "fraco peq" }, m.unidade + (m.fonte.startsWith("FMI") ? `. De ${y} em diante, projeção do FMI.` : "") + (comp ? "" : " Escolha um país acima para comparar.")),
        linhas({ titulo: m.nome, rotulos: as, fmt, altura: 260, zero: m.unidade.startsWith("%"), series: ["BRA", comp].filter(Boolean).map((p, i) => ({ nome: M.nomes[p], cor: i ? "var(--s2)" : viz.BRA, valores: as.map(a => m.paises[p]?.[a] ?? null) })) }))),
    ac.length ? h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Quem mais cresceu em 5 anos"), h("p", { class: "fraco peq" }, `Crescimento real acumulado do PIB, ${+M.ano_ref - 4} a ${M.ano_ref}.`), barras({ titulo: "Crescimento acumulado", fmt: v => valor(v, "%", 1), itens: ac })) : null,
    h("h2", {}, "Posição do Brasil em cada indicador"), h("p", { class: "fraco" }, `1º é o melhor entre os ${g.length} países do G20. No Gini, alguns países medem consumo e não renda, o que reduz o número.`),
    tabela(["Indicador", "Brasil", "Posição", "Melhor do grupo"], Object.values(M.metricas).map(q => {
      const o = g.map(p => [p, doAno(q, p)]).filter(x => x[1]).sort((a, b) => q.bom * (b[1][1] - a[1][1])), i = o.findIndex(x => x[0] === "BRA");
      return i < 0 ? null : [q.nome + (q.unidade.startsWith("% ") ? ` (${q.unidade})` : ""), valor(o[i][1][1], q.unidade, q.casas), `${i + 1}º de ${o.length}`, `${M.nomes[o[0][0]]}, ${valor(o[0][1][1], q.unidade, q.casas)}`];
    }).filter(Boolean))];
}
let munCmp = "";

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
  return h("article", { class: "ato" }, h("div", { class: "fraco peq" }, `${dt(a.data)} · ${a.origem === "Diário Oficial" ? a.origem + " · " : ""}${a.orgao}`),
    h("h3", {}, h("a", { href: a.url, target: "_blank", rel: "noopener" }, a.titulo + (a.apelido ? `: ${a.apelido}` : ""))), h("p", { class: "peq" }, a.resumo),
    (a.placar || a.situacao) && h("p", { class: "peq" }, a.placar && h("b", {}, `Placar: ${a.placar[0]} a favor, ${a.placar[1]} contra. `), a.situacao && h("b", {}, a.situacao + ".")),
    h("p", { class: "peq" }, h("span", { class: "etiqueta" }, a.tema), a.origem !== "Diário Oficial" && h("span", { class: "etiqueta" }, a.tipo), h("b", {}, "Pode afetar: "), a.afeta.join(", ") + ". ", h("span", { class: "fraco" }, a.pista || a.canal)));
}
/* ---------- Leis nos estados ---------- */
let asUf = "", asTema = "", asBusca = "", nAs = 30;
function assembleias() {
  const X = D.assembleias?.estados, tit = h("h1", {}, "Leis nos estados"); if (!X || !Object.keys(X).length) return [tit, vazio()];
  const nome = k => D.estados?.ufs[k]?.nome || k, ufs = Object.keys(X).sort((a, b) => nome(a).localeCompare(nome(b))), todos = Object.keys(D.estados?.ufs || {}), fora = todos.filter(k => !X[k]).map(nome).sort((a, b) => a.localeCompare(b));
  const P = ufs.flatMap(k => X[k].projetos.map(p => ({ ...p, uf: k }))).sort((a, b) => b.data.localeCompare(a.data)), limpo = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), alvo = h("section", { class: "cartao" });
  const lista = () => {
    const v = P.filter(p => (!asUf || p.uf === asUf) && (!asTema || p.tema === asTema) && (!asBusca || limpo(p.titulo + " " + p.resumo).includes(limpo(asBusca))));
    alvo.replaceChildren(h("p", { class: "fraco peq" }, `${v.length} ${v.length === 1 ? "projeto encontrado" : "projetos encontrados"}`), ...v.slice(0, nAs).map(p => h("article", { class: "ato" }, h("div", { class: "fraco peq" }, `${dt(p.data)} · ${nome(p.uf)}${p.autor ? " · " + p.autor : ""}`),
      h("h3", {}, h("a", { href: p.url, target: "_blank", rel: "noopener" }, p.titulo)), h("p", { class: "peq" }, p.resumo), h("p", { class: "peq" }, h("span", { class: "etiqueta" }, p.tema), p.situacao && h("span", { class: "etiqueta" }, p.situacao), h("b", {}, "Pode afetar: "), p.afeta.join(", ") + "."))),
      v.length > nAs ? h("p", {}, h("button", { onclick: () => { nAs += 30; lista(); } }, "Mostrar mais")) : "");
  };
  lista();
  const parados = ufs.filter(k => Date.now() - new Date(X[k].lido_em) > 4 * 864e5);
  const temas = [...new Set(P.map(p => p.tema))].sort((a, b) => a.localeCompare(b)).map(t => [t, t]);
  return [tit, h("p", {}, `Projetos apresentados nos últimos ${D.assembleias.dias} dias que mexem com a economia, em ${ufs.length} dos 27 estados: ${ufs.map(nome).join(", ").replace(/, ([^,]*)$/, " e $1")}.`),
    parados.length > 0 && h("p", {}, h("b", {}, "Atenção: "), `sem leitura nova há mais de 3 dias em ${parados.map(k => `${nome(k)} (última em ${dt(X[k].lido_em)})`).join(", ")}.`),
    ...ufs.filter(k => X[k].parcial).map(k => h("p", { class: "fraco" }, h("b", {}, `${nome(k)}: lista parcial. `), X[k].parcial)),
    h("p", { class: "fraco" }, "Só entram as assembleias que publicam os projetos em um formato que o painel consegue ler. O tema é apontado automaticamente por palavras-chave e pode errar."),
    h("div", { class: "filtros" }, seletor("Estado", [["", "Todos"], ...ufs.map(k => [k, nome(k)])], asUf, v => { asUf = v; lista(); }), seletor("Tema", [["", "Todos os temas"], ...temas], asTema, v => { asTema = v; lista(); }),
      h("label", {}, "Buscar", h("input", { type: "search", value: asBusca, placeholder: "ex.: ICMS", oninput: e => { asBusca = e.target.value; lista(); } }))), alvo,
    h("h2", {}, "O que foi lido em cada estado"), tabela(["Estado", "Projetos lidos", "Com tema econômico", "Última leitura"], ufs.map(k => [nome(k), nf(X[k].lidos, 0), nf(X[k].projetos.length, 0), dt(X[k].lido_em)])),
    fora.length > 0 && h("p", { class: "fraco peq", style: "margin-top:12px" }, `Ainda não estão aqui: ${fora.join(", ")}.`)];
}

/* medidas provisórias que valem agora e ainda dependem do Congresso */
function medidasProvisorias() {
  const M = (D.atos?.mps || []).filter(m => !m.prazo || m.prazo >= new Date().toISOString().slice(0, 10)); if (!M.length) return null;
  return h("details", { class: "cartao mps" }, h("summary", {}, h("b", {}, `${M.length} medidas provisórias em vigor esperam votação`), M[0].prazo ? `. A primeira vence em ${dt(M[0].prazo)}. Toque para ver.` : ""), h("p", { class: "fraco peq" }, "Já valem como lei, mas perdem a validade se a Câmara e o Senado não votarem até o prazo. As que vencem primeiro aparecem no alto. O prazo é o informado pelo Senado e já desconta o recesso."),
    h("div", {}, M.map(m => h("article", { class: "ato" }, h("div", { class: "fraco peq" }, m.prazo ? `Votar até ${dt(m.prazo)}${m.prorrogada ? ", último prazo" : ", pode ser prorrogado uma vez"}` : "Sem prazo informado"),
      h("h3", {}, h("a", { href: m.url, target: "_blank", rel: "noopener" }, m.titulo + (m.apelido ? `: ${m.apelido}` : ""))), h("p", { class: "peq" }, m.resumo), h("p", { class: "peq" }, m.tema && h("span", { class: "etiqueta" }, m.tema), h("span", { class: "fraco" }, m.situacao ? m.situacao + "." : ""))))));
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
  return [tit, h("p", { class: "fraco" }, "Diário Oficial da União, Câmara e Senado, filtrados por tema econômico. O tema e o efeito são apontados automaticamente por palavras-chave: servem para saber o que ler, não substituem a leitura do ato."), medidasProvisorias(),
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
    h("h2", {}, "Limites"), h("p", {}, "O painel se atualiza sozinho três vezes por dia, depois das 5h, das 12h e das 18h40 de Brasília (pode atrasar um pouco), mas cada indicador só muda quando o órgão divulga: o dólar é diário, a inflação é mensal, o PIB é trimestral e o PIB dos estados sai com cerca de dois anos de atraso."),
    h("h2", {}, "O que ainda não está aqui"), h("ul", {}, ["Projetos das assembleias de 13 estados"].map(t => h("li", {}, t))),
    h("h2", {}, "Situação da última coleta"), h("p", { class: "fraco" }, f.length ? `${f.length - ruins.length} de ${f.length} coletas funcionaram. Quando uma fonte falha, o painel mantém o último dado válido.` : "Nenhuma coleta registrada."),
    f.length ? tabela(["Fonte", "Situação", "Detalhe"], [...ruins, ...f.filter(x => x.ok)].map(x => [x.fonte, h("span", { class: "sinal " + (x.ok ? "melhor" : "pior") }, x.ok ? "✓ certa" : "✕ falhou"), x.detalhe.length > 70 ? x.detalhe.slice(0, 70) + "…" : x.detalhe])) : null];
}

const TELAS = { resumo, ano, futuro, estados, municipios, inflacao, emprego, setores, gastos, contas, pobreza, mercado, comercio, brics, mercosul, cesta, salario, moeda, turismo, mundo, indicadores, leis, assembleias, fontes, seguranca, social, commodities, relatorio, bancos, empresas, arrecadacao, reforma, aeroespacial, divida, estrutura, religiao };
function desenhar(topo = true) {
  const id = TELAS[location.hash.slice(1)] ? location.hash.slice(1) : "resumo", main = document.getElementById("conteudo"), y = scrollY;
  dica.some();
  const nav = document.getElementById("abas"), abre = v => { nav.classList.toggle("aberto", v); botao.setAttribute("aria-expanded", String(v)); };
  const botao = h("button", { class: "menu", "aria-expanded": "false", onclick: () => abre(!nav.classList.contains("aberto")) }, h("span", {}, h("span", { class: "fraco" }, "Você está em: "), h("b", {}, ABAS.find(a => a[0] === id)[1])), h("span", { class: "abrir" }, "☰ Menu"));
  nav.classList.remove("aberto");
  nav.replaceChildren(botao, h("div", { class: "itens" }, ABAS.flatMap(([k, t]) => [k === ABAS[2][0] ? h("span", { class: "rotulo" }, "Assuntos") : k === "assembleias" ? h("span", { class: "rotulo" }, "Leis e fontes") : null, h("a", { href: "#" + k, "aria-current": k === id ? "page" : null, onclick: () => { if (k === id) abre(false); } }, t)])));
  /* na barra lateral do computador, deixa a aba atual à vista */
  const aqui = nav.querySelector("[aria-current]"), yA = aqui.offsetTop; if (yA < nav.scrollTop || yA + aqui.offsetHeight > nav.scrollTop + nav.clientHeight) nav.scrollTop = yA - nav.clientHeight / 2;
  if (!topo) main.style.minHeight = main.offsetHeight + "px";
  main.replaceChildren(...TELAS[id]().flat(3).filter(Boolean));
  if (topo) { main.style.minHeight = ""; scrollTo(0, 0); } else scrollTo(0, y);
}
addEventListener("hashchange", () => desenhar());
(async () => {
  await Promise.all(["indicadores", "estados", "mundo", "focus", "focus_base", "atos", "historico", "status", "comercio", "inflacao", "caged", "setores", "gastos", "contas", "pobreza", "mercado", "assembleias", "brics", "mercosul", "dieta", "minimos", "divida", "estrutura", "religiao", "moeda", "turismo", "ramos", "seguranca", "prefeituras", "social", "bancos", "empresas", "genero", "arrecadacao", "orcamento", "poderes", "ciencia", "vida", "idh", "noticias", "projecoes", "programas", "commodities", "mapa", "atividades68"].map(async n => {
    try { const r = await fetch(`${["mapa", "atividades68"].includes(n) ? "assets" : "data"}/${n}.json`, { cache: "no-cache" }); if (r.ok) D[n] = await r.json(); } catch { /* a tela avisa que falta o dado */ }
  }));
  for (const k in D.programas) if (!Object.keys(D.programas[k]).length) delete D.programas[k]; /* base vazia vale como ausente */
  const g = D.status?.gerado_em;
  document.getElementById("atualizado").textContent = g ? `Atualizado em ${dt(g.slice(0, 10))} às ${g.slice(11, 16)}` : "";
  desenhar();
  /* página que ficou aberta: ao voltar para ela, recarrega se já saiu atualização nova */
  let visto = Date.now();
  const confere = async () => {
    if (document.hidden || Date.now() - visto < 10 * 6e4) return;
    visto = Date.now();
    try { const r = await fetch("data/status.json", { cache: "no-cache" }), n = r.ok && (await r.json()).gerado_em; if (n && n !== g) location.reload(); } catch { /* sem internet: fica como está */ }
  };
  document.addEventListener("visibilitychange", confere); addEventListener("pageshow", confere);
})();
