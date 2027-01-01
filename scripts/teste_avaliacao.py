import time
import unittest
from datetime import datetime
import assembleias
import caged
import comum
import divida
import estrutura
import religiao
import contas
import gastos
import inflacao
import mercado
import pobreza
import senado
import setores
from avaliacao import comparar, deflacionar, nota, veredito
from atos import classificar
from coletar import ler_receita, somar_comercio


def meses(ano, vals):
    return [[f"{ano}-{i + 1:02d}-01", v] for i, v in enumerate(vals)]


class Testes(unittest.TestCase):
    def test_soma_compara_so_os_mesmos_meses(self):
        r = comparar({"tipo": "soma", "bom": 1, "pontos": meses(2025, [10] * 12) + meses(2026, [12, 12])})
        self.assertEqual((r["atual"], r["anterior"], r["ano_anterior_cheio"]), (24, 20, 120))
        self.assertAlmostEqual(r["variacao"], 20)
        self.assertEqual(r["sinal"], "melhor")

    def test_saldo_negativo_que_melhora(self):
        r = comparar({"tipo": "soma", "bom": 1, "pontos": meses(2025, [-10]) + meses(2026, [-5])})
        self.assertEqual((r["variacao"], r["sinal"]), (50, "melhor"))

    def test_taxa_em_pontos_e_estavel(self):
        s = {"tipo": "taxa", "bom": -1, "pontos": [["2025-03-01", 7.0], ["2026-03-01", 6.0]]}
        self.assertEqual((comparar(s)["variacao"], comparar(s)["sinal"]), (-1, "melhor"))
        s["pontos"][1][1] = 7.1
        self.assertEqual(comparar(s)["sinal"], "estavel")

    def test_diaria_usa_ultimo_dia_util_anterior(self):
        r = comparar({"tipo": "nivel", "pontos": [["2025-03-07", 5.0], ["2025-03-11", 9.0], ["2026-03-09", 6.0]]})
        self.assertEqual((r["data_anterior"], r["sinal"]), ("2025-03-07", "neutro"))

    def test_sem_ano_anterior(self):
        self.assertIsNone(comparar({"tipo": "taxa", "pontos": [["2026-03-01", 6.0]]}))

    def test_deflacionar(self):
        r = deflacionar([["2026-01-01", 100], ["2026-02-01", 100]], [["2026-01-01", 1.0], ["2026-02-01", 10.0]])
        self.assertAlmostEqual(r[0][1], 110)
        self.assertAlmostEqual(r[1][1], 100)

    def test_nota(self):
        self.assertEqual(nota([("melhor", 2), ("pior", 1), ("estavel", 1), ("neutro", 5)]), 62)
        self.assertIsNone(nota([]))
        self.assertEqual(veredito(39), "Piorando")

    def test_atos(self):
        c = classificar("Reduz a alíquota do Imposto sobre Produtos Industrializados - IPI")
        self.assertEqual(c["tema"], "Tributos")
        self.assertIn("diminuir", c["pista"])
        self.assertIsNone(classificar("Institui o Dia Nacional do Livro"))

    def test_decreto_do_salario_minimo(self):
        self.assertEqual(classificar("Dispõe sobre o valor do salário mínimo")["tema"], "Trabalho e renda")

    def test_comercio_ignora_meses_sem_par(self):
        l = [{"year": a, "monthNumber": m, "state": "Acre", "metricFOB": "1000000"} for a, m in (("2025", "01"), ("2025", "12"), ("2026", "01"))]
        self.assertEqual(somar_comercio(l, "state", 2026, 1), {"Acre": [1, 1]})

    def test_setores_peso_e_contribuicao(self):
        tris = [f"{a}0{t}" for a in (2025, 2026) for t in (1, 2, 3, 4)]
        ids = [i for i, _, _ in setores.PIB]
        valor = {i: dict.fromkeys(tris, 10) for i in ids} | {setores.VALOR_ADICIONADO: dict.fromkeys(tris, 40)}
        r = setores.montar_pib(valor, {i: dict.fromkeys(tris, 4.0) for i in valor})
        self.assertEqual((r["periodo"], r["itens"][0]["peso"], r["itens"][0]["contrib"]), ("202604", 25, 1))

    def test_gasto_separa_divida_de_repasses(self):
        r = "Total das Despesas Exceto Intra-Orçamentárias"
        linhas = [("DESPESAS (EXCETO INTRA-ORÇAMENTÁRIAS) (I)", 100), ("Saúde", 40), ("FU10 - Administração Geral", 40), ("Encargos Especiais", 60),
                  ("Serviço da Dívida Interna", 35), ("Serviço da Dívida Externa", 5), ("Transferências", 20)]
        itens = [{"conta": c, "valor": v, "coluna": gastos.PAGO + " (d)", "rotulo": r} for c, v in linhas]
        a, det, total = gastos.por_area(itens, gastos.PAGO)
        self.assertEqual(a, {"Saúde": 40, "Dívida: juros e amortização": 40, "Repasses a estados e municípios": 20})
        self.assertEqual((det["Saúde"], total), ({"Administração": 40}, 100))

    def test_contas_alertas_e_erro_de_digitacao(self):
        self.assertEqual(contas.limites(49.03, 49, 7), ["folha acima do limite da lei"])
        self.assertEqual(contas.limites(47.4, 49, 211), ["folha acima do limite prudencial", "dívida acima do limite"])
        self.assertEqual(contas.limites(42, 49, None), [])
        l = [("LimiteMaximo", "Valor", 49), ("ReceitaCorrenteLiquidaAjustada", "Valor", 100), ("LimiteMaximo", "% sobre a RCL", .49)]
        self.assertEqual(contas.pct_pessoal([dict(cod_conta=c, coluna=k, valor=v) for c, k, v in l], "LimiteMaximo"), 49)

    def test_inflacao_contribuicoes_somam_o_total(self):
        m, meses = {"a": {"01": 10, "02": 0}, "b": {"01": 0, "02": 10}}, ("01", "02")
        c, total = inflacao.contribuicoes(m, {g: dict.fromkeys(meses, 50) for g in m}, dict.fromkeys(meses, 5))
        self.assertEqual((c, total), ({"a": 5, "b": 5.25}, 10.25))

    def test_caged_le_tabela_e_separa_mato_grosso(self):
        pg = [["Acumulado do Ano", "Mato Grosso do Sul 30 20 10 1,0", "Mato Grosso 1.050 1.100 -50 -0,2", "9 4 5 1,94 FEDERAÇÃO", "Alagoas"]]
        self.assertEqual(caged.tabela(pg, {"MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "AL": "Alagoas"}, "Acumulado"),
                         {"MS": [30, 20, 10], "MT": [1050, 1100, -50], "AL": [9, 4, 5]})
        self.assertEqual(caged.saldos({"202601": 10, "202602": 7}), {"202602": -3})

    def test_pobreza_ignora_anos_vazios(self):
        d = [{"variavel": "Pobreza nacional", "resultados": [{"series": [{"localidade": {"id": "1"}, "serie": {"2020": "..", "2021": "38.9"}}]}]}]
        self.assertEqual(pobreza.por_local(d, "pobreza"), {"1": {"2021": 38.9}})
        self.assertRaises(RuntimeError, pobreza.por_local, d, "Gini")

    def test_mercado(self):
        self.assertEqual([mercado.degraus(n) for n in ("Ba1", "BB", "BBB-", "BB (low)", "BBB", "-")], [1, 2, 0, 3, -1, None])
        self.assertEqual(mercado.bolsa_b3({"results": [{"day": 5, "rateValue1": None, "rateValue2": "185.000,50"}]}, 2026), {"2026-02-05": 185000.5})
        t = "<tr><td>01-OUT-24</td><td>Moody&#x27;s</td><td>Ba1</td><td>Ba1</td><td>Elevação da nota</td></tr>"
        self.assertEqual(mercado.ler_notas(t)[0], {"data": "2024-10-01", "agencia": "Moody's", "nota": "Ba1", "acao": "Elevação da nota", "degraus": 1})

    def test_senado(self):
        voto = lambda t, s, n, k: {"codigoMateria": 7, "dataSessao": "2026-12-10", "sequencialSessao": k, "descricaoVotacao": t, "votos": [{"siglaVotoParlamentar": "Sim"}] * s + [{"siglaVotoParlamentar": "Não"}] * n + [{"siglaVotoParlamentar": "AP"}]}
        v = [voto("Votação nominal do Projeto de Lei nº 1, de 2026.", 47, 25, 1), voto("Votação nominal da Emenda nº 3, destacada.", 10, 60, 2), voto("Votação nominal do Requerimento nº 9.", 1, 1, 3)]
        self.assertEqual(senado.placares(v), {7: (47, 25)})
        p = {"id": 1, "codigoMateria": 7, "identificacao": "PLP 299/2026", "apelido": "Ajuste fiscal", "ementa": "Altera a Lei Complementar nº 200.", "siglaTipoDeliberacao": "APROVADA_NO_PLENARIO", "dataDeliberacao": "2026-12-10", "normaGerada": "Lei nº 5 de 15/12/2026"}
        a = senado.materia(p, {7: (47, 25)})
        self.assertEqual((a["tema"], a["placar"], a["situacao"]), ("Orçamento e gasto público", [47, 25], "Virou a Lei nº 5 de 15/12/2026"))
        self.assertIsNone(senado.materia(p | {"apelido": None, "ementa": "Denomina Rodovia Fulano o trecho da BR-116."}, {}))
        self.assertEqual(senado.prazo({"itensCalendario": [{"papelItem": "PRAZO_ESPERADO", "descricaoItem": "Deliberação da Medida Provisória", "fim": "2027-02-12", "prazoProrrogado": "Não"}]}), ("2027-02-12", False))

    def test_assembleias(self):
        m = lambda e: assembleias.montar(1, "2026-12-01", "Projeto de Lei 1/2026", e, None, "u")
        self.assertEqual(m("Altera a isenção do ICMS e do IPVA.")["tema"], "Tributos")
        self.assertEqual(m("Orça a Receita e fixa a Despesa do Estado para o exercício de 2027.")["tema"], "Orçamento e gasto público")
        comum.QUEDAS["fora.exemplo"] = comum.LIMITE_QUEDAS
        with self.assertRaisesRegex(RuntimeError, "fora do ar"):
            comum.baixar("https://fora.exemplo/x")
        self.assertEqual(assembleias.com_prazo(lambda k: time.sleep(5) if k == "lento" else k, ["lento", "ok"], 0.2), {"ok": "ok"})
        p = """(152 itens)<div onclick='onCardClick("/Legislativo/DetalhesProposicao?IdProposicao=9&tipo=X")' class='card-proposicao'><h3 style="a">DEP. JOSÉ DA SILVA</h3><span>PROJETO DE LEI ORDIN&#193;RIA N&#186; 7/2026, DE 03/12/2026</span><p>Altera a Lei do ICMS.</p></div>"""
        total, vistos, r = assembleias.ler_para(p)
        self.assertEqual((total, vistos, r[0]["data"], r[0]["titulo"], r[0]["autor"]), (152, 1, "2026-12-03", "Projeto de lei 7/2026", "José da Silva"))
        p = """<strong>82</strong> proposição(ões)<td>30/09/2026</td> <td> Projeto de Lei Ordinária nº 0040/26-GEA</td> <td>Poder Executivo</td><td>Estima a receita e fixa a despesa.</td><td> <a href="https://elegis.al.ap.leg.br/portal/proposicao/7" class="x">"""
        total, vistos, r = assembleias.ler_amapa(p, "1")
        self.assertEqual((total, vistos, r[0]["data"], r[0]["titulo"], r[0]["autor"]), (82, 1, "2026-09-30", "Projeto de lei 0040/26-GEA", "Poder Executivo"))
        t = "LEITURA DE MENSAGENS N.º:127/2026 - Autoria do Poder Executivo - Projeto de Lei oriundo da Mensagem n.º 9.622/2026 – Altera a Lei Orçamentária para o exercício de 2026.128/2026 - Autoria do Poder Executivo - Projeto de Lei oriundo da Mensagem n.º 9.623/2026 – Declara algo.LEITURA DE REQUERIMENTOS:Projeto de Lei n.º 1/2026"
        r = assembleias.ler_ceara(t, "2026-12-22", "431")
        self.assertEqual((len(r), r[0]["resumo"], r[0]["autor"], r[1]), (2, "Altera a Lei Orçamentária para o exercício de 2026.", "Poder Executivo", None))
        linha = '<tr valign="top"><td><a href="/scpro2327.nsf/a/b?OpenDocument">21/2026</a></td><td></td><td>ESTIMA A RECEITA E FIXA A DESPESA DO ESTADO. =&gt; 20260308378</td><td>09/30/2026</td><td>PODER EXECUTIVO</td></tr>'
        r = assembleias.ler_rio(linha + linha.replace("0308378", "0800018"), "2026-09-01")
        self.assertEqual([(k, d, p["titulo"], p["autor"]) for k, (d, p) in r.items()], [("20260308378", "2026-09-30", "Projeto de lei 8378/2026", "Poder Executivo")])
        p = {"tipoProjeto": "PROJETO DE LEI", "siglaTipoProjeto": "PL", "numero": "6187", "ano": "2026", "autor": "Governador do Estado\n", "ementa": "Estima as receitas e fixa as despesas do Orçamento Fiscal.", "situacao": "Aguardando sanção", "dataPublicacao": "2026-10-16"}
        self.assertEqual(assembleias.ler_minas([p | {"ementa": "Dá denominação à rodovia que especifica."}], "2026-09-01"), [None])
        r = assembleias.ler_minas([p, p | {"dataPublicacao": "2026-01-01"}], "2026-09-01")
        self.assertEqual([(x["titulo"], x["autor"], x["situacao"]) for x in r], [("Projeto de lei 6187/2026", "Governador do Estado", "Aguardando sanção")])
        self.assertIsNone(m("Diretrizes para a concessão de atendimento prioritário."))
        self.assertIsNone(m("Declara de utilidade pública a Associação dos Trabalhadores com isenção de imposto."))

    def test_receita(self):
        linha = "2026;Março;AC;1.000,50;;2;0;0;0;0;0;0"
        self.assertEqual(ler_receita("cab\n" + linha), {"AC": {"2026-03-01": 1002.5}})


class Novas(unittest.TestCase):
    def test_sinesp_le_planilha_e_soma(self):
        import io
        import zipfile
        import sinesp
        cel = lambda c, n, v: f'<c r="{c}{n}" t="inlineStr"><is><t>{v}</t></is></c>'
        cab = "".join(cel(c, 1, v) for c, v in zip("ABCDEF", ["uf", "municipio", "evento", "data_referencia", "total_vitima", "total"]))
        lin = lambda n, v: cel("A", n, "SP") + cel("B", n, "EMBU &amp; CIA") + cel("C", n, "Homicídio doloso") + f'<c r="D{n}" s="1" t="n"><v>46023</v></c><c r="E{n}" t="n"><v>{v}</v></c>'
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("xl/worksheets/sheet1.xml", f'<worksheet><sheetData><row r="1">{cab}</row><row r="2">{lin(2, 3)}</row><row r="3">{lin(3, 4)}</row></sheetData></worksheet>')
        r, c = sinesp.somar(b)
        self.assertEqual(r["Homicídio doloso"]["SP"]["2026-01"][0], 7)
        self.assertEqual(c, {("SP", "EMBU & CIA"): {"2026-01": 7.0}})

    def test_prefeituras_le_contas_e_escolhe_lote(self):
        import prefeituras as p
        c = lambda conta, v, col="Despesas Liquidadas": {"conta": conta, "coluna": col, "valor": v}
        itens = [c("06 - Segurança Pública", 9e6, "Despesas Empenhadas"), c("Despesas Exceto Intraorçamentárias", 100e6), c("06 - Segurança Pública", 5e6), c("06.181 - Policiamento", 3e6),
                 c("Despesas Intraorçamentárias", 2e6), c("06.182 - Defesa Civil", 1e6)]
        self.assertEqual(p.ler_dca(itens), [5, 100, 3, 0])
        self.assertIsNone(p.ler_dca([]))
        self.assertEqual(p.do_dia(["a", "b", "c", "d"], {"a": 1, "b": 1, "c": 1}, 1, 2), ["d", "c"])

    def test_social_le_tabela_do_tesouro(self):
        import social
        nomes = ["4.1.1 Benefícios Previdenciários - Urbano 3/", "4.1.2 Benefícios Previdenciários - Rural 3/", "4.3.01.1 Abono", "4.3.01.2 Seguro Desemprego", "4.3.01.2.1 d/q Seguro Defeso",
                 "4.3.05  Benefícios de Prestação Continuada da LOAS/RMV", "4.4.1.2 Bolsa Família e Auxílio Brasil", "4.4.2.8 Assistência Social", "4. DESPESA TOTAL 2/"]
        linhas = [{"A": "Discriminação", "B": "46266", "C": "46296"}] + [{"A": n, "B": "1.5", "C": str(i)} for i, n in enumerate(nomes)]
        r = social.ler_rtn(linhas)
        self.assertEqual(r["bolsa"], {"2026-09": 1.5, "2026-10": 6})
        with self.assertRaises(RuntimeError):
            social.ler_rtn(linhas[:-1])

    def test_commodities_uniao_europeia_nao_conta_duas_vezes(self):
        import commodities as c
        from datetime import date
        self.assertEqual([c.ano_base(date(2026, 12, 1), True), c.ano_base(date(2027, 3, 1), True), c.ano_base(date(2027, 8, 1), True), c.ano_base(date(2027, 3, 1), False)], [2025, 2025, 2026, 2026])
        x = lambda p, pais, a, v: {"Commodity_Description": p, "Market_Year": "2025", "Country_Name": pais, "Attribute_Description": a, "Value": str(v)}
        l = [x(v[0], "Brazil", "Production", 1000) for v in c.AGRO.values()] + [x("Corn", "European Union", "Production", 3000), x("Corn", "France", "Production", 2000), x("Corn", "Brazil", "FSI Consumption", 400)]
        r = c.ler_psd(l, date(2026, 12, 1))["milho"]
        self.assertEqual((r["mundo"][0], r["posto"][0], r["br"]["2025"][4]), (4, 2, .4))

    def test_commodities_comercio_usa_codigo_mais_longo(self):
        import commodities as c
        v = c.ler_comercio([{"subHeadingCode": k, "metricFOB": "2e6", "metricKG": "1e6"} for k in ("720293", "720241", "310420", "120190")])
        self.assertEqual((v["niobio"], v["potassio"], v["soja"], v["total"], v["aco"]), ([2, 1], [2, 1], [2, 1], [8, 4], [0, 0]))

    def test_programas_soma_sem_guardar_pessoas(self):
        import json
        import programas as p
        a = lambda uf, nis, resp, per, v: {"UF": uf, "NIS BENEFICIÁRIO": nis, "NIS RESPONSÁVEL": resp, "NOME BENEFICIÁRIO": "FULANO", "TIPO INCENTIVO": "Frequência", "PERÍODO INCENTIVO": per, "VALOR PARCELA": v}
        # responsável 7: dois irmãos em abril, um deles também com março atrasado
        r = p.somar_alunos([a("SP", "1", "", "Abril", "200,00"), a("SP", "1", "", "Março", "200,00"), a("SP", "", "7", "Abril", "200,00"), a("SP", "", "7", "Abril", "200,00"),
                            a("SP", "", "7", "Março", "200,00"), a("SP", "3", "", "Abril", "-1000,00"), a("AC", "", "8", "Abril", "225,00")])
        self.assertEqual({k: v[0] for k, v in r.items()}, {"SP": 3, "AC": 1})
        self.assertNotIn("FULANO", json.dumps(r))
        d = lambda c, v, x="0,00": {"Código Ação": c, "Valor Pago (R$)": v, "Valor Restos a Pagar Pagos (R$)": x}
        g = p.somar_despesas([d("20YR", "1000000,00", "500000,00"), d("20YS", "500000,00"), d("00XF", "3000000,00"), d("9999", "7000000,00")])
        self.assertEqual((g["farmacia"], g["moradia_credito"], g["moradia"]), (2.0, 3.0, 0.0))

    def test_programas_familias_do_gas(self):
        import programas as p
        self.assertEqual(p.ler_familias_gas("15.000.906 famílias beneficiárias no Brasil em dezembro de 2026 / 4.788 municípios"), {"mes": "2026-12", "familias": 15000906})
        self.assertIsNone(p.ler_familias_gas("cerca de 15 milhões de famílias"))

    def test_energia_guarda_quem_so_consome(self):
        import commodities as c
        l = [{"iso_code": i, "country": i, "year": "2024", "oil_production": "1163", "oil_consumption": "1163", "gas_production": "", "gas_consumption": "", "coal_production": "", "coal_consumption": ""} for i in list(dict.fromkeys(c.NOMES_EN.values()))[:20]]
        l[0] |= {"oil_production": ""}
        p = c.ler_energia(l)["petroleo"]["paises"][l[0]["iso_code"]]
        self.assertIsNone(p[0])
        self.assertGreater(p[1], 0)

    def test_portal_recusado_avisa_e_nao_grava_vazio(self):
        import time
        import urllib.error
        from unittest import mock
        import programas as p
        nega = mock.Mock(side_effect=urllib.error.HTTPError("u", 403, "x", {}, None))
        with mock.patch.object(p, "abrir", nega):
            r = {"pe_de_meia": {"2026-05": {"SP": [1, 1.0]}, "2026-06": {"SP": [1, 1.0]}}}
            with self.assertRaisesRegex(RuntimeError, "recusou"):
                p.portal(r, "pe_de_meia", time.time() + 60)
            self.assertEqual(len(r["pe_de_meia"]), 2)
            vazio = {}
            with self.assertRaises(RuntimeError):
                p.portal(vazio, "pe_de_meia", time.time() + 60)
            self.assertNotIn("pe_de_meia", vazio)

    def test_conab_vazia_mantem_a_anterior(self):
        from unittest import mock
        import commodities as c
        r = {"conab": {"Soja": [1]}}
        with mock.patch.object(c, "baixar", return_value="cabecalho\n"), self.assertRaises(RuntimeError):
            c.conab(r)
        self.assertEqual(r, {"conab": {"Soja": [1]}})

    def test_projecoes_contas(self):
        import projecoes as p
        self.assertEqual(p.n_mes(p.mes_n("2026-12") + 1), "2027-01")
        (a, b), r2 = p.regressao([[1], [2], [3], [4]], [3, 5, 7, 9])
        self.assertAlmostEqual(a, 1)
        self.assertAlmostEqual(b, 2)
        self.assertAlmostEqual(r2, 1)
        reta = [2 + 3 * i for i in range(30)]  # uma reta não tem sobe e desce
        self.assertTrue(all(abs(x - y) < 1e-6 for x, y in zip(p.tendencia_hp(reta, 1600), reta)))
        # dívida de 100, juro igual ao crescimento e conta zerada: não muda
        self.assertAlmostEqual(p.caminho(100, [(.05, .05, 0, 0)] * 4)[-1][0], 100)
        self.assertAlmostEqual(p.caminho(80, [(0, .1, 2, 0)])[0][0], 86)
        # em linha reta entre os fins de ano
        self.assertAlmostEqual(p.no_mes({"2027": 10, "2028": 4}, "2028-06", 12, "2027-06"), 7)
        self.assertAlmostEqual(p.no_mes({"2027": 10}, "2027-12", 12, "2026-12"), 10)
        self.assertEqual(p.doze({f"2025-{m:02d}": 1 for m in range(1, 13)}), {"2025-12": 12})

    def test_projecoes_sem_espiar_o_futuro(self):
        import projecoes as p
        import random
        r = random.Random(1)
        y = [10 + r.gauss(0, 1) for _ in range(60)]
        t = p.testar(y, 4, 4, True)
        y2 = y[:40] + [999] * 20  # mudar o futuro não pode mudar a previsão feita antes
        t2 = p.testar(y2, 4, 4, True)
        self.assertTrue(all(t[i][0] == t2[i][0] for i in t if i < 40))

    def test_projecoes_faixa_acerta_oito_em_dez(self):
        import projecoes as p
        import random
        r = random.Random(7)
        dentro = tot = 0
        for _ in range(60):
            v, s = 50.0, []
            for _ in range(100):
                v += .5 * (50 - v) + r.gauss(0, 2)
                s.append(v)
            x = p.projetar({p.n_mes(24002 + 3 * i): a for i, a in enumerate(s[:92])}, "T", p.n_mes(24002 + 3 * 95), taxa=True)
            tot += 1
            dentro += x["min"] <= s[95] <= x["max"]
        self.assertGreater(dentro / tot, .68)
        self.assertLess(dentro / tot, .94)

    def test_banco_mundial_tabela(self):
        import bancos as b
        cab = "1  Macro Poverty Outlook / October 2026\nRecent history and projections    2025    2026e   2027f\n"
        ln = [f"  {n} (x 2021)    -1.0     2.5    {i}.5" for i, n in enumerate(b.LINHAS)]
        ed, r = b.ler_mpo(cab + "\n".join(ln))
        self.assertEqual((ed, r["cresc"], r["pobreza"]["2027"]), ("202610", {"2025": -1.0, "2026": 2.5, "2027": .5}, 16.5))
        with self.assertRaises(RuntimeError):
            b.ler_mpo(cab + "\n".join(ln[1:]))  # falta uma linha
        with self.assertRaises(RuntimeError):
            b.ler_mpo(cab + "\n".join([ln[0].replace("2.5", "")] + ln[1:]))  # falta um ano

    def test_banco_mundial_guarda_oito_edicoes(self):
        import bancos as b
        r = {}
        for i in range(10):
            b.guardar_edicao(r, f"20{20 + i}10", {"a": i})
        self.assertEqual((len(r["edicoes"]), min(r["edicoes"])), (8, "202210"))

    def test_saldo_por_sexo(self):
        import genero
        pg = [["SALDO POR CARACTERÍSTICAS INDIVIDUAIS – BRASIL, JANEIRO A OUTUBRO /2026*", "Saldo por Sexo", "500.000 Superior Incompleto 36.261", "+ 576.467 + 687.468 400.000 304.028"]]
        self.assertEqual(genero.saldo_sexo(pg, r"JANEIRO\s+A\s+", 1263935), [576467, 687468])
        self.assertIsNone(genero.saldo_sexo(pg, r"JANEIRO\s+A\s+", 900000))  # não soma o total: recusa
        self.assertEqual(genero.saldo_sexo([["Saldo por Sexo SEM AJUSTES", "-20.000 -8.074", "-24.586 27.857"]], "SEM AJUSTES", 3271), [-24586, 27857])

    def test_pares_homens_mulheres(self):
        import genero
        x = lambda c, v: {"classificacoes": [{"id": "2", "categoria": {c: ""}}], "series": [{"localidade": {"id": "1"}, "serie": v}]}
        d = [{"id": "9", "resultados": [x("5", {"202601": "3", "202602": "..."}), x("4", {"202601": "4", "202602": "5"})]}]
        self.assertEqual(genero.pares(d), {9: {"202601": [4, 3]}})

    def test_empresas_quadro_e_porte(self):
        import empresas
        aba = [{"A": "nome", "B": "Empresas Abertas", "D": "Estado", "E": "Empresas Abertas"}, {"A": "Abaeté - MG", "B": "48", "D": "Acre - AC", "E": "969"}, {"A": "Abaíra - BA", "B": "4"}]
        self.assertEqual(empresas.quadro(aba, "Estado"), [{"Estado": "Acre - AC", "Empresas Abertas": "969"}])
        self.assertEqual(len(empresas.quadro(aba, "nome")), 2)
        self.assertEqual([empresas.tamanho(x) for x in (0, 5, 10, 30, 50, 100, 250, 500)], ["Micro"] * 2 + ["Pequena"] * 2 + ["Média"] * 2 + ["Grande"] * 2)

    def test_programas_casas_sem_canceladas(self):
        import programas as p
        f = [{"num_ano_financiamento": "2025", "qtd_uh_financiadas": "1.200", "vlr_financiamento": "2.000.000,5", "vlr_subsidio": "500.000", "txt_uf": "SP"}]
        o = lambda s, n: {"dt_assinatura": "05/08/2025", "txt_situacao_empreendimento": s, "qtd_uh": n, "qtd_uh_entregues": "0", "val_contratado_total": "1.000.000", "txt_sigla_uf": "SP"}
        r = p.somar_casas(f, [o("Não Concluído", "300"), o("Distratado/Cancelado", "50")])
        self.assertEqual((r["fgts"]["2025"], r["ogu"]["2025"][0], r["ufs"]["SP"]["2025"]), ([1200, 2.0, .5], 300, [1200, 300]))

    def test_seguranca_tira_peso_digitado_errado(self):
        import seguranca as s
        m = {"2026": {"cocaina": {"GO": [100, 498776], "SP": [8000, 6000]}}}
        self.assertEqual(s.limpar_erros(m, "cocaina"), [["cocaina", "GO", "2026-02", 498776]])
        self.assertEqual(m["2026"]["cocaina"]["GO"], [100, 0])
        self.assertEqual(s.limpar_erros(m, "cocaina"), [])

    def test_presos_separa_domiciliar(self):
        import seguranca as s
        c = "UF;Tipo de Recolhimento;1.3 Capacidade do estabelecimento | Masculino | Total;1.3 Capacidade do estabelecimento | Feminino | Total;4.1 População prisional | Presos provisórios (sem condenação) | Total;4.1 População prisional | Total\n"
        self.assertEqual(s.somar_presos(c + "AC;Cela física;10;5;4;20\nAC;Domiciliar sem monitoramento eletrônico;0;0;0;7\n"), {"AC": [20, 15, 4, 7]})

    def test_energia_soma_por_mes(self):
        import ramos
        c = "id_subsistema;din_instante;val_gerhidraulica;val_gertermica;val_gereolica;val_gersolar\n"
        d, fim = ramos.somar_ons("\ufeff" + c + "SIN;2026-01-01 00:00:00;1000;500;;0\nSIN;2026-01-31 23:00:00;1000;500;200;0\n")
        self.assertEqual(d["SIN"]["2026-01"], {"agua": 2.0, "termica": 1.0, "vento": .2, "sol": 0})
        self.assertEqual(fim, "2026-01-31")

    def test_anp_ignora_meses_vazios(self):
        import ramos
        c = "ANO;MÊS;UNIDADE DA FEDERAÇÃO;PRODUTO;VENDAS\n"
        t = c + "".join(f"{a};{m};GOIAS;GLP;1.000,5\n" for a in (2025, 2026) for m in ("JAN", "FEV")) + "2025;MAR;GOIAS;GLP;10\n2026;MAR;GOIAS;GLP;0\n"
        g = ramos.grupo(t, "VENDAS", {"GLP": "Gás"})
        self.assertEqual(g["ate"], "2026-02")
        self.assertEqual(g["itens"]["Gás"]["ano"], [2001.0, 2001.0])
        self.assertEqual(list(g["itens"]["Gás"]["ufs"]), ["Goiás"])
        self.assertEqual(g["itens"]["Gás"]["anual"], {"2025": 2011.0})

    def test_municipios_casa_nomes(self):
        import municipios as m
        ids = {m.chave("Paraty - RJ"): "1", m.chave("Mogi Mirim - SP"): "2"}
        self.assertEqual(m.casar({"Parati - RJ": 5, "Mogi-Mirim - SP": 7, "Exterior - EX": 9}, ids), ({"1": 5, "2": 7}, {"Exterior - EX": 9}))

    def test_fechamento_le_a_cotacao_de_venda(self):
        import moeda
        r = moeda.ler_fechamento("28/12/2026;220;A;USD;5,66850000;5,66910000;1;1\n28/12/2026;999;A;XXX;1;1;1;1\n28/12/2026;470;A;JPY;0,0348;0,03488;162;163\n")
        self.assertEqual(r, {"USD": 5.6691, "JPY": 0.03488})

    def test_chegadas_le_o_formato_novo_e_o_antigo(self):
        import turismo
        novo = "Via_de_acesso;UF;nome_pais_correto;mes;ano;Chegadas\r\nAérea;São Paulo;China;Março;2026;1.234\r\nAérea;Bahia;Chile;janeiro;2026;0\r\n"
        velho = "Continente;cod continente;País;cod pais;UF;cod uf;Via;cod via;ano;Mês;cod mes;Chegadas\nÁsia;1;China;2;Bahia;3;Marítima;4;1995;dezembro;12;7\n"
        self.assertEqual(turismo.ler_chegadas(novo), [(3, "China", "São Paulo", "Aérea", 1234)])
        self.assertEqual(turismo.ler_chegadas(velho), [(12, "China", "Bahia", "Marítima", 7)])
        self.assertEqual(turismo.somar([(1, "A", "x", "y", 5), (3, "A", "x", "y", 2), (12, "A", "x", "y", 9)], 1, 3), {"A": 7})

    def test_voos_soma_so_embarques_para_fora_e_ignora_mes_incompleto(self):
        import brasileiros_fora as b
        l = lambda ano, mes, de, para, cidade, n: ";".join(["X", "X", "B", ano, mes, "", "", "", "", de, "", "", cidade, "", "", para, "", "INTERNACIONAL", "R", n, "1"])
        d = b.somar_voos("\n".join([l("2025", "1", "BRASIL", "QATAR", "DOHA", "99"), l("2025", "2", "BRASIL", "QATAR", "DOHA", "99"), l("2026", "1", "BRASIL", "ESTADOS UNIDOS DA AMÉRICA", "NEW YORK, NEW YORK", "9"),
                                    l("2026", "2", "BRASIL", "QATAR", "DOHA", "9"), l("2026", "1", "QATAR", "BRASIL", "GUARULHOS", "50")]))
        self.assertEqual(d["2026"]["paises"]["Estados Unidos"][0], 10)
        self.assertEqual(list(d["2026"]["cidades"]), ["Nova York (Estados Unidos)", "Doha (Catar)"])
        self.assertEqual(sum(d["2026"]["meses"].values()), 20)
        self.assertEqual(b.ultimo_mes(d), ("2026", 1))

    def test_brics_tem_onze_membros_e_dez_parceiros(self):
        import brics
        self.assertEqual((len(brics.MEMBROS), len(brics.PARCEIROS), len(brics.TODOS)), (11, 10, 21))

    def test_arrecadacao_separa_tributo_petroleo_estatal_e_emprestimo(self):
        import arrecadacao as a
        c, o = "Receitas Correntes", "Impostos, Taxas e Contribuições de Melhoria"
        self.assertEqual(a.classe(c, o, "Impostos", "IRPJ-LIQUIDA DE INCENTIVOS-PRINC."), ("tributos", "Imposto de renda das empresas"))
        self.assertEqual(a.classe(c, o, "Taxas", "TAXA DE CONTROLE E FISCALIZACAO AMBIENTAL"), ("tributos", "Taxas"))
        self.assertEqual(a.classe(c, "Receita Industrial", "Receita da indústria extrativa mineral", "COM.PETRO,GAS NAT.E OUTROS-CONTR.PART.-PRINC.")[0], "natureza")
        self.assertEqual(a.classe(c, "Receita Industrial", "Receita da indústria extrativa mineral", "RECEITA INDUSTRIAL-PRINCIPAL")[0], "servicos")
        self.assertEqual(a.classe(c, "Receita Patrimonial", "Valores Mobiliários", "DIVIDENDOS-UNIAO-PRINC.")[0], "estatais")
        self.assertEqual(a.classe("Receitas de Capital", "Operações de Crédito", "x", "TIT.RESP.TN-REFIN"), ("divida", "Troca de dívida antiga por nova"))
        self.assertIsNone(a.classe("Receitas Correntes - intra-orçamentárias", "Contribuições", "x", "PATRONAL"))

    def test_arrecadacao_classifica_os_orgaos(self):
        import arrecadacao as a
        for nome, tipo in (("Agência Nacional de Mineração", "agencias"), ("Fundo Nacional de Desenvolvimento da Educação", "autarquias"), ("Fundo Aeronáutico", "fundos"), ("Instituto Federal do Acre", "ensino"),
                           ("Instituto Nacional do Seguro Social", "previdencia"), ("Comissão de Valores Mobiliários", "autarquias"), ("Ministério da Saúde", "ministerios")):
            self.assertEqual(a.tipo_orgao(nome), tipo, nome)
        self.assertEqual(a.nome_orgao("AUTORIDADE NACIONAL DE SEGURANCA NUCLEAR"), "Autoridade Nacional de Segurança Nuclear")

    def test_arrecadacao_do_estado_so_vale_se_a_soma_fecha(self):
        import arrecadacao as a
        l = lambda conta, v: {"coluna": "TOTAL (ÚLTIMOS 12 MESES)", "conta": conta, "valor": v}
        itens = [l("RECEITAS CORRENTES (I)", 100e6), l("ICMS", 60e6), l("Transferências Correntes", 40e6), l("Cota-Parte do FPE", 30e6)]
        r = a.ler_estado(itens)
        self.assertEqual((r["ICMS"], r["Repasses"], r["FPE"]), (60, 40, 30))
        self.assertIsNone(a.ler_estado(itens[:2]))

    def test_arrecadacao_sem_ipca_do_mes_usa_o_ultimo_mes_com_ipca(self):
        import io, urllib.error
        import arrecadacao as a
        from unittest import mock
        ipca = [[f"{y}-{m:02d}-01", .4] for y in (2025, 2026) for m in range(1, 13) if (y, m) < (2026, 12)]
        linha = lambda y: {"DATA LANÇAMENTO": f"15/01/{y}", "CATEGORIA ECONÔMICA": "Receitas Correntes", "ORIGEM RECEITA": "Impostos, Taxas e Contribuições de Melhoria", "ESPÉCIE RECEITA": "Impostos", "DETALHAMENTO": "IRPJ",
                           "VALOR REALIZADO": "900.000.000.000,00", "NOME ÓRGÃO": "Receita Federal do Brasil"}

        def baixa(url, codigo=404):
            if "2027" in url:
                raise urllib.error.HTTPError(url, codigo, "x", {}, None)
            return url.encode()
        with mock.patch.object(a, "agora", lambda: datetime(2027, 1, 4)), mock.patch.object(a, "linhas_zip", lambda f: [linha(f.read().decode()[-17:-13])]):
            with mock.patch.object(a, "bytes_de", baixa):
                r = {}
                a.uniao(r, ipca)
                self.assertEqual((r["uniao"]["ano"], r["uniao"]["meses"]), (2026, 11))
            with mock.patch.object(a, "bytes_de", lambda u: baixa(u, 500)):
                r = {"uniao": "guardado"}
                self.assertRaises(urllib.error.HTTPError, a.uniao, r, ipca)
                self.assertEqual(r["uniao"], "guardado")

    def test_orcamento_separa_presidencia_divida_trocada_e_repasse_interno(self):
        import orcamento as o
        l = lambda org, el, v, mod="90", grupo="3", ug="SECRETARIA DE ADMINISTRACAO/PR", emenda="": {"Código Órgão Superior": org, "Nome Órgão Superior": "x", "Código Elemento de Despesa": el, "Código Modalidade da Despesa": mod, "Código Grupo de Despesa": grupo,
            "Nome Unidade Gestora": ug, "Código Ação": "20TP", "Nome Ação": "ATIVOS CIVIS DA UNIAO", "Código Autor Emenda": emenda, "Valor Pago (R$)": v, "Valor Restos a Pagar Pagos (R$)": "1,00"}
        s = o.soma_vazia()
        o.somar_mes([l("20000", "11", "9,00"), l("20000", "66", "99,00", grupo="5"), l("25000", "76", "999,00"), l("36000", "13", "49,00", mod="91"), l("36000", "41", "4,00", emenda="2026")], s)
        self.assertEqual((s["total"][""], s["refin"][""], s["intra"][""], s["emenda"][""]), (115, 1000, 50, 5))
        self.assertEqual(sum(s["pres_parte"].values()), 10)
        self.assertEqual(sum(s["pres_fundo"].values()), 100)

    def test_orcamento_escreve_o_nome_da_acao_com_acento(self):
        from orcamento import nome_acao as n
        self.assertEqual(n("x", "SUBVENCAO ECONOMICA A PRODUCAO E A IMPORTACAO DE OLEO DIESEL (LEI N. 1"), "Subvenção econômica à produção e à importação de óleo diesel")
        self.assertEqual(n("x", "FINANCIAMENTO A PESSOAS FISICAS E JURIDICAS"), "Financiamento a pessoas físicas e jurídicas")
        self.assertEqual(n("8442", "QUALQUER"), "Bolsa Família")

    def test_cartao_e_viagens_so_guardam_totais(self):
        import orcamento as o
        c = o.somar_cartao([{"VALOR TRANSAÇÃO": "1.000,00", "CÓDIGO ÓRGÃO SUPERIOR": "20000", "TRANSAÇÃO": "Informações protegidas por sigilo", "NOME FAVORECIDO": "Sigiloso", "NOME PORTADOR": "Sigiloso"},
                            {"VALOR TRANSAÇÃO": "500,00", "CÓDIGO ÓRGÃO SUPERIOR": "20000", "TRANSAÇÃO": "COMPRA", "NOME FAVORECIDO": "LOJA", "NOME PORTADOR": "FULANO"}])
        self.assertEqual(c, {"20000": [1.5, 1.0]})
        v = lambda mes, s="Realizada": {"Período - Data de início": f"01/{mes}/2026", "Situação": s, "Código do órgão superior": "20000", "Valor diárias": "10,00", "Valor passagens": "5,00", "Valor outros gastos": "1,00", "Valor devolução": "2,00"}
        self.assertEqual(o.somar_viagens([v("01"), v("12"), v("02", "Não realizada")], 11)["20000"], [1, 10, 4])

    def test_poderes_separa_custo_do_orgao_do_dinheiro_que_passa(self):
        import poderes as p
        l = lambda o, nd, v, f="02", c="622130400": {"poder_orgao": o, "natureza_despesa": nd, "valor": v, "funcao": f, "conta_contabil": c}
        s = p.somar([l("30301", "31901100", 10), l("30301", "33903900", 5, c="631400000"), l("30301", "31911300", 99), l("30301", "33909100", 700, "28"), l("30360", "33504300", 40, "28"), l("10101", "31901100", 999), l("30301", "31901100", 88, c="622130100")])
        self.assertEqual(dict(s["orgao"]), {"30301": 15})
        self.assertEqual(sum(s["tipo"].values()), 15)
        self.assertEqual(s["passa"], {"Precatórios e outras dívidas do governo decididas pela Justiça": 700, "Fundos dos partidos e das campanhas": 40})
        self.assertEqual((p.ORGAOS["30387"][1], p.ORGAOS["30354"][1], p.ORGAOS["30316"][1]), ("TRE-TO", "TRT da 24ª Região (MS)", "TRF da 6ª Região (MG)"))

    def test_cota_dos_deputados_usa_o_sinal_do_documento(self):
        import poderes as p
        l = lambda t, doc, liq, mes="1", d="1": {"txtDescricao": t, "vlrDocumento": doc, "vlrLiquido": liq, "numMes": mes, "nuDeputadoId": d}
        c, n = p.somar_camara([l("COMBUSTÍVEIS E LUBRIFICANTES.", "250.0", "-250.0"), l("PASSAGEM AÉREA - SIGEPA", "300", "300", d="2"), l("PASSAGEM AÉREA - SIGEPA", "-100", "-100", d="2"), l("TELEFONIA", "9", "-9", mes="10")], 9)
        self.assertEqual((dict(c), n), ({"Combustível": 250, "Passagens": 200}, 2))

    def test_noticias_so_30_dias_sem_repetir_e_so_do_site_da_fonte(self):
        import noticias as n
        hoje = datetime(2026, 12, 30, 12, tzinfo=n.BRT)
        x = lambda t, d, u="https://www.camara.leg.br/", f="Câmara dos Deputados": {"titulo": t, "url": u + t, "data": d, "fonte": f, "tema": "x"}
        l = n.juntar([x("velha", "2026-11-29T10:00-03:00"), x("limite", "2026-11-30T01:00-03:00")], [x("nova", "2026-12-30T09:00-03:00"), x("NOVA", "2026-12-29T09:00-03:00"), x("outro site", "2026-12-29T09:00-03:00", "https://exemplo.com/"),
                      x("fonte retirada", "2026-12-29T09:00-03:00", f="Outra")], hoje)
        self.assertEqual([i["titulo"] for i in l], ["nova", "limite"])

    def test_noticias_le_rss_atom_e_escolhe_o_assunto(self):
        import noticias as n
        a = n.rss('\ufeff<feed xmlns="http://www.w3.org/2005/Atom"><entry><title type="text">A &amp;amp; B </title><updated>2026-12-30T08:33:04-03:00</updated><link rel="alternate" href="https://x/1"/></entry></feed>')
        b = n.rss("<rss><channel><item><title>T</title><link>https://x/2</link><pubDate>Mon, 28 Dec 2026 22:01:00 GMT</pubDate></item></channel></rss>")
        self.assertEqual((a[0][:2], a[0][2].day, b[0][2].hour), (("A & B", "https://x/1"), 30, 19))
        self.assertRaises(RuntimeError, n.rss, '<!DOCTYPE x [<!ENTITY a "b">]><rss/>')
        self.assertEqual([n.tema(t) for t in ("Copom mantém juros básicos", "Desemprego cai para 5%", "Dólar cai", "Caixa paga Bolsa Família", "Mapa das calçadas")], ["Juros, bancos e Pix", "Emprego e renda", "Bolsa e dólar", "Emprego e renda", None])


class Ciencia(unittest.TestCase):
    def linha(self, **k):
        return {"Código Ação": "2000", "Nome Ação": "ADMINISTRACAO DA UNIDADE", "Nome Unidade Gestora": "X", "Código Órgão Subordinado": "24000", "Nome Órgão Subordinado": "MCTI", "Ano e mês do lançamento": "2026/03", "Código Função": "19",
                "Código Grupo de Despesa": "3", "Código Elemento de Despesa": "39", "Código Modalidade da Despesa": "90", "Valor Pago (R$)": "1.000,00", "Valor Restos a Pagar Pagos (R$)": "500,00"} | {k_.replace("_", " "): v for k_, v in k.items()}

    def test_espacial(self):
        import ciencia
        e = lambda **k: ciencia.espacial(self.linha(**k))
        inpe = {"Nome_Unidade_Gestora": "INSTITUTO NACIONAL DE PESQ. ESPACIAIS-INPE"}
        self.assertIsNone(e())
        self.assertEqual(e(**inpe, Código_Ação="20I4"), ("Inpe", "Lançamento do satélite Amazônia-1B"))
        self.assertNotIn("Amazônia", e(**inpe, Código_Ação="20I4", **{"Ano e mês do lançamento": "2024/03"})[1])
        self.assertIsNone(e(Código_Ação="2913", Nome_Ação="INVESTIGACAO DE ACIDENTES AERONAUTICOS E ESPACIAIS"))
        self.assertIsNone(e(Código_Ação="00P8", Nome_Ação="PARTICIPACAO NO CAPITAL"))
        self.assertEqual(e(Código_Órgão_Subordinado="20402")[1], "Salários, aposentadorias e funcionamento")

    def test_emprestimo_e_repasse_interno_fora_do_gasto(self):
        import ciencia
        s = ciencia.somar([self.linha(), self.linha(Código_Grupo_de_Despesa="5", Código_Elemento_de_Despesa="66"), self.linha(Código_Modalidade_da_Despesa="91"), self.linha(Código_Função="12")])
        self.assertEqual((sum(s["orgao"].values()), sum(s["emprestimo"].values())), (1500, 1500))


class Vida(unittest.TestCase):
    def test_cesta(self):
        import vida
        nomes = list(vida.CAPITAIS)
        linha = lambda c, v: "<tr>" + "".join(f"<td>{x}</td>" for x in [c, *v]) + "</tr>"
        t = linha("", nomes + ["Macaé"]) + linha("10-2026", ["1.018,49"] * 27 + ["-"]) + linha("11-2026", ["-"] + ["700,10"] * 26 + ["-"])
        c = vida.cesta(t)
        self.assertEqual((len(c), c["SP"]), (27, {"2026-10": 1018.49, "2026-11": 700.1}))
        self.assertEqual(c[vida.CAPITAIS[nomes[0]]], {"2026-10": 1018.49})
        with self.assertRaises(RuntimeError):
            vida.cesta("<table></table>")

    def test_necessario(self):
        import vida
        meses = lambda a: f"<b>{a}</b>" + "".join(f"<td>{m}</td><td>R$ 1.621,00</td><td>R$ {i + 1}.556,34</td>" for i, m in enumerate(vida.MESES))
        v = vida.necessario("<th>Salário mínimo necessário</th>" + "".join(meses(a) for a in range(2026, 2014, -1)))
        self.assertEqual((v["2026-11"], v["2016-01"], "2015-12" in v), (11556.34, 1556.34, False))

    def test_esperanca_sem_projecao(self):
        import vida
        l = [{"A": a, "C": "SP", "U": "77.219"} for a in ("2025", "2026")] + [{"A": "2025", "C": "SUL", "U": "70"}]
        self.assertEqual(vida.esperanca(l, 2025), {"SP": {"2025": 77.22}})


class Idh(unittest.TestCase):
    def test_arquivo_mais_novo(self):
        import idh
        u = "https://hdr.undp.org/sites/default/files/20{0}_HDR/HDR{0}_Composite_indices_complete_time_series.csv"
        self.assertEqual(idh.arquivo(f'<a href="{u.format(25)}"><a href="{u.format(26)}">'), u.format(26))
        with self.assertRaises(RuntimeError):
            idh.arquivo("<a>nada</a>")

    def test_posicao_e_ano(self):
        import idh
        cab = "iso3,country,hdi_2024,hdi_2025,hdi_rank_2025,le_2025,eys_2025,mys_2025,gnipc_2025,ihdi_2025\n"
        t = cab + "BRA,Brazil,0.79,0.8,2,76.2,16,8.7,19226.03,\n" + "ZZK.WORLD,World,0.7,0.76,,73,13,9,21000,0.6\n"
        t += "".join(f"X{i:03d},P,0.5,{0.9 if i == 0 else 0.8 if i == 1 else 0.5},,,,,,\n" for i in range(180))
        r = idh.ler_csv(t, ["BRA"])
        self.assertEqual((r["ano"], r["total"], r["paises"]["BRA"]["pos"], r["paises"]["BRA"]["desigual"]), (2025, 181, 2, None))
        with self.assertRaises(RuntimeError):
            idh.ler_csv(t, ["BRA", "CHN"])


class Dieta(unittest.TestCase):
    def test_ler_series(self):
        import dieta
        x = lambda s, p, a, v: {"variable": [{"concept": "Country", "id": p}, {"concept": "Time", "id": "YR" + a}, {"concept": "Series", "id": s}], "value": v}
        r = dieta.ler_series([x("CoHD_PPP", "BRA", "2025", 4.89), x("CoHD_PPP", "WLD", "2025", 4.7), x("CoHD_PPP", "VEN", "2025", None)])
        self.assertEqual(r["ppc"], {"BRA": {"2025": 4.89}, "MUNDO": {"2025": 4.7}})
        with self.assertRaises(RuntimeError):
            dieta.conferir(r)


class CodigosDoMdic(unittest.TestCase):
    def test_codigo_mantem_o_zero(self):
        import brics
        antes = brics.baixar_json
        brics.baixar_json = lambda *a, **k: {"data": {"list": [{"id": "063", "text": "Argentina"}]}}
        try:
            self.assertEqual(brics.codigos(), {"Argentina": "063"})
        finally:
            brics.baixar_json = antes


class SalarioDosPaises(unittest.TestCase):
    def test_descarta_valor_dividido_por_12(self):
        import salario
        p, a = salario.limpar({"LCU": {"2022": 425.0, "2023": 450.0, "2024": 39.167}, "PPP": {"2023": 985.9, "2024": 87.0}})
        self.assertEqual((a, p["PPP"], p["LCU"]), ("2024", {"2023": 985.9}, {"2022": 425.0, "2023": 450.0}))
        self.assertIsNone(salario.limpar({"LCU": {"2023": 100.0, "2024": 90.0}})[1])

    def test_ler_e_faltar(self):
        import salario
        t = "\ufeffref_area,classif1,time,obs_value\nBRA,CUR_TYPE_PPP,2024,559.3\nBRA,CUR_TYPE_USD,2024,\n"
        self.assertEqual(salario.ler_csv(t), {"BRA": {"PPP": {"2024": 559.3}}})
        with self.assertRaises(RuntimeError):
            salario.resumir(salario.ler_csv(t))


class TesteReforma(unittest.TestCase):
    def test_etapas_sem_buraco_e_comeco_certo(self):
        import datetime, pathlib, re
        js = (pathlib.Path(__file__).resolve().parent.parent / "assets/reforma.js").read_text(encoding="utf-8")
        e = re.findall(r'^  \["(\d{4}-\d\d-\d\d)", "([\d-]+)", "', js, re.M)
        self.assertEqual(len(e), 5)
        for (_, fim), (ini, _) in zip(e, e[1:]):
            self.assertEqual(datetime.date.fromisoformat(fim) + datetime.timedelta(1), datetime.date.fromisoformat(ini))
        self.assertEqual(e[2][0], re.search(r'REF_INICIO = "([\d-]+)"', js).group(1))


class TesteHoraDeColetar(unittest.TestCase):
    def test_uma_coleta_por_horario(self):
        import datetime, precisa
        d = datetime.datetime.fromisoformat
        for ultima, agora, certo in (
            ("2026-12-30T22:58-03:00", "2026-12-31T04:50-03:00", False),  # madrugada: a da noite ainda vale
            ("2026-12-30T22:58-03:00", "2026-12-31T05:11-03:00", True),
            ("2026-12-31T05:12-03:00", "2026-12-31T08:41-03:00", False),
            ("2026-12-31T05:12-03:00", "2026-12-31T15:11+00:00", True),   # 12h11 em Brasília
            ("2026-12-31T12:12-03:00", "2026-12-31T21:41+00:00", True),   # 18h41
            ("2026-12-31T18:45-03:00", "2027-01-01T02:41+00:00", False),
            ("2026-12-29T18:45-03:00", "2026-12-31T01:00-03:00", True),   # perdeu um dia inteiro
            (None, "2026-12-31T01:00-03:00", True), ("quebrado", "2026-12-31T01:00-03:00", True)):
            self.assertEqual(precisa.precisa(ultima, d(agora)), certo, (ultima, agora))


class TesteDivida(unittest.TestCase):
    def abas(self, mes="Nov/26", soma=100):
        ms = [f"{m}/{a}" for a in ("25", "26") for m in "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()][:23]
        ms[-1] = mes
        cab = {f"C{i}": m for i, m in enumerate(ms)}
        deit = lambda *l: [cab] + [{"A": n} | {f"C{i}": str(v) for i in range(23)} for n, v in l]
        pe = lambda nomes, vals: [{"A": "Mês"} | {f"K{i}": n for i, n in enumerate([*nomes, "Total"])}, {"A": "46327"} | {f"K{i}": str(v) for i, v in enumerate(vals)}]
        d = list(divida.DONOS)
        d[0] += " 1"
        return {"2.1": deit(("DPF EM PODER DO PÚBLICO", 100), ("DPFe ¹", 4)), "2.4": pe(divida.TIPOS, [20, 24, soma - 48, 4, 0, 100]), "2.7": pe(d, [30, 20, 20, 10, 3, 3, 4, 10, 100]),
                "3.1": pe(["Até 12 meses"], [20, 100]), "3.7": deit(("DPF", 4)), "4.2": deit(("DPF", 12.9)), "2.9": deit(("I.1 - Emissão/Resgate Líquido", 1000), ("I.2 - Juros  Apropriados", 9000))}

    def test_le_a_planilha(self):
        r = divida.ler_rmd(self.abas())
        self.assertEqual((r["mes"], r["estoque"]["2026-11"], r["externa"]["2026-11"]), ("2026-11", 100, 4))
        self.assertEqual(r["donos"]["2026-11"]["bancos"], 30)
        self.assertEqual(r["fatores"]["2026"], [99, 11, 11])

    def test_recusa_planilha_que_nao_fecha(self):
        for a in (self.abas(soma=80), self.abas(mes="Dez/26")):
            with self.assertRaises(RuntimeError):
                divida.ler_rmd(a)


class TesteEstrutura(unittest.TestCase):
    def test_le_o_decreto(self):
        t = "O PRESIDENTE resolve: E X O N E R A R x. EXONERAR ANA DE SOUZA do cargo de Ministra de Estado da Saúde. NOMEAR JOSÉ D'ÁVILA, para exercer, interinamente, o cargo de Ministro de Estado Chefe da Casa Civil da Presidência da República, sem prejuízo das atribuições. DESIGNAR RUI LIMA, para substituir o Ministro de Estado da Fazenda. NOMEAR LIA REIS, para exercer o cargo de Assessora do Ministro de Estado da Defesa."
        self.assertEqual(estrutura.ler_decreto(t), [["E", "ANA DE SOUZA", "Ministério da Saúde", False], ["N", "JOSÉ D'ÁVILA", "Casa Civil", True]])

    def refaz(self, *atos, hoje="2027-02-01"):
        return estrutura.refazer([[d, op, n, p, i, "x"] for d, op, n, p, i in atos], hoje)

    def test_separa_troca_de_saida_curta_e_de_interino(self):
        S = "Ministério da Saúde"
        c, _, t, v = self.refaz(("2023-01-01", "N", "ANA LIMA", S, False), ("2023-02-01", "E", "ANA LIMA", S, False), ("2023-02-03", "N", "ANA LIMA", S, False),
                                ("2024-05-01", "E", "ANA LIMA", S, False), ("2024-05-01", "N", "RUI SÁ", S, True), ("2024-06-01", "N", "IVO REIS", S, False))
        self.assertEqual([(x["data"], x["sai"], x["entra"]) for x in t], [("2024-06-01", "ANA LIMA", "IVO REIS")])
        self.assertEqual((len(v), c["saude"]["nome"], c["saude"]["desde"]), (1, "IVO REIS", "2024-06-01"))

    def test_posse_do_novo_governo_nao_conta_como_troca(self):
        c, _, t, _ = self.refaz(("2026-01-13", "N", "ANA LIMA", "Ministério da Justiça e Segurança Pública", False), ("2027-01-05", "E", "ANA LIMA", "Ministério da Justiça e Segurança Pública", False),
                                ("2027-01-05", "N", "RUI SÁ", "Ministério da Justiça", False))
        self.assertEqual((t, c["justica"]["nome"], c["justica"]["pasta"]), ([], "RUI SÁ", "Ministério da Justiça"))

    def test_supremo_entra_e_sai(self):
        _, s, t, _ = self.refaz(("2027-01-20", "E", "LUIZ FUX", "Supremo Tribunal Federal", False), ("2027-01-25", "N", "ANA LIMA", "Supremo Tribunal Federal", False))
        self.assertNotIn("LUIZ FUX", [m["nome"] for m in s])
        self.assertEqual((s[-1]["nome"], t[-1]["stf"]), ("ANA LIMA", True))

    def test_reconhece_o_anunciado_so_na_pasta_dele(self):
        l = {"pessoas": {}, "anunciados": [["Jorge Viana", "Q1", "Ministério do Meio Ambiente"]]}
        self.assertEqual(estrutura.identificar("JORGE NEY VIANA MACEDO", "Ministério do Meio Ambiente", l), ["Jorge Viana", "Q1"])
        self.assertIsNone(estrutura.identificar("JORGE NEY VIANA MACEDO", "Ministério da Pesca", l))



class TesteReligiao(unittest.TestCase):
    def test_tira_as_criancas_e_soma_as_partes(self):
        v = [(("0", "0"), "1", 2000, 100), (("0", "1140"), "1", 2000, 10), (("0", "1141"), "1", 2000, 10), (("7", "0"), "1", 2000, 20), (("8", "0"), "1", 2000, 5), (("7", "1140"), "1", 2000, 3)]
        self.assertEqual(religiao.dez_ou_mais(v, 2000, {"7": "evangelica", "8": "evangelica"}), {"total": 80, "evangelica": 22})

    def test_grupo_ausente_nao_vira_zero(self):
        v = [(("0", "0"), "1", 2000, 100), (("7", "0"), "1", 2000, None)]
        self.assertRaises(RuntimeError, religiao.dez_ou_mais, v, 2000, {"7": "evangelica"})
        self.assertRaises(RuntimeError, religiao.confere, {"catolica": 60, "evangelica": None, "sem": 10}, 100, "x")

    def test_grupos_somam_o_total(self):
        religiao.confere({"catolica": 60000, "evangelica": 30000, "sem": 9990}, 100000, "x")
        self.assertRaises(RuntimeError, religiao.confere, {"catolica": 60000, "evangelica": 30000, "sem": 5000}, 100000, "x")


if __name__ == "__main__":
    unittest.main()
