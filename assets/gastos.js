"use strict";
/* Aba Gasto do governo, parte detalhada: Presidência, ministérios, tipos de gasto, viagens e cartão corporativo. Valores em R$ milhões. */
const ORC_PRES = "20000";
let orcOrg = "", orcTodos = false;
const orcV = v => valor(v, "R$ mi"), orcTx = (p, X) => p[0] > 0 && p[1] > 0 ? txReal(reaisDe(X, p)).replace("mais que triplicou", "3× ou mais") : p[0] > 0 ? "novo" : "–";
const ORC_PREP = [["das", /^(Cid|Mulh|Rela|Comu)/], ["de", /^(Minas|Portos)/], ["dos", /^(Transp|Direitos|Povos)/], ["do", /^(Desenv|Trab|Meio|Plan|Esp|Tur|Empr)/]];
const orcMin = o => /^(Presid|Control|Advoc|Banco)/.test(o.nome) ? o.nome : `Ministério ${ORC_PREP.find(x => x[1].test(o.nome))?.[0] || "da"} ${o.nome}`;
const orcQuando = X => X.mes === 12 ? `em ${X.ano}` : X.mes === 1 ? `em janeiro de ${X.ano}` : `de janeiro a ${new Date(2020, X.mes - 1, 1).toLocaleDateString("pt-BR", { month: "long" })} de ${X.ano}`;
const orcLista = (cab, l, X) => tabela([cab, "Pago", "Mudou"], l.map(([n, a, b]) => [h("span", {}, n), orcV(a), orcTx([a, b], X)]));
/* gasto próprio da Presidência: {X: despesas, P: presidência, tot: [agora, um ano antes]} */
function presidenciaBase() {
  const X = D.orcamento?.despesas; if (!X) return null;
  const P = X.presidencia, tot = [0, 1].map(i => Object.values(P.partes).reduce((s, v) => s + v[i], 0));
  return { X, P, tot };
}
function orcCartao() {
  const C = D.orcamento?.cartao, ms = C && Object.keys(C).sort(); if (!ms?.length) return null;
  const u = ms.at(-1), a = u.slice(0, 4), jan = y => ms.filter(m => m.startsWith(y) && m.slice(4) <= u.slice(4)), so = (l, o, i) => l.reduce((s, m) => s + (o ? C[m][o]?.[i] || 0 : Object.values(C[m]).reduce((t, v) => t + v[i], 0)), 0) / 1e3;
  return { C, ms, a, u, quando: orcQuando({ ano: +a, mes: +u.slice(4) }), soma: (o, i = 0) => [so(jan(a), o, i), so(jan(String(a - 1)), o, i)] };
}
const orcAncoras = () => { const O = D.orcamento || {}, P = D.poderes?.orgaos; return [O.despesas && ["orc-pres", "Presidência"], P && ["pod-con", "Congresso"], P && ["pod-jus", "Justiça"], O.despesas && ["orc-min", "Cada ministério"], O.despesas && ["orc-tipo", "Tipos de gasto"], D.ciencia?.agora && ["cie", "Ciência e tecnologia"], D.ciencia?.agora && ["esp", "Programa espacial"], O.viagens && ["orc-via", "Viagens"], O.cartao && Object.keys(O.cartao).length && ["orc-cart", "Cartão corporativo"]].filter(Boolean); };
function gastosDetalhe() {
  const O = D.orcamento, B = presidenciaBase(), V = O?.viagens, K = orcCartao(), out = []; if (!O) return out;
  const vTot = l => l[1] + l[2], vp = V?.orgaos[ORC_PRES], nomeDe = c => { const o = B?.X.orgaos.find(x => x.cod === c); return o ? o.nome : c; };
  if (B) {
    const { X, P, tot } = B, partes = Object.entries(P.partes), hoje = partes.filter(([, v]) => v[0] > 0), cop = P.partes["Organização da COP30"], sem = cop && [tot[0] - cop[0], tot[1] - cop[1]], reservado = Object.entries(P.partes).find(([k]) => k.includes("peculiaridades"))?.[1];
    const sobe = p => { const r = reaisDe(X, p); return `${r < 0 ? "caiu" : "subiu"} ${valor(Math.abs(r), "%", 1)}`; };
    out.push(h("h2", { id: "orc-pres" }, "A Presidência da República"), h("p", {}, `A Presidência gastou ${orcV(tot[0])} ${orcQuando(X)}. É menos de ${valor(Math.ceil(tot[0] / X.total[0] * 1e4) / 100, "R$", 2)} de cada R$ 100 do governo federal. Sem a inflação, o gasto ${sobe(tot)} sobre os mesmos meses de ${X.ano - 1}.` + (cop && cop[1] > tot[1] * .05 ? ` Tirando a COP30, que aconteceu em 2025, ${sobe(sem)}.` : "")),
      h("div", { class: "grade kpi" }, cartaz("Gasto da Presidência", orcV(tot[0]), `${orcTx(tot, X)} sem a inflação`), cartaz("Por dia", orcV(tot[0] / Math.round((Date.UTC(X.ano, X.mes, 1) - Date.UTC(X.ano, 0, 1)) / 864e5)), "Média do período"),
        vp && cartaz("Viagens a serviço", orcV(vTot(vp[0])), `${nf(vp[0][0])} viagens ${V.mes === 12 ? "no ano" : `até ${MES[V.mes - 1]}`}`), K && cartaz("Cartão corporativo", orcV(K.soma(ORC_PRES)[0]), `${valor(K.soma(ORC_PRES, 1)[0] / K.soma(ORC_PRES)[0] * 100, "%", 0)} sob sigilo, até ${MES[+K.u.slice(4) - 1]}`)),
      h("div", { class: "grade dois" }, bloco("Quem gasta dentro da Presidência", "A inteligência e a comunicação pública também ficam lá dentro.", barras({ titulo: "Quem gasta na Presidência", corResto: "var(--s1)", fmt: orcV, itens: hoje.map(([n, v]) => ({ nome: n.replace(/ \(TV.*| \(Diário.*/, "").replace("Agência Brasileira de Inteligência (Abin)", "Inteligência (Abin)"), valor: v[0], extra: `${orcTx(v, X)} em um ano, sem a inflação` })) })),
        bloco("Em que gasta", "Por tipo de gasto.", barras({ titulo: "Em que a Presidência gasta", corResto: "var(--s3)", fmt: orcV, itens: Object.entries(P.tipos).filter(([, v]) => v[0] >= 1).map(([n, v]) => ({ nome: n, valor: v[0], extra: `${orcTx(v, X)} em um ano, sem a inflação` })) }))),
      h("h3", { style: "margin-top:20px" }, "Para que serviu o dinheiro"), h("p", { class: "fraco peq" }, `Mudança sobre os mesmos meses de ${X.ano - 1}, sem a inflação.`), orcLista("Finalidade", (orcTodos ? P.acoes : P.acoes.slice(0, 15)), X),
      P.acoes.length > 15 ? h("button", { class: "botao", style: "margin-top:12px;border:0;font:inherit;font-weight:600;cursor:pointer", onclick: () => { orcTodos = !orcTodos; desenhar(false); } }, orcTodos ? "Mostrar só as 15 maiores" : `Mostrar todas as ${P.acoes.length}`) : null,
      h("details", { style: "margin-top:12px" }, h("summary", {}, "Ver quem gastou, com a mudança em um ano"), orcLista("Parte da Presidência", partes.filter(([, v]) => v[0] || v[1]).map(([n, v]) => [n, ...v]), X)),
      reservado && reservado[0] > 0 ? h("p", { class: "fraco peq", style: "margin-top:10px" }, `“Peculiaridades” é o nome oficial de uma conta para despesas especiais de funcionamento da Presidência. Foram ${orcV(reservado[0])}. O portal mostra o total e o tipo de gasto, mas não cada compra feita no cartão, por segurança.`) : null,
      P.fundos.length ? h("p", { class: "fraco peq", style: "margin-top:8px" }, `Fora desta conta: ${P.fundos.map(([n, v]) => `${orcV(v)} de “${n}”`).join("; ")}. O dinheiro passa pela Presidência, mas não é custo dela.`) : null);
    /* ministérios */
    const l = X.orgaos.filter(o => o.valor[0] > 0); if (!l.some(o => o.cod === orcOrg)) orcOrg = "";
    const o = l.find(q => q.cod === orcOrg), ti = Object.entries(o?.tipos || {}), vo = V?.orgaos[orcOrg], co = o && K?.soma(orcOrg), muda1 = [...l].filter(q => q.valor[1] > 500 && q.cod !== ORC_PRES).map(q => [q, reaisDe(X, q.valor)]).sort((a, b) => b[1] - a[1]);
    out.push(h("h2", { id: "orc-min" }, "Cada ministério"), h("p", {}, `Todo o Executivo pagou ${orcV(X.total[0])} ${orcQuando(X)}, sem contar a dívida trocada por dívida nova. Entre os que gastam mais de R$ 500 mi, o que mais cresceu foi ${orcMin(muda1[0][0]).replace(/^Ministério/, "o Ministério").replace(/^(Contro|Advoc)/, "a $1")}, e o que mais ${muda1.at(-1)[1] < 0 ? "caiu" : "ficou parado"} foi ${orcMin(muda1.at(-1)[0]).replace(/^Ministério/, "o Ministério").replace(/^(Contro|Advoc)/, "a $1")}.`),
      h("div", { class: "filtros" }, seletor("Ministério ou órgão", [...l].map(q => [q.cod, q.nome]).sort((a, b) => a[1].localeCompare(b[1], "pt-BR")), orcOrg, v => { orcOrg = v; desenhar(false); })),
      h("div", { class: "grade dois" }, so(o, "Escolha um ministério ou órgão para ver no que ele gasta.", () => bloco(orcMin(o), `${orcV(o.valor[0])}, ${orcTx(o.valor, X)} sem a inflação.`, barras({ titulo: `Tipos de gasto: ${o.nome}`, corResto: "var(--s1)", fmt: orcV, itens: ti.slice(0, 12).map(([n, v]) => ({ nome: n, valor: v[0], extra: `${orcTx(v, X)} em um ano, sem a inflação` })) }),
          vo || co?.[0] ? h("p", { style: "margin-top:12px" }, [vo && `Viagens: ${orcV(vTot(vo[0]))} em ${nf(vo[0][0])} viagens.`, co?.[0] > 0 && `Cartão corporativo: ${orcV(co[0])}.`].filter(Boolean).join(" ")) : null)),
        bloco("Todos os ministérios e órgãos", "Do maior para o menor." + (P.fundos.length ? ` O valor da Presidência inclui aqui ${orcV(P.fundos.reduce((s, f) => s + f[1], 0))} de empréstimos e fundos que passam por ela.` : ""), barras({ titulo: "Gasto por ministério", linha: 23, corResto: semDestaque(orcOrg), fmt: orcV, itens: l.map(q => ({ nome: q.nome.replace(/ em Serviços Públicos|, Indústria, Comércio e Serviços| e Agricultura Familiar| e Mudança do Clima| e Desenvolvimento Regional/, m => m.includes("Indústria") ? " e Indústria" : ""), valor: q.valor[0], destaque: q.cod === orcOrg, extra: `${orcTx(q.valor, X)} em um ano, sem a inflação` })) }))),
      o && [h("h3", { style: "margin-top:20px" }, `Os maiores gastos: ${o.nome}`), orcLista("Para que serviu", o.acoes, X)]);
    /* tipos */
    const T = Object.entries(X.tipos).filter(([, v]) => v[0] > 0).sort((a, b) => b[1][0] - a[1][0]), bc = X.tipos["Cobertura de prejuízo do Banco Central"] || [0, 0];
    out.push(h("h2", { id: "orc-tipo" }, "Tipos de gasto, em detalhe"), h("p", {}, `De cada R$ 100 pagos, ${valor(T[0][1][0] / X.total[0] * 100, "R$", 0)} foram para ${T[0][0].replace(/^A/, "a")} e ${valor((X.tipos["Juros da dívida"]?.[0] || 0) / X.total[0] * 100, "R$", 0)} para juros da dívida. Emendas de deputados e senadores somaram ${orcV(X.emendas[0])} (${orcTx(X.emendas, X)} sem a inflação).`),
      tabela(["Tipo", "Pago", "Mudou", "De cada R$ 100"], T.map(([n, v]) => [h("span", {}, n), orcV(v[0]), orcTx(v, X), valor(v[0] / X.total[0] * 100, "R$", 2)])),
      h("p", { class: "fraco peq", style: "margin-top:10px" }, `A mudança é sobre os mesmos meses de ${X.ano - 1}, sem a inflação. As emendas já estão dentro dos tipos acima. ` + (bc[1] > 1000 && !bc[0] ? `Em ${X.ano - 1}, o Tesouro também cobriu ${orcV(bc[1])} de prejuízo do Banco Central, o que não se repetiu. ` : "") + `Outros ${orcV(X.refin[0])} foram dívida antiga trocada por nova, e não entram na conta.`));
  }
  if (V) {
    const l = Object.entries(V.orgaos).sort((a, b) => vTot(b[1][0]) - vTot(a[1][0])), s = [0, 1].map(i => l.reduce((t, [, v]) => t + vTot(v[i]), 0)), n = [0, 1].map(i => l.reduce((t, [, v]) => t + v[i][0], 0)), I = B?.X.ano === V.ano && B.X.mes === V.mes ? B.X : null, tx = p => I ? orcTx(p, I) : muda(p[0], p[1]);
    out.push(h("h2", { id: "orc-via" }, "Viagens a serviço"), h("p", {}, `O governo federal pagou ${nf(n[0])} viagens ${orcQuando(V)}, ao custo de ${orcV(s[0])}. Nos mesmos meses de ${V.ano - 1}, foram ${nf(n[1])}.`),
      tabela(["Órgão", "Custo total", "Mudou", "Viagens", "Custo médio", "Diárias", "Passagens e outros"], l.filter(([c]) => nomeDe(c) !== c).map(([c, v]) => [h("span", {}, nomeDe(c)), orcV(vTot(v[0])), tx([vTot(v[0]), vTot(v[1])]), nf(v[0][0]), valor(vTot(v[0]) * 1e6 / v[0][0], "R$", 0), orcV(v[0][1]), orcV(v[0][2])])),
      h("p", { class: "fraco peq", style: "margin-top:8px" }, "A coluna “Mudou” compara com os mesmos meses do ano anterior, sem a inflação. Viagens feitas por servidores e convidados. Os voos do presidente e dos ministros em aviões da Força Aérea não entram neste arquivo. As viagens mais recentes ainda podem mudar, porque as contas são prestadas depois."));
  }
  if (K) {
    const t = K.soma(), sg = K.soma(null, 1), cod = [...new Set(K.ms.flatMap(m => Object.keys(K.C[m])))].map(c => [c, K.soma(c), K.soma(c, 1)]).filter(x => x[1][0] > 0 && nomeDe(x[0]) !== x[0]).sort((a, b) => b[1][0] - a[1][0]);
    out.push(h("h2", { id: "orc-cart" }, "Cartão corporativo"), h("p", {}, `${orcV(t[0])} ${K.quando}. Desse total, ${valor(sg[0] / t[0] * 100, "%", 0)} são compras sob sigilo. Quem mais tem gasto assim: ${[...cod].sort((a, b) => b[2][0] - a[2][0]).slice(0, 2).map(([c, , g]) => `${nomeDe(c)} (${orcV(g[0])})`).join(" e ")}.`), h("div", { class: "grade dois" },
      bloco("Presidência, mês a mês", "Fatura de cada mês, sem descontar a inflação.", linhas({ titulo: "Cartão corporativo da Presidência", rotulos: K.ms, rotuloLongo: m => perIbge(m, "M"), tickX: m => ["01", "07"].includes(m.slice(4)) ? perIbge(m, "M") : "", altura: 250, zero: true, fmt: orcV, series: [{ nome: "Presidência", cor: "var(--s1)", valores: K.ms.map(m => (K.C[m][ORC_PRES]?.[0] || 0) / 1e3) }] })),
      bloco("Quem mais usa", `Total ${K.quando}.`, barras({ titulo: "Cartão corporativo por órgão", corResto: "var(--s1)", fmt: orcV, itens: cod.slice(0, 10).map(([c, v]) => ({ nome: nomeDe(c), valor: v[0], destaque: c === ORC_PRES })) }))),
      tabela(["Órgão", "Total", "Sob sigilo", `Mesmos meses de ${K.a - 1}`], cod.map(([c, v, g]) => [h("span", {}, nomeDe(c)), orcV(v[0]), valor(g[0] / v[0] * 100, "%", 0), orcV(v[1])])));
  }
  out.push(h("p", { class: "fraco peq", style: "margin-top:12px" }, "Presidência, ministérios, viagens e cartão vêm do ", elo("Portal da Transparência", "https://portaldatransparencia.gov.br/download-de-dados"), ". O portal cobre só o Poder Executivo e conta o que foi pago. A parte por área vem do Tesouro, inclui Congresso e Justiça e conta o serviço já entregue. Por isso os totais não são iguais. Pagamentos de um órgão federal a outro ficam de fora."));
  return out;
}
