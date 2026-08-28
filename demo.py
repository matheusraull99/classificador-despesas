# -*- coding: utf-8 -*-
"""Demo ponta a ponta: dois meses de despesas passando pelo motor híbrido.

Roda em modo simulado por padrão — nenhuma chamada de rede. Mostra a
proporção regra/IA/humano, as restrições contábeis barrando a IA, a fila
encolhendo no segundo mês e a trilha de auditoria de um lançamento.
"""

from collections import Counter

from classificador.base import FORNECEDOR_POR_CNPJ, gerar_base
from classificador.ia import classificador_padrao
from classificador.motor import CONFIANCA_MINIMA, MotorHibrido
from classificador.plano import (
    LIMITE_EXIGE_CENTRO_CUSTO,
    LIMITE_IMOBILIZACAO,
    PLANO_DE_CONTAS,
)
from classificador.regras import MIN_DOMINANCIA, MIN_OCORRENCIAS, MotorDeRegras

def titulo(texto):
    print("\n--- {} ---".format(texto))


def ok(msg):
    print("[OK] " + msg)


def warn(msg):
    print("[WARN] " + msg)


def erro(msg):
    print("[ERRO] " + msg)


def nota(msg):
    print("     " + msg)


def plural(n, singular, plural_):
    return "{} {}".format(n, singular if n == 1 else plural_)


def resumo_restricoes(fila):
    return Counter(l.restricao_violada for l in fila if l.restricao_violada)


def main():
    print("classificador-despesas — a regra resolve o volume; a IA so o que sobra")

    titulo("1. base ficticia com seed fixa")
    historico, mes1, mes2 = gerar_base()
    total = len(historico) + len(mes1) + len(mes2)
    ok("{} despesas geradas, {} fornecedores, {} contas no plano".format(
        total, len(FORNECEDOR_POR_CNPJ), len(PLANO_DE_CONTAS)))
    ok("historico auditado 2026-10: {} lancamentos ja fechados".format(len(historico)))
    ok("a classificar: 2026-11 com {} e 2026-12 com {}".format(len(mes1), len(mes2)))
    nota("descricoes sujas de proposito: '{}'".format(mes1[3].descricao.strip()[:60]))

    titulo("2. camada 1 — regras deterministicas a partir do historico")
    regras = MotorDeRegras()
    criadas = regras.aprender_do_historico(historico)
    ok("{} fornecedores viraram regra: >= {} lancamentos e >= {:.0f}% na mesma conta".format(
        criadas, MIN_OCORRENCIAS, MIN_DOMINANCIA * 100))
    nota("a regra inteira e uma consulta ao passado — zero token, zero latencia")

    titulo("3. camada 2 — IA atras de interface")
    classificador, modo = classificador_padrao()
    if modo == "SIMULADO":
        warn("sem CLASSIFICADOR_LLM_URL/KEY no ambiente — classificador SIMULADO, 0 chamadas")
    else:
        ok("classificador HTTP configurado")
    ok("confianca minima para lancar sem humano: {:.2f}".format(CONFIANCA_MINIMA))
    motor = MotorHibrido(classificador, regras)

    titulo("4. mes 1 (2026-11) — quem resolveu o que")
    r1 = motor.processar(mes1)
    b1 = {d.id: d for d in mes1}
    fila1 = len(r1.fila)
    ok("regra   : {:>3} de {} = {:.1f}% do volume, confianca 1.00".format(
        r1.por_origem()["regra"], r1.total, r1.proporcao("regra")))
    ok("IA      : {:>3} de {} = {:.1f}% — so o que a regra nao cobriu".format(
        r1.por_origem()["ia"], r1.total, r1.proporcao("ia")))
    warn("fila humana: {:>3} de {} = {:.1f}%".format(
        r1.por_origem()["fila"], r1.total, r1.proporcao("fila")))
    nota("{} chamadas ao classificador — {} despesas nunca chegaram perto de um modelo".format(
        r1.chamadas_ia, r1.por_origem()["regra"]))

    titulo("5. restricoes contabeis barrando a IA")
    contagem = resumo_restricoes(r1.fila)
    rotulos = {
        "R2": "conta transitoria nao aceita lancamento automatico",
        "R3": "fornecedor de imobilizado nao vira conta de resultado",
        "R4": "acima de R$ {:.0f} exige centro de custo".format(LIMITE_EXIGE_CENTRO_CUSTO),
        "R6": "abaixo de R$ {:.0f} nao imobiliza".format(LIMITE_IMOBILIZACAO),
    }
    for codigo, vezes in sorted(contagem.items()):
        erro("{} rejeitou {} — {}".format(
            codigo, plural(vezes, "palpite", "palpites"), rotulos.get(codigo, codigo)))
    barrados_altos = [l for l in r1.fila if l.restricao_violada and l.confianca >= CONFIANCA_MINIMA]
    erro("{} desses palpites tinham confianca >= {:.2f} e foram rejeitados assim mesmo".format(
        len(barrados_altos), CONFIANCA_MINIMA))
    if barrados_altos:
        exemplo = barrados_altos[0]
        nota("{} {} | R$ {:.2f} | confianca {:.2f}".format(
            exemplo.despesa_id, exemplo.fornecedor[:34], exemplo.valor, exemplo.confianca))
        nota(exemplo.motivo[:88])
    sem_restricao = [l for l in r1.fila if not l.restricao_violada]
    warn("{} foram para a fila so por confianca baixa (< {:.2f})".format(
        len(sem_restricao), CONFIANCA_MINIMA))

    titulo("6. o humano resolve a fila — e a correcao vira regra")
    aprendidas = motor.resolver_fila(r1, b1)
    ok("{} itens revisados pelo contador, origem gravada como 'humano'".format(fila1))
    for regra in aprendidas:
        fornecedor = FORNECEDOR_POR_CNPJ[regra.cnpj]
        ok("regra nova: {} -> {} ({} correcoes concordantes)".format(
            fornecedor.nome[:32], regra.conta, regra.motivo.split()[0]))
    ok("motor de regras agora tem {} regras ({} do historico, {} do feedback)".format(
        len(regras.regras), regras.total_por_origem()["historico"],
        regras.total_por_origem()["feedback"]))
    nota("fornecedor que muda de conta a cada nota nunca vira regra — e correto que fique na fila")

    titulo("7. mes 2 (2026-12) — a mesma base, a fila menor")
    r2 = motor.processar(mes2)
    b2 = {d.id: d for d in mes2}
    ok("regra   : {:>3} de {} = {:.1f}%  (mes 1: {:.1f}%)".format(
        r2.por_origem()["regra"], r2.total, r2.proporcao("regra"), r1.proporcao("regra")))
    ok("IA      : {:>3} de {} = {:.1f}%  (mes 1: {:.1f}%)".format(
        r2.por_origem()["ia"], r2.total, r2.proporcao("ia"), r1.proporcao("ia")))
    fila2 = len(r2.fila)
    queda = round(100.0 * (fila1 - fila2) / fila1, 1) if fila1 else 0.0
    ok("fila humana: {} -> {} itens, queda de {:.1f}% sem trocar de modelo".format(
        fila1, fila2, queda))
    ok("chamadas ao classificador: {} -> {}".format(r1.chamadas_ia, r2.chamadas_ia))
    for codigo, vezes in sorted(resumo_restricoes(r2.fila).items()):
        erro("{} rejeitou {} no mes 2 — as restricoes nao afrouxam".format(
            codigo, plural(vezes, "palpite", "palpites")))

    titulo("8. rastreabilidade — o que a auditoria pergunta")
    exemplo = next(l for l in r2.lancamentos if l.origem == "ia")
    print("     lancamento {} | {} | R$ {:.2f}".format(
        exemplo.despesa_id, exemplo.fornecedor[:32], exemplo.valor))
    print("     conta {} | centro {} | origem {} | confianca {:.2f}".format(
        exemplo.conta, exemplo.centro, exemplo.origem.upper(), exemplo.confianca))
    for passo in exemplo.trilha:
        nota("  " + passo[:86])
    revisado = next((l for l in r1.lancamentos if l.origem == "humano"), None)
    if revisado:
        print("     lancamento {} | origem HUMANO | restricao {}".format(
            revisado.despesa_id, revisado.restricao_violada or "-"))
        for passo in revisado.trilha:
            nota("  " + passo[:86])

    titulo("resumo")
    auto1 = r1.proporcao("regra") + r1.proporcao("ia")
    ok("mes 1: {:.1f}% automatico ({:.1f}% regra + {:.1f}% IA), {:.1f}% humano".format(
        auto1, r1.proporcao("regra"), r1.proporcao("ia"), r1.proporcao("humano")))
    ok("acuracia do que foi lancado sem humano: regra {:.1f}% | IA {:.1f}%".format(
        r1.acuracia_automatica(b1, "regra"), r1.acuracia_automatica(b1, "ia")))
    ok("mes 2: regra {:.1f}%, IA {:.1f}%, humano {:.1f}% — acuracia IA {:.1f}%".format(
        r2.proporcao("regra"), r2.proporcao("ia"), r2.proporcao("fila"),
        r2.acuracia_automatica(b2, "ia")))
    ok("{} lancamentos classificados, {} chamadas de modelo, 0 chamadas de rede".format(
        r1.total + r2.total, r1.chamadas_ia + r2.chamadas_ia))


if __name__ == "__main__":
    main()
