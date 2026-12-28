# Fase 4 — registro de execução

## Linha de base

A API, a fila e as migrações ainda não existiam no início desta janela.
A auditoria dos contratos, da fila e do worker teve três subagentes
`gpt-6-luna` em leitura. O ledger e o cache do piloto eram locais ao processo.
A [especificação](spec.md) e o [plano](plan.md) registram as decisões propostas.

A linha de base foi executada na raiz do repositório em PowerShell.

```powershell
$env:PYTHONPATH = (Resolve-Path evaluation).Path
& apps/ai-worker/.venv/Scripts/python.exe -m pytest apps/ai-worker/tests evaluation/tests -q
docker info --format '{{.ServerVersion}}'
docker image ls --format '{{.Repository}}:{{.Tag}}'
docker compose version
go version
& apps/ai-worker/.venv/Scripts/python.exe --version
```

Os 354 testes da linha de base passaram em 18,44 s. Docker respondeu com
29.8.0, Compose com v5.5.1, Go com 1.26.2 e Python com 3.14.4.
A imagem local `postgres:18-alpine` foi identificada. Os links relativos
dos três documentos foram verificados.

## Implementação e decisões

O usuário aprovou a especificação e o plano antes da implementação. Três
subagentes `gpt-6-luna` implementaram API, migração da fila e adaptador do
worker, com revisão e integração pela orquestração. Antes dessa janela, o
trabalho existente foi registrado localmente em cinco commits em inglês
(`5e9d2c7`, `02f9dd3`, `6c40b13`, `6eff870` e `316bf75`).

- O ACN e o identificador do relato têm vínculo exclusivo. A narrativa e o
  perfil são versionados. A combinação relato, versão e perfil deduplica jobs.
- PostgreSQL numera as tentativas e usa o próprio relógio para validar a
  reserva. O resultado e a conclusão do job são gravados atomicamente,
  com vínculo entre o job e sua versão publicada protegido por chave estrangeira.
- O ledger conserva o teto de uma chamada indeterminada e impede reenvio
  automático da mesma chave. O cache guarda respostas mecanicamente válidas.
  O perfil sintético tem valores de custo fictícios. Os dados e artefatos
  de pesquisa foram preservados, e o juiz continua no fluxo de avaliações.

## Comandos de validação da entrega

```powershell
docker compose -f infra/docker/compose.phase4.yaml -p hazard-phase4-validation up -d --wait
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m pip install -r apps/ai-worker/requirements-queue.lock.txt
& $python -m pip install -e apps/ai-worker --no-deps
& $python -m pip check
& $python -m hazard_queue --help
go -C apps/api test ./...
go -C apps/api vet ./...
& $python -m ruff check apps/ai-worker/hazard_queue tests/integration
& $python -m compileall -q apps/ai-worker/hazard_queue tests/integration
```

As migrações foram executadas em ordem via `psql -X -v ON_ERROR_STOP=1`
no PostgreSQL 18 do Compose. Também foram reaplicadas para confirmar a
reexecução. O documento OpenAPI passou com
`python -m openapi_spec_validator contracts/openapi/hazard.v1.json`
(versão 0.9.0, instalada em diretório temporário).

```powershell
$env:HAZARD_TEST_DATABASE_URL = 'postgresql://hazard:hazard@127.0.0.1:55432/hazard'
$env:HAZARD_TEST_ASRS_DEVELOPMENT = '1'
$env:PYTHONPATH = (Resolve-Path evaluation).Path
& $python -m pytest tests/integration/test_phase4.py -q --tb=short
& $python -m pytest apps/ai-worker/tests evaluation/tests -q
& $python -m pytest tests/integration/test_phase4.py apps/ai-worker/tests evaluation/tests -q --tb=short
```

Os oito testes de integração passaram. Um deles verificou a origem limpa e
importou um relato ASRS da partição de desenvolvimento. Os 354 testes do
worker e da avaliação passaram, totalizando 362 verificações Python. Os processos do worker na integração usaram
o provedor determinístico. O guia inclui a configuração opcional para Ollama
local. [Guia de execução](README.md)

## Critérios do roadmap demonstrados

| Critério | Evidência nesta janela |
| --- | --- |
| Ingestão idempotente | Importações e agendamentos repetidos e concorrentes retornaram o mesmo recurso. A API respondeu 409 quando uma versão ou vínculo foi reutilizado com dados incompatíveis. |
| Reserva concorrente | Dois processos Python mantiveram jobs distintos em execução. Um segundo cliente PostgreSQL reservou o próximo job enquanto o primeiro ainda mantinha o lock de reserva. |
| Recuperação após falha | Falha transitória foi reagendada. Quedas reais dos processos exercitaram expiração, retomada e o limite de três tentativas. A chamada interrompida ficou indeterminada com teto comprometido, enquanto uma resposta já em cache foi reutilizada com uma única cobrança fictícia. |
| Publicação identificável por versão | Dois resultados para versões narrativas diferentes foram consultados por `execution_id`. A finalização vencida falhou antes da retomada e a tentativa antiga permaneceu impedida de mudar o resultado depois da publicação. |

As medições de capacidade sob carga combinada de fila e busca vetorial
continuam na confirmação do [ADR 0002](../adr/adr-0002-fila-e-busca-no-postgresql.md).
