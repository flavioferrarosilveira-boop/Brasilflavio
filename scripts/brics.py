"""BRICS: economia dos membros e parceiros (FMI e Banco Mundial) e o comércio do Brasil com eles (MDIC)."""
import threading
import time
from comum import agora, baixar_json, fmi, gravar, ler

# Composição conferida em 29/12/2026 (brics.br e declaração da cúpula de Nova Délhi, set/2026). O segundo item é o ano de entrada.
MEMBROS = {"BRA": ("Brasil", 2009), "RUS": ("Rússia", 2009), "IND": ("Índia", 2009), "CHN": ("China", 2009), "ZAF": ("África do Sul", 2011),
           "EGY": ("Egito", 2024), "ETH": ("Etiópia", 2024), "IRN": ("Irã", 2024), "ARE": ("Emirados Árabes Unidos", 2024),
           "SAU": ("Arábia Saudita", 2024), "IDN": ("Indonésia", 2025)}
PARCEIROS = {"BLR": ("Belarus", 2025), "BOL": ("Bolívia", 2025), "KAZ": ("Cazaquistão", 2025), "CUB": ("Cuba", 2025), "MYS": ("Malásia", 2025),
             "NGA": ("Nigéria", 2025), "THA": ("Tailândia", 2025), "UGA": ("Uganda", 2025), "UZB": ("Uzbequistão", 2025), "VNM": ("Vietnã", 2025)}
TODOS = MEMBROS | PARCEIROS
CONFERIDO = "2026-12-29"
FMI = {"pib": ("NGDPD", "PIB", "US$ bi", 0), "ppc": ("PPPGDP", "PIB pelo poder de compra", "US$ bi", 0), "populacao": ("LP", "População", "milhões", 1),
       "crescimento": ("NGDP_RPCH", "Crescimento do PIB", "%", 1), "pib_pc": ("NGDPDPC", "PIB por pessoa", "US$", 0),
       "pc_ppc": ("PPPPC", "PIB por pessoa pelo poder de compra", "US$", 0), "inflacao": ("PCPIPCH", "Inflação", "%", 1),
       "divida": ("GGXWDG_NGDP", "Dívida do governo", "% do PIB", 1)}
BM = {"terra": ("AG.LND.TOTL.K2", "Área de terra", "km²", 0), "agro": ("NV.AGR.TOTL.CD", "Produção da agropecuária", "US$", 0),
      "graos": ("AG.PRD.CREL.MT", "Produção de cereais", "t", 0), "industria": ("NV.IND.MANF.CD", "Produção da indústria de transformação", "US$", 0),
      "exportacao": ("NE.EXP.GNFS.CD", "Exportações de bens e serviços", "US$", 0), "reservas": ("FI.RES.TOTL.CD", "Reservas internacionais", "US$", 0),
      "renovavel": ("EG.ELC.RNEW.ZS", "Eletricidade de fontes renováveis", "%", 1)}
API = "https://api-comexstat.mdic.gov.br/general?language=pt"
INICIO = 2010
_vez = threading.Lock()


def economia(r, status, quais=TODOS, rotulo="BRICS", fmi_quais=FMI, bm_quais=BM):
    ano, ok = agora().year, 0
    for k, (cod, nome, un, casas) in fmi_quais.items():
        try:
            v = fmi(cod)
            r["metricas"][k] = {"nome": nome, "unidade": un, "casas": casas, "fonte": "FMI, World Economic Outlook", "url": f"https://www.imf.org/external/datamapper/{cod}@WEO",
                                "paises": {p: {a: round(x, 3) for a, x in v[p].items() if INICIO <= int(a) <= ano + 5 and x is not None} for p in [*quais, "WEOWORLD"] if p in v}}
            ok += 1
        except Exception as e:
            status(f"{rotulo}, FMI: {nome}", False, str(e))
    for k, (cod, nome, un, casas) in bm_quais.items():
        try:
            d = baixar_json(f"https://api.worldbank.org/v2/country/{';'.join([*quais, 'WLD'])}/indicator/{cod}?format=json&mrnev=1&per_page=100")[1]
            r["metricas"][k] = {"nome": nome, "unidade": un, "casas": casas, "fonte": "Banco Mundial", "url": f"https://data.worldbank.org/indicator/{cod}",
                                "paises": {x["countryiso3code"].replace("WLD", "WEOWORLD"): {x["date"]: x["value"]} for x in d if int(x["date"]) >= ano - 8}}
            ok += 1
        except Exception as e:
            status(f"{rotulo}, Banco Mundial: {nome}", False, str(e))
    status(f"{rotulo}: economia dos países (FMI e Banco Mundial)", ok > 0, f"{ok} de {len(fmi_quais) + len(bm_quais)} indicadores")


def pedir(fluxo, de, ate, detalhes, filtros=()):
    with _vez:  # BRICS e Mercosul rodam ao mesmo tempo: um pedido por vez ao MDIC
        time.sleep(1)
        return baixar_json(API, {"flow": fluxo, "monthDetail": False, "period": {"from": de, "to": ate}, "filters": list(filtros), "details": detalhes, "metrics": ["metricFOB"]}, espera=120)["data"]["list"]


VERSAO = 3  # muda quando muda o que se guarda, para ler tudo de novo


def codigos():
    """Código de cada país no MDIC. Fica como texto: enviado como número, "063" vira 63 e o MDIC ignora o país sem avisar."""
    return {x["text"]: str(x["id"]) for x in baixar_json("https://api-comexstat.mdic.gov.br/tables/countries")["data"]["list"]}


def comercio(r, status, todos=TODOS, membros=MEMBROS, rotulo="BRICS", extras=None):
    fim = baixar_json("https://api-comexstat.mdic.gov.br/general/dates/updated")["data"]
    ano, mes = int(fim["year"]), int(fim["monthNumber"])
    if r.get("comercio", {}).get("ate") == f"{ano}-{mes:02}" and r["comercio"].get("versao") == VERSAO:
        return status(f"{rotulo}: comércio com o Brasil (MDIC)", True, f"até {mes:02}/{ano}")
    codigo = codigos()
    sigla = {n: p for p, (n, _) in todos.items() if p != "BRA"}
    faltam = [n for n in sigla if n not in codigo]
    if faltam:
        raise RuntimeError(f"país com outro nome no MDIC: {faltam}")
    c = {"versao": VERSAO, "ano": ano, "mes": mes, "ate": f"{ano}-{mes:02}", "anual": {}, "igual": {}, "produtos": {}}
    for fluxo in ("export", "import"):
        anual = c["anual"][fluxo] = {}
        # anos fechados e ano corrente em pedidos separados: o MDIC aplica os meses do período a todos os anos
        for x in pedir(fluxo, f"{INICIO}-01", f"{ano - 1}-12", ["country"]) + pedir(fluxo, f"{ano}-01", f"{ano}-{mes:02}", ["country"]):
            v, y = float(x["metricFOB"]) / 1e6, x["year"]
            t = anual.setdefault("total", {})
            t[y] = round(t.get(y, 0) + v, 3)
            if x["country"] in sigla:
                anual.setdefault(sigla[x["country"]], {})[y] = round(v, 3)
        # mesmos meses do ano anterior, para comparar igual com igual
        igual = c["igual"][fluxo] = {}
        for x in pedir(fluxo, f"{ano - 1}-01", f"{ano - 1}-{mes:02}", ["country"]):
            v = float(x["metricFOB"]) / 1e6
            igual["total"] = round(igual.get("total", 0) + v, 3)
            if x["country"] in sigla:
                igual[sigla[x["country"]]] = round(v, 3)
        prod = {}
        for x in pedir(fluxo, f"{ano}-01", f"{ano}-{mes:02}", ["country", "heading"], [{"filter": "country", "values": [codigo[n] for n in sigla]}]):
            prod.setdefault(sigla[x["country"]], []).append([x["headingCode"], x["heading"], round(float(x["metricFOB"]) / 1e6, 3)])
        faltou = [p for p in sigla.values() if anual.get(p, {}).get(str(ano), 0) > 1 and p not in prod]
        if faltou:
            raise RuntimeError(f"o MDIC não devolveu os produtos de {faltou}")
        grupo = {}
        for p, lst in prod.items():
            for cod, nome, v in lst:
                g = grupo.setdefault(cod, [cod, nome, 0, 0])
                g[2 if p in membros else 3] += v
        c["produtos"][fluxo] = {"paises": {p: sorted(l, key=lambda q: -q[2])[:8] for p, l in prod.items()},
                                "grupo": [[a, b, round(m, 1), round(q, 1)] for a, b, m, q in sorted(grupo.values(), key=lambda q: -q[2] - q[3])[:25]]}
    if extras:
        extras(c, [codigo[todos[p][0]] for p in membros if p != "BRA"])
    r["comercio"] = c
    status(f"{rotulo}: comércio com o Brasil (MDIC)", True, f"até {mes:02}/{ano}")


def coletar(status):
    r = ler("brics.json", {}) or {}
    r |= {"gerado_em": agora().isoformat(timespec="minutes"), "ano_ref": str(agora().year), "conferido": CONFERIDO,
          "paises": {p: {"nome": n, "desde": a, "grupo": "membro" if p in MEMBROS else "parceiro"} for p, (n, a) in TODOS.items()}}
    r.setdefault("metricas", {})
    economia(r, status)
    try:
        comercio(r, status)
    except Exception as e:
        status("BRICS: comércio com o Brasil (MDIC)", False, str(e))
    gravar("brics.json", r)
