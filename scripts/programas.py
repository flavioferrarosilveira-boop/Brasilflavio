"""Pé-de-Meia, Gás do Povo, Farmácia Popular e Minha Casa Minha Vida: gasto e quem recebe.
Os arquivos do Portal da Transparência trazem nomes e CPFs: aqui só se somam totais por estado, nada pessoal é guardado."""
import csv, io, re, subprocess, tempfile, time, urllib.error, urllib.request, zipfile
from collections import defaultdict
from comum import UA, agora, gravar, ler

CGU = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/{}/{}_{}.zip"
GOV = "https://www.gov.br/"
FARMACIA = GOV + "saude/pt-br/composicao/sectics/farmacia-popular/publicacoes"
GAS = GOV + "mds/pt-br/acoes-e-programas/gas-do-povo/informes"
CASAS = GOV + "cidades/pt-br/acesso-a-informacao/acoes-e-programas/habitacao/programa-minha-casa-minha-vida/bases-de-dados-do-programa-minha-casa-minha-vida"
# ação do orçamento federal -> programa
ACOES = {"21DV": "gas", "20YR": "farmacia", "20YS": "farmacia", "00AF": "moradia", "00CY": "moradia", "00CX": "moradia", "00CW": "moradia", "0E64": "moradia", "00TI": "moradia",
         "00XF": "moradia_credito", "00W2": "pe_de_meia_fundo"}
UFS = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split()
MES = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
INICIO, LIMITE = "201901", 240  # primeiro mês; segundos por coleta, o resto fica para o dia seguinte


def abrir(url, metodo="GET", espera=100):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}, method=metodo), timeout=espera)


def numero(v):
    """'1.234,56' -> 1234.56"""
    return float(v.replace(".", "").replace(",", ".")) if v and v.strip() else 0.0


def linhas_zip(arquivo):
    z = zipfile.ZipFile(arquivo)
    yield from csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), "cp1252", errors="replace"), delimiter=";")


def somar_despesas(linhas):
    """R$ milhões pagos no mês, por programa, com os pagamentos de contas de anos anteriores."""
    s = dict.fromkeys(set(ACOES.values()), 0.0)
    for x in linhas:
        if k := ACOES.get(x["Código Ação"]):
            s[k] += numero(x["Valor Pago (R$)"]) + numero(x["Valor Restos a Pagar Pagos (R$)"])
    return {k: round(v / 1e6, 2) for k, v in s.items()}


def somar_alunos(linhas):
    """{UF: [estudantes, R$ milhões]}. O portal esconde nome, CPF e NIS dos menores: eles são contados pelo NIS do responsável.
    Duas parcelas do mesmo tipo e período no mesmo responsável são dois irmãos; de períodos diferentes, um estudante só."""
    parcelas, s = defaultdict(lambda: defaultdict(int)), defaultdict(float)
    for x in linhas:
        v, uf = numero(x["VALOR PARCELA"]), x["UF"]
        s[uf] += v
        if v > 0:
            quem = x["NIS BENEFICIÁRIO"] or "r" + x["NIS RESPONSÁVEL"]
            parcelas[uf][(quem, x["TIPO INCENTIVO"], x["PERÍODO INCENTIVO"])] += 1
    r = {}
    for u in UFS:
        if u in s:
            gente = {}
            for (quem, *_), n in parcelas[u].items():
                gente[quem] = max(gente.get(quem, 0), n)
            r[u] = [sum(gente.values()), round(s[u] / 1e6, 3)]
    return r


def somar_gas(linhas):
    """{UF: [recargas retiradas, R$ milhões]}"""
    s = defaultdict(lambda: [0, 0.0])
    for x in linhas:
        s[x["UF"]][0] += 1
        s[x["UF"]][1] += numero(x["VALOR BENEFÍCIO"])
    return {u: [s[u][0], round(s[u][1] / 1e6, 3)] for u in UFS if u in s}


BASES = {"despesas": ("despesas-execucao", "Despesas", somar_despesas, INICIO), "pe_de_meia": ("pe-de-meia", "PeDeMeia", somar_alunos, "202403"),
         "gas_uf": ("gas-do-povo", "GasdoPovo", somar_gas, "202511")}


def meses(de):
    a, m, h = int(de[:4]), int(de[4:]), agora()
    while (a, m) < (h.year, h.month):
        yield f"{a}{m:02d}"
        a, m = (a, m + 1) if m < 12 else (a + 1, 1)


def ler_mes(base, m):
    pasta, nome, fn, _ = BASES[base]
    with tempfile.TemporaryFile() as f:
        with abrir(CGU.format(pasta, m, nome)) as r:
            quando = r.headers.get("Last-Modified", "")
            while b := r.read(1 << 20):
                f.write(b)
        return fn(linhas_zip(f)), quando


def portal(r, base, fim):
    """Lê os meses que faltam e confere de novo os três mais novos; mês sem arquivo não teve pagamento."""
    pasta, nome, _, de = BASES[base]
    d, visto = dict(r.get(base, {})), r.setdefault("visto", {})
    lista = list(meses(de))
    conferir, recusado = {x.replace("-", "") for x in sorted(d)[-3:]}, []
    for m in reversed(lista):
        k, ref = f"{m[:4]}-{m[4:]}", f"{base}-{m}"
        if k in d and m not in conferir:
            continue
        if time.time() > fim:
            break
        try:
            if k in d:
                with abrir(CGU.format(pasta, m, nome), "HEAD", 30) as x:
                    if x.headers.get("Last-Modified", "") == visto.get(ref):
                        continue
            novo, visto[ref] = ler_mes(base, m)
            if novo:
                d[k] = novo
        except urllib.error.HTTPError as e:
            if e.code not in (403, 404):
                raise
            if k in d:  # um mês que já existia não some: é o portal recusando a leitura
                recusado.append(k)
    if not d:
        raise RuntimeError("nenhum mês disponível")
    novos = {f"{base}-{x.replace('-', '')}" for x in sorted(d)[-3:]}
    r[base], r["visto"] = dict(sorted(d.items())), {k: v for k, v in visto.items() if not k.startswith(base + "-") or k in novos}
    if recusado:
        raise RuntimeError(f"o portal recusou a leitura de {recusado[0]}; ficam os dados até {max(d)}")
    return f"{len(d)} meses, até {max(d)}"


def ler_boletim(t):
    """Pessoas atendidas e valor pago por ano no boletim da Farmácia Popular."""
    mes = re.search(r"BOLETIM\s+([A-ZÇ]+)/(\d{4})", t)
    b = t[t.index("Quantidade de pessoas atendidas no Brasil"):]
    v = [int(x.replace(".", "")) for x in re.findall(r"\d{1,3}(?:\.\d{3}){2,}", b)[:5]]
    ano = int(mes[2])
    c = t[t.index("por região e estado"):]
    ufs = {}
    for u in UFS:
        l = re.search(rf"^\s*{u}\s+((?:[\d.]+\s+){{4}}[\d.]+)\s*$", c, re.M)
        ufs[u] = [int(x.replace(".", "")) for x in l[1].split()]
    rep = [numero(x) for x in re.findall(r"R\$ ([\d.]+,\d\d)", t[t.index("Valor de repasse anual"):])[:5]]
    if len(v) != 5 or not all(1e7 < x < 2e8 for x in v) or not all(1e9 < x < 1e11 for x in rep):
        raise RuntimeError("o boletim da Farmácia Popular mudou")
    return {"mes": f"{ano}-{MES.index(mes[1].lower().replace('ç', 'c')) + 1:02d}", "anos": [ano - 4 + i for i in range(5)], "pessoas": v, "valor": [round(x / 1e6, 1) for x in rep], "ufs": ufs}


def farmacia(r, fim):
    pag, erro = abrir(FARMACIA).read().decode("utf-8", "replace"), "nenhum boletim na página"
    for u in dict.fromkeys(re.findall(r'href="([^"]*/boletim[^"]*?\.pdf)(?:/view)?"', pag)):
        t = texto_pdf(u)
        try:  # alguns boletins são só imagem: passa para o anterior
            novo = ler_boletim(t)
        except (ValueError, TypeError, IndexError, RuntimeError) as e:
            erro = str(e)
            continue
        if novo["mes"] >= r.get("farmacia", {}).get("mes", ""):
            r["farmacia"] = novo
        return "até " + r["farmacia"]["mes"]
    raise RuntimeError("não consegui ler o boletim: " + erro)


def texto_pdf(url):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(abrir(url).read())
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True, timeout=60).stdout


def ler_familias_gas(t):
    m = re.search(r"([\d.]{9,}) famílias beneficiárias no Brasil em (\w+) de (\d{4})", t)
    return {"mes": f"{m[3]}-{MES.index(m[2].lower().replace('ç', 'c')) + 1:02d}", "familias": int(m[1].replace(".", ""))} if m else None


def familias_gas(r, fim):
    pag = abrir(GAS).read().decode("utf-8", "replace")
    for u in list(dict.fromkeys(re.findall(r'href="([^"]*/informes/informe-gas-do-povo[^"/]*)"', pag)))[:4]:
        if (n := ler_familias_gas(texto_pdf(u))) and n["mes"] >= r.get("gas_familias", {}).get("mes", ""):
            r["gas_familias"] = n
            break
    if "gas_familias" not in r:
        raise RuntimeError("não achei o panorama mensal")
    return "até " + r["gas_familias"]["mes"]


def somar_casas(fgts, ogu):
    """{"fgts": {ano: [casas, financiado, desconto]}, "ogu": {ano: [casas, entregues, contratado]}, "ufs": {UF: {ano: [casas fgts, casas ogu]}}} em R$ milhões."""
    a, b, u = defaultdict(lambda: [0.0] * 3), defaultdict(lambda: [0.0] * 3), defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for x in fgts:
        ano = x["num_ano_financiamento"]
        if ano >= "2009":
            for i, k in enumerate(("qtd_uh_financiadas", "vlr_financiamento", "vlr_subsidio")):
                a[ano][i] += numero(x[k]) / (1e6 if i else 1)
            u[x["txt_uf"]][ano][0] += int(numero(x["qtd_uh_financiadas"]))
    for x in ogu:
        ano = x["dt_assinatura"][-4:]
        if ano >= "2009" and "Cancelado" not in x["txt_situacao_empreendimento"]:
            for i, k in enumerate(("qtd_uh", "qtd_uh_entregues", "val_contratado_total")):
                b[ano][i] += numero(x[k]) / (1e6 if i == 2 else 1)
            u[x["txt_sigla_uf"]][ano][1] += int(numero(x["qtd_uh"]))
    arr = lambda d: {k: [round(v[0]), round(v[1], 1), round(v[2], 1)] for k, v in sorted(d.items())}
    return {"fgts": arr(a), "ogu": arr(b), "ufs": {k: {y: u[k][y] for y in sorted(u[k])[-3:]} for k in UFS if k in u}}


def casas(r, fim):
    pag = abrir(CASAS).read().decode("utf-8", "replace")
    links = [re.search(rf'href="([^"]+view_dados_abertos_{p}_(\d{{8}})[^"]*\.zip)"', pag) for p in ("fgts_sintetico", "ogu")]
    if None in links:
        raise RuntimeError("não achei os arquivos na página do ministério")
    marca = "-".join(x[2] for x in links)
    if r.get("casas", {}).get("marca") != marca:
        c = somar_casas(*(linhas_zip(io.BytesIO(abrir(x[1]).read())) for x in links))
        if len(c["ufs"]) != 27 or c["fgts"][max(c["fgts"])][0] <= 0:
            raise RuntimeError("base de casas incompleta")
        d = links[0][2]
        r["casas"] = c | {"marca": marca, "ate": f"{d[:4]}-{d[4:6]}-{d[6:]}"}
    return "até " + r["casas"]["ate"]


def coletar(status):
    r, fim = ler("programas.json") or {}, time.time() + LIMITE
    for nome, fn in (("Portal da Transparência: gasto com gás, remédios e moradia", lambda: portal(r, "despesas", fim)), ("Portal da Transparência: Gás do Povo por estado", lambda: portal(r, "gas_uf", fim)),
                     ("Portal da Transparência: Pé-de-Meia", lambda: portal(r, "pe_de_meia", fim)), ("Ministério da Saúde: Farmácia Popular", lambda: farmacia(r, fim)), ("Desenvolvimento Social: famílias do Gás do Povo", lambda: familias_gas(r, fim)), ("Ministério das Cidades: Minha Casa, Minha Vida", lambda: casas(r, fim))):
        try:
            status(nome, True, fn())
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("programas.json", r)
