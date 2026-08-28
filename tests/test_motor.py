# -*- coding: utf-8 -*-
"""Testes do motor híbrido: ordem das camadas, fila, rastro e ausência de rede."""

import unittest

from classificador.base import Despesa, gerar_base
from classificador.ia import ClassificadorIA, ClassificadorSimulado, Palpite
from classificador.motor import CONFIANCA_MINIMA, MotorHibrido
from classificador.regras import MIN_OCORRENCIAS, MotorDeRegras

CNPJ_IMOBILIZADO = "20.202.020/0001-19"
CNPJ_ENERGIA = "11.111.111/0001-01"


class ClassificadorEspiao(ClassificadorIA):
    """Devolve sempre o mesmo palpite e conta quantas vezes foi chamado."""

    def __init__(self, palpite):
        self.palpite = palpite
        self.chamadas = 0

    def classificar(self, despesa):
        self.chamadas += 1
        return self.palpite


class ClassificadorProibido(ClassificadorIA):
    """Explode se alguém tentar classificar — prova que a regra veio antes."""

    chamadas = 0

    def classificar(self, despesa):
        raise AssertionError("a IA nao deveria ter sido chamada")


def despesa(cnpj=CNPJ_ENERGIA, valor=100.0, ident="D1", conta="4.1.01", centro="CC-301"):
    return Despesa(
        id=ident, competencia="2026-11", cnpj=cnpj, fornecedor="FORNECEDOR TESTE",
        descricao="fatura energia eletrica", valor=valor,
        conta_correta=conta, centro_correto=centro,
    )


def motor_com_regra(classificador):
    regras = MotorDeRegras()
    regras.aprender_do_historico([despesa(ident="H{}".format(i)) for i in range(MIN_OCORRENCIAS)])
    return MotorHibrido(classificador, regras)


class TestOrdemDasCamadas(unittest.TestCase):
    def test_regra_vence_a_ia_e_a_ia_nem_e_chamada(self):
        motor = motor_com_regra(ClassificadorProibido())
        lan = motor.classificar_uma(despesa())
        self.assertEqual(lan.origem, "regra")
        self.assertEqual(lan.conta, "4.1.01")
        self.assertEqual(lan.confianca, 1.0)

    def test_sem_regra_a_ia_e_chamada_uma_vez(self):
        espiao = ClassificadorEspiao(Palpite("4.2.01", "CC-401", 0.95, "achei"))
        motor = MotorHibrido(espiao, MotorDeRegras())
        lan = motor.classificar_uma(despesa(cnpj="66.666.666/0001-06"))
        self.assertEqual(lan.origem, "ia")
        self.assertEqual(espiao.chamadas, 1)

    def test_confianca_abaixo_do_minimo_vai_para_fila(self):
        espiao = ClassificadorEspiao(
            Palpite("4.2.01", "CC-401", CONFIANCA_MINIMA - 0.01, "chute")
        )
        motor = MotorHibrido(espiao, MotorDeRegras())
        lan = motor.classificar_uma(despesa(cnpj="66.666.666/0001-06"))
        self.assertEqual(lan.origem, "fila")
        self.assertIn("abaixo do minimo", lan.motivo)

    def test_restricao_barra_ia_com_confianca_alta(self):
        espiao = ClassificadorEspiao(Palpite("4.4.02", "CC-301", 0.99, "conserto"))
        motor = MotorHibrido(espiao, MotorDeRegras())
        lan = motor.classificar_uma(despesa(cnpj=CNPJ_IMOBILIZADO, valor=30000.0))
        self.assertEqual(lan.origem, "fila")
        self.assertEqual(lan.restricao_violada, "R3")
        self.assertGreaterEqual(lan.confianca, CONFIANCA_MINIMA)


class TestRastreabilidade(unittest.TestCase):
    def test_lancamento_por_regra_guarda_o_motivo(self):
        lan = motor_com_regra(ClassificadorProibido()).classificar_uma(despesa())
        self.assertIn("lancamentos anteriores", lan.motivo)
        self.assertTrue(any(p.startswith("regra:") for p in lan.trilha))
        self.assertTrue(any("sem chamar IA" in p for p in lan.trilha))

    def test_lancamento_por_ia_guarda_confianca_e_justificativa(self):
        espiao = ClassificadorEspiao(Palpite("4.2.01", "CC-401", 0.93, "pista de nuvem"))
        lan = MotorHibrido(espiao, MotorDeRegras()).classificar_uma(
            despesa(cnpj="66.666.666/0001-06")
        )
        self.assertEqual(lan.origem, "ia")
        self.assertIn("pista de nuvem", lan.motivo)
        self.assertTrue(any("confianca 0.93" in p for p in lan.trilha))

    def test_item_revisado_guarda_origem_humano_e_o_caminho_ate_la(self):
        espiao = ClassificadorEspiao(Palpite("4.2.01", "CC-401", 0.40, "chute"))
        motor = MotorHibrido(espiao, MotorDeRegras())
        d = despesa(cnpj="66.666.666/0001-06", conta="4.1.06", centro="CC-501")
        resultado = motor.processar([d])
        motor.resolver_fila(resultado, {d.id: d})
        lan = resultado.lancamentos[0]
        self.assertEqual(lan.origem, "humano")
        self.assertEqual(lan.conta, "4.1.06")
        self.assertTrue(any(p.startswith("humano:") for p in lan.trilha))
        self.assertTrue(any(p.startswith("ia:") for p in lan.trilha))


class TestRodadaCompleta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        historico, mes1, mes2 = gerar_base()
        cls.regras = MotorDeRegras()
        cls.regras.aprender_do_historico(historico)
        cls.classificador = ClassificadorSimulado()
        cls.motor = MotorHibrido(cls.classificador, cls.regras)
        cls.b1 = {d.id: d for d in mes1}
        cls.b2 = {d.id: d for d in mes2}
        cls.r1 = cls.motor.processar(mes1)
        cls.fila1 = len(cls.r1.fila)
        cls.aprendidas = cls.motor.resolver_fila(cls.r1, cls.b1)
        cls.r2 = cls.motor.processar(mes2)

    def test_regra_resolve_a_maior_parte_do_volume(self):
        self.assertGreater(self.r1.proporcao("regra"), 60.0)
        self.assertGreater(self.r1.proporcao("regra"), self.r1.proporcao("ia"))

    def test_ia_e_chamada_so_para_o_que_a_regra_nao_cobriu(self):
        chamadas_esperadas = self.r1.total - self.r1.por_origem()["regra"]
        self.assertEqual(self.r1.chamadas_ia, chamadas_esperadas)

    def test_feedback_gera_regras_novas(self):
        self.assertTrue(self.aprendidas)
        self.assertTrue(all(r.origem == "feedback" for r in self.aprendidas))

    def test_fila_encolhe_no_segundo_mes(self):
        self.assertLess(len(self.r2.fila), self.fila1)

    def test_ia_e_chamada_menos_no_segundo_mes(self):
        self.assertLess(self.r2.chamadas_ia, self.r1.chamadas_ia)

    def test_regra_ganha_espaco_no_segundo_mes(self):
        self.assertGreater(self.r2.proporcao("regra"), self.r1.proporcao("regra"))

    def test_todo_lancamento_tem_origem_motivo_e_trilha(self):
        for lan in self.r1.lancamentos + self.r2.lancamentos:
            self.assertIn(lan.origem, ("regra", "ia", "humano", "fila"))
            self.assertTrue(lan.motivo)
            self.assertTrue(lan.trilha)

    def test_nenhum_lancamento_automatico_viola_restricao(self):
        automaticos = [l for l in self.r2.lancamentos if l.origem in ("regra", "ia")]
        self.assertTrue(automaticos)
        self.assertTrue(all(not l.restricao_violada for l in automaticos))

    def test_acuracia_do_automatico_e_alta(self):
        self.assertGreaterEqual(self.r1.acuracia_automatica(self.b1, "regra"), 95.0)
        self.assertGreaterEqual(self.r2.acuracia_automatica(self.b2), 95.0)

    def test_base_e_deterministica(self):
        outra = gerar_base()[1]
        self.assertEqual([d.id for d in outra][:20], sorted(self.b1)[:20])
        self.assertEqual(outra[0].descricao, self.b1[outra[0].id].descricao)


if __name__ == "__main__":
    unittest.main()
