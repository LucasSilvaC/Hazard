# Validação da parte independente da fase 3

Avaliação didática por IA autorizada posteriormente: subagente concluiu
54 casos/216 notas cegas ao juiz local, com fontes NASA/FAA/Zheng, justificativas
e hashes. A [comparação IA–IA](ai-agreement-v1.md) foi reproduzida duas vezes com
manifestos idênticos; oito matrizes/concordâncias/kappas recomputadas por
aritmética separada. 354 testes passaram em 27,71 s, Ruff/compileall/pip check.
O [parecer](ai-specialist-review-v1.md) é favorável com ressalvas para aprendizado;
critérios de concordância do juiz não demonstrados. Arquivos humanos preservados.

Execução nova em 27/12/2026: ver [continuação real](continuation-local-v1.md).
Validação final da continuação após corrigir proveniência: **309 testes passaram
em 27,75 s**, Ruff/compileall/pip check passaram. O usuário aprovou os critérios
do piloto e informou indisponibilidade de especialista; [decisão registrada](decisions-local-v1.md).

Última validação, incluindo integridade do juiz e pacote adicional: **350 testes
passaram em19,53 s**; Ruff, compileall e pip check passaram. 80 links em16
documentos conferidos sem quebra. Os lotes integrais continuam em execução;
essa validação não representa conclusão dos experimentos ou calibração humana.
Baseline reexecutado:262 testes; após adaptadores novos:285 testes, Ruff,
compileall e pip check passaram. Isso é evidência nova, separada do registro
histórico abaixo. Novos lotes reais iniciados; não declarados completos.

26/12/2026. Entrega local descrita no [escopo](spec.md) e no [plano](plan.md).
A fase 3 completa permanece aberta. O fechamento funcional da fase 2 não foi
reavaliado nesta janela.

Atualização documental de 27/12/2026: a fase 2 foi registrada como encerrada para
pesquisa, com ressalvas, na [auditoria final do v3](../phase-2/review-functional-v3-final.md).
Isso remove a dependência de fechamento/auditoria do v3, mas não muda as evidências
históricas abaixo: esta entrega da fase 3 usou demonstração sintética e não
executou benchmark real ou calibração do juiz. As [pendências atuais](completion.md)
continuam abertas. Nenhum teste foi reexecutado nesta atualização documental.

## Implementação e testes

Foram acrescentados o pacote `hazard_ops` e seus testes, com TDD nas interfaces
novas. Os ciclos observados incluíram ausência de métricas/contagens, consumo
desconhecido, bloqueio de orçamento, cache, concordância, tarefas do juiz e
vinculação de configurações. Testes sintéticos exercitam o grafo real existente
com clientes sem rede; não são medidas da qualidade do motor em ASRS.

Comandos executados da raiz:

```powershell
$env:PYTHONPATH = 'apps/ai-worker;evaluation'
& apps/ai-worker/.venv/Scripts/python.exe -m pytest apps/ai-worker/tests evaluation/tests -q
& apps/ai-worker/.venv/Scripts/python.exe -m ruff check apps/ai-worker/hazard_ops apps/ai-worker/tests/test_ops_*.py
& apps/ai-worker/.venv/Scripts/python.exe -m compileall -q apps/ai-worker/hazard_ops
& apps/ai-worker/.venv/Scripts/python.exe -m pip check
```

| Verificação | Resultado observado |
| --- | --- |
| Baseline anterior às mudanças | 156 testes passaram em 28,75 s |
| Suíte integrada final | 262 testes passaram em 12,61 s; 106 novos |
| Ruff | Passou nos módulos e testes novos |
| compileall | Passou no pacote novo |
| pip check | Nenhuma dependência quebrada |
| Dez comandos de CLI | Todos passaram em processos novos |
| Reprodução | Cinco relatórios iguais após remover os campos adicionais de hashes de entrada/fontes |
| Links locais | 41 links conferidos antes deste registro; nova documentação conferida ao finalizar |

Os comandos `demo`, `evaluate`, `telemetry`, `cost`, `compare`, `review-template`,
`judge-template`, `agreement`, `factor-score` e `retrieval-score` foram executados
de `apps/ai-worker/` com a venv existente. Artefatos finais estão em
`.runtime/phase3-final-20261226/`, diretório local ignorado pelo Git. A reprodução
usa os comandos do [README](README.md) em destino novo.

A demonstração financiada produziu um resultado mecanicamente completo, uma
revisão e uma falha técnica com consumo desconhecido, mantendo o custo total
indisponível. Sem saldo, os três relatos foram encaminhados, com zero chamadas
ao provedor. As duas tabelas de resultados usam a mesma coorte sintética.
Os formulários de julgamento permaneceram sem notas; a cobertura pareada zero
não é apresentada como calibração. Exemplos explícitos de fatores e relevância
verificaram F1 de 2/3 e Recall@2 de 1/2, apenas para o cálculo com anotações fictícias.

## Preservação

O manifesto congelado `asrs-maintenance-engine-functional-v3-protocol.json` foi
confrontado com a árvore: **27 hashes de fontes/configuração/protocolo idênticos**.
O hash do artefato baseline também coincide com o registrado no congelamento.

Foi executado, sem fornecer resultados novos para inspeção:

```powershell
& apps/ai-worker/.venv/Scripts/python.exe apps/ai-worker/scripts/verify_functional.py --output apps/ai-worker/.runtime/phase3-validation-20261226/preservation.json
```

Resultado: 16 hashes protegidos e dez fontes do baseline preservados; hashes dos
JSONLs legados v1/v2 preservados; cinco ADRs Proposed; índice 1.254 × 384 íntegro,
SHA-256 `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`.
O verificador usa leitura mecânica de integridade e não executa consulta ou
embedding. Nenhum resultado real do v3 foi lido ou pontuado pelas novas ferramentas.

## Revisão e limites

A revisão de segurança concentrou-se em reservas concorrentes, validação das
entradas e exportação de conteúdo sensível. A leitura independente identificou
vínculo incompleto entre configuração da avaliação e telemetria; o comparador
agora confere os hashes de cada execução e recompõe os estados dos registros.
Também foram corrigidos aliases de tokens inconsistentes e uso malformado que
escapava da mensagem sanitizada da CLI. Os casos têm testes de regressão.
A revisão final independente não encontrou bloqueadores materiais nos módulos
de custo, comparação, tarefas do juiz e CLI.

Não foram executados benchmark real novo, chamadas pagas, juiz LLM, julgamento
especializado, implantação ou integração com Langfuse/LiteLLM. Ledger/cache ficam
em memória por processo; custos são estimativas por tokens, sem fatura conciliada.
Esses limites e as dependências abertas estão no [README](README.md) e no
[protocolo futuro](protocol.md). A entrega valida infraestrutura, não aptidão operacional.
