"""Aba Estrutura do governo: quem ocupa cada cargo, lido dos decretos de nomeação e exoneração do Diário Oficial → data/estrutura.json.

O histórico (desde 2019) fica guardado em `atos`; a cada coleta entram só os dias novos. As fotos são do Wikimedia Commons,
de uso livre, e só entram quando a pessoa foi identificada com certeza."""
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta

from comum import DADOS, UA, agora, baixar, baixar_json, gravar, ler
from atos import limpo

DOU = "https://www.in.gov.br/leiturajornal?data={:%d-%m-%Y}&secao={}"
SECOES = ("do2", "do2e", "do2esp")  # comum, extra e especial (a do dia da posse)
MANDATOS = ("2019-01-01", "2023-01-01", "2027-01-05")  # as nomeações do começo do governo não contam como troca
WIKI = "https://query.wikidata.org/sparql?format=json&query="
VERBO = r"NOMEAR|EXONERAR|DISPENSAR|DESIGNAR|TORNAR SEM EFEITO|DECLARAR|CONCEDER|HOMOLOGAR"
ATO = re.compile(rf"\b({VERBO})\b(.*?)(?=\b(?:{VERBO})\b|$)", re.S)
CARGO = re.compile(r"cargo (?:de )?(Ministr[oa] de Estado.*?|Advogad[oa]-Geral da União|Ministr[oa] do Supremo Tribunal Federal)(?=, ficando|, em virtude|, em vaga|, na vaga|, sem preju|[.;]|, no período|,? a partir|\s+Bras[ií]lia,|\s*$)")
NOME = re.compile(r"\b[A-ZÀ-Ý][A-ZÀ-Ý'’]+(?: (?:[A-ZÀ-Ý][A-ZÀ-Ý'’.]*))+")
STF0 = {"JOSÉ CELSO DE MELLO FILHO": "1989-08-17", "MARCO AURÉLIO MENDES DE FARIAS MELLO": "1990-06-13", "GILMAR FERREIRA MENDES": "2002-06-20", "ENRIQUE RICARDO LEWANDOWSKI": "2006-03-16",
        "CÁRMEN LÚCIA ANTUNES ROCHA": "2006-06-21", "JOSÉ ANTONIO DIAS TOFFOLI": "2009-10-23", "LUIZ FUX": "2011-03-03", "ROSA MARIA PIRES WEBER": "2011-12-19", "LUÍS ROBERTO BARROSO": "2013-06-26",
        "LUIZ EDSON FACHIN": "2015-06-16", "ALEXANDRE DE MORAES": "2017-03-22"}  # quem já estava no Supremo em 2019


def chave(t):
    t = re.sub(r"[^a-z ]", " ", limpo(t).replace("-", " "))
    t = " ".join(p for p in t.split() if p not in ("de", "do", "da", "dos", "das", "e", "ministerio", "presidencia", "republica"))
    return {"justica seguranca publica": "justica", "secretaria geral": "secretaria geral"}.get(t, t)


def pasta(cargo):
    """'Ministro de Estado Chefe da Casa Civil da Presidência da República' → 'Casa Civil'"""
    if cargo.startswith("Advogad"):
        return "Advocacia-Geral da União"
    if "Supremo" in cargo:
        return "Supremo Tribunal Federal"
    t = re.sub(r"^Ministr[oa] de Estado(?: Chefe)?\s*", "", cargo).strip()
    t = re.sub(r",? da Presidência da República.*", "", t)
    prep, nome = re.match(r"(?:(d[aeo]s?) )?(.*)", t).groups()
    return nome if re.match(r"Casa Civil|Secretaria|Gabinete|Controladoria|Transpar", nome) else f"Ministério {prep or 'de'} {nome}"


def ler_decreto(texto):
    """[[N|E|T, nome, pasta, interino]] — nomeação, saída ou nomeação anulada. Substitutos em férias e viagens não contam."""
    r = []
    for verbo, t in ATO.findall(re.sub(r"\s+", " ", texto)):
        c = CARGO.search(t)
        n = NOME.search(t)
        if verbo in ("DESIGNAR", "HOMOLOGAR", "DISPENSAR") or not c or not n or n.start() > c.start():
            continue
        op = {"NOMEAR": "N", "TORNAR SEM EFEITO": "T"}.get(verbo, "E")
        antes = t[:c.start()]
        if op == "N" and not re.search(r"exercer,?(?: interinamente,)? o\s*$", antes):
            continue  # o cargo citado não é o da nomeação
        if op == "E" and "Supremo" not in c[1] and verbo != "EXONERAR":
            continue
        r.append([op, n[0].strip(" .,"), pasta(c[1]), bool(re.search(r"exercer,? interinamente", antes))])
    return r


def mesma(a, b):
    """O Diário Oficial varia os acentos do mesmo nome (ANDRE LUIZ, ANDRÉ LUIZ)."""
    return limpo(a) == limpo(b)


def refazer(atos, hoje):
    """Aplica os decretos em ordem. Devolve quem está em cada pasta, as vagas e as mudanças."""
    cargos, trocas, saidas = {}, [], []
    stf = [{"nome": n, "desde": d} for n, d in STF0.items()]
    ultimo = {}  # pasta: último titular definitivo
    ordem = {"E": 0, "N": 1, "T": 2}
    for d, op, nome, p, interino, link in sorted(atos, key=lambda a: (a[0], ordem[a[1]])):
        if d > hoje:
            continue
        k = chave(p)
        if p == "Supremo Tribunal Federal":
            if op == "N" and not any(mesma(m["nome"], nome) for m in stf):
                stf.append({"nome": nome, "desde": d, "link": link})
                trocas.append({"data": d, "pasta": p, "entra": nome, "stf": True, "link": link})
            elif op == "E":
                stf = [m for m in stf if not mesma(m["nome"], nome)]
            continue
        x = cargos.get(k)
        if op == "N":
            if x and mesma(x["nome"], nome) and x["interino"] == interino:
                continue
            if not interino:  # assumiu outra pasta: deixa a anterior
                for q in [q for q, c in cargos.items() if q != k and c["nome"] and mesma(c["nome"], nome) and not c["interino"]]:
                    cargos[q] = {"nome": None, "pasta": cargos[q]["pasta"], "desde": d, "interino": False, "link": link}
                u = ultimo.get(k)
                inicio = any(m <= d <= f"{date.fromisoformat(m) + timedelta(days=5)}" for m in MANDATOS)
                if u and mesma(u["nome"], nome) and not inicio:
                    saidas.append({"data": u.get("saiu") or d, "volta": d, "pasta": p, "nome": nome})
                    ultimo[k] = {"nome": nome, "desde": u["desde"]}
                else:
                    if u and not inicio and u["desde"] >= max(m for m in MANDATOS if m <= d):
                        trocas.append({"data": d, "pasta": p, "sai": u["nome"], "entra": nome, "dias": (date.fromisoformat(u.get("saiu") or d) - date.fromisoformat(u["desde"])).days, "link": link})
                    ultimo[k] = {"nome": nome, "desde": d}
            cargos[k] = {"nome": nome, "pasta": p, "desde": ultimo[k]["desde"] if not interino else d, "interino": interino, "link": link}
        else:
            alvos = [k] if x and x["nome"] and mesma(x["nome"], nome) else [q for q, c in cargos.items() if c["nome"] and mesma(c["nome"], nome) and not c["interino"]] if not x else []
            for q in alvos:
                cargos[q] = {"nome": None, "pasta": cargos[q]["pasta"], "desde": d, "interino": False, "link": link}
                if q in ultimo:
                    if op == "T":  # nomeação anulada antes da posse
                        ultimo.pop(q)
                        trocas = [t for t in trocas if not (mesma(t["entra"], nome) and chave(t["pasta"]) == q)]
                    else:
                        ultimo[q]["saiu"] = d
    return cargos, stf, trocas, saidas


# ---------- pessoas ----------
def conhecidos():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pessoas.json"), encoding="utf-8") as f:
        return json.load(f)


def titulo(nome):
    return " ".join(p.lower() if p in ("DE", "DA", "DO", "DOS", "DAS", "E") else p.capitalize() for p in nome.split())


def identificar(nome, p, lista):
    """[nome conhecido, código no Wikidata] de quem está no decreto. Um anunciado só vale se o nome e a pasta combinam."""
    for civil, v in lista["pessoas"].items():
        if mesma(civil, nome):
            return v
    partes = set(limpo(nome).split())
    for quem, cod, onde in lista["anunciados"]:
        if set(limpo(quem).split()) - {"general"} <= partes and chave(onde) == chave(p):
            return [quem, cod]
    return None


def sparql(q):
    return baixar_json(WIKI + urllib.parse.quote(q), tentativas=1)["results"]["bindings"]


def procurar(nomes):
    """Pessoa nova: só aceita quem tem no Wikidata exatamente o nome completo do decreto, é brasileiro, vivo e único."""
    if not nomes:
        return {}
    v = " ".join(f'"{titulo(n)}"@{l}' for n in nomes for l in ("pt", "pt-br", "mul"))
    achou = {}
    for x in sparql("SELECT DISTINCT ?n ?p ?r WHERE { VALUES ?n { %s } ?p rdfs:label|skos:altLabel|wdt:P1477 ?n ; wdt:P31 wd:Q5 ; wdt:P27 wd:Q155 ; rdfs:label ?r . FILTER(lang(?r)='pt') FILTER NOT EXISTS { ?p wdt:P570 ?m } }" % v):
        achou.setdefault(limpo(x["n"]["value"]), {})[x["p"]["value"].rsplit("/", 1)[1]] = x["r"]["value"]
    return {n: [next(iter(a.values())), next(iter(a))] for n in nomes if len(a := achou.get(limpo(n), {})) == 1}


def bytes_de(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
        return r.read()


def fotos(codigos, antes):
    """{código: {foto, arquivo, autor, licenca, nasc}}. Baixa só as fotos novas para data/fotos."""
    r, vistos = {c: dict(v) for c, v in antes.items() if c in codigos}, set()
    try:
        linhas = sparql("SELECT ?p ?f ?n WHERE { VALUES ?p { %s } OPTIONAL { ?p wdt:P18 ?f } OPTIONAL { ?p wdt:P569 ?n } }" % " ".join("wd:" + c for c in codigos))
    except Exception as e:  # noqa: BLE001  (sem o Wikidata, ficam os arquivos já conhecidos)
        print("     Wikidata:", e)
        linhas = []
    for x in linhas:
        c = x["p"]["value"].rsplit("/", 1)[1]
        if c in vistos:
            continue
        vistos.add(c)
        arq = urllib.parse.unquote(x["f"]["value"].rsplit("/", 1)[1]) if "f" in x else None
        a = antes.get(c, {})
        r[c] = dict(a) if a.get("arquivo") == arq else {"arquivo": arq}
        if "n" in x:
            r[c]["nasc"] = x["n"]["value"][:10]
    pasta_fotos = os.path.join(DADOS, "fotos")
    os.makedirs(pasta_fotos, exist_ok=True)
    for c, v in r.items():
        destino = os.path.join(pasta_fotos, c + ".jpg")
        if v.get("arquivo") and os.path.exists(destino) and v["arquivo"] == antes.get(c, {}).get("arquivo"):
            v["foto"] = f"data/fotos/{c}.jpg"
        elif v.get("arquivo"):
            try:
                b = bytes_de("https://commons.wikimedia.org/w/thumb.php?w=250&f=" + urllib.parse.quote(v["arquivo"].replace(" ", "_")))
                if b[:2] != b"\xff\xd8" and b[:4] != b"\x89PNG":
                    raise ValueError("não é imagem")
                with open(destino, "wb") as f:
                    f.write(b)
                v["foto"] = f"data/fotos/{c}.jpg"
            except Exception as e:  # noqa: BLE001
                print("     foto", c, e)
                if getattr(e, "code", 0) == 429:
                    break  # o site pediu calma: o resto fica para a próxima coleta
            time.sleep(.7)
    faltam = [v for v in r.values() if v.get("foto") and not v.get("licenca")]
    try:
        for i in range(0, len(faltam), 40):
            q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "extmetadata", "iiextmetadatafilter": "Artist|LicenseShortName", "titles": "|".join("File:" + v["arquivo"] for v in faltam[i:i + 40])})
            for pg in baixar_json("https://commons.wikimedia.org/w/api.php?" + q, tentativas=1)["query"]["pages"].values():
                m = pg.get("imageinfo", [{}])[0].get("extmetadata", {})
                for v in faltam:
                    if limpo("File:" + v["arquivo"]) == limpo(pg["title"]) and m.get("LicenseShortName"):
                        v["licenca"] = m["LicenseShortName"]["value"]
                        v["autor"] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")))).strip()[:80]
    except Exception as e:  # noqa: BLE001  (o crédito por enquanto é o link do arquivo)
        print("     créditos das fotos:", e)
    return r


# ---------- coleta ----------
def decretos_do_dia(dia):
    r = []
    for sec in SECOES:
        m = re.search(r'<script id="params"[^>]*>(.*?)</script>', baixar(DOU.format(dia, sec)), re.S)
        if not m:
            raise RuntimeError(f"o Diário Oficial de {dia:%d/%m/%Y} não abriu")
        for x in json.loads(m[1]).get("jsonArray", []):
            if x.get("artType") != "Decreto de Pessoal" or "Poder Executivo" not in x.get("hierarchyStr", ""):
                continue
            t = re.search(r'class="texto-dou"[^>]*>(.*?)Este conte', baixar("https://www.in.gov.br/web/dou/-/" + x["urlTitle"]), re.S)
            if not t:
                raise RuntimeError("um decreto não abriu: " + x["urlTitle"])
            texto = html.unescape(re.sub(r"<[^>]+>", " ", t[1]))
            r += [[f"{dia}", *a, x["urlTitle"]] for a in ler_decreto(texto)]
            time.sleep(.3)
    return r


def juntar(atos, novos):
    vistos = {(a[0], a[1], limpo(a[2]), chave(a[3])) for a in atos}
    for a in novos:
        k = (a[0], a[1], limpo(a[2]), chave(a[3]))
        if k not in vistos:
            vistos.add(k)
            atos.append(a)
    return sorted(atos)


def congresso():
    r = {}
    leg = baixar_json("https://dadosabertos.camara.leg.br/api/v2/legislaturas?itens=1")["dados"][0]["id"]
    for x in baixar_json(f"https://dadosabertos.camara.leg.br/api/v2/legislaturas/{leg}/mesa")["dados"]:
        if x["titulo"] == "Presidente" and not x.get("dataFim"):
            r["camara"] = {"nome": x["nome"], "partido": x["siglaPartido"] + "-" + x["siglaUf"], "desde": x["dataInicio"][:10]}
    m = baixar_json("https://legis.senado.leg.br/dadosabertos/composicao/mesaSF.json?v=1")["MesaSenado"]["Colegiados"]["Colegiado"]
    for x in (m if isinstance(m, list) else [m])[0]["Cargos"]["Cargo"]:
        if x["Cargo"] in ("PRESIDENTE", ["PRESIDENTE"]):
            r["senado"] = {"nome": re.sub(r"^Senador[a]? ", "", x["NomeParlamentar"]), "partido": x["Bancada"].strip("()")}
    return r


def presidencia(antes):
    """Presidente da República: o mais recente no Wikidata (cargo Q5176750) que já tomou posse."""
    l = sparql("SELECT ?p ?n ?i WHERE { ?p p:P39 ?s . ?s ps:P39 wd:Q5176750 ; pq:P580 ?i . ?p rdfs:label ?n . FILTER(lang(?n)='pt') FILTER(?i > '2018-01-01T00:00:00Z'^^xsd:dateTime) }")
    l = sorted((x["i"]["value"][:10], x["n"]["value"], x["p"]["value"].rsplit("/", 1)[1]) for x in l if x["i"]["value"][:10] <= f"{agora():%Y-%m-%d}")
    return {"desde": l[-1][0], "nome": l[-1][1], "cod": l[-1][2]} if l else antes


def montar(r, lista, hoje):
    cargos, stf, trocas, saidas = refazer(r["atos"], hoje)
    achados = r.setdefault("achados", {})
    quem = lambda n, p: identificar(n, p, lista) or achados.get(n)
    limite = f"{date.fromisoformat(hoje) - timedelta(days=60)}"
    r["ministros"] = []
    for c in sorted(cargos.values(), key=lambda c: chave(c["pasta"])):
        if c["nome"] or c["desde"] >= limite:
            v = c["nome"] and quem(c["nome"], c["pasta"])
            r["ministros"].append({k: x for k, x in c.items() if k != "nome"} | {"nome": (v[0] if v else titulo(c["nome"])) if c["nome"] else None, "cod": v[1] if v else None})
    r["stf"] = []
    for m in stf:
        v = quem(m["nome"], "Supremo Tribunal Federal")
        n = v[0] if v else titulo(m["nome"])
        r["stf"].append({"nome": n, "cod": v[1] if v else None, "desde": lista["posse_stf"].get(n, m["desde"])})
    nome = lambda n, p: (quem(n, p) or [titulo(n)])[0] if n else None
    r["trocas"] = [t | {"sai": nome(t.get("sai"), t["pasta"]), "entra": nome(t["entra"], t["pasta"])} for t in trocas]
    r["saidas"] = [s | {"nome": nome(s["nome"], s["pasta"])} for s in saidas]
    return cargos, stf


def coletar(status):
    r, lista, hoje = ler("estrutura.json"), conhecidos(), agora().date()
    if not r or not r.get("atos"):
        return status("Diário Oficial: ministros e STF", False, "falta o histórico em data/estrutura.json")
    dia, erro = date.fromisoformat(r["lido"]) - timedelta(days=1), None  # relê o último dia: edições extras saem à noite
    dia = max(dia, hoje - timedelta(days=60))
    try:
        while dia <= hoje:
            r["atos"] = juntar(r["atos"], decretos_do_dia(dia))
            r["lido"] = f"{dia}"
            dia += timedelta(days=1)
    except Exception as e:  # noqa: BLE001
        erro = str(e) or repr(e)
    cargos, stf = montar(r, lista, f"{hoje}")
    status("Diário Oficial: ministros e STF", not erro, erro or f"{sum(bool(m['nome']) for m in r['ministros'])} cargos, lido até {r['lido'][8:]}/{r['lido'][5:7]}/{r['lido'][:4]}")
    try:
        r["congresso"] = congresso()
        status("Câmara e Senado: presidentes", True, " e ".join(v["nome"] for v in r["congresso"].values()))
    except Exception as e:  # noqa: BLE001
        status("Câmara e Senado: presidentes", False, str(e) or repr(e))
    r.setdefault("presidente", lista["presidente"])
    try:  # três consultas ao Wikidata, cada uma podendo falhar sem derrubar as outras
        r["presidente"] = presidencia(r["presidente"])
    except Exception as e:  # noqa: BLE001
        print("     presidente:", e)
    try:
        novos = [c["nome"] for c in cargos.values() if c["nome"] and not identificar(c["nome"], c["pasta"], lista)] + [m["nome"] for m in stf if not identificar(m["nome"], "Supremo Tribunal Federal", lista)]
        try:
            r["achados"] |= procurar([n for n in novos if n not in r["achados"]])
        except Exception as e:  # noqa: BLE001
            print("     nomes novos:", e)
        montar(r, lista, f"{hoje}")
        cods = {x["cod"] for x in [*r["ministros"], *r["stf"], r["presidente"], lista["vice"]] if x.get("cod")} | {c for _, c, _ in lista["anunciados"] if c} | {c["cod"] for c in lista["congresso"].values()}
        r["pessoas"] = fotos(sorted(cods), r.get("pessoas", {}))
        status("Wikimedia: fotos das autoridades", True, f"{sum(bool(p.get('foto')) for p in r['pessoas'].values())} fotos de uso livre")
    except Exception as e:  # noqa: BLE001
        status("Wikimedia: fotos das autoridades", False, str(e) or repr(e))
    for v in r.get("congresso", {}).values():
        v["cod"] = lista["congresso"].get(v["nome"], {}).get("cod")
    r |= {"vice": lista["vice"], "stf_presidente": lista["stf_presidente"], "aviso": lista["aviso"], "anunciados": [{"nome": n, "cod": c, "pasta": p} for n, c, p in lista["anunciados"]]}
    gravar("estrutura.json", r)
