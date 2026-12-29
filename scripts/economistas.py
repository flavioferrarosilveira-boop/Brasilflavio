"""Dados da aba Economistas: salário de mulheres e homens (IBGE) e a lista oficial do Nobel de Economia."""
from comum import agora, baixar_json, gravar, ler

SALARIO = "https://servicodados.ibge.gov.br/api/v3/agregados/5436/periodos/-24/variaveis/5933?localidades=N1[all]&classificacao=2[4,5]"
NOBEL = "https://api.nobelprize.org/2.1/nobelPrizes?nobelPrizeCategory=eco&limit=200&sort=asc"


def ler_salario(d):
    """{trimestre: [homens, mulheres]} em reais, já sem a inflação."""
    s = {next(iter(x["classificacoes"][0]["categoria"])): x["series"][0]["serie"] for x in d[0]["resultados"]}
    r = {t: [int(s["4"][t]), int(s["5"][t])] for t in sorted(s["4"]) if s["4"][t].isdigit() and s["5"].get(t, "").isdigit()}
    if len(r) < 5:
        raise RuntimeError("salário por sexo incompleto")
    return r


def ler_nobel(d):
    """{ano: [nomes]} dos anos em que houve prêmio."""
    r = {p["awardYear"]: [x["knownName"]["en"] for x in p["laureates"]] for p in d["nobelPrizes"] if p.get("laureates")}
    if len(r) < 58:
        raise RuntimeError(f"a lista do Nobel veio com {len(r)} prêmios")
    return r


def coletar(baixar_ibge, status):
    r = ler("economistas.json") or {}
    for nome, k, fn in (("IBGE: salário de mulheres e homens", "salario", lambda: ler_salario(baixar_ibge(SALARIO))), ("Prêmio Nobel: lista de Economia", "nobel", lambda: ler_nobel(baixar_json(NOBEL)))):
        try:
            r[k] = fn()
            status(nome, True, "até " + max(r[k]))
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("economistas.json", r)
