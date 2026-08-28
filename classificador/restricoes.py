# -*- coding: utf-8 -*-
"""Restrições contábeis duras.

Regra do jogo: confiança não compra exceção. Um palpite com 0.97 que
manda uma nota da fornecedora de máquinas para conta de resultado é
rejeitado exatamente como um de 0.31 seria. Quem viola, vai para a fila.
"""

from .base import FORNECEDOR_POR_CNPJ
from .plano import (
    LIMITE_EXIGE_CENTRO_CUSTO,
    LIMITE_IMOBILIZACAO,
    CENTROS_DE_CUSTO,
    conta as buscar_conta,
)


def _r1_conta_existe(despesa, proposta):
    if buscar_conta(proposta.conta) is None:
        return "conta {} nao existe no plano de contas".format(proposta.conta)
    return None


def _r2_conta_aceita_automatico(despesa, proposta):
    c = buscar_conta(proposta.conta)
    if c is not None and not c.aceita_automatico:
        return "conta {} ({}) nao aceita lancamento automatico".format(c.codigo, c.nome.lower())
    return None


def _r3_fornecedor_de_imobilizado(despesa, proposta):
    fornecedor = FORNECEDOR_POR_CNPJ.get(despesa.cnpj)
    c = buscar_conta(proposta.conta)
    if fornecedor and c and fornecedor.natureza == "imobilizado" and c.tipo == "resultado":
        return "fornecedor de ativo imobilizado nao pode virar conta de resultado ({})".format(
            c.codigo
        )
    return None


def _r4_centro_de_custo_obrigatorio(despesa, proposta):
    if despesa.valor > LIMITE_EXIGE_CENTRO_CUSTO and not proposta.centro:
        return "despesa de R$ {:.2f} acima de R$ {:.2f} exige centro de custo".format(
            despesa.valor, LIMITE_EXIGE_CENTRO_CUSTO
        )
    return None


def _r5_centro_de_custo_valido(despesa, proposta):
    if proposta.centro and proposta.centro not in CENTROS_DE_CUSTO:
        return "centro de custo {} nao existe".format(proposta.centro)
    return None


def _r6_limite_de_imobilizacao(despesa, proposta):
    c = buscar_conta(proposta.conta)
    if c and c.tipo == "patrimonial" and despesa.valor < LIMITE_IMOBILIZACAO:
        return "valor de R$ {:.2f} abaixo do limite de imobilizacao R$ {:.2f}".format(
            despesa.valor, LIMITE_IMOBILIZACAO
        )
    return None


RESTRICOES = [
    ("R1", _r1_conta_existe),
    ("R2", _r2_conta_aceita_automatico),
    ("R3", _r3_fornecedor_de_imobilizado),
    ("R4", _r4_centro_de_custo_obrigatorio),
    ("R5", _r5_centro_de_custo_valido),
    ("R6", _r6_limite_de_imobilizacao),
]


def validar(despesa, proposta):
    """Devolve `(codigo, motivo)` da primeira restrição violada, ou None."""
    for codigo, funcao in RESTRICOES:
        motivo = funcao(despesa, proposta)
        if motivo:
            return codigo, motivo
    return None
