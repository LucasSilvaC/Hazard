# Execução do recorte da fase 6 — 30/12/2026

O registro inicial de 40 pontos abaixo é histórico e foi preservado. A
[continuação dos 60 pontos](#continuação-dos-60-pontos--apresentação-local)
registra o estado atual: 80 pontos implementados, quinto bloco parcial, fase aberta.

## Entrega e limite

Implementados os dois primeiros blocos de 20 pontos definidos no
[recorte de escopo](README.md): CI e gate técnico para demonstração sintética.
Os 60 pontos de implantação, demonstração completa e benchmark final permanecem
pendentes. A fase 6 não está encerrada.

Arquivos desta entrega:

- [Workflow](../../.github/workflows/phase6-ci.yml): quatro jobs de verificação e
  gate agregado, Actions fixadas por SHA, PostgreSQL descartável e artefatos.
- [Política executável](../../apps/ai-worker/hazard_ops/release.py): seis execuções
  sintéticas, 12 verificações, decisão restrita à demonstração e hashes dos artefatos.
- [Testes da política](../../apps/ai-worker/tests/test_ops_release.py): 11 casos.
- [Testes do gate agregado](../../tests/ci/test_release_workflow.py): 14 casos,
  executando o próprio script do workflow.
- Documentação, índice principal e registro no roadmap.

As alterações locais da fase 5 já existiam antes do pedido e foram preservadas.
Não foram alterados o motor congelado, dados ASRS, partições, benchmarks anteriores,
contratos, migrações, decisões humanas ou ADRs.

## Validação executada

Ambiente: Windows/PowerShell; Python 3.14.4 no `.venv` do worker, Node 24.15.0,
Go 1.26.2 `windows/386`, Docker 29.8.0. A CI usa Ubuntu 24.04 e Go definido em
`go.mod`; a equivalência em runner Linux hospedado ainda não foi exercitada.

| Verificação | Resultado observado |
| --- | --- |
| Base anterior às mudanças: worker, avaliação, Angular e Go | 321 + 33 + 62 testes e suíte Go passaram |
| `pytest -c apps/ai-worker/pyproject.toml apps/ai-worker/tests evaluation/tests tests/ci -q` | **379 passaram**: 332 worker, 33 avaliação, 14 gate agregado; 15,15 s |
| `pytest tests/integration -q -k 'not imports_a_prepared_asrs_development_report'` | **11 passaram, 1 desmarcado**; 44,94 s; PostgreSQL real descartável |
| `npm run test:ci` em `apps/web` | **62 passaram**, 13 suítes |
| `npm run build` em `apps/web` | Passou sem warnings; inicial 337,86 kB, respeitando o budget existente |
| `go vet ./...` e `go test -count=1 ./...` em `apps/api` | Passaram; testes sem cache, 3,405 s |
| `ruff check --config apps/ai-worker/pyproject.toml apps/ai-worker evaluation tests/ci` | Passou |
| `pip check` no ambiente do worker | Passou, sem dependências quebradas |
| Actionlint 1.7.12 no workflow | Passou; ShellCheck e Pyflakes desabilitados, script Python executado nos 14 testes |
| `python -m hazard_ops.release --output .runtime/phase6-release-verified` em `apps/ai-worker` | `pass`, 12/12 verificações verdadeiras; `operational_approval: false` |

Os testes completos foram executados com processo novo. O Python global não tinha
LangGraph; essa tentativa inicial falhou na coleta e foi substituída pelo ambiente
do projeto. Ruff sem configuração explícita herdou regras externas e apontou oito
ocorrências preexistentes em `evaluation/`; o comando de CI usa explicitamente o
conjunto de regras já declarado no worker e não alterou esses arquivos. Não há
instalação editável de `evaluation/`: o pytest usa os caminhos definidos na
configuração existente do worker.

## Evidência sobre H1

A referência sintética completou os dois lotes: com orçamento, uma conclusão,
uma revisão e uma falha técnica intencional; sem orçamento, três revisões e
nenhuma chamada ao provedor. Os testes bloquearam oito perturbações de resultados:
omissão no lote sem orçamento, chamada indevida sem orçamento, duplicação no lote
sem orçamento, omissão no lote financiado, duplicação no lote financiado, evidência
inventada, hash de narrativa divergente e troca de identidades entre casos.

Um teste adicional impediu a criação de sockets, confirmou a execução offline e
simulou indisponibilidade do provedor sintético: o comando retornou 1 e preservou
o relatório `block`. Outro verificou hashes dos artefatos e a recusa de sobrescrever
uma execução anterior. O gate agregado aprovou apenas os quatro jobs completos e
bem-sucedidos; ausência de evidência e cada combinação de componente com `failure`,
`cancelled` ou `skipped` bloquearam.

O desenvolvimento com a skill `tdd` registrou falhas antes da implementação para
o comando ausente, resultado sem orçamento ausente, chamada sem orçamento,
telemetria duplicada e agregação sem resultados; os mesmos comportamentos passaram
após os ajustes. A evidência apoia H1 nos casos testados. Não é um estudo estatístico
de generalização nem evidência de melhora de F1, cobertura real ou segurança operacional.

## Artefatos, limpeza e pendências

Artefatos locais, ignorados pelo Git, em `apps/ai-worker/.runtime/`:

- `phase6-release-verified/`: relatório e cinco arquivos sintéticos com hashes.
- `phase6-python-final.xml`: relatório JUnit da regressão final.
- `phase6-integration.xml`: relatório JUnit da integração PostgreSQL.

O Compose exclusivo `hazard-phase6-verify`, na porta 55446, foi criado para a
validação e removido com seu container, rede e volume. As fixtures encerraram API
e workers e removeram os schemas de teste. Nenhum banco existente foi utilizado.

Não houve push, execução no GitHub Actions, configuração de proteção de branch,
release publicada ou implantação. A primeira execução hospedada continua necessária
para conferir instalação dos locks em Linux e os mecanismos de cache/upload.
O teste ASRS opcional foi deliberadamente desmarcado, sem leitura do teste reservado.
Não houve chamadas pagas ou inferência real, revisão especializada ou benchmark final.

## Continuação dos 60 pontos — apresentação local

O usuário autorizou implementação até onde houvesse acesso e decisões suficientes
e definiu o destino como **“Apresentação apenas local por enquanto”**. A janela
implementou operação e demonstração nesse destino e uma reanálise histórica para
decisão negativa. A apresentação foi efetivamente executada na máquina local e
encerrada após validação; não existe serviço externo implantado ou serviço de
apresentação deixado ativo por esta execução.

O primeiro comando foi `git status --short`: as alterações extensas preexistentes
da fase 5, os arquivos iniciais da fase 6 e `apps/api/api.exe` já estavam presentes.
Foram preservados, sem reset, commit, push ou publicação. Foram lidos `AGENT.md`,
roadmap, documentos exigidos das fases 4–6, arquitetura, ADRs e instruções Acrux.
O check de entrada não encontrou `.acrux/t3.md`; nenhuma inicialização T3 foi criada.

### Implementação e decisões

- [Operador local](../../infra/presentation/presentation.py): constrói pacote
  identificado por release, Angular de produção, API compilada, cópia do worker,
  locks, migrações e Compose existentes; registra versões, estado Git e hashes.
  Instala venv por release, verifica integridade, inicia serviços em loopback e
  supervisiona API/worker. Configuração externa, saúde, logs, volume, parada
  síncrona e backup estão documentados em [operations.md](operations.md).
- A instalação limpa encontrou a dependência Windows `tzdata` ausente dos locks
  históricos: `pip check` falhou após instalar Psycopg. O METADATA instalado
  declara `tzdata; sys_platform == "win32"`. O
  [lock adicional](../../infra/presentation/requirements-platform.lock.txt)
  fixa `2026.6` somente nessa plataforma, sem alterar fontes/locks congelados.
  Novo venv vazio da release final passou sem correção manual.
- O build empacotado recebe aviso sintético visível, fora do Angular e no fluxo
  do documento. O proxy valida Host/Origin, limita corpos, não encaminha cookies
  ou autorização e impede travessia e listagem de diretórios. Não foram alterados
  os contratos ou o limite loopback existente da API.
- [Preparação/verificação da demo](../../apps/ai-worker/hazard_ops/presentation.py)
  e [manifesto de dados](../../apps/ai-worker/examples/presentation/manifest.json):
  duas narrativas originais, fictícias, identificadas e permitidas para testes e
  apresentações. Importação/agendamento idempotentes pela API; preparação não
  cria revisões. Verificação somente leitura confere proveniência, identidade,
  regra determinística, evidência literal, ambiguidade e agregados.
- [Protocolo](benchmark-protocol.md), [reanálise](benchmark.md),
  [agregados](benchmark-results.json) e
  [revisão independente](benchmark-review.md): zero novas chamadas ou treino;
  resultados históricos já conhecidos, sem alegação de confirmação cega. O braço
  controlado tem 376 resultados e 42 ausências mantidas em 418. A decisão negativa
  não sustenta seleção operacional nem vantagem qualidade/custo. Dimensões sem
  referência especializada permanecem não avaliadas.
- O workflow inicial e sua política sintética foram preservados. A única extensão
  do workflow foi incluir `infra/presentation` no Ruff; as suítes existentes já
  coletam os novos testes. O gate agregado continua exigindo os mesmos quatro jobs.

Três subagentes nativos, com configuração herdada, tiveram propriedade exclusiva
de operação, demo e benchmark. O agente da demo recebeu depois a revisão científica
em contexto independente do produtor do benchmark. O coordenador integrou e
verificou os retornos. Foram usadas as skills `swarm`, `tdd`, `security-audit` e
`scientific-review`; revisão por IA não foi descrita como revisão humana.

### Validação integrada final

| Verificação efetivamente executada | Resultado |
| --- | --- |
| Base antes das mudanças | 379 Python/CI, 62 Angular, Go, Go vet, build Angular, Ruff e pip check passaram |
| Integração de base, PostgreSQL real descartável | 11 passaram, 1 desmarcado; 42,58 s |
| Regressão final Python/dados/CI | **410 passaram**, 27,14 s; JUnit preservado |
| Integração final com PostgreSQL descartável | **14 passaram, 1 desmarcado**, 75,99 s |
| Angular após `npm ci` | **62 passaram**, 13 suítes |
| Go vet e `go test -count=1 ./...` | Passaram; suíte final 3,527 s |
| Construção final `phase6-validated` | `npm ci`, build Angular e build Go passaram; fontes empacotados coincidem com a implementação atual |
| Instalação limpa em novo venv da release final | Dois locks históricos + lock de plataforma, `--no-deps`, `pip check`: passou, sem ajustes manuais |
| Grafo no ambiente instalado limpo | Política sintética executada com Python do novo venv e fontes empacotados: `pass`; `pip check` passou novamente |
| Ruff, incluindo `infra/presentation` | Passou |
| Actionlint 1.7.12 | Passou; ShellCheck/Pyflakes desabilitados como na validação inicial |
| Gate agregado preservado | 14 testes passaram; ausência/falha/cancelamento/job pulado bloqueiam |
| Política sintética em saída nova | `pass`, 12/12 checks; `operational_approval: false` |
| Reanálise histórica pelo coordenador | Todos os campos recomputados e hashes de protocolo/comando coincidiram com o JSON versionado |
| Revisão científica independente | Sólido com ressalvas para decisão negativa descritiva; sem aprovação final/especializada |
| `git diff --check` e links locais novos | Conferidos na finalização |

O teste de ASRS opcional continuou desmarcado. A integração aplicou migrações
001–004 em schemas isolados; o supervisor reaplicou as mesmas migrações em cada
reinicialização da apresentação, sem duplicar dados ou decisões. Os novos testes
cobrem 9 casos da CLI de demo, 11 de benchmark, 11 de operação e 3 integrações.

Comandos principais da regressão, na raiz:

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m pip check
& $python -m ruff check --config apps/ai-worker/pyproject.toml apps/ai-worker evaluation tests/ci infra/presentation
& $python -m pytest -c apps/ai-worker/pyproject.toml apps/ai-worker/tests evaluation/tests tests/ci -q
$env:HAZARD_TEST_DATABASE_URL = 'postgresql://hazard:hazard@127.0.0.1:55461/hazard'
& $python -m pytest tests/integration -q -k 'not imports_a_prepared_asrs_development_report'
go -C apps/api vet ./...
go -C apps/api test -count=1 ./...
npm --prefix apps/web run test:ci
go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.12 -shellcheck= -pyflakes= .github/workflows/phase6-ci.yml
```

A URL de integração exige uma base **nova e descartável** nessa porta: o recurso
usado nesta validação foi removido. Comandos para recriá-lo estão na fase 4;
o projeto Compose usado aqui foi `hazard-phase6-remaining-verify`, porta 55461.
Comandos de construção, instalação e execução da apresentação estão em
[operations.md](operations.md); use identificador novo se reconstruir um pacote.

### Navegador, persistência e recuperação

Navegador real pelas ferramentas autorizadas `preview_*` do T3, Angular de produção
servido em 8180, API 8181 e PostgreSQL 55460. Não foi usado dev server Angular.

1. Overview vazio, importação pelo formulário e agendamento de `phase6-demo-completed`
   e `phase6-demo-ambiguous`, com os payloads exatos do manifesto. O worker real
   concluiu ambos os jobs: análise Aircraft com citação `fecho` e análise
   `review_required` sem publicação com `ambiguous`/`synthetic_profile`.
2. O inspetor mostrou narrativa sintética, SHA, análise imutável, evidência literal
   e aviso de semântica não avaliada. Na fila foram registrados aprovação e
   rejeição ilustrativas, como `automation.presentation`, justificadas:
   “Simulação automatizada de registro de revisão; sem avaliação humana especializada.”
   Nenhum registro foi atribuído a pessoa ou especialista.
3. Overview confirmou 2 relatos, 1 conclusão original, 1 encaminhamento, 2 análises
   revisadas, 2 decisões e 0 pendências. AI Operations confirmou 2 chamadas settled,
   2 entradas de cache, 1 completed/1 review_required e USD 0,004 **fictícios**.
   O banner do pacote final identifica provedor determinístico e valores fictícios.
4. `prepare` executado duas vezes devolveu os mesmos IDs de jobs; `verify
   --require-reviews` passou. Os hashes dos resultados originais antes e depois
   das revisões coincidiram; a revisão ficou em registro separado.
5. O supervisor foi parado, `db-down` removeu o container preservando o volume,
   e a release final foi iniciada no venv limpo. A verificação após retomada
   confirmou os mesmos IDs, hashes, contagens e revisões. Navegador final:
   banner no fluxo normal (45 px), 3 canvases Overview e 2 AI Operations,
   sem erros de console ou overflow horizontal em 1280 × 800.
6. Backup `pg_dump -Fc` restaurado com `pg_restore --exit-on-error` em banco novo
   `hazard_restore` na instância descartável de integração. Conferidos 2 reports,
   2 narratives, 2 jobs, 2 analyses e 2 human_reviews. Os hashes das análises e a
   identificação/justificativa UTF-8 das revisões coincidiram exatamente.
7. Rollback de `phase6-validated` para a release anterior `phase6-a`, com schema
   compatível 001–004, manteve os mesmos dados e passou pela verificação. A release
   antiga teve `tzdata` instalado manualmente no diagnóstico inicial; somente a
   final foi instalada limpa pelo procedimento corrigido, sem ajuste manual.
8. Uma falha controlada encerrou somente o processo worker desta apresentação.
   O supervisor detectou a saída, encerrou API/web, removeu o lock e retornou erro
   explícito. Portas 8180/8181 ficaram livres. A falha intencional confirma o
   monitoramento; não é uma falha espontânea ignorada na entrega.

Arquivos de evidência locais ignorados, em `apps/ai-worker/.runtime/`:

- `phase6-remaining-final-python.xml`, `phase6-remaining-final-integration.xml`;
- `phase6-release-remaining-final/` e `phase6-benchmark-final.json`;
- `phase6-clean-installed-release/`: gate sintético executado no ambiente limpo;
- `phase6-demo-before-reviews.json`, `phase6-demo-after-reviews.json`,
  `phase6-demo-after-restart.json`, `phase6-demo-after-rollback.json`;
- `presentation/releases/phase6-validated/`, venv correspondente, logs e backup.

As capturas do navegador ficaram nos artefatos locais do T3. O parecer e os
agregados públicos não incluem narrativas ASRS, IDs dos relatos históricos ou
formulários privados. Os dados sintéticos de apresentação têm manifesto versionado.

### Limpeza, progresso e pendências

As abas abertas foram fechadas. API, worker, supervisor e servidores dos testes
foram encerrados. Os rótulos Compose dos dois volumes foram conferidos antes de
remover containers, redes e volumes dos projetos exclusivos `hazard-presentation`
e `hazard-phase6-remaining-verify`. Isso removeu também o banco de restauração.
Não restaram listeners em 8180, 8181, 55460 ou 55461 nem stacks Compose desta janela.
Pacotes, venvs, logs e backup locais foram preservados como artefatos ignorados.

**80/100 pontos implementados:** CI 20 + gate 20 preservados; operação local 20 +
demo local 20 acrescentados. Benchmark 20 parcial, sem crédito integral. Essa
contagem usa os cinco blocos originais e não confunde escopo com aceite operacional.

Continuam pendentes: execução hospedada do workflow e proteção de branch
(sem publicação autorizada), confirmação independente final da comparação,
referências e revisão especializadas, semântica/relevância e custo econômico.
O braço controlado permanece parcial; não foi retomado seletivamente. Novas
chamadas pagas ou uso dos 417 relatos reservados exigem autorização e protocolo
compatíveis, sem usá-los para seleção/calibração. O contexto atual autoriza
somente apresentação local; nenhum deploy externo foi realizado ou necessário
para satisfazer esse destino. Não há declaração de 100% ou aceite do modelo.
