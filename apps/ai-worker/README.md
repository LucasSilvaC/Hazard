# Motor de IA do Hazard

Para executar o worker como consumidor da fila PostgreSQL, consulte os
[comandos da Fase 4](../../docs/phase-4/README.md).

Worker Python de pesquisa com LangGraph. Classifica o **problema principal histórico** na taxonomia v0 e extrai circunstâncias relatadas com trechos verificáveis. Não avalia causa raiz, severidade ou risco operacional. A validação literal não avalia sustentação semântica e não equivale a revisão humana.

## Instalação local

Requer Python 3.12 ou superior; o ambiente reproduzido usa Python 3.14 no Windows. Na raiz do repositório:

```powershell
python -m venv apps/ai-worker/.venv
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m pip install -r apps/ai-worker/requirements.lock.txt
& $python -m pip install -e apps/ai-worker --no-deps
$env:PYTHONPATH = (Resolve-Path evaluation).Path
& $python -m pytest apps/ai-worker/tests -q
```

`evaluation/` permanece na árvore do projeto e entra no `PYTHONPATH` apenas para carregar e verificar os manifestos da fase 1. Seu manifesto atual não suporta instalação editable pelo setuptools; a fase 2 não altera esse pacote. O lock fixa as versões observadas, sem hashes de wheels e sem promessa de portabilidade para toda versão de Python/plataforma.

Instale e inicie [Ollama](https://docs.ollama.com/) separadamente. Nenhum comando do worker baixa modelos ou chama serviços pagos. Para reproduzir a configuração experimental desta entrega, disponibilize os modelos locais:

```powershell
ollama pull all-minilm:22m
ollama pull qwen3:0.6b
& $python -m hazard_worker configure --model qwen3:0.6b --embedding-model all-minilm:22m --output apps/ai-worker/.runtime/local.json
```

`configure` registra digests e versão do servidor; não sobrescreve configuração existente. Modelos são experimentais, sem aprovação de uso operacional. O ensaio inicial usou o Qwen3 8B já instalado; a [emenda técnica do protocolo](../../docs/phase-2/plan.md) fixa 0.6B para o lote completo devido à memória local, antes de observar seus acertos. O adaptador aceita somente HTTP loopback e modelos instalados locais; modelos remotos/cloud são recusados. Uma troca de digest ou versão de servidor exige nova configuração e, para embeddings, novo índice. Não configure telemetria externa do LangChain para esta execução local.

A [configuração observada](examples/ollama-local.observed.json) permite conferir os pins usados nesta execução. Para reproduzi-los, use esse arquivo em `--config` com os mesmos modelos/digests e servidor; `configure` fixa o que estiver instalado naquele momento e pode identificar um experimento diferente. Semente e temperatura não garantem igualdade bit a bit entre versões de servidor, drivers ou hardware.

## Índice e execução

Com o corpus limpo já disponível e verificado pelos manifestos da fase 1:

```powershell
& $python -m hazard_worker build-index --manifest evaluation/datasets/asrs-maintenance-v1.json --config apps/ai-worker/.runtime/local.json --index apps/ai-worker/.runtime/index-v1
& $python -m hazard_worker benchmark --manifest evaluation/datasets/asrs-maintenance-v1.json --config apps/ai-worker/.runtime/local.json --index apps/ai-worker/.runtime/index-v1 --limit 3 --output apps/ai-worker/.runtime/calibration-narrative-only-v2.jsonl
& $python -m hazard_worker benchmark --manifest evaluation/datasets/asrs-maintenance-v1.json --config apps/ai-worker/.runtime/local.json --index apps/ai-worker/.runtime/index-v1 --output apps/ai-worker/.runtime/calibration-narrative-only-v2.jsonl --resume
& $python -m hazard_worker score --manifest evaluation/datasets/asrs-maintenance-v1.json --results apps/ai-worker/.runtime/calibration-narrative-only-v2.jsonl --baseline evaluation/experiments/asrs-maintenance-baseline-v1.json --output evaluation/experiments/asrs-maintenance-engine-narrative-only-v2.json --report docs/phase-2/benchmark.md
```

O índice usa apenas os 1.254 relatos de desenvolvimento. `all-minilm` gera embeddings de chunks de 400 pontos de código com sobreposição de 80; normalizamos cada chunk, calculamos a média e normalizamos o vetor final. `truncate=false` torna excesso de contexto um erro explícito. Cosseno exato NumPy é um adaptador local para validar esta fase, sem banco, migrações ou filas. Os artefatos JSON/NPY verificam hashes, dimensão, configuração, versão, memberships e identidades contra o corpus atual. Os hashes detectam alteração acidental; não são assinaturas contra um adversário com controle do corpus e dos manifestos.

Busca exclui o próprio relato, todo o grupo relacionado, o grupo canônico registrado no índice e narrativas de hash idêntico antes de selecionar os três vizinhos. Consulta do teste final por ID ou grupo é recusada antes de embedding. Dados de teste são lidos apenas pelo verificador de integridade da fase 1, sem projeção de narrativas para o worker. Referências de classificação e sinopses nunca entram nos embeddings ou prompts. O modelo recebe no máximo 1.600 pontos de código de cada vizinho, com truncamento explicitamente identificado. A narrativa atual é preservada integralmente.

Prompt `primary-problem-factors.v2` e grafo `hazard-analysis.v2` mantêm identificadores, grupo, versão e hash fora do conteúdo do modelo, inclusive do JSON Schema enviado. O contrato interno contém apenas disposição, classificação, fatores e incertezas; o adaptador valida a resposta antes de anexar a identidade externa. A correção usa instrução fixa sem reenviar saída bruta. O histórico conserva a resposta original e seu hash. O [ensaio legado v1](../../docs/phase-2/benchmark-identity-context-v1.md) expôs metadados de identidade no prompt/schema e fica preservado separadamente como desvio, sem demonstração de vazamento de rótulos. A retomada rejeita mistura entre versões.

Para uma entrada própria, use `analyze --manifest ... --config ... --index ... --input caminho.json --output resultados.jsonl`. A entrada pode ser objeto, array JSON ou JSONL, seguindo [analysis-input.v1](../../contracts/schemas/analysis-input.v1.json). Um exemplo sintético está em [examples/synthetic-input.json](examples/synthetic-input.json). O campo `narrative_sha256` é SHA-256 dos bytes UTF-8 exatos; `make_input` em `hazard_worker.contracts` calcula esse hash sem normalizar o texto.

```powershell
& $python -m hazard_worker analyze --manifest evaluation/datasets/asrs-maintenance-v1.json --config apps/ai-worker/.runtime/local.json --index apps/ai-worker/.runtime/index-v1 --input apps/ai-worker/examples/synthetic-input.json --output apps/ai-worker/.runtime/synthetic-result.jsonl
```

## Estados, limites e erros

O grafo executa `retrieve → infer → validate`, com ramo `correct → infer` limitado, e finaliza em `completed`, `review_required` ou `technical_failure`. Cada tentativa registra nó, sequência, contador de correção, tentativa técnica, resultado, tempo e uso disponível. As respostas do modelo e seus hashes permanecem no JSONL local para inspeção. Os resultados completos podem conter trechos do corpus; trate a pasta `.runtime/` como dado local.

- `completed`: proposta determinada, sem incerteza explícita, estrutura e evidências verificadas. `evidence_semantics=not_assessed` permanece obrigatório.
- `review_required`: ambiguidade, evidência insuficiente, problemas de validação ou correções esgotadas. Nenhuma afirmação candidata é publicada como válida; saídas rejeitadas ficam no histórico.
- `technical_failure`: falha de recuperação/provedor/configuração em execução. Preserva erros e tentativas; não é interpretada como inconclusão analítica.

A configuração padrão permite uma correção e uma nova tentativa técnica por operação. Somente erros marcados como transitórios são repetidos. O transporte não repete chamadas internamente. Os máximos permitidos são cinco correções e três retries; cada chamada tem timeout (padrão 120 s, máximo 600 s). Há limite adicional de passos do LangGraph. O timeout HTTP limita a espera do cliente; não garante cancelamento imediato de uma geração já recebida pelo Ollama.

Saída malformada entra na validação e pode ser corrigida. Erros HTTP, timeout, digest divergente, limite de contexto ou geração interrompida produzem erros técnicos identificados. O uso retornado antes de uma falha de protocolo pode não estar disponível no resultado; não há conciliação financeira nesta fase. O limite de contexto usa um teto conservador baseado em bytes UTF-8 e recusa entradas grandes em vez de truncar silenciosamente a narrativa.

Entrada/configuração inválida ou saída inacessível encerra a CLI com código 1; erro de argumentos usa código 2. Resultados individuais de revisão ou falha técnica são resultados estruturados e não interrompem o restante do lote. O arquivo de saída novo é exclusivo; `--resume` verifica narrativa/configuração e mantém também falhas anteriores, sem reexecutá-las seletivamente. Escritas são flush/fsync por linha; arquivo parcial/corrompido é recusado e exige inspeção explícita. Isso é retomada local de experimento, não fila durável nem garantia de execução única após queda entre chamada e gravação.

## Reprodução e limites da evidência

O [protocolo](../../docs/phase-2/plan.md) foi fixado antes dos resultados. O comparador usa as mesmas classes e as 418 referências de calibração, conferidas contra as predições preservadas do baseline. Revisão, falha e ausência entram como abstenção/erro no denominador completo. Uma execução parcial permanece identificada como parcial. O comando `score` não chama modelos nem consome o teste final.

O [ensaio estrito v2 completo](../../docs/phase-2/benchmark.md) terminou com 418 casos: 402 revisões, 16 falhas técnicas e nenhuma conclusão publicada. Macro F1 do motor zero, contra 0,3091 do baseline. Nesse ensaio v2, a fase 2 permaneceu aberta por falta de demonstração funcional de classificação/extração útil. O ensaio legado e seus fontes/configuração locais ficam preservados separadamente, com hashes conferidos. Os motivos livres de revisão podem conter trechos narrativos ou texto gerado pelo modelo; são candidatos não validados semanticamente, não decisões humanas.

Testes com clientes sintéticos demonstram infraestrutura, não qualidade semântica. Não há fatores/evidências especializados anotados, juiz calibrado ou relevâncias suficientes para Recall@K. Não há aprovação operacional. PostgreSQL/pgvector, LiteLLM, Langfuse, API Go, fila, Angular e controle completo de orçamento continuam para fases futuras; o adaptador direto Ollama reduz dependências e permite validação real sem cobrança de API. Índice e inferência são interfaces separadas da orquestração, permitindo substituir adaptadores depois de decidir a implantação.

Fontes de integração: [LangGraph StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph), [Ollama chat](https://docs.ollama.com/api/chat), [Ollama embeddings](https://docs.ollama.com/api/embed), [all-minilm](https://ollama.com/library/all-minilm:22m). Resultados e revisão efetivos ficam em [docs/phase-2/](../../docs/phase-2/).


## Fechamento de pesquisa da fase 2 — funcional v3

Fase 2 encerrada para pesquisa, com revisão independente favorável com ressalvas.
418/418:18 publicações (4,31%),400 revisões,zero falhas técnicas.
Macro F1 0,017194 e accuracy 7/418, inferiores ao baseline (macro F1 0,309070).
Há demonstração funcional limitada; baixa cobertura, abstenções excessivas e
erros de seleção de fatores permanecem documentados. Sem aprovação operacional.

Preservados fase 1,baseline,ensaios anteriores e417 relatos do teste reservado.
Cinco ADRs Proposed; escolha do Qwen3 4B experimental,fixada no protocolo.
Validação final:229 testes na pasta worker e33 da fase1,Ruff,compileall,pip check
e links passaram. Registro detalhado em docs/phase-2/execution.md.

[Benchmark completo](../../docs/phase-2/benchmark-functional-v3.md) · [Protocolo](../../docs/phase-2/experiment-functional-v3.md) · [Exemplos predefinidos](../../docs/phase-2/examples-functional-v3.md) · [Revisão independente](../../docs/phase-2/review-functional-v3-final.md).
