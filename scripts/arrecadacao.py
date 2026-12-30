"""Aba Arrecadação: de onde vem o dinheiro da União, dos estados e das prefeituras."""
import re
import time
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from io import BytesIO

from comum import UA, agora, baixar_json, gravar, ler
from contas import rreo
from empresas import planilha
from gastos import inflacao_media
from programas import linhas_zip, numero

CGU = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/receitas/{}_Receitas.zip"
TT = "https://www.tesourotransparente.gov.br/publicacoes/"
DCA = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca?an_exercicio={}&no_anexo=DCA-Anexo%20I-C&id_ente={}"
PRIMEIRO = 2016  # antes disso a classificação das receitas era outra
# Brasília não tem prefeitura: a conta dela está na do Distrito Federal
CAPITAIS = dict(x.split(" ", 1) for x in ("2800308 Aracaju,1501402 Belém,3106200 Belo Horizonte,1400100 Boa Vista,5103403 Cuiabá,5002704 Campo Grande,"
                                           "4106902 Curitiba,4205407 Florianópolis,2304400 Fortaleza,5208707 Goiânia,2507507 João Pessoa,1600303 Macapá,"
                                           "2704302 Maceió,1302603 Manaus,2408102 Natal,1721000 Palmas,4314902 Porto Alegre,1100205 Porto Velho,"
                                           "2611606 Recife,1200401 Rio Branco,3304557 Rio de Janeiro,2927408 Salvador,2111300 São Luís,3550308 São Paulo,"
                                           "2211001 Teresina,3205309 Vitória").split(","))


def bytes_de(url, tentativas=3):
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                return r.read()
        except OSError as e:
            if getattr(e, "code", 0) in (403, 404) or i == tentativas - 1:
                raise
            time.sleep(3 * (i + 1))


def plano(t):
    return unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().upper()


# ---- União: Portal da Transparência ----
TRIBUTOS = [("Imposto de renda descontado na fonte", r"^IRRF"), ("Imposto de renda das empresas", r"^IRPJ"), ("Imposto de renda das pessoas", r"^IRPF"),
            ("IPI", r"^IPI"), ("IOF", r"^IOF"), ("Imposto de importação", r"^IMPOSTO S.*IMPORT"), ("Imposto de exportação", r"^IMPOSTO S.*EXPORT"), ("Imposto rural (ITR)", r"^ITR"),
            ("Cofins", r"^(COFINS|CONT\w*\.? ?(P/|PARA O )?FIN)"), ("CSLL", r"^(CSLL|CONTRIB\.SOCIAL SOBRE LUCRO)"), ("PIS/Pasep", r"PIS/PASEP|^PIS"),
            ("Contribuições de servidores e militares", r"SERV\w*\.? ?(ATIVO|INATIVO|CIV|PENS)|MILIT|CPSSS|F\.ARM|FORCAS ARM|PATR\w*\.|RPPS"),
            ("Contribuições ao INSS", r"PREV|RGPS|SEGURADO"), ("Salário-educação", r"SALARIO.?EDUC"), ("Contribuição das loterias e apostas", r"LOT(ERIA|\.)|PROGNOST"),
            ("Cide sobre remessas ao exterior", r"CIDE.?REMESSAS"), ("Cide dos combustíveis", r"CIDE.?COMBUST")]


def classe(categoria, origem, especie, detalhe):
    """(grupo, item) de uma receita; None para o dinheiro que só passa de um órgão federal para outro."""
    o, e, d = plano(origem), plano(especie), plano(detalhe)
    if "intra" in categoria.lower() or d.endswith("INTRA") or d.endswith("-INT"):
        return None
    if o.startswith("OPERACOES DE CREDITO"):
        return "divida", "Troca de dívida antiga por nova" if "REFIN" in d and "EXC.REF" not in d else "Dívida nova"
    if o.startswith(("IMPOSTOS", "CONTRIBUICOES")):
        if e.startswith("TAXAS"):
            return "tributos", "Taxas"
        for nome, rx in TRIBUTOS:
            if re.search(rx, d):
                return "tributos", nome
        return "tributos", "Outras contribuições" if o.startswith("CONTRIB") else "Outros impostos"
    vende = "PETRO" in d and ("EXTRATIVA" in e or d.startswith("COM."))
    if vende or e.startswith("EXPLORACAO DE RECURSOS NATURAIS"):
        return "natureza", ("Venda do petróleo que é da União" if vende else "Royalties da mineração" if "MINERA" in d else
                            "Uso da água para gerar energia" if re.search("HIDR|ITAIPU", d) else "Bônus de leilões de petróleo" if "BONUS" in d else
                            "Royalties e participações do petróleo" if re.search("PETR|ROY|PART|RETENCAO|P\\.ESP|XISTO|GAS", d) else "Outros recursos naturais")
    if e.startswith(("VALORES MOBILIARIOS", "RECEITAS DE VALORES")):
        return ("estatais", "Lucros de estatais e outras empresas") if re.search("DIVIDEND|CAPITAL PROPRIO", d) else ("financeiro", "Rendimento de aplicações")
    if e.startswith("REMUNERACAO DAS DISPON"):
        return "financeiro", "Rendimento da conta do Tesouro no Banco Central"
    if e.startswith("RESULTADO DO BANCO CENTRAL"):
        return "financeiro", "Lucro do Banco Central"
    if o.startswith("RECEITA PATRIMONIAL"):
        return "concessoes", ("Concessões de aeroportos, ferrovias, telefonia e outras" if e.startswith(("DELEG", "RECEITA DE CONC")) else "Aluguéis, foros e uso de imóveis" if "IMOBILIARIO" in e else
                              "Loterias e apostas" if "LOT" in d else "Venda da folha de pagamento aos bancos" if e.startswith("CESSAO") else "Outras receitas do patrimônio")
    if o.startswith("AMORTIZAC") or e.startswith("SERVICOS E ATIVIDADES FINANC"):
        return "emprestimos", "Empréstimos que a União recebeu de volta" if o.startswith("AMORT") else "Juros de empréstimos que a União fez"
    if o.startswith(("RECEITA DE SERVICOS", "RECEITA INDUSTRIAL", "RECEITA AGRO")):
        return "servicos", "Navegação aérea e transporte" if "NAVEGAC" in e else "Saúde" if "SAUDE" in e else "Registros, certificados, concursos e outros serviços" if "ADMINISTRATIVOS" in e else "Outros serviços e vendas"
    if o.startswith("ALIENACAO"):
        return "bens", "Venda de imóveis" if "IMOVEIS" in e and "MOVEIS" not in e.replace("IMOVEIS", "") else "Venda de ações, títulos e outros bens"
    if o.startswith("OUTRAS RECEITAS CORRENTES"):
        return "multas", "Multas" if e.startswith("MULTAS") else "Dinheiro devolvido e indenizações" if e.startswith("INDENIZ") else "Outras receitas"
    if d.startswith("REVERSAO SALD"):
        return "multas", "Dinheiro devolvido e indenizações"
    return "outras", "Doações e repasses recebidos" if o.startswith("TRANSFER") else "Outras entradas"


def tipo_orgao(n):
    n = n.strip()
    if re.match(r"(?i)Ag[eê]nc|Autoridade Nac", n):
        return "agencias"
    if re.match(r"Universidade|Instituto Federal|Centro Federal|Colégio|Fundação Universidade", n):
        return "ensino"
    if n.startswith("Fundo Nacional de Desenvolvimento da Educação"):  # tem nome de fundo, mas é autarquia
        return "autarquias"
    if n.startswith("Fundo"):
        return "previdencia" if "Previdência Social" in n else "fundos"
    if re.match(r"Empresa|Companhia|Financiadora|VALEC|Indústria|Nuclebrás|Hospital|Centro Nacional de Tec|Amazônia Azul", n):
        return "empresas"
    if n == "Instituto Nacional do Seguro Social":
        return "previdencia"
    if re.match(r"Instituto|Superintend|Comissão|Conselho|Departamento|Fundação|Caixa de", n):
        return "autarquias"
    return "receita" if n.startswith("Receita Federal") else "ministerios"


def nome_orgao(n):
    n = n.replace(" - Unidades com vínculo direto", "").replace(" - Orçamento Fiscal e Seguridade Social", "").replace("Agêncial", "Agência").strip()
    return n if not n.isupper() else re.sub(r"\b(De|Da|Do|Das|Dos|E)\b", lambda m: m[0].lower(), n.title()).replace("Seguranca", "Segurança")


def somar_uniao(linhas):
    """{mes: {(grupo, item): R$}}, {mes: {(órgão, grupo, item): R$}}, última data (AAAAMMDD)."""
    m, org, fim = defaultdict(Counter), defaultdict(Counter), ""
    for x in linhas:
        d = x["DATA LANÇAMENTO"]
        if not d.strip():  # lançado, mas ainda não pago
            continue
        fim = max(fim, d[6:] + d[3:5] + d[:2])
        c = classe(x["CATEGORIA ECONÔMICA"], x["ORIGEM RECEITA"], x["ESPÉCIE RECEITA"], x["DETALHAMENTO"])
        if c:
            v = numero(x["VALOR REALIZADO"])
            m[int(d[3:5])][c] += v
            if c[0] != "divida":
                org[int(d[3:5])][(nome_orgao(x["NOME ÓRGÃO"]), *c)] += v
    return m, org, fim


def ate(meses, n):
    t = Counter()
    for k, c in meses.items():
        if k <= n:
            t.update(c)
    return t


def meses_completos(fim, ano):
    """Meses fechados do ano: o mês da última data só conta se o ano já virou."""
    return 12 if int(fim[:4]) > ano or agora().year > ano else int(fim[4:6]) - 1


def uniao(r, ipca):
    hoje, lido = agora().year, {}

    def do_ano(a):
        if a not in lido:
            lido[a] = somar_uniao(linhas_zip(BytesIO(bytes_de(CGU.format(a)))))
        return lido[a]
    try:
        ano = hoje
        n = meses_completos(do_ano(hoje)[2], hoje)
    except urllib.error.HTTPError as e:  # em janeiro o arquivo do ano novo ainda não existe; qualquer outra falha mantém os dados guardados
        if e.code not in (403, 404) or agora().month > 2:
            raise
        n = 0
    com_ipca = lambda a: max((int(d[5:7]) for d, _ in ipca if d[:4] == str(a)), default=0)
    n = min(n, com_ipca(ano))  # a inflação do último mês sai uns dez dias depois
    if n < 1:
        ano, n = hoje - 1, com_ipca(hoje - 1)
    mi = lambda v: round(v / 1e6, 1)
    a, b = ate(do_ano(ano)[0], n), ate(do_ano(ano - 1)[0], n)
    if sum(v for (g, _), v in a.items() if g == "tributos") < 5e10 * n:
        raise RuntimeError("a receita de tributos veio incompleta")
    itens = defaultdict(dict)
    for g, i in sorted(set(a) | set(b)):
        itens[g][i] = [mi(a[(g, i)]), mi(b[(g, i)])]
    oa, ob, orgs = ate(do_ano(ano)[1], n), ate(do_ano(ano - 1)[1], n), {}
    for (nome, g, i), v in oa.items():
        o = orgs.setdefault(nome, {"t": tipo_orgao(nome), "v": [0, 0], "i": Counter()})
        o["v"][0] += v
        o["i"][i] += v
    for (nome, _, _), v in ob.items():
        if nome in orgs:
            orgs[nome]["v"][1] += v
    r["uniao"] = {"ano": ano, "meses": n, "inflacao": round(inflacao_media(ipca, ano, n), 5), "grupos": itens,
                  "orgaos": {k: [o["t"], mi(o["v"][0]), mi(o["v"][1]), o["i"].most_common(1)[0][0]] for k, o in sorted(orgs.items(), key=lambda x: -x[1]["v"][0]) if o["v"][0] >= 5e5}}
    h = r.setdefault("uniao_anos", {})
    faltam = [y for y in range(PRIMEIRO, hoje) if str(y) not in h or y == hoje - 1]
    for y in faltam:
        t = Counter()
        for (g, _), v in ate(do_ano(y)[0], 12).items():
            t[g] += v
        h[str(y)] = {g: mi(v) for g, v in sorted(t.items())}
        lido.pop(y, None)
    return f"janeiro a {n:02d}/{ano}"


# ---- Brasil inteiro: planilhas do Tesouro Nacional ----
def anexos(pagina):
    """{nome do arquivo: endereço} da edição mais nova de uma publicação do Tesouro."""
    t = bytes_de(TT + pagina).decode("utf-8", "ignore")
    return {n.strip(): u for u, n in re.findall(r'href="(https://thot-arquivos\.tesouro\.gov\.br/publicacao-anexo/\d+)"[^>]*>\s*(?:<[^>]+>\s*)*([^<]+?\.xlsx)', t)}


def tabela(aba, chave):
    """[(código, nome, {coluna: valor em R$ milhões})] a partir da linha de cabeçalho que tem `chave` (um ano ou trimestre)."""
    i = next(i for i, x in enumerate(aba) if chave in x.values())
    cab = {c: t for c, t in aba[i].items() if re.fullmatch(r"\d{4}(-I{1,3}V?|-IV)?", t)}
    r = []
    for x in aba[i + 1:]:
        v = {t: numero_xlsx(x[c]) for c, t in cab.items() if c in x and numero_xlsx(x[c]) is not None}
        if v:
            r.append((x.get("A", "").strip(), x.get("B", "").strip(), v))
    return r


def numero_xlsx(t):
    try:
        return float(t)
    except ValueError:
        return None


def ler_carga(p):
    """Carga tributária: totais e tributos de cada governo, por ano, em R$ milhões."""
    pib = next(x for x in p["Tabela 1"] if x.get("A") == "PIB")
    cab = next(x for x in p["Tabela 1"] if "2010" in x.values())
    anos = {c: t for c, t in cab.items() if re.fullmatch(r"\d{4}", t)}
    r, nivel = {"pib": {t: round(float(pib[c])) for c, t in anos.items()}, "total": {}, "tributos": {}, "bases": {}}, None
    for cod, nome, v in tabela(p["Tabela 3"], "2010"):
        v = {a: round(x, 1) for a, x in v.items()}
        nome = re.sub(r"\s*\d+/$", "", nome)
        if cod in ("1", "2", "3", "4"):
            nivel = {"1": "C", "2": "E", "3": "M", "4": None}[cod]
            r["total"][nivel or "T"] = v
        elif nivel and "." in cod:
            r["tributos"].setdefault(nivel, {})[nome] = v
        elif nivel and cod in ("111", "112", "113", "114", "115", "116", "12"):
            r["bases"][cod] = {a: round(r["bases"].get(cod, {}).get(a, 0) + x, 1) for a, x in v.items()}
        elif cod.startswith("NT") and cod != "NT":
            r.setdefault("fora", {})[nome] = v
    u = max(anos.values())
    t = r["total"]
    if set(t) != {"C", "E", "M", "T"} or abs(sum(t[k][u] for k in "CEM") - t["T"][u]) > 5 or abs(sum(b[u] for b in r["bases"].values()) - t["T"][u]) > 5:
        raise RuntimeError("a soma da carga tributária não fecha")
    return r, u


# código da estatística do Tesouro -> nossa chave
PARTES = {"11": "impostos", "12": "contribuicoes", "1411": "juros", "1412": "dividendos", "1415": "concessoes", "142": "servicos", "143": "multas", "144": "outras", "13": "repasses"}


def ler_geral(plans):
    """Receita de cada esfera por ano. Fora da soma do país: repasses entre governos, juros que um paga ao outro e a contribuição que o governo paga a si mesmo como patrão."""
    r = {}
    for nivel, p in plans.items():
        aba = next(a for a in p.values() if a and "Receita d" in a[0].get("A", "") and "Anual" in a[0]["A"] and any("R$" in str(x) for x in list(a[1].values()) + list(a[0].values())))
        l = {c: v for c, _, v in reversed(tabela(aba, "2025"))}
        anos = [a for a in l["1"] if len(a) == 4 and int(a) >= 2015]
        patrao, entre = l.get("1222.1", {}), l.get("14113", {}) if nivel == "C" else {}
        r[nivel] = {a: {k: round(l.get(c, {}).get(a, 0) - (patrao.get(a, 0) if k == "contribuicoes" else entre.get(a, 0) if k == "juros" else 0), 1) for c, k in PARTES.items()} for a in anos}
        for a in anos:
            if abs(sum(r[nivel][a].values()) + patrao.get(a, 0) + entre.get(a, 0) - l["1"][a]) > .01 * l["1"][a]:
                raise RuntimeError(f"a receita {nivel} de {a} não fecha")
    return r


def brasil(r):
    c = anexos("carga-tributaria-do-governo-geral")
    r["carga"], a = ler_carga(planilha(bytes_de(next(iter(c.values())))))
    return f"até {a}"


def geral(r):
    e = anexos("estatisticas-fiscais-do-governo-geral")
    r["geral"] = ler_geral({n: planilha(bytes_de(next(u for k, u in e.items() if t in k))) for n, t in (("C", "central"), ("E", "estaduais"), ("M", "municipais"))})
    return "até " + min(max(v) for v in r["geral"].values())


# ---- cada estado e cada capital ----
CONTAS_UF = [("ICMS", "ICMS"), ("IPVA", "IPVA"), ("ITCD", "Herança"), ("IRRF", "IR dos servidores"), ("ISS", "ISS, IPTU e ITBI"), ("IPTU", "ISS, IPTU e ITBI"), ("ITBI", "ISS, IPTU e ITBI"), ("Outros Impostos", "Taxas e outros"), ("Contribuições", "Contribuições"),
             ("Receita Patrimonial", "Patrimônio"), ("Receita de Serviços", "Serviços"), ("Receita Agropecuária", "Serviços"), ("Receita Industrial", "Serviços"),
             ("Transferências Correntes", "Repasses"), ("Outras Receitas Correntes", "Multas e outras")]


def ler_estado(itens):
    """Receita corrente dos últimos 12 meses, em R$ milhões, por origem. None se o relatório não fecha."""
    v = {}
    for x in itens:
        if x["coluna"].startswith("TOTAL"):
            v.setdefault(x["conta"].strip(), x["valor"] or 0)
    total = next((y for k, y in v.items() if k.startswith("RECEITAS CORRENTES")), 0)
    r = Counter()
    for ini, nome in CONTAS_UF:
        r[nome] += next((y for k, y in v.items() if k == ini or (ini == "Outros Impostos" and k.startswith(ini))), 0)
    if not total or abs(sum(r.values()) - total) > .01 * total:
        return None
    return {k: round(x / 1e6, 1) for k, x in r.items()} | {"FPE": round(v.get("Cota-Parte do FPE", 0) / 1e6, 1)}


def estados(r, ufs):
    e, hoje, falhas = r.setdefault("ufs", {}), agora(), []
    periodo = {u: x["periodo"] for u, x in (ler("contas.json") or {}).get("estados", {}).items()}
    for cod, u in sorted(ufs.items()):
        p = periodo.get(u)
        if not p or e.get(u, {}).get("periodo") == p and (hoje.toordinal() + int(cod)) % 10:
            continue
        try:
            v = ler_estado(rreo(cod, p[0], p[1] // 2, "03"))
            if not v:
                raise RuntimeError("relatório não fecha")
            e[u] = {"periodo": p, "v": v}
            gravar("arrecadacao.json", r)
        except Exception as x:  # noqa: BLE001 - fica o último dado do estado
            falhas.append(f"{u}: {x}")
        time.sleep(1)
    if len(e) < 27 or len(falhas) > 5:
        raise RuntimeError("; ".join(falhas)[:300])
    return f"{len(e)} estados"


CONTAS_CID = {"1.1.1.4.51": "ISS", "1.1.1.2.50": "IPTU", "1.1.1.2.53": "ITBI", "1.1.0.0": "trib", "1.7.0.0": "Repasses", "1.0.0.0": "total"}


def ler_capital(itens):
    """[ISS, IPTU, ITBI, outros tributos, repasses, outras, total] em R$ milhões."""
    v = {}
    for x in itens:
        if x["coluna"] == "Receitas Brutas Realizadas":
            for c, k in CONTAS_CID.items():
                if x["conta"].startswith(c + ".0"):
                    v.setdefault(k, x["valor"] or 0)
    if not v.get("total") or not v.get("trib"):
        return None
    tres = [v.get(k, 0) for k in ("ISS", "IPTU", "ITBI")]
    return [round(x / 1e6, 1) for x in (*tres, v["trib"] - sum(tres), v.get("Repasses", 0), v["total"] - v["trib"] - v.get("Repasses", 0), v["total"])]


def capitais(r):
    c, ano = r.setdefault("capitais", {}), agora().year - 1
    falhas = []
    for i, nome in CAPITAIS.items():
        if c.get(i, {}).get("ano") == ano:
            continue
        for a in (ano, ano - 1):
            try:
                v = ler_capital(baixar_json(DCA.format(a, i), tentativas=2, espera=30)["items"])
            except Exception as e:  # noqa: BLE001
                v = None
                falhas.append(f"{nome}: {e}")
            time.sleep(1)
            if v:
                c[i] = {"nome": nome, "ano": a, "v": v}
                gravar("arrecadacao.json", r)
            if v or i in c:
                break
    if len(c) < 20 or len(falhas) > 5:
        raise RuntimeError(f"{len(c)} capitais guardadas; {len(falhas)} falhas: " + "; ".join(falhas)[:200])
    return f"{len(c)} capitais, a mais nova de {max(x['ano'] for x in c.values())}" + (f"; {len(falhas)} falhas" if falhas else "")


def coletar(ufs, ipca, status):
    r = ler("arrecadacao.json") or {}
    for nome, fn in (("Portal da Transparência: receitas da União", lambda: uniao(r, ipca)), ("Tesouro Nacional: carga tributária", lambda: brasil(r)),
                     ("Tesouro Nacional: receita da União, estados e municípios", lambda: geral(r)), ("Tesouro Nacional: receita de cada estado", lambda: estados(r, ufs)),
                     ("Tesouro Nacional: receita das capitais", lambda: capitais(r))):
        try:
            status(nome, True, fn())
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
        r["gerado_em"] = agora().isoformat(timespec="minutes")
        gravar("arrecadacao.json", r)  # a cada fonte: se o prazo da coleta acabar, o que já veio fica
