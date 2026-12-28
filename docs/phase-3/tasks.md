# Entregas da parte independente da fase 3

## Avaliador técnico IA autorizado para aprendizado

Entregues a [revisão científica por subagente](ai-specialist-review-v1.md),
54 análises/216 notas e justificativas, e a [concordância IA–IA](ai-agreement-v1.md).
Os critérios do juiz não foram demonstrados; a revisão do processo foi favorável
com ressalvas para aprendizado. Os dois lotes novos seguem em execução e as
referências de fatores/Recall@K continuam sem anotações. Ver
[escopo e validação](ai-validation-learning-v1.md).

## Continuação integral — phase3-local.v1

| Tarefa | Situação/evidência |
| --- | --- |
| Inventário, baseline e preservação | 262 testes antes; 27 hashes v3 e verificador histórico conferidos |
| Protocolo e preços locais | Registrado antes das novas chamadas; critérios humanos propostos, sem aprovação inventada |
| Integrações reais | Chamada única e juiz local via TDD; grafo controlado usa BudgetedInference real |
| Quatro braços na coorte418 | Baseline/v3 reproduzidos; novos braços iniciados, ainda não declarados completos |
| Revisão especializada | Pacote54 pronto,18 ajuste/36 confirmação; faltam julgamentos e anotações reais |
| Calibração | Juiz iniciado; sem humanos não estabelecida; não seleciona versões |
| Reprodução e revisão | Scripts offline e revisão científica disponíveis; proveniência corrigida com 24 regressões e identidade do juiz com 19 testes |
| Fechamento | Bloqueado por critérios obrigatórios pendentes; não marcar fase encerrada |

Comandos, evidência e limitações no [registro atual](continuation-local-v1.md).
O usuário [aprovou os critérios do piloto](decisions-local-v1.md) e confirmou
que ainda não há especialista disponível. Não substituir essa entrada por IA.
Tabela histórica abaixo não substitui o estado desta continuação.

## Atualização de situação — 27/12/2026

A fase 2 foi **encerrada para pesquisa**, com revisão independente favorável com
ressalvas. O v3 processou 418/418 relatos: 18 publicações (4,31%), 400 revisões e
zero falhas técnicas. Macro F1 0,017194, inferior ao baseline 0,309070; accuracy
7/418. Isso demonstra funcionamento limitado, sem aprovação operacional.
A [auditoria final](../phase-2/review-functional-v3-final.md) conferiu resultados,
métricas e preservação. Os 417 relatos do teste final continuam reservados e os
cinco ADRs continuam Proposed.

O fechamento/auditoria do v3 deixou de ser dependência pendente. A fase 3 permanece
aberta: falta executar o protocolo comparativo, obter avaliações especializadas e
confirmar a calibração do juiz. O [checklist de fechamento](completion.md) separa
essas entregas das responsabilidades da fase 4. Esta atualização documental não
registra nova execução, autorização de gasto ou aceite de ADR.

| Responsável | Arquivos exclusivos | Situação |
| --- | --- | --- |
| FinOps | `hazard_ops/finops.py`, `tests/test_ops_finops.py` | Entregues: ledger, preços, cache, adaptadores e 43 testes |
| Avaliações | `hazard_ops/evaluation.py`, `tests/test_ops_evaluation.py` | Entregues: nível 1, formulários, concordância, fatores/recuperação e 40 testes |
| Principal | Demais arquivos novos, documentação e integração | Entregues: telemetria, custos offline, comparação, tarefas do juiz, CLI, demonstração e 23 testes |
| Revisão independente | Leitura dos módulos do principal, sem escrita | Achados de vínculo de configuração e validação/aliases de uso corrigidos e cobertos por regressão |

Resultado integrado: 106 testes novos e 156 anteriores, total de 262 passando.
Nenhum agente alterou os fontes congelados do worker, contratos, dados ou ensaios
da fase 2. O [registro de validação](execution.md) apresenta comandos e limitações.

## Pendências atuais para a continuação

- Registrar/autorizar novo experimento real comparando as alternativas.
- Definir preços/teto efetivos, critérios de aceite e tolerância de regressão.
- Obter julgamentos especializados e confirmar a calibração do juiz.
- Decidir serviços externos e validar tratamento de dados, credenciais e operação.
- Implementar coordenação financeira durável entre processos junto da fila na fase 4;
  não é bloqueador do fechamento local/de pesquisa da fase 3.
