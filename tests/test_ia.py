# -*- coding: utf-8 -*-
"""Testes do classificador simulado e da garantia de que nada toca a rede."""

import socket
import unittest

from classificador.base import Despesa
from classificador.ia import (
    CONTA_A_CLASSIFICAR,
    ClassificadorHTTP,
    ClassificadorSimulado,
    classificador_padrao,
)
from classificador.motor import MotorHibrido
from classificador.regras import MotorDeRegras


def despesa(descricao, valor=500.0):
    return Despesa(
        id="D1", competencia="2026-11", cnpj="66.666.666/0001-06",
        fornecedor="POSTO ESTRADA REAL", descricao=descricao, valor=valor,
    )


class TestClassificadorSimulado(unittest.TestCase):
    def setUp(self):
        self.ia = ClassificadorSimulado()

    def test_descricao_clara_gera_confianca_alta(self):
        palpite = self.ia.classificar(despesa("abastecimento diesel frota"))
        self.assertEqual(palpite.conta, "4.1.06")
        self.assertGreaterEqual(palpite.confianca, 0.80)

    def test_descricao_sem_pista_cai_na_conta_transitoria(self):
        palpite = self.ia.classificar(despesa("NF 7781 ref 3/2026"))
        self.assertEqual(palpite.conta, CONTA_A_CLASSIFICAR)
        self.assertLess(palpite.confianca, 0.50)

    def test_e_deterministico(self):
        texto = "  compra material escritorio   -  ref 4/2026 "
        a = self.ia.classificar(despesa(texto))
        b = ClassificadorSimulado().classificar(despesa(texto))
        self.assertEqual(a, b)

    def test_texto_sujo_e_normalizado(self):
        limpo = self.ia.classificar(despesa("conta de energia ref"))
        sujo = self.ia.classificar(despesa("  CONTA DE ENERGIA REF   -  ref 9/2026 "))
        self.assertEqual(limpo.conta, sujo.conta)

    def test_conta_ambigua_nao_arrisca_centro_de_custo(self):
        palpite = self.ia.classificar(despesa("hospedagem servidor"))
        self.assertEqual(palpite.centro, "")

    def test_conta_chamadas(self):
        for _ in range(3):
            self.ia.classificar(despesa("licenca plataforma cloud"))
        self.assertEqual(self.ia.chamadas, 3)


class TestSemRede(unittest.TestCase):
    def test_classificador_padrao_sem_variaveis_e_simulado(self):
        import os
        anteriores = {
            k: os.environ.pop(k, None)
            for k in ("CLASSIFICADOR_LLM_URL", "CLASSIFICADOR_LLM_KEY")
        }
        try:
            classificador, modo = classificador_padrao()
            self.assertEqual(modo, "SIMULADO")
            self.assertIsInstance(classificador, ClassificadorSimulado)
        finally:
            for k, v in anteriores.items():
                if v is not None:
                    os.environ[k] = v

    def test_http_sem_credenciais_nao_e_instanciado(self):
        with self.assertRaises(RuntimeError):
            ClassificadorHTTP(url="", chave="")

    def test_pipeline_simulado_nao_abre_socket(self):
        original = socket.socket

        def proibido(*args, **kwargs):
            raise AssertionError("o modo simulado nao pode abrir socket")

        socket.socket = proibido
        try:
            motor = MotorHibrido(ClassificadorSimulado(), MotorDeRegras())
            resultado = motor.processar([despesa("abastecimento diesel frota")])
            self.assertEqual(resultado.total, 1)
        finally:
            socket.socket = original


if __name__ == "__main__":
    unittest.main()
