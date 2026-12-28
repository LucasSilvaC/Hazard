# Experimento funcional v3 — protocolo de pesquisa

Registrado e finalizado em 26/12/2026 antes da nova comparação, após sete casos da
candidata 5 de desenvolvimento. O manifesto de congelamento vincula este documento
às fontes e à configuração antes da primeira consulta nova de calibração.

## Pergunta, critérios e limites

Demonstrar que o motor local consegue publicar classificação do problema principal
histórico e circunstâncias efetivamente relatadas, com evidência literal, preservando
abstenção legítima e falha técnica. A demonstração usa os sete relatos de desenvolvimento
definidos anteriormente aos resultados e todos os exemplos de calibração predefinidos,
sem seleção por acerto. Nenhum limiar percentual de cobertura ou superioridade sobre
baseline é critério de encerramento. Cobertura zero não demonstra funcionalidade.

As afirmações são descritivas desta execução. Calibração já observada nos ensaios v1/v2
não é avaliação final independente. Não se estima causalidade, risco, severidade,
generalização temporal, aprovação operacional, qualidade especializada de fatores ou
Recall@K. Não há juiz LLM ou revisão humana especializada. Uma leitura independente dos
exemplos serve para detectar deslocamentos de sentido, sem estimar precisão semântica.

## Mudanças e escolha em desenvolvimento

O [registro de desenvolvimento](development-functional-v3.md) preserva a seleção sem
rótulos, o diagnóstico, todas as candidatas negativas e a candidata 2 interrompida.
O 0,6B permaneceu integralmente inconclusivo mesmo após distinguir incerteza causal
de classificação. O 8B publicou, mas parafraseou fatores com deslocamento de atribuição;
seu lote não foi retomado com o prompt novo. O prompt extrativo pede `statement` como
trecho literal de CURRENT, preservando ressalvas/atribuições e excluindo ações corretivas
ou desfechos. Isso reduz liberdade de paráfrase, sem provar sustentação semântica.

Outras mudanças v3: feedback de correção escolhido por whitelist de códigos com textos
constantes; schema interno rejeita mais de cinco fatores integralmente; `output_limit`
preserva conteúdo, hash e uso retornados, mantendo falha técnica e sem publicar parcial.
Contratos externos v1 e validadores de evidência/publicação não foram flexibilizados.

Configuração escolhida exclusivamente por desenvolvimento e recursos locais:
[ollama-functional-v3.observed.json](../../apps/ai-worker/examples/ollama-functional-v3.observed.json),
Qwen3 4B Q4_K_M, digest
`359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`,
Ollama 0.40.26. Grafo `hazard-analysis.v3`; prompt `primary-problem-factors.v3.1`,
SHA-256 `b6f1b19c67af20f9904966ee44c19dede030755efe12f5c950e03ba4e68e7526`.
O esclarecimento v3.1 distingue atribuir a classe pelos fatos de certificar uma
anotação histórica oculta: o nome da classe não precisa constar literalmente do relato.
Os limites de abstenção e os validadores permanecem preservados.

A candidata 5 terminou sete casos: um `completed`, seis `review_required`, zero falhas
técnicas. Em 1000034 publicou Documentation com citação do IPC e um fator que preserva
`but we missed the part about being modified for winglet aircraft.` Isso demonstra
capacidade limitada de classificação e extração fiel. O outro fator é um pedido de
revisão do IPC: ação corretiva indevidamente listada como circunstância contribuinte.
Esse erro qualitativo permanece explícito; não há alegação de fidelidade de todos os
fatores ou de reconhecimento consistente da classe. As seis abstenções tampouco provam
ambiguidade intrínseca dos relatos. A revisão independente considerou o congelamento
defensável com essas ressalvas, sem criar um limiar de cobertura ou exigir perfeição
semântica após os resultados. O fechamento depende ainda do lote completo e revisão final.

JSONL de desenvolvimento SHA-256
`99fd5112d8cefce7edba35aa298295a83a1806b9ae7753aff8bbb41994760d02`;
registro anterior às respostas em `.runtime/development-candidate5-source/registration.json`.
Todos os sete exemplos, inclusive a maior narrativa, serão apresentados sem substituição.
Tempo somado de fronteiras 235,78 s, média 33,68 s/relato; projeção linear para 418 de
3,91 h é apenas estimativa de planejamento, pois esta amostra inclui a narrativa mais
longa e não representa a distribuição completa. Não é SLA ou custo operacional.

## Execução e comparação previamente definidas

- Dados, taxonomia v0, grupos e predições do baseline ficam intactos. Desenvolvimento
  1.254, calibração 418, teste reservado 417. Somente as 418 consultas da calibração
  serão executadas no novo lote completo; nenhum uso inferencial do teste reservado.
- Índice preservado 1.254 × 384, SHA-256
  `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`,
  `all-minilm:22m` digest
  `1b226e2802dbb772b5fc32a58f103ca1804ef7501331012de126ab22f67475ef`.
  Recuperação k=3, exclusão de próprio relato, grupo e narrativa idêntica antes do top-k.
- Modelo recebe somente narrativas, instruções/taxonomia e schema sem identidade.
  Narrativa atual integral; corte explícito somente nas analogias recuperadas.
  Correção não recebe dados livres, identidade ou saída anterior.
- Temperatura zero, seed 42, thinking desabilitado, contexto 32.768, saída 1.800,
  uma correção e uma nova tentativa técnica; timeout 600 s na configuração candidata 4.
  Inferência exclusivamente local, sem API paga. Hardware/energia não monetizados.
- Novo arquivo `.runtime/calibration-functional-v3.jsonl`; sem sobrescrever ensaios,
  repetir seletivamente falhas, misturar configurações ou alterar fontes durante o lote.
  Retomada só com fontes/configuração congeladas, linhas completas e proveniência igual.
- Primária: macro F1 nas sete classes fixas sobre todos os 418 relatos. Revisão, falha
  e ausência contam como abstenção/erro. Publicar accuracy, precisão/recall/F1/suporte
  por classe e matriz com coluna de abstenção. Comparar predições preservadas da
  regressão logística e majoritária, sem retreino. Diferenças não provam superioridade.
- Publicar distribuição de estados, erros, correções, uso retornado, latência observada
  e limitações. Métricas de fatores anotados e relevância não estão disponíveis.
- Exemplos de desenvolvimento: 1000034, 1000414, 1000891, 1001912, 1001937, 1003163,
  1711925 (maior narrativa). Calibração: 1000806, 1001400, 1003311, três primeiros ACNs
  em ordem textual. Relatar todos independentemente de publicação ou acerto.

## Congelamento, artefatos e revisão

[freeze_functional.py](../../apps/ai-worker/scripts/freeze_functional.py) registra
configuração completa/digests, prompt/hash, fontes/hash/snapshot, protocolo, índice,
baseline, IDs esperados e exemplos antes de existir o novo JSONL. O manifesto será
`evaluation/experiments/asrs-maintenance-engine-functional-v3-protocol.json`.
O score irá para `asrs-maintenance-engine-functional-v3.json` e
`benchmark-functional-v3.md`, preservando `benchmark.md` e o relatório legado.

Validação exigida: suíte worker, regressão fase 1, Ruff/compileall/pip check, hashes
protegidos/baseline/ensaios anteriores, índice, ADRs Proposed e links. Auditoria
independente confrontará lote completo com congelamento, recomporá métricas sem a
função do projeto, conferirá exclusões/citações e lerá os exemplos predefinidos.
Veredicto favorável com ressalvas e demonstração funcional são necessários ao fechamento
de pesquisa; não há aceite operacional ou dos ADRs.
