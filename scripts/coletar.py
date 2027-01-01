"""Coleta diária das fontes oficiais. Uma fonte fora do ar nunca apaga o dado anterior."""
import os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from urllib.parse import quote
from threading import Lock
import assembleias, atos, avaliacao, caged, contas, gastos, inflacao, mercado, pobreza, setores, brics, moeda, turismo
import municipios
import ramos
import seguranca
import prefeituras
import social, commodities, programas, bancos, projecoes, empresas, genero, arrecadacao, orcamento, poderes, noticias, ciencia, vida, idh, dieta, mercosul, salario, divida, estrutura, religiao
from comum import agora, baixar, baixar_json, com_prazo, gravar, ler, numero, fmi
from config import SGS, IBGE, UFS, IBGE_UF, FOCUS, FMI, BM, PAISES, G20, UE, SECOES

STATUS = []
VEZ_IBGE = Lock()  # o IBGE recusa pedidos simultâneos


def status(fonte, ok, detalhe=""):
    STATUS.append({"fonte": fonte, "ok": ok, "detalhe": detalhe[:200], "quando": agora().isoformat(timespec="minutes")})
    print(("ok   " if ok else "ERRO ") + fonte + " - " + detalhe[:200], flush=True)


# ---------- séries nacionais ----------
def sgs(codigo, inicio):
    d = baixar_json(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json"
                    f"&dataInicial={inicio}&dataFinal={agora():%d/%m/%Y}")
    pts = [[f"{x['data'][6:]}-{x['data'][3:5]}-{x['data'][:2]}", numero(x["valor"])] for x in d]
    return [p for p in pts if p[1] is not None]


def periodo_iso(p, freq):
    """'202503' -> 2025-03-01 (mensal) ou 2025-07-01 (3º trimestre); '2025' -> 2025-01-01."""
    if freq == "A":
        return f"{p[:4]}-01-01"
    n = int(p[4:])
    return f"{p[:4]}-{(n - 1) * 3 + 1 if freq == 'T' else n:02d}-01"


def ibge(tabela, variavel, periodos, local, classe=None, contem=""):
    u = (f"https://servicodados.ibge.gov.br/api/v3/agregados/{tabela}/periodos/{quote(str(periodos))}/variaveis/{variavel}"
         f"?localidades={local}" + (f"&classificacao={classe}" if classe else ""))
    with VEZ_IBGE:
        d = baixar_json(u)
    if not d:
        raise RuntimeError(f"tabela {tabela} sem resultado")
    if contem.lower() not in d[0]["variavel"].lower():
        raise RuntimeError(f"tabela {tabela}: variável inesperada '{d[0]['variavel']}'")
    return {s["localidade"]["id"]: s["serie"] for s in d[0]["resultados"][0]["series"]}


def baixar_ibge(u):
    with VEZ_IBGE:
        return baixar_json(u)


def ibge_categorias(tabela, variavel, periodos, classe, categorias, extra, contem):
    """Uma série nacional por categoria: {id da categoria: {período: número}}."""
    u = (f"https://servicodados.ibge.gov.br/api/v3/agregados/{tabela}/periodos/{periodos}/variaveis/{variavel}?localidades=N1[all]"
         f"&classificacao={classe}[{','.join(categorias)}]" + (f"|{extra}" if extra else ""))
    with VEZ_IBGE:
        d = baixar_json(u)
    if not d or contem.lower() not in d[0]["variavel"].lower():
        raise RuntimeError(f"tabela {tabela}: resposta inesperada")
    saida = {}
    for r in d[0]["resultados"]:
        cat = next(next(iter(c["categoria"])) for c in r["classificacoes"] if c["id"] == str(classe))
        saida[cat] = {p: numero(v) for p, v in r["series"][0]["serie"].items()}
    return saida


def indicadores():
    atual = (ler("indicadores.json", {}) or {}).get("series", {})
    novas = {}
    def uma(par):
        sid, cfg = par
        meta = {k: v for k, v in cfg.items() if k not in ("codigo", "inicio", "fator", "tabela", "variavel", "classe", "contem", "n")}
        try:
            if "codigo" in cfg:
                pts = sgs(cfg["codigo"], cfg.get("inicio", "01/01/2015"))
                meta["fonte"] = f"Banco Central, SGS {cfg['codigo']}"
                meta["url"] = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{cfg['codigo']}/dados/ultimos/20?formato=json"
            else:
                s = next(iter(ibge(cfg["tabela"], cfg["variavel"], -cfg.get("n", 48), "N1[all]", cfg.get("classe"), cfg["contem"]).values()))
                pts = [[periodo_iso(p, cfg["freq"]), numero(v)] for p, v in sorted(s.items())]
                pts = [p for p in pts if p[1] is not None]
                meta["fonte"] = f"IBGE, tabela {cfg['tabela']}"
                meta["url"] = f"https://sidra.ibge.gov.br/tabela/{cfg['tabela']}"
            if not pts:
                raise RuntimeError("série vazia")
            f = cfg.get("fator", 1)
            meta["pontos"] = [[d, round(v * f, 4)] for d, v in pts]
            novas[sid] = meta
            status(f"{meta['fonte']}: {cfg['nome']}", True, f"até {pts[-1][0]}")
        except Exception as e:
            status(f"{cfg['nome']}", False, str(e))
            if sid in atual:
                novas[sid] = atual[sid]

    # Banco Central aceita pedidos simultâneos; o IBGE limita, então vai um por vez
    with ThreadPoolExecutor(5) as bc, ThreadPoolExecutor(1) as ib:
        list(bc.map(uma, SGS.items())), list(ib.map(uma, IBGE.items()))
    receita(novas, atual)
    ordem = [*SGS, "arrecadacao", *IBGE]
    novas = {k: novas[k] for k in ordem if k in novas}
    ipca = novas.get("ipca_mes", {}).get("pontos", [])
    for s in novas.values():
        s.pop("reais", None)
        if s.get("deflacionar"):
            s["reais"] = [[d, round(v, 2)] for d, v in avaliacao.deflacionar(s["pontos"], ipca)]
            if not s["reais"]:
                s["bom"] = 0  # sem IPCA não dá para dizer se cresceu de verdade
        s["comp"] = avaliacao.comparar(s)
    return novas


MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
URL_RFB = "https://www.gov.br/receitafederal/dados/arrecadacao-estado.csv"
RFB_UF = {}  # {UF: {"AAAA-MM-01": R$}}


def ler_receita(texto):
    """Soma todos os tributos de cada linha (Ano;Mês;UF;tributo;tributo;...)."""
    saida = {}
    for linha in texto.splitlines()[1:]:
        c = linha.split(";")
        if len(c) < 10 or c[1].strip().lower() not in MESES:
            continue
        v = sum(numero(x.replace(".", "")) or 0 for x in c[3:] if x.strip())
        d = f"{c[0].strip()}-{MESES.index(c[1].strip().lower()) + 1:02d}-01"
        uf = saida.setdefault(c[2].strip(), {})
        uf[d] = uf.get(d, 0) + v
    return saida


def receita(novas, atual):
    """Arrecadação federal mensal (Receita Federal, dados abertos), no país e por estado."""
    try:
        RFB_UF.update(ler_receita(baixar(URL_RFB, codificacao="latin-1", espera=120)))
        total = {}
        for pts in RFB_UF.values():
            for d, v in pts.items():
                total[d] = total.get(d, 0) + v
        if len(RFB_UF) < 27 or max(total) < f"{agora().year - 1}":
            raise RuntimeError(f"arquivo incompleto: {len(RFB_UF)} UFs")
        novas["arrecadacao"] = {"grupo": "Contas públicas", "nome": "Arrecadação federal", "unidade": "R$ mi", "casas": 0, "freq": "M",
                                "tipo": "soma", "bom": 1, "peso": 2, "deflacionar": True, "fonte": "Receita Federal, dados abertos", "url": URL_RFB,
                                "explica": "Impostos e contribuições federais recolhidos em todos os estados.",
                                "pontos": [[d, round(v / 1e6, 1)] for d, v in sorted(total.items()) if d >= "2015"]}
        status("Receita Federal: arrecadação", True, f"até {max(total)}")
    except Exception as e:
        status("Receita Federal: arrecadação", False, str(e))
        if "arrecadacao" in atual:
            novas["arrecadacao"] = atual["arrecadacao"]


# ---------- comércio exterior ----------
def somar_comercio(linhas, campo, ano, mes):
    """{nome: [acumulado do ano, mesmos meses do ano anterior]} em US$ milhões."""
    r = {}
    for x in linhas:
        if int(x["monthNumber"]) <= mes and int(x["year"]) in (ano, ano - 1):
            r.setdefault(x[campo], [0, 0])[ano - int(x["year"])] += float(x["metricFOB"]) / 1e6
    return {k: [round(v, 2) for v in p] for k, p in r.items()}


def comercio():
    api = "https://api-comexstat.mdic.gov.br/general"
    fim = baixar_json(api + "/dates/updated")["data"]
    ano, mes = int(fim["year"]), int(fim["monthNumber"])
    curto = lambda n: next((c for p, c in SECOES if n.startswith(p)), n[:40])
    fluxos = {}
    for fluxo in ("export", "import"):
        f = fluxos[fluxo] = {}
        for det, chave in (("state", "estados"), ("country", "paises"), ("section", "produtos")):
            lst = baixar_json(api + "?language=pt", {"flow": fluxo, "monthDetail": True, "period": {"from": f"{ano - 1}-01", "to": f"{ano}-{mes:02d}"},
                              "filters": [], "details": [det], "metrics": ["metricFOB"]}, espera=120)["data"]["list"]
            f[chave] = somar_comercio(lst, det, ano, mes)
        f["total"] = [round(sum(v[i] for v in f["paises"].values()), 1) for i in (0, 1)]
        f["produtos"] = {curto(k): v for k, v in f["produtos"].items()}
        f["paises"] = dict(sorted(f["paises"].items(), key=lambda x: -x[1][0])[:40])
    r = {"gerado_em": agora().isoformat(timespec="minutes"), "ano": ano, "mes": mes, "fluxos": fluxos}
    gravar("comercio.json", r)
    return r


# ---------- estados ----------
def estados(ipca):
    velho = ler("estados.json", {}) or {}
    metricas, ufs = velho.get("metricas", {}), {}
    for cod, (sig, nome, reg) in UFS.items():
        ufs[sig] = {"nome": nome, "regiao": reg, "m": velho.get("ufs", {}).get(sig, {}).get("m", {})}

    def por(mid, meta, valores, per, per_ant):
        metricas[mid] = {**meta, "periodo": per, "periodo_ant": per_ant}
        for sig in ufs:
            v = valores.get(sig, (None, None))
            ufs[sig]["m"][mid] = [None if x is None else round(x, 4) for x in v]

    for mid, cfg in IBGE_UF.items():
        try:
            d = ibge(cfg["tabela"], cfg["variavel"], cfg["periodos"], "N3[all]", cfg.get("classe"), cfg["contem"])
            pers = sorted({p for s in d.values() for p, v in s.items() if numero(v) is not None})
            per = pers[-1]
            ant = per if len(pers) < 2 else (f"{int(per[:4]) - 1}{per[4:]}")
            ant = ant if ant in pers and ant != per else None
            f = cfg.get("fator", 1)
            conv = lambda x: None if numero(x) is None else numero(x) * f
            vals = {UFS[c][0]: (conv(s.get(per)), conv(s.get(ant)) if ant else None) for c, s in d.items() if c in UFS}
            meta = {k: cfg[k] for k in ("nome", "unidade", "casas", "bom", "tipo", "explica", "freq")}
            por(mid, {**meta, "fonte": f"IBGE, tabela {cfg['tabela']}", "url": f"https://sidra.ibge.gov.br/tabela/{cfg['tabela']}"}, vals, per, ant)
            status(f"Estados: {cfg['nome']} (IBGE {cfg['tabela']})", True, f"período {per}, {len(vals)} UFs")
        except Exception as e:
            status(f"Estados: {cfg['nome']}", False, str(e))

    # PIB por pessoa: divide pela estimativa de população mais próxima do ano do PIB
    try:
        ano_pib = metricas["pib"]["periodo"]
        pop = ibge(6579, 9324, f"{ano_pib}|{int(ano_pib) + 1}", "N3[all]", None, "População")
        ap = max(min((p for s in pop.values() for p, v in s.items() if numero(v)), default=""), "")
        vals = {UFS[c][0]: (ufs[UFS[c][0]]["m"]["pib"][0] * 1e9 / numero(s[ap]), None) for c, s in pop.items()}
        por("pib_pc", {"nome": "PIB por pessoa", "unidade": "R$", "casas": 0, "bom": 0, "tipo": "valor", "freq": "A",
                       "explica": f"PIB do estado em {ano_pib} dividido pela população de {ap}.", "fonte": "IBGE, tabelas 5938 e 6579",
                       "url": "https://sidra.ibge.gov.br/tabela/5938"}, vals, ano_pib, None)
        status("Estados: PIB por pessoa (IBGE)", True, f"PIB {ano_pib}, população {ap}")
    except Exception as e:
        status("Estados: PIB por pessoa (IBGE)", False, str(e))

    # Exportações, importações e saldo por estado
    try:
        com = comercio()
        per, ant = f"{com['ano']}{com['mes']:02d}", f"{com['ano'] - 1}{com['mes']:02d}"
        exp, imp = ({s: com["fluxos"][f]["estados"].get(u["nome"], (None, None)) for s, u in ufs.items()} for f in ("export", "import"))
        if sum(v[0] is not None for v in exp.values()) < 20:
            raise RuntimeError("nomes de UF não reconhecidos")
        saldo = {s: tuple(None if None in (x, y) else x - y for x, y in zip(exp[s], imp[s])) for s in ufs}
        for mid, nome, bom, vals, txt in (("exportacoes", "Exportações no ano", 1, exp, "Vendas ao exterior."),
                                          ("importacoes", "Importações no ano", 0, imp, "Compras do exterior, pelo estado da empresa que importa."),
                                          ("saldo", "Saldo comercial no ano", 0, saldo, "Exportações menos importações.")):
            por(mid, {"nome": nome, "unidade": "US$ mi", "casas": 0, "bom": bom, "tipo": "valor", "freq": "Y", "explica": txt,
                      "fonte": "MDIC, Comex Stat", "url": "https://comexstat.mdic.gov.br"}, vals, per, ant)
        status("Comércio exterior por estado, país e produto (MDIC)", True, f"até {com['mes']:02d}/{com['ano']}")
    except Exception as e:
        status("Comércio exterior por estado, país e produto (MDIC)", False, str(e))

    # Arrecadação federal por estado, corrigida pelo IPCA
    if RFB_UF and ipca:
        vals, ref = {}, None
        for sig in ufs:
            c = avaliacao.comparar({"tipo": "soma", "pontos": [], "reais": avaliacao.deflacionar(sorted(RFB_UF.get(sig, {}).items())[-48:], ipca)})
            if c:
                vals[sig], ref = (c["atual"] / 1e6, c["anterior"] / 1e6), c
        por("arrecadacao", {"nome": "Arrecadação federal no ano", "unidade": "R$ mi", "casas": 0, "bom": 0, "tipo": "valor", "freq": "Y",
                            "explica": "Tributos federais registrados no estado, corrigidos pela inflação. O registro segue a sede de quem paga e pode mudar de estado de um ano para o outro, por isso não entra na nota.",
                            "fonte": "Receita Federal", "url": URL_RFB}, vals, f"{ref['ano']}{ref['meses'][1]:02d}", f"{ref['ano'] - 1}{ref['meses'][1]:02d}")
        status("Estados: arrecadação federal (Receita Federal)", True, f"{len(vals)} UFs")

    # Direção de cada estado com as mesmas regras do país
    for u in ufs.values():
        sinais = []
        for mid, m in metricas.items():
            v = u["m"].get(mid) or [None, None]
            if m["tipo"] == "crescimento" and v[0] is not None:
                sinais.append(("estavel" if abs(v[0]) < 1 else "melhor" if v[0] > 0 else "pior", 1))
                continue
            if not m["bom"] or None in v or not v[1] or not m.get("periodo_ant"):
                continue
            var = v[0] - v[1] if m["tipo"] == "taxa" else (v[0] / v[1] - 1) * 100
            lim = 0.3 if m["tipo"] == "taxa" else 1
            sinais.append(("estavel" if abs(var) < lim else "melhor" if var * m["bom"] > 0 else "pior", 1))
        u["nota"], u["n_sinais"] = avaliacao.nota(sinais), len(sinais)
    if metricas:
        gravar("estados.json", {"gerado_em": agora().isoformat(timespec="minutes"), "metricas": metricas, "ufs": ufs})


# ---------- projeções ----------
def focus():
    ini = (agora().date() - timedelta(days=30)).isoformat()
    filtro = quote(f"Data ge '{ini}' and baseCalculo eq 0")
    d = baixar_json("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
                    f"?$filter={filtro}&$orderby=Data%20desc&$top=8000&$format=json")["value"]
    itens = {}
    for fid, cfg in FOCUS.items():
        linhas = [x for x in d if x["Indicador"] == cfg["indicador"] and (x.get("IndicadorDetalhe") or None) == cfg.get("detalhe")]
        if not linhas:
            continue
        ult = max(x["Data"] for x in linhas)
        itens[fid] = {**{k: cfg[k] for k in ("nome", "unidade", "casas", "bom")}, "data": ult,
                      "anos": {x["DataReferencia"]: x["Mediana"] for x in sorted(linhas, key=lambda x: x["DataReferencia"]) if x["Data"] == ult}}
    if not itens:
        raise RuntimeError("nenhum indicador reconhecido")
    gravar("focus.json", {"gerado_em": agora().isoformat(timespec="minutes"), "itens": itens})
    if not ler("focus_base.json"):  # fotografia inicial, nunca sobrescrita: serve para cobrar o previsto
        gravar("focus_base.json", {"data": agora().date().isoformat(), "itens": itens})
    status("Banco Central, Boletim Focus", True, f"{len(itens)} projeções")


def mundo():
    velho = ler("mundo.json", {}) or {}
    ano = agora().year
    m = velho.get("metricas", {})
    ok = 0
    for mid, cfg in FMI.items():
        try:
            v = fmi(cfg["codigo"])
            m[mid] = {**{k: x for k, x in cfg.items() if k != "codigo"}, "fonte": "FMI, World Economic Outlook",
                      "url": f"https://www.imf.org/external/datamapper/{cfg['codigo']}@WEO",
                      "paises": {p: {a: round(x, 4) for a, x in v[p].items() if int(a) >= ano - 12 and x is not None} for p in [*PAISES, "EU"] if p in v}}
            ok += 1
        except Exception as e:
            status(f"FMI: {cfg['nome']}", False, str(e))
    if ok:
        status("FMI, World Economic Outlook", True, f"{ok} indicadores")
    for mid, cfg in BM.items():
        if cfg.get("reserva_de") and m.get(cfg["reserva_de"], {}).get("fonte", "").startswith("FMI"):
            continue
        alvo = cfg.get("reserva_de") or mid
        try:
            d = baixar_json(f"https://api.worldbank.org/v2/country/{';'.join([*PAISES, 'EUU'])}/indicator/{cfg['codigo']}"
                            f"?format=json&per_page=2000&date={ano - 12}:{ano}")[1]
            pa = {}
            for x in d:
                if x["value"] is not None:
                    pa.setdefault(x["countryiso3code"].replace("EUU", "EU"), {})[x["date"]] = round(x["value"] * cfg.get("fator", 1), 4)
            m[alvo] = {**{k: x for k, x in cfg.items() if k not in ("codigo", "reserva_de", "fator")}, "fonte": "Banco Mundial",
                       "url": f"https://data.worldbank.org/indicator/{cfg['codigo']}", "paises": pa}
            status(f"Banco Mundial: {cfg['nome']}", True, f"{len(pa)} países")
        except Exception as e:
            status(f"Banco Mundial: {cfg['nome']}", False, str(e))
    if "pib" not in m:
        return
    pib = m["pib"]["paises"]
    ref = str(ano) if all(str(ano) in pib[p] for p in ("BRA", "USA", "CHN")) else max(pib["BRA"])
    ordem = sorted((p for p in pib if p != "EU" and ref in pib[p]), key=lambda p: -pib[p][ref])
    gravar("mundo.json", {"gerado_em": agora().isoformat(timespec="minutes"), "ano_ref": ref, "g20": G20,
                          "posicao_brasil": ordem.index("BRA") + 1, "nomes": {**PAISES, "EU": UE}, "metricas": m})


# ---------- resumo ----------
def resumo(series):
    itens = [(s["comp"]["sinal"], s.get("peso", 0)) for s in series.values() if s.get("comp")]
    n = avaliacao.nota(itens)
    por = {k: sum(1 for s, p in itens if p and s == k) for k in ("melhor", "estavel", "pior")}
    gravar("indicadores.json", {"gerado_em": agora().isoformat(timespec="minutes"), "nota": n,
                                "veredito": avaliacao.veredito(n), "contagem": por, "series": series})
    hist = ler("historico.json", []) or []
    hoje = agora().date().isoformat()
    hist = [h for h in hist if h["data"] != hoje]
    hist.append({"data": hoje, "nota": n, "v": {k: s["pontos"][-1][1] for k, s in series.items() if s.get("peso") or s.get("destaque")}})
    gravar("historico.json", hist)
    return n


PRAZO = 480  # segundos para todas as fontes depois das séries nacionais


def main():
    series = indicadores()
    if series:
        resumo(series)
    vagas = threading.Semaphore(5)

    def bloco(nome):
        with vagas:
            inicio = time.monotonic()
            try:
                blocos[nome]()
            except Exception as e:
                status(nome, False, str(e))
            print(f"     {time.monotonic() - inicio:.0f} s  {nome}", flush=True)
        return True

    blocos = dict((("Estados", lambda: estados(series.get("ipca_mes", {}).get("pontos", []))), ("Banco Central, Boletim Focus", focus), ("Comparação mundial", mundo),
                            ("Tesouro Nacional: gasto federal por área", lambda: gastos.coletar(series.get("ipca_mes", {}).get("pontos", []), status)),
                            ("Tesouro Nacional: contas dos estados", lambda: contas.coletar({c: v[0] for c, v in UFS.items()}, series.get("ipca_mes", {}).get("pontos", []), status)),
                            ("Arrecadação", lambda: arrecadacao.coletar({c: v[0] for c, v in UFS.items()}, series.get("ipca_mes", {}).get("pontos", []), status)),
                            ("Gasto por ministério", lambda: orcamento.coletar(series.get("ipca_mes", {}).get("pontos", []), status)),
                            ("Gasto do Congresso e da Justiça", lambda: poderes.coletar(series.get("ipca_mes", {}).get("pontos", []), status)),
                            ("Ciência e programa espacial", lambda: ciencia.coletar(series.get("ipca_mes", {}).get("pontos", []), status)),
                            ("Saúde, educação e cesta básica", lambda: vida.coletar({c: v[0] for c, v in UFS.items()}, baixar_ibge, status)),
                            ("IDH", lambda: idh.coletar(sorted({*G20, *brics.TODOS}), status)),
                            ("Notícias de economia", lambda: noticias.coletar(status)),
                            ("Ministério do Trabalho: Novo Caged por estado", lambda: caged.coletar({v[0]: v[1] for v in UFS.values()}, status)),
                            ("BRICS", lambda: brics.coletar(status)),
                            ("Mercosul", lambda: mercosul.coletar(status)),
                            ("Custo da alimentação", lambda: dieta.coletar(sorted({*G20, *brics.MEMBROS, *mercosul.TODOS}), status)),
                            ("Salário mínimo dos países", lambda: salario.coletar(sorted({*G20, *brics.MEMBROS, *mercosul.TODOS}), status)),
                            ("Moeda", lambda: moeda.coletar(sgs, status)),
                            ("Dívida pública", lambda: divida.coletar(sgs, status)),
                            ("Estrutura do governo", lambda: estrutura.coletar(status)),
                            ("Religião", lambda: religiao.coletar(baixar_ibge, {c: v[0] for c, v in UFS.items()}, status)),
                            ("Setores em detalhe", lambda: ramos.coletar(sgs, baixar_ibge, status)),
                            ("Municípios", lambda: municipios.coletar(baixar_ibge, status)),
                            ("Segurança", lambda: seguranca.coletar(status)),
                            ("Segurança nas prefeituras", lambda: prefeituras.coletar(status)),
                            ("Programas sociais", lambda: social.coletar(sgs, status)),
                            ("Pé-de-Meia, gás, remédios e moradia", lambda: programas.coletar(status)),
                            ("Empresas", lambda: empresas.coletar(baixar_ibge, status)),
                            ("Mulheres e homens no trabalho", lambda: genero.coletar(baixar_ibge, {c: v[0] for c, v in UFS.items()}, status)),
                            ("FMI e Banco Mundial", lambda: bancos.coletar(status)),
                            ("Commodities", lambda: commodities.coletar(status)),
                            ("Turismo", lambda: turismo.coletar(sgs, baixar_ibge, status)),
                            ("Assembleias estaduais", lambda: assembleias.coletar(status)),
                            ("B3 e Tesouro: Bolsa e risco do país", lambda: mercado.coletar(status)),
                            ("IBGE: pobreza e fome", lambda: pobreza.coletar({c: v[0] for c, v in UFS.items()}, baixar_ibge, status)),
                            ("IBGE: inflação por grupo e produto", lambda: inflacao.coletar(baixar_ibge, status)),
                            ("IBGE: economia por setor", lambda: setores.coletar(ibge_categorias, status)),
                     ("Atos oficiais", lambda: atos.coletar(status))))
    prontos = com_prazo(bloco, blocos, PRAZO)
    for nome in blocos:
        if nome not in prontos:
            status(nome, False, f"passou do prazo de {PRAZO // 60} minutos; ficam os dados anteriores")
    try:  # por último: usa o que as outras fontes acabaram de gravar
        projecoes.coletar(baixar_ibge, status)
    except Exception as e:
        status("Projeções para 1 e 4 anos", False, str(e) or repr(e))
    gravar("status.json", {"gerado_em": agora().isoformat(timespec="minutes"), "fontes": STATUS})
    falhas = sum(not s["ok"] for s in STATUS)
    print(f"{len(STATUS) - falhas} coletas certas, {falhas} com falha")
    if not series:
        sys.exit("Nenhuma série nacional disponível")
    if len(prontos) < len(blocos):
        sys.stdout.flush()
        os._exit(0)  # não espera as fontes que passaram do prazo


if __name__ == "__main__":
    main()
