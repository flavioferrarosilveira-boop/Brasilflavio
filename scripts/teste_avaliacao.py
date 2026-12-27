import unittest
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

    def test_receita(self):
        linha = "2026;Março;AC;1.000,50;;2;0;0;0;0;0;0"
        self.assertEqual(ler_receita("cab\n" + linha), {"AC": {"2026-03-01": 1002.5}})


if __name__ == "__main__":
    unittest.main()
