"""Projeções para daqui a 1 e 4 anos.

1. Estatística: média de quatro métodos simples. Cada previsão é refeita no passado, só com o que se sabia
   na época, e o erro medido vira a faixa provável (previsão conforme, 80%).
2. Mercado: medianas do Boletim Focus, com o erro que elas tiveram desde 2004.
3. Contábil: identidade da dívida pública, com 4.000 caminhos sorteados entre os choques que o país já viveu.
Fica o que errou menos nos testes. Se nada errou menos que "fica igual", a projeção é "fica igual".
"""
import math
import random
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

from comum import agora, baixar_json, gravar, ler, numero

NIVEL = 0.8  # parte dos casos que a faixa deve cobrir
MIN_TESTES = 6


def mes_n(m):
    return int(m[:4]) * 12 + int(m[5:7]) - 1


def n_mes(n):
    return f"{n // 12}-{n % 12 + 1:02d}"


# ---------- métodos estatísticos ----------
def resolver(a, b):
    """Sistema linear pequeno, por eliminação de Gauss."""
    n = len(b)
    m = [l[:] + [y] for l, y in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[p][i]) < 1e-12:
            return None
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]


def regressao(xs, y):
    """Mínimos quadrados com constante; devolve coeficientes e R²."""
    x = [[1.0, *l] for l in xs]
    k = len(x[0])
    c = resolver([[sum(l[i] * l[j] for l in x) for j in range(k)] for i in range(k)], [sum(l[i] * v for l, v in zip(x, y)) for i in range(k)])
    if c is None:
        return None
    m = sum(y) / len(y)
    tot = sum((v - m) ** 2 for v in y)
    res = sum((v - sum(a * b for a, b in zip(c, l))) ** 2 for l, v in zip(x, y))
    return c, (1 - res / tot if tot else 0)


def metodos(y, s, h, taxa):
    """Previsões h passos à frente. y: série; s: passos por ano; taxa: volta à média (senão, cresce no ritmo longo)."""
    k, x, n = h / s, y[-1], len(y)
    a = min(3 * s, n - 1)
    ritmo = (x - y[-1 - a]) / (a / s)
    r = [x, x + ritmo * 0.8 * (1 - 0.8 ** k) / 0.2]  # fica igual; tendência que perde força
    dez = y[-10 * s:]
    r.append(x + (1 - 0.75 ** k) * (sum(dez) / len(dez) - x) if taxa else x + k * (x - dez[0]) / ((len(dez) - 1) / s))
    ini = s
    if n - h - ini >= max(3 * s, 8):  # o que costumou vir depois de um momento parecido
        xs = [[y[t] - y[t - s], y[t]] if taxa else [y[t] - y[t - s]] for t in range(ini, n - h)]
        reg = regressao(xs, [y[t + h] - y[t] for t in range(ini, n - h)])
        if reg:
            p = x + sum(a * b for a, b in zip(reg[0], [1, x - y[-1 - s], x]))
            lo, hi = min(y), max(y)
            r.append(min(max(p, lo - (hi - lo) / 4), hi + (hi - lo) / 4))
    return r


def combinar(y, s, h, taxa):
    r = metodos(y, s, h, taxa)
    return sum(r) / len(r)


def testar(y, s, h, taxa, sempre=()):
    """Refaz a previsão em cada ponto do passado. {posição da origem: (previsto, ficou igual, real)}"""
    passo = max(1, s // 4)  # um teste por trimestre: meses vizinhos repetem quase a mesma história
    return {i: (combinar(y[:i + 1], s, h, taxa), y[i], y[i + h]) for i in range(max(4 * s, 5), len(y) - h) if (len(y) - 1 - i) % passo == 0 or i in sempre}


def faixa(erros):
    """Quantil conforme do tamanho do erro."""
    e = sorted(abs(x) for x in erros)
    return e[min(len(e) - 1, math.ceil((len(e) + 1) * NIVEL) - 1)]


media = lambda l: sum(l) / len(l)


def projetar(pts, freq, alvo, taxa, log=False, mercado=None, conta=None, piso=None, teto=None):
    """pts: {'AAAA-MM': valor}. mercado: (valor agora, {ano da origem: previsão antiga}). Devolve a projeção para o mês alvo."""
    s = {"M": 12, "T": 4, "A": 1}[freq]
    ms = sorted(pts)
    f, g = (math.log, math.exp) if log else (float, float)
    y = [f(pts[m]) for m in ms]
    h = max(1, round((mes_n(alvo) - mes_n(ms[-1])) * s / 12))
    minimo = 4 if s == 1 else MIN_TESTES  # dados anuais têm menos história
    dez12 = {i for i, m in enumerate(ms) if m.endswith("-12")} if mercado else ()
    t = testar(y, s, h, taxa, dez12)
    curta = 0  # sem testes nesta distância: usa o erro da maior distância testável, esticado
    while len(t) < minimo and h - curta > 1:
        curta += 1
        t = testar(y, s, h - curta, taxa)
    estica = math.sqrt(h / (h - curta))
    r = {"igual": pts[ms[-1]]}
    ep = lambda n: n * max(1, s // 4) / max(1, h)  # episódios sem sobreposição
    cand = {}
    if len(t) >= minimo:
        cand["igual"] = (y[-1], [(b - c) * estica for a, b, c in t.values()])
        cand["estatistica"] = (combinar(y, s, h, taxa), [(a - c) * estica for a, b, c in t.values()])
    if mercado and mercado[0] is not None:
        agora_m, velhas = mercado
        origem = {m[:4]: i for i, m in enumerate(ms) if m.endswith("-12")}
        real = {a: y[i + h12] for a, i in origem.items() for h12 in [round((int(alvo[:4]) - int(ms[-1][:4]) or 1) * s)] if i + h12 < len(y)}
        em = {a: f(velhas[a]) - real[a] for a in velhas if a in real and (not log or velhas[a] > 0)}
        r["mercado"] = agora_m
        if len(em) >= MIN_TESTES:
            cand["mercado"] = (f(agora_m), list(em.values()))
            com = [a for a in em if origem[a] in t]
            if len(com) >= MIN_TESTES and "estatistica" in cand:
                cand["media"] = ((f(agora_m) + cand["estatistica"][0]) / 2, [(em[a] + t[origem[a]][0] - t[origem[a]][2]) / 2 for a in com])
        elif not cand:
            cand["mercado"] = (f(agora_m), [])
    if not cand:
        return None
    if "estatistica" in cand:
        r["estatistica"] = g(cand["estatistica"][0])
    mae = {k: media([abs(e) for e in v[1]]) for k, v in cand.items() if v[1]}
    # com previsão de mercado testada, "igual" e "estatística" são medidos nos mesmos dezembros, para a disputa ser justa
    if "mercado" in mae and "estatistica" in cand:
        com = [a for a in em if origem[a] in t]
        if len(com) >= MIN_TESTES:
            mae = {"mercado": media([abs(em[a]) for a in com]), "media": mae["media"], "estatistica": media([abs(t[origem[a]][0] - t[origem[a]][2]) for a in com]),
                   "igual": media([abs(t[origem[a]][1] - t[origem[a]][2]) for a in com])}
    usa = min(mae, key=mae.get) if mae else next(iter(cand))
    centro, erros = cand[usa]
    if conta is not None and "faixa" in conta:  # dívida: identidade contábil e mercado, com a faixa dos caminhos sorteados
        v = conta["valor"]
        c = v if r.get("mercado") is None else (v + r["mercado"]) / 2
        a, b = conta["faixa"]
        am = sorted(x + c - v for x in conta["amostra"])
        return r | {"alvo": alvo, "base": ms[-1], "conta": v, "valor": c, "min": a + c - v, "max": b + c - v, "usa": "conta", "testes": len(conta["amostra"]), "poucos": True,
                    "sobe": media([x > r["igual"] for x in am]), "erro": mae.get("mercado"), "erro_igual": mae.get("igual") if "mercado" in mae else None, "_amostra": am}
    if conta is not None:  # a conta entra pela metade, com o erro de quem errou menos
        r["conta"] = conta["valor"]
        centro = (centro + f(conta["valor"])) / 2
    elif r.get("mercado") is not None and "mercado" not in mae and "mercado" not in cand:  # mercado com poucos anos para testar: também pela metade
        r["metade"] = True
        centro = (centro + f(r["mercado"])) / 2
    q = faixa(erros) if erros else None
    poucos = usa in ("igual", "estatistica") and ep(len(erros)) < 3
    if poucos and h > s:  # história curta para 4 anos: a faixa não pode ser menor que a de 1 ano esticada
        t1 = testar(y, s, s, taxa)
        q = max(q, faixa([a - c for a, b, c in t1.values()]) * math.sqrt(h / s))
    lim = lambda v: v if (piso is None or v >= piso) and (teto is None or v <= teto) else piso if piso is not None and v < piso else teto
    r |= {"alvo": alvo, "base": ms[-1], "valor": lim(g(centro)), "usa": usa, "testes": len(erros), "poucos": bool(curta) or poucos or 0 < len(erros) < 10}
    if q is not None:
        esc = q / faixa(erros) if faixa(erros) else 1
        amostra = sorted(g(centro + sg * e * esc) for e in erros for sg in (-1, 1))
        r |= {"min": lim(g(centro - q)), "max": lim(g(centro + q)), "sobe": media([(v > r["igual"]) + (v == r["igual"]) / 2 for v in amostra])}
        r["erro"], r["erro_igual"], r["erro_em"] = mae[usa], mae.get("igual"), "%" if log else ""
        if log:  # erro em %, mais fácil de entender
            r["erro"], r["erro_igual"] = (math.exp(r["erro"]) - 1) * 100, r["erro_igual"] and (math.exp(r["erro_igual"]) - 1) * 100
        r["_amostra"] = amostra
    return r


# ---------- fontes ----------
LONGAS = {"ipca_12m": 13522, "desemprego": 24369, "primario": 5793, "nominal": 5727, "juros_divida": 5760, "divida_bruta": 13762, "reservas": 3546, "credito_pib": 20622,
          "inadimplencia": 21082, "endividamento": 29037, "conta_corrente": 23079, "exportacoes": 22708, "importacoes": 22709, "idp": 22885, "confianca": 4393,
          "ibcbr": 24363, "emprego_formal": 28763, "selic": 4189}
TRI = {"pib_4t": (5932, 6562, "11255[90707]"), "pib_agro": (5932, 6562, "11255[90687]"), "pib_industria": (5932, 6562, "11255[90691]"), "pib_servicos": (5932, 6562, "11255[90696]"),
       "fbcf": (5932, 6562, "11255[93406]"), "investimento": (6727, 2517, None)}
MERCADO = {"pib": ("PIB Total", None), "ipca": ("IPCA", None), "selic": ("Selic", None), "cambio": ("Câmbio", None), "primario": ("Resultado primário", None), "nominal": ("Resultado nominal", None),
           "divida": ("Dívida bruta do governo geral", None), "balanca": ("Balança comercial", "Saldo"), "idp": ("Investimento direto no país", None), "desemprego": ("Taxa de desocupação", None)}


def ler_mercado(linhas, detalhe):
    """{ano da pesquisa: {ano previsto: mediana}}, com a última pesquisa de cada dezembro."""
    r = {}
    for x in sorted(linhas, key=lambda x: x["Data"]):
        if (x.get("IndicadorDetalhe") or None) == detalhe and x["Mediana"] is not None:
            r.setdefault(x["Data"][:4], {})[x["DataReferencia"]] = x["Mediana"]
    return r


def previsoes_antigas(velho):
    """Previsões do Focus em cada fim de ano, desde 2004. O passado não muda: só busca os anos que faltam."""
    r = dict(velho)
    ultimo = agora().year - 1
    api = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$format=json&$top=4000&$filter="

    def uma(k):
        ind, det = MERCADO[k]
        anos = [a for a in range(2004, ultimo + 1) if str(a) not in r.get(k, {})]
        if not anos or (k in r and anos[-1] != ultimo):  # anos antigos sem pesquisa não voltam a ser pedidos
            return
        achado = {}
        for i in range(0, len(anos), 7):  # o servidor recusa endereços longos
            dias = " or ".join(f"Data eq '{a}-12-{d}'" for a in anos[i:i + 7] for d in (28, 29, 30))
            achado |= ler_mercado(baixar_json(api + quote(f"Indicador eq '{ind}' and baseCalculo eq 0 and ({dias})"))["value"], det)
        r[k] = r.get(k, {}) | achado
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(uma, MERCADO))
    return r


def atuais():
    """Medianas de hoje dos itens que o painel ainda não guarda."""
    r = {}
    api = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$format=json&$top=60&$orderby=Data%20desc&$filter="
    for k in ("nominal", "desemprego"):
        d = [x for x in baixar_json(api + quote(f"Indicador eq '{MERCADO[k][0]}' and baseCalculo eq 0"))["value"]]
        u = max(x["Data"] for x in d)
        r[k] = {x["DataReferencia"]: x["Mediana"] for x in d if x["Data"] == u}
    return r


def no_mes(anos, m, hoje, agora_m):
    """Valor esperado em um mês qualquer, em linha reta entre os fins de ano."""
    a, p = int(m[:4]), int(m[5:7]) / 12
    fim = anos.get(str(a), anos.get(max(anos)))
    ini = anos.get(str(a - 1))
    if a == int(agora_m[:4]) or ini is None:
        ini, p = hoje, (mes_n(m) - mes_n(agora_m)) / max(1, a * 12 + 11 - mes_n(agora_m))
    return ini + (fim - ini) * p


def doze(p, fn=sum):
    """Soma (ou média) móvel de 12 meses, só com os 12 presentes."""
    r = {}
    for m in p:
        l = [p.get(n_mes(mes_n(m) - i)) for i in range(12)]
        if None not in l:
            r[m] = fn(l)
    return r


# ---------- conta da dívida ----------
def historia_divida(S, pib12):
    """Um registro por ano: crescimento em reais, juro médio pago, resultado primário e o que a conta não explica."""
    r = {}
    for m in sorted(S["divida_bruta"]):
        if not m.endswith("-12"):
            continue
        ant = n_mes(mes_n(m) - 12)
        if ant not in S["divida_bruta"] or m not in S["juros_divida"] or m not in pib12 or ant not in pib12:
            continue
        g = pib12[m] / pib12[ant] - 1
        d0 = S["divida_bruta"][ant] / (1 + g)
        j, p = S["juros_divida"][m], S["primario"][m]
        selic = media([S["selic"][n_mes(mes_n(m) - i)] for i in range(12) if n_mes(mes_n(m) - i) in S["selic"]])
        r[m[:4]] = {"g": g, "r": j / d0, "p": p, "u": S["divida_bruta"][m] - (d0 + j - p), "selic": selic}
    return r


def caminho(d0, anos, choque=None, extra=(0, 0, 0)):
    """Dívida no fim de cada ano: dívida × (1 + juro) ÷ (1 + crescimento em reais) − primário + o resto."""
    r, d, j = [], d0, 0
    for i, (g, jr, p, u) in enumerate(anos):
        c = choque[i] if choque else {"g": 0, "r": 0, "p": 0, "u": 0}
        base = d / (1 + g + c["g"] + extra[1])
        j = base * max(0, jr + c["r"] + extra[0])
        p2 = p + c["p"] + extra[2]
        d = base + j - p2 + u + c["u"]
        r.append((d, j, p2))
    return r


def conta_divida(S, pib12, focus, alvo4, sorteios=4000):
    H = historia_divida(S, pib12)
    if len(H) < 8:
        raise RuntimeError("história da dívida curta")
    reg = regressao([[x["selic"]] for x in H.values()], [x["r"] * 100 for x in H.values()])
    (a, b), r2 = reg
    hoje = max(S["divida_bruta"])
    d0, ano0 = S["divida_bruta"][hoje], int(hoje[:4])
    F, selic0 = focus, S["selic"][max(S["selic"])]
    u = media([x["u"] for x in H.values()])
    cinco = [x["u"] for x in list(H.values())[-5:]]
    u = (u + media(cinco)) / 2
    r0 = S["juros_divida"][hoje] / (S["divida_bruta"].get(n_mes(mes_n(hoje) - 12)) / (pib12[max(pib12)] / pib12[n_mes(mes_n(max(pib12)) - 12)])) * 100
    anos, ant, selic_ant = [], selic0, None
    dif = r0 - (a + b * media([S["selic"][m] for m in sorted(S["selic"])[-12:]]))  # quanto o juro pago hoje foge da regra; some aos poucos
    # começa no fim do ano corrente, com a previsão do mercado para ele quando ainda faltam meses
    d_ini = F["divida"].get(str(ano0), d0) if not hoje.endswith("-12") else d0
    for i, ano in enumerate(range(ano0 + 1, int(alvo4[:4]) + 1)):
        x = lambda k: F[k].get(str(ano), F[k][max(F[k])])
        med = (ant + x("selic")) / 2
        ant = x("selic")
        g = (1 + x("pib") / 100) * (1 + x("ipca") / 100) - 1
        anos.append((g, (a + b * med + dif * 0.6 ** (i + 1)) / 100, x("primario"), u))
    base = caminho(d_ini, anos)
    m = {k: media([x[k] for x in H.values()]) for k in ("g", "p", "u")}
    ch = [{"g": x["g"] - m["g"], "p": x["p"] - m["p"], "u": x["u"] - m["u"], "r": x["r"] - (a + b * x["selic"]) / 100} for x in H.values()]
    rng = random.Random(2026)  # mesma semente: o resultado só muda quando os dados mudam
    sim = [caminho(d_ini, anos, [rng.choice(ch) for _ in anos]) for _ in range(sorteios)]
    ordem = [sorted(s[i][0] for s in sim) for i in range(len(anos))]
    pct = lambda i, q: ordem[i][int(q * (sorteios - 1))]
    n = len(anos)
    fim = lambda extra: round(caminho(d_ini, anos, extra=extra)[-1][0], 1)
    gm, rm = media([x[0] for x in anos]), media([x[1] for x in anos])
    return {"inicio": [ano0, d_ini], "anos": [str(ano0 + 1 + i) for i in range(n)], "base": [round(x[0], 2) for x in base], "juros": [round(x[1], 2) for x in base],
            "p10": [round(pct(i, .1), 1) for i in range(n)], "p90": [round(pct(i, .9), 1) for i in range(n)], "_sim": [[s[i][0] for s in sim] for i in range(n)], "sorteios": sorteios, "historia": [min(H), max(H)],
            "acima100": round(media([s[-1][0] > 100 for s in sim]), 3), "cai": round(media([s[-1][0] < d_ini for s in sim]), 3),
            "crescimento": round(gm * 100, 2), "juro": round(rm * 100, 2), "outros": round(u, 2), "r2": round(r2, 2),
            "primario_estavel": round(d_ini * (rm - gm) / (1 + gm) + u, 2), "primario_previsto": round(media([x[2] for x in anos]), 2),
            "cenarios": [["Tudo como o mercado espera", fim((0, 0, 0))], ["Juro pago 2 pontos menor", fim((-.02, 0, 0))], ["Economia crescendo 1 ponto a mais por ano", fim((0, .01, 0))],
                         ["Governo economizando 1% do PIB a mais", fim((0, 0, 1))], ["Os três juntos", fim((-.02, .01, 1))], ["O contrário dos três", fim((.02, -.01, -1))]]}


# ---------- lentes ----------
def tendencia_hp(y, lam):
    """Filtro de Hodrick-Prescott: separa a tendência do sobe e desce. Resolve (I + λD'D)t = y, matriz de cinco faixas."""
    n = len(y)
    a = [[0.0] * 5 for _ in range(n)]  # faixas -2..2
    for i in range(n):
        a[i][2] = 1.0
    for k in range(n - 2):
        for i, ci in ((0, 1), (1, -2), (2, 1)):
            for j, cj in ((0, 1), (1, -2), (2, 1)):
                a[k + i][j - i + 2] += lam * ci * cj
    b = list(y)
    for i in range(n):
        for r in (i + 1, i + 2):
            if r < n:
                f = a[r][i - r + 2] / a[i][2]
                for c in range(i, min(n, i + 3)):
                    a[r][c - r + 2] -= f * a[i][c - i + 2]
                b[r] -= f * b[i]
    t = [0.0] * n
    for i in range(n - 1, -1, -1):
        t[i] = (b[i] - sum(a[i][c - i + 2] * t[c] for c in range(i + 1, min(n, i + 3)))) / a[i][2]
    return t


def lentes(S, focus, pobreza, mercado, pib12, gasto, ipca_ix, cadeia):
    L = {}

    def tenta(nome, fn):
        try:
            L[nome] = fn()
        except Exception as e:  # noqa: BLE001 - sem o dado, a conta não aparece
            print(f"     lente {nome}: {e!r}")

    def hiato():
        ms = sorted(S["ibcbr"])
        y = [math.log(S["ibcbr"][m]) * 100 for m in ms]
        return {"mes": ms[-1], "valor": round(y[-1] - tendencia_hp(y, 14400)[-1], 2)}

    def taylor():
        real = [((1 + S["selic"][m] / 100) / (1 + S["ipca_12m"][m] / 100) - 1) * 100 for m in sorted(S["selic"]) if m in S["ipca_12m"]][-120:]
        esp, meta = focus["ipca"][str(agora().year + 1)], 3.0
        n = media(real)
        return {"neutro": round(n, 2), "esperada": esp, "selic": S["selic"][max(S["selic"])], "regra": round(n + esp + .5 * (esp - meta) + .5 * L["hiato"]["valor"], 2)}

    def trabalho_pobreza():
        des = {}
        for m, v in S["desemprego"].items():
            des.setdefault(m[:4], []).append(v)
        des = {a: media(v) for a, v in des.items() if len(v) >= 9}
        p = pobreza["brasil"]["pobreza"]
        an = [a for a in sorted(p) if a in des and str(int(a) - 1) in p and str(int(a) - 1) in des]
        reg = regressao([[des[a] - des[str(int(a) - 1)]] for a in an], [p[a] - p[str(int(a) - 1)] for a in an])
        return {"efeito": round(reg[0][1], 2), "r2": round(reg[1], 2), "anos": len(an)}

    def okun():
        d, g = S["desemprego"], S["pib_4t"]
        ms = [m for m in sorted(g) if m in d and n_mes(mes_n(m) - 12) in d]
        reg = regressao([[g[m]] for m in ms], [d[m] - d[n_mes(mes_n(m) - 12)] for m in ms])
        return {"efeito": round(reg[0][1], 2), "r2": round(reg[1], 2), "parado": round(-reg[0][0] / reg[0][1], 1)}

    def poupanca():
        cc, nom = S["conta_corrente"][max(S["conta_corrente"])], S["nominal"][max(S["nominal"])]
        return {"governo": nom, "exterior": round(-cc, 2), "privado": round(cc - nom, 2)}

    def liquida():
        m = max(S["reservas"])
        r = S["reservas"][m] * S["dolar"][max(S["dolar"])] / pib12[max(pib12)] * 100
        d = S["divida_bruta"][max(S["divida_bruta"])]
        return {"bruta": d, "reservas": round(r, 1), "resta": round(d - r, 1)}

    def implicita():
        a, b = mercado["juros"]["prefixado"], mercado["juros"]["ipca"]
        return {"pre": a["taxa"], "real": b["taxa"], "inflacao": round(((1 + a["taxa"] / 100) / (1 + b["taxa"] / 100) - 1) * 100, 2), "vence": a["vence"]}

    def risco():
        d = mercado["bolsa"]["diario"]
        v = [d[k] for k in sorted(d)]
        r = [math.log(b / a) for a, b in zip(v, v[1:])]
        m = media(r)
        topo, queda = v[0], 0
        for x in v:
            topo = max(topo, x)
            queda = min(queda, x / topo - 1)
        me = mercado["bolsa"]["mensal"]
        p = [me[k] for k in sorted(me)]
        an = sorted(b / a - 1 for a, b in zip(p, p[12:]))
        return {"oscila": round(math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1) * 252) * 100, 1), "queda": round(queda * 100, 1), "retorno": round((v[-1] / v[0] - 1) * 100, 1),
                "selic": round(media([S["selic"][m] for m in sorted(S["selic"])[-12:]]), 2), "ruim": round(an[int(len(an) * .05)] * 100, 1), "de": min(me)}

    def poder():
        a = str(agora().year)
        x = 1.0
        for i in range(1, 5):
            x *= 1 + focus["ipca"].get(str(int(a) + i), focus["ipca"][max(focus["ipca"])]) / 100
        return {"vale": round(100 / x, 1), "inflacao": round((x - 1) * 100, 1)}

    def dobrar():
        g = [focus["pib"][a] for a in sorted(focus["pib"]) if int(a) > agora().year]
        return {"crescimento": round(media(g), 2), "anos": round(math.log(2) / math.log(1 + media(g) / 100))}
    for f in (hiato, taylor, trabalho_pobreza, okun, poupanca, liquida, implicita, risco, poder, dobrar):
        tenta(f.__name__, f)
    return L


# ---------- lista do que é projetado ----------
def montar(S, focus, velhas, alvos, contas):
    """(id, área, nome, unidade, casas, bom, série, frequência, opções)"""
    V = []

    def add(i, area, nome, un, casas, bom, serie, freq="M", mercado=None, conta=None, **k):
        if serie:
            V.append((i, area, nome, un, casas, bom, serie, freq, mercado, conta, k))
    C = "Crescimento"
    add("pib", C, "Crescimento do PIB em um ano", "%", 1, 1, S["pib_4t"], "T", "pib", taxa=True)
    add("ibcbr", C, "Atividade econômica (IBC-Br)", "índice", 1, 1, doze(S["ibcbr"], media), log=True, taxa=False)
    add("confianca", C, "Confiança do consumidor", "pontos", 1, 1, S["confianca"], taxa=True)
    add("taxa_inv", "Investimento", "Parte do PIB que é investida", "%", 1, 1, S["investimento"], "T", taxa=True)
    add("fbcf", "Investimento", "Crescimento do investimento", "%", 1, 1, S["fbcf"], "T", taxa=True)
    X = "Setores e commodities"
    for k, n in (("pib_agro", "Agropecuária"), ("pib_industria", "Indústria"), ("pib_servicos", "Serviços")):
        add(k, X, n + ", crescimento em um ano", "%", 1, 1, S[k], "T", taxa=True)
    add("petroleo", X, "Produção de petróleo em 12 meses", "mi de barris", 0, 1, S.get("petroleo"), log=True, taxa=False)
    add("ipca", "Preços", "Inflação em 12 meses", "%", 1, -1, S["ipca_12m"], mercado="ipca", taxa=True)
    J = "Juros, crédito e mercado"
    add("selic", J, "Taxa Selic", "%", 2, -1, S["selic"], mercado="selic", taxa=True, piso=0)
    add("pre", J, "Juro que o governo paga por 10 anos", "%", 1, -1, S.get("pre"), taxa=True, piso=0)
    add("inadimplencia", J, "Crédito atrasado", "%", 1, -1, S["inadimplencia"], taxa=True, piso=0)
    add("endividamento", J, "Dívida das famílias, em parte da renda anual", "%", 1, -1, S["endividamento"], taxa=False)
    add("bolsa", J, "Bolsa (Ibovespa)", "pontos", 0, 1, S.get("bolsa"), log=True, taxa=False)
    add("dolar", "Moeda", "Dólar", "R$", 2, 0, S["dolar"], mercado="cambio", log=True, taxa=False)
    add("minimo", "Moeda", "Salário mínimo, sem a inflação", "R$", 0, 1, S.get("minimo_real"), log=True, taxa=False)
    E_ = "Emprego e renda"
    add("desemprego", E_, "Desemprego", "%", 1, -1, S["desemprego"], mercado="desemprego", taxa=True, piso=0)
    add("formal", E_, "Empregos com carteira", "vínculos", 0, 1, S["emprego_formal"], log=True, taxa=False)
    add("renda", E_, "Renda média do trabalho, sem a inflação", "R$", 0, 1, S.get("renda"), log=True, taxa=False)
    G = "Contas do governo"
    add("divida", G, "Dívida bruta, em parte do PIB", "%", 1, -1, S["divida_bruta"], mercado="divida", conta="divida", taxa=False)
    add("primario", G, "Resultado sem os juros, em parte do PIB", "%", 1, 1, S["primario"], mercado="primario", taxa=True)
    add("nominal", G, "Resultado com os juros, em parte do PIB", "%", 1, 1, S["nominal"], mercado="nominal", taxa=True)
    add("juros", G, "Juros da dívida, em parte do PIB", "%", 1, -1, S["juros_divida"], conta="juros", taxa=True)
    add("arrecadacao", G, "Arrecadação federal em 12 meses, sem a inflação", "R$ mi", 0, 1, S.get("arrecadacao"), log=True, taxa=False)
    add("inss", G, "Aposentadorias do INSS, em parte do PIB", "%", 1, 0, S.get("inss"), taxa=False)
    K = "Comércio e dinheiro de fora"
    add("exporta", K, "Exportações em 12 meses", "US$ mi", 0, 1, doze(S["exportacoes"]), log=True, taxa=False)
    add("importa", K, "Importações em 12 meses", "US$ mi", 0, 0, doze(S["importacoes"]), log=True, taxa=False)
    add("saldo", K, "Balança comercial em 12 meses", "US$ mi", 0, 1, doze({m: v - S["importacoes"][m] for m, v in S["exportacoes"].items() if m in S["importacoes"]}), mercado="balanca", taxa=False)
    add("conta", K, "Saldo com o exterior, em parte do PIB", "%", 1, 1, S["conta_corrente"], taxa=True)
    add("idp", K, "Investimento estrangeiro em 12 meses", "US$ mi", 0, 1, doze(S["idp"]), mercado="idp", log=False, taxa=False)
    add("reservas", K, "Reservas em dólar", "US$ mi", 0, 1, S["reservas"], log=True, taxa=False)
    A = "Assistência social"
    add("bolsa_familia", A, "Famílias no Bolsa Família", "famílias", 0, 0, S.get("familias"), log=True, taxa=False)
    add("beneficio", A, "Benefício médio do Bolsa Família, sem a inflação", "R$", 0, 1, S.get("beneficio"), log=True, taxa=False)
    add("bpc", A, "Pessoas no BPC", "pessoas", 0, 0, S.get("bpc"), log=True, taxa=False)
    add("social", A, "Gasto com Bolsa Família, BPC, seguro, abono e rede, em parte do PIB", "%", 1, 0, S.get("social"), taxa=False, piso=0)
    P = "Pobreza, fome e desigualdade"
    add("pobreza", P, "Pessoas na pobreza", "%", 1, -1, S.get("pobreza"), "A", taxa=False, piso=0)
    add("extrema", P, "Pessoas na extrema pobreza", "%", 1, -1, S.get("extrema"), "A", taxa=False, piso=0)
    add("gini", P, "Desigualdade (Gini)", "", 3, -1, S.get("gini"), "A", taxa=False)
    add("mortes", "Segurança", "Mortes violentas no ano", "mortes", 0, -1, S.get("mortes"), "A", log=True, taxa=False)
    N = "Energia"
    add("energia", N, "Consumo de energia elétrica em 12 meses", "GWh", 0, 1, S.get("consumo"), log=True, taxa=False)
    add("limpa", N, "Energia da água, do vento e do sol", "%", 0, 1, S.get("limpa"), taxa=True, teto=100)
    T = "Turismo"
    add("tur_receita", T, "Gasto de estrangeiros no Brasil em 12 meses", "US$ mi", 0, 1, S.get("tur_receita"), log=True, taxa=False)
    add("tur_despesa", T, "Gasto de brasileiros lá fora em 12 meses", "US$ mi", 0, 0, S.get("tur_despesa"), log=True, taxa=False)
    saida, amostras = [], {}
    esc = {"saldo": 1000, "idp": 1000}  # o Focus usa US$ bilhões
    hoje = f"{agora():%Y-%m}"
    for i, area, nome, un, casas, bom, serie, freq, merc, conta, k in V:
        item = {"id": i, "area": area, "nome": nome, "unidade": un, "casas": casas, "bom": bom, "h": {}}
        ult = max(serie)
        for h, alvo in alvos.items():
            m = None
            if merc and focus.get(merc):
                f = esc.get(i, 1)
                n = int(h)
                m = (no_mes(focus[merc], alvo, serie[ult] / f, hoje) * f, {a: v[str(int(a) + n)] * f for a, v in velhas.get(merc, {}).items() if str(int(a) + n) in v})
            c = contas.get(conta, {}).get(h) if conta else None
            p = projetar(serie, freq, alvo, mercado=m, conta=c, **k)
            if p:
                am = p.pop("_amostra", None)
                if am:
                    amostras[i, h] = am
                item["h"][h] = {a: round(v, 4) if isinstance(v, float) else v for a, v in p.items()}
        if item["h"]:
            corte = n_mes(mes_n(ult) - 96)
            ps = [[m, round(serie[m], 4)] for m in sorted(serie) if m >= corte]
            item["serie"] = [x for x in ps if freq != "M" or (mes_n(ps[-1][0]) - mes_n(x[0])) % 3 == 0]
            saida.append(item)
    return saida, amostras


def series(baixar_ibge):
    """Junta as séries longas do Banco Central e do IBGE com as que o painel já coletou."""
    ind = ler("indicadores.json")["series"]
    S = {k: {p[0][:7]: p[1] for p in v["pontos"]} for k, v in ind.items()}
    fim = f"{agora():%d/%m/%Y}"

    def longa(k):
        d = baixar_json(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{LONGAS[k]}/dados?formato=json&dataInicial=01/01/1995&dataFinal={fim}")
        f = -1 if k in ("primario", "nominal") else 1
        return k, {f"{x['data'][6:]}-{x['data'][3:5]}": numero(x["valor"]) * f for x in d if numero(x["valor"]) is not None}
    faltas = []
    with ThreadPoolExecutor(4) as ex:
        for k, fut in [(k, ex.submit(longa, k)) for k in LONGAS]:
            try:
                S[k] = fut.result()[1]
            except Exception:  # noqa: BLE001 - fica a série curta do painel
                faltas.append(k)
    if "selic" in faltas:
        S["selic"] = {m: v for m, v in S["selic"].items()}
    else:  # a taxa do dia fecha o mês corrente
        S["selic"][f"{agora():%Y-%m}"] = ind["selic"]["pontos"][-1][1]
    for k, (t, v, c) in TRI.items():
        try:
            u = f"https://servicodados.ibge.gov.br/api/v3/agregados/{t}/periodos/-124/variaveis/{v}?localidades=N1[all]" + (f"&classificacao={c}" if c else "")
            s = baixar_ibge(u)[0]["resultados"][0]["series"][0]["serie"]
            S[k] = {f"{p[:4]}-{int(p[4:]) * 3:02d}": numero(x) for p, x in s.items() if numero(x) is not None}
        except Exception:  # noqa: BLE001
            faltas.append(k)
            S[k] = {n_mes(mes_n(m) + 2): x for m, x in S[k].items()}
    moeda = ler("moeda.json")["series"]
    S["dolar"] = dict(moeda["dolar"]["pontos"]) | {f"{agora():%Y-%m}": ind["dolar"]["pontos"][-1][1]}  # o mês corrente usa o último dia
    pib12 = {m: v * 1000 for m, v in moeda["pib"]["pontos"].items()}
    ix, n = {}, 1.0
    for m in sorted(moeda["ipca"]["pontos"]):
        n *= 1 + moeda["ipca"]["pontos"][m] / 100
        ix[m] = n
    ult = ix[max(ix)]
    real = lambda p: {m: v * ult / ix.get(m, ult) for m, v in p.items()}

    def tenta(k, fn):
        try:
            S[k] = fn()
        except Exception as e:  # noqa: BLE001
            S.pop(k, None)
            print(f"     série {k}: {e!r}")
    tenta("arrecadacao", lambda: doze(real(S["arrecadacao"])))
    tenta("minimo_real", lambda: {m: v for m, v in real(moeda["minimo"]["pontos"]).items() if m >= "1996" and m in ix})
    me = ler("mercado.json") or {}
    tenta("pre", lambda: me["juros"]["prefixado"]["mensal"])
    tenta("bolsa", lambda: me["bolsa"]["mensal"])
    so = ler("social.json") or {}
    g = so.get("gasto", {})
    partes = [k for k in ("bolsa", "bpc", "seguro", "abono", "assistencia") if k in g]
    pct = lambda ks: {m: v / pib12[m] * 100 for m, v in doze({m: sum(g[k].get(m, 0) for k in ks) for m in g["bolsa"]}).items() if m in pib12}
    tenta("social", lambda: pct(partes))
    tenta("inss", lambda: pct(["inss_urbano", "inss_rural"]))
    tenta("familias", lambda: {m: v for m, v in so["serie"]["familias"].items() if v})
    tenta("bpc", lambda: so["serie"]["bpc"])
    tenta("beneficio", lambda: real({m: v / so["serie"]["familias"][m] for m, v in so["serie"]["valor"].items() if so["serie"]["familias"].get(m)}))
    po = ler("pobreza.json") or {}
    for k in ("pobreza", "extrema", "gini"):
        tenta(k, lambda k=k: {a + "-12": v for a, v in po["brasil"][k].items()})
    se = ler("seguranca.json") or {}

    def mortes():
        cr = ("homicidio", "feminicidio", "latrocinio", "lesao")
        r = {a: sum(v or 0 for c in cr for v in d[c].values()) for a, d in se["anual"].items()}
        return {a + "-12": v for a, v in r.items() if int(a) < int(se["ate"][:4]) or se["ate"].endswith("-12")}
    tenta("mortes", mortes)
    ra = ler("ramos.json") or {}

    def consumo():
        c = ra["energia"]["consumo"]
        return doze({m: sum(x[m] for x in c.values()) for m in next(iter(c.values())) if all(m in x for x in c.values())})

    def limpa():
        q = {m: v for m, v in ra["energia"]["geracao"]["SIN"].items() if m <= ra["energia"]["mes"]}
        a, t = doze({m: v["agua"] + v["vento"] + v["sol"] for m, v in q.items()}), doze({m: sum(v.values()) for m, v in q.items()})
        return {m: a[m] / t[m] * 100 for m in a}
    tenta("consumo", consumo)
    tenta("limpa", limpa)
    tenta("petroleo", lambda: doze({m: v * 6.28981 / 1e6 for m, v in ler("commodities.json")["petroleo"]["producao"].items()}))
    tu = (ler("turismo.json") or {}).get("viagens", {})
    tenta("tur_receita", lambda: doze(tu["receita"]))
    tenta("tur_despesa", lambda: doze(tu["despesa"]))
    return S, pib12, ix, po, me, g, faltas


def coletar(baixar_ibge, status):
    S, pib12, ix, po, me, g, faltas = series(baixar_ibge)
    velho = ler("projecoes_focus.json", {}) or {}
    aviso = f"; séries curtas em {', '.join(faltas)}" if faltas else ""
    try:
        velhas = previsoes_antigas(velho)
        if velhas != velho:
            gravar("projecoes_focus.json", velhas)
    except Exception as e:  # noqa: BLE001
        velhas, aviso = velho, aviso + f"; previsões antigas do Focus: {e}"
    focus = {k: v["anos"] for k, v in ler("focus.json")["itens"].items()}
    try:
        focus |= atuais()
    except Exception as e:  # noqa: BLE001
        aviso += f"; Focus de emprego e nominal: {e}"
    n = mes_n(f"{agora():%Y-%m}")
    alvos = {"1": n_mes(n + 12), "4": n_mes(n + 48)}
    contas, div = {}, None
    try:
        div = conta_divida(S, pib12, focus, alvos["4"])
        sim, hoje = div.pop("_sim"), f"{agora():%Y-%m}"
        pega = lambda l, x, a: no_mes(dict(zip(div["anos"], l)), a, x, hoje)
        ult = lambda k: S[k][max(S[k])]
        contas = {"juros": {h: {"valor": pega(div["juros"], ult("juros_divida"), a)} for h, a in alvos.items()}, "divida": {}}
        for h, a in alvos.items():
            q = min(range(len(sim)), key=lambda i: abs(mes_n(div["anos"][i] + "-12") - mes_n(a)))
            contas["divida"][h] = {"valor": pega(div["base"], ult("divida_bruta"), a), "amostra": sim[q], "faixa": (pega(div["p10"], ult("divida_bruta"), a), pega(div["p90"], ult("divida_bruta"), a))}
    except Exception as e:  # noqa: BLE001
        aviso += f"; conta da dívida: {e}"
    itens, am = montar(S, focus, velhas, alvos, contas)
    chance = lambda i, h, f: round(media([f(v) for v in am[i, h]]), 3) if (i, h) in am else None
    ch = {h: {"meta": chance("ipca", h, lambda v: 1.5 <= v <= 4.5), "recessao": chance("pib", h, lambda v: v < 0), "selic10": chance("selic", h, lambda v: v < 10),
              "desemprego7": chance("desemprego", h, lambda v: v > 7), "primario": chance("primario", h, lambda v: v > 0), "dolar6": chance("dolar", h, lambda v: v > 6)} for h in alvos}
    if len(itens) < 20:
        raise RuntimeError(f"só {len(itens)} projeções possíveis")
    gravar("projecoes.json", {"gerado_em": agora().isoformat(timespec="minutes"), "alvos": alvos, "itens": itens, "chances": ch, "divida": div, "lentes": lentes(S, focus, po, me, pib12, g, ix, None)})
    status("Projeções para 1 e 4 anos", True, f"{len(itens)} projeções" + aviso)
