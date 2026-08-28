# -*- coding: utf-8 -*-
"""O motor híbrido: regra primeiro, IA no resto, humano no que sobrar.

Ordem, e a ordem é o projeto inteiro:

1. regra determinística (fornecedor com histórico fechado) — confiança 1.0
2. IA, só para o que a regra não cobriu
3. restrições contábeis duras — barram regra e IA por igual
4. confiança mínima — abaixo disso vai para a fila humana
5. tudo que sai carrega origem e motivo, porque auditoria pergunta
"""

from collections import Counter
from dataclasses import dataclass, field

from .ia import Palpite
from .regras import MotorDeRegras
from .restricoes import validar

#: confiança mínima para um palpite de IA ser lançado sem revisão humana
CONFIANCA_MINIMA = 0.80


@dataclass
class Lancamento:
    """Resultado da classificação de uma despesa, com rastro completo."""

    despesa_id: str
    competencia: str
    cnpj: str
    fornecedor: str
    valor: float
    conta: str = ""
    centro: str = ""
    origem: str = ""          # "regra", "ia", "humano" ou "fila"
    confianca: float = 0.0
    motivo: str = ""
    restricao_violada: str = ""
    trilha: list = field(default_factory=list)

    def registrar(self, etapa, detalhe):
        """Acrescenta um passo à trilha de auditoria."""
        self.trilha.append("{}: {}".format(etapa, detalhe))
        return self


@dataclass
class Resultado:
    """Saída de uma rodada mensal."""

    competencia: str
    lancamentos: list
    fila: list
    chamadas_ia: int

    @property
    def total(self):
        return len(self.lancamentos)

    def por_origem(self):
        """Quantos lançamentos vieram de cada origem."""
        return Counter(l.origem for l in self.lancamentos)

    def proporcao(self, origem):
        """Percentual de lançamentos de uma origem, em pontos percentuais."""
        if not self.lancamentos:
            return 0.0
        return round(100.0 * self.por_origem()[origem] / len(self.lancamentos), 1)

    def acuracia_automatica(self, despesas_por_id, origem=None):
        """Percentual de acerto do que foi lançado sem passar por humano.

        `despesas_por_id` traz o gabarito (a conta que a contabilidade
        fechou). Serve para comparar regra e IA na mesma régua.
        """
        origens = (origem,) if origem else ("regra", "ia")
        automaticos = [l for l in self.lancamentos if l.origem in origens]
        if not automaticos:
            return 0.0
        certos = sum(
            1 for l in automaticos if l.conta == despesas_por_id[l.despesa_id].conta_correta
        )
        return round(100.0 * certos / len(automaticos), 1)


class MotorHibrido:
    """Orquestra regra, IA e fila humana sobre uma competência."""

    def __init__(self, classificador, motor_regras=None, confianca_minima=CONFIANCA_MINIMA):
        self.classificador = classificador
        self.regras = motor_regras or MotorDeRegras()
        self.confianca_minima = confianca_minima

    # ------------------------------------------------------------------
    def _novo(self, despesa):
        return Lancamento(
            despesa_id=despesa.id,
            competencia=despesa.competencia,
            cnpj=despesa.cnpj,
            fornecedor=despesa.fornecedor,
            valor=despesa.valor,
        )

    # ------------------------------------------------------------------
    def classificar_uma(self, despesa):
        """Classifica uma despesa e devolve o `Lancamento` com a trilha."""
        lan = self._novo(despesa)
        regra = self.regras.aplicar(despesa)
        if regra is not None:
            proposta = Palpite(regra.conta, regra.centro, 1.0, regra.motivo)
            lan.registrar("regra", "{} -> {} ({})".format(regra.origem, regra.conta, regra.motivo))
            violacao = validar(despesa, proposta)
            if violacao is None:
                lan.conta, lan.centro = regra.conta, regra.centro
                lan.origem, lan.confianca, lan.motivo = "regra", 1.0, regra.motivo
                return lan.registrar("decisao", "lancado por regra, sem chamar IA")
            codigo, motivo = violacao
            lan.origem, lan.restricao_violada, lan.motivo = "fila", codigo, motivo
            return lan.registrar("restricao", "{} barrou a regra: {}".format(codigo, motivo))

        lan.registrar("regra", "nenhuma regra cobre o fornecedor")
        proposta = self.classificador.classificar(despesa)
        lan.confianca = proposta.confianca
        lan.registrar(
            "ia",
            "propos {} / {} com confianca {:.2f} — {}".format(
                proposta.conta, proposta.centro or "sem centro",
                proposta.confianca, proposta.justificativa,
            ),
        )
        violacao = validar(despesa, proposta)
        if violacao is not None:
            codigo, motivo = violacao
            lan.origem, lan.restricao_violada = "fila", codigo
            lan.motivo = "{} rejeitou o palpite da IA (confianca {:.2f}): {}".format(
                codigo, proposta.confianca, motivo
            )
            return lan.registrar("restricao", "{} barrou a IA: {}".format(codigo, motivo))
        if proposta.confianca < self.confianca_minima:
            lan.origem = "fila"
            lan.motivo = "confianca {:.2f} abaixo do minimo {:.2f}".format(
                proposta.confianca, self.confianca_minima
            )
            return lan.registrar("decisao", "enviado para revisao humana")
        lan.conta, lan.centro, lan.origem = proposta.conta, proposta.centro, "ia"
        lan.motivo = proposta.justificativa
        return lan.registrar("decisao", "lancado pela IA acima do limiar")

    # ------------------------------------------------------------------
    def processar(self, despesas):
        """Classifica uma competência inteira."""
        antes = getattr(self.classificador, "chamadas", 0)
        lancamentos = [self.classificar_uma(d) for d in despesas]
        fila = [l for l in lancamentos if l.origem == "fila"]
        competencia = despesas[0].competencia if despesas else ""
        depois = getattr(self.classificador, "chamadas", 0)
        return Resultado(competencia, lancamentos, fila, depois - antes)

    # ------------------------------------------------------------------
    def resolver_fila(self, resultado, despesas_por_id):
        """Simula o contador resolvendo a fila e devolve as regras aprendidas.

        Cada item resolvido vira origem "humano" no lançamento (o rastro
        continua dizendo por que ele caiu na fila) e alimenta o motor de
        regras. O que o humano corrigiu hoje é regra amanhã.
        """
        aprendidas = []
        for lan in resultado.fila:
            despesa = despesas_por_id[lan.despesa_id]
            lan.conta, lan.centro = despesa.conta_correta, despesa.centro_correto
            lan.origem = "humano"
            lan.registrar(
                "humano", "contador classificou em {} / {}".format(lan.conta, lan.centro)
            )
            nova = self.regras.registrar_feedback(despesa, lan.conta, lan.centro)
            if nova is not None:
                aprendidas.append(nova)
        return aprendidas
