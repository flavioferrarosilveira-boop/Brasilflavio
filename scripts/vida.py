"""Termômetro da vida → data/vida.json: saúde (esperança de vida), educação (jovens de 15 a 17 anos no ensino médio) e cesta básica do Dieese."""
import html
import re
from datetime import date

from comum import agora, baixar, gravar, ler
from arrecadacao import bytes_de
from empresas import planilha

PROJECAO = "https://ftp.ibge.gov.br/Projecao_da_Populacao/Projecao_da_Populacao_2024/projecoes_2024_tab4_indicadores.xlsx"
ESCOLA = "https://servicodados.ibge.gov.br/api/v3/agregados/7141/periodos/all/variaveis/10282?localidades=N1[all]|N3[all]&classificacao=2[6794]|871[47818]"
CESTA = "https://www.dieese.org.br/cesta/produto"
MINIMO = "https://www.dieese.org.br/analisecestabasica/salarioMinimo.html"
CAPITAIS = dict(zip("Rio Branco|Maceió|Macapá|Manaus|Salvador|Fortaleza|Brasília|Vitória|Goiânia|São Luís|Belo Horizonte|Campo Grande|Cuiabá|Belém|João Pessoa|Recife|Teresina|Curitiba|Rio de Janeiro|Natal|Porto Velho|Boa Vista|Porto Alegre|Florianópolis|Aracaju|São Paulo|Palmas".split("|"),
                    "AC AL AP AM BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split()))
MESES = "Janeiro Fevereiro Março Abril Maio Junho Julho Agosto Setembro Outubro Novembro Dezembro".split()
texto = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()
reais = lambda t: float(t.replace("R$", "").strip().replace(".", "").replace(",", "."))


def esperanca(linhas, ate):
    """{UF ou BR: {ano: anos de vida}}; só até o ano passado, porque dali em diante é projeção."""
    r = {}
    for x in linhas:
        if (x.get("A") or "").isdigit() and 2012 <= int(x["A"]) <= ate and len(x.get("C", "")) == 2 and x.get("U"):
            r.setdefault(x["C"], {})[x["A"]] = round(float(x["U"]), 2)
    return r


def cesta(t):
    """Tabela do Dieese: uma linha por mês e uma coluna por capital → {UF: {mês: preço}}."""
    linhas = [[texto(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", l, re.S)] for l in re.findall(r"<tr.*?</tr>", t, re.S)]
    cab = next((l for l in linhas if "São Paulo" in l), None)
    if not cab:
        raise RuntimeError("tabela da cesta não encontrada")
    r = {}
    for l in linhas:
        if len(l) == len(cab) and (m := re.fullmatch(r"(\d\d)-(\d{4})", l[0])):
            for nome, v in zip(cab[1:], l[1:]):
                if nome in CAPITAIS and re.search(r"\d", v):
                    r.setdefault(CAPITAIS[nome], {})[f"{m[2]}-{m[1]}"] = reais(v)
    if len(r) != 27 or not all(100 < v < 5000 for u in r.values() for v in u.values()):
        raise RuntimeError(f"cesta incompleta: {len(r)} capitais")
    return r


def necessario(t):
    """Salário mínimo que o Dieese calcula para uma família de quatro pessoas: {mês: valor}."""
    t, r, ano = texto(re.sub(r"<(script|style).*?</\1>", "", t, flags=re.S)), {}, None
    t = t[t.find("Salário mínimo necessário 20"):]
    for a, mes, v in re.findall(r"\b(20\d\d|199\d)\b(?= (?:%s) R\$)|(%s) R\$ [\d.,]+ R\$ ([\d.]+,\d\d)" % ("|".join(MESES), "|".join(MESES)), t):
        if a:
            ano = a
        elif ano:
            r[f"{ano}-{MESES.index(mes) + 1:02d}"] = reais(v)
    if len(r) < 60:
        raise RuntimeError("salário mínimo necessário não encontrado")
    return {m: v for m, v in r.items() if m >= "2016"}


def coletar(ufs, baixar_ibge, status):
    """ufs: {código do IBGE: sigla}"""
    r, hoje = ler("vida.json") or {}, agora()

    def saude():
        if r.get("saude_lida") != f"{hoje:%Y-%m}":  # arquivo grande, que muda raramente
            v = esperanca(planilha(bytes_de(PROJECAO))["4) INDICADORES"], hoje.year - 1)
            if len({"BR", *ufs.values()} & set(v)) != 28:
                raise RuntimeError(f"só {len(v)} lugares")
            r["saude"], r["saude_lida"] = {k: x for k, x in v.items() if k == "BR" or k in ufs.values()}, f"{hoje:%Y-%m}"
        return f"até {max(r['saude']['BR'])}"

    def educacao():
        v = {}
        for s in baixar_ibge(ESCOLA)[0]["resultados"][0]["series"]:
            u = "BR" if s["localidade"]["id"] == "1" else ufs[s["localidade"]["id"]]
            v[u] = {a: float(x) for a, x in s["serie"].items() if re.fullmatch(r"[\d.]+", x)}
        if len(v) != 28 or not all(v.values()):
            raise RuntimeError(f"só {len(v)} lugares")
        r["educacao"] = v
        return f"até {max(v['BR'])}"

    def dieese():
        c = r.get("cesta") or {}
        passado = f"{hoje.year - (hoje.month == 1)}-{(hoje.month - 2) % 12 + 1:02d}"
        novo = max((max(x) for x in c.values()), default="") < passado
        if novo or (hoje.date() - date.fromisoformat(r["cesta_lida"])).days >= 7:
            r["cesta"] = cesta(baixar(CESTA, f"farinha=true&produtos=1&tipoDado=5&cidades=0&dataInicial=012016&dataFinal={hoje:%m%Y}".encode()))
            r["necessario"] = necessario(baixar(MINIMO))
            r["cesta_lida"] = hoje.date().isoformat()
        return f"27 capitais, até {max(max(x) for x in r['cesta'].values())}"

    for nome, f in (("IBGE: esperança de vida por estado", saude), ("IBGE: jovens no ensino médio por estado", educacao), ("Dieese: cesta básica nas capitais", dieese)):
        try:
            status(nome, True, f())
        except Exception as e:  # noqa: BLE001
            status(nome, False, str(e) or repr(e))
    r["gerado_em"] = hoje.isoformat(timespec="minutes")
    gravar("vida.json", r)
