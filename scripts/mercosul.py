"""Mercosul: economia dos países (FMI e Banco Mundial) e o comércio do Brasil com eles (MDIC) → data/mercosul.json."""
from brics import BM, FMI, comercio, economia, pedir
from comum import agora, gravar, ler

# Composição conferida em 30/12/2026 (Itamaraty, comunicado da 69ª cúpula, e Câmara dos Deputados). O segundo item é o ano de entrada.
MEMBROS = {"BRA": ("Brasil", 1991), "ARG": ("Argentina", 1991), "PRY": ("Paraguai", 1991), "URY": ("Uruguai", 1991), "BOL": ("Bolívia", 2024)}
SUSPENSO = {"VEN": ("Venezuela", 2012)}
ASSOCIADOS = {"CHL": ("Chile", None), "COL": ("Colômbia", None), "ECU": ("Equador", None), "GUY": ("Guiana", None), "PAN": ("Panamá", None), "PER": ("Peru", None),
              "SUR": ("Suriname", None)}
TODOS = MEMBROS | SUSPENSO | ASSOCIADOS
CONFERIDO = "2026-12-30"
QUAIS_FMI = FMI | {"desemprego": ("LUR", "Desemprego", "%", 1)}
QUAIS_BM = {k: BM[k] for k in ("exportacao", "reservas", "agro", "industria")}


def extras(c, socios):
    """Estados que mais vendem e compram, e tipo de produto, com os sócios e com o mundo."""
    de, ate = f"{c['ano']}-01", f"{c['ano']}-{c['mes']:02}"
    filtro = [{"filter": "country", "values": socios}]
    c["estados"], c["tipos"] = {}, {}
    for fluxo in ("export", "import"):
        c["estados"][fluxo] = {x["state"]: round(float(x["metricFOB"]) / 1e6, 2) for x in pedir(fluxo, de, ate, ["state"], filtro)}
        c["tipos"][fluxo] = [{x["ISICSection"]: round(float(x["metricFOB"]) / 1e6, 1) for x in pedir(fluxo, de, ate, ["ISICSection"], f)} for f in (filtro, ())]
        soma, socio = sum(c["tipos"][fluxo][0].values()), sum(c["anual"][fluxo][p][str(c["ano"])] for p in MEMBROS if p != "BRA")
        if abs(soma / socio - 1) > .005:
            raise RuntimeError(f"a soma por tipo de produto não bate com a soma dos países: {soma:.0f} e {socio:.0f}")


def coletar(status):
    r = ler("mercosul.json", {}) or {}
    r |= {"gerado_em": agora().isoformat(timespec="minutes"), "ano_ref": str(agora().year), "conferido": CONFERIDO,
          "paises": {p: {"nome": n, "desde": a, "grupo": "membro" if p in MEMBROS else "suspenso" if p in SUSPENSO else "associado"} for p, (n, a) in TODOS.items()}}
    r.setdefault("metricas", {})
    economia(r, status, TODOS, "Mercosul", QUAIS_FMI, QUAIS_BM)
    try:
        comercio(r, status, TODOS, MEMBROS, "Mercosul", extras)
    except Exception as e:  # noqa: BLE001
        status("Mercosul: comércio com o Brasil (MDIC)", False, str(e) or repr(e))
    gravar("mercosul.json", r)
