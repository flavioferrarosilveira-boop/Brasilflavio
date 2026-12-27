"""Emprego com carteira (Novo Caged): vagas por setor (Banco Central) e contratações e demissões por estado (Ministério do Trabalho)."""
import html
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from comum import agora, baixar_json, gravar, ler

TOTAL = 28763
SETORES = {28764: "Agropecuária", 28765: "Mineração e petróleo", 28766: "Indústria de transformação", 28767: "Energia, água e esgoto",
           28770: "Construção", 28771: "Comércio", 28772: "Serviços"}


def serie(codigo):
    u = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=01/12/2019"
    return {x["data"][6:] + x["data"][3:5]: int(float(x["valor"])) for x in baixar_json(u)}


def saldos(estoque):
    """Vagas criadas em cada mês: diferença entre estoques seguidos."""
    m = sorted(estoque)
    return {b: estoque[b] - estoque[a] for a, b in zip(m, m[1:])}


def setores():
    with ThreadPoolExecutor(3) as ex:
        e = dict(zip([TOTAL, *SETORES], ex.map(serie, [TOTAL, *SETORES])))
    p = max(e[TOTAL])
    total = saldos(e[TOTAL])
    itens = []
    for c, n in SETORES.items():
        s = saldos(e[c])
        ano = lambda a: sum(v for k, v in s.items() if k[:4] == str(a) and k[4:] <= p[4:])
        doze = sum(s[k] for k in sorted(s)[-12:])
        itens.append({"nome": n, "estoque": e[c][p], "mes": s[p], "ano": [ano(int(p[:4])), ano(int(p[:4]) - 1)], "doze": doze})
    if abs(sum(i["mes"] for i in itens) - total[p]) > 200:
        raise RuntimeError("a soma dos setores não bate com o total do Caged")
    return {"periodo": p, "estoque": e[TOTAL][p], "serie": total, "setores": itens}


# ---- contratações, demissões e estados: relatórios em PDF do Ministério do Trabalho ----
BASE = ("https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/acoes-e-programas/programas-projetos-acoes-obras-e-atividades/"
        "estatisticas-trabalho/novo-caged")
MESES = ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
GRANDES = {"Agropecuária": "Agricultura, pecuária", "Indústria": "Indústria geral", "Construção": "Construção", "Comércio": "Comércio; reparação", "Serviços": "Serviços"}
RESTO = r"(?:,? [a-zà-ú][^\d]*?)?"
N = r"-?\d{1,3}(?:\.\d{3})*"


def abrir(u):
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
                return r.geturl(), r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404 or t == 3:
                raise
        except OSError:
            if t == 3:
                raise
        time.sleep(3 * (t + 1))


def linhas(pdf):
    """Linhas de cada página, juntando as palavras que estão na mesma altura (o texto corrido do PDF embaralha as tabelas)."""
    x = subprocess.run(["pdftotext", "-bbox", "-", "-"], input=pdf, capture_output=True, check=True, timeout=120).stdout.decode("utf-8", "ignore")
    paginas = []
    for pg in x.split("<page ")[1:]:
        palavras = sorted(((float(b) + float(d)) / 2, float(a), html.unescape(t)) for a, b, d, t in
                          re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*?)</word>', pg))
        linha, y0, saida = [], None, []
        for y, xx, t in palavras:
            if y0 is not None and y - y0 > 3:
                saida.append(" ".join(w for _, w in sorted(linha)))
                linha = []
            if not linha:
                y0 = y
            linha.append((xx, t))
        paginas.append(saida + [" ".join(w for _, w in sorted(linha))])
    return paginas


def tabela(paginas, nomes, exige, meio=""):
    """{nome: [admissões, desligamentos, saldo]} da primeira página que tem todos os nomes e o texto exigido.
    meio: o que pode vir entre o começo do nome e os números."""
    for pg in paginas:
        if not re.search(exige, " ".join(pg), re.I):
            continue
        r = {}
        for nome, inicio in nomes.items():
            # às vezes o título lateral separa o nome dos números: junta com a linha vizinha que só tem números
            soltas = [f"{l} {v}" for i, l in enumerate(pg) if l == inicio for v in pg[max(0, i - 1):i + 2] if re.match(rf"{N} {N} {N}(?: |$)", v)]
            for l in pg + soltas:
                m = re.match(rf"{re.escape(inicio)}{meio} ({N}) ({N}) ({N})(?: |$)", l)
                if m:
                    v = [int(q.replace(".", "")) for q in m.groups()]
                    if v[0] - v[1] == v[2]:  # a própria linha tem de fechar
                        r.setdefault(nome, v)
        if len(r) == len(nomes):
            return r
    return None


def links(pagina, corpo):
    """Endereços do sumário e da apresentação, pelo texto do link (o nome do arquivo muda de mês para mês)."""
    r = {}
    for u, t in re.findall(r'<a [^>]*href="([^"]*)"[^>]*>(.*?)</a>', corpo, re.S):
        t = re.sub(r"<[^>]+>|\s+", " ", html.unescape(t)).strip().lower()
        for chave, ini in (("sumario", "sumário executivo"), ("apresentacao", "apresentação.pdf")):
            if t.startswith(ini):
                r.setdefault(chave, urllib.parse.urljoin(pagina, html.unescape(u)))
    return r


def acumulado(paginas, nomes_uf):
    uf = tabela(paginas, nomes_uf | {"BR": "Brasil"}, "Acumulado")
    se = tabela(paginas, GRANDES | {"BR": "Total"}, "Acumulado", RESTO)
    return uf, se


def relatorio(nomes_uf):
    """nomes_uf: {sigla: nome do estado}"""
    pagina, corpo = abrir(BASE)
    m = re.search(r"/(20\d\d)/([a-z]+)/", pagina)
    ano, mes = int(m[1]), MESES.index(m[2]) + 1
    l = links(pagina, corpo.decode("utf-8", "ignore"))
    with ThreadPoolExecutor(2) as ex:
        s, a = (linhas(x[1]) for x in ex.map(abrir, (l["sumario"], l["apresentacao"])))
    texto_uf = tabela(s, nomes_uf | {"BR": "Total"}, "Unidade da Federação")
    texto_se = tabela(s, GRANDES | {"BR": "Total"}, "Grupamento de Atividades", RESTO)
    uf, se = acumulado(a, nomes_uf)
    if mes == 1 and not uf:
        uf, se = texto_uf, texto_se
    if not (texto_uf and texto_se and uf and se):
        raise RuntimeError("não encontrei as tabelas no relatório do Ministério")
    for t in (texto_uf, texto_se, uf, se):
        for i in range(3):
            soma = sum(v[i] for k, v in t.items() if k != "BR")
            if abs(soma - t["BR"][i]) > max(1500, t["BR"][0] * .001):  # sobra só a linha "não identificado"
                raise RuntimeError("a soma dos estados ou setores não bate com o total")
    salario = {}
    for pg in s:
        for sig, nome in (nomes_uf | {"BR": "Brasil"}).items():
            for x in pg:
                q = re.match(rf"{nome} (\d\.\d{{3}},\d\d) (-?\d+,\d\d)$", x)
                if q:
                    salario[sig] = [float(q[1].replace(".", "").replace(",", ".")), float(q[2].replace(",", "."))]
    try:
        p2, c2 = abrir(f"{BASE}/{ano - 1}/{MESES[mes - 1]}/pagina-inicial")
        uf_b, se_b = acumulado(linhas(abrir(links(p2, c2.decode("utf-8", "ignore"))["apresentacao"])[1]), nomes_uf)
    except (OSError, KeyError, subprocess.SubprocessError):
        uf_b = se_b = None  # sem o relatório do ano anterior, mostra só o atual
    monta = lambda m, a, b: {k: {"mes": m[k], "ano": a[k], "ano_ant": b[k] if b else None} for k in m}
    return {"periodo": f"{ano}{mes:02d}", "pagina": pagina, "estados": monta(texto_uf, uf, uf_b), "grandes": monta(texto_se, se, se_b), "salario": salario}


def coletar(nomes_uf, status):
    d = {"gerado_em": agora().isoformat(timespec="minutes"), "setor": setores()}
    antes = (ler("caged.json") or {}).get("mte")
    # os relatórios são mensais: só lê os PDFs quando o Banco Central já tem um mês mais novo que o guardado
    if antes and antes["periodo"] >= d["setor"]["periodo"]:
        d["mte"], erro = antes, None
    else:
        try:
            d["mte"], erro = relatorio(nomes_uf), None
        except Exception as e:  # noqa: BLE001 - mantém o último relatório válido
            d["mte"], erro = antes, e
    gravar("caged.json", d)
    status("Banco Central: empregos com carteira por setor", True, f"até {d['setor']['periodo']}")
    status("Ministério do Trabalho: Novo Caged por estado", not erro, f"erro: {erro}" if erro else f"até {d['mte']['periodo']}, {len(d['mte']['estados']) - 1} estados")
