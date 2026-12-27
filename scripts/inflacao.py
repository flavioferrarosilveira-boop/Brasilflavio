"""Inflação (IPCA) por grupo, por produto e por região, tabela 7060 do IBGE."""
from comum import agora, gravar, numero

URL = "https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/{p}/variaveis/{v}?localidades={l}&classificacao=315[{c}]"
GERAL, CASA = "7169", "7171"  # índice geral; alimentação no domicílio
GRUPOS = {"7170": "Alimentação e bebidas", "7445": "Habitação", "7486": "Artigos de casa", "7558": "Roupas e calçados", "7625": "Transportes",
          "7660": "Saúde e higiene", "7712": "Despesas pessoais", "7766": "Educação", "7786": "Comunicação"}
MES, DOZE, PESO = "63", "2265", "66"


def ler_resposta(d):
    """{variável: {categoria: (nome, {local: {período: número}})}}"""
    saida = {}
    for v in d:
        for r in v["resultados"]:
            cid, nome = next(iter(r["classificacoes"][0]["categoria"].items()))
            saida.setdefault(v["id"], {})[cid] = (nome, {s["localidade"]["nome"]: {p: numero(x) for p, x in s["serie"].items()} for s in r["series"]})
    return saida


def contribuicoes(mes, peso, geral):
    """Pontos percentuais que cada grupo somou à inflação do período. mes e peso: {grupo: {mês: número}}; geral: {mês: variação}."""
    total, nivel = dict.fromkeys(mes, 0.0), 1.0
    for p in sorted(geral):
        for g in mes:
            total[g] += nivel * (peso[g][p] or 0) * (mes[g][p] or 0) / 100
        nivel *= 1 + geral[p] / 100
    return {g: round(v, 3) for g, v in total.items()}, round((nivel - 1) * 100, 2)


def coletar(baixar_ibge, status):
    ids = ",".join([GERAL, *GRUPOS])
    br = lambda serie: next(iter(serie[1].values()))
    g = ler_resposta(baixar_ibge(URL.format(p=-37, v=f"{MES}|{DOZE}|{PESO}", l="N1[all]", c=ids)))
    doze = {c: br(x) for c, x in g[DOZE].items()}
    p = max(doze[GERAL])
    ultimos = sorted(doze[GERAL])[-12:]
    corta = lambda v, c: {m: br(g[v][c])[m] for m in ultimos}
    contrib, total = contribuicoes({c: corta(MES, c) for c in GRUPOS}, {c: corta(PESO, c) for c in GRUPOS}, corta(MES, GERAL))
    if abs(sum(contrib.values()) - doze[GERAL][p]) > .12 or abs(total - doze[GERAL][p]) > .06:
        raise RuntimeError(f"a soma dos grupos ({sum(contrib.values()):.2f}) não bate com o IPCA ({doze[GERAL][p]})")
    antes = f"{int(p[:4]) - 1}{p[4:]}"
    item = lambda c, nome: {"nome": nome, "mes": br(g[MES][c])[p], "ano": doze[c][p], "ano_ant": doze[c].get(antes), "peso": br(g[PESO][c])[p],
                            "contrib": contrib.get(c), "serie": doze[c]}
    produtos = []
    t = ler_resposta(baixar_ibge(URL.format(p=p, v=f"{MES}|{DOZE}|{PESO}", l="N1[all]", c="all")))
    for c, x in t[DOZE].items():
        cod, _, nome = x[0].partition(".")
        if len(cod) == 7 and br(x)[p] is not None:  # sete algarismos: produto; menos que isso: grupo
            produtos.append([nome, list(GRUPOS.values())[int(cod[0]) - 1], br(t[MES][c])[p], br(x)[p], br(t[PESO][c])[p]])
    r = ler_resposta(baixar_ibge(URL.format(p=p, v=DOZE, l="N7[all]|N6[all]", c=f"{GERAL},{CASA}")))[DOZE]
    regioes = [[n, s[p], r[CASA][1].get(n, {}).get(p)] for n, s in r[GERAL][1].items() if s[p] is not None]
    gravar("inflacao.json", {"gerado_em": agora().isoformat(timespec="minutes"), "periodo": p, "geral": item(GERAL, "Inflação geral"), "casa": br(t[DOZE][CASA])[p],
                             "grupos": sorted((item(c, n) for c, n in GRUPOS.items()), key=lambda i: -i["contrib"]),
                             "produtos": sorted(produtos, key=lambda x: x[0]), "regioes": sorted(regioes, key=lambda x: -x[1])})
    status("IBGE: inflação por grupo e produto", True, f"até {p}, {len(produtos)} produtos, {len(regioes)} regiões")
