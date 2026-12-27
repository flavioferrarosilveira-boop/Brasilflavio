"""Pobreza, fome e desigualdade por estado (IBGE, PNAD Contínua). Pesquisas anuais."""
from comum import agora, gravar, numero

URL = "https://servicodados.ibge.gov.br/api/v3/agregados/{t}/periodos/{p}/variaveis/{v}?localidades={l}"
LOCAIS = "N1[all]|N3[all]"
GRAVE, QUALQUER = "109102", "109099"  # insegurança alimentar grave; qualquer grau
MEDIDAS = {"pobreza": (5877, 9948, "", "pobreza nacional"), "extrema": (5817, 9617, "", "pobreza internacional"), "gini": (7435, 10681, "", "Gini"),
           "fome": (9552, 10117, f"&classificacao=1[6795]|12404[{GRAVE}]", "moradores"),
           "inseguranca": (9552, 10117, f"&classificacao=1[6795]|12404[{QUALQUER}]", "moradores")}


def por_local(d, contem):
    """{código do IBGE do lugar: {ano: número}}, sem os anos vazios. O Brasil tem código 1."""
    if not d or contem.lower() not in d[0]["variavel"].lower():
        raise RuntimeError(f"resposta inesperada para {contem}")
    return {s["localidade"]["id"]: {a: numero(v) for a, v in s["serie"].items() if numero(v) is not None} for s in d[0]["resultados"][0]["series"]}


def por_categoria(d):
    """{categoria: {ano: número}} para o Brasil."""
    return {next(iter(r["classificacoes"][0]["categoria"].values())): {a: numero(v) for a, v in r["series"][0]["serie"].items() if numero(v) is not None}
            for r in d[0]["resultados"]}


def coletar(ufs, baixar, status):
    """ufs: {código do IBGE: sigla}"""
    m = {}
    for k, (t, v, c, contem) in MEDIDAS.items():
        m[k] = por_local(baixar(URL.format(t=t, p="all", v=v, l=LOCAIS) + c), contem)
        if sum(1 for c in ufs if m[k].get(c)) < 27 or not m[k].get("1"):
            raise RuntimeError(f"{k}: faltam estados")
    br = lambda t, v, c, p="all": por_categoria(baixar(URL.format(t=t, p=p, v=v, l="N1[all]") + c))
    idade = {k: next(iter(s.values())) for k, s in br(6826, 9948, "&classificacao=58[all]", "-1").items() if s and k != "Total"}
    historico = br(6665, 2133, f"&classificacao=12404[{GRAVE},{QUALQUER}]")
    bolsa = next(iter(br(7449, 10790, "&classificacao=1032[49236]", -2).values()))
    gravar("pobreza.json", {"gerado_em": agora().isoformat(timespec="minutes"), "brasil": {k: x["1"] for k, x in m.items()},
                            "estados": {s: {k: x[c] for k, x in m.items()} for c, s in sorted(ufs.items())}, "idade": idade,
                            "fome_brasil": {("grave" if "grave" in k else "qualquer"): s for k, s in historico.items()}, "bolsa_familia": bolsa})
    status("IBGE: pobreza e fome", True, f"pobreza até {max(m['pobreza']['1'])}, fome até {max(m['fome']['1'])}")
