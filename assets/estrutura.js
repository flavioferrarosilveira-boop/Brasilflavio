/* Aba Estrutura do governo: a árvore dos três Poderes, com foto e nome de quem ocupa cada cargo, e as trocas por ano.
   Os nomes vêm dos decretos do Diário Oficial (scripts/estrutura.py). */
"use strict";
const EST_AREAS = [ /* agrupamento do site, só para facilitar a leitura */
  ["Presidência e coordenação", /casa civil|secretaria|gabinete|controladoria|advocacia/],
  ["Economia e produção", /fazenda|planejamento|gestao|industria|agricultura e pecuaria|empreendedorismo|trabalho|turismo|pesca/],
  ["Infraestrutura e território", /transportes|portos|minas|cidades|integracao|comunicacoes|meio ambiente|agrario|ciencia/],
  ["Justiça, defesa e exterior", /justica|seguranca publica|defesa|relacoes exteriores/],
  ["Social, cultura e direitos", /./]];
const estChave = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const estArea = p => EST_AREAS.findIndex(a => a[1].test(estChave(p)));
const estHoje = () => (D.status?.gerado_em || new Date().toISOString()).slice(0, 10);
const estNomeCurto = p => p.replace(/^Ministério (d[aeo]s? )?/, "").replace(/^Desenvolvimento e Assistência Social.*/, "Desenvolvimento e Assistência Social").replace(/^Empreendedorismo.*/, "Empreendedorismo").replace(/^Desenvolvimento, Indústria.*/, "Indústria, Comércio e Serviços").replace(/^Desenvolvimento Agrário.*/, "Desenvolvimento Agrário").replace(/^Integração.*/, "Integração Regional").replace(/^Gestão.*/, "Gestão e Inovação").replace(/^Meio Ambiente.*/, "Meio Ambiente").replace(/^Direitos e Proteção à /, "").replace(/^Gabinete de Segurança Institucional/, "Segurança Institucional (GSI)").replace(/^Secretaria de Projetos.*/, "Projetos Estratégicos").replace(/^Secretaria de /, "").replace(/^Advocacia-Geral.*/, "Advocacia-Geral (AGU)").replace(/^Controladoria-Geral.*/, "Controladoria-Geral (CGU)");
function estFoto(x) {
  const p = x.cod && D.estrutura.pessoas?.[x.cod], ini = (x.nome || "?").split(" ").filter(w => /^[A-ZÀ-Ý]/.test(w)), sig = x.nome ? ini[0][0] + (ini.length > 1 ? ini.at(-1)[0] : "") : "?";
  const letras = () => h("span", { class: "rosto letras", "aria-hidden": "true" }, sig);
  if (!p?.foto) return letras();
  const i = h("img", { class: "rosto", src: p.foto, alt: "Foto de " + x.nome, loading: "lazy", width: "52", height: "52" });
  i.addEventListener("error", () => i.replaceWith(letras()));
  return i;
}
const estPessoa = (x, cargo, extra, classe = "") => h("div", { class: "pessoa " + classe + (x.nome ? "" : " vaga") }, estFoto(x), h("div", {}, h("span", { class: "cargo" }, cargo), h("b", {}, x.nome || "Cargo vago"), extra && h("span", { class: "fraco peq" }, extra)));
const estDesde = d => d ? "desde " + dt(d) : null;
const estGalho = (titulo, itens) => h("section", { class: "galho" }, h("h3", {}, titulo, h("span", { class: "fraco" }, ` ${itens.length}`)), h("ul", {}, itens.map(i => h("li", {}, i))));
function estConta() {
  const E = D.estrutura; if (!E?.ministros?.length) return null;
  const hoje = estHoje(), ano = +hoje.slice(0, 4), T = E.trocas.filter(t => !t.stf), anos = Array.from({ length: ano - 2018 }, (_, i) => 2019 + i);
  return { E, hoje, ano, T, anos, por: a => T.filter(t => +t.data.slice(0, 4) === a).length, voltas: a => E.saidas.filter(t => +t.data.slice(0, 4) === a).length };
}
function estruturaResumo() {
  const C = estConta(); if (!C) return null; const n = C.por(C.ano), u = C.T.at(-1);
  return `O governo tem ${C.E.ministros.length} cargos de ministro. Em ${C.ano}, ${n === 0 ? "nenhum trocou de titular" : n === 1 ? "um deles trocou de titular" : `houve ${n} trocas de titular`}.` + (u ? ` A mais recente foi em ${dt(u.data)}: ${u.entra} entrou no lugar de ${u.sai} (${estNomeCurto(u.pasta)}).` : "");
}
function estrutura() {
  const C = estConta(); if (!C) return [h("h1", {}, "Estrutura do governo"), vazio("A lista de autoridades ainda não foi coletada.")];
  const { E, hoje, ano, T, anos, por, voltas } = C, sp = E.stf_presidente, spOk = hoje < sp.ate, cg = E.congresso || {};
  const pres = E.presidente, stfP = E.stf.find(m => m.nome === sp.nome), stfV = E.stf.find(m => m.nome === sp.vice), vagas = 11 - E.stf.length;
  const naPosse = E.ministros.filter(m => m.nome && m.desde >= E.aviso.posse).length, anuncio = hoje < E.aviso.ate && naPosse < 20;
  const out = [h("h1", {}, "Estrutura do governo"), h("p", { class: "guia" }, "Quem comanda o país hoje, em forma de árvore. Os nomes dos ministros e do Supremo vêm dos decretos publicados no Diário Oficial."),
    irPara([["est-poderes", "Os três Poderes"], ["est-ministros", "Ministros"], ...(anuncio ? [["est-anuncio", "Quem entra em janeiro"]] : []), ["est-stf", "Supremo (STF)"], ["est-trocas", "Trocas por ano"]])];
  /* 1. os três Poderes */
  out.push(h("h2", { id: "est-poderes" }, "Os três Poderes"), h("div", { class: "arvore poderes" }, h("div", { class: "raiz" }, bandeira("Brasil"), " República Federativa do Brasil"),
    h("div", { class: "galhos tres" },
      h("section", { class: "galho p1" }, h("h3", {}, "Executivo"), h("p", { class: "fraco peq" }, "Governa e executa as leis"), h("ul", {}, h("li", {}, estPessoa(pres, "Presidente da República", estDesde(pres.desde), "chefe")), h("li", {}, estPessoa(E.vice, "Vice-presidente", estDesde(E.vice.desde))))),
      h("section", { class: "galho p2" }, h("h3", {}, "Legislativo"), h("p", { class: "fraco peq" }, "Faz as leis e fiscaliza o governo"), h("ul", {}, cg.senado && h("li", {}, estPessoa(cg.senado, "Presidente do Senado", cg.senado.partido, "chefe")), cg.camara && h("li", {}, estPessoa(cg.camara, "Presidente da Câmara", cg.camara.partido)))),
      h("section", { class: "galho p3" }, h("h3", {}, "Judiciário"), h("p", { class: "fraco peq" }, "Julga e guarda a Constituição"), h("ul", {}, spOk && stfP ? [h("li", {}, estPessoa(stfP, "Presidente do Supremo", estDesde(sp.desde), "chefe")), stfV && h("li", {}, estPessoa(stfV, "Vice-presidente do Supremo", estDesde(sp.desde)))] : h("li", {}, "Presidência do Supremo em atualização"))))));
  /* 2. ministros */
  const grupos = EST_AREAS.map(() => []), int = E.ministros.filter(m => m.interino);
  E.ministros.forEach(m => grupos[estArea(m.pasta)].push(m));
  const ordena = l => l.sort((a, b) => (a.pasta !== "Casa Civil") - (b.pasta !== "Casa Civil") || estNomeCurto(a.pasta).localeCompare(estNomeCurto(b.pasta), "pt-BR"));
  out.push(h("h2", { id: "est-ministros" }, "O presidente e os ministros"), h("p", {}, `São ${E.ministros.length} cargos com status de ministro. O presidente escolhe e pode trocar qualquer um deles, sem precisar do Congresso.${int.length ? ` ${int.length === 1 ? "Um está ocupado" : int.length + " estão ocupados"} por um interino, que cuida da pasta até a escolha do titular.` : ""}`),
    h("div", { class: "arvore" }, h("div", { class: "topo-arvore" }, estPessoa(pres, "Presidente da República", null, "chefe")),
      h("div", { class: "galhos" }, grupos.map((g, i) => g.length ? estGalho(EST_AREAS[i][0], ordena(g).map(m => estPessoa(m, estNomeCurto(m.pasta), (m.interino ? "interino, " : "") + estDesde(m.desde)))) : null))),
    h("p", { class: "fraco peq", style: "margin-top:12px" }, "A divisão em áreas é do site, para facilitar a leitura. A data é a da nomeação. Saídas curtas, de quem voltou ao cargo logo depois, não mudam essa data."));
  if (anuncio) {
    const atual = p => E.ministros.find(m => estNomeCurto(m.pasta) === estNomeCurto(p) || (/^Justiça/.test(estNomeCurto(p)) && /^Justiça/.test(estNomeCurto(m.pasta))));
    const fica = E.anunciados.filter(a => { const m = atual(a.pasta); return m && !m.interino && m.nome === a.nome; });
    out.push(h("h2", { id: "est-anuncio" }, `Quem entra em ${dt(E.aviso.posse)}`), h("p", {}, `O presidente reeleito anunciou ${E.anunciados.length} ministros para o novo mandato, que começa em ${dt(E.aviso.posse)}. Desses, ${fica.length} continuam no cargo em que estão. A árvore acima muda sozinha quando as nomeações saírem no Diário Oficial.`),
      h("details", { class: "cartao tab" }, h("summary", {}, "Ver os nomes anunciados"), h("div", { class: "fila" }, [...E.anunciados].sort((a, b) => estNomeCurto(a.pasta).localeCompare(estNomeCurto(b.pasta), "pt-BR")).map(a => estPessoa(a, estNomeCurto(a.pasta), fica.includes(a) ? "continua" : null)))),
      divFonte(["Agência Brasil, 30/12/2026", E.aviso.fonte]));
  }
  /* 3. STF */
  const resto = E.stf.filter(m => !spOk || (m !== stfP)).sort((a, b) => a.desde < b.desde ? -1 : 1);
  const sai = m => { const n = E.pessoas?.[m.cod]?.nasc; return n ? `sai até ${+n.slice(0, 4) + 75}` : null; };
  const linha = m => ["no STF " + estDesde(m.desde), sai(m)].filter(Boolean).join(", ");
  out.push(h("h2", { id: "est-stf" }, "O Supremo Tribunal Federal"), h("p", {}, `O Supremo tem 11 cadeiras${vagas > 0 ? ` e ${vagas === 1 ? "uma está vaga" : vagas + " estão vagas"}` : ", todas ocupadas"}. O presidente da República indica, o Senado aprova ou rejeita, e o ministro pode ficar até os 75 anos.`),
    h("div", { class: "arvore stf" }, spOk && stfP && h("div", { class: "topo-arvore" }, estPessoa(stfP, "Presidente do Supremo", linha(stfP), "chefe")),
      h("section", { class: "galho p3" }, h("h3", {}, "Ministros, do mais antigo ao mais novo"), h("ul", { class: "larga" }, resto.map((m, i) => h("li", {}, estPessoa(m, spOk && m === stfV ? "Vice-presidente" : i || (stfP && stfP.desde < m.desde) ? (m.nome === "Cármen Lúcia" ? "Ministra" : "Ministro") : "Decano, o mais antigo", linha(m)))), Array.from({ length: Math.max(0, vagas) }, () => h("li", {}, estPessoa({}, "11ª cadeira", "espera indicação e aprovação do Senado")))))));
  /* 4. trocas */
  const tot = T.length, n = por(ano), cheio = anos.filter(a => a < ano || hoje.slice(5) >= "12-30"), maior = Math.max(...cheio.map(por)), dias = T.map(t => t.dias).filter(d => d > 0), media = dias.reduce((a, b) => a + b, 0) / dias.length / 30.44;
  const pp = {}; T.forEach(t => { const k = estNomeCurto(t.pasta); (pp[k] ||= []).push(t); });
  const mais = Object.entries(pp).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "pt-BR")).slice(0, 8), sE = E.trocas.filter(t => t.stf);
  out.push(h("h2", { id: "est-trocas" }, "Quantas vezes os ministros mudam"), h("div", { class: "grade kpi" },
      cartaz(`Trocas em ${ano}`, String(n), hoje.slice(5) >= "12-30" ? "ano completo" : "até " + dt(hoje)),
      cartaz("Média por ano", nf(cheio.reduce((s, a) => s + por(a), 0) / cheio.length, 0), `de ${cheio[0]} a ${cheio.at(-1)}`),
      cartaz("Tempo médio no cargo", nf(media, 0) + " meses", "de quem foi trocado"),
      cartaz("Novos no Supremo", String(sE.length), "ministros nomeados desde 2019")),
    h("div", { class: "grade dois" },
      bloco("Trocas de ministro por ano", "Quantas vezes um cargo passou para outra pessoa.", barras({ titulo: "Trocas de ministro por ano", fmt: v => nf(v), itens: anos.map(a => ({ nome: a === ano && hoje.slice(5) < "12-30" ? a + " (parcial)" : String(a), valor: por(a), destaque: por(a) === maior })) }),
        h("p", { class: "fraco peq", style: "margin-top:8px" }, "Em ano de eleição, a maioria das trocas acontece entre o fim de março e abril: a lei obriga o ministro que vai ser candidato a sair até seis meses antes da votação.")),
      bloco("Cargos que mais trocaram", "Trocas desde 2019. Ministério que mudou de nome entra com o nome da época.", barras({ titulo: "Cargos que mais trocaram", fmt: v => nf(v), itens: mais.map(([k, l]) => ({ nome: k, valor: l.length })) }))),
    h("section", { class: "cartao", style: "margin-top:16px" }, h("h3", {}, "Últimas trocas"), h("ul", { class: "lista trocas" }, [...E.trocas].reverse().slice(0, 10).map(t => h("li", {}, h("span", {}, h("b", {}, t.stf ? "Supremo Tribunal Federal" : estNomeCurto(t.pasta)), h("br"), t.sai ? `Saiu ${t.sai}, entrou ${t.entra}` : `Entrou ${t.entra}`), elo(dt(t.data), "https://www.in.gov.br/web/dou/-/" + t.link)))),
      h("p", { class: "fraco peq" }, "Toque na data para ler o decreto.")),
    h("details", { class: "cartao tab", style: "margin-top:16px" }, h("summary", {}, "Ver a conta ano a ano"), tabela(["Ano", "Trocas", "Saídas curtas, com volta"], anos.map(a => [String(a), nf(por(a)), nf(voltas(a))]), "estreita"),
      h("p", { class: "fraco peq" }, "A saída curta é a do ministro que deixa o cargo por alguns dias, quase sempre para votar no Congresso, e volta. Ela não conta como troca. Também não contam os interinos nem a nomeação da equipe inteira no começo de cada governo. Se um cargo ficou vago, a troca entra no ano em que o novo titular foi nomeado.")));
  /* fontes e créditos */
  const cred = Object.entries(E.pessoas || {}).filter(([, p]) => p.foto), nomes = {};
  [pres, E.vice, ...E.ministros, ...E.stf, ...E.anunciados, ...Object.values(cg)].forEach(x => { if (x?.cod) nomes[x.cod] = x.nome; });
  out.push(divFonte(["Diário Oficial da União", "https://www.in.gov.br/leiturajornal"], ["Câmara dos Deputados", "https://dadosabertos.camara.leg.br/"], ["Senado Federal", "https://legis.senado.leg.br/dadosabertos/"], ["Wikidata", "https://www.wikidata.org/"]),
    h("details", { class: "cartao tab", style: "margin-top:12px" }, h("summary", {}, "Créditos das fotos"), h("p", { class: "fraco peq" }, "Fotos do Wikimedia Commons, de uso livre com crédito. O autor e a licença de cada uma estão no link. Quem não tem foto livre aparece com as iniciais."), h("p", { class: "peq" }, cred.filter(([c]) => nomes[c]).sort((a, b) => nomes[a[0]].localeCompare(nomes[b[0]], "pt-BR")).flatMap(([c, p], i) => [i ? "; " : "", elo(nomes[c], "https://commons.wikimedia.org/wiki/File:" + encodeURIComponent(p.arquivo.replace(/ /g, "_"))), p.licenca ? ` (${[p.autor, p.licenca].filter(Boolean).join(", ")})` : ""]), ".")));
  return out;
}
