# Hazard

<img src="assets/hazard-icon.png" alt="Ícone do Hazard" width="96">

Plataforma de apoio à análise de relatos de segurança operacional. O primeiro recorte é a aviação. A proposta é classificar relatos, extrair fatores com evidência textual, recuperar casos semelhantes e encaminhar resultados inconclusivos para revisão humana.

O projeto está na fase de documentação e estruturação do monorepo.

| Módulo planejado | O que o analista poderá fazer |
| --- | --- |
| Overview | Acompanhar tendências e indicadores dos relatos |
| Incidents | Ler o relato original, consultar a análise, verificar evidências e comparar casos |
| Review Queue | Aprovar ou corrigir análises e registrar a justificativa |
| AI Operations | Acompanhar qualidade, custo, falhas e versões do motor |

O produto foi proposto como demonstração de pesquisa e apoio analítico. O uso operacional depende de validação e revisão especializada. Causa raiz, severidade e decisões críticas ficam fora do escopo inicial.

## Commits

Na raiz do projeto, execute `npm ci --prefix tools/commitlint` com Node.js 22.12 ou superior para instalar as ferramentas e ativar o hook do Git.

Use o formato `tipo(escopo): assunto`, como `feat(item): subject`. O hook valida a mensagem antes de criar o commit.

## Documentação

- [Instruções do projeto e vocabulário](AGENT.md)
- [Instruções para Claude](claude.md)
- [Arquitetura e organização do monorepo](docs/architecture/README.md)
- [Registros de decisão arquitetural](docs/adr/README.md)
- [Roadmap e critérios de entrega](docs/roadmap.md)

## Estrutura do monorepo

| Diretório | Conteúdo previsto |
| --- | --- |
| [apps/](apps/) | Angular em `web/`, API Go em `api/` e motor Python em `ai-worker/` |
| [contracts/](contracts/) | OpenAPI em `openapi/` e esquemas versionados de jobs e resultados em `schemas/` |
| [evaluation/](evaluation/) | Manifestos de dados em `datasets/`, avaliadores em `evaluators/` e benchmarks em `experiments/` |
| [infra/](infra/) | Ambiente local em `docker/` e migrações em `database/` |
| [assets/](assets/) | Logotipo e ícone em SVG e PNG para uso compartilhado |
| [docs/](docs/) | Arquitetura, decisões e roadmap |
