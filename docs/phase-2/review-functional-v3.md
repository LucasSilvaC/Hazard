# Revisão independente — fechamento funcional v3

**Estado: revisão em andamento; novo experimento ainda não conferido.** Este documento é escrito por agente em contexto independente, com os enfoques `scientific-review`, `security-audit` e `architect-review`. A autoria da implementação permanece com o agente principal. Nenhum código, dado ou experimento anterior foi alterado por esta revisão.

## Escopo e critérios

A decisão revisada é o fechamento técnico e funcional de pesquisa da fase 2. A evidência precisa demonstrar publicação real de classificação e fatores relatados, preservando validação literal, encaminhamento legítimo, fronteira narrativa, todas as 418 consultas, protocolo anterior à nova execução e teste final reservado. A revisão não constitui avaliação especializada, aprovação operacional, aceitação dos ADRs ou demonstração de causalidade.

Gates de dados, ML e avaliação em profundidade full, limitados às afirmações de pesquisa disponíveis. Superioridade estatística, calibração probabilística, qualidade semântica especializada, Recall@K e monitoramento operacional não são afirmados. A calibração já observada é avaliação descritiva de desenvolvimento, sem independência final.

## Conferência inicial do bloqueador v2

Leitura integral de `inference.py`, `provider.py`, `contracts.py`, `validation.py`, `graph.py`, `corpus.py`, `retrieval.py`, `batch.py`, `benchmark.py`, `settings.py`, `cli.py`, testes relevantes e protocolos/ADRs. Recontagem independente do JSONL estrito preservado, sem usar os alvos para propor alterações:

| Observação reproduzida | Implicação |
| --- | --- |
| 418 linhas; 649 respostas reais retornadas. Todas as 649 têm `disposition=ambiguous` e `uncertainty_reasons` não vazio. | A ausência de conclusões já está nas saídas do modelo; não é descarte acidental de propostas `determined` neste lote. |
| 563/649 respostas têm classificação candidata; todas contêm fatores. | O modelo propõe conteúdo, mas sistematicamente o considera inconclusivo. Essas candidatas não são publicações. |
| 243 sequências `ambiguous → ambiguous`, 163 casos com uma resposta `ambiguous`, 12 sem resposta retornada. | O ciclo genérico não modificou a disposição dos casos com duas respostas. Isso não prova que nenhum trecho tenha melhorado. |
| 1.160 ocorrências de `quote_not_found`, somadas por evidência em tentativas. | A cópia literal falha repetidamente e deve continuar a bloquear publicações inválidas. |
| 11 respostas têm mais de cinco fatores, apesar da instrução textual de máximo cinco. | O limite textual não tem correspondência no schema interno v2; respostas extensas aumentam exposição a erros e saída longa. |

As primeiras respostas na ordem preservada contêm, por exemplo, dúvida sobre a causa de um problema de fastener e limitação da documentação do ano de uma base FMS nos motivos de incerteza. Isso sustenta a hipótese de confusão entre circunstância relatada e incapacidade de classificar, sem demonstrá-la isoladamente nem autorizar apagar incertezas. A reprodução de desenvolvimento é necessária para sustentar a mudança do prompt.

O adaptador v2 envia somente narrativa atual, narrativas semelhantes e instruções/taxonomia/schema interno; identidade é anexada após validação interna. O ciclo de correção descarta os detalhes arbitrários do feedback ao montar o payload. A validação rejeita citações inexistentes e não deve ser relaxada. O ramo `output_limit` lança erro antes de preservar conteúdo e uso já retornados; recomenda-se preservar essa observação técnica se esse caminho for alterado.

## Conferência final pendente

Após congelamento e execução do experimento novo: conferir mudanças e payloads HTTP; repetir os testes relevantes independentemente; verificar protocolo, hashes e homogeneidade; recontar todas as consultas, exclusões, estados, uso e publicações; conferir citações contra narrativas autorizadas; recompor métricas e matriz sem usar a implementação de métricas do projeto; conferir exemplos predefinidos e suas limitações; registrar veredicto sustentado pelos resultados reais.

## Revisão incremental da primeira candidata de desenvolvimento

Foram conferidos o registro anterior às respostas em [development-functional-v3.md](development-functional-v3.md), seleção dos sete casos, novo prompt, schema interno e instruções de correção. A correção transmite apenas instruções constantes escolhidas por códigos reconhecidos; dados livres de feedback, saídas anteriores e identidade não são projetados para o modelo. O limite interno de cinco fatores rejeita excedentes, sem removê-los silenciosamente. Validadores de evidência, incerteza e publicação permanecem iguais.

Execução independente, sem inferência real adicional: `apps/ai-worker/.venv/Scripts/python -m pytest apps/ai-worker/tests/test_provider.py apps/ai-worker/tests/test_graph.py apps/ai-worker/tests/test_contracts.py -q`, com `PYTHONPATH=evaluation`: **61 passaram em 7,54 s**. Os testes incluem payload HTTP de correção, proibição de identidade, preservação de respostas inválidas e encaminhamento legítimo. Isso verifica a implementação, sem estimar comportamento semântico do modelo.

Preservação conferida nesta revisão: **16/16 hashes** do snapshot inicial e **10/10 hashes** de fontes/configuração do baseline coincidem; os cinco ADRs continuam `Proposed`. Hashes dos ensaios anteriores coincidem com seus artefatos: v1 `de9f7a1198f8fb2213b91a8aabdeb0318764f13e55e9aedee3141a63c9d40db6`, v2 `a6c47451c09b31b4771e0f9d6d71d43ce8fa91da2ec6458e67fedd1dfc3ba85e`.

O achado sobre perda de observação em `output_limit` foi corrigido pelo implementador: o erro carrega conteúdo e uso disponíveis; a fronteira registra ambos e SHA-256 UTF-8 nas tentativas, mantendo falha técnica, sem nova correção ou publicação. Releitura independente de `ProviderError`, `generate` e `call_boundary`, seguida por execução de `test_output_limit_remains_technical_failure_and_preserves_returned_content_and_usage`: **1 passou em 2,36 s**. A resposta parcial não é reenviada ao modelo. O snapshot de fontes v2 anterior às mudanças existe em `.runtime/pre-functional-v3-source/`.

## Achado semântico na segunda candidata de desenvolvimento

O caso predefinido 1000034 publicou classificação `Documentation`, apoiada no pedido explícito do relator de revisão do IPC. Entretanto, seus fatores afirmam falta de clareza do catálogo e ausência de especificação dos requisitos de modificação. A evidência citada diz que a equipe não percebeu a informação: `we missed the part about being modified for winglet aircraft.` Esse trecho, sozinho, não estabelece ausência da informação no catálogo. A conferência independente leu o relato integral e a publicação. Este é um exemplo concreto de que correspondência literal não garante sustentação do fator; impede usar essa candidata isoladamente como demonstração de extração fiel. O achado foi enviado ao implementador durante desenvolvimento, antes de qualquer nova calibração. Não constitui anotação especializada nem estimativa de frequência desse erro.
