"""Projetos de lei com tema econômico nas assembleias estaduais que publicam dados legíveis por máquina."""
import html, json, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Semaphore
from atos import _curto, classificar, limpo
from comum import UA, agora, baixar, baixar_json, com_prazo, gravar, ler

DIAS = 120
SAPL = {"AC": "sapl.al.ac.leg.br", "AL": "sapl.al.al.leg.br", "PB": "sapl3.al.pb.leg.br", "TO": "sapl.al.to.leg.br"}
PROJETO = re.compile(r"^(projeto de lei|projeto de codigo|proposta de emenda|medida provisoria)")
FORA = re.compile(r"\b(denomina|denominacao|desafetacao|utilidade publica|comenda|medalha|titulo de cidad|(?:dia|semana|mes) (?:estadual|distrital|do|da|de)|calendario oficial|patrimonio cultural|patrimonio imaterial|doacao)\b")


def nome_proprio(t):
    """MARIA DA SILVA,JOSÉ -> Maria da Silva, José"""
    return re.sub(r"(?<=\w )(D[aeo]s?|E)(?= )", lambda m: m[0].lower(), re.sub(r",\s*", ", ", t.title()))


def montar(id_, data, titulo, ementa, situacao, url, autor=None):
    if FORA.search(limpo(ementa)):
        return None
    c = classificar(ementa)
    return c and {"id": id_, "data": data, "titulo": titulo, "resumo": _curto(ementa, 320), "situacao": situacao, "url": url, "autor": autor, "tema": c["tema"], "afeta": c["afeta"]}


def paginas(url, corte, campo, maximo=25):
    """Lê páginas da mais nova para a mais antiga até passar da data de corte."""
    for n in range(1, maximo + 1):
        d = baixar_json(f"{url}&page={n}", tentativas=2, espera=30)
        yield from (r for r in d["results"] if (r.get(campo) or "") >= corte)
        if not d["results"] or not d["pagination"]["next_page"] or (d["results"][-1].get(campo) or "") < corte:
            return


def sapl(sede, corte):
    api = f"https://{sede}/api"
    tipos = {t["id"]: t["descricao"].strip() for t in baixar_json(f"{api}/materia/tipomaterialegislativa/?page_size=100", tentativas=3, espera=30)["results"]}
    normas = {n["materia"]: n["__str__"] for n in paginas(f"{api}/norma/normajuridica/?o=-data&page_size=100", corte, "data") if n.get("materia")}
    lidos, r = 0, []
    for t, nome in tipos.items():
        if not PROJETO.match(limpo(nome)):
            continue
        for m in paginas(f"{api}/materia/materialegislativa/?tipo={t}&o=-data_apresentacao&page_size=100", corte, "data_apresentacao"):
            lidos += 1
            lei = normas.get(m["id"])
            sit = f"Virou {re.sub(r',.*', '', lei).capitalize().replace('ordinaria', 'ordinária')}" if lei else "Em discussão" if m.get("em_tramitacao") else "Tramitação encerrada"
            r.append(montar(m["id"], m["data_apresentacao"], f"{nome.capitalize() if nome.isupper() else nome} {m['numero']}/{m['ano']}", m.get("ementa"), sit, f"https://{sede}/materia/{m['id']}"))
    return lidos, [x for x in r if x]


def distrito_federal(corte):
    lidos, r = 0, []
    for tipo in ("Projeto de Lei", "Projeto de Lei Complementar", "Proposta de Emenda à Lei Orgânica"):
        for n in range(12):
            req = urllib.request.Request(f"https://ple.cl.df.gov.br/pleservico/api/public/proposicao/filter?page={n}&size=50&sort=dataLeitura,DESC",
                                         data=json.dumps({"tipoProposicao": tipo, "dataInicio": corte}).encode(), headers={"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as x:
                c = json.load(x)["content"]
            novos = [p for p in c if (p.get("dataLeitura") or "") >= corte and p["tipoProposicao"] == tipo]
            lidos += len(novos)
            r += [montar(p["id"], p["dataLeitura"], f"{tipo} {p['siglaNumeroAno'].split()[-1]}", p.get("ementa"), (p.get("etapa") or "").split("(")[0].split(",")[0] or None,
                         f"https://ple.cl.df.gov.br/#/proposicao/{p['id']}/consultar", p.get("autoria")) for p in novos]
            if len(novos) < 50:
                break
    return lidos, [x for x in r if x]


def sao_paulo(corte):
    """Serviço de dados que abastece a pesquisa pública do site da Alesp. Tipos: 1 projeto de lei, 2 lei complementar, 5 emenda à Constituição."""
    lidos, r = 0, []
    for n in range(20):
        d = baixar_json(f"https://legis-api-portal-prd.al.sp.gov.br/processo?flPropositura=true&dtInicio={corte}&listaIdTipoProcesso=1&listaIdTipoProcesso=2&listaIdTipoProcesso=5&sort=desc&page={n}&size=100", tentativas=2, espera=40)
        for p in d["content"]:
            if (p.get("dtPublicacao") or "") < corte:
                continue
            lidos += 1
            sit = "Virou lei" if p.get("transformadoNorma") else "Vetado" if p.get("houveVeto") else "Em discussão"
            r.append(montar(p["idProcesso"], p["dtPublicacao"], p["descricao"], p.get("resumo"), sit, f"https://www.al.sp.gov.br/propositura/{p['idProcesso']}", nome_proprio(p.get("autorPrincipal") or "") or None))
        if d["last"]:
            break
    return lidos, [x for x in r if x]


SITUACAO_MG = {"Anexado": "Juntado a outro projeto parecido", "Transformado em norma jurídica": "Virou lei"}


def ler_minas(itens, corte):
    r = []
    for p in itens:
        if (p.get("dataPublicacao") or "") >= corte:
            autor = re.split(r"\s{2,}|\n", (p.get("autor") or "").strip())[0]
            r.append(montar(f"{p['siglaTipoProjeto']}{p['numero']}-{p['ano']}", p["dataPublicacao"], f"{p['tipoProjeto'].capitalize()} {p['numero']}/{p['ano']}", p.get("ementa"), SITUACAO_MG.get(p.get("situacao"), p.get("situacao")),
                            f"https://www.almg.gov.br/projetos-de-lei/{p['siglaTipoProjeto']}/{p['numero']}/{p['ano']}", autor or None))
    return r


def minas_gerais(corte):
    lidos, r = 0, []
    for tipo in ("PL", "PLC", "PEC"):
        for n in range(1, 11):
            d = baixar_json(f"https://dadosabertos.almg.gov.br/api/v2/proposicoes/pesquisa/direcionada?formato=json&tipo={tipo}&ini={corte.replace('-', '')}&fim={agora():%Y%m%d}&tp=100&p={n}", tentativas=2, espera=60)["resultado"]
            itens = d.get("listaItem") or []
            lidos += len(itens)
            r += ler_minas(itens, corte)
            if n * 100 >= d["noOcorrencias"]:
                break
    return lidos, [x for x in r if x]


RIO = "https://alerjln1.alerj.rj.gov.br/scpro2327.nsf/"
LISTAS_RIO = ("6aa55451b1328067832566ec0018d821", "34c4e2da9b17c0d3832566ec0018d830", "18c1dd68f96be3e7832566ec0018d833")  # mensagens do governador, leis complementares, projetos de lei
TIPOS_RIO = {"01": "Proposta de emenda à Constituição", "02": "Projeto de lei complementar", "03": "Projeto de lei"}


def ler_rio(pagina, corte):
    """{número: (data, projeto ou None)} de uma lista da Alerj. O número vem como 2026 03 08684: ano, tipo, sequência."""
    r = {}
    for linha in re.findall(r'<tr valign="top">.*?</tr>', pagina, re.S):
        texto = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in re.findall(r"<td.*?</td>", linha, re.S)]
        elo = re.search(r'href="/scpro2327\.nsf/([^"?]+)\?OpenDocument"', linha)
        if len(texto) < 5 or not elo or not (m := re.search(r"=>\s*(\d{4})(\d\d)(\d{5})", texto[2])) or m[2] not in TIPOS_RIO:
            continue
        mes, dia, ano = texto[3].split("/")
        data = f"{ano}-{mes}-{dia}"
        if data >= corte:
            autor = "Poder Executivo" if texto[4].upper() == "PODER EXECUTIVO" else nome_proprio(texto[4])[:120]
            r["".join(m.groups())] = (data, montar("".join(m.groups()), data, f"{TIPOS_RIO[m[2]]} {int(m[3])}/{m[1]}", texto[2][:m.start()].strip(), None, f"{RIO}{elo[1]}?OpenDocument", autor or None))
    return r


def rio_de_janeiro(corte):
    """A Alerj só entrega a primeira página de cada lista (15 itens); o painel guarda o que já leu e vai somando."""
    antes = (ler("assembleias.json", {}) or {}).get("estados", {}).get("RJ", {})
    vistos = {k: d for k, d in antes.get("vistos", {}).items() if d >= corte}
    projetos = {p["id"]: p for p in antes.get("projetos", []) if p["data"] >= corte}
    for lista in LISTAS_RIO:
        for k, (data, p) in ler_rio(baixar(f"{RIO}{lista}?OpenView", tentativas=2, espera=25, codificacao="cp1252", certificado="alerj-intermediario.pem"), corte).items():
            vistos[k] = data
            projetos.pop(k, None)
            if p:
                projetos[k] = p
    return len(vistos), list(projetos.values()), {"parcial": "O site da assembleia só libera os projetos mais recentes. O painel guarda o que já leu e soma a cada dia; alguns podem faltar.", "vistos": vistos}


def sem_marcas(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


TIPOS_SC = {"PL.": "Projeto de lei", "PLC": "Projeto de lei complementar", "PEC": "Proposta de emenda à Constituição", "MPV": "Medida provisória"}


def ler_santa_catarina(pagina):
    """[(tipo, projeto ou None)] de uma página da consulta do e-Legis."""
    r = []
    for c in pagina.split('<h4 class="card-title">')[1:]:
        elo, tipo, num, ano = re.search(r'href="/proposicoes/(\w+)">\s*([A-Z.]+)/(\d+)/(\d{4})', c).groups()
        campo = lambda n: (lambda m: sem_marcas(m[1]) if m else "")(re.search(rf'{n}</div>\s*<div class="col-lg-10">(.*?)</div>', c, re.S))
        data = "-".join(reversed(campo("Entrada").split("/")))
        r.append((tipo, tipo in TIPOS_SC and montar(f"{tipo}{num}-{ano}", data, f"{TIPOS_SC[tipo]} {int(num)}/{ano}", sem_marcas(re.search(r"<p[^>]*>(.*?)</p>", c, re.S)[1]), campo("Situação atual") or None,
                                                       f"https://portalelegis.alesc.sc.gov.br/proposicoes/{elo}", campo("Autoria")[:120] or None) or None))
    return r


def santa_catarina(corte):
    lidos, r = 0, []
    for n in range(1, 61):
        t = baixar(f"https://portalelegis.alesc.sc.gov.br/proposicoes/processo-legislativo?inicio={corte}&fim={agora().date()}&page={n}", tentativas=2, espera=25)
        itens = [p for tipo, p in ler_santa_catarina(t) if tipo in TIPOS_SC]
        lidos += len(itens)
        r += itens
        fim = re.search(r"Exibindo \d+ - ([\d.]+) de ([\d.]+)", t)
        if not fim or fim[1] == fim[2]:
            break
    return lidos, [x for x in r if x]


SECOES_CE = (("PROPOSTA", "Proposta de emenda à Constituição"), ("COMPLEMENTAR", "Projeto de lei complementar"), ("MENSAGE", "Projeto de lei"), ("DE LEI", "Projeto de lei"))


def ler_ceara(texto, data, sessao):
    """[projeto ou None] do expediente de uma sessão: 'LEITURA DE ... N.º:12/2026 - Autoria do ... - ementa.13/2026 - ...'"""
    r = []
    for secao, corpo in re.findall(r"LEITURA D[EAO]S? ([^:]{3,80}):(.*?)(?=LEITURA D[EAO]S? |$)", texto, re.S):
        tipo = next((t for k, t in SECOES_CE if k in secao), None)
        if not tipo:
            continue
        for num, ano, resto in re.findall(r"(?<!\d)(\d{1,4})/(20\d\d)\s*[-–]\s*Autoria\s+(.*?)(?=(?<!\d)\d{1,4}/20\d\d\s*[-–]\s*Autoria|$)", corpo, re.S):
            autor, _, ementa = re.sub(r"\s+", " ", resto).strip(' "').partition(" - ")
            ementa = re.sub(r"^(?:Projeto de Lei(?: Complementar)? )?oriund[oa] da Mensagem n\.?º ?[\d./]+\s*[-–]\s*", "", ementa, flags=re.I)
            autor = re.sub(r"^d[aeo]s? ", "", autor, flags=re.I)
            mensagem = "MENSAGE" in secao
            r.append(montar(f"{secao[:3]}{'M' if mensagem else ''}{tipo[-4:]}{num}-{ano}", data, f"{tipo} {num}/{ano}" + (" (enviado por mensagem)" if mensagem else ""), ementa, None,
                            f"https://www.al.ce.gov.br/legislativo/expediente-texto/{sessao}", (nome_proprio(autor) if autor.isupper() else autor)[:120] or None))
    return r


def ceara(corte):
    """Lê o expediente de cada sessão uma vez só e guarda; nas coletas seguintes entram apenas as sessões novas."""
    antes = (ler("assembleias.json", {}) or {}).get("estados", {}).get("CE", {})
    sessoes = {k: v for k, v in antes.get("sessoes", {}).items() if v[0] >= corte}
    projetos = {p["id"]: p for p in antes.get("projetos", []) if p["data"] >= corte}
    indice = baixar("https://www.al.ce.gov.br/legislativo/expediente-historico", tentativas=2, espera=25)
    todas = [(k, "-".join(reversed(d.split("/")))) for k, d in re.findall(r'historico-csv/(\d+)" aria-label="[^"]*?(\d\d/\d\d/\d{4})', indice)]
    if not todas:
        raise RuntimeError("lista de sessões vazia")
    comeco = time.monotonic()
    for k, data in todas:
        if data < corte or k in sessoes or time.monotonic() - comeco > 70:
            continue
        try:
            itens = ler_ceara(baixar(f"https://www.al.ce.gov.br/legislativo/expediente-historico-csv/{k}", tentativas=1, espera=20), data, k)
        except RuntimeError:  # o site corta quem pede demais: guarda o que veio e continua na próxima coleta
            break
        sessoes[k] = [data, len(itens)]
        projetos.update((p["id"], p) for p in itens if p)
        time.sleep(2)
    falta = any(d >= corte and k not in sessoes for k, d in todas)
    if not sessoes:
        raise RuntimeError("nenhuma sessão lida")
    return sum(n for _, n in sessoes.values()), list(projetos.values()), {"sessoes": sessoes} | ({"parcial": "O painel ainda está lendo as sessões mais antigas; a lista se completa nos próximos dias."} if falta else {})


TIPOS_PA = {"PROJETO DE LEI ORDINÁRIA": "Projeto de lei", "PROJETO DE LEI COMPLEMENTAR": "Projeto de lei complementar", "PROJETO DE EMENDA CONSTITUCIONAL": "Proposta de emenda à Constituição"}


def ler_para(pagina):
    """(total da pesquisa, itens mostrados, [projetos com tema econômico])"""
    pagina = html.unescape(pagina)
    total = re.search(r"\((\d+) ite", pagina)
    itens = re.findall(r"IdProposicao=(\d+)[^>]*class='card-proposicao'><h3[^>]*>(.*?)</h3><span>([^<]*?) Nº (\d+)/(\d{4}), DE (\d\d)/(\d\d)/(\d{4})</span><p>(.*?)</p>", pagina, re.S)
    r = [montar(f"{tipo[11:].replace(' ', '')[:8]}{num}-{ano}", f"{a}-{m}-{d}", f"{TIPOS_PA[tipo]} {int(num)}/{ano}", sem_marcas(ementa), None,
                f"https://www.alepa.pa.gov.br/Legislativo/DetalhesProposicao?IdProposicao={elo}", nome_proprio(re.sub(r"^DEP\. ", "", sem_marcas(autor)))[:120] or None)
         for elo, autor, tipo, num, ano, d, m, a, ementa in itens if tipo in TIPOS_PA]
    return int(total[1]) if total else len(itens), len(itens), [x for x in r if x]


def para(corte):
    """A pesquisa mostra 10 itens por vez: pede períodos curtos, guarda os já lidos e relê só os das últimas duas semanas."""
    antes = (ler("assembleias.json", {}) or {}).get("estados", {}).get("PA", {})
    projetos = {p["id"]: p for p in antes.get("projetos", []) if p["data"] >= corte}
    hoje, dia, comeco = agora().date(), timedelta(days=1), time.monotonic()
    limite = date.fromisoformat(corte)
    lidas = {k: v for k, v in antes.get("periodos", {}).items() if k[2:12] >= str(limite - 5 * dia)}
    base = date(2026, 1, 1)
    fila, d = [("4", limite, hoje), ("2", limite, hoje)], base + (hoje - base).days // 5 * 5 * dia
    while d + 4 * dia >= limite:
        if d + 4 * dia >= hoje - 14 * dia or lidas.get(f"3 {d}", -1) < 0:
            fila.append(("3", d, d + 4 * dia))
        d -= 5 * dia
    fila.sort(key=lambda x: x[0] != "3" or lidas.get(f"3 {x[1]}", -1) >= 0)  # primeiro o que ainda falta ler
    completas = True

    vaga = Semaphore(4)

    def baixar_lista(tipo, i, f, numero=""):
        with vaga:
            if time.monotonic() - comeco > 62:
                raise RuntimeError("fica para a próxima coleta")
            return baixar("https://www.alepa.pa.gov.br/Legislativo/Proposicoes", urllib.parse.urlencode({"ComboBoxTipoProposicao": tipo, "DataInicio": f"{i:%d/%m/%Y}", "DataFim": f"{f:%d/%m/%Y}", "Numero": numero}).encode(), tentativas=1, espera=30)

    def pesquisar(tipo, i, f):
        """(quantos projetos, projetos econômicos, {número: dia} dos que o site não mostrou)"""
        t = baixar_lista(tipo, i, f)
        total, vistos, itens = ler_para(t)
        if total <= vistos:
            return total, itens, {}
        if i < f:  # não coube: divide o período em dois
            meio = i + (f - i) // 2
            with ThreadPoolExecutor(2) as metades:
                a, b = metades.map(lambda x: pesquisar(tipo, *x), ((i, meio), (meio + dia, f)))
            if a[0] + b[0] < total:
                raise RuntimeError("o site respondeu incompleto")
            return a[0] + b[0], a[1] + b[1], a[2] | b[2]
        menor = min(int(n) for n in re.findall(r" Nº (\d+)/\d{4}, DE", html.unescape(t)))
        return total, itens, {str(n): str(i) for n in range(menor - 1, menor - 1 - (total - vistos), -1)}

    def tentar(fn, *x):
        try:
            return x, fn(*x)
        except (RuntimeError, OSError):
            return x, None

    faltam = {n: d for n, d in antes.get("faltam", {}).items() if d >= corte}
    avulsos = {n: d for n, d in antes.get("avulsos", {}).items() if d >= corte}
    with ThreadPoolExecutor(4) as grupo:
        for (tipo, i, f), r in grupo.map(lambda x: tentar(pesquisar, *x), fila):
            if not r:
                completas = False
                continue
            total, itens, fora = r
            # o site às vezes responde "nenhuma" por engano: vazio só vale na segunda vez (-1 = a confirmar) e a conta nunca diminui
            k = f"{tipo} {i if tipo == '3' else hoje}"
            lidas[k] = max(total or (0 if k in lidas else -1), lidas.get(k, -1))
            projetos.update((p["id"], p) for p in itens if p["data"] >= corte)
            faltam.update((n, d) for n, d in fora.items() if n not in avulsos)
        # dias com mais de 10 projetos: busca pelo número os que o site não mostrou
        for (n, d), r in grupo.map(lambda x: tentar(lambda n, d: ler_para(baixar_lista("3", date.fromisoformat(d), date.fromisoformat(d), n)), *x), list(faltam.items())):
            if r and r[1]:
                avulsos[n] = faltam.pop(n)
                projetos.update((p["id"], p) for p in r[2])
    lidas = {k: v for k, v in lidas.items() if k[0] == "3" or k == max(x for x in lidas if x[0] == k[0])}
    if not lidas:
        raise RuntimeError("nenhum período lido")
    aviso = {} if completas and not faltam else {"parcial": "O painel ainda está lendo os projetos mais antigos; a lista se completa nos próximos dias."}
    return sum(max(0, v) for v in lidas.values()) - len(faltam), list(projetos.values()), {"periodos": lidas, "faltam": faltam, "avulsos": avulsos} | aviso


TIPOS_AP = {"1": "Projeto de lei", "2": "Projeto de lei complementar", "4": "Proposta de emenda à Constituição"}


def ler_amapa(pagina, tipo):
    """(total da pesquisa, itens mostrados, [projetos com tema econômico])"""
    total = re.search(r"<strong>(\d+)</strong> proposi", pagina)
    itens = re.findall(r"<td>(\d\d)/(\d\d)/(\d{4})</td>\s*<td>[^<]*nº ([\w/-]+)\s*</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>\s*<a href=\"(https://elegis\.al\.ap\.leg\.br/portal/proposicao/\d+)\"", html.unescape(pagina), re.S)
    r = [montar(f"{tipo}-{num}", f"{a}-{m}-{d}", f"{TIPOS_AP[tipo]} {num}", sem_marcas(ementa), None, elo, (nome_proprio(sem_marcas(autor)) if autor.isupper() else sem_marcas(autor))[:120] or None) for d, m, a, num, autor, ementa, elo in itens]
    return int(total[1]) if total else None, len(itens), [x for x in r if x]


def amapa(corte):
    lidos, r = 0, []
    for tipo in TIPOS_AP:
        vistos = 0
        for n in range(1, 11):
            total, itens, projetos = ler_amapa(baixar(f"https://elegis.al.ap.leg.br/portal/proposicoes?tipo_proposicao={tipo}&data_inicio={corte}&data_fim={agora().date()}&page={n}", tentativas=2, espera=25), tipo)
            if total is None:
                raise RuntimeError("a página mudou de formato")
            vistos += itens
            r += projetos
            if vistos >= total or not itens:
                break
        if vistos < total:
            raise RuntimeError(f"só {vistos} de {total} projetos lidos")
        lidos += vistos
    return lidos, r


TIPOS_RN = {1: "Projeto de lei", 2: "Projeto de lei complementar", 7: "Proposta de emenda à Constituição"}


def rio_grande_do_norte(corte):
    lidos, r = 0, []
    for tipo, nome in TIPOS_RN.items():
        for n in range(20):
            d = baixar_json(f"https://api-transparencialegislativa.al.rn.leg.br/elegis-api-transp-legislativa/processo?pagina={n}&tamanhoPagina=50&tipoPropositura={tipo}&dataInicio={corte}", tentativas=2, espera=30)
            for x in d["dados"]:
                p, lei = x["propositura"], x.get("informacaoLei")
                autor = re.sub(r"^DEP\. ", "", (x.get("iniciativa") or {}).get("descricao") or "")
                r.append(montar(f"{p['tipo']['sigla']}{p['numero']}-{p['ano']}", x["dataEntrada"][:10], f"{nome} {p['numero']}/{p['ano']}", re.sub(r"\s+", " ", x["ementa"] or ""),
                                f"Virou lei: {lei}" if lei else None, f"https://transparencialegislativa.al.rn.leg.br/projeto/{x['id']}", nome_proprio(autor)[:120] or None))
            lidos += len(d["dados"])
            if len(d["dados"]) < 50:
                break
    return lidos, [x for x in r if x]


def pernambuco(corte):
    lidos, r = 0, []
    for p in ET.fromstring(baixar(f"https://dadosabertos.alepe.pe.gov.br/api/v1/proposicoes/projetos/?ano={agora().year}", tentativas=2, espera=25).encode()):
        a = p.attrib
        data = "-".join(reversed(a.get("dataPublicacao", "").split("/")))
        if data < corte or not PROJETO.match(limpo(a["tipo"])):
            continue
        lidos += 1
        r.append(montar(int(a["docid"]), data, f"{a['tipo'].capitalize()} {a['numero']}/{a['ano']}", a["ementa"], None,
                        f"https://www.alepe.pe.gov.br/proposicao-texto-completo/?docid={a['docid']}&tipoprop=p", ", ".join(x.get("nome") for x in p.iter("autor"))[:120] or None))
    return lidos, [x for x in r if x]


PRAZO = 100  # segundos para todas as assembleias
FONTES = {**{uf: (lambda c, s=s: sapl(s, c)) for uf, s in SAPL.items()}, "DF": distrito_federal, "MG": minas_gerais, "CE": ceara, "AP": amapa, "PA": para, "RN": rio_grande_do_norte, "RJ": rio_de_janeiro, "SC": santa_catarina, "SP": sao_paulo, "PE": pernambuco}


def coletar(status):
    corte = (agora().date() - timedelta(days=DIAS)).isoformat()
    estados, falhas = (ler("assembleias.json", {}) or {}).get("estados", {}), []

    def uma(uf):
        try:
            lidos, p, *extra = FONTES[uf](corte)
            if not lidos:
                raise RuntimeError("nenhum projeto lido")
            return {"lido_em": agora().date().isoformat(), "lidos": lidos, "projetos": sorted(p, key=lambda x: (x["data"], x["id"]), reverse=True), **(extra[0] if extra else {})}, None
        except Exception as e:
            return None, f"{uf}: {e}"

    prontos = com_prazo(uma, FONTES, PRAZO)
    for uf in FONTES:
        d, erro = prontos.get(uf, (None, f"{uf}: passou do prazo de {PRAZO} s"))
        if d:
            estados[uf] = d
        else:
            falhas.append(erro)
    gravar("assembleias.json", {"gerado_em": agora().isoformat(timespec="minutes"), "dias": DIAS, "estados": dict(sorted(estados.items()))})
    status("Assembleias estaduais", len(falhas) < len(FONTES), f"{len(FONTES) - len(falhas)} de {len(FONTES)} lidas" + (f". {'; '.join(falhas)}" if falhas else ""))
