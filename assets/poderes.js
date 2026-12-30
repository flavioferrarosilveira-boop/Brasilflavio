"use strict";
/* Aba Gasto do governo: Congresso, Justiça, Ministério Público e Defensoria, órgão a órgão. Valores em R$ milhões. */
let podOrg = { con: "20201", jus: "30301" };
const PARLAMENTARES = { camara: 513, senado: 81 };
/* a parte dos outros Poderes entra logo depois da Presidência */
function gastosTudo() {
  const d = gastosDetalhe(), i = d.findIndex(e => e?.id === "orc-min");
  d.splice(i < 0 ? d.length : i, 0, ...poderesDetalhe());
  const v = d.findIndex(e => e?.id === "orc-via"); d.splice(v < 0 ? d.length : v, 0, ...cienciaDetalhe());
  return d;
}
function podOrgao(X, l, chave) {
  if (!l.some(o => o.cod === podOrg[chave])) podOrg[chave] = l[0].cod;
  const o = l.find(x => x.cod === podOrg[chave]);
  return [h("div", { class: "filtros" }, seletor("Escolha o órgão", l.map(x => [x.cod, x.nome]), o.cod, v => { podOrg[chave] = v; desenhar(false); }, false)),
    h("h3", { style: "margin-top:14px" }, o.nome), h("p", { class: "fraco peq" }, `${orcV(o.valor[0])} ${orcQuando(X)}, ${orcTx(o.valor, X)} sem a inflação.`),
    orcLista("Em que gasta", Object.entries(o.tipos).filter(([, v]) => v[0] >= .05).map(([n, v]) => [n, ...v]), X)];
}
function podCota(casa, titulo) {
  const C = D.poderes.cota?.[casa]; if (!C) return null;
  const t = [0, 1].map(i => Object.values(C.tipos).reduce((s, v) => s + v[i], 0));
  return bloco(titulo, `${orcV(t[0])} ${orcQuando(C)}, ${orcTx(t, C)} sem a inflação. Dá ${valor(t[0] * 1e6 / PARLAMENTARES[casa] / C.mes, "R$", 0)} por mês para cada uma das ${PARLAMENTARES[casa]} cadeiras.`,
    barras({ titulo, corResto: "var(--s3)", fmt: orcV, itens: Object.entries(C.tipos).filter(([, v]) => v[0] >= .1).map(([n, v]) => ({ nome: n, valor: v[0], extra: `${orcTx(v, C)} em um ano, sem a inflação` })) }));
}
function poderesDetalhe() {
  const X = D.poderes?.orgaos; if (!X) return [];
  const soma = l => [0, 1].map(i => l.reduce((s, o) => s + o.valor[i], 0)), de = (...g) => X.lista.filter(o => g.includes(o.grupo)), tipo = (l, re) => l.reduce((s, o) => s + Object.entries(o.tipos).reduce((t, [n, v]) => t + (re.test(n) ? v[0] : 0), 0), 0);
  const dias = Math.round((Date.UTC(X.ano, X.mes, 1) - Date.UTC(X.ano, 0, 1)) / 864e5), sobe = p => `${reaisDe(X, p) < 0 ? "caiu" : "subiu"} ${valor(Math.abs(reaisDe(X, p)), "%", 1)}`, out = [], gente = /^(Salários|Aposentadorias|Contribuição)/;
  const con = de("Congresso"), cam = con.find(o => o.cod === "20201"), sen = con.find(o => o.cod === "20202"), tcu = con.find(o => o.cod === "20203");
  if (cam && sen) {
    const p = soma([cam, sen]);
    out.push(h("h2", { id: "pod-con" }, "O Congresso Nacional"), h("p", {}, `Câmara e Senado gastaram ${orcV(p[0])} ${orcQuando(X)}. Sem a inflação, o gasto ${sobe(p)} sobre os mesmos meses de ${X.ano - 1}. De cada R$ 100, ${valor(tipo([cam, sen], gente) / p[0] * 100, "R$", 0)} foram para salários e aposentadorias.`),
      h("div", { class: "grade kpi" }, cartaz("Câmara dos Deputados", orcV(cam.valor[0]), `${orcTx(cam.valor, X)} sem a inflação`), cartaz("Senado Federal", orcV(sen.valor[0]), `${orcTx(sen.valor, X)} sem a inflação`), cartaz("Os dois, por dia", orcV(p[0] / dias), "Média do período"),
        tcu && cartaz("Tribunal de Contas (TCU)", orcV(tcu.valor[0]), `${orcTx(tcu.valor, X)}. Ajuda o Congresso a fiscalizar`)), ...podOrgao(X, con, "con"));
    const a = podCota("camara", "Cota dos deputados"), b = podCota("senado", "Cota dos senadores");
    if (a || b) out.push(h("h3", { style: "margin-top:20px" }, "Cota parlamentar"), h("p", { class: "fraco peq" }, "É a verba para o trabalho do mandato, fora o salário e a equipe do gabinete. Os três últimos meses ficam de fora, porque as notas podem ser entregues depois."), h("div", { class: "grade dois" }, a, b));
  }
  const jus = de("Justiça", "Justiça Federal", "Justiça do Trabalho", "Justiça Eleitoral"), mp = de("Ministério Público e Defensoria");
  if (jus.length) {
    const p = soma(jus), R = {}; jus.forEach(o => { const n = o.grupo === "Justiça" ? o.nome : o.grupo; R[n] = [0, 1].map(i => (R[n]?.[i] || 0) + o.valor[i]); });
    const ramos = Object.entries(R).sort((a, b) => b[1][0] - a[1][0]), stf = R["Supremo Tribunal Federal"], pr = Object.entries(X.passa).filter(([, v]) => v[0] > 0);
    out.push(h("h2", { id: "pod-jus" }, "A Justiça"), h("p", {}, `A Justiça da União gastou ${orcV(p[0])} ${orcQuando(X)}. Sem a inflação, o gasto ${sobe(p)} em um ano. De cada R$ 100, ${valor(tipo(jus, gente) / p[0] * 100, "R$", 0)} foram para salários e aposentadorias.`),
      h("div", { class: "grade kpi" }, cartaz("Justiça da União", orcV(p[0]), `${orcTx(p, X)} sem a inflação`), cartaz("Por dia", orcV(p[0] / dias), "Média do período"), stf && cartaz("Supremo (STF)", orcV(stf[0]), `${orcTx(stf, X)} sem a inflação`), mp.length && cartaz("Ministério Público e Defensoria", orcV(soma(mp)[0]), `${orcTx(soma(mp), X)}. Fora da Justiça`)),
      h("div", { class: "grade dois" }, bloco("Cada ramo da Justiça", "Do maior para o menor.", barras({ titulo: "Gasto por ramo da Justiça", corResto: "var(--s1)", fmt: orcV, itens: ramos.map(([n, v]) => ({ nome: n, valor: v[0], extra: `${orcTx(v, X)} em um ano, sem a inflação` })) })),
        bloco("Ministério Público e Defensoria", "São independentes da Justiça.", barras({ titulo: "Ministério Público e Defensoria", corResto: "var(--s3)", fmt: orcV, itens: mp.map(o => ({ nome: o.nome, valor: o.valor[0], extra: `${orcTx(o.valor, X)} em um ano, sem a inflação` })) }))),
      ...podOrgao(X, [...jus, ...mp], "jus"), h("details", { style: "margin-top:12px" }, h("summary", {}, `Ver os ${jus.length} tribunais e conselhos, com a mudança em um ano`), orcLista("Órgão", jus.map(o => [o.nome, ...o.valor]), X)),
      pr.length ? h("p", { class: "fraco peq", style: "margin-top:10px" }, `Fora desta conta: ${pr.map(([n, v]) => `${orcV(v[0])} de ${n[0].toLowerCase() + n.slice(1)}`).join("; ")}. O dinheiro passa pelos tribunais, mas vai para outras pessoas e para os partidos.`) : null,
      h("p", { class: "fraco peq", style: "margin-top:8px" }, "Os Tribunais de Justiça dos estados não entram, porque são pagos por cada estado. O de Brasília entra, porque a União paga. Boa parte da folha do tribunal federal de Minas (6ª Região) ainda aparece no da 1ª Região."));
  }
  out.push(h("p", { class: "fraco peq", style: "margin-top:8px" }, "Congresso e Justiça: valores pagos, inclusive contas de anos anteriores, do ", elo("Tesouro Nacional, Siconfi", "https://siconfi.tesouro.gov.br/"), ". Cota parlamentar: ", elo("Câmara", "https://www.camara.leg.br/transparencia/"), " e ", elo("Senado", "https://www12.senado.leg.br/dados-abertos"), "."));
  return out;
}
