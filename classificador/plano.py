# -*- coding: utf-8 -*-
"""Plano de contas e centros de custo fictícios.

Duas coisas importam aqui para o resto do sistema: o *tipo* da conta
(resultado x patrimonial) e se ela aceita lançamento automático. É o que
alimenta as restrições contábeis duras em `restricoes.py`.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Conta:
    """Uma conta do plano de contas."""

    codigo: str
    nome: str
    tipo: str  # "resultado" ou "patrimonial"
    aceita_automatico: bool = True


PLANO_DE_CONTAS = {
    c.codigo: c
    for c in [
        Conta("4.1.01", "Despesa com energia eletrica", "resultado"),
        Conta("4.1.02", "Despesa com telefonia e internet", "resultado"),
        Conta("4.1.03", "Despesa com aluguel", "resultado"),
        Conta("4.1.04", "Material de escritorio", "resultado"),
        Conta("4.1.05", "Despesa com viagens", "resultado"),
        Conta("4.1.06", "Combustivel e frota", "resultado"),
        Conta("4.2.01", "Servicos de TI e software", "resultado"),
        Conta("4.2.02", "Servicos contabeis e juridicos", "resultado"),
        Conta("4.2.03", "Servicos de limpeza e portaria", "resultado"),
        Conta("4.2.04", "Marketing e publicidade", "resultado"),
        Conta("4.3.01", "Treinamento e capacitacao", "resultado"),
        Conta("4.3.02", "Alimentacao e confraternizacao", "resultado"),
        Conta("4.4.01", "Manutencao predial", "resultado"),
        Conta("4.4.02", "Manutencao de equipamentos", "resultado"),
        Conta("1.2.01", "Maquinas e equipamentos", "patrimonial"),
        Conta("1.2.02", "Moveis e utensilios", "patrimonial"),
        Conta("1.2.03", "Equipamentos de informatica", "patrimonial"),
        Conta("1.2.04", "Veiculos", "patrimonial"),
        Conta("1.9.99", "Conta transitoria a classificar", "patrimonial", False),
    ]
}

CENTROS_DE_CUSTO = {
    "CC-101": "Administrativo",
    "CC-201": "Comercial",
    "CC-301": "Operacoes",
    "CC-401": "Tecnologia",
    "CC-501": "Logistica",
}

#: valor a partir do qual o centro de custo deixa de ser opcional
LIMITE_EXIGE_CENTRO_CUSTO = 5000.00

#: valor mínimo para imobilizar (abaixo disso é despesa do exercício)
LIMITE_IMOBILIZACAO = 1200.00


def conta(codigo):
    """Devolve a `Conta` de um código, ou None se o código não existe."""
    return PLANO_DE_CONTAS.get(codigo)


def eh_patrimonial(codigo):
    """True se o código for de conta patrimonial (ativo)."""
    c = conta(codigo)
    return bool(c) and c.tipo == "patrimonial"
