# Fase 6 — apresentação local e avaliação com limites

O destino de apresentação definido pelo usuário nesta janela é **apenas local**.
CI e gate técnico foram preservados; operação e demonstração locais foram
acrescentadas. A fase permanece aberta. São cinco blocos com peso de 20 pontos,
definidos antes da implementação.
Os pesos medem cobertura do escopo, não horas, linhas de código ou prontidão operacional.

| Bloco | Peso | Estado atual |
| --- | --- | --- |
| Automação de testes e avaliações em CI | 20% | Implementado: Python, Go, Angular, integração PostgreSQL e artefatos por revisão Git; execução hospedada pendente |
| Critérios técnicos de release da demonstração | 20% | Implementado: política versionada, cenários sintéticos, rejeições e job agregador |
| Implantação e operação do ambiente de apresentação | 20% | Implementado para o destino local autorizado: pacote, instalação limpa, configuração, migrações, saúde, persistência, backup/recuperação e rollback |
| Demonstração completa com dados de apresentação | 20% | Implementado e exercitado em navegador real: dois casos sintéticos, conclusão/ambiguidade, revisão ilustrativa separada, Overview e AI Operations |
| Benchmark final e decisão de qualidade/custo | 20% | Parcial: auditoria, protocolo de reanálise, quatro alternativas históricas, resultados recalculados e decisão negativa revisada; confirmação independente final e referências especializadas pendentes |

**Progresso conservador: 80/100 pontos de escopo implementados**, contando somente
os quatro blocos integralmente implementados. O trabalho parcial do quinto bloco
está entregue, mas seus 20 pontos não são contabilizados como concluídos; não foram
inventados pesos internos para convertê-lo em percentual. Os 40 pontos iniciais
foram preservados. Isso não mede prontidão operacional nem significa que todos os
critérios de saída estejam cumpridos: CI hospedada e proteção de branch continuam
pendentes, sem autorização de publicação. Não há encerramento da fase 6.

[Operação e instalação](operations.md) · [Dados e roteiro da demonstração](demo.md) ·
[Protocolo da reanálise](benchmark-protocol.md) · [Benchmark e decisão](benchmark.md) ·
[Revisão científica independente](benchmark-review.md) · [Execução e pendências](execution.md) ·
[Escopo e divisão do trabalho](implementation.md)

O pacote foi preparado e executado na máquina local; não foi publicado em serviço
externo. Não houve inferência nova, uso preditivo do teste reservado, chamadas pagas,
mudança nos contratos, migrações ou fontes congelados. A revisão pela interface foi
identificada como simulação automatizada, sem atribuição a um especialista.

## Contexto que orientou os 40 pontos iniciais

A fase 2 registrou macro F1 0,017194 e cobertura de publicação de 4,31%, abaixo do
baseline de classificação. A fase 3 encerrou o aprendizado com benchmark parcial
e calibração independente pendente. As fases 4 e 5 demonstraram controles e fluxo
locais com inferência determinística. Esses fatos favorecem primeiro automatizar
regressões técnicas já verificáveis. Uma aprovação sintética não pode promover
o motor a uso operacional nem estabelecer um limiar empírico de qualidade.

[Roadmap](../roadmap.md) · [Benchmark v3](../phase-2/benchmark-functional-v3.md) ·
[Fechamento da fase 3](../phase-3/completion.md) · [Entrega da fase 5](../phase-5/execution.md)

## Pesquisa e hipótese

Referências consultadas em 30/12/2026:

1. Breck et al., **The ML Test Score** (2017),
   [Google Research](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/).
   A rubrica distingue testes de dados, modelo, infraestrutura e monitoramento.
   Aplicação ao Hazard: exigir evidência técnica por componente e registrar
   separadamente o que ainda falta para avaliar qualidade e operação. A rubrica
   não fornece um limiar de F1 adequado ao Hazard nem fundamenta os pesos de 20%.
2. Anthropic, **Demystifying evals for AI agents** (09/01/2026),
   [artigo de engenharia](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).
   O artigo descreve avaliadores por código, modelo e humanos, com vantagens e
   limitações distintas, e o uso complementar de regressão e avaliação de capacidade.
   Aplicação: verificações determinísticas para identidade, evidência literal,
   encaminhamento e orçamento; avaliação humana e semântica permanece pendente.
3. GitHub, [sintaxe de workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
   Referência de implementação para dependências entre jobs, permissões e condições.

**H1 — hipótese de engenharia:** uma suíte sintética fixa, executada sem rede no
caminho de avaliação e com aprovação condicionada a todos os componentes, consegue
bloquear regressões de identidade, evidência literal, completude, roteamento e
orçamento antes de disponibilizar uma candidata à demonstração.

A previsão testável é: a execução de referência passa; omissões, duplicações,
citações inventadas, identidades trocadas e chamadas sem orçamento bloqueiam;
uma falha do provedor que afete a conclusão retorna código diferente de zero.
Os testes exercitam essas perturbações. Isso fornece evidência restrita aos casos
codificados, sem estimar sensibilidade geral, redução de incidentes ou qualidade
em relatos ASRS. O desenho é uma hipótese local apoiada pelas referências, não
uma reprodução experimental dos artigos.

## Política `synthetic-demo.v1`

O comando [hazard_ops.release](../../apps/ai-worker/hazard_ops/release.py) gera
entradas fixas e executa o grafo real com `DemoInference` e `DemoRetriever`:

| Cenário | Resultado exigido |
| --- | --- |
| `demo-completed`, com orçamento fictício | `completed`, com classificação e evidência literal válidas |
| `demo-review`, com orçamento fictício | `review_required` |
| `demo-failure`, com orçamento fictício | `technical_failure` intencional e tratada |
| Os três casos com orçamento zero | `review_required`, sem publicação, motivo `budget_exhausted`, bloqueio de cada tentativa e nenhuma chamada ao provedor |

Em ambos os lotes, cada resultado deve corresponder exatamente à identidade da
entrada, sem duplicações ou ausências; as evidências publicadas são revalidadas e
a telemetria precisa ser válida. A falha técnica intencional testa tratamento de
erro; não é uma tolerância de 1/3 para falhas técnicas reais. Os preços são fictícios.

O relatório `release.json` registra a política, decisão `pass`/`block`, verificações,
avaliações recalculadas, hashes dos fontes Python e hashes dos cinco artefatos de
entrada/resultado/resumo. UUIDs e tempos variam entre execuções; não se exige
identidade byte a byte dos relatórios. O diretório de saída deve ser novo para
preservar evidências anteriores. Falha ou bloqueio retorna código 1; aprovação, 0.

`scope: synthetic-demo-only` e `operational_approval: false` estão presentes até
na aprovação. As métricas de classificação do lote são apenas diagnóstico sintético;
não há comparação com o baseline real, limiar de F1, latência ou custo operacional.

## CI e condição agregada

[Hazard CI](../../.github/workflows/phase6-ci.yml) executa em `push`, `pull_request`
e acionamento manual, sem filtro de caminhos que possa deixar o gate pendente:

- Python 3.14: dependências dos locks existentes, `pip check`, Ruff com a configuração
  do worker, testes do worker/dados e a política sintética.
- Go: versão de `go.mod`, `go vet`, testes sem cache e build.
- Node 24: `npm ci`, testes Angular e build com os budgets existentes.
- PostgreSQL 18 descartável: testes de API, fila, worker, revisão e operações,
  com migrações 001–004 aplicadas pelas fixtures. O único teste que exige o corpus
  ASRS local é explicitamente desmarcado; o teste reservado não é carregado.
- `Demo release gate`: roda com `always()` e exige `success` nos quatro jobs.
  Falha, cancelamento ou job pulado bloqueia a candidata.

As Actions estão fixadas nos SHAs das tags v7, conferidos no upstream na data
da pesquisa. O token possui somente `contents: read`; checkout não persiste
credenciais. Não há secrets de produção, `pull_request_target`, publicação ou deploy.
O banco usa credenciais públicas exclusivas do serviço descartável do job.
Dependências precisam de rede para instalação; as avaliações sintéticas não
usam endpoints de modelos. Artefatos e relatórios JUnit têm retenção de 14 dias
e nomes vinculados a `github.sha`. Binários de CI não são releases publicadas.

Para proteção de branch, o check a exigir é **Demo release gate**. A configuração
no servidor GitHub não foi alterada; até habilitá-la, o workflow informa o bloqueio
mas não impede por si só um merge administrativo. O recorte não inclui política
de acesso ao ambiente público.

## Reproduzir localmente

Use o ambiente do worker já instalado conforme o
[README do motor](../../apps/ai-worker/README.md). Na raiz, em PowerShell:

```powershell
$python = (Resolve-Path apps/ai-worker/.venv/Scripts/python.exe).Path
& $python -m pip check
& $python -m ruff check --config apps/ai-worker/pyproject.toml apps/ai-worker evaluation tests/ci infra/presentation
& $python -m pytest -c apps/ai-worker/pyproject.toml apps/ai-worker/tests evaluation/tests tests/ci -q
Push-Location apps/ai-worker
& $python -m hazard_ops.release --output .runtime/phase6-release-local
Pop-Location
go -C apps/api vet ./...
go -C apps/api test -count=1 ./...
npm --prefix apps/web run test:ci
npm --prefix apps/web run build
```

Para integração, forneça `HAZARD_TEST_DATABASE_URL` de um PostgreSQL descartável
conforme a [execução da fase 4](../phase-4/README.md), e execute:

```powershell
& $python -m pytest tests/integration -q -k 'not imports_a_prepared_asrs_development_report'
```

O runner de integração cria e remove um schema por teste e encerra os processos
iniciados. [Validação desta entrega](execution.md).
