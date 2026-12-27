"""Senado Federal e Congresso (dados abertos): o que foi decidido, com placar, e as medidas provisórias em vigor."""
import os, re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from atos import _curto, classificar, limpo
from comum import agora, baixar_json

API = "https://legis.senado.leg.br/dadosabertos"
PAGINA = "https://www25.senado.leg.br/web/atividade/materias/-/materia/"
SIGLAS = {"PL", "PLP", "PEC", "MPV", "PLN", "PDL", "PRS", "PLS", "PLC"}
DECISOES = {"APROVADA_NO_PLENARIO": ("Aprovado no plenário", 2), "APROVADO_NA_INTEGRA": ("Aprovado no plenário", 2), "APROVADO_PLV": ("Aprovado com mudanças", 2),
            "APROVADA_PARCIALMENTE": ("Aprovado em parte", 2), "REJEITADO_PLENARIO": ("Rejeitado no plenário", 2), "PERDA_EFICACIA": ("Perdeu a validade", 2),
            "APROVADA_EM_COMISSAO_TERMINATIVA": ("Aprovado em comissão, sem precisar do plenário", 1)}
FORA = re.compile(r"\b(denomina|dia nacional|semana nacional|mes nacional|capital nacional|livro dos herois|confere o titulo|radiodifusao)\b")
PRINCIPAL = re.compile(r"votacao nominal (?:d[ao] (?:projeto|proposta|medida|substitutivo)|da emenda .*\(substitutivo\))")


def situacao(p):
    if p.get("normaGerada"):
        return "Virou " + ("o " if p["normaGerada"].startswith("Decreto") else "a ") + p["normaGerada"]
    s = p.get("situacaoAtual") or ""
    for trecho, frase in (("SANÇÃO", "Foi para a sanção do presidente"), ("CÂMARA DOS DEPUTADOS", "Foi para a Câmara"), ("PROMULGA", "Vai ser promulgado"), ("VETO", "Vetado, à espera do Congresso")):
        if trecho in s:
            return frase
    return {"SEM EFICÁCIA": None, "APROVADA": "Aprovado, à espera do próximo passo"}.get(s, s.capitalize() or None)


def placares(votacoes):
    """{código da matéria: (sim, não)} da última votação do texto principal, sem requerimentos nem emendas avulsas."""
    r = {}
    for v in sorted(votacoes, key=lambda v: (v["dataSessao"], v.get("sequencialSessao") or 0)):
        votos = [x.get("siglaVotoParlamentar") for x in v.get("votos") or []]
        if PRINCIPAL.match(limpo(v.get("descricaoVotacao"))) and votos.count("Sim") + votos.count("Não"):
            r[v["codigoMateria"]] = (votos.count("Sim"), votos.count("Não"))
    return r


def materia(p, placar):
    sigla = p["identificacao"].split()[0]
    d = DECISOES.get(p.get("siglaTipoDeliberacao"))
    if sigla not in SIGLAS or not d or not p.get("dataDeliberacao") or FORA.search(limpo(p.get("ementa"))):
        return None
    c = classificar(f"{p.get('ementa')} {p.get('apelido') or ''}")
    if not c:
        return None
    rotina = re.match(r"abre (?:ao|aos) orcamento|autoriza .*operacao de credito", limpo(p["ementa"]))  # remanejamentos e empréstimos de estados e cidades
    conjunta = sigla in ("PLN", "MPV")
    a = {"id": f"sen-{p['id']}", "data": p["dataDeliberacao"], "origem": "Senado", "tipo": d[0], "titulo": p["identificacao"], "resumo": _curto(p.get("ementa")),
         "orgao": "Congresso Nacional" if conjunta else "Senado Federal", "situacao": situacao(p), "url": f"{PAGINA}{p['codigoMateria']}", "relevancia": 1 if rotina else d[1], **c}
    if p.get("apelido"):
        a["apelido"] = _curto(p["apelido"], 140)
    if p["codigoMateria"] in placar and d[1] == 2:
        a["placar"] = list(placar[p["codigoMateria"]])
    return a


def senado():
    hoje = agora().date()
    dias, saida, lidos = int(os.environ.get("SENADO_DIAS", 60)), {}, 0  # SENADO_DIAS=360 recupera o ano
    ini = hoje - timedelta(days=dias)
    while ini <= hoje:
        fim = min(ini + timedelta(days=60), hoje)
        placar = placares(baixar_json(f"{API}/votacao?dataInicio={ini}&dataFim={fim}"))
        ps = baixar_json(f"{API}/processo?dataInicioDeliberacao={ini}&dataFimDeliberacao={fim}")
        lidos += len(ps)
        saida |= {a["id"]: a for p in ps if (a := materia(p, placar))}
        ini = fim + timedelta(days=1)
    if not lidos and hoje.month not in (1, 2, 7, 8):  # no recesso pode não haver decisão
        raise RuntimeError("nenhuma decisão lida")
    return list(saida.values())


def prazo(d):
    """Último dia para o Congresso votar a medida, já descontado o recesso, e se o prazo já foi prorrogado."""
    itens = [i for i in d.get("itensCalendario") or [] if i.get("papelItem") == "PRAZO_ESPERADO" and i.get("fim") and "Delibera" in (i.get("descricaoItem") or "")]
    ult = max(itens, key=lambda i: i["fim"], default=None)
    return (ult["fim"][:10], len(itens) > 1 or ult.get("prazoProrrogado") == "Sim") if ult else (None, False)


def medidas():
    """Medidas provisórias que já valem e ainda dependem do Congresso. As anteriores a 2002 valem sem prazo e ficam fora."""
    corte = (agora().date() - timedelta(days=300)).isoformat()
    lista = [p for p in baixar_json(f"{API}/processo?sigla=MPV&tramitando=S") if p["dataApresentacao"] >= corte]

    def uma(p):
        fim, prorrogada = prazo(baixar_json(f"{API}/processo/{p['id']}"))
        c = classificar(f"{p.get('ementa')} {p.get('apelido') or ''}")
        return {"titulo": p["identificacao"], "apelido": _curto(p.get("apelido"), 140) or None, "resumo": _curto(p.get("ementa"), 260), "data": p["dataApresentacao"],
                "situacao": (p.get("situacaoAtual") or "").capitalize() or None, "prazo": fim, "prorrogada": prorrogada, "tema": c and c["tema"], "url": f"{PAGINA}{p['codigoMateria']}"}

    with ThreadPoolExecutor(4) as ex:
        return sorted(ex.map(uma, lista), key=lambda m: (m["prazo"] or "9", m["data"]))
