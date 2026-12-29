"""Setores em detalhe: energia elétrica (ONS e Banco Central), petróleo e combustíveis (ANP), pecuária e as 87 divisões de atividade (IBGE)."""
import csv
import io
import re
import unicodedata
from calendar import monthrange
from datetime import date
from comum import agora, baixar, gravar, ler, numero
from config import UFS

ONS = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/balanco_energia_subsistema_ho/BALANCO_ENERGIA_SUBSISTEMA_{}.csv"
ANP = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados/"
INICIO = 2015
FONTES = {"agua": "val_gerhidraulica", "termica": "val_gertermica", "vento": "val_gereolica", "sol": "val_gersolar"}
CONSUMO = {"Casas": 1403, "Indústria": 1404, "Comércio e serviços": 1402, "Outros": 1405}
MES = {m: i + 1 for i, m in enumerate("JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split())}
VENDAS = {"GASOLINA C": "Gasolina", "ETANOL HIDRATADO": "Etanol", "ÓLEO DIESEL": "Diesel", "GLP": "Gás de cozinha", "QUEROSENE DE AVIAÇÃO": "Querosene de avião", "ÓLEO COMBUSTÍVEL": "Óleo combustível"}
REFINO = {"ÓLEO DIESEL": "Diesel", "GASOLINA A": "Gasolina", "ÓLEO COMBUSTÍVEL": "Óleo combustível", "GLP": "Gás de cozinha", "NAFTA": "Nafta", "QUEROSENE DE AVIAÇÃO": "Querosene de avião", "ASFALTO": "Asfalto", "COQUE": "Coque"}
PECUARIA = [("Bovinos", 1092, 285, "|18[992]|12529[118225]", 1e-9, "mi t"), ("Suínos", 1093, 285, "|12529[118225]", 1e-9, "mi t"), ("Frangos", 1094, 285, "|12529[118225]", 1e-9, "mi t"),
            ("Leite", 1086, 282, "|12529[118225]", 1e-6, "bi litros"), ("Ovos", 7524, 29, "|1835[72208]", 1e-6, "bi dúzias")]


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


NOME_UF = {sem_acento(v[1]): v[1] for v in UFS.values()}  # a ANP ora escreve com acento, ora sem


def velho(d, dias):
    return not d or not d.get("dia") or (agora().date() - date.fromisoformat(d["dia"])).days >= dias


def somar_ons(texto):
    """{subsistema: {mês: {fonte: GWh}}} e o último dia do arquivo."""
    r, fim = {}, ""
    for x in csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";"):
        m = r.setdefault(x["id_subsistema"].strip(), {}).setdefault(x["din_instante"][:7], dict.fromkeys(FONTES, 0))
        for k, c in FONTES.items():
            m[k] += float(x[c] or 0) / 1000
        fim = max(fim, x["din_instante"][:10])
    return {s: {m: {k: round(v, 1) for k, v in f.items()} for m, f in q.items()} for s, q in r.items()}, fim


def energia(r, sgs):
    e = r.setdefault("energia", {})
    g, ano = e.setdefault("geracao", {}), agora().year
    for a in range(INICIO, ano + 1):
        if a < ano - 1 and f"{a}-12" in g.get("SIN", {}):
            continue  # ano fechado já guardado
        try:
            d, fim = somar_ons(baixar(ONS.format(a), espera=60))
        except RuntimeError:
            if a == ano and agora().month == 1:
                continue  # o arquivo do ano novo ainda não saiu
            raise
        for s, q in d.items():
            g.setdefault(s, {}).update(q)
        e["ate"] = fim
    ult = date.fromisoformat(e["ate"])  # mês cheio = arquivo chegou ao último dia do mês
    cheio = ult.day == monthrange(ult.year, ult.month)[1]
    e["mes"] = e["ate"][:7] if cheio else (f"{ult.year - 1}-12" if ult.month == 1 else f"{ult.year}-{ult.month - 1:02}")
    e["consumo"] = {n: {p[0][:7]: p[1] for p in sgs(c, f"01/01/{ano - 11}")} for n, c in CONSUMO.items()}
    return f"geração até {e['ate']}, consumo até {max(e['consumo']['Casas'])}"


def endereco(pagina, trecho):
    """O nome do arquivo muda quando vira o ano: pega o link pelo começo do nome."""
    c = sorted(set(re.findall(rf'https?://[^"]+/{trecho}[^"/]*\.csv', baixar(ANP + pagina))))
    if not c:
        raise RuntimeError(f"a ANP mudou o link de {trecho}")
    return c


def somar_anp(texto, coluna, por_uf=True, filtro=None):
    """{produto: {"BR": {AAAA-MM: valor}, UF: ...}}"""
    r = {}
    linhas = csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";")
    for x in linhas:
        v = numero(x[coluna].replace(".", "").replace(",", "."))
        if not v or int(x["ANO"]) < INICIO or (filtro and x.get("PRODUTO") not in filtro):
            continue
        p = x.get("PRODUTO", "")
        m = f"{x['ANO']}-{MES[x['MÊS'][:3].upper()]:02}"
        for u in (["BR", x["UNIDADE DA FEDERAÇÃO"]] if por_uf else ["BR"]):
            q = r.setdefault(p, {}).setdefault(u, {})
            q[m] = q.get(m, 0) + v
    return r


def ultimo_cheio(s):
    """Último mês com volume normal: a ANP deixa os meses seguintes vazios ou pela metade."""
    for m in sorted(s, reverse=True):
        a = s.get(f"{int(m[:4]) - 1}{m[4:]}")
        if not a or s[m] > a / 2:
            return m


def anos(s, fim):
    """Soma por ano fechado e o ano corrente contra os mesmos meses do ano anterior."""
    a, m = int(fim[:4]), fim[5:]
    ate = lambda y: round(sum(v for k, v in s.items() if k[:4] == str(y) and k[5:] <= m), 1)
    fechados = {}
    for k, v in s.items():
        if k[:4] < str(a) or m == "12":
            fechados[k[:4]] = round(fechados.get(k[:4], 0) + v, 1)
    return {"anual": dict(sorted(fechados.items())), "ano": [ate(a), ate(a - 1)]}


def grupo(texto, coluna, nomes=None, por_uf=True):
    d = somar_anp(texto, coluna, por_uf, nomes)
    fins = {p: ultimo_cheio(q["BR"]) for p, q in d.items()}
    fim = min(fins.values())
    r = {"ate": fim, "itens": {}}
    for p, q in d.items():
        i = anos(q["BR"], fim)
        if por_uf:
            i["ufs"] = {NOME_UF[sem_acento(u)]: anos(s, fim)["ano"] for u, s in q.items() if u != "BR"}
            i["ufs"] = dict(sorted(((u, v) for u, v in i["ufs"].items() if v[0]), key=lambda k: -k[1][0]))
        r["itens"][(nomes or {}).get(p, p.capitalize() or "Biodiesel")] = i
    return r


def combustiveis(r):
    c = r.setdefault("combustiveis", {})
    if not velho(c, 5):  # dados mensais: não baixa tudo todo dia
        return f"vendas até {c['vendas']['ate']}, petróleo até {c['petroleo']['ate']}"
    n = {}
    n["vendas"] = grupo(baixar(endereco("vendas-de-derivados-de-petroleo-e-biocombustiveis", "vendas-combustiveis-m3-1990")[-1]), "VENDAS", VENDAS)
    n["refino"] = grupo(baixar(endereco("processamento-de-petroleo-e-producao-de-derivados", "producao-derivados-petroleo-por-refinaria")[-1]), "PRODUÇÃO", REFINO, False)
    for k, arq in (("petroleo", "producao-petroleo-m3"), ("gas", "producao-gas-natural-1000m3")):
        n[k] = grupo(baixar(endereco("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao", arq)[-1]), "PRODUÇÃO")
    bio = "producao-de-biocombustiveis"
    n["etanol"] = grupo(baixar(endereco(bio, "producao-etanol")[-1]), "PRODUÇÃO")
    partes = [baixar(u).lstrip("\ufeff") for u in endereco(bio, "producao-biodiesel")]
    n["biodiesel"] = grupo(partes[0] + "".join("\n" + p.split("\n", 1)[1] for p in partes[1:]), "PRODUÇÃO", None, False)
    faltam = set(VENDAS.values()) - set(n["vendas"]["itens"])
    if faltam:
        raise RuntimeError(f"a ANP mudou o nome de {faltam}")
    c.update(n, dia=agora().date().isoformat())
    return f"vendas até {n['vendas']['ate']}, petróleo até {n['petroleo']['ate']}"


def pecuaria(r, baixar_ibge):
    itens, p = [], None
    for nome, tab, var, cls, mult, un in PECUARIA:
        d = baixar_ibge(f"{IBGE}{tab}/periodos/-8/variaveis/{var}?localidades=N1[all]&classificacao=12716[115236]{cls}")
        s = {k: numero(v) for k, v in d[0]["resultados"][0]["series"][0]["serie"].items()}
        t = sorted(s)
        p = t[-1]
        itens.append({"nome": nome, "unidade": un, "doze": [round(sum(s[k] for k in x) * mult, 3) for x in (t[-4:], t[:4])]})
    r["pecuaria"] = {"periodo": p, "itens": itens}
    return f"até {p}"


def limpo(t):
    return re.sub(r"^\S+\s+", "", t)


def atividades(r, baixar_ibge):
    """Empresas formais: empregados e salário médio de cada divisão da classificação oficial."""
    if not velho(r.get("atividades"), 7):
        return f"ano {r['atividades']['ano']}"
    d, sec, lista = {}, None, []
    for v in baixar_ibge(f"{IBGE}9510/periodos/-2/variaveis/708|10143?localidades=N1[all]&classificacao=12762[all]"):
        for x in v["resultados"]:
            (i, nome), = x["classificacoes"][0]["categoria"].items()
            d.setdefault((i, nome), {})[v["id"]] = {a: numero(n) for a, n in x["series"][0]["serie"].items()}
    for (i, nome), v in d.items():
        b, a = sorted(v["708"])
        g, s = v["708"], v["10143"]
        x = {"nome": limpo(nome) if nome != "Total" else nome, "gente": [g[a], g[b]], "salario": [s[a], s[b]]}
        if re.match(r"[A-U] ", nome):
            sec = x["nome"]
            x["secao"] = None
        else:
            x["secao"] = sec
        if g[a]:
            lista.append(x)
    n = sum(1 for x in lista if x["secao"])
    if n < 80:
        raise RuntimeError(f"só {n} divisões de atividade")
    r["atividades"] = {"dia": agora().date().isoformat(), "ano": a, "antes": b, "itens": lista}
    return f"ano {a}, {n} divisões"


def coletar(sgs, baixar_ibge, status):
    r = ler("ramos.json") or {}

    def tenta(nome, fn):
        try:
            status(nome, True, fn())
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e))

    tenta("ONS e Banco Central: energia elétrica", lambda: energia(r, sgs))
    tenta("ANP: petróleo e combustíveis", lambda: combustiveis(r))
    tenta("IBGE: pecuária", lambda: pecuaria(r, baixar_ibge))
    tenta("IBGE: emprego e salário por atividade", lambda: atividades(r, baixar_ibge))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("ramos.json", r)
