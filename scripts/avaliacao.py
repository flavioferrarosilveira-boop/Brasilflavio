"""Compara cada indicador com o ano anterior e resume a direção da economia.

Regra única e transparente: nada aqui é opinião; cada sinal sai da comparação
do dado mais recente com o mesmo período do ano anterior.
"""


def _mes(d):
    return int(d[5:7])


def _ano(d):
    return int(d[:4])


def deflacionar(pontos, ipca_mensal):
    """Traz valores nominais em R$ a preços do último mês com IPCA disponível."""
    fator, acum = {}, 1.0
    for d, v in reversed(ipca_mensal):
        fator[d[:7]] = acum
        acum *= 1 + v / 100
    if not fator:
        return []
    ultimo = max(fator)
    return [[d, v * fator.get(d[:7], 1.0 if d[:7] > ultimo else None)]
            for d, v in pontos if d[:7] in fator or d[:7] > ultimo]


def comparar(serie):
    """Devolve {atual, anterior, variacao, ...} conforme o tipo da série, ou None."""
    pts = serie.get("reais") or serie["pontos"]
    if not pts:
        return None
    dmax, vmax = pts[-1]
    ano, mes = _ano(dmax), _mes(dmax)
    if serie["tipo"] in ("soma", "indice"):
        at = {_mes(d): v for d, v in pts if _ano(d) == ano}
        an = {_mes(d): v for d, v in pts if _ano(d) == ano - 1}
        meses = [m for m in at if m in an]
        if not meses or len(meses) != len(at):
            return None
        a, b = sum(at.values()), sum(an[m] for m in meses)
        cheio = sum(an.values()) if len(an) == 12 else None
        if serie["tipo"] == "indice":
            a, b = a / len(meses), b / len(meses)
            cheio = cheio / 12 if cheio is not None else None
        ini, fim = min(at), max(at)
        r = {"atual": a, "anterior": b, "ano_anterior_cheio": cheio,
             "modo": "acumulado" if serie["tipo"] == "soma" else "media", "meses": [ini, fim]}
    else:
        alvo = f"{ano - 1}{dmax[4:]}"
        antes = [p for p in pts if p[0] <= alvo]
        if not antes or antes[-1][0][:4] != str(ano - 1):
            return None
        r = {"atual": vmax, "anterior": antes[-1][1], "modo": "ponto", "data_anterior": antes[-1][0]}
    r.update(ano=ano, data=dmax)
    dif = r["atual"] - r["anterior"]
    if serie["tipo"] == "taxa":
        r["variacao"], r["unidade_variacao"] = dif, "p.p."
    else:
        if not r["anterior"]:
            return None
        r["variacao"], r["unidade_variacao"] = dif / abs(r["anterior"]) * 100, "%"
    lim = serie.get("limiar", 0.2 if serie["tipo"] == "taxa" else 1.0)
    bom = serie.get("bom", 0)
    if abs(r["variacao"]) < lim:
        r["sinal"] = "estavel"
    elif bom == 0:
        r["sinal"] = "neutro"
    else:
        r["sinal"] = "melhor" if r["variacao"] * bom > 0 else "pior"
    r["limiar"] = lim
    return r


def nota(itens):
    """Média ponderada: melhorou=100, estável=50, piorou=0. itens = [(sinal, peso)]."""
    v = {"melhor": 100, "estavel": 50, "pior": 0}
    val = [(v[s], p) for s, p in itens if s in v and p]
    tot = sum(p for _, p in val)
    return round(sum(x * p for x, p in val) / tot) if tot else None


def veredito(n):
    if n is None:
        return "Sem dados suficientes"
    return "Avançando" if n >= 60 else "Sinais mistos" if n >= 40 else "Piorando"
