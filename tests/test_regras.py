# -*- coding: utf-8 -*-
"""Testes do motor de regras determinísticas e do aprendizado por feedback."""

import unittest

from classificador.base import Despesa
from classificador.regras import (
    MIN_CONFIRMACOES_FEEDBACK,
    MIN_OCORRENCIAS,
    MotorDeRegras,
)


def despesa(cnpj="11.111.111/0001-01", conta="4.1.01", centro="CC-301", valor=100.0, ident="D1"):
    return Despesa(
        id=ident, competencia="2026-11", cnpj=cnpj, fornecedor="FORNECEDOR TESTE",
        descricao="fatura energia eletrica", valor=valor,
        conta_correta=conta, centro_correto=centro,
    )


class TestAprendizadoDoHistorico(unittest.TestCase):
    def test_fornecedor_consistente_vira_regra(self):
        motor = MotorDeRegras()
        historico = [despesa(ident="H{}".format(i)) for i in range(MIN_OCORRENCIAS)]
        self.assertEqual(motor.aprender_do_historico(historico), 1)
        regra = motor.aplicar(despesa())
        self.assertIsNotNone(regra)
        self.assertEqual(regra.conta, "4.1.01")
        self.assertEqual(regra.origem, "historico")

    def test_fornecedor_com_poucos_lancamentos_nao_vira_regra(self):
        motor = MotorDeRegras()
        historico = [despesa(ident="H{}".format(i)) for i in range(MIN_OCORRENCIAS - 1)]
        motor.aprender_do_historico(historico)
        self.assertIsNone(motor.aplicar(despesa()))

    def test_fornecedor_que_muda_de_conta_nao_vira_regra(self):
        motor = MotorDeRegras()
        historico = [despesa(ident="H{}".format(i)) for i in range(6)]
        historico += [despesa(conta="4.2.01", ident="X{}".format(i)) for i in range(3)]
        motor.aprender_do_historico(historico)
        self.assertIsNone(motor.aplicar(despesa()))

    def test_motivo_da_regra_cita_o_historico(self):
        motor = MotorDeRegras()
        motor.aprender_do_historico([despesa(ident="H{}".format(i)) for i in range(8)])
        self.assertIn("8 de 8 lancamentos anteriores", motor.aplicar(despesa()).motivo)


class TestFeedback(unittest.TestCase):
    def test_correcoes_concordantes_viram_regra(self):
        motor = MotorDeRegras()
        alvo = despesa(cnpj="99.000.000/0001-99", conta="4.2.03", centro="CC-301")
        for _ in range(MIN_CONFIRMACOES_FEEDBACK - 1):
            self.assertIsNone(motor.registrar_feedback(alvo, "4.2.03", "CC-301"))
        nova = motor.registrar_feedback(alvo, "4.2.03", "CC-301")
        self.assertIsNotNone(nova)
        self.assertEqual(nova.origem, "feedback")
        self.assertEqual(motor.aplicar(alvo).conta, "4.2.03")

    def test_correcoes_contraditorias_nunca_viram_regra(self):
        motor = MotorDeRegras()
        alvo = despesa(cnpj="88.000.000/0001-88")
        motor.registrar_feedback(alvo, "4.1.04", "CC-101")
        motor.registrar_feedback(alvo, "4.2.04", "CC-201")
        motor.registrar_feedback(alvo, "4.1.04", "CC-101")
        self.assertIsNone(motor.aplicar(alvo))

    def test_feedback_nao_sobrescreve_regra_do_historico(self):
        motor = MotorDeRegras()
        motor.aprender_do_historico([despesa(ident="H{}".format(i)) for i in range(6)])
        alvo = despesa()
        for _ in range(4):
            self.assertIsNone(motor.registrar_feedback(alvo, "4.9.99", "CC-101"))
        self.assertEqual(motor.aplicar(alvo).conta, "4.1.01")

    def test_total_por_origem_separa_historico_e_feedback(self):
        motor = MotorDeRegras()
        motor.aprender_do_historico([despesa(ident="H{}".format(i)) for i in range(6)])
        alvo = despesa(cnpj="77.000.000/0001-77", conta="4.3.02", centro="CC-301")
        for _ in range(MIN_CONFIRMACOES_FEEDBACK):
            motor.registrar_feedback(alvo, "4.3.02", "CC-301")
        origens = motor.total_por_origem()
        self.assertEqual(origens["historico"], 1)
        self.assertEqual(origens["feedback"], 1)


if __name__ == "__main__":
    unittest.main()
