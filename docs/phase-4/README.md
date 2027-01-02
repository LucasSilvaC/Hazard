# Fase 4 — API e fila local

A API Go importa uma projeção de um relato ASRS e agenda um job para uma versão
da narrativa e um perfil de execução. O worker Python reserva jobs diretamente
no PostgreSQL, executa o grafo e grava o resultado que a API serve por versão.
[OpenAPI](../../contracts/openapi/hazard.v1.json) · [Envelope do job](../../contracts/schemas/analysis-job.v1.json)

## Estados e responsabilidades

| Estado | Transição |
| --- | --- |
| `queued` | A API cria o job. Uma falha técnica transitória pode devolvê-lo à fila com atraso, enquanto houver tentativas. |
| `running` | O worker abre uma tentativa e reserva o job em uma transação com `FOR UPDATE SKIP LOCKED`. Uma reserva expirada fica disponível para nova tentativa. |
| `succeeded` | A reserva vigente finaliza a tentativa e publica uma versão em uma única transação. O resultado do grafo pode ser `completed` ou `review_required`. Na revisão, o campo interno `published` é `null` e os motivos ficam na versão consultável. |
| `failed` | Falha técnica permanente ou limite de tentativas atingido. A API apresenta o código operacional e a contagem de tentativas. |

A API agenda pela identidade `(report_id, narrative_version, profile_id)`. O
PostgreSQL usa o relógio do servidor para expirar reservas e confere o estado
e o número da tentativa ao finalizar. O worker atrasado perde o direito de
publicar no instante da expiração, mesmo antes de outro worker reservar o job.
Os testes simulam a passagem desse prazo diretamente na base descartável. Na
demonstração, o perfil determinístico tem reserva de 30 segundos, três
tentativas e um segundo de atraso em falhas transitórias.

O worker aplica os validadores de identidade e evidência do motor. O
`execution_id` é a versão consultada pela API. O juiz permanece no contexto
das avaliações do piloto. [Fechamento da Fase 3](../phase-3/completion.md)

## Executar localmente

Requer Go, Python com o ambiente do [worker](../../apps/ai-worker/README.md)
e Docker Compose. Execute a sequência abaixo na raiz do repositório em PowerShell.

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m pip install -r apps/ai-worker/requirements-queue.lock.txt
& $python -m pip install -e apps/ai-worker --no-deps

docker compose -f infra/docker/compose.phase4.yaml up -d --wait
foreach ($migration in (Get-ChildItem infra/database/*.sql | Sort-Object Name)) {
    Get-Content -LiteralPath $migration.FullName -Raw -Encoding utf8 |
        docker compose -f infra/docker/compose.phase4.yaml exec -T postgres psql -X -v ON_ERROR_STOP=1 -U hazard -d hazard
    if ($LASTEXITCODE) { throw "Migration failed: $($migration.Name)" }
}
$env:HAZARD_DATABASE_URL = 'postgresql://hazard:hazard@127.0.0.1:55432/hazard'
go -C apps/api run .
```

Em outro terminal na raiz, configure a mesma URL e inicie o worker. A opção
`--once` permite executar um único ciclo de reserva.

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
$env:HAZARD_DATABASE_URL = 'postgresql://hazard:hazard@127.0.0.1:55432/hazard'
& $python -m hazard_queue
```

Use a entrada sintética para verificar o fluxo. Para um relato da exportação
ASRS, projete `acn_num_ACN` como texto decimal em `acn`, registre a referência
da exportação em `source_revision` e forneça `report_id` e `group_id` estáveis.
Defina `narrative_version` e calcule `narrative_sha256` sobre os bytes UTF-8
exatos da narrativa projetada. A origem ACN e a identidade do relato têm
vínculo exclusivo. Uma correção da narrativa usa uma nova versão explícita.
[Mapeamento e proveniência do corpus](../dataset/README.md)

```powershell
$base = 'http://127.0.0.1:8080'
$inputReport = Get-Content apps/ai-worker/examples/synthetic-input.json -Raw -Encoding utf8 | ConvertFrom-Json
$payload = @{ acn = '99999999'; source_revision = 'synthetic-fixture.v1'; input = $inputReport }
$import = Invoke-RestMethod -Method Post -Uri "$base/v1/imports/asrs" -ContentType 'application/json; charset=utf-8' -Body ($payload | ConvertTo-Json -Depth 10)
$reportId = [uri]::EscapeDataString($import.report_id)
$schedule = @{ narrative_version = $import.narrative_version; profile_id = 'deterministic.v1' }
$job = Invoke-RestMethod -Method Post -Uri "$base/v1/reports/$reportId/analysis-jobs" -ContentType 'application/json; charset=utf-8' -Body ($schedule | ConvertTo-Json)
$status = Invoke-RestMethod "$base/v1/analysis-jobs/$($job.job_id)"
$status
if ($status.analysis_version) {
    Invoke-RestMethod "$base/v1/reports/$reportId/analyses/$($status.analysis_version)" |
        ConvertTo-Json -Depth 40
}
```

Repita o GET do job até ele atingir um estado terminal. Repetir a importação
ou o agendamento retorna os identificadores existentes.

## Ledger e cache entre workers

O adaptador usa PostgreSQL para compartilhar o orçamento por perfil. O perfil
`deterministic.v1` usa um teto fictício de USD 1,00, reserva USD 0,01 por chamada
e registra USD 0,002 por resposta conhecida. Cada chamada de inferência
prepara seu registro e reserva o teto em uma transação curta antes de executar o
provedor. O cache usa o hash da entrada, contexto e configuração efetiva,
incluindo a etapa de correção. Resposta válida e acerto de cache passam pelas
checagens do motor. Um acerto de cache não reserva orçamento para outra chamada.

Se o processo cai entre preparar o envio e gravar o uso, a tentativa fica com
consumo `unknown`. O valor reservado segue comprometido. A fila pode retomar o
job, mas o adaptador bloqueia o reenvio automático da mesma chave. A
reconciliação do valor indeterminado exige evidência do provedor. Se a resposta
já tiver sido gravada no cache antes da queda, a nova tentativa a reutiliza.

## Perfil local com Ollama

Para analisar com um modelo instalado no Ollama, use um perfil separado e um
arquivo de configuração produzido pelo comando `hazard_worker configure`.
O primeiro worker vincula a configuração ao perfil. Use um novo identificador
quando mudar modelo, prompt, índice ou política. O adaptador Ollama usa
loopback e verifica os modelos fixados pela configuração.
[Configuração e índice do motor](../../apps/ai-worker/README.md)

O exemplo abaixo define custo de API local igual a zero. A duração da reserva
precisa comportar os limites do grafo e os timeouts das chamadas. Para usar o
índice local de desenvolvimento, informe também `HAZARD_INDEX`,
`HAZARD_CORPUS_MANIFEST` e o caminho de `evaluation/` em `PYTHONPATH`.
O ledger cobre a inferência do grafo. Hardware, energia e embeddings locais
estão fora desses valores.

```powershell
$localProfileSql = @'
BEGIN;
INSERT INTO analysis_profiles (profile_id, max_attempts, lease_seconds, retry_delay_seconds)
VALUES ('ollama-local.v1', 3, 3600, 1);
INSERT INTO inference_budgets (
    profile_id, currency, budget_limit, per_call_cap, input_per_million, output_per_million, rate_card_version
)
VALUES ('ollama-local.v1', 'USD', 0, 0, 0, 0, 'ollama-local-api-zero.v1');
COMMIT;
'@
$localProfileSql | docker compose -f infra/docker/compose.phase4.yaml exec -T postgres psql -X -v ON_ERROR_STOP=1 -U hazard -d hazard
$env:HAZARD_WORKER_PROFILE = 'ollama-local.v1'
$env:HAZARD_WORKER_CONFIG = (Resolve-Path apps/ai-worker/.runtime/local.json).Path
& $python -m hazard_queue
```

Agende novos jobs com `profile_id = 'ollama-local.v1'`.

### Ollama no Docker Desktop

O override `compose.ollama.yaml` seleciona o perfil `ollama-qwen3-4b.v1` para
o serviço `worker`. A migração `005_ollama_qwen3_4b_profile.sql` cadastra o
perfil e o orçamento local de custo zero. O Compose base continua oferecendo
`deterministic.v1`.

Com o Ollama rodando no host e o Docker Desktop no modo de containers Linux,
execute na raiz do repositório. O Ollama pode continuar escutando em
`127.0.0.1:11434` no Windows. Use `ollama pull` para instalar cada modelo se
ele estiver ausente em `ollama list`.

```powershell
ollama list
docker compose -f infra/docker/compose.yaml build worker
$runtime = (New-Item -ItemType Directory -Force apps/ai-worker/.runtime/docker-ollama).FullName
docker compose -f infra/docker/compose.yaml run --rm --no-deps -e HAZARD_ALLOW_DOCKER_OLLAMA=1 -v "${runtime}:/runtime" worker `
    python -m hazard_worker configure --base-url http://host.docker.internal:11434 `
    --model qwen3:4b --embedding-model all-minilm:22m --output /runtime/qwen3-4b.json
docker compose -f infra/docker/compose.yaml -f infra/docker/compose.ollama.yaml up -d --build --wait
```

O comando `configure` consulta o Ollama e grava o digest completo de cada
modelo e a versão do servidor. Execute-o uma vez por configuração. O arquivo
`apps/ai-worker/.runtime/docker-ollama/qwen3-4b.json` fica fora do Git e é
montado em modo somente leitura. Ele é requerido na partida e permanece no
host durante rebuilds. Se faltar, consulte
`docker compose -f infra/docker/compose.yaml -f infra/docker/compose.ollama.yaml logs worker`. Se o
servidor ou os modelos mudarem, gere outro arquivo e use um novo identificador
de perfil para preservar o vínculo com a configuração das análises anteriores.

O adaptador aceita apenas o loopback e, com a opção explícita do override, a
origem exata `http://host.docker.internal:11434`. O perfil
`ollama-qwen3-4b.v1` usa o recuperador vazio.

Pela interface ou pela API, agende um job com `profile_id = 'ollama-qwen3-4b.v1'`.
Em Docker, a API está em `http://127.0.0.1:4200/v1` por padrão. Após a
conclusão, confira `provider`, `model` e `digest` em
`result.inference_config` na resposta da API. Para voltar a consumir
jobs de `deterministic.v1`, execute `docker compose -f infra/docker/compose.yaml up -d worker` com apenas
o Compose base.

### Busca de casos semelhantes no Docker Desktop

Acrescente `compose.rag.yaml` aos dois arquivos do stack Ollama. O serviço
`worker-rag` atende `ollama-qwen3-4b-rag.v1`, com até três casos semelhantes.
O serviço `worker` continua consumindo `ollama-qwen3-4b.v1`. Os dois
compartilham o Ollama do host e podem disputar capacidade de inferência.
A migração 006 cadastra o novo perfil com três tentativas, reserva de 3.600
segundos, intervalo de um segundo para nova tentativa e custo de API zero.

Disponibilize os arquivos locais ignorados pelo Git antes da partida:

- `apps/ai-worker/.runtime/docker-ollama/qwen3-4b.json`, com os digests e a
  versão do Ollama em uso.
- `apps/ai-worker/.runtime/index-v1/`, com `documents.json`, `index.json` e
  `vectors.npy` da partição de desenvolvimento.
- `evaluation/datasets/clean/asrs-hf-2012-2022-clean-v1.jsonl`, correspondente
  ao hash registrado no manifesto. O worker também lê os manifestos e a
  taxonomia versionados em `evaluation/datasets/` e importa
  `evaluation/hazard_eval/`.

Com o stack Ollama já ativo, execute na raiz. A verificação usa as mesmas
montagens somente leitura e carrega o corpus, o embedder e o índice sem
acessar o banco. Prossiga após confirmar o hash do índice e `retrieval_k=3`.
A primeira partida do serviço vincula o fingerprint ao perfil.

```powershell
$composeFiles = @('-f', 'infra/docker/compose.yaml', '-f', 'infra/docker/compose.ollama.yaml', '-f', 'infra/docker/compose.rag.yaml')
docker compose @composeFiles config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Compose inválido' }
$check = @'
from hazard_queue.engine import configured_ollama

_, retriever, graph = configured_ollama()
print(retriever.metadata["index_sha256"], graph.retrieval_k)
'@
$check | docker compose @composeFiles run --build --rm --no-deps -T worker-rag python -
if ($LASTEXITCODE -ne 0) { throw 'Falha ao carregar o índice RAG' }
docker compose @composeFiles run --rm --no-deps -T migrate sh -ec 'exec psql -X -v ON_ERROR_STOP=1 --dbname="$HAZARD_DATABASE_URL" --file=/migrations/006_ollama_qwen3_4b_rag_profile.sql'
if ($LASTEXITCODE -ne 0) { throw 'Falha na migração do perfil RAG' }
docker compose @composeFiles up -d --no-deps --no-build worker-rag
docker compose @composeFiles logs --tail 50 worker-rag
```

Agende pela API com `profile_id = 'ollama-qwen3-4b-rag.v1'`. Consulte
`GET /v1/incidents/{report_id}` e confira `analyses[].result.retrieval` na
versão nova. O agendamento preserva as análises dos outros perfis.

- O índice local em arquivos atende ao ambiente de desenvolvimento desta
  fase. A busca com pgvector continua sendo a proposta do
  [ADR-0002](../adr/adr-0002-fila-e-busca-no-postgresql.md).
- O limite de contexto é calculado em bytes UTF-8. Com três trechos de até
  1.600 caracteres cada, relatos a partir de cerca de 3.500 caracteres podem
  falhar com `context_limit`. O ponto de corte depende dos trechos e dos
  bytes de cada caractere.
- O índice usa só a partição de desenvolvimento. Consultas identificadas
  como parte do teste reservado falham. Para relatos ASRS importados com
  prefixo `asrs-` no identificador, preserve o ACN sem prefixo em `group_id`
  para que a busca reconheça o grupo e exclua o próprio relato.
- Os casos semelhantes entram como contexto. A evidência vem da narrativa
  analisada. Um link para um caso recuperado pode falhar quando o identificador
  do índice não corresponde ao identificador importado na API.

Para desativar o RAG, pare de agendar jobs no perfil novo e execute
`docker compose @composeFiles stop worker-rag`. Volte a agendar com
`ollama-qwen3-4b.v1`. O perfil RAG e seu histórico ficam no banco. Jobs RAG
pendentes voltam a ser processados quando o serviço for retomado.

## Validação automatizada

Com PostgreSQL local ativo, a suíte cria e remove um esquema isolado por teste,
compila a API e inicia processos reais do worker com provedor determinístico.
Use a base descartável iniciada pelo Compose.

```powershell
$env:HAZARD_TEST_DATABASE_URL = 'postgresql://hazard:hazard@127.0.0.1:55432/hazard'
& $python -m pytest tests/integration/test_phase4.py -q
```

Para incluir um relato real do corpus local preparado, defina
`HAZARD_TEST_ASRS_DEVELOPMENT=1` antes de rodar a suíte. Ela confere o hash da
fonte limpa e seleciona um ACN da partição de desenvolvimento pelo manifesto.

[Registro de execução](execution.md)
