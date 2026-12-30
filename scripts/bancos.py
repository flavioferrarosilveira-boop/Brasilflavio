"""Aba FMI e Banco Mundial: o que os dois preveem para o Brasil."""
import re

from comum import FMI_URL, agora, baixar_json, fmi, gravar, ler
from programas import texto_pdf

INDICADORES = {"cresc": "NGDP_RPCH", "preco": "PCPIPCH", "preco_fim": "PCPIEPCH", "desemp": "LUR", "divida": "GGXWDG_NGDP", "nominal": "GGXCNL_NGDP",
               "primario": "GGXONLB_G01_GDP_PT", "externa": "BCA_NGDPD"}
GEP = "https://api.worldbank.org/v2/country/all/indicator/NYGDPMKTPKDZ?source=27&format=json&per_page=2000"
MPO = "https://thedocs.worldbank.org/en/doc/e408a7e21ba62d843bdd90dc37e61b57-0500032021/related/mpo-bra.pdf"
# linha da tabela do Banco Mundial -> chave; a ordem das linhas é a do relatório
LINHAS = {"Real GDP growth, at constant market prices": "cresc", "Private consumption": "consumo", "Government consumption": "governo", "Gross fixed capital investment": "invest",
          "Exports, goods and services": "export", "Imports, goods and services": "import", "Agriculture": "agro", "Industry": "industria", "Services": "servicos",
          "Employment rate": "emprego", "Inflation (consumer price index)": "preco", "Current account balance": "externa", "Net foreign direct investment inflow": "idp",
          "Fiscal balance": "nominal", "Debt (% of GDP)": "divida", "Primary balance": "primario", "Upper middle-income poverty rate": "pobreza"}
MESES_EN = "January February March April May June July August September October November December".split()


def guardar_edicao(r, ed, valores):
    """Guarda cada edição do relatório, para mostrar quando a previsão melhora ou piora. A mesma edição só é corrigida."""
    e = r.setdefault("edicoes", {})
    e[ed] = valores
    for velho in sorted(e)[:-8]:
        del e[velho]


def ler_fmi(ano):
    txt = {k: v.get("source") or "" for k, v in baixar_json(FMI_URL + "indicators")["indicators"].items()}
    m = re.search(r"\((\w+) (\d{4})\)", txt["NGDP_RPCH"])
    ed = f"{m[2]}{MESES_EN.index(m[1]) + 1:02d}"
    v = {k: {a: round(x, 2) for a, x in sorted(fmi(c)["BRA"].items()) if int(a) >= ano - 6 and x is not None} for k, c in INDICADORES.items()}
    if any(str(ano + 1) not in x for x in v.values()):
        raise RuntimeError("faltam previsões do FMI para o ano que vem")
    return ed, v


def ler_gep(d):
    """Global Economic Prospects: crescimento por ano. Devolve (mês da publicação, {país: {ano: valor}})."""
    r = {}
    for x in d[1]:
        if x["value"] is not None:
            if x["countryiso3code"] in ("BRA", "LCN", "EMD"):
                r.setdefault(x["countryiso3code"], {})[x["date"]] = x["value"]
    if len(r.get("BRA", {})) < 4:
        raise RuntimeError("previsão do Banco Mundial incompleta")
    return d[0]["lastupdated"][:7].replace("-", ""), {p: dict(sorted(v.items())) for p, v in r.items()}


def ler_mpo(txt):
    """Tabela do Macro Poverty Outlook do Brasil. Devolve (edição, {indicador: {ano: valor}})."""
    m = re.search(r"Macro Poverty Outlook\s*/\s*(\w+) (\d{4})", txt)
    cab = re.search(r"Recent history and projections((?:\s+\d{4}[ef]?)+)", txt)
    if not m or not cab:
        raise RuntimeError("o relatório do Banco Mundial mudou de formato")
    anos, r = re.findall(r"\d{4}", cab[1]), {}
    for ln in txt[cab.end():].splitlines():
        for nome, k in LINHAS.items():
            if ln.strip().startswith(nome) and k not in r:
                v = re.findall(r"(?<=\s\s)-?\d+\.\d(?!\S)", ln)
                if len(v) != len(anos):
                    raise RuntimeError(f"linha incompleta no relatório do Banco Mundial: {nome}")
                r[k] = dict(zip(anos, map(float, v)))
    falta = set(LINHAS.values()) - set(r)
    if falta:
        raise RuntimeError("faltam linhas no relatório do Banco Mundial: " + ", ".join(sorted(falta)))
    return f"{m[2]}{MESES_EN.index(m[1]) + 1:02d}", r


def coletar(status):
    r = ler("bancos.json") or {}
    for k, nome, fn in (("fmi", "FMI: previsões para o Brasil", lambda: ler_fmi(agora().year)),
                        ("mpo", "Banco Mundial: relatório sobre o Brasil", lambda: ler_mpo(texto_pdf(MPO))),
                        ("gep", "Banco Mundial: previsão de crescimento", lambda: ler_gep(baixar_json(GEP)))):
        try:
            ed, v = fn()
            guardar_edicao(r.setdefault(k, {}), ed, v)
            status(nome, True, f"edição {ed[4:]}/{ed[:4]}")
        except Exception as e:  # noqa: BLE001 - ficam os dados anteriores
            status(nome, False, str(e) or repr(e))
    r["gerado_em"] = agora().isoformat(timespec="minutes")
    gravar("bancos.json", r)
