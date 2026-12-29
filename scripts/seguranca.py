"""Segurança: ocorrências (Ministério da Justiça, Sinesp), presídios (Senappen), homicídios no mundo (Banco Mundial) e gasto dos estados (Tesouro)."""
import csv
import io
import json
import os
import re
import tempfile
import urllib.request
from datetime import date
import sinesp
from comum import UA, agora, baixar, baixar_json, gravar, ler, numero
from config import G20, UFS
from municipios import chave

MJ = "https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/estatistica/download/dnsp-base-de-dados/bancovde-{}.xlsx/@@download/file"
PRESOS = "https://www.gov.br/senappen/pt-br/servicos/sisdepen/bases-de-dados"
BM = "https://api.worldbank.org/v2/country/{}/indicator/VC.IHR.PSRC.P5?format=json&per_page=2000&date=2010:{}"
# chave: (nome na planilha, coluna: 0 vítimas, 1 ocorrências, 2 peso em kg)
EVENTOS = {"homicidio": ("Homicídio doloso", 0), "feminicidio": ("Feminicídio", 0), "latrocinio": ("Roubo seguido de morte (latrocínio)", 0), "lesao": ("Lesão corporal seguida de morte", 0),
           "policia": ("Morte por intervenção de Agente do Estado", 0), "agente": ("Morte de Agente do Estado", 0), "tentativa": ("Tentativa de homicídio", 0), "estupro": ("Estupro", 0), "vulneravel": ("Estupro de vulnerável", 0),
           "desaparecida": ("Pessoa Desaparecida", 0), "localizada": ("Pessoa Localizada", 0), "roubo_veiculo": ("Roubo de veículo", 1), "furto_veiculo": ("Furto de veículo", 1), "carga": ("Roubo de carga", 1),
           "banco": ("Roubo a instituição financeira", 1), "trafico": ("Tráfico de drogas", 1), "armas": ("Arma de Fogo Apreendida", 1), "prisoes": ("Mandado de prisão cumprido", 1),
           "cocaina": ("Apreensão de Cocaína", 2), "maconha": ("Apreensão de Maconha", 2)}
MESES_GUARDADOS = 3  # anos com detalhe por mês e estado


def compactar(bruto, cidades, ano, ids):
    """Uma linha de 12 meses por ocorrência e estado; cidades pelo código do IBGE."""
    ms = [f"{ano}-{m:02}" for m in range(1, 13)]
    ev = {k: {u: [round(q.get(m, [0, 0, 0])[c]) for m in ms] for u, q in sorted(bruto.get(n, {}).items())} for k, (n, c) in EVENTOS.items()}
    cid = {}
    for (u, n), q in cidades.items():
        i = ids.get((u, chave(n)))
        if i:
            cid[str(i)] = [round(q.get(m, 0)) for m in ms]
    return ev, cid


def limpar_erros(meses, k):
    """Peso digitado errado (gramas como quilos): mais de 10 vezes o maior mês dos outros estados e do próprio estado sai da soma."""
    achados = []
    todos = [(v, u, a, i) for a, q in meses.items() for u, l in q[k].items() for i, v in enumerate(l)]
    todos.sort(reverse=True)
    while len(todos) > 1 and todos[0][0] > 10 * todos[1][0]:
        v, u, a, i = todos.pop(0)
        meses[a][k][u][i] = 0
        achados.append([k, u, f"{a}-{i + 1:02}", v])
    return achados


def ultimo_mes(ano, ev):
    """Último mês em que todos os estados já informaram homicídios."""
    for m in range(12, 0, -1):
        if sum(1 for l in ev["homicidio"].values() if l[m - 1]) >= 26:
            return f"{ano}-{m:02}"


def faltas(meses, ate):
    """Estados que pararam de informar uma ocorrência comum nos últimos meses."""
    r, a, m = [], ate[:4], int(ate[5:])
    for k, q in meses[a].items():
        for u, l in q.items():
            z = 0
            while z < m and not l[m - 1 - z]:
                z += 1
            antes = meses[str(int(a) - 1)][k].get(u, [0])
            if z and sum(antes) / 12 >= 10:
                r.append([k, u, z])
    return r


def lacunas(r):
    """{ocorrência: {ano: [estados que passaram quase o ano sem informar]}}, comparando com o último ano fechado."""
    ult, s = max(r["anual"]), {}
    for a, q in r["anual"].items():
        for k, l in q.items():
            f = [u for u, v in l.items() if r["anual"][ult][k].get(u, 0) >= 24 and v < .03 * r["anual"][ult][k][u]]
            f += [u for u, v in r["anual"][ult][k].items() if v >= 24 and u not in l]
            if f:
                s.setdefault(k, {})[a] = sorted(f)
    return s


def baixar_arquivo(url, destino):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r, open(destino, "wb") as f:
        while b := r.read(1 << 20):
            f.write(b)
        tam = r.headers.get("Content-Length")
    if tam and int(tam) != os.path.getsize(destino):
        raise RuntimeError("o arquivo do Ministério da Justiça veio cortado")


def guardar_ano(r, ano, arquivo):
    ids = {(x[2], chave(x[1])): x[0] for x in ler("municipios.json")["lista"] if (x[3] or 0) >= 1e5}
    ev, cid = compactar(*sinesp.somar(arquivo), ano, ids)
    if len(ev["homicidio"]) < 27 or any(not ev[k] for k in EVENTOS):
        raise RuntimeError(f"faltam estados ou ocorrências no banco de {ano}")
    r.setdefault("meses", {})[str(ano)], r.setdefault("cidades", {})[str(ano)] = ev, cid


def fechar(r):
    ms = r["meses"]
    r["erros"] = [x for x in r.get("erros", []) if x[2][:4] not in ms] + [e for k in ("cocaina", "maconha") for e in limpar_erros(ms, k)]
    a = max(ms)
    r["ate"] = ultimo_mes(a, ms[a]) or f"{int(a) - 1}-12"
    for y, q in ms.items():
        if y < r["ate"][:4] or r["ate"].endswith("-12"):
            r.setdefault("anual", {})[y] = {k: {u: sum(l) for u, l in v.items()} for k, v in q.items()}
    for y in sorted(ms)[:-MESES_GUARDADOS]:
        del ms[y], r["cidades"][y]
    r["faltas"], r["lacunas"] = faltas(ms, r["ate"]), lacunas(r)


def ocorrencias(r):
    if r.get("dia_mj") and (agora().date() - date.fromisoformat(r["dia_mj"])).days < 7:  # arquivos de 25 MB, atualizados uma vez por mês
        return f"até {r['ate']}"
    n = json.loads(json.dumps({k: r[k] for k in ("meses", "cidades", "anual", "erros") if k in r}))
    ano = agora().year
    with tempfile.TemporaryDirectory() as t:
        for a in (ano - 1, ano):
            p = os.path.join(t, f"{a}.xlsx")
            try:
                baixar_arquivo(MJ.format(a), p)
                guardar_ano(n, a, p)
            except Exception:  # noqa: BLE001
                if a == ano and agora().month <= 3:
                    continue  # o arquivo do ano novo ainda não saiu
                raise
    fechar(n)
    r.update(n, dia_mj=agora().date().isoformat())
    return f"até {r['ate']}"


def somar_presos(texto):
    """{UF: [presos em celas, vagas, sem condenação, em prisão domiciliar]}"""
    l = csv.reader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";")
    cab = next(l)
    c = lambda *ns: next(i for i, x in enumerate(cab) if x.strip() in ns)
    uf, tipo = c("UF"), c("Tipo do Estabelecimento", "Tipo de Recolhimento")
    vagas = [i for i, x in enumerate(cab) if re.fullmatch(r"1\.3 Capacidade do estabelecimento \| (Masculino|Feminino) \| Total", x.strip())]
    tot, prov = c("4.1 População prisional | Total"), c("4.1 População prisional | Presos provisórios (sem condenação) | Total")
    r = {}
    for x in l:
        if len(x) <= tot or len(x[uf]) != 2:
            continue
        q = r.setdefault(x[uf], [0, 0, 0, 0])
        n = lambda i: numero(x[i].replace(",", ".")) or 0
        if x[tipo].startswith("Domiciliar"):
            q[3] += n(tot)
        else:
            q[0] += n(tot)
            q[1] += sum(n(i) for i in vagas)
            q[2] += n(prov)
    return {u: [round(v) for v in q] for u, q in sorted(r.items())}


def presidios(r):
    p = r.setdefault("presos", {})
    t = baixar(PRESOS).replace("\\u002F", "/")
    arq = {}
    for u, a, s in re.findall(r'"@id":"([^"]*base-de-dados-(20\d\d)-([12])-semestre[^"]*\.csv/@@download/file)"', t):
        arq[f"{a}/{s}"] = u
    for k in sorted(arq)[-6:]:
        if k not in p:
            d = somar_presos(baixar(arq[k], espera=90))
            if len(d) < 27:
                raise RuntimeError(f"faltam estados em {k}")
            p[k] = d
    return f"até {max(p)}"


def mundo(r):
    d = baixar_json(BM.format(";".join([*G20]), agora().year))[1]
    s = {}
    for x in d:
        if x["value"] is not None:
            s.setdefault(x["countryiso3code"], {})[x["date"]] = round(x["value"], 1)
    if "BRA" not in s:
        raise RuntimeError("faltou o Brasil")
    r["mundo"] = s
    return f"{len(s)} países, Brasil até {max(s['BRA'])}"


def populacao(r):
    """População do ano por estado e nome das cidades grandes, a partir dos municípios do IBGE."""
    l = ler("municipios.json")["lista"]
    p = {}
    for x in l:
        p[x[2]] = p.get(x[2], 0) + (x[3] or 0)
    r["populacao"] = {u: round(v) for u, v in sorted(p.items())}
    ult = r["cidades"][max(r["cidades"])]
    r["cidadesNomes"] = {str(x[0]): [x[1], x[2], round(x[3])] for x in l if str(x[0]) in ult}


def gasto_novo(r):
    """Quando os 27 estados fecham o ano no Tesouro, ele entra na série de gasto."""
    c = (ler("contas.json") or {}).get("estados", {})
    pr = {tuple(q["periodo"]) for q in c.values()}
    if len(c) == 27 and len(pr) == 1 and (p := next(iter(pr)))[1] == 12:
        r.setdefault("gasto", {})[str(p[0])] = {u: next((a[1] for a in q["areas"] if a[0] == "Segurança pública"), None) for u, q in c.items()}
    return "série de gasto dos estados"


def coletar(status):
    r = ler("seguranca.json") or {}
    for nome, fn in (("Ministério da Justiça: ocorrências criminais", ocorrencias), ("Senappen: presídios", presidios), ("Banco Mundial: homicídios no mundo", mundo)):
        try:
            status(nome, True, fn(r))
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
    gasto_novo(r)
    populacao(r)
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("seguranca.json", r)
