"""Aba Dívida pública: Relatório Mensal da Dívida (Tesouro) e séries do Banco Central → data/divida.json.
Valores do Tesouro em R$ bilhões; do Banco Central, em R$ milhões ou % do PIB."""
import io
import re
import zipfile
from collections import defaultdict
from datetime import date, timedelta

from commodities import bytes_de
from comum import agora, gravar, ler
from empresas import planilha

PAGINA = "https://www.tesourotransparente.gov.br/publicacoes/relatorio-mensal-da-divida-rmd"  # abre sempre a edição mais nova
MES = {m: i for i, m in enumerate("Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split(), 1)}
SERIES = {"bruta": (13762, "01/12/2006"), "bruta_mi": (13761, "01/12/2006"), "liquida": (4513, "01/12/2006"), "juro_credito": (20714, "01/03/2011")}
DONOS = {"Instituições Financeiras": "bancos", "Fundos de Investimento": "fundos", "Previdência": "previdencia", "Não-residentes": "estrangeiros",
         "Tesouro Direto": "direto", "Governo": "governo", "Seguradoras": "seguradoras", "Outros": "outros"}
TIPOS = {"Prefixado": "fixo", "Índice Preços": "inflacao", "Taxa Flutuante": "selic", "Câmbio": "dolar", "Demais": "demais"}


def num(t):
    try:
        return float(t)
    except (TypeError, ValueError):
        return None


def limpo(t):
    return re.sub(r"\s*[\d¹²³]*\s*$", "", re.sub(r"\s+", " ", t or "").strip())


def mes_excel(t):
    v = num(t)
    return f"{date(1899, 12, 30) + timedelta(days=int(v)):%Y-%m}" if v and 36000 < v < 80000 else None


def deitada(aba, linha):
    """{mês: valor} de uma tabela com os meses no cabeçalho (Nov/26). Usa a primeira linha com esse nome."""
    cab = next(x for x in aba if sum(bool(re.fullmatch(r"[A-Z][a-z]{2}/\d\d", t.strip())) for t in x.values()) > 20)
    meses = {c: f"20{t.strip()[4:]}-{MES[t.strip()[:3]]:02d}" for c, t in cab.items() if re.fullmatch(r"[A-Z][a-z]{2}/\d\d", t.strip()) and t.strip()[4:] < "90"}
    x = next(x for x in aba if limpo(x.get("A")).startswith(linha))
    return {m: num(x[c]) for c, m in meses.items() if num(x.get(c)) is not None}


def em_pe(aba, nomes):
    """{mês: {nome: valor}} da primeira tabela com os meses na coluna A. Ignora as colunas de porcentagem."""
    i = next(i for i, x in enumerate(aba) if limpo(x.get("A")) == "Mês")
    cab = {c: limpo(t) for c, t in aba[i].items() if c != "A"}
    faltam = [n for n in nomes if n not in cab.values()]
    if faltam:
        raise RuntimeError(f"a planilha da dívida mudou: falta {faltam[0]}")
    r = {}
    for x in aba[i + 1:]:
        if limpo(x.get("A")) == "Mês":
            break
        m = mes_excel(x.get("A"))
        if m and num(x.get(next(c for c, t in cab.items() if t == "Total"))):
            r[m] = {n: num(x.get(c)) or 0 for c, n in cab.items() if n in nomes or n == "Total"}
    return r


def anuais(d):
    """Último mês de cada ano."""
    return {m: v for m, v in d.items() if m == max(k for k in d if k[:4] == m[:4])}


def ler_rmd(abas):
    est, tipos, donos, venc = deitada(abas["2.1"], "DPF EM PODER DO PÚBLICO"), em_pe(abas["2.4"], TIPOS), em_pe(abas["2.7"], DONOS), em_pe(abas["3.1"], ["Até 12 meses"])
    prazo, custo = deitada(abas["3.7"], "DPF"), deitada(abas["4.2"], "DPF")
    f = max(est)
    for nome, d in (("tipos", tipos), ("donos", donos), ("vencimentos", venc), ("prazo", prazo), ("custo", custo)):
        if max(d) != f:
            raise RuntimeError(f"a planilha da dívida tem meses diferentes: {nome} até {max(d)}, estoque até {f}")
    if abs(sum(v for k, v in tipos[f].items() if k != "Total") - est[f]) > est[f] * .001 or abs(sum(v for k, v in donos[f].items() if k != "Total") - donos[f]["Total"]) > donos[f]["Total"] * .001:
        raise RuntimeError("as partes da dívida não somam o total")
    fat = defaultdict(lambda: [0, 0, 0])  # ano: [juros, empréstimo novo menos o que foi pago, meses], em R$ bilhões
    juros, novo = deitada(abas["2.9"], "I.2 - Juros"), deitada(abas["2.9"], "I.1 - Emissão/Resgate")
    for m in juros:
        a = fat[m[:4]]
        a[0] += juros[m] / 1e3
        a[1] += novo[m] / 1e3
        a[2] += 1
    arr = lambda d, c=1: {k: round(v, c) for k, v in sorted(d.items())}
    return {"mes": f, "estoque": arr(est), "externa": arr(anuais(deitada(abas["2.1"], "DPFe"))), "prazo": arr(prazo, 2), "custo": arr(custo, 2),
            "tipos": {m: {TIPOS[n]: round(x, 1) for n, x in v.items() if n in TIPOS} for m, v in sorted(anuais(tipos).items())},
            "donos": {m: {DONOS[n]: round(x, 1) for n, x in v.items() if n in DONOS} for m, v in sorted(anuais(donos).items())},
            "vence_ano": arr(anuais({m: v["Até 12 meses"] for m, v in venc.items()})), "fatores": {a: [round(v[0], 1), round(v[1], 1), v[2]] for a, v in sorted(fat.items())}}


def coletar(sgs, status):
    r = ler("divida.json") or {}
    try:
        t = bytes_de(PAGINA).decode("utf-8", "ignore")
        u = re.search(r'href="(https://thot-arquivos\.tesouro\.gov\.br/publicacao-anexo/\d+)"[^>]*title="Anexo[^"]*\.zip"', t)
        if not u:
            raise RuntimeError("o Tesouro mudou a página do relatório da dívida")
        if r.get("arquivo") != u[1] or not r.get("tesouro"):
            z = zipfile.ZipFile(io.BytesIO(bytes_de(u[1], 120)))
            novo = ler_rmd(planilha(z.read(next(n for n in z.namelist() if n.endswith(".xlsx")))))
            if novo["mes"] >= r.get("tesouro", {}).get("mes", ""):
                r |= {"arquivo": u[1], "tesouro": novo}
        status("Tesouro: relatório mensal da dívida", True, f"até {r['tesouro']['mes'][5:]}/{r['tesouro']['mes'][:4]}")
    except Exception as e:  # noqa: BLE001
        status("Tesouro: relatório mensal da dívida", False, str(e) or repr(e))
    try:
        s = {k: {d[:7]: v for d, v in sgs(c, i)} for k, (c, i) in SERIES.items()}
        r["bc"] = s
        status("Banco Central: dívida pública", True, f"até {max(s['bruta'])[5:]}/{max(s['bruta'])[:4]}")
    except Exception as e:  # noqa: BLE001
        status("Banco Central: dívida pública", False, str(e) or repr(e))
    if r:
        gravar("divida.json", r | {"gerado_em": agora().isoformat(timespec="minutes")})
