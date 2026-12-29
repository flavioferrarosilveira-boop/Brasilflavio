"""Brasileiros no exterior: voos por país (ANAC), gasto por país e chegadas contadas pelo destino (OCDE), motivo do gasto (Banco Central)."""
import csv, io
from datetime import date
from comum import agora, baixar

ANAC = "https://sistemas.anac.gov.br/dadosabertos/Voos%20e%20opera%C3%A7%C3%B5es%20a%C3%A9reas/Dados%20Estat%C3%ADsticos%20do%20Transporte%20A%C3%A9reo/Dados_Estatisticos.csv"
OCDE = "https://sdmx.oecd.org/public/rest/data/"
CSV_OCDE = {"Accept": "application/vnd.sdmx.data+csv; version=2"}
TAMANHO = 45_000_000  # final do arquivo da ANAC (ordenado por mês): cobre pouco mais de 3 anos
MOTIVOS = {"turismo": 22757, "negocios": 22745, "estudo": 22754, "saude": 22751, "cartao": 22760}
PAIS = {"ESTADOS UNIDOS DA AMÉRICA": "Estados Unidos", "QATAR": "Catar", "BIELORRÚSSIA": "Belarus"}
CIDADE = {"EZEIZA": "Buenos Aires", "CALLAO/LIMA": "Lima", "ROME": "Roma", "MADRID": "Madri", "PANAMA": "Cidade do Panamá", "NEW YORK": "Nova York", "LONDON": "Londres", "AMSTERDAM": "Amsterdã",
          "MILAN": "Milão", "MEXICO CITY": "Cidade do México", "MONTEVIDEO": "Montevidéu", "ZURICH": "Zurique", "ISTANBUL": "Istambul", "BOGOTA": "Bogotá", "FRANKFURT AM MAIN": "Frankfurt", "HAARLEMMERMEER": "Amsterdã", "DUBAI INTERNATIONAL": "Dubai", "ASUNCIÓN": "Assunção"}
OCDE_PAIS = {"USA": "Estados Unidos", "ESP": "Espanha", "FRA": "França", "PRT": "Portugal", "ARE": "Emirados Árabes Unidos", "ARG": "Argentina", "THA": "Tailândia", "CHL": "Chile", "PRY": "Paraguai",
             "GBR": "Reino Unido", "ITA": "Itália", "DEU": "Alemanha", "TUR": "Turquia", "URY": "Uruguai", "AUS": "Austrália", "MAR": "Marrocos", "IND": "Índia", "MEX": "México", "PER": "Peru",
             "SAU": "Arábia Saudita", "IDN": "Indonésia", "MAC": "Macau", "CAN": "Canadá", "BOL": "Bolívia", "NLD": "Holanda", "VNM": "Vietnã", "COL": "Colômbia", "CHE": "Suíça", "JPN": "Japão",
             "CHN": "China", "ZAF": "África do Sul", "GRC": "Grécia", "IRL": "Irlanda", "DOM": "República Dominicana", "PAN": "Panamá", "CUB": "Cuba", "EGY": "Egito", "AUT": "Áustria", "BEL": "Bélgica",
             "SGP": "Singapura", "HKG": "Hong Kong", "KOR": "Coreia do Sul", "ISR": "Israel", "HRV": "Croácia", "NZL": "Nova Zelândia", "SWE": "Suécia", "POL": "Polônia", "MYS": "Malásia"}


def bonito(t):
    t = " ".join(p if p in ("e", "da", "do", "de") else p.capitalize() for p in t.strip().lower().split())
    return t


def somar_voos(texto, r=None):
    """{ano: {"meses": {mês}, "paises": {}, "cidades": {}}} dos embarques no Brasil para outro país."""
    r = {} if r is None else r
    for x in csv.reader(io.StringIO(texto), delimiter=";"):
        if len(x) < 21 or x[17] != "INTERNACIONAL" or x[9] != "BRASIL" or x[15] in ("BRASIL", ""):
            continue
        n = int(x[19] or 0) + int(x[20] or 0)
        a = r.setdefault(x[3], {"paises": {}, "cidades": {}, "meses": {}})
        p, c = PAIS.get(x[15], bonito(x[15])), x[12].split(",")[0].strip()
        c = f"{CIDADE.get(c, bonito(c))} ({p})"
        m = int(x[4])
        for d, k in ((a["paises"], p), (a["cidades"], c)):
            d.setdefault(k, [0] * 12)[m - 1] += n
        a["meses"][m] = a["meses"].get(m, 0) + n
    return r


def ultimo_mes(d):
    """Último mês do ano mais novo; um mês com menos da metade do ano anterior ainda está incompleto na ANAC."""
    a = max(d)
    m = max(d[a]["meses"])
    if m > 1 and d[a]["meses"][m] < d.get(str(int(a) - 1), {"meses": {}})["meses"].get(m, 0) / 2:
        m -= 1
    return a, m


def recente(antes, dias):
    return bool(antes.get("dia")) and (agora().date() - date.fromisoformat(antes["dia"])).days < dias


def voos(r):
    antes = r.get("voos", {})
    if recente(antes, 4) and antes.get("versao") == 1:  # dado mensal em arquivo grande: não baixa todo dia
        return f"até {antes['ate']}"
    t = baixar(ANAC, cabecalhos={"Range": f"bytes=-{TAMANHO}"}, espera=60, tentativas=2)
    if len(t) > TAMANHO + 10:
        raise RuntimeError("a ANAC mandou o arquivo inteiro")
    d = somar_voos(t.split("\n", 1)[1])
    atual, mes = ultimo_mes(d)
    ano, ant, ate = int(atual), str(int(atual) - 1), f"{atual}-{mes:02}"
    if min(d) >= ant:
        raise RuntimeError("trecho do arquivo não cobre o ano anterior")
    anual = antes.get("anual", {})
    for a in sorted(d)[1:]:  # o primeiro ano do trecho vem cortado
        anual[a] = {p: sum(v) for p, v in sorted(d[a]["paises"].items(), key=lambda q: -sum(q[1])) if sum(v)}
    igual = lambda k: {n: [sum(v[:mes]), sum(d[ant][k].get(n, [0] * 12)[:mes])] for n, v in sorted(d[atual][k].items(), key=lambda q: -sum(q[1][:mes]))}
    r["voos"] = {"versao": 1, "dia": agora().date().isoformat(), "ate": ate, "ano": ano, "mes": mes, "paises": igual("paises"), "cidades": dict(list(igual("cidades").items())[:20]), "anual": dict(sorted(anual.items())),
                 "total": [sum(d[a]["meses"].get(m, 0) for m in range(1, mes + 1)) for a in (atual, ant)]}
    return f"até {ate}"


def ler_gasto(texto):
    """{ano: {sigla: US$ milhões}}, valores já conciliados com o que o outro país declara."""
    g = {}
    for x in csv.DictReader(io.StringIO(texto)):
        if x["ADJUSTMENT"] == "B" and x["OBS_VALUE"]:
            g.setdefault(x["TIME_PERIOD"], {})[x["COUNTERPART_AREA"]] = round(float(x["OBS_VALUE"]), 1)
    return g


def ocde(r):
    antes = r.get("ocde", {})
    if recente(antes, 7) and antes.get("gasto"):  # dado anual: uma consulta por semana basta
        return f"gasto até {max(antes['gasto'])}"
    g = ler_gasto(baixar(OCDE + "OECD.SDD.TPS,DSD_BATIS@DF_BATIS,/BRA..M..SD....?startPeriod=2015", cabecalhos=CSV_OCDE, espera=90, tentativas=2))
    gasto = {a: {"total": v["W"], "paises": {OCDE_PAIS[p]: x for p, x in sorted(v.items(), key=lambda q: -q[1]) if p in OCDE_PAIS}} for a, v in sorted(g.items())}
    cheg = {}
    ini = agora().year - 5
    for x in csv.DictReader(io.StringIO(baixar(OCDE + f"OECD.CFE.TOU,DSD_TOURISM_INTER@DF_INBOUND,/all?startPeriod={ini}", cabecalhos=CSV_OCDE, espera=90, tentativas=2))):
        if x["COUNTERPART_AREA"] == "BRA" and x["VISITOR_TYPE"] == "OVERNIGHT" and x["OBS_VALUE"] and x["REF_AREA"] in OCDE_PAIS:
            cheg.setdefault(OCDE_PAIS[x["REF_AREA"]], {})[x["TIME_PERIOD"]] = int(float(x["OBS_VALUE"]))
    r["ocde"] = {"dia": agora().date().isoformat(), "gasto": gasto, "chegadas": cheg}
    return f"gasto até {max(gasto)}, chegadas em {len(cheg)} países"


def motivos(sgs, r):
    r["motivos"] = {k: {d[:7]: v for d, v in sgs(c, "01/01/2014")} for k, c in MOTIVOS.items()}
    return f"até {max(r['motivos']['turismo'])}"
