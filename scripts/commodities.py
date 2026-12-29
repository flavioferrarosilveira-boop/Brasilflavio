"""Commodities e recursos naturais: produção, comércio, consumo e uso na indústria, no Brasil, no G20 e no BRICS.
Fontes: USDA (agro no mundo), IBGE (safra), Conab (oferta e demanda), ANP (petróleo e gás), USGS (minérios), MDIC (comércio), Energy Institute via Our World in Data (energia no mundo) e Banco Mundial."""
import csv, io, re, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import quote
from comum import agora, baixar, baixar_json, gravar, ler
from social import bytes_de

PSD = "https://apps.fas.usda.gov/psdonline/downloads/psd_alldata_csv.zip"
OWID = "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv"
ANP = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
CONAB = "https://portaldeinformacoes.conab.gov.br/downloads/arquivos/OfertaDemanda.txt"
USGS = "https://www.sciencebase.gov/catalog/items?q=%22mineral+commodity+summaries+{}+data+release%22&format=json&max=20&fields=title,files"
MDIC = "https://api-comexstat.mdic.gov.br/general"
IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados/6588/periodos/{}/variaveis/35?localidades=N1[all]&classificacao=48[all]"
BM = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=3000&date=2012:{}"

# chave: (nome no USDA, fator para milhões de toneladas, linhas somadas como uso na indústria, linhas de ração, conta por safra?)
AGRO = {"soja": ("Oilseed, Soybean", 1e-3, ["Crush"], ["Feed Waste Dom. Cons."], True), "milho": ("Corn", 1e-3, ["FSI Consumption"], ["Feed Dom. Consumption"], True),
        "trigo": ("Wheat", 1e-3, ["FSI Consumption"], ["Feed Dom. Consumption"], True), "arroz": ("Rice, Milled", 1e-3, [], [], True),
        "algodao": ("Cotton", 0.2177243e-3, ["Domestic Use"], [], True), "cafe": ("Coffee, Green", 0.06e-3, ["Rst,Ground Dom. Consum", "Soluble Dom. Cons."], [], True),
        "acucar": ("Sugar, Centrifugal", 1e-3, [], [], True), "laranja": ("Oranges, Fresh", 1e-3, ["For Processing"], [], True),
        "farelo": ("Meal, Soybean", 1e-3, [], ["Feed Waste Dom. Cons."], True), "oleo": ("Oil, Soybean", 1e-3, ["Industrial Dom. Cons."], [], True),
        "bovina": ("Meat, Beef and Veal", 1e-3, [], [], False), "frango": ("Meat, Chicken", 1e-3, [], [], False), "suina": ("Meat, Swine", 1e-3, [], [], False),
        "leite": ("Dairy, Milk, Fluid", 1e-3, ["Factory Use Consum."], ["Feed Use Dom. Consum."], False)}
CONSUMO = ("Domestic Consumption", "Domestic Use", "Total Disappearance")
NOMES_EN = {"Argentina": "ARG", "Australia": "AUS", "Brazil": "BRA", "Canada": "CAN", "China": "CHN", "France": "FRA", "Germany": "DEU", "India": "IND", "Indonesia": "IDN", "Italy": "ITA", "Japan": "JPN",
            "Mexico": "MEX", "Russia": "RUS", "Saudi Arabia": "SAU", "South Africa": "ZAF", "Korea, South": "KOR", "Korea, Republic of": "KOR", "Turkey": "TUR", "Türkiye": "TUR", "United Kingdom": "GBR",
            "United States": "USA", "European Union": "EUU", "Egypt": "EGY", "Ethiopia": "ETH", "Iran": "IRN", "United Arab Emirates": "ARE"}
MEMBROS_UE = {"Austria", "Belgium (without Luxembourg)", "Belgium-Luxembourg", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece", "Hungary",
              "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"}
# chave: (capítulo no USGS, linha de produção, linha de reservas, fator para mil toneladas)
MINERIOS = {"ferro": ("IRON ORE", "Mine production: Usable ore", "Reserves (million metric tons): Crude ore", 1), "bauxita": ("BAUXITE AND ALUMINA", "Bauxite, mine production", "Bauxite reserves", 1),
            "niobio": ("NIOBIUM (COLUMBIUM)", "Mine production", "Reserves", 1e-3), "manganes": ("MANGANESE", "Mine production", "Reserves", 1), "ouro": ("GOLD", "Mine production", "Reserves", 1e-3),
            "niquel": ("NICKEL", "Mine production", "Reserves", 1e-3), "estanho": ("TIN", "Mine production", "Reserves", 1e-3), "litio": ("LITHIUM", "Mine production", "Reserves", 1e-3),
            "terras_raras": ("RARE EARTHS", "Mine production", "Reserves", 1e-3), "grafita": ("GRAPHITE (NATURAL)", "Mine production", "Reserves", 1e-3), "fosfato": ("PHOSPHATE ROCK", "Mine production", "Reserves", 1),
            "potassio": ("POTASH", "Mine production", "Reserves: K2O equivalent", 1), "tantalo": ("TANTALUM", "Mine production", "Reserves", 1e-3)}
CADEIAS = {"gusa": ("IRON AND STEEL", "Pig iron", 1000), "aco": ("IRON AND STEEL", "Raw steel", 1000), "alumina": ("BAUXITE AND ALUMINA", "Alumina, refinery production", 1), "aluminio": ("ALUMINUM", "Smelter production", 1)}
# começo do código de cada mercadoria no comércio exterior (sistema harmonizado, 6 dígitos)
COMERCIO = {"soja": ["1201"], "milho": ["1005"], "trigo": ["1001"], "arroz": ["1006"], "algodao": ["5201"], "cafe": ["0901"], "acucar": ["1701"], "suco": ["200911", "200912", "200919"], "farelo": ["2304"],
            "oleo": ["1507"], "bovina": ["0201", "0202"], "frango": ["0207"], "suina": ["0203"], "leite": ["0401", "0402"], "tabaco": ["2401"], "cacau": ["18"], "etanol": ["2207"], "borracha": ["4001"], "pescado": ["03"],
            "celulose": ["47"], "madeira": ["44"], "petroleo": ["270900"], "derivados": ["2710"], "gas": ["271111", "271121"], "carvao": ["2701"], "ferro": ["2601"], "cobre": ["2603"], "manganes": ["2602"], "bauxita": ["2606"],
            "alumina": ["2818"], "aluminio": ["7601"], "niobio": ["720293"], "ouro": ["7108"], "niquel": ["2604", "7501", "7502"], "estanho": ["2609", "8001"], "grafita": ["2504"], "fosfato": ["2510"], "potassio": ["3104"],
            "adubos": ["3102", "3103", "3105"], "terras_raras": ["2846", "280530"], "aco": ["7206", "7207", "7208", "7209", "721", "722"], "gusa": ["7201"], "litio": ["283691", "253090"]}
RECURSOS = {"floresta": "AG.LND.FRST.K2", "lavoura": "AG.LND.ARBL.HA", "agua": "ER.H2O.INTR.K3", "renda": "NY.GDP.TOTL.RT.ZS",
            "x_alimentos": "TX.VAL.FOOD.ZS.UN", "x_materias": "TX.VAL.AGRI.ZS.UN", "x_combustiveis": "TX.VAL.FUEL.ZS.UN", "x_minerios": "TX.VAL.MMTL.ZS.UN"}
MES = {m: i for i, m in enumerate(("JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"), 1)}
TWH_MTEP = 11.63


def ano_base(hoje, safra):
    """Último ano fechado; na safra, a que terminou no meio do ano corrente (em dez/2026, a 2025/26)."""
    return hoje.year - 1 - (1 if safra and hoje.month < 7 else 0)


def ler_psd(linhas, hoje):
    """{produto: {ano, br: {ano: [produção, importação, exportação, consumo, indústria, ração, estoque]}, paises: {ISO: [prod, cons, exp, imp]}, mundo, posto}} em milhões de toneladas."""
    por_nome = {v[0]: k for k, v in AGRO.items()}
    d = {k: {} for k in AGRO}
    for x in linhas:
        k = por_nome.get(x["Commodity_Description"])
        if k and int(x["Market_Year"]) >= 2010:
            d[k].setdefault(int(x["Market_Year"]), {}).setdefault(x["Country_Name"], {})[x["Attribute_Description"]] = float(x["Value"])
    r = {}
    for k, (_, f, ind, rac, safra) in AGRO.items():
        a = ano_base(hoje, safra)
        while a not in d[k] or not d[k][a].get("Brazil", {}).get("Production"):
            a -= 1
            if a < 2015:
                raise RuntimeError(f"{k}: sem Brasil no USDA")

        def cons(q):
            c = next((q[n] for n in CONSUMO if q.get(n)), None)
            return c if c is not None else sum(q.get(n, 0) for n in ("Fresh Dom. Consumption", "For Processing"))
        v = lambda q: [round(z * f, 4) for z in (q.get("Production", 0), q.get("Imports", 0), q.get("Exports", 0), cons(q), sum(q.get(n, 0) for n in ind), sum(q.get(n, 0) for n in rac), q.get("Ending Stocks", 0))]
        ue = "European Union" in d[k][a]
        p = {n: q for n, q in d[k][a].items() if not (ue and n in MEMBROS_UE)}
        soma = [round(sum(z) * f, 4) for z in zip(*((q.get("Production", 0), cons(q), q.get("Exports", 0), q.get("Imports", 0)) for q in p.values()))]
        ordem = lambda n: 1 + sum(q.get(n, 0) > p["Brazil"].get(n, 0) for q in p.values())
        r[k] = {"ano": a, "safra": safra, "br": {str(y): v(q["Brazil"]) for y, q in sorted(d[k].items()) if "Brazil" in q and y <= a}, "mundo": soma, "posto": [ordem("Production"), ordem("Exports")],
                "paises": {NOMES_EN[n]: [round(z * f, 4) for z in (q.get("Production", 0), cons(q), q.get("Exports", 0), q.get("Imports", 0))] for n, q in p.items() if n in NOMES_EN}}
    return r


def agro(r):
    z = zipfile.ZipFile(io.BytesIO(bytes_de(PSD, 120)))
    r["agro"] = ler_psd(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="latin1")), agora().date())
    return f"{len(r['agro'])} produtos, safra {r['agro']['soja']['ano']}/{str(r['agro']['soja']['ano'] + 1)[2:]}"


def conab(r):
    n = lambda x: float(x.replace(",", ".") or 0)
    q = {}
    for l in baixar(CONAB, codificacao="latin1").splitlines()[1:]:
        c = [x.strip() for x in l.split(";")]
        q.setdefault(c[0].capitalize(), []).append([c[2], *[round(n(x) / 1000, 3) for x in c[3:9]]])
    q = {k: sorted(v)[-6:] for k, v in q.items()}
    if len(q) < 4:
        raise RuntimeError("tabela da Conab incompleta")
    r["conab"] = q
    return "safra " + max(v[-1][0] for v in r["conab"].values())


def safra(r):
    """Estimativa do IBGE para a colheita do ano, com a do ano anterior. O mês mais novo sai perto do dia 10 do mês seguinte."""
    meses = [x["id"] for x in baixar_json("https://servicodados.ibge.gov.br/api/v3/agregados/6588/periodos")]
    m = max(meses)
    a = str(int(m[:4]) - 1) + "12"

    def le(p):
        d = baixar_json(IBGE.format(p))[0]["resultados"]
        return {next(iter(x["classificacoes"][0]["categoria"].values())): float(v) for x in d for v in x["series"][0]["serie"].values() if v.replace(".", "").isdigit()}
    x, y = le(m), le(a)
    junta = {}
    for k, v in x.items():
        n = k.split(" ", 1)[1].split(" (")[0].strip() if k[0].isdigit() else k
        q = junta.setdefault(n, [0, 0])
        q[0] += v
        q[1] += y.get(k, 0)
    if len(junta) < 15:
        raise RuntimeError("safra do IBGE incompleta")
    r["safra"] = {"mes": f"{m[:4]}-{m[4:]}", "itens": {k: v for k, v in junta.items() if v[0]}}
    return "estimativa de " + r["safra"]["mes"]


def soma_mes(texto, coluna, filtro=lambda x: True):
    """{AAAA-MM: soma} de uma planilha da ANP."""
    s = {}
    for x in csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";"):
        if filtro(x) and x[coluna]:
            m = f"{x['ANO']}-{MES[x['MÊS'][:3]]:02d}"
            s[m] = s.get(m, 0) + float(x[coluna].replace(",", "."))
    return {m: round(v) for m, v in sorted(s.items()) if m >= "2010-01"}


def petroleo(r):
    """Petróleo em m³ e gás em mil m³, por mês. Os nomes dos arquivos mudam com o ano, por isso saem das páginas."""
    links = {}
    for p in ("producao-de-petroleo-e-gas-natural-por-estado-e-localizacao", "processamento-de-petroleo-e-producao-de-derivados", "importacoes-e-exportacoes"):
        for u in re.findall(r'https://www\.gov\.br/anp[^"]*\.csv', baixar(ANP + p)):
            links[re.sub(r"-?\d{4}-\d{4}", "", u.split("/")[-1])] = u
    b = lambda n: baixar(links[n], codificacao="utf-8")
    prod, proc, ie, gdisp, gprod, gimp = (b(n + ".csv") for n in ("producao-petroleo-m3", "processamento-petroleo-m3", "importacoes-exportacoes-petroleo", "gn-disponivel-1000m3", "producao-gas-natural-1000m3", "importacao-gas-natural"))
    o = {"producao": soma_mes(prod, "PRODUÇÃO"), "refino": soma_mes(proc, "PROCESSADO", lambda x: x["MATÉRIA PRIMA"].startswith("PETR")),
         "refino_importado": soma_mes(proc, "PROCESSADO", lambda x: x["MATÉRIA PRIMA"] == "PETRÓLEO IMPORTADO"),
         "importacao": soma_mes(ie, "IMPORTADO / EXPORTADO", lambda x: x["OPERAÇÃO COMERCIAL"].startswith("IMP")), "exportacao": soma_mes(ie, "IMPORTADO / EXPORTADO", lambda x: x["OPERAÇÃO COMERCIAL"].startswith("EXP"))}
    g = {"producao": soma_mes(gprod, "PRODUÇÃO"), "disponivel": soma_mes(gdisp, "DISPONÍVEL"), "importacao": soma_mes(gimp, "IMPORTADO")}
    for q in (o, g):  # meses futuros vêm com zero
        ate = min(max(m for m, v in s.items() if v) for s in q.values())
        for k in q:
            q[k] = {m: v for m, v in q[k].items() if m <= ate}
        q["ate"] = ate
    r["petroleo"], r["gas"] = o, g
    return f"até {o['ate']}"


def ler_energia(t):
    """{fonte: {ano, paises: {ISO: [produção, consumo]}, br}}. Quem só consome, como o Japão, vem sem produção: fica null, não zero."""
    ids = set(NOMES_EN.values())
    q = {}
    for x in t:
        iso = x["iso_code"] or ("MUNDO" if x["country"] == "World" else "")
        if iso in ids | {"MUNDO"} and x["year"] >= "2010":
            for k, n in (("petroleo", "oil"), ("gas", "gas"), ("carvao", "coal")):
                par = [round(float(x[n + c]) / TWH_MTEP, 2) if x[n + c] else None for c in ("_production", "_consumption")]
                if par != [None, None]:
                    q.setdefault(k, {}).setdefault(x["year"], {})[iso] = par
    cheio = lambda p: sum(z[0] is not None for z in p.values()) > 15
    return {k: {"ano": (a := max(y for y in v if cheio(v[y]))), "paises": v[a], "br": {y: v[y].get("BRA") for y in sorted(v)}} for k, v in q.items()}


def energia(r):
    r["energia"] = ler_energia(csv.DictReader(io.StringIO(baixar(OWID, espera=120))))
    return "ano " + r["energia"]["petroleo"]["ano"]


def ler_usgs(linhas):
    n = lambda x: float(x.replace(",", "")) if x.replace(",", "").replace(".", "").isdigit() else None
    mundo = [x for x in linhas if x["Section"].startswith("World")]
    r, cadeia = {}, {}
    for k, (cap, prod, res, f) in MINERIOS.items():
        q = [x for x in mundo if x["MCS chapter"] == cap]
        ano = max(x["Year"] for x in q if x["Statistics_detail"] == prod)

        def tabela(det, a, fator):
            s = {}
            for x in q:
                if re.sub(r"[:,] rounded$", "", x["Statistics_detail"]) == det and x["Year"] == a and (v := n(x["Value"])) is not None:
                    c = "MUNDO" if x["Country"].startswith("World total") else NOMES_EN.get(x["Country"], x["Country"])
                    s[c] = round(v * fator, 4)
            return s
        fr = 1000 if "million" in res else f
        p, rs = tabela(prod, ano, f), tabela(res, ano, fr)
        posto = lambda s: 1 + sum(v > s["BRA"] for c, v in s.items() if c not in ("MUNDO", "Other countries")) if s.get("BRA") else None
        r[k] = {"ano": ano, "producao": p, "reservas": rs, "posto": [posto(p), posto(rs)], "antes": tabela(prod, str(int(ano) - 1), f).get("BRA")}
    for k, (cap, det, f) in CADEIAS.items():
        for x in mundo:
            if x["MCS chapter"] == cap and x["Statistics_detail"] == det and x["Country"] == "Brazil" and n(x["Value"]) is not None:
                cadeia.setdefault(k, {})[x["Year"]] = n(x["Value"]) * f
    return r, cadeia


def minerios(r):
    for a in (agora().year + 1, agora().year, agora().year - 1):
        it = next((i for i in baixar_json(USGS.format(a))["items"] if i["title"].startswith(f"Mineral Commodity Summaries {a} Data Release")), None)
        f = next((f for f in (it or {}).get("files", []) if f["name"].endswith("Commodities_Data.csv")), None)
        if f:
            break
    else:
        raise RuntimeError("USGS sem arquivo do ano")
    if r.get("arquivo_usgs") != f["url"] or not r.get("minerios"):
        r["minerios"], r["cadeia"] = ler_usgs(list(csv.DictReader(io.StringIO(bytes_de(f["url"]).decode("cp1252")))))
        r["arquivo_usgs"] = f["url"]
    return f"relatório de {a}, {len(r['minerios'])} minérios"


def ler_comercio(lst):
    """{mercadoria: [US$ milhões, mil toneladas]} mais o total geral."""
    s = {k: [0, 0] for k in COMERCIO} | {"total": [0, 0]}
    ini = sorted(((p, k) for k, ps in COMERCIO.items() for p in ps), key=lambda x: -len(x[0]))
    for x in lst:
        v = (float(x["metricFOB"]) / 1e6, float(x["metricKG"]) / 1e6)
        for k in {next((k for p, k in ini if x["subHeadingCode"].startswith(p)), None), "total"} - {None}:
            s[k][0] += v[0]
            s[k][1] += v[1]
    return {k: [round(v[0], 2), round(v[1], 3)] for k, v in s.items()}


def comercio(r):
    fim = baixar_json(MDIC + "/dates/updated")["data"]
    ano, mes = int(fim["year"]), int(fim["monthNumber"])
    c = r.get("comercio", {})
    if (c.get("ano"), c.get("mes")) == (ano, mes) and c.get("dia", "") > str(date.fromordinal(agora().date().toordinal() - 7)):
        return f"até {mes:02d}/{ano}"
    q = {}
    for fluxo in ("export", "import"):
        for nome, de, ate in (("agora", f"{ano}-01", f"{ano}-{mes:02d}"), ("antes", f"{ano - 1}-01", f"{ano - 1}-{mes:02d}"), ("fechado", f"{ano - 1}-01", f"{ano - 1}-12")):
            lst = baixar_json(MDIC + "?language=pt", {"flow": fluxo, "monthDetail": False, "period": {"from": de, "to": ate}, "filters": [], "details": ["subHeading"], "metrics": ["metricFOB", "metricKG"]}, espera=120)["data"]["list"]
            if len(lst) < 3000:
                raise RuntimeError(f"comércio incompleto: {len(lst)} linhas")
            q.setdefault(fluxo, {})[nome] = ler_comercio(lst)
    r["comercio"] = {"ano": ano, "mes": mes, "dia": str(agora().date()), **q}
    return f"até {mes:02d}/{ano}"


def recursos(r):
    paises = sorted(set(NOMES_EN.values()) | {"WLD"})

    def um(par):
        d, s = baixar_json(BM.format(";".join(paises), par[1], agora().year))[1] or [], {}
        for x in d:
            if x["value"] is not None and x["date"] > s.get(x["countryiso3code"], ["0"])[0]:
                s[x["countryiso3code"]] = [x["date"], round(x["value"], 2)]
        return par[0], s
    with ThreadPoolExecutor(4) as ex:
        r["recursos"] = r.get("recursos", {}) | {k: s for k, s in ex.map(um, RECURSOS.items()) if s}
    return f"{len(r['recursos'])} indicadores"


FONTES = (("USDA: produção e consumo agrícola no mundo", agro), ("Conab: oferta e demanda de grãos", conab), ("IBGE: safra do ano", safra), ("ANP: petróleo e gás", petroleo), ("Energy Institute: energia no mundo", energia),
          ("USGS: produção e reservas de minérios", minerios), ("MDIC: exportação e importação de commodities", comercio), ("Banco Mundial: recursos naturais", recursos))


def coletar(status):
    r = ler("commodities.json") or {}

    def um(par):
        try:
            status(par[0], True, par[1](r))
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(par[0], False, str(e) or repr(e))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(um, FONTES))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("commodities.json", r)
