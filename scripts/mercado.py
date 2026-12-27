"""Bolsa (B3; reserva: Ipeadata) e risco do país: nota de crédito e juros de 10 anos (Tesouro) e o antigo EMBI+ (Ipeadata)."""
import base64, csv, html, http.cookiejar, io, json, re, time, urllib.request
from datetime import date, timedelta
from comum import UA, agora, baixar, baixar_json, gravar, ler

B3 = "https://sistemaswebb3-listados.b3.com.br/indexStatisticsProxy/IndexCall/GetPortfolioDay/"
IPEA = "https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='{}')"
NOTAS = "https://sisweb.tesouro.gov.br/apex/f?p=2810:2"
TITULOS = "https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/precotaxatesourodireto.csv"
PAPEIS = {"Tesouro Prefixado com Juros Semestrais": "prefixado", "Tesouro IPCA+ com Juros Semestrais": "ipca"}
INICIO = 2010
MESES = dict(zip("JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split(), range(1, 13)))
ESCALA = "AAA AA+ AA AA- A+ A A- BBB+ BBB BBB- BB+ BB BB- B+ B B- CCC+ CCC CCC- CC C D".split()
MOODYS = dict(zip("Aaa Aa1 Aa2 Aa3 A1 A2 A3 Baa1 Baa2 Baa3 Ba1 Ba2 Ba3 B1 B2 B3 Caa1 Caa2 Caa3 Ca C".split(), ESCALA))


def degraus(nota):
    """Quantos degraus faltam para o selo de bom pagador (BBB-). Zero ou menos: já tem o selo."""
    n = MOODYS.get(nota, nota).replace(" (low)", "-").replace(" (high)", "+")
    return ESCALA.index(n) - ESCALA.index("BBB-") if n in ESCALA else None


def bolsa_b3(d, ano):
    """{dia: pontos} a partir da grade dia x mês da B3."""
    return {f"{ano}-{m:02}-{r['day']:02}": float(v.replace(".", "").replace(",", ".")) for r in d["results"] for m in range(1, 13) if (v := r.get(f"rateValue{m}"))}


def ipea(serie):
    return {q["VALDATA"][:10]: q["VALVALOR"] for q in baixar_json(IPEA.format(serie))["value"] if q["VALVALOR"] is not None}


def fim_de_mes(s):
    return {d[:7]: s[d] for d in sorted(s)}


def bolsa(antes):
    ano, mensal = agora().year, antes.get("mensal", {})
    historico = lambda: {d: v for d, v in ipea("GM366_IBVSP366").items() if int(d[:4]) >= INICIO}
    if f"{INICIO}-12" not in mensal or f"{ano - 2}-12" not in mensal:
        mensal = fim_de_mes(historico())
    try:
        dias = {}
        for a in (ano - 1, ano):  # a B3 recusa muitos pedidos seguidos; os anos anteriores vêm do Ipeadata
            pedido = base64.b64encode(json.dumps({"index": "IBOVESPA", "language": "pt-br", "year": str(a)}).encode()).decode()
            dias |= bolsa_b3(baixar_json(B3 + pedido), a)
        fonte = "B3"
    except Exception:
        dias, fonte = historico(), "Ipeadata"
    if len(dias) < 200 or min(dias.values()) <= 0:
        raise RuntimeError("Ibovespa: resposta incompleta")
    ultimo = max(dias)
    corte = (date.fromisoformat(ultimo) - timedelta(days=372)).isoformat()
    return {"fonte": fonte, "diario": {d: round(dias[d]) for d in sorted(dias) if d >= corte},
            "mensal": dict(sorted({m: round(v) for m, v in (mensal | fim_de_mes(dias)).items()}.items()))}


def ler_notas(t):
    r = []
    for linha in re.findall(r"<tr.*?</tr>", t, re.S):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in re.findall(r"<td.*?</td>", linha, re.S)]
        m = len(c) == 5 and re.fullmatch(r"(\d\d)-([A-Z]{3})-(\d\d)", c[0])
        if m and m[2] in MESES:
            r.append({"data": f"20{m[3]}-{MESES[m[2]]:02}-{m[1]}", "agencia": c[1], "nota": c[2], "acao": c[4], "degraus": degraus(c[2])})
    return sorted(r, key=lambda x: x["data"], reverse=True)


def notas():
    for i in range(3):  # a página só abre com cookies
        try:
            ab = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            with ab.open(urllib.request.Request(NOTAS, headers={"User-Agent": UA}), timeout=40) as x:
                r = ler_notas(x.read().decode("utf-8", "replace"))
            if len(r) >= 20 and {"Fitch", "Moody's", "Standard & Poor's"} <= {q["agencia"] for q in r}:
                return r
        except OSError:
            pass
        time.sleep(4 * (i + 1))
    raise RuntimeError("histórico de notas de crédito indisponível")


def juros(texto):
    """Taxa anual do título que vence mais perto de 10 anos, em cada dia."""
    dia = lambda s: date(int(s[6:]), int(s[3:5]), int(s[:2]))
    melhor = {p: {} for p in PAPEIS.values()}
    for r in csv.DictReader(io.StringIO(texto), delimiter=";"):
        p = PAPEIS.get(r["Tipo Titulo"])
        if p and int(r["Data Base"][6:]) >= INICIO and r["Taxa Compra Manha"]:
            a, v = dia(r["Data Base"]), dia(r["Data Vencimento"])
            x = (abs((v - a).days - 3652), v.isoformat(), float(r["Taxa Compra Manha"].replace(",", ".")))
            k = a.isoformat()
            if x[2] > 0 and (k not in melhor[p] or x < melhor[p][k]):
                melhor[p][k] = x
    saida = {}
    for p, s in melhor.items():
        if len(s) < 1000:
            raise RuntimeError(f"títulos do Tesouro: poucos dias ({p})")
        u = max(s)
        a = max(d for d in s if d <= (date.fromisoformat(u) - timedelta(days=365)).isoformat())
        saida[p] = {"data": u, "vence": s[u][1][:4], "taxa": s[u][2], "data_antes": a, "taxa_antes": s[a][2], "mensal": {m: x[2] for m, x in fim_de_mes(s).items()}}
    return saida


def coletar(status):
    antes = ler("mercado.json", {}) or {}
    novo, falhas = dict(antes), []
    partes = {"bolsa": lambda: bolsa(antes.get("bolsa", {})), "notas": notas, "juros": lambda: juros(baixar(TITULOS, codificacao="latin-1")),
              "embi": lambda: antes.get("embi") or {m: v for m, v in fim_de_mes(ipea("JPM366_EMBI366")).items() if m >= "2000"}}  # encerrado em 30/07/2024
    for nome, f in partes.items():
        try:
            novo[nome] = f()
        except Exception as e:
            falhas.append(f"{nome}: {e}")
    novo["gerado_em"] = agora().isoformat(timespec="minutes")
    if len(falhas) < len(partes):
        gravar("mercado.json", novo)
    if falhas:
        raise RuntimeError("; ".join(falhas))
    status("B3 e Tesouro: Bolsa e risco do país", True, f"Bolsa até {max(novo['bolsa']['diario'])} ({novo['bolsa']['fonte']}), juros até {novo['juros']['prefixado']['data']}")
