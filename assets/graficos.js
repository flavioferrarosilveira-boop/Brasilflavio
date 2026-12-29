"use strict";
/* Gráficos em SVG, sem dependências. Todo texto entra por textContent. */
const NS = "http://www.w3.org/2000/svg";
function h(tag, attrs, ...filhos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
  }
  const bons = filhos.flat().filter(f => f !== null && f !== undefined && f !== false);
  if (tag === "h2" || tag === "h3") e.append(...bandeirasDoTitulo(bons[0]));
  else if (tag === "span") e.append(...[bandeira(bons[0])].filter(Boolean));
  e.append(...bons);
  return e;
}
function s(tag, attrs, texto) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
  if (texto !== undefined) e.textContent = texto;
  return e;
}
const dica = {
  el: () => document.getElementById("dica"),
  mostra(x, y, titulo, linhas) {
    const d = this.el();
    d.replaceChildren(h("div", { class: "fraco" }, bandeira(titulo), titulo), ...linhas.map(l =>
      h("div", {}, l.cor && h("i", { style: `background:${l.cor}` }), h("b", {}, l.valor), l.nome ? " " + l.nome : "")));
    d.hidden = false;
    const r = d.getBoundingClientRect();
    d.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x + 14)) + "px";
    d.style.top = (y - r.height - 12 < 8 ? y + 18 : y - r.height - 12) + "px";
  },
  some() { this.el().hidden = true; }
};
addEventListener("scroll", () => dica.some(), { passive: true });

function escala(min, max, n = 4) {
  if (min === max) { min -= 1; max += 1; }
  const bruto = (max - min) / n, p = 10 ** Math.floor(Math.log10(bruto));
  const passo = [1, 2, 2.5, 5, 10].map(m => m * p).find(m => m >= bruto - 1e-12);
  const a = Math.floor(min / passo) * passo, t = [];
  for (let v = a; v < max + passo * 0.999; v += passo) t.push(+v.toFixed(10));
  return t;
}
function tabela(cab, linhas, classe) {
  return h("div", { class: "rolar" }, h("table", { class: classe }, h("thead", {}, h("tr", {}, cab.map(c => h("th", { scope: "col" }, bandeira(c), c)))),
    h("tbody", {}, linhas.map(l => h("tr", {}, l.map(c => h("td", {}, typeof c === "string" ? bandeira(c.split(", ")[0]) : null, c)))))));
}
function legenda(series) {
  return h("div", { class: "legenda" }, series.map(x => h("span", {}, h("i", { style: `background:${x.cor}` }), bandeira(x.nome), x.nome)));
}

/* series: [{nome, cor, valores:[n|null], tracejada?, muda?}] sobre os mesmos rótulos */
function linhas(o) {
  const { rotulos, series, fmt, fmtEixo = fmt, zero, faixa, altura = 220, tickX } = o;
  const caixa = h("div", { class: "grafico" });
  const todos = series.flatMap(x => x.valores).filter(v => v !== null && v !== undefined);
  if (!todos.length) return h("p", { class: "fraco" }, "Sem dados para este gráfico.");
  let mi = Math.min(...todos), ma = Math.max(...todos);
  if (faixa) { mi = Math.min(mi, faixa[0]); ma = Math.max(ma, faixa[1]); }
  if (zero) { mi = Math.min(mi, 0); ma = Math.max(ma, 0); }
  const ticks = escala(mi, ma), y0 = ticks[0], y1 = ticks[ticks.length - 1];
  const inteiros = !ticks.some(t => /,\d*[1-9]/.test(fmtEixo(t))), eixo = t => inteiros ? fmtEixo(t).replace(/,0+(?=\D|$)/, "") : fmtEixo(t);
  const desenha = () => {
    const L = Math.max(260, caixa.clientWidth), A = altura, dir = 12, cima = 14, baixo = 24;
    const esq = Math.max(...ticks.map(t => eixo(t).length)) * 6.6 + 10;
    const X = i => rotulos.length < 2 ? (esq + L - dir) / 2 : esq + i * (L - dir - esq) / (rotulos.length - 1);
    const Y = v => cima + (y1 - v) * (A - cima - baixo) / (y1 - y0);
    const svg = s("svg", { viewBox: `0 0 ${L} ${A}`, height: A, role: "img", tabindex: 0, "aria-label": o.titulo + ". Use as setas para ler os valores." });
    if (faixa) svg.append(s("rect", { x: esq, width: L - dir - esq, y: Y(faixa[1]), height: Y(faixa[0]) - Y(faixa[1]), fill: "var(--s1)", opacity: .1 }));
    ticks.forEach(t => {
      svg.append(s("line", { x1: esq, x2: L - dir, y1: Y(t), y2: Y(t), stroke: t === 0 ? "var(--eixo)" : "var(--grade)" }),
        s("text", { x: esq - 7, y: Y(t) + 4, "text-anchor": "end" }, eixo(t)));
    });
    const marcas = rotulos.map((r, i) => [i, tickX ? tickX(r, i) : r]).filter(m => m[1]);
    const cabe = Math.max(1, Math.ceil(marcas.length * 46 / (L - esq)));
    marcas.filter((_, i) => (marcas.length - 1 - i) % cabe === 0).forEach(([i, t]) =>
      svg.append(s("text", { x: X(i), y: A - 6, "text-anchor": X(i) > L - 30 ? "end" : "middle" }, t)));
    if (faixa && faixa[2] !== undefined) {
      svg.append(s("line", { x1: esq, x2: L - dir, y1: Y(faixa[2]), y2: Y(faixa[2]), stroke: "var(--tinta2)", "stroke-width": 1.5, "stroke-dasharray": "6 4" }),
        s("text", { x: esq + 4, y: Y(faixa[2]) - 5 }, "meta " + fmt(faixa[2])));
    }
    [...series].reverse().forEach(x => {
      let d = "", solto = true;
      x.valores.forEach((v, i) => { if (v === null || v === undefined) { solto = true; return; } d += (solto ? "M" : "L") + X(i).toFixed(1) + " " + Y(v).toFixed(1); solto = false; });
      svg.append(s("path", { d, fill: "none", stroke: x.cor, "stroke-width": x.muda ? 1.5 : 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
      const u = x.valores.findLastIndex(v => v !== null && v !== undefined);
      if (u >= 0 && !x.muda) svg.append(s("circle", { cx: X(u), cy: Y(x.valores[u]), r: 4.5, fill: x.cor, stroke: "var(--sup)", "stroke-width": 2 }));
    });
    const guia = s("line", { y1: cima, y2: A - baixo, stroke: "var(--eixo)", visibility: "hidden" });
    svg.append(guia);
    let foco = rotulos.length - 1;
    const aponta = (i, cx, cy) => {
      foco = Math.max(0, Math.min(rotulos.length - 1, i));
      guia.setAttribute("x1", X(foco)); guia.setAttribute("x2", X(foco)); guia.setAttribute("visibility", "visible");
      const r = svg.getBoundingClientRect(), k = r.width / L;
      const ls = series.filter(x => x.valores[foco] !== null && x.valores[foco] !== undefined)
        .map(x => ({ v: x.valores[foco], valor: fmt(x.valores[foco]), nome: series.length > 1 ? x.nome : "", cor: x.cor }));
      if (series.length > 4) ls.sort((a, b) => b.v - a.v);
      dica.mostra(cx ?? r.left + X(foco) * k, cy ?? r.top + 40, o.rotuloLongo ? o.rotuloLongo(rotulos[foco]) : rotulos[foco], ls.length ? ls : [{ valor: "sem dado" }]);
    };
    const sai = () => { guia.setAttribute("visibility", "hidden"); dica.some(); };
    svg.addEventListener("pointermove", e => { const r = svg.getBoundingClientRect(); aponta(Math.round(((e.clientX - r.left) * L / r.width - esq) / ((L - dir - esq) / Math.max(1, rotulos.length - 1))), e.clientX, e.clientY); });
    svg.addEventListener("pointerdown", e => { const r = svg.getBoundingClientRect(); aponta(Math.round(((e.clientX - r.left) * L / r.width - esq) / ((L - dir - esq) / Math.max(1, rotulos.length - 1))), e.clientX, e.clientY); });
    svg.addEventListener("pointerleave", sai); svg.addEventListener("blur", sai);
    svg.addEventListener("keydown", e => { if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); aponta(foco + (e.key === "ArrowLeft" ? -1 : 1)); } });
    caixa.replaceChildren(svg);
  };
  let larg = 0;
  new ResizeObserver(() => { if (caixa.clientWidth && caixa.clientWidth !== larg) { larg = caixa.clientWidth; desenha(); } }).observe(caixa);
  const det = h("details", { class: "tab" }, h("summary", {}, "Ver em tabela"));
  det.addEventListener("toggle", () => {
    if (det.open && det.children.length < 2) det.append(h("div", {}, tabela(["Período", ...series.map(x => x.nome)],
      rotulos.map((r, i) => [o.rotuloLongo ? o.rotuloLongo(r) : r, ...series.map(x => x.valores[i] === null || x.valores[i] === undefined ? "–" : fmt(x.valores[i]))]).reverse())));
  });
  return h("div", {}, series.length > 1 && !o.semLegenda ? legenda(series) : null, caixa, det);
}

/* linhas: [{nome, valor, destaque?, extra?}] */
function barras(o) {
  const { itens, fmt } = o, caixa = h("div");
  const val = itens.filter(i => i.valor !== null && i.valor !== undefined);
  if (!val.length) return h("p", { class: "fraco" }, "Sem dados para este gráfico.");
  const mi = Math.min(0, ...val.map(i => i.valor)), ma = Math.max(0, ...val.map(i => i.valor));
  const desenha = () => {
    /* nome comprido demais para a tela: vai em cima da barra, não ao lado */
    const L = Math.max(260, caixa.clientWidth), larguraNome = Math.max(...val.map(i => i.nome.length)) * 6.9 + 10, cima = larguraNome > L * .52;
    const topo = cima ? 17 : 0, alt = (o.linha || 27) + topo, A = val.length * alt + 4, bd = val.some(i => bandeira(i.pais ?? i.nome)) ? 25 : 0, esq = cima ? 0 : larguraNome + bd;
    const rot = Math.max(...val.map(i => fmt(i.valor).length)) * 7 + 12;
    const a = esq + (mi < 0 ? rot : 0), b = L - (ma > 0 ? rot : 4), X = v => a + (v - mi) * (b - a) / ((ma - mi) || 1);
    const svg = s("svg", { viewBox: `0 0 ${L} ${A}`, height: A, role: "group", "aria-label": o.titulo });
    val.forEach((it, i) => {
      const y = i * alt + 4 + topo, e = Math.min(16, alt - topo - 8), neg = it.valor < 0, x = X(it.valor), z = X(0), w = Math.max(1, Math.abs(x - z)), r = Math.min(4, w);
      const cor = it.destaque ? "var(--s1)" : o.corResto || "var(--mudo)";
      const d = neg ? `M${z} ${y}H${z - w + r}q${-r} 0 ${-r} ${r}v${e - 2 * r}q0 ${r} ${r} ${r}H${z}z` : `M${z} ${y}H${z + w - r}q${r} 0 ${r} ${r}v${e - 2 * r}q0 ${r} ${-r} ${r}H${z}z`;
      const g = s("g", { tabindex: 0, role: "img", "aria-label": `${it.nome}: ${fmt(it.valor)}${it.extra ? ", " + it.extra : ""}` });
      g.append(s("rect", { x: 0, y: y - 4 - topo, width: L, height: alt, fill: "transparent" }), s("path", { d, fill: cor }),
        s("text", { x: bd, y: cima ? y - 5 : y + e / 2 + 4, class: it.destaque ? "forte" : "" }, it.nome),
        s("text", { x: neg ? z - w - 5 : z + w + 5, y: y + e / 2 + 4, "text-anchor": neg ? "end" : "start", class: it.destaque ? "forte" : "" }, fmt(it.valor)));
      const bn = BANDEIRA[it.pais ?? it.nome], by = cima ? y - 15 : y + e / 2 - 6;
      if (bn) g.append(s("image", { href: bn, x: 0, y: by, width: 18, height: 12.6, preserveAspectRatio: "none", "aria-hidden": "true" }), s("rect", { x: .25, y: by + .25, width: 17.5, height: 12.1, rx: 1.5, class: "bfio" }));
      const mostra = ev => { const q = g.getBoundingClientRect(); dica.mostra(ev.clientX || q.left + 80, ev.clientY || q.top, it.nome, [{ valor: fmt(it.valor) }, ...(it.extra ? [{ valor: "", nome: it.extra }] : [])]); };
      g.addEventListener("pointermove", mostra); g.addEventListener("focus", mostra);
      g.addEventListener("pointerleave", () => dica.some()); g.addEventListener("blur", () => dica.some());
      svg.append(g);
    });
    svg.append(s("line", { x1: X(0), x2: X(0), y1: 0, y2: A, stroke: "var(--eixo)" }));
    caixa.replaceChildren(svg);
  };
  let larg = 0;
  new ResizeObserver(() => { if (caixa.clientWidth && caixa.clientWidth !== larg) { larg = caixa.clientWidth; desenha(); } }).observe(caixa);
  return caixa;
}

function faisca(vals) {
  const v = vals.filter(x => x !== null), mi = Math.min(...v), ma = Math.max(...v), L = 170, A = 34;
  const p = v.map((x, i) => [4 + i * (L - 10) / Math.max(1, v.length - 1), 5 + (ma - x) * (A - 10) / ((ma - mi) || 1)]);
  const svg = s("svg", { viewBox: `0 0 ${L} ${A}`, height: A, "aria-hidden": "true" });
  if (!p.length) return svg;
  svg.append(s("path", { d: "M" + p.map(q => q.map(n => n.toFixed(1)).join(" ")).join("L"), fill: "none", stroke: "var(--mudo)", "stroke-width": 2, "stroke-linejoin": "round" }),
    s("circle", { cx: p.at(-1)[0], cy: p.at(-1)[1], r: 4, fill: "var(--s1)", stroke: "var(--sup)", "stroke-width": 2 }));
  return svg;
}
