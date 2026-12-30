"""Mulheres e homens no trabalho: IBGE (Pnad Contínua e Cadastro de Empresas) e saldo de vagas por sexo (Novo Caged)."""
import re
import subprocess
from comum import agora, gravar, ler, numero
import caged

API = "https://servicodados.ibge.gov.br/api/v3/agregados/"
SEXO = {"4": 0, "5": 1}  # homens, mulheres: a mesma ordem em todos os pares deste arquivo
PNAD = {"desemprego": 4099, "participacao": 4096, "informal": 12466, "ocupados": 4090}


def pares(d, local=False):
    """{variável: {período ou local: [homens, mulheres]}}; com local, usa só o último período."""
    r = {}
    for v in d:
        q = r.setdefault(int(v["id"]), {})
        for x in v["resultados"]:
            sexo = next((k for c in x["classificacoes"] if str(c["id"]) == "2" for k in c["categoria"]), None)
            if sexo not in SEXO:
                continue
            for s in x["series"]:
                p = sorted(s["serie"])
                for chave, valor in ([(s["localidade"]["id"], s["serie"][p[-1]])] if local else s["serie"].items()):
                    if (n := numero(valor)) is not None:
                        q.setdefault(chave, [None, None])[SEXO[sexo]] = n
        r[int(v["id"])] = {k: x for k, x in q.items() if None not in x}
    return r


def pnad(baixar_ibge, siglas):
    ids = "|".join(map(str, PNAD.values()))
    a = pares(baixar_ibge(f"{API}4093/periodos/all/variaveis/{ids}?localidades=N1[all]&classificacao=2[4,5]"))
    r = {k: a[i] for k, i in PNAD.items()}
    r["salario"] = pares(baixar_ibge(f"{API}5436/periodos/all/variaveis/5933?localidades=N1[all]&classificacao=2[4,5]"))[5933]
    r["horas"] = pares(baixar_ibge(f"{API}6371/periodos/-5/variaveis/8190?localidades=N1[all]&classificacao=2[4,5]"))[8190]
    r["casa"] = pares(baixar_ibge(f"{API}10566/periodos/all/variaveis/14067?localidades=N1[all]&classificacao=2[4,5]|2382[83264]"))[14067]
    if min(len(r[k]) for k in ("salario", "desemprego")) < 20 or not r["horas"]:
        raise RuntimeError("tabelas por sexo incompletas")
    uf = pares(baixar_ibge(f"{API}5436/periodos/-1/variaveis/5933?localidades=N3[all]&classificacao=2[4,5]"), True)[5933]
    r["salario_uf"] = {siglas[k]: v for k, v in uf.items() if k in siglas}
    return r


def par_sexo(paginas, exige):
    """Saldo [homens, mulheres] da página de características individuais: dois números lado a lado abaixo de "Saldo por Sexo"."""
    for pg in paginas:
        t = " ".join(pg)
        if "Saldo por Sexo" not in t or not re.search(exige, t, re.I):
            continue
        for l in pg:
            m = re.match(rf"([+-]?) ?({caged.N}) ([+-]?) ?({caged.N})(?: |$)", l)  # os números do gráfico vizinho podem vir na mesma linha
            if m:
                n = [int(m[i + 1].replace(".", "")) * (-1 if m[i] == "-" else 1) for i in (1, 3)]
                yield n


def saldo_sexo(paginas, exige, total):
    """Só aceita o par que soma o total de vagas do mesmo relatório."""
    for p in par_sexo(paginas, exige):
        if abs(sum(p) - total) <= max(50, abs(total) * .001):
            return p
    return None


def salario_admissao(pdf):
    """[homens, mulheres] do salário de quem foi contratado no último mês do gráfico (a coluna mais à direita)."""
    x = subprocess.run(["pdftotext", "-bbox", "-", "-"], input=pdf, capture_output=True, check=True, timeout=120).stdout.decode("utf-8", "ignore")
    for pg in x.split("<page ")[1:]:
        w = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>(.*?)</word>', pg)
        t = " ".join(q[2] for q in w)
        if not re.search(r"ADMISSÃO POR SEXO", t):
            continue
        v = sorted((float(a), float(b), float(n.replace(".", "").replace(",", "."))) for a, b, n in w if re.fullmatch(r"\d\.\d{3},\d\d", n) and not n.endswith("00,00"))
        if len(v) != 26:
            return None
        cima, baixo = sorted(v, key=lambda q: -q[2])[:13], sorted(v, key=lambda q: -q[2])[13:]
        # a legenda põe homens primeiro; as duas linhas nunca se cruzaram. Se um dia chegarem perto, não arrisca.
        if min(q[2] for q in cima) - max(q[2] for q in baixo) < 60:
            return None
        return [max(cima)[2], max(baixo)[2]]
    return None


def vagas():
    pagina, corpo = caged.abrir(caged.BASE)
    m = re.search(r"/(20\d\d)/([a-z]+)/", pagina)
    ano, mes = int(m[1]), m[2]
    r = {"periodo": f"{ano}{caged.MESES.index(mes) + 1:02d}", "pagina": pagina, "anos": {}}
    for a, nome in ((ano, mes), (ano - 1, mes), (ano - 1, "dezembro"), (ano - 2, "dezembro")):
        try:
            p, c = (pagina, corpo) if a == ano else caged.abrir(f"{caged.BASE}/{a}/{nome}/pagina-inicial")
            pdf = caged.abrir(caged.links(p, c.decode("utf-8", "ignore"))["apresentacao"])[1]
            pg = caged.linhas(pdf)
            # janeiro a novembro têm página própria do acumulado; o total confere com a tabela de setores
            tot = caged.tabela(pg, caged.GRANDES | {"BR": "Total"}, "Acumulado", caged.RESTO)
            s = saldo_sexo(pg, r"JANEIRO\s+A\s+", tot["BR"][2]) if tot else None
            if s:
                r["anos"][f"{a}{caged.MESES.index(nome) + 1:02d}"] = s
            if a == ano:
                total = (ler("caged.json") or {}).get("setor", {}).get("serie", {})
                r["mes"] = saldo_sexo(pg, r"SEM AJUSTES", total[r["periodo"]]) if r["periodo"] in total else None
                r["admissao"] = salario_admissao(pdf)
        except (OSError, KeyError, subprocess.SubprocessError):
            if a == ano:
                raise
    if r["periodo"] not in r["anos"]:
        raise RuntimeError("não encontrei o saldo por sexo no relatório")
    return r


def coletar(baixar_ibge, siglas, status):
    r = ler("genero.json") or {}
    try:
        r["pnad"] = pnad(baixar_ibge, siglas)
        status("IBGE: mulheres e homens no trabalho", True, "até " + max(r["pnad"]["salario"]))
    except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
        status("IBGE: mulheres e homens no trabalho", False, str(e) or repr(e))
    novo = ((ler("caged.json") or {}).get("setor") or {}).get("periodo", "")
    if not r.get("vagas") or r["vagas"]["periodo"] < novo:  # relatório mensal: só relê quando sai um mês novo
        try:
            r["vagas"] = vagas()
        except Exception as e:  # noqa: BLE001
            status("Ministério do Trabalho: vagas por sexo", False, str(e) or repr(e))
            novo = None
    if novo is not None:
        status("Ministério do Trabalho: vagas por sexo", True, "até " + r["vagas"]["periodo"])
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("genero.json", r)
