"""Municípios: PIB, população, salário e empresas (IBGE) e exportação e importação do ano (MDIC) dos 5.570 municípios."""
import re
import time
import unicodedata
from datetime import date
from comum import agora, baixar_json, gravar, ler, numero

IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados/"
PER_CAPITA = "https://servicodados.ibge.gov.br/api/v1/pesquisas/38/periodos/{}/indicadores/47001/resultados/N6"
MDIC = "https://api-comexstat.mdic.gov.br/cities"
SETORES = [513, 517, 6575, 525]  # agropecuária, indústria, serviços, governo
CAMPOS = ["id", "nome", "uf", "pop", "pib", "pib_1", "pib_5", "per_capita", "agro", "industria", "servicos", "governo", "salario", "empregos", "empregos_1", "exp", "exp_1", "imp", "imp_1"]
# o MDIC escreve alguns nomes de outro jeito
OUTRO_NOME = {"embu - sp": "embu das artes - sp", "piçarras - sc": "balneario piçarras - sc", "santana do livramento - rs": "sant'ana do livramento - rs", "açu - rn": "assu - rn",
              "parati - rj": "paraty - rj", "belem de sao francisco - pe": "belem do sao francisco - pe", "lagoa do itaenga - pe": "lagoa de itaenga - pe", "restinga seca - rs": "restinga seca - rs",
              "governador edison lobao - ma": "governador edison lobao - ma", "santa isabel do para - pa": "santa izabel do para - pa", "santa teresinha - ba": "santa terezinha - ba",
              "sao thome das letras - mg": "sao tome das letras - mg", "brasopolis - mg": "brazopolis - mg", "serido - pb": "sao vicente do serido - pb", "eldorado dos carajas - pa": "eldorado do carajas - pa",
              "ares - rn": "arez - rn", "amambai - ms": "amambai - ms"}


def chave(n):
    t = "".join(c for c in unicodedata.normalize("NFD", n.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z]", "", t)


ALIAS = {chave(a): chave(b) for a, b in OUTRO_NOME.items()}


def comex(fluxo, ano, mes):
    corpo = {"flow": fluxo, "monthDetail": False, "period": {"from": f"{ano}-01", "to": f"{ano}-{mes:02}"}, "filters": [], "details": ["city", "state"], "metrics": ["metricFOB"]}
    return {x["noMunMinsgUf"]: int(float(x["metricFOB"])) for x in baixar_json(MDIC, corpo, espera=60)["data"]["list"]}


def casar(valores, ids):
    """{id do IBGE: valor} a partir dos nomes do MDIC, e a parte do valor que ficou sem município."""
    r, fora = {}, {}
    for n, v in valores.items():
        k = chave(n)
        i = ids.get(k) or ids.get(ALIAS.get(k))
        if i:
            r[i] = r.get(i, 0) + v
        else:
            fora[n] = v
    return r, fora


def coletar(baixar_ibge, status):
    r = ler("municipios.json") or {}
    f = baixar_json(MDIC + "/dates/updated")["data"]
    ate = f"{f['year']}-{int(f['monthNumber']):02}"
    novo = r.get("dia") and (agora().date() - date.fromisoformat(r["dia"])).days < 10
    if novo and r.get("comex_ate") == ate:  # dados anuais e mensais: não refaz todo dia
        return status("IBGE e MDIC: municípios", True, f"PIB de {r['ano_pib']}, comércio até {ate}")

    def tab(t, per, var, cls=""):
        u = f"{IBGE}{t}/periodos/{per}/variaveis/{'|'.join(map(str, var))}?localidades=N6[all]{cls}"
        return {int(v["id"]): {x["localidade"]["id"]: (x["localidade"]["nome"], {a: numero(n) for a, n in x["serie"].items()}) for x in v["resultados"][0]["series"]} for v in baixar_ibge(u)}

    pib = tab(5938, "-6", [37])[37]
    ano = max(next(iter(pib.values()))[1])
    y = lambda n: str(int(ano) - n)
    # a divisão por setor sai depois do PIB total: usa o último ano que já tem número
    sp = baixar_ibge(f"{IBGE}5938/periodos/all/variaveis/517?localidades=N6[3550308]")[0]["resultados"][0]["series"][0]["serie"]
    ano_setor = max(k for k, v in sp.items() if numero(v) is not None)
    va = tab(5938, ano_setor, SETORES)
    pop = tab(6579, "-1", [9324])[9324]
    emp = tab(9509, "-2", [708, 10143])
    pc = {x["localidade"]: numero(x["res"][ano]) for x in baixar_ibge(PER_CAPITA.format(ano))[0]["res"]}
    if len(pib) < 5565 or len(pc) < 5565:
        raise RuntimeError("faltam municípios na resposta do IBGE")
    ids = {chave(n): i for i, (n, _) in pib.items()}
    com, perda = {}, 0
    a, m = int(ate[:4]), int(ate[5:])
    for fl in ("export", "import"):
        for q in (a, a - 1):
            v = comex(fl, q, m)
            com[fl, q], fora = casar(v, ids)
            perda = max(perda, sum(x for n, x in fora.items() if not re.search(r"- (ND|EX)$", n)) / sum(v.values()))
            time.sleep(1)
    if sum(1 for i in pib if va[517].get(i, ("", {}))[1].get(ano_setor) is None) > 20:
        raise RuntimeError("faltam os setores dos municípios")
    if perda > .01:
        raise RuntimeError(f"{perda:.1%} do comércio ficou sem município")
    ae = sorted(next(iter(emp[708].values()))[1])
    lista = []
    for i, (n, s) in pib.items():
        nome, uf = n.rsplit(" - ", 1)
        mi = lambda v: None if v is None else round(v / 1000, 1)
        e, w = emp[708].get(i, ("", {}))[1], emp[10143].get(i, ("", {}))[1]
        lista.append([int(i), nome, uf, next(iter(pop[i][1].values())) if i in pop else None, mi(s[ano]), mi(s.get(y(1))), mi(s.get(y(5))), round(pc[i[:6]]) if pc.get(i[:6]) else None,
                      *[mi(va[k][i][1][ano_setor]) for k in SETORES], round(w[ae[-1]]) if w.get(ae[-1]) else None, e.get(ae[-1]), e.get(ae[0]),
                      *[round(com[fl, q].get(i, 0) / 1e6, 2) for fl in ("export", "import") for q in (a, a - 1)]])
    r = {"dia": agora().date().isoformat(), "ano_pib": int(ano), "ano_setor": int(ano_setor), "ano_pop": int(max(next(iter(pop.values()))[1])), "ano_emprego": int(ae[-1]), "comex_ate": ate, "campos": CAMPOS, "lista": lista}
    gravar("municipios.json", r)
    status("IBGE e MDIC: municípios", True, f"PIB de {ano}, comércio até {ate}, {len(lista)} municípios")
