# Hazard

<img src="assets/hazard-icon.png" alt="Ícone do Hazard" width="96">

Plataforma de apoio à análise de relatos de segurança operacional. O primeiro recorte é a aviação. A proposta é classificar relatos, extrair fatores com evidência textual, recuperar casos semelhantes e encaminhar resultados inconclusivos para revisão humana.

O monorepo reúne um pipeline Python de preparação e avaliação dos dados ASRS, um motor de pesquisa com LangGraph e um fluxo local de importação e análise assíncrona via API Go e PostgreSQL. [Execução local da Fase 4](docs/phase-4/README.md) · [Roadmap](docs/roadmap.md)

| Módulo planejado | O que o analista poderá fazer |
| --- | --- |
| Overview | Acompanhar tendências e indicadores dos relatos |
| Incidents | Ler o relato original, consultar a análise, verificar evidências e comparar casos |
| Review Queue | Aprovar ou corrigir análises e registrar a justificativa |
| AI Operations | Acompanhar qualidade, custo, falhas e versões do motor |

O produto foi proposto como demonstração de pesquisa e apoio analítico. O uso operacional depende de validação e revisão especializada. Causa raiz, severidade e decisões críticas ficam fora do escopo inicial.

## Executar no Docker Desktop

Com o Docker Desktop em execução e no modo de containers Linux, rode na raiz do repositório:

```powershell
docker compose -f infra/docker/compose.yaml up -d --build --wait
```

Abra [http://localhost:4200](http://localhost:4200). Se a porta estiver ocupada, defina `$env:HAZARD_WEB_PORT = '4201'` antes de subir e acesse a porta escolhida.

O Compose aplica as migrações do PostgreSQL antes de iniciar a API e o worker. O worker usa o perfil de demonstração `deterministic.v1`, que dispensa Ollama e chaves de API. Você pode importar um relato e agendar a análise pela interface.

Para executar o worker com `qwen3:4b` no Ollama local, siga a [configuração do perfil no Docker Desktop](docs/phase-4/README.md#ollama-no-docker-desktop).

`docker compose -f infra/docker/compose.yaml logs -f` acompanha os serviços. `docker compose -f infra/docker/compose.yaml down` encerra o ambiente e preserva o volume do banco.

## Commits

Na raiz do projeto, execute `npm ci --prefix tools/commitlint` com Node.js 22.12 ou superior para instalar as ferramentas e ativar o hook do Git.

Use o formato `tipo(escopo): assunto`, como `feat(item): subject`. O hook valida a mensagem antes de criar o commit.

## Documentação

- [Instruções do projeto e vocabulário](AGENT.md)
- [Instruções para Claude](claude.md)
- [Arquitetura e organização do monorepo](docs/architecture/README.md)
- [Registros de decisão arquitetural](docs/adr/README.md)
- [Roadmap e critérios de entrega](docs/roadmap.md)
- [Padrão visual: cores, tipografia, componentes e elementos 3D](design/README.md)
- [Conjunto de dados ASRS](docs/dataset/README.md)
- [Protocolo da fase 1](docs/phase-1/plan.md)
- [Partições e taxonomia do baseline](docs/dataset/particoes.md)
- [Primeiro benchmark de classificação](docs/dataset/benchmark.md)
- [Instalação e execução do motor](apps/ai-worker/README.md)
- [Contratos de análise v1](contracts/schemas/README.md)
- [Protocolo da fase 2](docs/phase-2/plan.md)
- [Benchmark real do motor e limitações](docs/phase-2/benchmark.md)
- [Revisão independente da fase 2](docs/phase-2/review.md)
- [Avaliações e FinOps locais da fase 3](docs/phase-3/README.md)
- [API, fila PostgreSQL e integração local da Fase 4](docs/phase-4/README.md)
- [Fase 6: CI, apresentação local, demonstração e limites do benchmark](docs/phase-6/README.md)

## Estrutura do monorepo

| Diretório | Conteúdo previsto |
| --- | --- |
| [apps/](apps/) | Angular em `web/`, API Go em `api/` e motor Python em `ai-worker/` |
| [contracts/](contracts/) | OpenAPI em `openapi/` e esquemas versionados de jobs e resultados em `schemas/` |
| [evaluation/](evaluation/) | Manifestos de dados em `datasets/`, avaliadores em `evaluators/` e benchmarks em `experiments/` |
| [infra/](infra/) | Ambiente local em `docker/` e migrações em `database/` |
| [assets/](assets/) | Logotipo e ícone em SVG e PNG para uso compartilhado |
| [docs/](docs/) | Arquitetura, decisões, roadmap e documentação dos dados |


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

[Benchmark completo](docs/phase-2/benchmark-functional-v3.md) · [Protocolo](docs/phase-2/experiment-functional-v3.md) · [Exemplos predefinidos](docs/phase-2/examples-functional-v3.md) · [Revisão independente](docs/phase-2/review-functional-v3-final.md).
