"use strict";
/* Visão geral: notícias de economia de órgãos públicos, no máximo dos últimos 30 dias. */
let notTema = "", notN = 6;
function noticiasBloco() {
  const N = D.noticias; if (!N?.lista?.length) return [];
  /* o limite vale também aqui: se a coleta parar, notícia velha não fica na tela */
  const limite = Date.now() - (N.dias + 1) * 864e5, lista = N.lista.filter(x => Date.parse(x.data) >= limite && /^https:\/\//.test(x.url)); if (!lista.length) return [];
  const conta = {}; lista.forEach(x => conta[x.tema] = (conta[x.tema] || 0) + 1); if (!conta[notTema]) notTema = "";
  const l = lista.filter(x => !notTema || x.tema === notTema), hoje = new Date().toDateString(), ontem = new Date(Date.now() - 864e5).toDateString();
  const dia = s => { const d = new Date(s), k = d.toDateString(); return k === hoje ? "Hoje" : k === ontem ? "Ontem" : d.toLocaleDateString("pt-BR", { day: "numeric", month: "long" }); };
  return [h("h2", { id: "noticias" }, "Notícias da economia"), h("p", { class: "fraco" }, `Só dos últimos ${N.dias} dias e só de órgãos públicos. Toque para ler no site de quem publicou.`),
    h("div", { class: "filtros" }, seletor("Assunto", [["", `Todos (${lista.length})`], ...Object.entries(conta).sort((a, b) => a[0].localeCompare(b[0], "pt-BR")).map(([t, n]) => [t, `${t} (${n})`])], notTema, v => { notTema = v; notN = 6; desenhar(false); }, false)),
    h("section", { class: "cartao" }, h("ul", { class: "lista noticias" }, l.slice(0, notN).map(x => h("li", {}, elo(x.titulo, x.url), h("span", { class: "fraco peq" }, `${dia(x.data)}, ${x.fonte}${notTema ? "" : ". " + x.tema}`)))),
      l.length > notN ? h("button", { class: "botao", style: "margin-top:12px;border:0;font:inherit;font-weight:600;cursor:pointer", onclick: () => { notN += 14; desenhar(false); } }, "Mostrar mais notícias") : null)];
}
