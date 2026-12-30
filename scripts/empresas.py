"""Aba Empresas: aberturas e fechamentos (Mapa de Empresas, governo federal) e porte, nascimento, morte e sobrevivência (IBGE)."""
import html
import io
import re
import time
import urllib.parse
import zipfile
from datetime import date, timedelta
from comum import agora, gravar, ler, numero
from caged import abrir

REPOSITORIO = "https://www.gov.br/memp/pt-br/acesso-a-informacao/dados-abertos/repositorio-de-dados-abertos"
API = "https://servicodados.ibge.gov.br/api/v3/agregados/"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
SECOES = {116830: "Agropecuária", 116880: "Mineração e petróleo", 116910: "Indústria de transformação", 117296: "Eletricidade e gás", 117307: "Água, esgoto e lixo",
          117329: "Construção", 117363: "Comércio e oficinas", 117484: "Transporte e correio", 117543: "Hotéis e restaurantes", 117555: "Informação e comunicação",
          117608: "Bancos e seguros", 117666: "Imobiliárias", 117673: "Serviços profissionais e técnicos", 117714: "Serviços administrativos", 117788: "Educação",
          117810: "Saúde e assistência", 117838: "Artes, esporte e lazer", 117861: "Outros serviços"}
FAIXAS = {7823: 0, 7824: 5, 7825: 10, 101226: 20, 96894: 30, 7827: 50, 7828: 100, 99734: 250, 7830: 500}  # menor número de pessoas da faixa
PORTES = ["Micro", "Pequena", "Média", "Grande"]


# ---- Mapa de Empresas: uma planilha por mês ----
def planilha(dados):
    """{nome da aba: [{coluna: texto}]} de um arquivo .xlsx, sem bibliotecas de fora."""
    z = zipfile.ZipFile(io.BytesIO(dados))
    juntas = lambda x: html.unescape("".join(re.findall(r"<t[^>]*>(.*?)</t>", x, re.S)))
    textos = [juntas(x) for x in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8"), re.S)]
    alvo = dict(re.findall(r'Id="([^"]+)"[^>]*?Target="([^"]+)"', z.read("xl/_rels/workbook.xml.rels").decode()))
    alvo |= {i: t for t, i in re.findall(r'Target="([^"]+)"[^>]*?Id="([^"]+)"', z.read("xl/_rels/workbook.xml.rels").decode())}
    r = {}
    for nome, rid in re.findall(r'<sheet [^>]*?name="([^"]*)"[^>]*?r:id="([^"]+)"', z.read("xl/workbook.xml").decode("utf-8")):
        aba = []
        for linha in re.findall(r"<row [^>]*?>(.*?)</row>", z.read("xl/" + alvo[rid].lstrip("/").removeprefix("xl/")).decode("utf-8"), re.S):
            d = {}
            for atrib, corpo in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", linha, re.S):
                v = re.search(r"<v>(.*?)</v>", corpo or "")
                if v:
                    d[re.search(r'r="([A-Z]+)', atrib)[1]] = textos[int(v[1])] if 't="s"' in atrib else html.unescape(v[1])
            aba.append(d)
        r[html.unescape(nome)] = aba
    return r


def coluna(c):
    n = 0
    for x in c:
        n = n * 26 + ord(x) - 64
    return n


def quadro(aba, chave):
    """Linhas da tabela que contém a coluna `chave`: numa mesma aba há várias tabelas lado a lado, e a ordem das colunas muda de mês para mês."""
    cab = sorted(((coluna(c), c, t.strip()) for c, t in aba[0].items()))
    blocos, antes = [], None
    for n, c, t in cab:
        if antes is None or n != antes + 1 or t in [x[1] for x in blocos[-1]]:
            blocos.append([])
        blocos[-1].append((c, t))
        antes = n
    b = next(b for b in blocos if chave in [t for _, t in b])
    return [{t: l[c] for c, t in b if c in l} for l in aba[1:] if any(c in l for c, _ in b)]


def ler_mapa(dados):
    p = planilha(dados)
    abas = lambda x: next(v for k, v in p.items() if x in k)
    geral = abas("Abertas")
    ufs, cidades = quadro(geral, "Estado"), quadro(geral, "nome")
    tres = lambda l: [int(float(l["Empresas " + k])) for k in ("Abertas", "Fechadas", "Ativas")]
    dia = lambda v: date(1899, 12, 30) + timedelta(days=int(float(v))) if re.fullmatch(r"[\d.]+", v) else date(*map(int, v.split("/")[::-1]))
    ref = dia(ufs[0]["dt_referencia"])
    r = {"mes": f"{ref:%Y%m}", "ufs": {l["Estado"][-2:]: tres(l) + [round(numero(l.get("Tempo Médio de Abertura")) or 0, 1)] for l in ufs if l.get("Estado")}}
    if len(r["ufs"]) != 27:
        raise RuntimeError("a planilha não tem os 27 estados")
    r["br"] = [sum(v[i] for v in r["ufs"].values()) for i in range(3)]
    c = {l["nome"]: tres(l) for l in cidades if l.get("nome")}
    if abs(sum(v[2] for v in c.values()) - r["br"][2]) > r["br"][2] * .01:
        raise RuntimeError("a soma das cidades não bate com a dos estados")
    r["cidades"] = dict(sorted(c.items(), key=lambda x: -x[1][2])[:15])
    porte = {}
    for l in quadro(abas("NJ e Porte"), "Porte da Empresa"):
        t = l["Porte da Empresa"]
        k = "MEI" if "(MEI)" in t else "Micro" if t.startswith("Micro") else "Pequena" if t.startswith("Empresa de peq") else "Demais"
        porte[k] = porte.get(k, 0) + int(float(l["Empresas Ativas"]))
    if porte["Micro"] > porte["Pequena"]:  # em junho de 2026 a fonte trocou os dois nomes: nesse caso, não usa
        r["porte"] = porte
    donos = {}
    for l in quadro(abas("Gênero"), "Porte de Empresa"):
        t, g = l["Porte de Empresa"], l["Gênero"]
        k = "MEI" if "(MEI)" in t else "Micro" if t.startswith("Micro") else "Pequena" if t.startswith("Empresa de peq") else "Demais"
        if g in ("Feminino", "Masculino"):
            donos.setdefault(k, [0, 0])[g == "Feminino"] += int(float(l["Empresas Ativas"]))
    r["donos"] = donos
    return r


def mapa(antes):
    pagina, corpo = abrir(REPOSITORIO)
    links = {}
    for u, t in re.findall(r'<a [^>]*href="([^"]*xlsx[^"]*)"[^>]*>(.*?)</a>', corpo.decode("utf-8", "ignore"), re.S):
        m = re.search(r"Mapa de Empresas? - ([a-zç]+) (20\d\d)", re.sub(r"<[^>]+>|\s+", " ", html.unescape(t)), re.I)
        if m and m[1].lower() in MESES:
            links[f"{m[2]}{MESES.index(m[1].lower()) + 1:02d}"] = urllib.parse.urljoin(pagina, html.unescape(u))
    if not links:
        raise RuntimeError("não encontrei as planilhas do Mapa de Empresas")
    r = antes or {"meses": {}}
    for k in sorted(links)[-14:]:
        if k in r["meses"]:
            continue
        try:
            d = ler_mapa(abrir(links[k])[1])
        except (OSError, KeyError, ValueError, StopIteration, RuntimeError, zipfile.BadZipFile) as e:
            if k == max(links):
                raise RuntimeError(f"planilha de {k}: {e!r}") from e
            continue
        r["meses"][d["mes"]] = {"br": d["br"], "ufs": {u: v[:2] for u, v in d["ufs"].items()}}
        if d["mes"] == max(r["meses"]):
            r |= {x: d[x] for x in ("mes", "ufs", "cidades", "donos")}
        if "porte" in d and d["mes"] >= (r.get("porte_mes") or ""):
            r |= {"porte": d["porte"], "porte_mes": d["mes"]}
        time.sleep(2)
    r["pagina"] = REPOSITORIO
    return r


# ---- IBGE ----
def linhas_ibge(d):
    for v in d:
        for x in v["resultados"]:
            cat = {int(c["id"]): int(next(iter(c["categoria"]))) for c in x["classificacoes"]}
            for ano, valor in x["series"][0]["serie"].items():
                yield int(v["id"]), cat, ano, numero(valor)


def tamanho(minimo):
    """Porte pelo número de pessoas, no corte internacional (OCDE). O do Sebrae muda por setor, e aí o IBGE oculta parte dos números."""
    return PORTES[sum(minimo >= x for x in (10, 50, 250))]


def por_porte(baixar_ibge):
    """Cadastro Central de Empresas: empresas, pessoas, empregados homens e mulheres e salários, por porte e por setor."""
    V = {2585: "empresas", 707: "pessoas", 3873: "h", 3874: "m", 5945: "mh", 5946: "mm", 3877: "sh", 3878: "sm"}
    url = lambda faixas, secoes: (f"{API}7528/periodos/-1/variaveis/{'|'.join(map(str, V))}?localidades=N1[all]"
                                  f"&classificacao=12762[{secoes}]|319[{faixas}]|2703[107316]")
    soma, setores, ano = {p: dict.fromkeys(V.values(), 0) for p in PORTES}, {}, None
    for v, c, ano, n in linhas_ibge(baixar_ibge(url(",".join(map(str, FAIXAS)), "117897"))):
        soma[tamanho(FAIXAS[c[319]])][V[v]] += n or 0
    for v, c, _, n in linhas_ibge(baixar_ibge(url("104029", ",".join(map(str, SECOES)) + ",117897"))):
        setores.setdefault(c[12762], {})[V[v]] = n
    total = setores.pop(117897)
    for k in V.values():  # se o IBGE ocultar alguma faixa, a soma não fecha
        if abs(sum(p[k] for p in soma.values()) / total[k] - 1) > .001:
            raise RuntimeError(f"a soma dos portes não bate com o total do IBGE ({k})")
    # salário médio mensal como o IBGE calcula: total pago ÷ empregados médios ÷ 13; os valores vêm em mil reais
    sal = lambda s, q: round(s * 1000 / q / 13, 2) if s and q else None

    def monta(d):
        juntos = [d.get(k) for k in ("sh", "sm", "mh", "mm")]
        return {"empresas": d["empresas"], "pessoas": d["pessoas"], "empregados": [d.get("h"), d.get("m")], "salario": sal(juntos[0] + juntos[1], juntos[2] + juntos[3]) if None not in juntos else None,
                "salario_sexo": [sal(d.get("sh"), d.get("mh")), sal(d.get("sm"), d.get("mm"))]}
    return {"ano": ano, "total": monta(total), "portes": {k: monta(v) for k, v in soma.items()}, "setores": {SECOES[k]: monta(v) for k, v in setores.items()}}


def vida(baixar_ibge):
    """Empresas com empregados que nasceram e morreram, e quantas seguem abertas anos depois."""
    F = {9504: "Total", 9502: "1 a 9", 46281: "10 a 49", 73113: "50 ou mais"}
    T = {73117: "total", 73118: "nascem", 73116: "morrem"}
    r = {"tamanho": {}, "setor": {}, "sobrevive": {}}
    faixas = ",".join(map(str, F))
    for _, c, ano, n in linhas_ibge(baixar_ibge(f"{API}9924/periodos/all/variaveis/13193?localidades=N1[all]&classificacao=12762[117897]|370[{faixas}]|369[all]")):
        if n is not None and c[369] in T:
            r["tamanho"].setdefault(F[c[370]], {}).setdefault(T[c[369]], {})[ano] = n
    if not r["tamanho"]["Total"].get("morrem"):
        raise RuntimeError("faltam as mortes de empresas")
    ano = max(r["tamanho"]["Total"]["morrem"])
    for _, c, _, n in linhas_ibge(baixar_ibge(f"{API}9924/periodos/{ano}/variaveis/13193?localidades=N1[all]&classificacao=12762[{','.join(map(str, SECOES))}]|370[9504]|369[all]")):
        if n is not None and c[369] in T:
            r["setor"].setdefault(SECOES[c[12762]], {})[T[c[369]]] = n
    for v, c, coorte, n in linhas_ibge(baixar_ibge(f"{API}9949/periodos/all/variaveis/13235|13236|13237|13238|13239?localidades=N1[all]&classificacao=12762[117897]|370[{faixas}]")):
        if n is not None:
            r["sobrevive"].setdefault(coorte, {}).setdefault(F[c[370]], [None] * 5)[v - 13235] = round(n, 1)
    return r | {"ano_setor": ano}


def coletar(baixar_ibge, status):
    r = ler("empresas.json") or {}
    for k, nome, fn, ate in (("mapa", "Mapa de Empresas: abertas, fechadas e ativas", lambda: mapa(r.get("mapa")), lambda x: x["mes"]),
                             ("porte", "IBGE: empresas por porte", lambda: por_porte(baixar_ibge), lambda x: x["ano"]),
                             ("vida", "IBGE: nascimento e morte de empresas", lambda: vida(baixar_ibge), lambda x: max(x["tamanho"]["Total"]["nascem"]))):
        try:
            r[k] = fn()
            status(nome, True, "até " + ate(r[k]))
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("empresas.json", r)
