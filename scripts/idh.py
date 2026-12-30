"""IDH, o índice de desenvolvimento humano da ONU (Pnud) → data/idh.json: Brasil, G20, BRICS e média do mundo."""
import csv
import io
import re

from comum import agora, baixar, gravar, ler

PAGINA = "https://hdr.undp.org/data-center/documentation-and-downloads"
MUNDO = "ZZK.WORLD"
PARTES = {"vida": "le", "esperado": "eys", "estudo": "mys", "renda": "gnipc", "desigual": "ihdi"}


def arquivo(pagina):
    """Endereço da série completa mais nova: o nome do arquivo muda a cada relatório anual."""
    l = re.findall(r'https://hdr\.undp\.org/[^"\s]*/HDR(\d\d)_Composite_indices_complete_time_series\.csv', pagina)
    if not l:
        raise RuntimeError("arquivo do IDH não encontrado")
    n = max(l, key=int)
    return re.search(rf'https://hdr\.undp\.org/[^"\s]*/HDR{n}_Composite_indices_complete_time_series\.csv', pagina)[0]


def ler_csv(texto, quais):
    linhas = {r["iso3"]: r for r in csv.DictReader(io.StringIO(texto))}
    ano = max(int(c[4:]) for c in linhas["BRA"] if re.fullmatch(r"hdi_\d{4}", c) and linhas["BRA"][c])
    todos = [float(r[f"hdi_{ano}"]) for i, r in linhas.items() if not i.startswith("ZZ") and r[f"hdi_{ano}"]]
    faltam = [p for p in quais if p not in linhas]
    if faltam or not 150 < len(todos) < 250:
        raise RuntimeError(f"tabela do IDH incompleta: {faltam or len(todos)}")
    paises = {}
    for p in [*quais, MUNDO]:
        r = linhas[p]
        x = {"idh": {c[4:]: float(v) for c, v in r.items() if re.fullmatch(r"hdi_\d{4}", c or "") and v}}
        for nome, c in PARTES.items():
            v = r.get(f"{c}_{ano}")
            x[nome] = round(float(v), 3) if v else None
        if p != MUNDO and str(ano) in x["idh"]:
            x["pos"] = 1 + sum(v > x["idh"][str(ano)] for v in todos)
        paises["MUNDO" if p == MUNDO else p] = x
    if not all(0.2 < v < 1 for x in paises.values() for v in x["idh"].values()):
        raise RuntimeError("valor de IDH fora do possível")
    return {"ano": ano, "total": len(todos), "paises": paises}


def coletar(quais, status):
    r, mes = ler("idh.json") or {}, f"{agora():%Y-%m}"
    try:
        if r.get("lido") != mes or not set(quais) <= set(r["paises"]):  # sai uma vez por ano
            url = arquivo(baixar(PAGINA))
            r = ler_csv(baixar(url, codificacao="cp1252"), quais) | {"url": url, "lido": mes}
            gravar("idh.json", r)
        status("ONU: IDH dos países", True, f"{len(quais)} países, até {r['ano']}")
    except Exception as e:  # noqa: BLE001
        status("ONU: IDH dos países", False, str(e) or repr(e))
