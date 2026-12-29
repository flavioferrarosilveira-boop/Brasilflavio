"""Turismo: chegadas de estrangeiros (Ministério do Turismo e Polícia Federal), gastos em viagens (Banco Central) e viagens dentro do país (IBGE)."""
import csv, io, re, time, unicodedata
import brasileiros_fora
from comum import agora, baixar, baixar_json, gravar, ler, numero

CATALOGO = "https://dados.turismo.gov.br/api/3/action/package_show?id=chegada-de-turistas-internacionais"
MESES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
UFS_IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados/{}/periodos/{}/variaveis/{}?localidades={}&classificacao={}"


def simples(t):
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().strip().lower()


def ler_chegadas(texto):
    """[(mês, país, UF, via, pessoas)]: o arquivo mudou de colunas ao longo dos anos."""
    linhas = csv.reader(io.StringIO(texto), delimiter=";")
    cab = [simples(c) for c in next(linhas)]
    onde = lambda *n: next(i for i, c in enumerate(cab) if c in n)
    p, u, v, m, q = onde("pais", "nome_pais_correto"), onde("uf"), onde("via", "via de acesso", "via_de_acesso"), onde("mes"), onde("chegadas")
    r = []
    for c in linhas:
        if len(c) > q and (n := numero(c[q].replace(".", "") or 0)):
            r.append((MESES.index(simples(c[m])) + 1, c[p].strip(), c[u].strip(), c[v].strip(), int(n)))
    return r


def somar(linhas, i, ate=12):
    s = {}
    for x in linhas:
        if x[0] <= ate:
            s[x[i]] = s.get(x[i], 0) + x[4]
    return s


def chegadas(r):
    arquivos = {}
    for x in baixar_json(CATALOGO)["result"]["resources"]:
        if x["format"].upper() == "CSV" and (a := re.match(r"\d{4}", x["name"])):
            arquivos[a[0]] = (x["url"], x.get("last_modified") or x["name"])
    antes, ultimo = r.get("chegadas", {}), max(arquivos)
    feitos, mensal = antes.get("versoes", {}), antes.get("mensal", {})
    faltam = [a for a in arquivos if feitos.get(a) != arquivos[a][1] or a not in mensal or (a >= str(int(ultimo) - 1) and "paises" not in antes)]
    novo_detalhe = any(a >= str(int(ultimo) - 1) for a in faltam)
    if novo_detalhe:
        faltam = sorted({*faltam, ultimo, str(int(ultimo) - 1)})
    dados, comeco = {}, time.monotonic()
    for a in sorted(faltam, reverse=True):  # um por vez: o site recusa muitos pedidos seguidos
        if len(dados) >= 2 and time.monotonic() - comeco > 75:
            break
        try:
            dados[a] = ler_chegadas(baixar(arquivos[a][0], codificacao="latin-1", espera=60, tentativas=2))
        except Exception:
            if len(dados) < 2:
                raise
            break  # os anos antigos que faltarem entram na próxima coleta
        time.sleep(1.5)
    for a, linhas in dados.items():
        s = somar(linhas, 0)
        mensal[a], feitos[a] = [s.get(m, 0) for m in range(1, 13)], arquivos[a][1]
    c = {**antes, "mensal": dict(sorted(mensal.items())), "versoes": feitos}
    if novo_detalhe:
        ate = max(m + 1 for m, v in enumerate(mensal[ultimo]) if v)
        c |= {"ano": int(ultimo), "mes": ate}
        for i, k in ((1, "paises"), (2, "ufs"), (3, "vias")):
            agora_, ant = (somar(dados[a], i, ate) for a in (ultimo, str(int(ultimo) - 1)))
            c[k] = {n: [agora_.get(n, 0), ant.get(n, 0)] for n in sorted({*agora_, *ant}, key=lambda n: -agora_.get(n, 0))}
    r["chegadas"] = c
    resta = len(arquivos) - len(mensal)
    return f"até {c['mes']:02}/{c['ano']}" + (f"; faltam {resta} anos antigos" if resta else "")


def coletar(sgs, baixar_ibge, status):
    r = ler("turismo.json", {}) or {}

    def tenta(nome, fn):
        try:
            status(nome, True, fn())
        except Exception as e:
            status(nome, False, str(e))

    def viagens():
        r["viagens"] = {k: {d[:7]: v for d, v in sgs(cod, "01/01/1995")} for k, cod in (("receita", 22741), ("despesa", 22742))}
        return f"até {max(r['viagens']['receita'])}"

    def atividade():
        d = baixar_ibge(UFS_IBGE.format(8694, -180, 7168, "N1[all]", "11046[56728]"))
        r["atividade"] = {f"{p[:4]}-{p[4:]}": numero(v) for p, v in d[0]["resultados"][0]["series"][0]["serie"].items() if numero(v) is not None}
        d = baixar_ibge(UFS_IBGE.format(8694, -1, 11625, "N1[all]|N3[all]", "11046[56728]"))
        r["atividade_uf"] = {s["localidade"]["nome"]: numero(next(iter(s["serie"].values()))) for s in d[0]["resultados"][0]["series"] if numero(next(iter(s["serie"].values()))) is not None}
        r["atividade_periodo"] = next(iter(d[0]["resultados"][0]["series"][0]["serie"]))
        return f"até {max(r['atividade'])}, {len(r['atividade_uf']) - 1} estados"

    def tabela(tab, var, classe, outra=""):
        d = baixar_ibge(UFS_IBGE.format(tab, -7, var, "N1[all]", f"{classe}[all]" + outra))
        return {next(n for c in x["classificacoes"] if c["id"] == str(classe) for n in c["categoria"].values()): {p: numero(v) for p, v in x["series"][0]["serie"].items() if numero(v) is not None} for x in d[0]["resultados"]}

    def dentro():
        r["dentro"] = {"viajou": tabela(7277, 9784, 898), "viagens": tabela(7203, 10390, 890, "|891[47972]"), "destino": tabela(7265, 10465, 910),
                       "gasto": tabela(8470, 12368, 1378), "gasto_renda": tabela(8464, 12342, 652, "|1374[57511]")}
        return f"até {max(r['dentro']['viagens']['Total'])}"

    tenta("Ministério do Turismo: chegadas de estrangeiros", lambda: chegadas(r))
    tenta("Banco Central: gastos em viagens internacionais", viagens)
    tenta("IBGE: atividades turísticas", atividade)
    tenta("IBGE: viagens dentro do país", dentro)
    fora = r.setdefault("fora", {})
    tenta("ANAC: voos do Brasil para o exterior", lambda: brasileiros_fora.voos(fora))
    tenta("OCDE: gasto dos brasileiros por país", lambda: brasileiros_fora.ocde(fora))
    tenta("Banco Central: motivo dos gastos no exterior", lambda: brasileiros_fora.motivos(sgs, fora))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("turismo.json", r)
