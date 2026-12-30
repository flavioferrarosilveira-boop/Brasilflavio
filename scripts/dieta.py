"""Custo de uma alimentação saudável em cada país, já com a paridade do poder de compra (Banco Mundial e FAO) → data/dieta.json."""
from comum import agora, baixar_json, gravar, ler

SERIES = {"ppc": "CoHD_PPP", "local": "CoHD_LCU", "sem": "CoHD_headcount", "sem_n": "CoHD_unafford_n", "renda": "NY.GNP.PCAP.PP.CD",
          "graos": "CoHD_ss_PPP", "animal": "CoHD_asf_PPP", "feijao": "CoHD_lns_PPP", "verduras": "CoHD_v_PPP", "frutas": "CoHD_f_PPP", "oleos": "CoHD_of_PPP"}
AMERICA_DO_SUL = ["ARG", "BOL", "BRA", "CHL", "COL", "ECU", "GUY", "PRY", "PER", "SUR", "URY", "VEN"]


def ler_series(lista):
    """{série: {país: {ano: valor}}} a partir da resposta do Banco Mundial."""
    nome, r = {c: k for k, c in SERIES.items()}, {k: {} for k in SERIES}
    for x in lista:
        v = {q["concept"]: q["id"] for q in x["variable"]}
        if x["value"] is not None:
            r[nome[v["Series"]]].setdefault(v["Country"].replace("WLD", "MUNDO"), {})[v["Time"].removeprefix("YR")] = round(x["value"], 4)
    return r


def conferir(r):
    ano = max(r["ppc"]["BRA"])
    if len([p for p in r["ppc"].values() if ano in p]) < 25 or not all(0.5 < v < 25 for p in r["ppc"].values() for v in p.values()) or not all(0 <= v <= 100 for p in r["sem"].values() for v in p.values()):
        raise RuntimeError("tabela do custo da alimentação incompleta ou fora do possível")
    return int(ano)


def coletar(quais, status):
    r, mes = ler("dieta.json") or {}, f"{agora():%Y-%m}"
    try:
        if r.get("lido") != mes or not set(quais) <= set(r["quais"]):  # sai uma vez por ano
            lista = []
            for c in SERIES.values():
                d = baixar_json(f"https://api.worldbank.org/v2/sources/88/country/{';'.join([*quais, 'WLD'])}/series/{c}/data?format=json&per_page=5000")
                if int(d["pages"]) != 1:
                    raise RuntimeError("a resposta veio em mais de uma página")
                lista += d["source"]["data"]
            s = ler_series(lista)
            r = {"ano": conferir(s), "lido": mes, "quais": quais, "sul": AMERICA_DO_SUL, "series": s}
            gravar("dieta.json", r)
        status("Banco Mundial e FAO: custo da alimentação saudável", True, f"{len(r['series']['ppc']) - 1} países, até {r['ano']}")
    except Exception as e:  # noqa: BLE001
        status("Banco Mundial e FAO: custo da alimentação saudável", False, str(e) or repr(e))
