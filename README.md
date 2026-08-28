# classificador-despesas

Classificação de despesas em conta contábil e centro de custo com um motor
híbrido: **regra determinística primeiro, IA só no resto, humano no que sobrar** —
e restrições contábeis duras que nenhum palpite de modelo consegue furar.

## O problema

Todo fechamento mensal tem a mesma cena: uma planilha com centenas de notas
saídas do ERP, cada uma com um fornecedor, uma descrição escrita por quem
lançou (em caixa alta, com o número da nota grudado no texto, abreviada) e um
valor. Alguém tem de dizer, uma a uma, em qual conta do plano de contas aquilo
entra e a qual centro de custo pertence. É repetitivo, é chato, e é *auditável*:
seis meses depois um auditor pode apontar para um lançamento e perguntar por
que ele foi parar naquela conta.

A tentação óbvia é jogar tudo num LLM. O problema é que a maior parte desse
trabalho não é classificação nenhuma — é repetição. A conta de energia da mesma
concessionária foi lançada na mesma conta nos últimos 40 meses. Mandar isso para
um modelo é pagar por token para redescobrir uma coisa que já está escrita no
razão. E o modelo, ainda por cima, pode mudar de ideia.

Este projeto inverte a ordem. Primeiro uma regra de duas linhas resolve o
fornecedor que sempre foi a mesma coisa. Só o que sobra chega perto de um
modelo. E o que o modelo devolve ainda passa por seis restrições contábeis: quem
as viola é rejeitado com confiança 0.97 do mesmo jeito que seria com 0.31.

## Como funciona

O motor (`classificador/motor.py`) roda em camadas, nesta ordem:

1. **Regra determinística** (`regras.py`) — um fornecedor com pelo menos 5
   lançamentos no histórico fechado e 90% deles na mesma conta vira regra.
   Confiança 1.0, nenhum token gasto, motivo auditável ("38 de 40 lançamentos
   anteriores na conta 4.1.01").
2. **IA** (`ia.py`) — só para o que a regra não cobriu. Fica atrás da interface
   `ClassificadorIA`: em produção, `ClassificadorHTTP` (urllib da stdlib);
   por padrão e sempre nos testes, `ClassificadorSimulado`, determinístico e
   sem socket.
3. **Restrições contábeis** (`restricoes.py`) — aplicadas a regra e IA por
   igual, antes do lançamento:
   - R1/R5: conta e centro de custo têm de existir;
   - R2: conta transitória não aceita lançamento automático;
   - R3: fornecedor de ativo imobilizado nunca vira conta de resultado;
   - R4: despesa acima de R$ 5.000 exige centro de custo;
   - R6: conta patrimonial abaixo do limite de imobilização (R$ 1.200) não passa.
4. **Confiança mínima** (0.80) — abaixo disso, fila humana, com o motivo escrito.
5. **Aprendizado do feedback** — duas correções humanas concordantes para o
   mesmo fornecedor viram regra nova. A fila encolhe sozinha. Fornecedor que
   muda de conta a cada nota nunca vira regra, e é correto que continue na fila.
6. **Rastreabilidade** — todo lançamento guarda origem (`regra`/`ia`/`humano`),
   confiança, motivo, restrição violada e a trilha passo a passo.

## Como rodar

```bash
python demo.py                              # dois meses de despesas, ponta a ponta
python -m unittest discover -s tests -v     # 44 testes, nenhum tocando rede
python dados/gerar_amostra.py               # amostra CSV da base fictícia
```

Python 3.11+, biblioteca padrão apenas — sem `pip install`.

Para plugar um modelo de verdade, basta exportar `CLASSIFICADOR_LLM_URL` e
`CLASSIFICADOR_LLM_KEY`; sem elas o `classificador_padrao()` devolve o simulado.

## O que o demo mostra (números reais da última execução)

- 2.000 despesas fictícias com seed fixa: 1.000 de histórico auditado, 500 no
  mês 1 e 500 no mês 2.
- Mês 1: 72,6% resolvido por regra, 24,0% por IA, 3,4% na fila humana.
- 9 palpites da IA rejeitados por restrição contábil — 6 deles com confiança
  igual ou acima do limiar.
- Fila resolvida gerou 3 regras novas; mês 2 cai para 7 itens na fila
  (queda de 58,8%) e 92 chamadas de modelo contra 137.

## Decisões de projeto

- **A regra vem antes da IA, não depois.** É o inverso do que costuma ser
  vendido, e é o que faz o custo ficar de pé: em mês 1, 363 das 500 despesas
  nunca chegaram perto de um modelo.
- **A restrição contábil não negocia com confiança.** Um palpite bem justificado
  que quebra a natureza do fornecedor é pior que um palpite óbvio errado, porque
  passa despercebido no review.
- **A fila humana é produto, não plano B.** Cada item carrega por que caiu ali,
  e o que sai dela realimenta as regras.
- **O simulado é o padrão.** O modo com rede existe, mas nenhum teste o exercita
  — há um teste que substitui `socket.socket` e prova que o pipeline não abre
  conexão nenhuma.
- **Base suja de propósito.** Descrições em caixa alta, ref grudada, fornecedores
  ambíguos e fornecedores novos sem histórico: sem isso o resultado é bonito
  demais para significar alguma coisa.

## Limitações

- A base, os fornecedores, os CNPJs e o plano de contas são fictícios. O plano
  de contas real de uma empresa tem centenas de contas e regras fiscais que
  este projeto não modela (rateio, competência x caixa, impostos recuperáveis).
- O `ClassificadorSimulado` é um classificador por pistas, não um LLM: ele imita
  o formato da resposta e o comportamento de confiança, não a capacidade.
- O aprendizado por feedback é por fornecedor. Fornecedor que legitimamente
  compra coisas de naturezas diferentes exigiria uma chave mais fina
  (fornecedor + palavra-chave da descrição, por exemplo).
- Não há persistência: as regras aprendidas vivem em memória durante a execução.

## Por que isso importa numa vaga de RPA

Porque o pedido que chega é sempre "usa IA para classificar isso aí", e a
resposta que separa quem já fez de quem não fez é: mede primeiro quanto do
volume é repetição pura. O trabalho que aparece aqui — desenhar a ordem das
camadas, colocar o modelo atrás de uma interface, escrever as restrições de
negócio como código testável, tratar a fila humana como fonte de aprendizado e
deixar tudo rastreável para auditoria — é exatamente o que uma automação de
processo financeiro precisa para entrar em produção e continuar lá.
