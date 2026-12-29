"""Moeda: o real contra outras moedas (Banco Central), dinheiro em circulação, inflação desde 1994 e poder de compra (FMI)."""
import csv, io
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from comum import agora, baixar, fmi, gravar, ler, numero

MOEDAS = {"USD": "Dólar dos EUA", "EUR": "Euro", "GBP": "Libra esterlina", "JPY": "Iene japonês", "CHF": "Franco suíço", "CNY": "Yuan chinês", "CAD": "Dólar canadense",
          "AUD": "Dólar australiano", "INR": "Rupia indiana", "RUB": "Rublo russo", "ZAR": "Rand sul-africano", "IDR": "Rupia indonésia", "SAR": "Rial saudita",
          "AED": "Dirham dos Emirados", "EGP": "Libra egípcia", "ETB": "Birr etíope", "IRR": "Rial iraniano", "ARS": "Peso argentino", "MXN": "Peso mexicano", "CLP": "Peso chileno",
          "COP": "Peso colombiano", "KRW": "Won sul-coreano", "TRY": "Lira turca"}
INICIO = "2014-12"  # antes disso o Banco Central não tem o arquivo com todas as moedas
URL = "https://www4.bcb.gov.br/Download/fechamento/{:%Y%m%d}.csv"
SERIES = {"papel": (1786, "Dinheiro em notas e moedas", "01/12/2001"), "base": (1788, "Base monetária", "01/12/2001"), "m1": (27791, "M1", "01/12/2001"), "m2": (27810, "M2", "01/12/2001"),
          "m4": (27815, "M4", "01/12/2001"), "pib": (4382, "PIB em 12 meses", "01/12/2001"), "ipca": (433, "IPCA do mês", "01/07/1994"),
          "minimo": (1619, "Salário mínimo", "01/07/1994"), "dolar": (3698, "Dólar, média do mês", "01/07/1994"), "real_efetivo": (11752, "Câmbio efetivo real", "01/07/1994")}


def ler_fechamento(texto):
    """{moeda: reais por unidade, cotação de venda} do arquivo diário do Banco Central."""
    r = {}
    for c in csv.reader(io.StringIO(texto), delimiter=";"):
        if len(c) >= 6 and c[3] in MOEDAS:
            r[c[3]] = numero(c[5])
    return r


def fechamento(limite):
    """Último dia útil até `limite` (fim de semana e feriado não têm arquivo)."""
    for n in range(10):
        d = limite - timedelta(days=n)
        if d.weekday() > 4:
            continue
        try:
            r = ler_fechamento(baixar(URL.format(d), tentativas=1, espera=25))
        except RuntimeError as e:
            if "404" in str(e):
                continue
            raise
        if r.get("USD"):
            return d.isoformat(), r
    raise RuntimeError(f"sem cotação perto de {limite}")


def cotacoes(r):
    hoje, mensal = agora().date(), r.get("mensal", {})
    y, m = map(int, INICIO.split("-"))
    pedir = []
    while (y, m) < (hoje.year, hoje.month):
        prox = date(y + m // 12, m % 12 + 1, 1)
        if f"{y}-{m:02}" not in mensal:
            pedir.append(prox - timedelta(days=1))
        y, m = prox.year, prox.month
    with ThreadPoolExecutor(4) as grupo:
        for alvo, (_, v) in zip(pedir, grupo.map(fechamento, pedir)):
            mensal[f"{alvo:%Y-%m}"] = v
    dia, atual = fechamento(hoje)
    ha1ano = fechamento(date(hoje.year - 1, hoje.month, min(hoje.day, 28)))
    r |= {"mensal": dict(sorted(mensal.items())), "dia": dia, "atual": atual, "dia_antes": ha1ano[0], "antes": ha1ano[1], "nomes": MOEDAS}


def coletar(sgs, status):
    r = ler("moeda.json", {}) or {}
    try:
        cotacoes(r)
        status("Banco Central: cotação de 23 moedas", True, f"até {r['dia']}")
    except Exception as e:
        status("Banco Central: cotação de 23 moedas", False, str(e))
    s, ruins = r.setdefault("series", {}), []
    for k, (cod, nome, ini) in SERIES.items():
        try:
            pts = sgs(cod, ini)
            if len(pts) < 100:
                raise RuntimeError("série curta demais")
            f = 1e-6 if k in ("papel", "base", "m1", "m2", "m4") else 1e-3 if k == "pib" else 1  # milhares ou milhões de reais -> R$ bilhões
            s[k] = {"nome": nome, "codigo": cod, "pontos": {d[:7]: round(v * f, 4) for d, v in pts}}
        except Exception as e:
            ruins.append(f"{nome}: {e}")
    status("Banco Central: dinheiro em circulação e preços", not ruins, "; ".join(ruins) or f"{len(s)} séries")
    try:  # preço médio do país em relação aos EUA = PIB em dólar / PIB pelo poder de compra
        nom, ppc, inf = fmi("NGDPD"), fmi("PPPGDP"), fmi("PCPIPCH")
        ate = agora().year
        r["ppc"] = {p: {a: round(nom[p][a] / ppc[p][a], 4) for a in nom[p] if 1995 <= int(a) <= ate and nom[p][a] and ppc.get(p, {}).get(a)} for p in PAISES if p in nom}
        r["inflacao"] = {p: {a: v for a, v in inf[p].items() if 1995 <= int(a) <= ate} for p in ("BRA", "USA")}
        r["nomes_paises"] = PAISES
        r["dolar_ppc"] = {a: v for a, v in fmi("PPPEX")["BRA"].items() if 1995 <= int(a) <= ate}
        status("FMI: poder de compra das moedas", True, f"{len(r['ppc'])} países")
    except Exception as e:
        status("FMI: poder de compra das moedas", False, str(e))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("moeda.json", r)


PAISES = {"BRA": "Brasil", "USA": "Estados Unidos", "CHN": "China", "IND": "Índia", "RUS": "Rússia", "ZAF": "África do Sul", "IDN": "Indonésia", "DEU": "Alemanha", "GBR": "Reino Unido",
          "JPN": "Japão", "CHE": "Suíça", "ARG": "Argentina", "MEX": "México", "CHL": "Chile", "COL": "Colômbia", "PRT": "Portugal", "TUR": "Turquia", "PRY": "Paraguai", "URY": "Uruguai"}
