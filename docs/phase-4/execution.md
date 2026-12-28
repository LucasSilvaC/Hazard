# Fase 4 — registro de execução

## Linha de base

A API, a fila e as migrações ainda não existiam no início desta janela.
A auditoria dos contratos, da fila e do worker teve três subagentes
`gpt-6-luna` em leitura. O ledger e o cache do piloto eram locais ao processo.
A [especificação](spec.md) e o [plano](plan.md) registram as decisões propostas.

Comandos executados na raiz do repositório, em PowerShell:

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

## Critérios do roadmap

| Critério | Evidência nesta janela |
| --- | --- |
| Ingestão idempotente | Pendente de implementação e integração |
| Reserva concorrente | Pendente de implementação e integração |
| Recuperação após falha | Pendente de implementação e integração |
| Publicação identificável por versão | Pendente de implementação e integração |
