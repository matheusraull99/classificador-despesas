# -*- coding: utf-8 -*-
"""A camada de IA, atrás de uma interface.

O motor nunca fala com um modelo direto: fala com um `ClassificadorIA`.
Em produção a implementação é `ClassificadorHTTP` (urllib da stdlib, sem
dependência externa). Por padrão — e SEMPRE nos testes — usa-se o
`ClassificadorSimulado`, que é determinístico e não abre socket nenhum.
"""

import json
import os
import re
import urllib.request
from dataclasses import dataclass

from .plano import PLANO_DE_CONTAS

CONTA_A_CLASSIFICAR = "1.9.99"


@dataclass(frozen=True)
class Palpite:
    """Resposta do classificador: conta, centro, confiança e justificativa."""

    conta: str
    centro: str
    confianca: float
    justificativa: str


class ClassificadorIA:
    """Interface mínima que o motor conhece."""

    def classificar(self, despesa):
        """Devolve um `Palpite` para a despesa."""
        raise NotImplementedError


# ----------------------------------------------------------------------
_PISTAS = {
    "4.1.01": ["energia", "eletrica", "kwh", "uc"],
    "4.1.02": ["telefonia", "internet", "link", "fibra", "movel"],
    "4.1.03": ["aluguel", "locacao", "imovel"],
    "4.1.04": ["escritorio", "resma", "papel", "canetas", "suprimentos"],
    "4.1.05": ["passagem", "aerea", "hospedagem", "diarias", "viagem"],
    "4.1.06": ["abastecimento", "diesel", "combustivel", "frota", "caminhao"],
    "4.2.01": ["saas", "licenca", "cloud", "assinatura", "servidor", "plataforma"],
    "4.2.02": ["honorarios", "contabeis", "juridica", "assessoria"],
    "4.2.03": ["limpeza", "portaria", "vigilancia", "conservacao"],
    "4.2.04": ["campanha", "midias", "anuncio", "impulsionamento", "promocional"],
    "4.3.01": ["curso", "capacitacao", "treinamento", "admissional", "exame"],
    "4.3.02": ["lanche", "agua", "galao", "confraternizacao", "mineral"],
    "4.4.01": ["reparo", "hidraulico", "pintura", "predial"],
    "4.4.02": ["conserto", "impressora", "ar", "condicionado", "equipamento"],
    "1.2.01": ["maquina", "industrial", "producao"],
    "1.2.02": ["mesas", "cadeiras", "armario", "aco"],
    "1.2.03": ["notebook", "monitores"],
    "1.2.04": ["veiculo", "utilitario", "van"],
}

_CENTRO_POR_CONTA = {
    "4.1.01": "CC-301", "4.1.02": "CC-401", "4.1.03": "CC-101", "4.1.04": "CC-101",
    "4.1.05": "CC-201", "4.1.06": "CC-501", "4.2.01": "CC-401", "4.2.02": "CC-101",
    "4.2.03": "CC-301", "4.2.04": "CC-201", "4.3.01": "CC-101", "4.3.02": "CC-301",
    "4.4.01": "CC-301", "4.4.02": "CC-401", "1.2.01": "CC-301", "1.2.02": "CC-101",
    "1.2.03": "CC-401", "1.2.04": "CC-501",
}


def _tokens(texto):
    return set(re.findall(r"[a-z0-9]+", texto.lower().replace(".", " ")))


class ClassificadorSimulado(ClassificadorIA):
    """Classificador determinístico que imita um LLM — sem rede.

    Pontua a descrição contra um dicionário de pistas e converte a margem
    entre o primeiro e o segundo colocado em confiança. Erra sozinho nos
    mesmos lugares em que um modelo erraria: descrição curta, palavra que
    serve para duas contas, texto sujo. Quando nada casa, devolve a conta
    transitória com confiança baixa — que é a forma honesta de dizer
    "não sei".
    """

    def __init__(self):
        self.chamadas = 0

    def classificar(self, despesa):
        self.chamadas += 1
        toks = _tokens(despesa.descricao)
        placar = []
        for codigo, pistas in _PISTAS.items():
            pontos = sum(1 for p in pistas if p in toks)
            if pontos:
                placar.append((pontos, codigo))
        if not placar:
            return Palpite(
                CONTA_A_CLASSIFICAR, "", 0.30,
                "nenhuma pista reconhecida na descricao",
            )
        placar.sort(key=lambda x: (-x[0], x[1]))
        melhor, codigo = placar[0]
        segundo = placar[1][0] if len(placar) > 1 else 0
        confianca = min(0.97, 0.58 + 0.13 * melhor + 0.09 * (melhor - segundo))
        centro = _CENTRO_POR_CONTA.get(codigo, "")
        if melhor == 1 and segundo == 1:
            centro = ""  # ambiguidade real: o modelo não arrisca o centro
        return Palpite(
            conta=codigo,
            centro=centro,
            confianca=round(confianca, 2),
            justificativa="pistas na descricao apontam '{}'".format(
                PLANO_DE_CONTAS[codigo].nome.lower()
            ),
        )


class ClassificadorHTTP(ClassificadorIA):
    """Chama um endpoint de LLM compatível com a API de chat, via urllib.

    Só é instanciado quando `CLASSIFICADOR_LLM_URL` e
    `CLASSIFICADOR_LLM_KEY` estão no ambiente. Nenhum teste usa esta
    classe — o `demo.py` também cai no simulado por padrão.
    """

    def __init__(self, url=None, chave=None, modelo="modelo-contabil", timeout=20):
        self.url = url or os.environ.get("CLASSIFICADOR_LLM_URL", "")
        self.chave = chave or os.environ.get("CLASSIFICADOR_LLM_KEY", "")
        self.modelo = modelo
        self.timeout = timeout
        if not self.url or not self.chave:
            raise RuntimeError("CLASSIFICADOR_LLM_URL/KEY ausentes no ambiente")

    def _prompt(self, despesa):
        contas = "\n".join(
            "{} - {} ({})".format(c.codigo, c.nome, c.tipo)
            for c in PLANO_DE_CONTAS.values()
            if c.aceita_automatico
        )
        return (
            "Classifique a despesa em UMA conta do plano abaixo e um centro de custo.\n"
            "Responda apenas JSON: {\"conta\":..,\"centro\":..,\"confianca\":0-1,"
            "\"justificativa\":..}\n\nPLANO:\n" + contas +
            "\n\nDESPESA:\nfornecedor: {}\ndescricao: {}\nvalor: {:.2f}".format(
                despesa.fornecedor, despesa.descricao, despesa.valor
            )
        )

    def classificar(self, despesa):
        corpo = json.dumps({
            "model": self.modelo,
            "temperature": 0,
            "messages": [{"role": "user", "content": self._prompt(despesa)}],
        }).encode("utf-8")
        req = urllib.request.Request(
            self.url, data=corpo,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.chave,
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        texto = dados["choices"][0]["message"]["content"]
        bruto = json.loads(texto[texto.index("{"):texto.rindex("}") + 1])
        return Palpite(
            conta=str(bruto.get("conta", CONTA_A_CLASSIFICAR)),
            centro=str(bruto.get("centro", "")),
            confianca=float(bruto.get("confianca", 0.0)),
            justificativa=str(bruto.get("justificativa", ""))[:160],
        )


def classificador_padrao():
    """Devolve o classificador a usar: HTTP se configurado, simulado se não."""
    if os.environ.get("CLASSIFICADOR_LLM_URL") and os.environ.get("CLASSIFICADOR_LLM_KEY"):
        return ClassificadorHTTP(), "HTTP"
    return ClassificadorSimulado(), "SIMULADO"
