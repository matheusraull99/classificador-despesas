# -*- coding: utf-8 -*-
"""Motor de regras determinísticas — a primeira e mais barata camada.

A ideia é chata de propósito: se um fornecedor sempre foi lançado na mesma
conta, ele vai para a mesma conta de novo. Nenhum modelo é chamado, a
confiança é 1.0 e o motivo é auditável ("18 de 18 lançamentos anteriores").
"""

from collections import Counter, defaultdict
from dataclasses import dataclass

#: mínimo de lançamentos anteriores para o fornecedor virar regra
MIN_OCORRENCIAS = 5

#: fração dos lançamentos que precisa concordar para a regra existir
MIN_DOMINANCIA = 0.90

#: correções humanas concordantes que promovem um fornecedor a regra nova
MIN_CONFIRMACOES_FEEDBACK = 2


@dataclass(frozen=True)
class Regra:
    """Regra de classificação de um fornecedor."""

    cnpj: str
    conta: str
    centro: str
    motivo: str
    origem: str  # "historico" ou "feedback"


class MotorDeRegras:
    """Guarda as regras vigentes e aprende com o que o humano corrige."""

    def __init__(self):
        self.regras = {}
        self._feedback = defaultdict(list)

    # ------------------------------------------------------------------
    def aprender_do_historico(self, lancamentos):
        """Constrói regras a partir de lançamentos já auditados.

        `lancamentos` é uma lista de `Despesa` com `conta_correta` e
        `centro_correto` preenchidos (o passado fechado da contabilidade).
        """
        contas = defaultdict(Counter)
        centros = defaultdict(Counter)
        for lan in lancamentos:
            contas[lan.cnpj][lan.conta_correta] += 1
            centros[lan.cnpj][lan.centro_correto] += 1
        novas = 0
        for cnpj, contador in contas.items():
            total = sum(contador.values())
            conta, vezes = contador.most_common(1)[0]
            if total < MIN_OCORRENCIAS or vezes / total < MIN_DOMINANCIA:
                continue
            centro = centros[cnpj].most_common(1)[0][0]
            self.regras[cnpj] = Regra(
                cnpj=cnpj,
                conta=conta,
                centro=centro,
                motivo="{} de {} lancamentos anteriores na conta {}".format(vezes, total, conta),
                origem="historico",
            )
            novas += 1
        return novas

    # ------------------------------------------------------------------
    def aplicar(self, despesa):
        """Devolve a `Regra` que cobre a despesa, ou None."""
        return self.regras.get(despesa.cnpj)

    # ------------------------------------------------------------------
    def registrar_feedback(self, despesa, conta, centro):
        """Guarda uma correção humana e promove a regra quando há acordo.

        Duas correções concordantes para o mesmo fornecedor bastam: o
        fornecedor deixa de cair na fila para sempre. Correções que se
        contradizem nunca viram regra — e é exatamente o que deve
        acontecer com fornecedor que muda de natureza a cada nota.
        """
        if despesa.cnpj in self.regras:
            return None
        historico = self._feedback[despesa.cnpj]
        historico.append((conta, centro))
        contador = Counter(c for c, _ in historico)
        conta_top, vezes = contador.most_common(1)[0]
        if vezes < MIN_CONFIRMACOES_FEEDBACK or vezes != len(historico):
            return None
        centro_top = Counter(ce for c, ce in historico if c == conta_top).most_common(1)[0][0]
        regra = Regra(
            cnpj=despesa.cnpj,
            conta=conta_top,
            centro=centro_top,
            motivo="{} correcoes humanas concordantes na conta {}".format(vezes, conta_top),
            origem="feedback",
        )
        self.regras[despesa.cnpj] = regra
        return regra

    # ------------------------------------------------------------------
    def total_por_origem(self):
        """Conta quantas regras vieram do histórico e quantas do feedback."""
        return Counter(r.origem for r in self.regras.values())
