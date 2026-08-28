# -*- coding: utf-8 -*-
"""Geração da base fictícia de despesas, com seed fixa.

Nada aqui é dado real: fornecedores, CNPJs e descrições são inventados.
A base é propositalmente suja — descrições em caixa alta, abreviações,
números de nota grudados no texto — e traz casos ambíguos de fábrica
(fornecedores que ora são despesa, ora são imobilizado).
"""

import random
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Fornecedor:
    """Fornecedor do cadastro.

    `natureza` = "servico", "consumo" ou "imobilizado". Fornecedor de
    natureza imobilizado nunca pode virar conta de resultado — é uma
    restrição contábil dura, não uma preferência.
    """

    cnpj: str
    nome: str
    natureza: str
    conta_tipica: str
    centro_tipico: str
    consistente: bool = True
    peso: int = 1
    desde: str = "2026-10"  # competência em que o fornecedor entra no cadastro


@dataclass
class Despesa:
    """Uma despesa a classificar."""

    id: str
    competencia: str
    cnpj: str
    fornecedor: str
    descricao: str
    valor: float
    conta_correta: str = ""
    centro_correto: str = ""

    def para_dict(self):
        """Serializa a despesa em dict (para exportar/gravar)."""
        return asdict(self)


FORNECEDORES = [
    Fornecedor("11.111.111/0001-01", "COMPANHIA FORCA E LUZ SA", "consumo", "4.1.01", "CC-301", True, 40),
    Fornecedor("22.222.222/0001-02", "TELECOM NORTE LTDA", "servico", "4.1.02", "CC-401", True, 34),
    Fornecedor("33.333.333/0001-03", "IMOBILIARIA PRACA CENTRAL", "servico", "4.1.03", "CC-101", True, 18),
    Fornecedor("44.444.444/0001-04", "PAPELARIA BOA VISTA ME", "consumo", "4.1.04", "CC-101", True, 30),
    Fornecedor("55.555.555/0001-05", "AGENCIA VIAGENS ROTA SUL", "servico", "4.1.05", "CC-201", True, 22),
    Fornecedor("66.666.666/0001-06", "POSTO ESTRADA REAL", "consumo", "4.1.06", "CC-501", True, 38),
    Fornecedor("77.777.777/0001-07", "NUVEM CLOUD BRASIL LTDA", "servico", "4.2.01", "CC-401", True, 36),
    Fornecedor("88.888.888/0001-08", "CONTABIL PRECISA SS", "servico", "4.2.02", "CC-101", True, 16),
    Fornecedor("99.999.999/0001-09", "LIMPA TUDO SERVICOS", "servico", "4.2.03", "CC-301", True, 24),
    Fornecedor("10.101.010/0001-10", "MIDIA VIVA PUBLICIDADE", "servico", "4.2.04", "CC-201", True, 20),
    Fornecedor("12.121.212/0001-11", "ESCOLA TECNICA APRENDER", "servico", "4.3.01", "CC-101", True, 10),
    Fornecedor("13.131.313/0001-12", "RESTAURANTE SABOR CASEIRO", "consumo", "4.3.02", "CC-301", True, 26),
    Fornecedor("14.141.414/0001-13", "PREDIAL REFORMAS EIRELI", "servico", "4.4.01", "CC-301", True, 14),
    Fornecedor("15.151.515/0001-14", "TECNOFIX ASSISTENCIA", "servico", "4.4.02", "CC-401", True, 15),
    Fornecedor("16.161.616/0001-15", "SEGURANCA ALFA PORTARIA", "servico", "4.2.03", "CC-301", True, 18),
    Fornecedor("17.171.717/0001-16", "AGUA MINERAL FONTE PURA", "consumo", "4.3.02", "CC-301", True, 20),
    Fornecedor("18.181.818/0001-17", "SOFTWARE LICENCAS BR", "servico", "4.2.01", "CC-401", True, 22),
    Fornecedor("19.191.919/0001-18", "TRANSPORTADORA CAMINHO", "servico", "4.1.06", "CC-501", True, 19),
    # ---- fornecedores de imobilizado: nunca podem virar despesa ----
    Fornecedor("20.202.020/0001-19", "MAQUINAS PESADAS INDUSTRIAL", "imobilizado", "1.2.01", "CC-301", True, 5),
    Fornecedor("21.212.121/0001-20", "MOVEIS CORPORATIVOS DELTA", "imobilizado", "1.2.02", "CC-101", True, 5),
    Fornecedor("23.232.323/0001-21", "INFOSHOP EQUIPAMENTOS", "imobilizado", "1.2.03", "CC-401", False, 8),
    Fornecedor("24.242.424/0001-22", "VEICULOS DO VALE SA", "imobilizado", "1.2.04", "CC-501", True, 4),
    # ---- ambíguos de propósito: o mesmo fornecedor muda de conta ----
    Fornecedor("25.252.525/0001-23", "DISTRIBUIDORA MULTI ITENS", "consumo", "4.1.04", "CC-101", False, 12),
    Fornecedor("26.262.626/0001-24", "CONSULTORIA HORIZONTE", "servico", "4.2.02", "CC-101", False, 10),
    Fornecedor("27.272.727/0001-25", "GRAFICA RAPIDA EXPRESS", "consumo", "4.2.04", "CC-201", False, 9),
    # ---- cauda longa: aparecem pouco, a regra nunca aprende sozinha ----
    Fornecedor("28.282.828/0001-26", "FLORICULTURA JARDIM", "consumo", "4.3.02", "CC-101", True, 2),
    Fornecedor("29.292.929/0001-27", "CHAVEIRO 24 HORAS", "servico", "4.4.01", "CC-301", True, 2),
    Fornecedor("30.303.030/0001-28", "TRADUTOR JURAMENTADO SS", "servico", "4.2.02", "CC-101", True, 2),
    Fornecedor("31.313.131/0001-29", "EVENTOS E BUFFET PRIME", "servico", "4.3.02", "CC-201", True, 2),
    Fornecedor("32.323.232/0001-30", "DEDETIZADORA SANEAR", "servico", "4.2.03", "CC-301", True, 2),
    Fornecedor("34.343.434/0001-31", "LOCADORA DE ANDAIMES", "servico", "4.4.01", "CC-301", True, 2),
    Fornecedor("35.353.535/0001-32", "CORREIO EXPRESSO CARGAS", "servico", "4.1.06", "CC-501", True, 3),
    Fornecedor("36.363.636/0001-33", "CLINICA OCUPACIONAL VIDA", "servico", "4.3.01", "CC-101", True, 2),
    # ---- fornecedores novos: entram no mes 1, sem nenhum historico ----
    Fornecedor("37.373.737/0001-34", "ENERGIA LIVRE COMERCIALIZADORA", "consumo", "4.1.01", "CC-301", True, 16, "2026-11"),
    Fornecedor("38.383.838/0001-35", "CONECTA LINK TELECOM", "servico", "4.1.02", "CC-401", True, 14, "2026-11"),
    Fornecedor("39.393.939/0001-36", "SUPRE MAIS DISTRIBUIDORA", "consumo", "4.1.04", "CC-101", True, 15, "2026-11"),
    Fornecedor("40.404.040/0001-37", "DEVCLOUD PLATAFORMAS", "servico", "4.2.01", "CC-401", True, 14, "2026-11"),
    Fornecedor("41.414.141/0001-38", "POSTO BOM CAMINHO", "consumo", "4.1.06", "CC-501", True, 13, "2026-11"),
    Fornecedor("42.424.242/0001-39", "BRILHO SERVICOS PREDIAIS", "servico", "4.2.03", "CC-301", True, 12, "2026-11"),
    Fornecedor("43.434.343/0001-40", "AGENCIA PONTO DE VISTA", "servico", "4.2.04", "CC-201", False, 12, "2026-11"),
    Fornecedor("45.454.545/0001-41", "EQUIPA TECH IMOBILIZADO", "imobilizado", "1.2.03", "CC-401", True, 10, "2026-11"),
]

FORNECEDOR_POR_CNPJ = {f.cnpj: f for f in FORNECEDORES}

_TEXTOS = {
    "4.1.01": ["conta de energia ref", "fatura energia eletrica", "ENERGIA UC"],
    "4.1.02": ["fatura link dedicado", "telefonia movel plano", "INTERNET FIBRA"],
    "4.1.03": ["aluguel sala comercial", "locacao imovel ref", "ALUGUEL MATRIZ"],
    "4.1.04": ["compra material escritorio", "resma papel e canetas", "SUPRIMENTOS ADM"],
    "4.1.05": ["passagem aerea equipe", "hospedagem visita cliente", "DIARIAS VIAGEM"],
    "4.1.06": ["abastecimento frota", "diesel s10 caminhao", "COMBUSTIVEL FROTA"],
    "4.2.01": ["assinatura mensal saas", "licenca plataforma cloud", "HOSPEDAGEM SERVIDOR"],
    "4.2.02": ["honorarios contabeis", "assessoria juridica mes", "HONORARIOS SS"],
    "4.2.03": ["servico limpeza mensal", "portaria e vigilancia", "CONSERVACAO PREDIAL"],
    "4.2.04": ["campanha midias sociais", "impulsionamento anuncio", "MATERIAL PROMOCIONAL"],
    "4.3.01": ["curso capacitacao equipe", "treinamento nr obrigatorio", "EXAME ADMISSIONAL"],
    "4.3.02": ["lanche reuniao equipe", "galao agua mineral", "CONFRATERNIZACAO"],
    "4.4.01": ["reparo hidraulico predio", "pintura sala reuniao", "MANUTENCAO PREDIAL"],
    "4.4.02": ["conserto impressora", "manutencao ar condicionado", "REPARO EQUIPAMENTO"],
    "1.2.01": ["aquisicao maquina industrial", "compra equipamento producao"],
    "1.2.02": ["compra mesas e cadeiras", "armario de aco escritorio"],
    "1.2.03": ["notebook para equipe", "compra 3 monitores", "servidor de rack"],
    "1.2.04": ["aquisicao veiculo utilitario", "compra van entregas"],
}

_FAIXAS = {
    "4.1.01": (400, 4200), "4.1.02": (180, 2600), "4.1.03": (3200, 9800),
    "4.1.04": (60, 900), "4.1.05": (350, 6200), "4.1.06": (150, 3800),
    "4.2.01": (99, 7400), "4.2.02": (900, 6800), "4.2.03": (800, 5600),
    "4.2.04": (300, 8200), "4.3.01": (200, 4400), "4.3.02": (40, 1500),
    "4.4.01": (180, 5200), "4.4.02": (120, 3100), "1.2.01": (8000, 60000),
    "1.2.02": (1400, 12000), "1.2.03": (900, 22000), "1.2.04": (45000, 130000),
}


def _sujar(rnd, texto, despesa_id):
    """Deixa a descrição parecida com a que chega no ERP de verdade."""
    escolha = rnd.random()
    if escolha < 0.25:
        return "{} NF {}".format(texto.upper(), rnd.randint(1000, 99999))
    if escolha < 0.45:
        return "  {}   -  ref {}/2026 ".format(texto, rnd.randint(1, 12))
    if escolha < 0.60:
        return "{} {}".format(texto, despesa_id.lower())
    if escolha < 0.72:
        return texto.upper().replace("A", "A.")
    return texto


def _sorteia_fornecedor(rnd, competencia):
    """Sorteia um fornecedor entre os que já existiam na competência."""
    ativos = [f for f in FORNECEDORES if f.desde <= competencia]
    total = sum(f.peso for f in ativos)
    alvo = rnd.uniform(0, total)
    acumulado = 0
    for f in ativos:
        acumulado += f.peso
        if alvo <= acumulado:
            return f
    return ativos[-1]


def _conta_do_lancamento(rnd, fornecedor):
    """Escolhe a conta "verdadeira" do lançamento.

    Fornecedor consistente sempre cai na conta típica. Fornecedor marcado
    como inconsistente troca de conta em parte dos lançamentos — são os
    casos ambíguos que a regra determinística nunca vai conseguir fechar.
    """
    if fornecedor.consistente or rnd.random() > 0.35:
        return fornecedor.conta_tipica
    alternativas = {
        "1.2.03": ["1.2.01", "1.2.02"],
        "4.1.04": ["4.2.04", "4.3.02"],
        "4.2.02": ["4.3.01", "4.2.01"],
        "4.2.04": ["4.1.04", "4.3.02"],
    }
    opcoes = alternativas.get(fornecedor.conta_tipica, ["4.1.04"])
    return rnd.choice(opcoes)


def gerar_base(quantidade=2000, seed=20261204):
    """Gera a base fictícia completa, dividida em três competências.

    Devolve `(historico, mes1, mes2)`. O histórico é o passado já auditado
    que alimenta as regras determinísticas; mês 1 e mês 2 são o que o robô
    tem de classificar.
    """
    rnd = random.Random(seed)
    despesas = []
    fatias = [
        ("2026-10", int(quantidade * 0.5)),
        ("2026-11", int(quantidade * 0.25)),
        ("2026-12", quantidade - int(quantidade * 0.5) - int(quantidade * 0.25)),
    ]
    contador = 0
    for competencia, n in fatias:
        for _ in range(n):
            contador += 1
            fornecedor = _sorteia_fornecedor(rnd, competencia)
            conta_certa = _conta_do_lancamento(rnd, fornecedor)
            despesa_id = "D{:05d}".format(contador)
            texto = rnd.choice(_TEXTOS[conta_certa])
            piso, teto = _FAIXAS[conta_certa]
            valor = round(rnd.uniform(piso, teto), 2)
            if conta_certa.startswith("1.") and valor < 1300:
                valor = round(valor + 1300, 2)
            despesas.append(
                Despesa(
                    id=despesa_id,
                    competencia=competencia,
                    cnpj=fornecedor.cnpj,
                    fornecedor=fornecedor.nome,
                    descricao=_sujar(rnd, texto, despesa_id),
                    valor=valor,
                    conta_correta=conta_certa,
                    centro_correto=fornecedor.centro_tipico,
                )
            )
    por_competencia = {c: [] for c, _ in fatias}
    for d in despesas:
        por_competencia[d.competencia].append(d)
    return por_competencia["2026-10"], por_competencia["2026-11"], por_competencia["2026-12"]
