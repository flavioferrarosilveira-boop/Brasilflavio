"""Contas de cada estado (Tesouro Nacional, Siconfi: relatórios RREO e RGF entregues pelos próprios estados)."""
from concurrent.futures import ThreadPoolExecutor
from comum import agora, baixar_json, gravar, ler
from gastos import PAGO, inflacao_media, por_area

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/"
NOME_LOCAL = {"Congresso e TCU": "Assembleia e tribunal de contas"}
DIAS = 6  # cada estado é relido a cada 6 dias; os relatórios saem a cada 2 ou 4 meses


def rreo(uf, ano, bim, anexo):
    return baixar_json(f"{API}rreo?an_exercicio={ano}&nr_periodo={bim}&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%20{anexo}&co_esfera=E&id_ente={uf}", espera=60)["items"]


def rgf(uf, ano, quad, anexo):
    return baixar_json(f"{API}rgf?an_exercicio={ano}&in_periodicidade=Q&nr_periodo={quad}&co_tipo_demonstrativo=RGF&no_anexo=RGF-Anexo%20{anexo}"
                       f"&co_esfera=E&co_poder=E&id_ente={uf}", espera=60)["items"]


def pega(itens, conta, coluna):
    """Valor da conta cujo código começa por 'conta', na coluna que começa por 'coluna'."""
    for x in itens:
        if x["cod_conta"].startswith(conta) and x["coluna"].startswith(coluna):
            return x["valor"]
    return None


def pct(parte, base, informado):
    """Percentual recalculado; o informado pelo estado só vale se faltar um dos valores (há relatórios com erro de digitação)."""
    return round(parte / base * 100, 2) if parte is not None and base else informado


def pct_divida(itens, col):
    return pct(pega(itens, "DividaConsolidadaLiquida", col), pega(itens, "ReceitaCorrenteLiquidaAjustada", col), pega(itens, "PercentualDaDCLSobreARCL", col))


def pct_pessoal(itens, conta):
    return pct(pega(itens, conta, "Valor"), pega(itens, "ReceitaCorrenteLiquidaAjustada", "Valor"), pega(itens, conta, "%"))


def ultimo(busca, periodos):
    for p in periodos:
        itens = busca(*p)
        if itens:
            return p, itens
    return None, []


def limites(pessoal, maximo, divida):
    """Alertas da Lei de Responsabilidade Fiscal: folha acima de 90%, 95% ou 100% do limite; dívida acima de 180% ou 200% da receita."""
    r = []
    if pessoal is not None and maximo:
        r += ["folha acima do limite da lei"] if pessoal > maximo else ["folha acima do limite prudencial"] if pessoal > maximo * .95 else ["folha em alerta"] if pessoal > maximo * .9 else []
    if divida is not None:
        r += ["dívida acima do limite"] if divida > 200 else ["dívida em alerta"] if divida > 180 else []
    return r


def estado(uf, ipca, hoje):
    a = hoje.year
    bims = [(a, b) for b in range((hoje.month + 1) // 2, 0, -1)] + [(a - 1, b) for b in (6, 5, 4)]
    quads = [(a, q) for q in range((hoje.month + 3) // 4, 0, -1)] + [(a - 1, q) for q in (3, 2)]
    mi = lambda v: None if v is None else round(v / 1e6, 1)
    p, r3 = ultimo(lambda x, y: rreo(uf, x, y, "03"), bims)
    if not p:
        raise RuntimeError("nenhum relatório entregue")
    ano, bim = p
    f = inflacao_media(ipca, ano, bim * 2)
    r3b = rreo(uf, ano - 1, bim, "03")
    doze = lambda c: [mi(pega(r, c, "TOTAL")) for r in (r3, r3b)]
    d = {"periodo": [ano, bim * 2], "inflacao": round(f, 5), "populacao": r3[0].get("populacao"), "rcl": doze("RREO3ReceitaCorrenteLiquida"),
         "icms": doze("ICMSLiquidoExceto"), "fpe": doze("RREO3CotaParteDoFPE")}
    r6 = [rreo(uf, y, bim, "06") for y in (ano, ano - 1)]
    um = lambda c, col: [mi(pega(r, c, col)) for r in r6]
    d["primario"], d["receita"] = um("ResultadoPrimarioComRPPS", "VALOR"), um("RREO6TotalReceitaPrimaria", "RECEITAS REALIZADAS")
    d["investimento"] = um("RREO6Investimentos", "DESPESAS LIQUIDADAS")
    d["servico_divida"] = [mi((pega(r, "RREO6JurosEEncargos", "DESPESAS LIQUIDADAS") or 0) + (pega(r, "RREO6AmortizacaoDaDivida", "DESPESAS LIQUIDADAS") or 0)) for r in r6]
    try:
        g, h = por_area(rreo(uf, ano, bim, "02"), PAGO), por_area(rreo(uf, ano - 1, bim, "02"), PAGO)
        d["gasto"] = [mi(g[2]), mi(h[2])]
        d["areas"] = sorted(([NOME_LOCAL.get(n, n), mi(v), mi(h[0].get(n, 0))] for n, v in g[0].items() if v > 0), key=lambda t: -t[1])
    except (RuntimeError, StopIteration):
        d["gasto"], d["areas"] = None, []  # relatório incompleto ou com soma que não fecha
    q, r2 = ultimo(lambda x, y: rgf(uf, x, y, "02"), quads)
    col = lambda t: f"Até o {t}º"
    if q:
        antes = rgf(uf, q[0] - 1, q[1], "02")
        d["divida"] = {"periodo": [q[0], q[1] * 4], "valor": [mi(pega(x, "DividaConsolidadaLiquida", col(q[1]))) for x in (r2, antes)],
                       "pct": [pct_divida(x, col(q[1])) for x in (r2, antes)]}
    q, r1 = ultimo(lambda x, y: rgf(uf, x, y, "01"), quads)
    if q:
        antes = rgf(uf, q[0] - 1, q[1], "01")
        d["pessoal"] = {"periodo": [q[0], q[1] * 4], "pct": [pct_pessoal(x, "DespesaComPessoalTotal") for x in (r1, antes)], "limite": pct_pessoal(r1, "LimiteMaximo")}
    d["alertas"] = limites(d.get("pessoal", {}).get("pct", [None])[0], d.get("pessoal", {}).get("limite"), d.get("divida", {}).get("pct", [None])[0])
    d["lido_em"] = hoje.date().isoformat()
    return d


def coletar(ufs, ipca, status):
    """ufs: {código do IBGE: sigla}"""
    hoje = agora()
    guardado = (ler("contas.json") or {}).get("estados", {})
    idade = lambda s: (hoje.date() - type(hoje.date()).fromisoformat(guardado[s]["lido_em"])).days if s in guardado else 999
    fila = [(c, s) for i, (c, s) in enumerate(sorted(ufs.items())) if idade(s) >= DIAS or (hoje.toordinal() + i) % DIAS == 0 and idade(s) > 0]
    falhas = []

    def um(par):
        try:
            guardado[par[1]] = estado(par[0], ipca, hoje)
        except Exception as e:  # noqa: BLE001 - mantém o último dado válido do estado
            falhas.append(f"{par[1]}: {e}")
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(um, fila))
    gravar("contas.json", {"gerado_em": hoje.isoformat(timespec="minutes"), "estados": dict(sorted(guardado.items()))})
    status("Tesouro Nacional: contas dos estados", not falhas and len(guardado) == len(ufs), f"{len(guardado)} de {len(ufs)} estados, {len(fila)} relidos hoje" + ("; " + "; ".join(falhas) if falhas else ""))
