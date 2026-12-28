# Fase 2 — protocolo fixado antes da execução

Data: 25/12/2026. Lane DEEP por novos contratos e componente. O escopo e a execução foram autorizados pelo pedido; não há implantação, migração ou aceite de ADR nesta janela. Estado inicial: árvore com alterações locais da fase 1, preservadas; 33 testes passaram com `python -m pytest -q` em `evaluation/`.

## Método e critérios anteriores aos resultados

- Dados, taxonomia, agrupamentos e baseline da fase 1 permanecem inalterados. O leitor existente verifica a integridade do manifesto; apenas desenvolvimento e calibração são projetados para o worker. A leitura mecânica de integridade do teste não produz consulta, embedding ou inferência.
- Índice: exclusivamente os 1.254 relatos de desenvolvimento; conteúdo de embedding e contexto limitado a narrativas. Exclusão por identificador e grupo antes do top-k. Nenhum rótulo, sinopse ou campo histórico é entregue ao cliente de inferência. Índice local de cosseno exato com NumPy, versionado e verificado por hash, sem PostgreSQL nesta fase.
- Configuração experimental local: Ollama já disponível; `qwen3:latest` instalado (digest observado `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`). Embeddings candidatos `all-minilm:22m`, modelo pequeno para validação local, fixado pelo digest efetivamente instalado antes da execução. São escolhas experimentais por disponibilidade e ausência de cobrança de API, não decisões arquiteturais aceitas.
- Embedding de narrativas completas por média de chunks normalizados de 400 pontos de código, sobreposição de 80; normalização final L2. Solicitar `truncate=false` e rejeitar vetores inválidos. Recuperar k=3; cada contexto pode conter no máximo 1.600 pontos de código por narrativa recuperada, identificando explicitamente truncamento. A narrativa consultada nunca é truncada silenciosamente.
- Inferência: temperatura 0, semente 42, thinking desabilitado, contexto de 16.384 tokens, limite de 1.800 tokens de saída, timeout configurável. Uma correção analítica e uma nova tentativa técnica por operação; limites máximos validados. Configuração completa, versão do servidor e uso retornado ficam registrados. Não realizar chamadas pagas.
- Grafo: recuperar → inferir → validar → corrigir (quando permitido) → finalizar ou encaminhar; erros técnicos finalizam em estado próprio. Ambiguidade/insuficiência explícitas não viram conclusões aceitas. Toda evidência publicada passou por checagem literal; sustentação semântica continua `not_assessed`.
- Primária: macro F1 nas mesmas sete classes, em todas as 418 consultas de calibração. Revisão, falha ou resultado ausente contam como abstenção (erro), nunca são removidos do denominador. Publicar accuracy, precisão/recall/F1/suporte por classe, matriz com coluna de abstenção, cobertura, estados finais, falhas e motivos de revisão. Comparar com as predições já preservadas do baseline, conferindo ACNs, grupos e referências antes do cálculo.
- Nenhuma seleção de configuração em função de resultados de calibração. Correções de bugs devem ser documentadas. Execuções parciais e sintéticas são identificadas e não qualificam uma comparação completa. Não há métrica de fatores anotados nem Recall@K sem julgamentos especializados; testes sintéticos verificam infraestrutura, sem validar semântica.
- Casos reais de referência: três primeiros ACNs da calibração na ordem textual, sem seleção por acerto; casos sintéticos adicionais cobrem ambiguidade, evidência inválida, saída inválida, correções esgotadas e falhas do provedor.

## Execução e validação

1. Contratos/validadores: TDD pelos pontos públicos de validação e exportação de schema.
2. Recuperação: projeção segura dos dados, embeddings locais, exclusões e índice reproduzível com testes.
3. Grafo/cliente: dependências injetadas, ciclos limitados e testes sem rede; adapter real Ollama sem repetição automática.
4. CLI/benchmark: instalação isolada, lotes retomáveis sem descartar falhas, artefatos com hashes/configuração; executar casos reais e calibração quando a integração permitir.
5. Regressão da fase 1, testes de fronteira, revisão independente de fluxo/vazamento e documentação final conforme evidência. Conferir hashes dos artefatos preservados.

Pontos públicos para TDD, por risco: validação de entrada/proposta; publicação com evidências; busca com exclusões; encaminhamento e término; provider local; comparação com abstenções e CLI.

## Emenda técnica anterior à observação de qualidade

Durante a primeira chamada real, o servidor registrou necessidade prevista de 7,1 GiB para Qwen3 8B/contexto 16.384, contra 5,0 GiB disponíveis, com apenas 20/37 camadas na GPU. A execução dos três casos de referência com o modelo instalado permanece preservada como smoke separado. Antes de consultar seus acertos ou qualquer métrica de classificação, fixa-se `qwen3:0.6b` como alternativa experimental para a comparação completa, por caber na GPU local e permitir terminar o lote sem serviços pagos. O digest será fixado antes da primeira chamada dessa alternativa. Embeddings, índice, classes, casos, prompts, limites e critérios de pontuação permanecem iguais. Não se agrupam resultados de modelos diferentes, e essa mudança por recursos será reportada como desvio do plano inicial.

## Correção de conformidade antes do segundo lote

A revisão identificou que o primeiro lote enviava identificador, grupo, versão e hash da narrativa em `messages`, além de constantes de identidade no schema. Não foi demonstrado vazamento de rótulos nem influência desses metadados nos resultados, mas isso não cumpre a condição literal de conteúdo somente narrativo. O ensaio original fica preservado em `.runtime/calibration-qwen06b.jsonl`, [artefato separado](../../evaluation/experiments/asrs-maintenance-engine-identity-context-v1.json) e [relatório com desvio](benchmark-identity-context-v1.md): 418 casos, cobertura zero. Não será mesclado com a correção.

Antes de executar o segundo lote, fixa-se o prompt `primary-problem-factors.v2` e grafo `hazard-analysis.v2`: somente narrativa atual e narrativas recuperadas entram como dados; instruções/taxonomia e schema interno não contêm identidade. O modelo produz disposition, classificação, fatores e incertezas. O adaptador valida esse contrato interno antes de anexar deterministicamente a identidade externa; campos extras são rejeitados. A correção usa uma instrução fixa, sem reenviar saída bruta, mensagens ou campos arbitrários. Resposta bruta real e seu hash continuam no histórico. Contratos externos v1 permanecem iguais.

Esta é uma correção de conformidade motivada pelo requisito, não seleção por F1. Não se alteram modelo/digest, embeddings, índice, temperatura, seed, contexto, saída, retries, número de vizinhos, taxonomia, partições ou critérios. Novo lote: `.runtime/calibration-narrative-only-v2.jsonl`; artefato `asrs-maintenance-engine-narrative-only-v2.json`; relatório `benchmark.md`. Todos os 418 casos serão contados, inclusive falhas, sem reexecução seletiva. TDD da fronteira HTTP observou falha por exposição de identidade e depois passagem; 120 testes passaram e revisão independente antecedeu a execução. Sem ajuste adicional em função dos resultados deste lote.

## Continuação funcional v3 — anterior à nova comparação

O [protocolo funcional v3](experiment-functional-v3.md) registra mudanças motivadas
pelos [casos fixos de desenvolvimento](development-functional-v3.md), critérios,
configuração e congelamento anterior ao lote novo. Não substitui os ensaios negativos
acima. Os 418 casos já observados de calibração fornecem comparação descritiva;
o teste final permanece reservado. Não há limiar de cobertura ou obrigação de superar
baseline. Fechamento exige publicação real fiel nos exemplos, controles preservados,
comparação completa e revisão independente; não representa aprovação operacional.
