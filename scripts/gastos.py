"""Gasto do governo federal por área (Tesouro Nacional, Siconfi, relatório bimestral RREO)."""
from comum import agora, baixar_json, gravar

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo"
AREAS = {"Legislativa": "Congresso e TCU", "Judiciária": "Justiça", "Essencial à Justiça": "Ministério Público e defensorias", "Administração": "Administração",
         "Defesa Nacional": "Defesa", "Segurança Pública": "Segurança pública", "Relações Exteriores": "Relações exteriores", "Assistência Social": "Assistência social",
         "Previdência Social": "Previdência", "Saúde": "Saúde", "Trabalho": "Trabalho e emprego", "Educação": "Educação", "Cultura": "Cultura",
         "Direitos da Cidadania": "Direitos da cidadania", "Urbanismo": "Cidades", "Habitação": "Habitação", "Saneamento": "Saneamento", "Gestão Ambiental": "Meio ambiente",
         "Ciência e Tecnologia": "Ciência e tecnologia", "Agricultura": "Agricultura", "Organização Agrária": "Reforma agrária", "Indústria": "Indústria",
         "Comércio e Serviços": "Comércio e turismo", "Comunicações": "Comunicações", "Energia": "Energia", "Transporte": "Transporte",
         "Desporto e Lazer": "Esporte", "Encargos Especiais": "Encargos especiais"}
# "Encargos Especiais" mistura coisas muito diferentes; aqui elas aparecem separadas
ENCARGOS = {"Serviço da Dívida Interna": "Dívida: juros e amortização", "Serviço da Dívida Externa": "Dívida: juros e amortização",
            "Refinanciamento da Dívida Interna": None, "Refinanciamento da Dívida Externa": None,
            "Transferências": "Repasses a estados e municípios", "Transferências para a Educação Básica": "Repasses a estados e municípios"}
NATUREZA = {"BeneficiosPrevidenciarios": "Aposentadorias e pensões do INSS", "PessoalEEncargosSociais": "Servidores", "JurosEEncargosDaDivida": "Juros da dívida",
            "AmortizacaoDaDivida": "Amortização da dívida", "TransferenciasAEstadosDistritoFederalEMunicipios": "Repasses a estados e municípios",
            "DemaisDespesasCorrentes": "Custeio, benefícios sociais e outros", "Investimentos": "Investimentos", "InversoesFinanceiras": "Empréstimos e participações"}
PAGO, PREVISTO = "DESPESAS LIQUIDADAS ATÉ O BIMESTRE", "DOTAÇÃO ATUALIZADA"


def buscar(ano, bim, anexo):
    d = baixar_json(f"{API}?an_exercicio={ano}&nr_periodo={bim}&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo%20{anexo}&co_esfera=U&id_ente=1", espera=90)
    return d["items"]


def por_area(itens, coluna):
    """({área: valor}, {área: {programa: valor}}, total) em R$, sem as despesas entre órgãos do próprio governo."""
    linhas = [(x["conta"], x["valor"] or 0) for x in itens if x["coluna"].startswith(coluna) and x["rotulo"].startswith("Total das Despesas Exceto Intra")]
    total = next(v for c, v in linhas if c.startswith("DESPESAS (EXCETO"))
    areas, sub, atual = {}, {}, None
    for c, v in linhas:
        if c.upper().startswith("RESERVA"):  # previsão guardada para imprevistos, sem área definida
            total, atual = total - v, None
        elif c in AREAS:
            atual = c
            sub[c] = {}
            areas[c] = v
        elif atual and not c.startswith(("DESPESAS", "TOTAL")):
            nome = "Administração" if c.endswith("- Administração Geral") else "Outros programas" if c.endswith("- Demais Subfunções") else c
            sub[atual][nome] = sub[atual].get(nome, 0) + v
    if abs(sum(areas.values()) - total) > 0.001 * total:
        raise RuntimeError("a soma das áreas não bate com o total")
    enc = areas.pop("Encargos Especiais", 0)
    partes = sub.pop("Encargos Especiais", {})
    if abs(sum(partes.values()) - enc) > 0.001 * total:
        raise RuntimeError("a soma dos encargos especiais não bate")
    saida, detalhe = {AREAS[k]: v for k, v in areas.items()}, {AREAS[k]: v for k, v in sub.items()}
    for nome, v in partes.items():
        g = ENCARGOS.get(nome, "Outros encargos, como precatórios e fundos")
        if g:
            saida[g] = saida.get(g, 0) + v
            detalhe.setdefault(g, {})[nome] = v
    return saida, detalhe, total


def inflacao_media(ipca, ano, meses):
    """Quanto os preços médios de janeiro ao mês 'meses' subiram de um ano para o outro (1,05 = 5%)."""
    nivel, idx = 1.0, {}
    for d, v in ipca:
        nivel *= 1 + v / 100
        idx[d[:7]] = nivel
    media = lambda a: sum(idx[f"{a}-{m:02d}"] for m in range(1, meses + 1)) / meses
    return media(ano) / media(ano - 1)


def coletar(ipca, status):
    hoje = agora()
    for ano, bim in [(hoje.year, b) for b in range((hoje.month + 1) // 2, 0, -1)] + [(hoje.year - 1, b) for b in (6, 5, 4)]:
        itens = buscar(ano, bim, "02")
        if itens:
            break
    else:
        raise RuntimeError("nenhum relatório publicado")
    antes = buscar(ano - 1, bim, "02")
    a, det, total = por_area(itens, PAGO)
    b, det_b, total_b = por_area(antes, PAGO)
    prev, _, _ = por_area(itens, PREVISTO)
    f = inflacao_media(ipca, ano, bim * 2)
    mi = lambda v: round(v / 1e6, 1)
    nat = [{x["cod_conta"]: x["valor"] or 0 for x in buscar(y, bim, "01") if x["coluna"].startswith(PAGO)} for y in (ano, ano - 1)]
    gravar("gastos.json", {
        "gerado_em": hoje.isoformat(timespec="minutes"), "ano": ano, "mes": bim * 2, "inflacao": round(f, 5), "total": [mi(total), mi(total_b)],
        "areas": [{"nome": n, "valor": [mi(v), mi(b.get(n, 0))], "previsto": mi(prev.get(n, 0)),
                   "programas": [[p, mi(x), mi(det_b.get(n, {}).get(p, 0))] for p, x in sorted(det[n].items(), key=lambda t: -t[1]) if x > 1e6]}
                  for n, v in sorted(a.items(), key=lambda t: -t[1])],
        "natureza": [{"nome": n, "valor": [mi(nat[0].get(c, 0)), mi(nat[1].get(c, 0))]} for c, n in NATUREZA.items()]})
    status("Tesouro Nacional: gasto federal por área", True, f"janeiro a {bim * 2:02d}/{ano}, {len(a)} áreas")
