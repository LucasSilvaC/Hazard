# Registro de execução da fase 2

Continuação funcional de 26/12/2026: registros de desenvolvimento em
[development-functional-v3.md](development-functional-v3.md) e revisão independente
separada em [review-functional-v3.md](review-functional-v3.md). As seções abaixo
preservam o histórico dos ensaios v1/v2 e seus resultados negativos.

O [protocolo](plan.md) foi registrado antes de calcular resultados do motor. O pedido autorizou contratos, grafo, adaptadores locais e validação; não houve aceitação de ADR, migração ou implantação.

## Estado inicial e preservação

- `python -m pytest -q` em `evaluation/`: 33 testes passaram antes da primeira alteração de implementação.
- O primeiro comando exploratório usou indevidamente unittest a partir da raiz e falhou por importação; a execução válida usa o pytest e o diretório/configuração do projeto.
- Snapshot SHA-256 de fontes, testes, manifestos e artefato baseline da fase 1 guardado no diretório temporário da sessão para conferência ao final. Arquivos locais pré-existentes não foram revertidos.
- Instalação editable de `evaluation/` falhou por descoberta de múltiplos pacotes no layout atual. Para preservar suas fontes/configuração, a integração usa `PYTHONPATH` e instala as dependências existentes em um venv separado.

## Desenvolvimento e regressões

Ciclos TDD com falha observada por comportamento e posterior passagem cobriram evidência fabricada, offsets Unicode, identidade/hash exatos, saída malformada, classificação ausente, publicação, exclusões de recuperação, alterações de índice/configuração, consulta reservada, agrupamento, encaminhamento, correção, falha transitória e ausência de retry implícito, projeção do prompt, pooling de chunks, retomada e abstenções no denominador completo. Os doubles desses testes são sintéticos.

A revisão independente encontrou e motivou regressões para propostas Pydantic alteradas em memória e limites numéricos que aceitavam valores fracionários/booleanos. Ambos foram reproduzidos em vermelho e corrigidos. Também corrigimos a mesclagem de metadados de reprodução no comando `score`; um teste de integração com corpus sintético verifica a configuração e os hashes preservados no JSON final.

Antes da primeira inferência, foi corrigida uma injeção de configuração reservada do LangGraph: nós usam `graph_config`, pois `config` é um parâmetro do runtime. Isso não alterou política de correção, classes ou seleção de casos.

## Integração real local

Modelos locais fixados antes da inferência: Ollama 0.40.26, `all-minilm:22m` SHA-256 `1b226e2802dbb772b5fc32a58f103ca1804ef7501331012de126ab22f67475ef` e `qwen3:latest` SHA-256 `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`. Configuração efetiva em `.runtime/ollama-local.json` e no artefato de avaliação.

A primeira construção do índice foi interrompida antes da inferência por custo de resolução/conexão local. Uma medição direta de `/api/tags` observou 2,076 s usando `localhost` e 0,033 s usando `127.0.0.1`. O transporte passou a conectar `localhost` por IPv4; o endpoint lógico, os modelos, chunks, pooling e protocolo permanecem os mesmos. Nenhuma métrica de qualidade foi observada para essa correção.

Índice real construído com 1.254 narrativas de desenvolvimento, SHA-256 `afd7ebe3a2eff6d0cfe8b5ecfd3e82a18839b7a063a8e7b837a3f81f2a59cce5`. A validação de consulta usa o mesmo embedder/configuração do índice. O teste final permanece reservado.

O smoke com Qwen3 8B processou os ACNs 1000806, 1001400 e 1003311: três encaminhamentos por ambiguidade, sem falhas técnicas. Seu JSONL local foi preservado separadamente em `.runtime/reference-qwen3-8b.jsonl`. A alteração de modelo foi registrada antes de observar esses estados ou acertos. Não há seleção de casos por resultado e esse smoke não entra no agregado do novo modelo.

O lote completo usa `qwen3:0.6b`, SHA-256 `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435`. Configuração fixada em `.runtime/qwen06b-local.json`, com os mesmos prompts, parâmetros e índice. O comando de download apresentou código de processo 1 na captura PowerShell, mas registrou `success`; o worker conferiu modelo instalado, digest e versão no servidor antes de executar. Essa observação é de instalação, não evidência de qualidade do modelo.

Os comandos completos de instalação, execução e pontuação estão no [README do worker](../../apps/ai-worker/README.md). Resultados efetivos, verificações finais e limitações serão registrados no [benchmark](benchmark.md) e na [revisão independente](review.md).

## Continuação: ensaio legado e fronteira somente narrativa

A continuação conferiu Git, arquivos e processos: não havia Python ativo; o lote original tinha 402 resultados. `benchmark ... --resume` concluiu os 16 restantes sem repetir falhas anteriores. Resultado: 418/418, 347 `review_required`, 71 `technical_failure`, zero `completed`; 69 erros `context_limit` e dois `output_limit`. O comando `score` foi executado antes da mudança de código e gerou o [artefato legado](../../evaluation/experiments/asrs-maintenance-engine-identity-context-v1.json) e seu [relatório](benchmark-identity-context-v1.md). Macro F1 do motor zero, regressão 0,3090702813343307, majoritária 0,07282913165266106. A pontuação não altera baseline ou partições.

A revisão detectou identidade, grupo, versão e hash em messages e constantes de identidade no schema do primeiro cliente. Isso viola a condição estrita de conteúdo apenas narrativo; não demonstra vazamento de rótulos ou efeito nos resultados. Esse desvio agora consta do JSON e do relatório legado. Os hashes de código foram capturados na pontuação anterior à correção, e snapshots locais de proveniência ficam em `.runtime/legacy-source-provenance.json` e `.runtime/narrative-only-v2-source-provenance.json`; não são reconstruções de uma revisão Git inexistente da geração original.

Aplicou-se a skill `tdd` na fronteira pública HTTP: `pytest .../test_provider.py -k keeps_narrative_identity -q` falhou por `PRIVATE_REPORT_ID` presente no payload; após corrigir projeção, schema interno, binding externo e feedback fixo, os seis testes de provider passaram. Verificações adicionais cobrem JSON malformado/array, campos de identidade injetados, correção de evidência pela interface HTTP e preservação da resposta bruta. `pytest apps/ai-worker/tests -q`: **120 passaram**; Ruff, compileall e pip check passaram. Regressão independente `python -m pytest -q` em `evaluation/`: **33 passaram**. A suíte inicial desta continuação já tinha **115 passando** antes da correção.

Após revisão independente da fronteira e emenda pré-execução no plano, iniciou-se `.runtime/calibration-narrative-only-v2.jsonl` com a mesma configuração local e índice. A única mudança experimental é a correção de conformidade descrita; não há seleção por resultado, alteração de taxonomia ou consumo do teste. O resultado final será registrado no benchmark estrito; lote completo não implica conclusão da fase se não demonstrar classificação/extração útil.

## Resultado final desta janela — 26/12/2026

O lote estrito terminou com código 0 e **418/418 resultados**, em arquivo separado do legado. `score` terminou com código 0, gerando [asrs-maintenance-engine-narrative-only-v2.json](../../evaluation/experiments/asrs-maintenance-engine-narrative-only-v2.json) e o [benchmark estrito](benchmark.md). Nenhum dado, modelo ou parâmetro foi alterado durante o lote. Uma falha transitória da ferramenta de acompanhamento não interrompeu o Python: processos e arquivo foram conferidos e nenhuma segunda execução foi iniciada.

| Ensaio | Revisão | Falha técnica | Publicados | Macro F1 |
| --- | ---: | ---: | ---: | ---: |
| Legado, identidade no prompt v1 | 347 | 71 | 0 | 0 |
| Somente narrativas v2 | 402 | 16 | 0 | 0 |

O comparador preservado mantém macro F1 **0,3090702813343307**; classe majoritária **0,07282913165266106**. Todos os 418 relatos entram no denominador e a matriz tem sete classes mais abstenção. O lote estrito registrou **665 tentativas de inferência no grafo, 649 respostas retornadas e 247 ciclos de correção**. Esses contadores não equivalem ao número de todas as chamadas HTTP de embedding ou à conciliação de uso em chamadas falhas. Cobrança de API local: US$ 0; hardware/energia não monetizados. A comparação é descritiva, sem bootstrap novo ou ajuste por resultados.

As 16 falhas técnicas do ensaio estrito são **15 `context_limit` e uma `output_limit`**. Todas as 649 respostas retornadas passaram pelo contrato interno; isso não equivale a evidência literal válida ou resultado publicável. A conferência independente reconstruiu métricas/matrizes/suportes e verificou o hash do JSONL completo `a6c47451c09b31b4771e0f9d6d71d43ce8fa91da2ec6458e67fedd1dfc3ba85e`. Os 20 hashes de fontes/configuração do artefato estrito coincidem com os arquivos atuais e com o snapshot desta continuação, gravado logo após o início do lote; código/configuração/plano já estavam fixados antes dele e não mudaram durante a execução. Não restou processo Python de lote ao término.

`analyze` também foi executado com o exemplo sintético e a fronteira v2, em `.runtime/synthetic-narrative-only-v2.jsonl`: **review_required**, sem falha técnica, proposta mecanicamente válida e não publicada por ambiguidade. É demonstração real de integração usando texto sintético; não valida semântica especializada. Os três primeiros casos reais de referência constam do lote estrito completo, sem seleção posterior.

Os **20 arquivos** de fontes/configuração do ensaio legado foram arquivados localmente em `.runtime/legacy-source-v1/`, com bytes conferidos pelos hashes registrados antes da correção. O snapshot inicial de **16 arquivos protegidos** continua com **zero alterações**, incluindo baseline, taxonomia, partições e fontes/testes da fase 1. A revisão também confere os dez hashes do baseline, o índice e o isolamento das consultas. Não houve commit, staging, implantação, migração, aceite de ADR ou chamadas pagas.

Validação desta continuação: suíte completa do worker **120 passou**, regressão da fase 1 **33 passou**; Ruff, compileall, pip check e `git diff --check` passaram. O verificador de links dos 12 arquivos Markdown relevantes passou após a criação dos relatórios; a primeira rodada havia apontado somente o relatório estrito ainda não criado. Avisos Git de conversão LF/CRLF não foram erros. Comandos de teste: `apps/ai-worker/.venv/Scripts/python -m pytest apps/ai-worker/tests -q` na raiz e `python -m pytest -q` em `evaluation/`; lint: `.../python -m ruff check apps/ai-worker/hazard_worker apps/ai-worker/tests`; demais: `.../python -m compileall -q apps/ai-worker/hazard_worker`, `.../python -m pip check` e `.../python apps/ai-worker/.runtime/check_links.py`.

**A fase 2 permanece aberta.** Há integração real e controles verificáveis; esta configuração não produziu classificação nem fatores publicáveis na calibração. O teste final segue integralmente reservado. Sem conjunto especializado anotado ou julgamentos de relevância, não se afirma sustentação semântica de fatores nem qualidade de recuperação/Recall@K. Novas escolhas de modelo/prompt exigem experimento explícito e orçamento quando aplicável; não foram feitas alterações silenciosas para melhorar métricas.


## Fechamento de pesquisa da fase 2 — funcional v3

**Fase 2 encerrada para pesquisa, com revisão independente favorável com ressalvas.**
Qwen3 4B/prompt v3.1 terminou 418/418: **18 publicações (4,31%), 400 revisões,
zero falhas técnicas e zero ausências**. Macro F1 **0,017194**, accuracy **7/418
(0,016746)**, contra macro F1 **0,309070** do baseline. A cobertura é baixa e o
resultado inferior ao baseline. As seções v1/v2 acima preservam o histórico anterior.

A demonstração funcional limitada inclui Documentation e um fator fiel em 1000034,
preservando a atribuição ao relator. Outro fator desse caso é ação corretiva indevida.
Na calibração, 53/56 statements são extrativos; os três restantes em 1796355 resumem
danos/desfechos, não circunstâncias contribuintes adequadas. Literalidade não prova
sustentação semântica. Persistem abstenções excessivas por falta de categoria explícita.
Não há avaliação especializada de fatores, Recall@K ou aprovação operacional.

Protocolo congelado antes do lote; retomada após interrupção preservou 301 linhas
completas, sem repetição seletiva ou mistura de versões. Auditoria independente
recompôs métricas por classe/matriz e conferiu 27 fontes congeladas, 16 hashes
protegidos, dez do baseline, índice, 1.254 vizinhos, 522 respostas com hash,
137 evidências e 104 correções. Os 11 JSONLs anteriores permanecem intactos.
Teste final de 417 relatos reservado; cinco ADRs Proposed. A escolha do 4B é
experimental e consta do protocolo; nenhum ADR aprovou esse modelo para produção.

Validação final: **229 testes em apps/ai-worker/tests e 33 da fase 1 passaram**;
Ruff, compileall e pip check passaram. A suíte atual inclui arquivos da fase 3
encontrados após a interrupção e preservados; 123 era a contagem da suíte anterior.
Inferência local sem cobrança de API, hardware/energia não monetizados. Sem deploy,
migração, aceite de ADR ou uso inferencial do teste reservado.

[Benchmark completo](benchmark-functional-v3.md) · [Protocolo](experiment-functional-v3.md) · [Exemplos predefinidos](examples-functional-v3.md) · [Revisão independente](review-functional-v3-final.md).
