"""Programas sociais: quanto se gasta (Tesouro), quem recebe (Ministério do Desenvolvimento Social) e comparação com outros países (Banco Mundial)."""
import html, io, json, re, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import urlencode
import urllib.request
from comum import UA, agora, baixar_json, gravar, ler

CKAN = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=resultado-do-tesouro-nacional"
MDS = "https://aplicacoes.mds.gov.br/sagi/servicos/misocial?"
BM = "https://api.worldbank.org/v2/country/{}/indicator/{}?format=json&per_page=3000&date=2012:{}"
# nome da linha na tabela 1.2 do Tesouro -> chave; a ordem dos códigos muda, os nomes não
LINHAS = {r"^4\.1\.1 Benefícios Previdenciários - Urbano": "inss_urbano", r"^4\.1\.2 Benefícios Previdenciários - Rural": "inss_rural",
          r"^4\.3\.01\.1 Abono": "abono", r"^4\.3\.01\.2 Seguro Desemprego": "seguro", r"^4\.3\.01\.2\.1 .*Seguro Defeso": "defeso",
          r"^4\.3\.05\s+Benefícios de Prestação Continuada": "bpc", r"^4\.4\.1\.2 Bolsa Família": "bolsa", r"^4\.4\.2\.8 Assistência Social": "assistencia",
          r"^4\. DESPESA TOTAL": "total"}
CAMPOS = {"familias": "qtd_familias_beneficiarias_bolsa_familia_i", "pessoas": "qtd_pessoas_beneficiarias_bolsa_familia_i", "valor": "valor_repassado_bolsa_familia_f",
          "criancas": "pbf_qtd_benef_primeira_infancia_bpi_i", "novas": "qtd_novas_concessoes_pbf_i", "canceladas": "qtd_cancelamentos_pbf_i", "bpc": "bpc_ben_i", "bpc_valor": "bpc_val_f",
          "cadastro": "cadun_qtd_familias_cadastradas_i", "cadastro_pessoas": "cadun_qtd_pessoas_cadastradas_i", "cadastro_baixa": "cadun_qtd_familias_cadastradas_rfpc_ate_meio_sm_i"}
MUNDO = {"pobreza": "SI.POV.UMIC", "extrema": "SI.POV.DDAY", "gini": "SI.POV.GINI", "cobertura": "per_sa_allsa.cov_pop_tot"}


def bytes_de(url, espera=90):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=espera) as r:
        return r.read()


def linhas_xlsx(conteudo, aba):
    """Linhas de uma aba do Excel como {coluna: valor}."""
    z = zipfile.ZipFile(io.BytesIO(conteudo))
    ss = [html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", x))) for x in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
    alvo = {}
    for t in re.findall(r"<Relationship [^>]+>", z.read("xl/_rels/workbook.xml.rels").decode()):
        alvo[re.search(r'Id="([^"]+)"', t)[1]] = re.search(r'Target="([^"]+)"', t)[1]
    rid = next(re.search(r'r:id="([^"]+)"', t)[1] for t in re.findall(r"<sheet [^>]+>", z.read("xl/workbook.xml").decode()) if f'name="{aba}"' in t)
    x = z.read("xl/" + alvo[rid].lstrip("/").removeprefix("xl/")).decode()
    for r in re.findall(r"<row [^>]*?>(.*?)</row>", x, re.S):
        yield {c: ss[int(v)] if 't="s"' in at else v for c, at, v in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>(?:<f[^>]*?(?:/>|>.*?</f>))?<v>([^<]*)</v>', r)}


def ler_rtn(linhas, desde="2015-01"):
    """{programa: {AAAA-MM: R$ milhões}} da tabela 1.2 do Tesouro."""
    meses, r = {}, {}
    for l in linhas:
        nome = next(iter(l.values()), "")
        if nome.startswith("Discrimina"):
            for c, v in l.items():
                if re.fullmatch(r"\d{5}(\.0)?", v):
                    meses[c] = (date(1899, 12, 30) + timedelta(int(float(v)))).strftime("%Y-%m")
        k = next((k for p, k in LINHAS.items() if re.match(p, nome)), None) if meses else None
        if k and k not in r:
            r[k] = {m: round(float(l[c]), 2) for c, m in meses.items() if m >= desde and re.fullmatch(r"-?[\d.]+(E-?\d+)?", l.get(c, ""))}
    if falta := set(LINHAS.values()) - set(r):
        raise RuntimeError("a tabela do Tesouro mudou; não achei: " + ", ".join(sorted(falta)))
    return r


def gasto(r):
    rec = next(x for x in baixar_json(CKAN)["result"]["resources"] if "Mensal" in x["name"] and x["format"] == "XLSX")
    if r.get("arquivo_rtn") != rec["url"] or not r.get("gasto"):
        r["gasto"], r["arquivo_rtn"] = ler_rtn(linhas_xlsx(bytes_de(rec["url"]), "1.2")), rec["url"]
    return "até " + max(r["gasto"]["bolsa"])


def mds(q, faceta):
    return baixar_json(MDS + urlencode({"q": q, "rows": 0, "wt": "json", "json.facet": json.dumps(faceta)}), espera=90)["facets"]


def pessoas(r):
    soma = {k: f"sum({c})" for k, c in CAMPOS.items()}
    b = mds("tipo_s:mes_mu", {"m": {"type": "terms", "field": "anomes_s", "limit": 500, "facet": soma}})["m"]["buckets"]
    s = {k: {x["val"][:4] + "-" + x["val"][4:]: round(x[k]) for x in sorted(b, key=lambda x: x["val"]) if x.get(k)} for k in CAMPOS}
    # em 2020 e 2021 o valor caiu porque o Auxílio Emergencial entrou no lugar; o gasto certo vem do Tesouro
    s["valor"] = {m: v for m, v in s["valor"].items() if not "2020-04" <= m <= "2023-02"}
    if s["familias"][max(s["familias"])] < 5e6:
        raise RuntimeError("total de famílias fora do normal")
    ufs = {}
    for k, ks in (("familias", ("familias", "pessoas", "valor")), ("bpc", ("bpc", "bpc_valor")), ("cadastro", ("cadastro", "cadastro_pessoas", "cadastro_baixa"))):
        m = max(s[k])
        ms = [m, f"{int(m[:4]) - 1}{m[4:]}"]
        q = mds("tipo_s:mes_mu AND anomes_s:(" + " OR ".join(x.replace("-", "") for x in ms) + ")",
                {"m": {"type": "terms", "field": "anomes_s", "facet": {"u": {"type": "terms", "field": "sigla_uf", "limit": 40, "facet": {x: soma[x] for x in ks}}}}})["m"]["buckets"]
        q = {x["val"]: {u["val"]: u for u in x["u"]["buckets"]} for x in q}
        for x in ks:
            ufs[x] = {"mes": m, "v": {u: [round(q[y.replace("-", "")][u][x]) for y in ms] for u in sorted(q[m.replace("-", "")])}}
        if len(ufs[k]["v"]) != 27:
            raise RuntimeError(f"{k}: {len(ufs[k]['v'])} estados")
    r["serie"], r["ufs"] = s, ufs  # juntos, para o mês do país e o dos estados nunca se separarem
    return "até " + max(s["familias"])


def mundo(r):
    paises = sorted(set(ler("mundo.json")["g20"]) | {k for k, v in ler("brics.json")["paises"].items() if v["grupo"] == "membro"})
    r["paises"] = {k: v for k, v in {**{k: v["nome"] for k, v in ler("brics.json")["paises"].items()}, **ler("mundo.json")["nomes"]}.items() if k in paises}

    def um(par):
        d, s = baixar_json(BM.format(";".join(paises), par[1], agora().year))[1] or [], {}
        for x in d:
            if x["value"] is not None and x["date"] > s.get(x["countryiso3code"], ["0"])[0]:
                s[x["countryiso3code"]] = [x["date"], round(x["value"], 1)]
        return par[0], s
    with ThreadPoolExecutor(4) as ex:
        r["mundo"] = r.get("mundo", {}) | {k: s for k, s in ex.map(um, MUNDO.items()) if s}
    return f"{len(r['mundo']['pobreza'])} países"


def coletar(sgs, status):
    r = ler("social.json") or {}

    def pib(r):
        r["pib"] = {str(d)[:7]: v for d, v in sgs(4382, "01/12/2014")}
        return "PIB em 12 meses até " + max(r["pib"])
    for nome, fn in (("Tesouro Nacional: gasto com programas sociais", gasto), ("Desenvolvimento Social: Bolsa Família, BPC e Cadastro Único", pessoas),
                     ("Banco Mundial: pobreza e proteção social", mundo), ("Banco Central: PIB em reais", pib)):
        try:
            status(nome, True, fn(r))
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("social.json", r)
