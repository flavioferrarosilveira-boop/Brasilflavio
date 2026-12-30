"""Gasto do Congresso, da Justiça, do Ministério Público e da Defensoria, órgão a órgão → data/poderes.json. Valores em R$ milhões.

- Tesouro Nacional, Siconfi: Matriz de Saldos Contábeis da União. Conta o que foi pago, inclusive contas de anos anteriores.
- Câmara dos Deputados e Senado Federal: cota parlamentar por tipo de gasto (só totais; nenhum nome é guardado).
"""
import csv, io, json, time, urllib.parse, zipfile
from collections import Counter

from arrecadacao import bytes_de, inflacao_media
from comum import agora, baixar_json, gravar, ler
from orcamento import TIPO

MSC = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/msc_orcamentaria?id_ente=1&an_referencia={}&me_referencia={}&co_tipo_matriz=MSCC&classe_conta=6&id_tv=ending_balance&q={}&offset={}"
PAGOS = ("622130400", "631400000", "632200000")  # pago no ano; contas de anos anteriores pagas (não processadas e processadas)
COTA_CAMARA = "https://www.camara.leg.br/cotas/Ano-{}.csv.zip"
COTA_SENADO = "https://adm.senado.gov.br/adm-dadosabertos/api/v1/senadores/despesas_ceaps/{}"
RELER = 7

TRES = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split()
TRTS = ["RJ", "SP: capital e região", "MG", "RS", "BA", "PE", "CE", "PA e AP", "PR", "DF e TO", "AM e RR", "SC", "PB", "RO e AC", "SP: Campinas e interior", "MA", "ES", "GO", "AL", "SE", "RN", "PI", "MT", "MS"]
TRFS = ["DF, BA, GO, MT, PA e outros 8 estados", "RJ e ES", "SP e MS", "RS, SC e PR", "CE, PE, RN, PB, AL e SE", "MG"]
# código do órgão no Tesouro -> (grupo, nome). Conferido com a folha de pessoal que cada órgão declara no Relatório de Gestão Fiscal.
ORGAOS = {"20201": ("Congresso", "Câmara dos Deputados"), "20202": ("Congresso", "Senado Federal"), "20203": ("Congresso", "Tribunal de Contas da União"),
          "30301": ("Justiça", "Supremo Tribunal Federal"), "30302": ("Justiça", "Conselho Nacional de Justiça"), "30303": ("Justiça", "Superior Tribunal de Justiça"), "30304": ("Justiça", "Justiça Militar"),
          "30305": ("Justiça", "Tribunal de Justiça do DF"), "30310": ("Justiça Federal", "Conselho da Justiça Federal"), "30330": ("Justiça do Trabalho", "Tribunal Superior do Trabalho"),
          "30360": ("Justiça Eleitoral", "Tribunal Superior Eleitoral"), "50501": ("Ministério Público e Defensoria", "Ministério Público da União"),
          "50502": ("Ministério Público e Defensoria", "Ministério Público do DF"), "50503": ("Ministério Público e Defensoria", "Conselho Nacional do Ministério Público"),
          "60601": ("Ministério Público e Defensoria", "Defensoria Pública da União")}
ORGAOS |= {str(30311 + i): ("Justiça Federal", f"TRF da {i + 1}ª Região ({t})") for i, t in enumerate(TRFS)}
ORGAOS |= {str(30331 + i): ("Justiça do Trabalho", f"TRT da {i + 1}ª Região ({t})") for i, t in enumerate(TRTS)}
ORGAOS |= {str(30361 + i): ("Justiça Eleitoral", f"TRE-{u}") for i, u in enumerate(TRES)}

NOMES = {"Alimentação, transporte, farda e outros auxílios a servidores": "Alimentação, saúde, moradia e outros auxílios", "Remédios, vacinas, combustível e outros materiais": "Materiais e combustível", "Empresas contratadas": "Empresas contratadas: limpeza, vigilância e outros serviços",
         "Salários dos servidores civis": "Salários de autoridades e servidores", "Aposentadorias e pensões de servidores e militares": "Aposentadorias e pensões", "Repasses para saúde, educação e convênios": "Convênios e contribuições",
         "Bolsa Família e outros auxílios a famílias": "Auxílios a pessoas", "Dinheiro posto em fundos e empresas": "Outros gastos", "Indenizações e devoluções": "Indenizações e restituições"}


def tipo(natureza):
    t = TIPO.get(natureza[4:6], "Outros gastos")
    return NOMES.get(t, t)


def pagina(ano, mes, conta):
    """Linhas de uma conta contábil, sem o Executivo."""
    filtro = urllib.parse.quote(json.dumps({"poder_orgao": {"$ne": "10101"}, "conta_contabil": conta}, separators=(",", ":")))
    linhas, feito = [], 0
    while True:
        d = baixar_json(MSC.format(ano, mes, filtro, feito))
        linhas += d["items"]
        feito += len(d["items"])
        if not d.get("hasMore") or not d["items"]:
            return linhas
        time.sleep(1)


def somar(linhas):
    """Separa o custo do órgão do dinheiro que só passa por ele: precatórios e outras decisões judiciais, e os fundos dos partidos."""
    s = {"orgao": Counter(), "tipo": Counter(), "passa": Counter()}
    for x in linhas:
        o, nd, v = x["poder_orgao"], x["natureza_despesa"] or "", float(x["valor"] or 0)
        if o not in ORGAOS or x["conta_contabil"] not in PAGOS or nd[2:4] == "91":  # 91: pagamento de um órgão federal a outro
            continue
        if x["funcao"] == "28":  # encargos especiais
            s["passa"]["Fundos dos partidos e das campanhas" if nd[2:4] == "50" else "Precatórios e outras dívidas do governo decididas pela Justiça" if nd[4:6] == "91" else "Outros encargos"] += v
            continue
        s["orgao"][o] += v
        s["tipo"][(o, tipo(nd))] += v
    return s


def orgaos(r, ipca, hoje):
    a, m = hoje.year, hoje.month
    velho = r.get("orgaos")
    for _ in range(5):  # o mês mais novo sai cerca de 30 dias depois
        a, m = (a - 1, 12) if m == 1 else (a, m - 1)
        if velho and (velho["ano"], velho["mes"]) == (a, m) and (hoje.date() - type(hoje.date()).fromisoformat(velho["lido_em"])).days < RELER:
            return f"até {m:02d}/{a}, sem mudança"
        if not any(d[:7] == f"{a}-{m:02d}" for d, _ in ipca):
            continue
        agora_ = pagina(a, m, PAGOS[0])
        if len({x["poder_orgao"] for x in agora_} & set(ORGAOS)) >= 60:
            break
    else:
        raise RuntimeError("nenhum mês recente publicado")
    for c in PAGOS[1:]:
        agora_ += pagina(a, m, c)
    antes = [x for c in PAGOS for x in pagina(a - 1, m, c)]
    n, v = somar(agora_), somar(antes)
    if len(v["orgao"]) < 60:
        raise RuntimeError(f"faltam órgãos em {m:02d}/{a - 1}")
    mi = lambda x: round(x / 1e6, 2)
    r["orgaos"] = {
        "ano": a, "mes": m, "inflacao": round(inflacao_media(ipca, a, m), 5), "lido_em": hoje.date().isoformat(),
        "lista": [{"cod": o, "grupo": ORGAOS[o][0], "nome": ORGAOS[o][1], "valor": [mi(n["orgao"][o]), mi(v["orgao"][o])],
                   "tipos": {t: [mi(n["tipo"][(o, t)]), mi(v["tipo"][(o, t)])] for t in sorted({k[1] for s in (n, v) for k in s["tipo"] if k[0] == o}, key=lambda t: -n["tipo"][(o, t)])}}
                  for o in sorted(ORGAOS, key=lambda o: -n["orgao"][o]) if n["orgao"][o] or v["orgao"][o]],
        "passa": {k: [mi(n["passa"][k]), mi(v["passa"][k])] for k in sorted({*n["passa"], *v["passa"]}, key=lambda k: -n["passa"][k])}}
    return f"até {m:02d}/{a}, {len(n['orgao'])} órgãos"


CATEGORIAS = [("PASSAGE", "Passagens"), ("DIVULGA", "Divulgação do mandato"), ("COMBUST", "Combustível"), ("AERONAVE", "Aluguel de aviões e barcos"), ("EMBARCA", "Aluguel de aviões e barcos"), ("VEÍCULO", "Aluguel de carros"), ("ESCRITÓRIO", "Escritório no estado"),
              ("HOSPEDA", "Hospedagem"), ("ALIMENTA", "Alimentação"), ("TELEFON", "Telefone"), ("SEGURAN", "Segurança"), ("CONSULTOR", "Consultorias e pesquisas"), ("MORADIA", "Complemento do auxílio-moradia"), ("TÁXI", "Táxi, pedágio e estacionamento")]


def categoria(t):
    t = (t or "").upper()
    if t.startswith("LOCOMOÇÃO"):
        return "Transporte, hospedagem, comida e combustível"  # o Senado junta tudo em uma linha
    return next((n for c, n in CATEGORIAS if c in t), "Outros")


def somar_camara(linhas, ate):
    """O arquivo traz reembolsos com sinal trocado; quem diz se é gasto ou devolução é o valor do documento."""
    c, quem = Counter(), set()
    for x in linhas:
        if int(x["numMes"]) <= ate:
            v = abs(float(x["vlrLiquido"] or 0))
            c[categoria(x["txtDescricao"])] += v if float(x["vlrDocumento"] or 0) >= 0 else -v
            quem.add(x["nuDeputadoId"])
    return c, len(quem)


def somar_senado(linhas, ate):
    c, quem = Counter(), set()
    for x in linhas:
        if x["mes"] <= ate:
            c[categoria(x["tipoDespesa"])] += float(x["valorReembolsado"] or 0)
            quem.add(x["codSenador"])
    return c, len(quem)


def camara_ano(ano):
    z = zipfile.ZipFile(io.BytesIO(bytes_de(COTA_CAMARA.format(ano))))
    return csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8-sig"), delimiter=";")


def cota(r, casa, ler_ano, somar_, ipca, hoje):
    """Cota parlamentar. Os parlamentares têm até 90 dias para entregar as notas, então os três últimos meses ficam de fora."""
    a, m = (hoje.year, hoje.month - 3) if hoje.month > 3 else (hoje.year - 1, hoje.month + 9)
    velho = r.setdefault("cota", {}).get(casa)
    if velho and (velho["ano"], velho["mes"]) == (a, m) and (hoje.date() - type(hoje.date()).fromisoformat(velho["lido_em"])).days < RELER:
        return f"até {m:02d}/{a}, sem mudança"
    (n, qn), (v, _) = somar_(ler_ano(a), m), somar_(ler_ano(a - 1), m)
    if sum(n.values()) <= 0 or sum(v.values()) <= 0:
        raise RuntimeError("cota zerada")
    r["cota"][casa] = {"ano": a, "mes": m, "inflacao": round(inflacao_media(ipca, a, m), 5), "lido_em": hoje.date().isoformat(), "parlamentares": qn,
                       "tipos": {k: [round(n[k] / 1e6, 3), round(v[k] / 1e6, 3)] for k in sorted({*n, *v}, key=lambda k: -n[k])}}
    return f"até {m:02d}/{a}"


def coletar(ipca, status):
    r, hoje = ler("poderes.json") or {}, agora()
    for nome, f in (("Tesouro: gasto do Congresso e da Justiça por órgão", lambda: orgaos(r, ipca, hoje)),
                    ("Câmara: cota parlamentar", lambda: cota(r, "camara", camara_ano, somar_camara, ipca, hoje)),
                    ("Senado: cota parlamentar", lambda: cota(r, "senado", lambda a: json.loads(bytes_de(COTA_SENADO.format(a))), somar_senado, ipca, hoje))):
        try:
            status(nome, True, f())
        except Exception as e:  # noqa: BLE001
            status(nome, False, str(e) or repr(e))
        r["gerado_em"] = hoje.isoformat(timespec="minutes")
        gravar("poderes.json", r)
