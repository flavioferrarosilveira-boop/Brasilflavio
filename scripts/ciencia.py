"""Ciência, tecnologia e programa espacial → data/ciencia.json. Valores em R$ milhões, pagos no período (inclusive contas de anos anteriores).

- Portal da Transparência: despesas mês a mês desde 2014.
- Banco Mundial e OCDE: comparação com outros países.
"""
import csv, io, re, time
from collections import Counter
from datetime import timedelta

from arrecadacao import inflacao_media
from comum import agora, baixar, baixar_json, gravar, ler
from orcamento import ano_mes, nome_acao
from programas import abrir, linhas_zip, numero

CGU = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/despesas-execucao/{}_Despesas.zip"
INICIO = 2014
RELER = 7

# ---- programa espacial: o orçamento não tem uma conta única, então a regra é por órgão, unidade que paga e ação ----
SATELITE = {"00P7", "15UJ", "154L"}  # satélite geoestacionário de defesa e comunicações (SGDC)
DEFESA = {"151S", "21BK", "217W"}
AEREO = {"20XB", "00PP"}
FINS = {"20VC": "Satélites e missões", "21AG": "Satélites e missões", "20V0": "Foguetes e acesso ao espaço", "21F9": "Foguetes e acesso ao espaço", "20UZ": "Bases, antenas e laboratórios", "21AI": "Bases, antenas e laboratórios", "7F40": "Bases, antenas e laboratórios",
        "151S": "Programa espacial da Defesa", "21BK": "Programa espacial da Defesa", "217W": "Programa espacial da Defesa", "20VB": "Pesquisa e formação de pessoal", "2357": "Pesquisa e formação de pessoal", "20XB": "Pesquisa aeroespacial da Aeronáutica",
        "00PP": "Alada, a nova estatal aeroespacial"} | {a: "Satélite de defesa e comunicações" for a in SATELITE | {"00P8"}}
CUSTEIO = {"20TP", "0181", "2000", "212B", "2004", "09HB", "216H", "00S6", "2867", "2012", "2011", "2010", "00M1", "20CW", "4572", "00PJ"}
ESPACIAIS = set(FINS) - {"00P8"} | {"21AH", "20UI", "0B18"}


def espacial(x):
    """(quem gasta, para quê) ou None."""
    acao, ug, org = x["Código Ação"], x["Nome Unidade Gestora"].upper(), x["Código Órgão Subordinado"]
    fim = lambda resto: FINS.get(acao) or ("Salários, aposentadorias e funcionamento" if acao in CUSTEIO else resto)
    if acao in SATELITE or acao == "00P8" and "SATELITE" in x["Nome Ação"].upper():
        return "Satélite de defesa e comunicações", FINS[acao]
    if "PESQ" in ug and "ESPACIAIS" in ug:
        if acao == "20I4" and x["Ano e mês do lançamento"] >= "2026":  # termo Finep-Inpe 0002/26, só para isso, na ação 20I4
            return "Inpe", "Lançamento do satélite Amazônia-1B"
        return "Inpe", fim("Clima, queimadas e outras pesquisas do Inpe")
    if org == "20402":
        return "Agência Espacial Brasileira", fim("Outros")
    if "CENTRO DE LANCAMENTO" in ug:
        return "Bases de Alcântara e da Barreira do Inferno", FINS.get(acao, "Bases, antenas e laboratórios")
    if acao in DEFESA:
        return "Defesa: programa de sistemas espaciais", FINS[acao]
    if acao in AEREO:
        return "Aeronáutica: pesquisa aeroespacial", FINS[acao]
    if acao in ESPACIAIS:
        return ("Fundo de pesquisa (FNDCT)" if org == "24901" else "Universidades e outros órgãos"), fim("Outros")
    return None


# ---- ciência e tecnologia: função 19 do orçamento ----
ORGAOS = {"24901": "Fundo de pesquisa (FNDCT)", "20501": "CNPq", "24000": "Ministério da Ciência: institutos e projetos", "20301": "Energia nuclear (Cnen)", "20402": "Agência Espacial Brasileira", "24209": "Chips (Ceitec)",
          "24206": "Indústrias Nucleares (INB)", "24207": "Nuclebrás (Nuclep)", "36201": "Fiocruz", "22202": "Embrapa", "41000": "Ministério das Comunicações"}
BOLSAS = {"20501": "CNPq", "26291": "Capes", "24901": "Fundo de pesquisa (FNDCT)"}


def finalidade(x):
    t = re.sub(r"\bct-", "CT-", nome_acao(x["Código Ação"], x["Nome Ação"]))
    for a, b in (("cemaden", "Cemaden"), ("telescopios", "telescópios"), ("radiofarmacos", "radiofármacos"), ("aquaviario", "aquaviário")):
        t = t.replace(a, b)
    return t


def orgao(x):
    c, n = x["Código Órgão Subordinado"], x["Nome Órgão Subordinado"].upper()
    if c in ORGAOS:
        return ORGAOS[c]
    return "Universidades e institutos federais" if "UNIVERSIDADE" in n or "INSTITUTO FEDERAL" in n else "Forças Armadas" if c.startswith("52") or "MARINHA" in n or "EXÉRCITO" in n or "AERON" in n else "Outros órgãos"


def somar(linhas):
    s = {k: Counter() for k in ("orgao", "emprestimo", "acao", "bolsa", "quem", "fim")}
    for x in linhas:
        v = numero(x["Valor Pago (R$)"]) + numero(x["Valor Restos a Pagar Pagos (R$)"])
        if not v or x["Código Modalidade da Despesa"] == "91":
            continue
        if x["Código Função"] == "19":
            if x["Código Grupo de Despesa"] == "5" and x["Código Elemento de Despesa"] == "66":
                s["emprestimo"]["Finep"] += v
            else:
                s["orgao"][orgao(x)] += v
                s["acao"][finalidade(x)] += v
        if x["Código Elemento de Despesa"] in ("18", "20") and x["Código Órgão Subordinado"] in BOLSAS:
            s["bolsa"][BOLSAS[x["Código Órgão Subordinado"]]] += v
        e = espacial(x)
        if e:
            s["quem"][e[0]] += v
            s["fim"][e[1]] += v
    return s


mi = lambda c, n=None: {k: round(v / 1e6, 3) for k, v in c.most_common(n) if abs(v) >= 500}


def ler_mes(m):
    with abrir(CGU.format(m)) as f:
        return somar(linhas_zip(io.BytesIO(f.read())))


def juntar(meses):
    t = {}
    for m in meses:
        for k, d in m.items():
            t.setdefault(k, Counter()).update(d)
    return {k: {n: round(v, 3) for n, v in c.most_common()} for k, c in t.items()}


def gastos(r, ipca, hoje):
    """`meses` guarda este ano e o anterior; quando um ano sai dessa janela ele vira uma linha em `anos`."""
    a, m = ano_mes(hoje)
    m = min(m, max((int(d[5:7]) for d, _ in ipca if d[:4] == str(a)), default=0))
    if not m:
        a, m = a - 1, 12
    meses, anos = r.setdefault("meses", {}), r.setdefault("anos", {})
    ultimo, reler = f"{a}{m:02d}", (hoje.date() - timedelta(days=RELER)).isoformat() >= r.get("lido_em", "")
    lidos = 0
    for y in range(INICIO, a + 1):
        if y < a - 1 and str(y) in anos:
            continue
        for n in range(1, (m if y == a else 12) + 1):
            k = f"{y}{n:02d}"
            if k not in meses or k == ultimo and reler:
                meses[k] = {q: mi(c) for q, c in ler_mes(k).items()}
                lidos += 1
        do_ano = [v for k, v in meses.items() if k[:4] == str(y)]
        if len(do_ano) == 12:
            anos[str(y)] = {k: v for k, v in juntar(do_ano).items() if k != "acao"}
        gravar("ciencia.json", r)
    for k in [k for k in meses if int(k[:4]) < a - 1 and k[:4] in anos]:
        del meses[k]
    if reler or lidos:
        r["lido_em"] = hoje.date().isoformat()
    v = [juntar(v for k, v in meses.items() if k[:4] == str(y) and int(k[4:]) <= m) for y in (a, a - 1)]
    acoes = [q.pop("acao") for q in v]
    r["agora"] = {"ano": a, "mes": m, "inflacao": round(inflacao_media(ipca, a, m), 5), "v": v, "acoes": [[n, x, acoes[1].get(n, 0)] for n, x in list(acoes[0].items())[:30]]}
    return f"até {m:02d}/{a}; {lidos} meses lidos"


# ---- outros países ----
PAISES = "ZAF DEU SAU ARG AUS BRA CAN CHN KOR USA FRA IND IDN ITA JPN MEX GBR RUS TUR EGY ARE ETH IRN".split()
BM = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=2000&date={}:{}"
INDICADORES = {"pesquisa": "GB.XPD.RSDV.GD.ZS", "artigos": "IP.JRN.ARTC.SC", "patentes": "IP.PAT.RESD", "exporta": "TX.VAL.TECH.MF.ZS", "pop": "SP.POP.TOTL", "ppc": "PA.NUS.PPP"}
OCDE = "https://sdmx.oecd.org/public/rest/data/OECD.STI.STP,DSD_RDS_GOV@DF_GBARD_NABS07,1.0/all?startPeriod={}&dimensionAtObservation=AllDimensions"


def paises(r, hoje):
    p = {}
    for k, cod in INDICADORES.items():
        d = baixar_json(BM.format(";".join(PAISES), cod, hoje.year - 13, hoje.year))
        if len(d) < 2 or not d[1]:
            raise RuntimeError(f"{cod} sem dados")
        for x in d[1]:
            if x["value"] is not None:
                p.setdefault(k, {}).setdefault(x["countryiso3code"], {})[x["date"]] = round(x["value"], 3)
        time.sleep(.5)
    if any("BRA" not in p[k] for k in INDICADORES):
        raise RuntimeError("falta o Brasil")
    ult = lambda d: [max(d), d[max(d)]]
    r["paises"] = {"lido_em": hoje.date().isoformat(), "pesquisa_br": p["pesquisa"]["BRA"], "pop": {c: ult(d) for c, d in p["pop"].items()}, "ppc_br": p["ppc"]["BRA"]} | {k: {c: ult(d) for c, d in p[k].items() if int(max(d)) >= hoje.year - 8} for k in ("pesquisa", "artigos", "patentes", "exporta")}
    return f"{len(r['paises']['pesquisa'])} países"


def espaco_ocde(r, hoje):
    """Dinheiro público para pesquisa no espaço (objetivo NABS03; o NABS01 é a Terra), em US$ milhões pelo poder de compra."""
    t, v = baixar(OCDE.format(hoje.year - 4), cabecalhos={"Accept": "application/vnd.sdmx.data+csv"}), {}
    for x in csv.DictReader(io.StringIO(t.lstrip("\ufeff"))):
        if x["SEO"] == "NABS03" and x["UNIT_MEASURE"] == "USD_PPP" and x["PRICE_BASE"] == "V" and x["FUNDMODE"] == "_T" and x["OBS_VALUE"]:
            v.setdefault(x["REF_AREA"], {})[x["TIME_PERIOD"]] = round(float(x["OBS_VALUE"]) * 10 ** (int(x["UNIT_MULT"] or 0) - 6), 2)
    if len(v) < 15:
        raise RuntimeError(f"só {len(v)} países")
    r["espaco_mundo"] = {c: [max(d), d[max(d)]] for c, d in v.items() if c in PAISES or c in ("ESP",)}
    return f"{len(r['espaco_mundo'])} países"


def coletar(ipca, status):
    r, hoje = ler("ciencia.json") or {}, agora()
    for nome, f in (("Portal da Transparência: ciência e programa espacial", lambda: gastos(r, ipca, hoje)), ("Banco Mundial: pesquisa, artigos e patentes", lambda: paises(r, hoje)), ("OCDE: dinheiro público para o espaço", lambda: espaco_ocde(r, hoje))):
        try:
            status(nome, True, f())
        except Exception as e:  # noqa: BLE001
            status(nome, False, str(e) or repr(e))
        r["gerado_em"] = hoje.isoformat(timespec="minutes")
        gravar("ciencia.json", r)
