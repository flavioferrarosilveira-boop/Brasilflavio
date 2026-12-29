"""Projetos de lei com tema econômico nas assembleias estaduais que publicam dados legíveis por máquina."""
import html, json, re, urllib.request
import xml.etree.ElementTree as ET
from datetime import timedelta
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
    return len(vistos), list(projetos.values()), {"parcial": True, "vistos": vistos}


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
FONTES = {**{uf: (lambda c, s=s: sapl(s, c)) for uf, s in SAPL.items()}, "DF": distrito_federal, "MG": minas_gerais, "RJ": rio_de_janeiro, "SP": sao_paulo, "PE": pernambuco}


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
