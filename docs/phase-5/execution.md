# Fase 5 — registro de execução (Parte 1)

## Escopo e recorte

Esta janela entregou a **Parte 1 da Fase 5 (~60% da fase)**, fechando o critério principal de fluxo operacional do roadmap (*completar o caminho da importação à revisão e consultar a análise original e a revisão registrada*).

- **Entregue (Parte 1)**: persistência imutável de revisões humanas (`003_reviews.sql`), extensão OpenAPI 3.1 e 6 endpoints Go (`analysis-profiles`, `incidents`, `incidents/{report_id}`, `review-queue`, `POST/GET reviews`), aplicação Angular 22 standalone + **Tailwind CSS v4** (`--style=tailwind`, zero arquivos CSS de componente), núcleo tipado e kit UI compartilhado, módulos completos **Incidents** (listagem, importação ASRS com SHA-256 UTF-8, agendamento com polling e detalhe com destaque seguro de evidências) e **Review Queue** (fila priorizada, comparação análise original × narrativa e formulário de revisão humana imutável), além das rotas reservadas de **Overview** e **AI Operations**.
- **Reservado para a Parte 2 (~40%)**: endpoints agregados `GET /v1/overview` e `GET /v1/ai-operations`, painéis de indicadores e gráficos **ECharts** em Overview e AI Operations, e validação E2E em navegador dos 4 módulos.

## Decisão de estilização

Os ADRs existentes (`adr-0001` a `adr-0005`) não especificam framework de estilização (`docs/architecture/README.md` cita Angular Material e ECharts como referência). Como o Angular CLI 22 oferece suporte nativo oficial ao **Tailwind CSS v4** (`--style=tailwind`, `@tailwindcss/postcss`), toda a estilização da interface usa exclusivamente classes utilitárias Tailwind v4 em templates, com apenas `apps/web/src/styles.css` declarando `@import 'tailwindcss';` e tokens `@theme`. Nenhum componente possui arquivo `.css`/`.scss` ou bloco `styles`.

## Orquestração por subagentes

| Onda | Subagente | Propriedade exclusiva | Resultado |
| --- | --- | --- | --- |
| Onda 1 | Backend API Engineer | `infra/database/003_reviews.sql`, `contracts/openapi/hazard.v1.json`, `apps/api/**` | 6 endpoints + migração + OpenAPI + testes Go verdes |
| Onda 1 | Frontend Core & UI Kit Engineer | `apps/web/src/styles.css`, `index.html`, `core/**`, `shared/ui/**`, `layout/**`, `overview`, `ai-operations` | Contratos estritos, `HazardApiClient`, `EvidenceHighlighter`, `AppShell`, 18 testes Vitest |
| Onda 2 | Incidents Module Engineer | `apps/web/src/app/features/incidents/**` | Lista filtrável, importação ASRS + agendamento/polling, detalhe + evidências + revisões, 5 testes Vitest |
| Onda 2 | Review Queue Module Engineer | `apps/web/src/app/features/review-queue/**` | Fila priorizada, revisão humana imutável, histórico auditável, 8 testes Vitest |
| Onda 3 | Independent Security & Code Reviewer | Auditoria somente leitura de segurança, invariantes, contratos, tipagem e estilo | 0 Blockers, 1 Major, 5 Minors — todos resolvidos e revalidados |

## Validação executada

1. **Backend Go**:
   - `go -C apps/api vet ./...` — PASS (0 diagnósticos)
   - `go -C apps/api test ./...` — PASS (`ok hazard/api`, cobrindo Fase 4 + novos endpoints de perfis, incidentes, fila de revisão e revisões humanas)
2. **Frontend Angular + TypeScript estrito**:
   - `npx --prefix apps/web tsc --noEmit -p apps/web/tsconfig.app.json` — PASS (0 erros, `strict` + `noUncheckedIndexedAccess`, zero `any`)
   - `npx --prefix apps/web tsc --noEmit -p apps/web/tsconfig.spec.json` — PASS (0 erros)
   - `npm --prefix apps/web run test:ci` — PASS (**8 suítes, 30 testes Vitest aprovados** em 3,34 s)
   - `npm --prefix apps/web run build` — PASS (build de produção com lazy chunks em 3,43 s; bundle inicial `88,06 kB` transfer)
3. **Contratos e Banco / Fluxo Ponta a Ponta (PostgreSQL 18 via Docker Compose descartável)**:
   - Migrações `001_queue.sql`, `002_finops.sql` e `003_reviews.sql` aplicadas **duas vezes** em sequência com `psql -X -v ON_ERROR_STOP=1` — PASS (idempotência confirmada)
   - Regressão Fase 4: `pytest tests/integration/test_phase4.py -q` — PASS (`7 passed, 1 skipped`)
   - Fluxo E2E Fase 5 real (`Go API` + `PostgreSQL 18` + `python -m hazard_queue --once`): `GET /healthz` → `GET /v1/analysis-profiles` → `POST /v1/imports/asrs` → `POST /v1/reports/{id}/analysis-jobs` → worker processando e publicando análise → `GET /v1/incidents` → `GET /v1/review-queue?status=pending` → `POST /v1/reports/{id}/analyses/{ver}/reviews` (com justificativa UTF-8 acentuada) → `GET /v1/incidents/{id}` (análise original preservada + revisão registrada conferida byte a byte) → `GET /v1/review-queue?status=reviewed` — PASS
   - Validação JSON do `contracts/openapi/hazard.v1.json` (OpenAPI 3.1.0, 10 paths, 19 schemas, restrição condicional `if`/`then`/`else` em `CreateHumanReview`) — PASS

## Ajustes pós-revisão independente

Todos os achados da revisão independente foram corrigidos antes do fechamento:
- Removidas todas as asserções `!` e casts `as` em código de produção (`review-queue-page.ts`, `incidents-page.ts`, `api-error.ts`, `taxonomy.ts`) e em teste (`review-decision-form.spec.ts`).
- Aplicado fallback `(analysis.result.evidence_semantics ?? 'not_assessed') === 'not_assessed'` para preservar o aviso do `ADR-0003` quando o campo default for omitido.
- Corrigidos `track` em `@for` para `$index` em listas de citações, fatores, motivos e casos recuperados.
- Removido `providedIn: 'root'` redundante dos facades de página para garantir escopo explícito de componente e limpeza de timers via `DestroyRef`.
- Adicionado `limit: 100` em deep-links `/review-queue?analysis=<uuid>` e restrição `if`/`then`/`else` em `CreateHumanReview` no OpenAPI.

## Limitações conhecidas / pendente na Parte 2

- Navegação automatizada em navegador real (Playwright/E2E) contra o stack completo ficou para a Parte 2 (T5.12), quando os 4 módulos estiverem completos.
- `Overview` e `AI Operations` permanecem como rotas reservadas sem métricas simuladas até a entrega de `GET /v1/overview`, `GET /v1/ai-operations` e dos gráficos ECharts.

## Parte 2 concluída em 30/12/2026

As pendências históricas acima foram resolvidas: endpoints Overview e AI Operations,
migração004 idempotente, contratos Go/OpenAPI/TypeScript, EChartsPanel e os dois
módulos funcionais. A raiz abre /overview e os badges Parte2 foram removidos.
Backend, Overview e AI Operations tiveram subagentes com posse exclusiva; revisão
independente somente leitura usou security-audit. O coordenador concluiu os ajustes
após limite de uso do agente AI Operations.

Correções: snapshots REPEATABLE READ, custo unitário indisponível em moedas mistas,
totais explicitamente históricos, pizzas sem setores fictícios quando soma zero,
rótulo overrun como excesso registrado sobre reserva. Completed não é aceite humano.
Importação direta dos formatadores mantém ECharts em chunk lazy.

Validação executada:
- go vet e go test ./... em apps/api: PASS.
- tsc --noEmit com tsconfig.app.json e tsconfig.spec.json: PASS.
- npm --prefix apps/web run test:ci: 13 suítes,62 testes PASS.
- npm --prefix apps/web run build: PASS sem warnings; inicial337,86kB,
  transferência estimada86,18kB; ECharts em chunk lazy574,54kB.
- OpenAPI3.1.0 validado com openapi-spec-validator:12 paths,32 schemas,
 84 referências resolvidas em3 arquivos locais.
- PostgreSQL18.6 descartável, compose.phase4.yaml, projeto hazard-phase5-verify,
 porta55439: migrações001–004 aplicadas duas vezes, todas PASS.
- pytest tests/integration/test_phase4.py -q:7 passed,1 skipped.
  Teste opcional do corpus ASRS não habilitado.
- pytest tests/integration/test_phase5_operations.py -q:4 passed; execução final28,11s.
  Cobertura: vazio/parâmetros, worker/reviews imutáveis, filtros/custos/cache,
  moedas mistas, retentativas/falhas.
- Navegador real T3 contra Angular4200/API8080/PostgreSQL55439: Overview vazio,
  CTA Incidents, importação pelo formulário e agendamento deterministic.v1,
  worker Python real, análise Aircraft, fila com narrativa/evidência original,
  revisão approved com identificação e justificativa UTF-8; Overview confirmou
 1 incidente,1 análise revisada,1 revisão e0 pendências. AI Operations confirmou
 1 chamada settled,1 entrada cache, USD0.002 e versões do motor.
  Overview renderizou3 canvases e AI Operations2, sem erros de console ou
  overflow horizontal a1280px.

A demonstração usa inferência determinística identificada, sem inferência paga;
não comprova qualidade operacional de modelo. Auditoria automática Acrux não
emitiu recibo readyToFinish: comparou todo o trabalho não commitado com o último
commit e apontou convenções genéricas de nomes/tamanho de funções, incluindo
Parte1 e objetos declarativos ECharts. Validações reais acima foram executadas
separadamente; não se declara aprovação automática desse auditor.

Limpeza confirmada: API e ng serve encerrados; aba de navegador fechada; container, rede e volume descartáveis removidos. Nenhum listener nas portas8080,4200,55439 ao final. git diff --check passou.
