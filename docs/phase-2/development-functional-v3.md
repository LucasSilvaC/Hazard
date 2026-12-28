# Desenvolvimento funcional v3 — registro anterior às novas respostas

26/12/2026. Hipótese: o prompt v2 não separa incerteza causal da decisão de problema
principal; a correção não informa o requisito mecânico que falhou. Isso será testado
sem alterar os validadores de publicação, evidência ou identidade e sem ajustar por
rótulos da calibração. A reprodução v2 real nos casos abaixo deu seis revisões e um
`context_limit`, preservada em `.runtime/development-v2-reference.jsonl`.

Seleção definida antes de qualquer inferência nesses casos: seis primeiros ACNs textuais
de desenvolvimento (1000034, 1000414, 1000891, 1001912, 1001937, 1003163) e narrativa mais
longa de desenvolvimento (1711925, 11.941 caracteres). Manifesto e entradas locais em
`.runtime/development-selection-v3.json` e `development-inputs-v3.json`, produzidos por
[select_development.py](../../apps/ai-worker/scripts/select_development.py). Nenhum rótulo
é necessário para a seleção ou inferência. O teste reservado não é projetado.

Primeira candidata: prompt/grafo v3, mesmo Qwen3 0.6B/digest, índice, seed, temperatura,
limite de saída e retries do v2. Contexto ampliado de 16.384 para 32.768 para a narrativa
longa integral, mantendo o teto conservador em bytes. GPU observada RTX A3000 6 GiB,
5.649 MiB livres, memória física livre aproximadamente 14 GiB. Não usar 8B nesta tentativa.
O prompt explica o alcance de `uncertainty_reasons`, preserva abstenção legítima e orienta
citações curtas exatas. A correção escolhe apenas instruções fixas por códigos permitidos,
sem ecoar campos livres ou saídas. O schema interno impõe os cinco fatores já pedidos.

Critério de desenvolvimento: demonstrar em relatos reais previamente selecionados
publicação de classificação e fatores com evidência literal; relatar todos os sete
estados, incluindo negativos. Não há limiar percentual nem exigência de vencer baseline.
Testes sintéticos continuam necessários para ambiguidade, insuficiência e falha técnica.
Esta pequena amostra serve para desenvolver, não estimar qualidade. Cada candidata terá
arquivo novo e configuração registrada; somente após isso será congelado o protocolo
da comparação completa nos 418 casos já observados de calibração.

## Candidata 1 e próxima tentativa

A candidata 1 terminou sete casos em `review_required`, zero publicações e zero erros
técnicos. As respostas ainda confundem causa desconhecida com classificação: 1000414
declara causa ambígua apesar do problema descrito no manual; 1003163 declara causa da
falha de detecção de vazamento desconhecida. 1711925 esgotou correção por citação inexata.
Isso refuta a suficiência da primeira mudança de instruções no 0,6B nesta amostra.

Antes da candidata 2, mantém-se exatamente o prompt da candidata 1 e os mesmos sete
casos, agora com Qwen3 8B já instalado, contexto 32.768 e timeout 600 segundos. A memória
física livre atual é maior que na primeira sessão; desempenho será observado antes de
escolher qualquer configuração de lote. O download local de Qwen3 4B está em andamento
como alternativa que pode caber melhor na GPU, sem chamadas pagas. Nenhum destes testes
é comparado a rótulos de calibração ou mesclado com a candidata anterior.

TDD adicional corrigiu perda de conteúdo/uso disponível em `output_limit`: permanece
falha técnica sem publicação, mas tentativa passa a preservar bytes retornados, hash e
uso. Falha `KeyError: response` observada antes da correção, teste passou depois.

Os outros ciclos TDD na interface HTTP observaram: correção sem instrução específica
(`AssertionError` no requisito de cópia literal), depois passagem; seis fatores aceitos
apesar do máximo textual, depois rejeição integral pelo schema interno (sem truncamento).
Após as três correções: **123 testes passaram**, Ruff, compileall e pip check passaram.
Regressão da fase 1: **33 passaram**. A revisão independente repetiu testes de fronteira.

O [verificador local](../../apps/ai-worker/scripts/verify_functional.py) conferiu os
16 hashes protegidos, dez hashes do baseline, cinco ADRs Proposed e índice 1.254 × 384,
hash `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`, sem embedding
ou consulta. Nos dois lotes de sete: 21 vizinhos válidos em cada, nove respostas brutas
com hash em cada. JSONL v1 e v2 mantêm hashes idênticos aos artefatos preservados.

Uma publicação inicial da candidata 2 em 1000034 mostrou o limite semântico: os fatores
parafraseiam falta de clareza/omissão do IPC, mas a citação diz que o relator deixou de
perceber a modificação. A revisão independente confirmou o deslocamento. Logo essa
publicação isolada não demonstra extração fiel de fatores. Próxima candidata deverá
pedir `statement` extrativo, preservando atribuições e qualificações, sem alterar o
contrato externo nem suavizar a validação. Essa mitigação tampouco garante fidelidade.

## Retomada às 13h de 26/12/2026

Git, processos e arquivos conferidos antes de inferência: nenhum Python ativo;
somente aplicativo e servidor Ollama. Candidata 2 interrompida em três linhas completas,
ACNs 1000034, 1000414 e 1000891, todas `completed`; SHA-256
`a47a319d47cfb2ebe58d69c27ca273631adc6270c9194aca37d6776195e06185`.
Seu prompt difere da fonte atual; o lote permanece parcial, sem retomada ou mesclagem.
A auditoria confirmou 16 hashes protegidos, dez do baseline, cinco ADRs Proposed,
índice 1.254 × 384 e hashes dos ensaios v1/v2. Não havia modelo 4B instalado.

Candidata 3: prompt extrativo já presente na retomada, mesmo 0,6B/contexto 32.768,
mesmos sete relatos. Registro anterior às respostas e snapshot em
`.runtime/development-candidate3-source/registration.json`, por
[register_development.py](../../apps/ai-worker/scripts/register_development.py).
Resultado completo em `.runtime/development-functional-v3-candidate3.jsonl`:
sete revisões, zero publicação e zero falha técnica. Persistem dúvidas causais usadas
como motivo de abstenção e citações inexistentes. Isso não demonstra suficiência da
mitigação no modelo pequeno. Nenhuma saída inconclusiva foi promovida.

Antes da candidata 4, a próxima configuração será Qwen3 4B local, quando o download
terminar, com o mesmo prompt extrativo, sete entradas, contexto 32.768, seed 42,
temperatura zero, saída 1.800 e uma correção. Timeout 600 s. O digest será registrado
antes da primeira resposta. A alternativa foi motivada pela capacidade de memória e
pela insuficiência observada no desenvolvimento; não houve pontuação nova de calibração.

Validação desta retomada: 123 testes worker, 33 da fase 1, Ruff, compileall e pip check
passaram. A primeira invocação de pytest da fase 1 usou caminho relativo incorreto e
não iniciou testes; a invocação corrigida no diretório `evaluation/` passou 33/33.

## Candidata 4 e clarificação antes da candidata 5

Download e pin 4B concluídos antes da inferência: Qwen3 4B Q4_K_M digest
`359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`,
Ollama 0.40.26. Configuração em
[ollama-functional-v3.observed.json](../../apps/ai-worker/examples/ollama-functional-v3.observed.json).
Registro/snapshot `.runtime/development-candidate4-source/registration.json` e respostas
`.runtime/development-functional-v3-candidate4.jsonl`. Sete revisões, zero publicação,
zero falha técnica. O 4B também não demonstrou funcionalidade com esse prompt.

Os primeiros motivos dizem que o relato não declara explicitamente a classe da taxonomia
ou o código original. Isso revela confusão adicional entre predizer um alvo histórico
a partir de narrativa e certificar uma anotação indisponível. A cópia literal aplica-se
às evidências e fatores, não ao nome da categoria. A revisão independente considerou
apropriada a clarificação genérica, preservando ambiguidade entre problemas concorrentes
e insuficiência quando não há problema classificável. Nenhum rótulo de calibração foi
usado nesta decisão.

Antes da candidata 5, fixa-se prompt `primary-problem-factors.v3.1`, com esse esclarecimento
no início e demais regras extrativas preservadas; mesmo 4B, configuração, sete casos e
destino novo. Sem remover incertezas produzidas nem promover respostas antigas.

## Resultado da candidata 5 e escolha anterior à calibração

Sete completos: um `completed` (1000034), seis `review_required`, zero falha técnica.
21 vizinhos e oito hashes de respostas conferidos; dois statements publicados extrativos,
quatro evidências literais. O segundo fator de 1000034 preserva a atribuição do erro de
percepção ao relator, ao contrário da candidata 2. O primeiro continua sendo recomendação
de revisão do IPC, erro qualitativo conhecido. Não se afirma que todos os fatores são
circunstâncias contribuintes corretas; as abstenções continuam excessivas em exemplos
com problema descrito. As respostas não foram editadas nem promovidas pelo executor.

A revisão independente considerou defensável congelar esta demonstração limitada,
com essas ressalvas: não existe limiar percentual de cobertura e um fator fiel foi
demonstrado em caso real predefinido. Escolha 4B/v3.1 por desenvolvimento e viabilidade
local; a comparação completa ainda não foi observada. Hash do JSONL
`99fd5112d8cefce7edba35aa298295a83a1806b9ae7753aff8bbb41994760d02`.
O [protocolo final](experiment-functional-v3.md) registra configuração, critérios,
limitações e destinos exclusivos antes de congelar. Nenhum microajuste de calibração
será feito após o início. Não há promessa de superioridade ou aprovação operacional.
