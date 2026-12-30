# Fase 5 — tarefas

## Parte 1 (concluída — ~60%)

- [x] **T5.1** Documentar `spec.md`, `plan.md` e `tasks.md` com o recorte Parte 1 / Parte 2 e decisão de Tailwind CSS v4.
- [x] **T5.2** Inicializar `apps/web/` com Angular standalone + TypeScript estrito + Tailwind CSS v4 + `proxy.conf.json` e validar build inicial.
- [x] **T5.3** (Subagente Backend) Criar migração `infra/database/003_reviews.sql`, atualizar `contracts/openapi/hazard.v1.json` e implementar endpoints de perfis, incidentes, fila de revisão e revisões humanas em `apps/api/` com testes.
- [x] **T5.4** (Subagente Frontend Core) Implementar `core/contracts`, `core/api`, `core/state`, componentes reutilizáveis em `shared/ui` (incluindo `EvidenceHighlighterComponent` sem `innerHTML`), `AppShellComponent` e rotas reservadas de `overview` e `ai-operations`, com testes unitários.
- [x] **T5.5** (Subagente Incidents) Implementar `features/incidents` (lista filtrável, fluxo de importação ASRS com SHA-256 + agendamento + polling de job, e tela de detalhe com narrativa, evidências, análise original e revisões) e testes.
- [x] **T5.6** (Subagente Review Queue) Implementar `features/review-queue` (fila filtrável, comparação análise original × narrativa e formulário de revisão humana imutável) e testes.
- [x] **T5.7** (Coordenador) Integrar rotas em `app.routes.ts`, validar `go test`, `go vet`, `ng build`, testes Angular, OpenAPI e migrações/E2E em PostgreSQL.
- [x] **T5.8** (Subagente Revisor) Revisão independente de código, tipagem, segurança e aderência aos contratos; ajustes aplicados, execução registrada em `docs/phase-5/execution.md` e `docs/roadmap.md` atualizado.

## Parte 2 (concluída em 30/12/2026)

- [x] **T5.9** Endpoints agregados `GET /v1/overview` e `GET /v1/ai-operations` em Go + OpenAPI.
- [x] **T5.10** Módulo **Overview** com indicadores e gráficos ECharts.
- [x] **T5.11** Módulo **AI Operations** com telemetria FinOps (orçamento, saldo retido, cache, falhas, versões do motor) e gráficos ECharts.
- [x] **T5.12** Validação E2E em navegador cobrindo os 4 módulos ponta a ponta contra API Go + PostgreSQL + Worker Python.
