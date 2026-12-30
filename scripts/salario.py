"""Salário mínimo de cada país, em dólar e com a paridade do poder de compra (OIT) → data/minimos.json."""
import csv
import io

from comum import agora, baixar, gravar, ler

URL = "https://rplumber.ilo.org/data/indicator/?id=EAR_INEE_CUR_NB_A&ref_area={}&format=.csv"
VELHO = 2  # um dado com mais anos que isso de atraso não entra na comparação


def ler_csv(texto):
    """{país: {LCU|USD|PPP: {ano: valor}}}"""
    r = {}
    for x in csv.DictReader(io.StringIO(texto.lstrip("\ufeff"))):
        if x["obs_value"]:
            r.setdefault(x["ref_area"], {}).setdefault(x["classif1"].rsplit("_", 1)[1], {})[x["time"]] = float(x["obs_value"])
    return r


def limpar(p):
    """Um salário mínimo não cai pela metade de um ano para outro: é erro da tabela (Uruguai e Equador vieram divididos por 12 em 2024).
    Do primeiro erro em diante, nada do país é usado."""
    local, anterior = p.get("LCU", {}), None
    for a in sorted(local):
        if anterior and local[a] < anterior / 2:
            return {m: {b: v for b, v in s.items() if b < a} for m, s in p.items()}, a
        anterior = local[a]
    return p, None


def resumir(bruto):
    limpo, erros = {}, {}
    for k, p in bruto.items():
        limpo[k], a = limpar(p)
        if a:
            erros[k] = a
    anos = [a for p in limpo.values() for a in p.get("PPP", {})]
    ref = max((a for a in set(anos) if anos.count(a) >= 20), default=None)
    if not ref or ref not in limpo.get("BRA", {}).get("PPP", {}) or ref not in limpo["BRA"].get("USD", {}):
        raise RuntimeError("tabela do salário mínimo incompleta")
    paises = {}
    for k, p in limpo.items():
        ppc = p.get("PPP", {})
        bons = [a for a in ppc if int(ref) - VELHO <= int(a) <= int(ref) and 20 < ppc[a] < 10000]
        if bons:
            a = max(bons)
            paises[k] = {"ano": a, "ppc": round(ppc[a], 1), "usd": round(p["USD"][a], 1) if a in p.get("USD", {}) else None, "local": p["LCU"][a],
                         "serie": {b: round(v, 1) for b, v in sorted(ppc.items()) if "1995" <= b <= ref}}
    return {"ref": ref, "paises": paises, "erros": erros}


def coletar(quais, status):
    r, mes = ler("minimos.json") or {}, f"{agora():%Y-%m}"
    try:
        if r.get("lido") != mes or not set(quais) <= set(r["quais"]):  # a OIT atualiza poucas vezes por ano
            r = resumir(ler_csv(baixar(URL.format("+".join(quais)), espera=100))) | {"lido": mes, "quais": quais}
            gravar("minimos.json", r)
        status("OIT: salário mínimo dos países", True, f"{len(r['paises'])} países, até {r['ref']}")
    except Exception as e:  # noqa: BLE001
        status("OIT: salário mínimo dos países", False, str(e) or repr(e))
