# Revisão independente — fase 2

**Veredicto final: Sound with caveats para infraestrutura e comparação descritiva.** Os três problemas iniciais e a exposição de metadados ao modelo foram corrigidos e revalidados independentemente. Os dois lotes completos foram conferidos e as métricas recomputadas. O lote estrito v2 tem **0/418 conclusões publicadas**: classificação e extração útil continuam sem demonstração. **A fase 2 permanece aberta**, sem aprovação operacional.

Revisão em contexto independente com as skills `security-audit`, `architect-review` e `scientific-review`. Escopo: contratos, publicação de evidências, término do grafo, fronteira HTTP local, recuperação, retomada de lotes e integridade da comparação. Gates de dados, ML e avaliação aplicados à implementação de pesquisa; a comparação quantitativa final foi conferida a partir dos resultados reais completos. Sem análise causal ou avaliação especializada de fatores.

## Achados enviados para correção

| Achado | Evidência reproduzida | Correção solicitada | Estado |
| --- | --- | --- | --- |
| Instâncias mutadas podem escapar da conformidade | Em `contracts.py`/`validation.py`, construir uma `AnalysisProposal`, alterar `classification.evidence[0].quote` para `""` e chamar `validate_proposal` retornou `valid=True`, sem issues. `model_validate` reaproveita instâncias sem revalidar por padrão. | `Contract` agora revalida instâncias, inclusive aninhadas. A mesma reprodução retorna `schema_invalid`; regressão incluída. | Resolvido e revalidado |
| Limites aceitam tipos incompatíveis | `GraphConfig(provider_retries=1.5)`, `GraphConfig(max_corrections=True)` e `GenerationConfig(num_ctx=16384.5)` foram aceitos. Um float em retries quebra o `range` em execução. | Campos inteiros agora rejeitam floats/bools antes da execução. As três reproduções foram repetidas e rejeitadas. | Resolvido e revalidado |
| CLI descarta proveniência do avaliador | O ramo `score` substituía `report["reproducibility"]` pelo ambiente corrente, perdendo manifesto, hash do baseline e configuração homogênea do lote. | CLI agora mescla os metadados. Teste de integração com corpus sintético verifica preservação de manifesto, baseline, modelo e índice. | Resolvido e revalidado |

Nenhuma implementação foi alterada pelo revisor. Os achados são de conformidade, execução e rastreabilidade; não foi observado vazamento de rótulos/sinopses no caminho inspecionado entre corpus, índice e prompt.

## Verificações executadas

- Leitura integral dos contratos, validadores, grafo, cliente local, embeddings, corpus, recuperação, batch, CLI, configuração e testes correspondentes; comparação com o protocolo e ADRs 0003/0004/0005.
- `apps/ai-worker/.venv/Scripts/python -m pytest tests/test_contracts.py tests/test_retrieval.py tests/test_graph.py tests/test_provider.py tests/test_cli.py tests/test_batch.py -q`, a partir do worker: **74 passaram** na primeira conferência.
- `apps/ai-worker/.venv/Scripts/python -m ruff check hazard_worker tests`, a partir do worker: **passou** na primeira conferência.
- Após as correções, `.venv/Scripts/python -m pytest -q` no worker: **111 passaram**; Ruff e `compileall -q hazard_worker`: **passaram**. Inclui o teste integrado do comando `score`.
- `python -m pytest -q` em `evaluation/`: **33 passaram**, em execução independente de regressão da fase 1.
- Reproduções sintéticas independentes dos dois primeiros achados, sem chamadas de inferência.
- Comparação de SHA-256 dos 16 arquivos no snapshot inicial de preservação: **zero alterações** em dados, taxonomia, partições, fontes/testes de avaliação e artefato do baseline.
- Conferência dos cinco ADRs: todos mantêm `Proposed`.
- Conferência independente do índice real, sem chamar `embed` ou emitir consultas: **1.254 relatos e 1.252 grupos de desenvolvimento**, matriz **1.254 × 384**, vetores finitos e normalizados. IDs coincidem exatamente com desenvolvimento; há zero IDs de calibração/teste e zero grupos de teste. O carregamento verificou hashes dos três artefatos e identidades contra o corpus atual. SHA-256 do índice: `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`. Embeddings: `all-minilm:22m`, digest `1b226e2802dbb772b5fc32a58f103ca1804ef7501331012de126ab22f67475ef`, Ollama `0.40.26`, chunks 400/overlap 80.
- Conferência dos três casos reais do smoke Qwen3 8B em `.runtime/reference-qwen3-8b.jsonl`: IDs **1000806, 1001400 e 1003311**, exatamente os três primeiros ACNs da calibração na ordem fixada. São três respostas reais com uso retornado, três encaminhamentos `ambiguous`, zero erros técnicos e zero fatores nas candidatas. As propostas passam as checagens mecânicas; os vizinhos pertencem exclusivamente ao desenvolvimento e não incluem o próprio caso/grupo. Essa execução demonstra integração e encaminhamento, sem demonstrar classificação ou extração útil.
- Conferência da execução real do exemplo sintético com Qwen3 0.6B: uma entrada identificada como `synthetic-maintenance-1`, encaminhada para revisão. Continua sendo demonstração de infraestrutura, sem evidência especializada.

## Emenda por recursos

O [protocolo](plan.md) registra uma emenda de Qwen3 8B para `qwen3:0.6b` na comparação completa, motivada pela memória disponível e anterior à observação dos acertos do modelo menor. O smoke 8B permanece separado. A configuração fixada do lote menor preserva índice, prompt, limites e critérios; digest `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435`, Ollama `0.40.26`. A emenda é um desvio explícito do plano inicial, sem aceite de modelo para produção e sem autorizar seleção posterior por resultado. O teste de homogeneidade impede agregar resultados dos dois modelos na mesma comparação.

## Limites já identificados

O timeout configurado vale por requisição HTTP; ele não é um SLA nem um teto único de duração por análise. Uma nova tentativa após timeout pode repetir trabalho que ainda esteja executando no servidor, pois este adapter não oferece idempotência nem cancelamento remoto. A retomada JSONL evita repetir resultados já gravados, sem prometer execução exatamente uma vez após queda entre inferência e gravação.

A validação literal não julga sustentação semântica, causalidade ou concordância com um especialista. Casos sintéticos demonstram infraestrutura e encaminhamento, sem validar fatores reais. O recorte histórico selecionado exclui casos ambíguos na fase 1 e não representa uma fila operacional. Qualidade de recuperação exige julgamentos de relevância; este índice por embeddings, isoladamente, não demonstra essa qualidade.

Os campos de proveniência e tentativas são objetos genéricos no JSON Schema v1; sua estrutura emitida pelo runtime e os validadores executáveis também fazem parte da fronteira. Um consumidor futuro não deve substituir essas verificações por validação isolada de JSON Schema.

## Critério funcional ainda necessário

A conferência integral do lote estrito e das métricas foi concluída na seção final abaixo. Permanece necessário demonstrar classificação e extração útil em novo experimento explicitamente definido, sem ajuste silencioso da configuração ou seleção pelos resultados desta calibração. Qualidade semântica exige avaliação especializada; qualidade de recuperação exige julgamentos de relevância. Nenhuma dessas pendências é resolvida por testes sintéticos ou pelo término do lote.

## Continuação independente: ensaio original e fronteira narrativa

O ensaio original enviava `request.model_dump()` em `messages` e constantes de identidade no JSON Schema. Identificador, grupo, versão e hash estavam disponíveis ao modelo como conteúdo, além da narrativa. Isso viola a condição literal de conteúdo somente narrativo; não foi demonstrado vazamento de rótulos nem influência causal desses metadados no resultado. O [artefato legado](../../evaluation/experiments/asrs-maintenance-engine-identity-context-v1.json) e seu [relatório separado](benchmark-identity-context-v1.md) devem ser interpretados com esse desvio, sem servir como demonstração do protocolo estrito.

Verificações efetivamente executadas nesta continuação, em contexto independente:

- Comparação dos **16 hashes** do snapshot inicial e dos **10 hashes de fontes/configuração** registrados no baseline: **zero alterações**.
- Novo carregamento do índice real contra os metadados verificados do corpus, usando adaptador que proíbe qualquer chamada de embedding: **1.254 narrativas, 1.252 grupos, matriz 1.254 × 384**, mesmo hash `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`.
- Conferência dos **418 resultados originais**, todos com identidade/grupo/hash da calibração; vizinhos pertencem exclusivamente ao desenvolvimento e não têm grupo ou hash de narrativa idêntico à consulta. **Zero consultas do teste final** e zero identificadores repetidos.
- Recontagem do ensaio original: **347 `review_required`, 71 `technical_failure`, zero `completed`**. Erros: **69 `context_limit` e 2 `output_limit`**. São **582 tentativas de inferência e 511 respostas retornadas**, preservadas no histórico.
- Recomposição independente da matriz 7 × 8 e macro F1 a partir das predições do artefato legado, sem reutilizar a função de métricas do projeto: motor **0**, regressão logística **0,3090702813343307**, majoritária **0,07282913165266106**. Contagens e hash do JSONL conferem. O denominador permanece **418** e a cobertura é **0/418**. Esses valores são descritivos desta execução, sem inferência de superioridade ou aprovação operacional.
- Inspeção da correção em `OllamaInference.generate`: `current` contém apenas `narrative`; vizinhos são projetados para narrativa/truncamento; `ModelOutput` não tem identidade e proíbe extras. A identidade externa é anexada deterministicamente apenas depois da validação interna. A correção usa instrução fixa e não reenvia conteúdo bruto nem mensagens arbitrárias. `raw_content` e SHA-256 da resposta real permanecem em `attempts`.
- Reproduções sintéticas independentes pela interface `generate → validate_proposal`: proposta interna válida aceita; identidade externa injetada e array rejeitados com `schema_invalid`; citação inexistente rejeitada com `quote_not_found`; conteúdo bruto preservado em todos os casos. Essas reproduções não chamaram um modelo e não demonstram qualidade semântica.
- `.venv/Scripts/python -m pytest tests/test_provider.py tests/test_graph.py -q`, no worker, após os testes adicionais da correção: **25 passaram** em execução independente. Inclui captura do payload HTTP e ciclo completo de evidência inválida, correção, publicação e preservação da resposta bruta. Os **120 testes completos**, Ruff, compileall e pipcheck foram informados pelo executor; não foram repetidos integralmente por esta revisão.

**Veredicto incremental, registrado antes do término do lote:** a correção resolve o bloqueador de conformidade inspecionado. O ensaio original tem métricas recomputáveis, com as ressalvas obrigatórias de metadados no prompt e cobertura zero. Classificação e extração útil não foram demonstradas por esse ensaio; a fase 2 permanece aberta. O [protocolo emendado](plan.md) fixa o segundo lote antes de sua execução, preservando modelos, índice, partições e critérios. Naquele momento, o lote `.runtime/calibration-narrative-only-v2.jsonl` estava em execução e ainda não havia recebido veredicto quantitativo final.

## Auditoria parcial do lote estrito v2 — 26/12/2026

Esta conferência leu uma única vez os bytes do JSONL ativo e usou somente o prefixo terminado por newline. O snapshot contém **169 linhas completas**, SHA-256 `50cb8332a9e477a5db8cbd1005813fab4a1e207dd6a7f98c2b0ea666c900ad73`, sem bytes parciais nessa leitura. É evidência parcial de uma execução em andamento; não foi calculado um score final nem interpretada a sustentação semântica por leitura informal.

- As 169 identidades correspondem exatamente aos primeiros 169 casos de calibração na ordem fixada, sem repetição; grupo, versão e hash conferem com o corpus verificado. **Zero consultas do teste reservado** por ID ou grupo.
- Configuração homogênea: `hazard-analysis.v2`, `primary-problem-factors.v2`, prompt SHA-256 `6f712a4452089bc6eed71d32000be08c8974c0d76baa7e7f3536d8b64ab4aebf`, mesmo digest Qwen3 0.6B, parâmetros e índice do protocolo. Todos os vizinhos pertencem ao desenvolvimento, com identidade verificada e exclusão do próprio ID, grupo e hash de narrativa idêntico.
- Recontagem parcial: **164 `review_required`, 5 `technical_failure` por `context_limit`, zero `completed`**. As sequências das tentativas são contíguas; contadores respeitam uma correção e até duas tentativas técnicas por operação; o evento de finalização coincide com o estado publicado.
- As **268 respostas de inferência retornadas** são strings brutas com SHA-256 exato e passam o schema interno. Após anexação determinística da identidade e replay dos validadores executáveis, **87 propostas passam as verificações mecânicas e 181 não passam**. Essas contagens são por tentativa, não por relato ou conclusão publicada; validade literal não avalia sustentação semântica. Nenhuma proposta foi publicada nesse snapshot.
- Os **20 arquivos de fontes/configuração legados** em `.runtime/legacy-source-v1/` foram lidos independentemente e seus hashes coincidem com `reproducibility.source_sha256` do artefato original. Isso preserva a reprodução do avaliador e do protocolo anterior à correção; o lote antigo continua separado.

**Pendência registrada naquele snapshot:** repetir a conferência sobre os 418 casos completos, verificar os artefatos finais e recomputar as métricas. Essa conferência foi realizada na seção seguinte. O snapshot parcial não demonstra conclusão da fase 2 nem autoriza alterar configuração durante o lote.

## Revisão final independente do lote estrito v2 — 26/12/2026

Gates de dados, ML e avaliação aplicados à comparação preditiva histórica de pesquisa: identidade, partições, projeção para inferência, denominador integral, integridade das métricas e reprodução. As contagens operacionais são descritivas; não há inferência causal, superioridade estatística ou estimativa de desempenho operacional. O [artefato v2](../../evaluation/experiments/asrs-maintenance-engine-narrative-only-v2.json) e o [benchmark](benchmark.md) correspondem ao lote completo com narrativa-only corrigido.

| Verificação executada | Resultado independente |
| --- | --- |
| Integridade e cobertura do arquivo | **418 linhas completas**, sem repetição, exatamente os 418 casos de calibração na ordem fixada. SHA-256 do JSONL **`a6c47451c09b31b4771e0f9d6d71d43ce8fa91da2ec6458e67fedd1dfc3ba85e`**, igual ao artefato. |
| Identidade e exclusões | IDs, grupos, versões e hashes correspondem ao corpus verificado. Vizinhos pertencem ao desenvolvimento e têm identidade conferida; próprio caso, mesmo grupo e narrativa de hash idêntico estão excluídos. **Zero consultas do teste reservado**, por ID ou grupo. |
| Proveniência e fontes | Configuração homogênea de grafo/prompt v2, Qwen3 0.6B, embeddings, índice e limites. Proveniência do artefato coincide com `.runtime/narrative-only-v2-source-provenance.json`; os **20 hashes de fontes/configuração** coincidem com os arquivos atuais. Esse snapshot foi gravado nesta continuação, logo após o início do lote, nos primeiros casos; não é chamado de snapshot anterior à execução. Código, configuração e protocolo não foram alterados entre o início e a conferência final. |
| Estados e erros | **402 `review_required`, 16 `technical_failure`, zero `completed`, zero ausentes**. Os 16 erros são exatamente **15 `context_limit` e 1 `output_limit`**, sem descarte ou reexecução seletiva no artefato. |
| Tentativas e respostas brutas | **665 tentativas de inferência, 649 respostas retornadas, 418 tentativas de recuperação e 247 ciclos de correção**. Todas as 649 respostas são strings brutas com hash correto e conformes ao schema interno. Sequências, limites de correção/tentativas e estado final conferem. Agregados de uso, erros e motivos de revisão coincidem com o JSONL. |
| Replay mecânico e conferência literal independente | **210 propostas por tentativa mecanicamente válidas e 439 inválidas**. A checagem independente de substring, pares de offsets, limites e recorte Unicode concorda com o validador executável. As tentativas registram **1.160 ocorrências `quote_not_found`**, pois uma proposta pode citar várias evidências inexistentes. Esses números não representam conclusões publicadas nem avaliação semântica. |
| Métricas independentes | Matrizes 7 × 8, precisão, revocação, F1, suporte e accuracy foram recompostos das predições, **sem chamar as funções de métricas do projeto**. Motor: **macro F1 0 e accuracy 0**. Regressão logística: **macro F1 0,3090702813343307 e accuracy 0,44976076555023925**. Majoritária: **macro F1 0,07282913165266106 e accuracy 0,34210526315789475**. Todos coincidem exatamente com o artefato. |
| Denominador e diferença | Cobertura **0/418**; a matriz contém 418 abstenções, com suportes **143, 84, 99, 27, 37, 22 e 6** na ordem da taxonomia. Diferença de macro F1 motor − regressão: **−0,3090702813343307**; motor − majoritária: **−0,07282913165266106**. Nenhum caso foi removido do denominador. |
| Preservação e ADRs | Rechecados os **16 arquivos protegidos** e os **10 hashes de fontes/configuração do baseline**: zero alterações. Os **cinco ADRs permanecem `Proposed`**. Os 20 arquivos legados já conferidos continuam separados do experimento v2. |
| Exemplo sintético real v2 | `.runtime/synthetic-narrative-only-v2.jsonl` contém exatamente o exemplo `synthetic-maintenance-1`, com prompt/grafo v2 e estado **`review_required`**. Continua identificado como sintético; não valida qualidade semântica em casos reais. |

**Conclusão suportada:** há integração real local, recuperação por embeddings, rastreabilidade, validação literal, encaminhamento e comparação reproduzível que preserva todos os casos e o teste reservado. O resultado quantitativo é negativo: nenhum caso gerou conclusão publicada, mesmo após a correção da fronteira narrativa. A evidência não demonstra classificação ou extração útil, fidelidade semântica dos fatores, Recall@K, concordância especializada ou aptidão operacional. As duas execuções permanecem separadas; nenhuma diferença entre elas é atribuída causalmente à retirada dos metadados. Não foi repetido treino, alterada taxonomia ou consumido o teste final.

**Veredicto: Sound with caveats para as afirmações limitadas acima; critérios funcionais da fase 2 não atendidos.** Não há novo bloqueador de implementação identificado nesta revisão além da insuficiência funcional demonstrada pelo experimento. Qualquer escolha futura de modelo/prompt requer protocolo explícito e avaliação apropriada; não há orçamento pago, aprovação de ADR ou autorização de implantação implícitos neste parecer.
