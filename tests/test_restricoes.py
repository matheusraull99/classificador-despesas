# -*- coding: utf-8 -*-
"""Testes das restrições contábeis duras — as que confiança nenhuma compra."""

import unittest

from classificador.base import Despesa
from classificador.ia import Palpite
from classificador.plano import LIMITE_EXIGE_CENTRO_CUSTO, LIMITE_IMOBILIZACAO
from classificador.restricoes import validar

CNPJ_IMOBILIZADO = "20.202.020/0001-19"   # MAQUINAS PESADAS INDUSTRIAL
CNPJ_SERVICO = "77.777.777/0001-07"       # NUVEM CLOUD BRASIL LTDA


def despesa(cnpj=CNPJ_SERVICO, valor=100.0):
    return Despesa(
        id="D1", competencia="2026-11", cnpj=cnpj, fornecedor="X",
        descricao="qualquer coisa", valor=valor,
    )


class TestRestricoes(unittest.TestCase):
    def test_palpite_valido_passa(self):
        self.assertIsNone(validar(despesa(), Palpite("4.2.01", "CC-401", 0.9, "")))

    def test_conta_inexistente_e_rejeitada(self):
        codigo, motivo = validar(despesa(), Palpite("9.9.99", "CC-401", 0.99, ""))
        self.assertEqual(codigo, "R1")
        self.assertIn("nao existe", motivo)

    def test_conta_transitoria_nao_aceita_automatico(self):
        codigo, _ = validar(despesa(), Palpite("1.9.99", "CC-401", 0.99, ""))
        self.assertEqual(codigo, "R2")

    def test_fornecedor_de_imobilizado_nao_vira_despesa(self):
        codigo, motivo = validar(
            despesa(cnpj=CNPJ_IMOBILIZADO, valor=20000.0),
            Palpite("4.4.02", "CC-301", 0.97, "conserto de maquina"),
        )
        self.assertEqual(codigo, "R3")
        self.assertIn("imobilizado", motivo)

    def test_fornecedor_de_imobilizado_em_conta_patrimonial_passa(self):
        self.assertIsNone(validar(
            despesa(cnpj=CNPJ_IMOBILIZADO, valor=20000.0),
            Palpite("1.2.01", "CC-301", 0.81, ""),
        ))

    def test_valor_alto_sem_centro_de_custo_e_rejeitado(self):
        codigo, _ = validar(
            despesa(valor=LIMITE_EXIGE_CENTRO_CUSTO + 1),
            Palpite("4.2.01", "", 0.95, ""),
        )
        self.assertEqual(codigo, "R4")

    def test_valor_baixo_sem_centro_de_custo_passa(self):
        self.assertIsNone(validar(
            despesa(valor=LIMITE_EXIGE_CENTRO_CUSTO - 1),
            Palpite("4.2.01", "", 0.95, ""),
        ))

    def test_centro_de_custo_inexistente_e_rejeitado(self):
        codigo, _ = validar(despesa(), Palpite("4.2.01", "CC-999", 0.99, ""))
        self.assertEqual(codigo, "R5")

    def test_patrimonial_abaixo_do_limite_de_imobilizacao_e_rejeitado(self):
        codigo, motivo = validar(
            despesa(valor=LIMITE_IMOBILIZACAO - 10),
            Palpite("1.2.03", "CC-401", 0.96, ""),
        )
        self.assertEqual(codigo, "R6")
        self.assertIn("limite de imobilizacao", motivo)

    def test_confianca_maxima_nao_compra_excecao(self):
        for confianca in (0.10, 0.50, 0.99, 1.0):
            violacao = validar(
                despesa(cnpj=CNPJ_IMOBILIZADO, valor=30000.0),
                Palpite("4.4.02", "CC-301", confianca, ""),
            )
            self.assertIsNotNone(violacao, "confianca {} nao deveria passar".format(confianca))
            self.assertEqual(violacao[0], "R3")


if __name__ == "__main__":
    unittest.main()
