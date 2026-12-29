"""Atos do governo e do Congresso com possível efeito econômico.

A classificação é por palavras-chave (sem interpretação do mérito): aponta o tema,
quais indicadores costumam ser afetados e por qual canal. Não é previsão.
"""
import html, json, os, re, unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from comum import agora, baixar, baixar_json, ler, gravar


def limpo(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


TEMAS = [
    ("Tributos", r"tribut|impost|emenda constitucional n\S* 132\b|contribuicao (?:para o|social)|\bpis\b|cofins|\bicms\b|\bibs\b|\bcbs\b|aliquota|isencao|isenta|desonera|simples nacional|\biof\b|\bipi\b|\bipva\b|\bitcmd?\b|receita federal",
     ["arrecadação", "preços"], "Muda quanto empresas e famílias pagam: afeta a arrecadação e os preços."),
    ("Orçamento e gasto público", r"orcament|credito (?:extraordinario|suplementar|especial)|execucao financeira|contingenciamento|bloqueio de dotac|arcabouco|divida publica|tesouro nacional|limite de pagamento|despesas? (?:obrigator|discricionar|publica)|programacao financeira|responsabilidade fiscal|plano plurianual|impacto orcamentario|(?:orca|estima) as? receitas?|fixa as? despesas?|transparencia fiscal|fundos? especia(?:l|is) de despesa|subsidio d[oe]s? (?:governador|deputad)|garantias governamentais|alienacao .*imoveis|ajuste fiscal|limitacao de empenho|estabilidade macro|recursos transferidos pela uniao|fundo constitucional do distrito|cria \S+ (?:\([^)]*\) )?cargos|cria cargos|reajusta a remuneracao",
     ["resultado primário", "dívida pública"], "Altera a despesa ou a dívida: afeta o resultado primário e o espaço para investir."),
    ("Comércio exterior", r"exportac|importac|antidumping|camex|gecex|aduan|tarifa externa|mercosul|imposto de importacao|acordo comercial",
     ["balança comercial", "câmbio", "indústria"], "Muda o custo de comprar e vender no exterior: afeta a balança comercial e a indústria."),
    ("Crédito e juros", r"taxa de juros|conselho monetario|banco central|credito rural|financiament|instituic(?:ao|oes) financeir|\bbndes\b|consignado|mercado de capitais|operacao de credito|renegociacao de dividas|inadimplen|ativos virtuais|moedas? socia(?:l|is)|fundo garantidor|sistema financeiro",
     ["crédito", "investimento", "consumo"], "Muda o acesso ou o custo do crédito: afeta consumo e investimento."),
    ("Trabalho e renda", r"salario minimo|emprego|trabalhador|\bfgts\b|seguro-desemprego|bolsa familia|previdenc|\binss\b|jornada de trabalho|abono salarial|\baprendiz|relacoes de trabalho|condicoes de trabalho|consolidacao das leis do trabalho|reajuste .*remunerac",
     ["emprego", "renda", "gasto público"], "Afeta renda das famílias e custo do trabalho; benefícios também pesam no orçamento."),
    ("Energia e combustíveis", r"energia eletrica|\baneel\b|petroleo|combustive|gas natural|biodiesel|etanol|mineracao|minerais criticos|leilao de (?:energia|transmissao)",
     ["inflação", "indústria", "investimento"], "Energia e combustível entram no custo de quase tudo: afetam inflação e indústria."),
    ("Infraestrutura", r"infraestrutura|rodovia|ferrovia|portuari|terminal de uso privado|aeroport|concessao d[aeo]s? (?:servicos? public|rodovia|ferrovia|aeroporto|porto|infraestrutura|energia|saneamento|uso)|parceria publico-privada|saneamento|programa de parcerias|marinha mercante|minha casa,? minha vida|debentures incentivadas",
     ["investimento", "produtividade"], "Obras e concessões elevam o investimento e reduzem custo logístico."),
    ("Agropecuária", r"agropecuar|\bsafra|plano safra|agricultura familiar|preco minimo|defeso|zoneamento agricola|cultivares|imovel rural",
     ["PIB do agro", "exportações", "preço dos alimentos"], "Afeta produção do campo, exportações e preço dos alimentos."),
    ("Indústria e inovação", r"politica industrial|nova industria|zona franca|semicondutor|inovacao tecnologica|zona de processamento de exportacao|inteligencia artificial|bioeconomia|economia circular|agentes economicos de relevancia|streaming|data ?center",
     ["indústria", "investimento", "emprego"], "Estimula ou regula setores produtivos: afeta indústria e investimento."),
]
TEMAS = [(n, re.compile(r), i, c) for n, r, i, c in TEMAS]
REDUZ = re.compile(r"\b(reduz|isenta|isencao|desonera|zera|aliquota zero|beneficio fiscal|incentivo fiscal)")
AUMENTA = re.compile(r"\b(majora|eleva|aumenta|institui (?:o |a )?(?:imposto|contribuicao|taxa))")
ABRE = re.compile(r"abre (?:credito|ao orcamento|aos orcamentos)|credito extraordinario|credito suplementar")
ROTINA = re.compile(r"extrato|retificacao de edital|pregao|licitac|nomea|exonera|aposentadoria|pensao por morte|cidadania|afastamento do pais|estagio|viagens a servico|perito|credencia|habilitac|inscric|registro especial|selecao de proposta|designa|delega competencia|regimento interno|empenho de recursos|interdita")


def classificar(texto):
    t = limpo(texto)
    achados = [(len(rx.findall(t)), n, i, c) for n, rx, i, c in TEMAS if rx.search(t)]
    if not achados:
        return None
    achados.sort(key=lambda x: -x[0])
    _, tema, ind, canal = achados[0]
    pista = None
    if tema == "Tributos" and REDUZ.search(t):
        pista = "O texto menciona redução ou isenção: tende a diminuir a arrecadação."
    elif tema == "Tributos" and AUMENTA.search(t):
        pista = "O texto menciona aumento ou criação de tributo: tende a elevar a arrecadação."
    elif ABRE.search(t):
        pista = "Abre crédito no orçamento: remaneja ou amplia gasto público."
    return {"tema": tema, "afeta": ind, "canal": canal, "pista": pista}


def _curto(s, n=420):
    s = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"


ORGAOS = re.compile(r"fazenda|planejamento|desenvolvimento, industria|banco central|trabalho|agricultura|minas e energia|transportes|portos|congresso|presidencia|legislativo|executivo|monetario|receita federal|comunicacoes|ciencia|previdencia|desenvolvimento e assistencia|integracao|cidades")
NORMA_ALTA = re.compile(r"^(lei|medida provisoria|emenda constitucional|lei complementar)\b")


def dou(dias=5):
    """Diário Oficial da União, seção 1 (a página pública traz o índice do dia em JSON)."""
    itens, lidos, erros = [], 0, []
    dias = int(os.environ.get("DOU_DIAS", dias))  # DOU_DIAS=60 recupera dois meses de edições

    def edicao(par):
        dia, sec = par
        try:
            pag = baixar(f"https://www.in.gov.br/leiturajornal?data={dia:%d-%m-%Y}&secao={sec}", tentativas=2)
            m = re.search(r'<script id="params" type="application/json">(.*?)</script>', pag, re.S)
            return dia, json.loads(m.group(1)).get("jsonArray", []) if m else []
        except Exception as e:
            erros.append(e)
            return dia, []

    datas = [agora().date() - timedelta(days=k) for k in range(dias)]
    with ThreadPoolExecutor(4) as ex:
        for dia, arr in ex.map(edicao, [(d, sec) for d in datas if d.weekday() < 5 for sec in ("do1", "do1e")]):
            lidos += len(arr)
            for a in arr:
                tit, txt = _curto(a.get("title"), 220), _curto(a.get("content"))
                tipo, org = limpo(a.get("artType")), a.get("hierarchyStr") or ""
                if txt.lower().startswith(tit.lower()):
                    txt = txt[len(tit):].strip() or txt
                base = f"{tit} {txt}"
                alta = bool(NORMA_ALTA.match(tipo)) or tipo.startswith("decreto")
                if re.search(r"^denomina|medalha|\bbolsas?\b(?! familia)|marinha|pracas da reserva|defesa civil", limpo(base)[:400]):
                    continue
                if not alta and (not re.match(r"portaria|resolucao|instrucao normativa|circular|ato declaratorio interpretativo", tipo)
                                 or not ORGAOS.search(limpo(org)) or ROTINA.search(limpo(base))):
                    continue
                c = classificar(base)
                if not c:
                    continue
                itens.append({"id": "dou-" + str(a.get("urlTitle")), "data": dia.isoformat(), "origem": "Diário Oficial",
                              "tipo": a.get("artType"), "titulo": tit, "resumo": txt, "orgao": org.split("/")[0],
                              "url": "https://www.in.gov.br/web/dou/-/" + str(a.get("urlTitle")),
                              "relevancia": 3 if NORMA_ALTA.match(tipo) else 2 if tipo.startswith("decreto") else 1, **c})
    if not lidos:
        raise RuntimeError(f"nenhuma edição lida ({erros[-1] if erros else "páginas vazias"})")
    return itens


CAMARA = "https://dadosabertos.camara.leg.br/api/v2"


def _materia(p, tipo, data, rel, situacao):
    c = classificar(p.get("ementa"))
    return c and {"id": f"cam-{p['id']}", "data": data, "origem": "Câmara", "tipo": tipo,
                  "titulo": f"{p['siglaTipo']} {p['numero']}/{p['ano']}", "resumo": _curto(p.get("ementa")), "orgao": "Câmara dos Deputados",
                  "situacao": situacao, "url": f"https://www.camara.leg.br/propostas-legislativas/{p['id']}", "relevancia": rel, **c}


def camara():
    """Propostas em andamento e as votadas no plenário. O que virou lei chega pelo Diário Oficial."""
    hoje, saida = agora().date(), {}
    lista = baixar_json(f"{CAMARA}/proposicoes?siglaTipo=MPV&siglaTipo=PLN&siglaTipo=PLP&siglaTipo=PEC"
                        f"&dataInicio={hoje - timedelta(days=10)}&itens=100&ordem=DESC&ordenarPor=id")["dados"]
    for p in lista:
        m = _materia(p, "Em tramitação", (p.get("dataApresentacao") or hoje.isoformat())[:10], 1, None)
        if m:
            saida[m["id"]] = m
    ini = max(hoje - timedelta(days=30), hoje.replace(month=1, day=1))  # a API não aceita período que cruza o ano
    vot = baixar_json(f"{CAMARA}/votacoes?idOrgao=180&dataInicio={ini}&dataFim={hoje}&itens=100&ordem=DESC&ordenarPor=dataHoraRegistro")["dados"]
    materias = {}
    for v in vot:
        if "texto-base" in limpo(v.get("descricao")) or re.match(r"aprovad[oa] .*(projeto|medida provisoria|proposta de emenda|substitutivo|redacao final)", limpo(v.get("descricao"))):
            materias.setdefault(v.get("uriProposicaoObjeto") or f"{CAMARA}/proposicoes/{v['id'].split('-')[0]}", v["data"])
    for uri, data in list(materias.items())[:40]:
        try:
            m = _materia(baixar_json(uri)["dados"], "Aprovado no plenário da Câmara", data, 2, None)
        except RuntimeError:
            continue
        if m:
            saida[m["id"]] = m
    return list(saida.values())


def coletar(status):
    from senado import medidas, senado
    anterior = ler("atos.json", {}) or {}
    antigos = {a["id"]: a for a in anterior.get("atos", [])}
    for a in antigos.values():
        if a["origem"] == "Congresso":  # nome usado antes de o Senado entrar
            a["origem"] = "Câmara"
    for nome, fn in (("Diário Oficial da União", dou), ("Câmara dos Deputados", camara), ("Senado Federal", senado)):
        try:
            novos = fn()
            antigos.update({a["id"]: a for a in novos})
            status(nome, True, f"{len(novos)} atos com tema econômico")
        except Exception as e:
            status(nome, False, str(e))
    mps = anterior.get("mps", [])
    try:
        mps = medidas()
        status("Senado: medidas provisórias em vigor", True, f"{len(mps)} medidas")
    except Exception as e:
        status("Senado: medidas provisórias em vigor", False, str(e))
    corte = (agora().date() - timedelta(days=45)).isoformat()
    atos = sorted(antigos.values(), key=lambda a: (a["data"], a["relevancia"]), reverse=True)
    # o mesmo ato pode sair em mais de uma edição; leis, MPs, decretos e votações ficam por muito mais tempo que portarias
    unicos = {}
    for a in atos:
        unicos.setdefault(limpo(a["titulo"]) + a["orgao"], a)
    atos = [a for a in unicos.values() if a["relevancia"] >= 2 or a["data"] >= corte]
    if atos:
        gravar("atos.json", {"gerado_em": agora().isoformat(timespec="minutes"), "mps": mps, "atos": atos[:2000]})
