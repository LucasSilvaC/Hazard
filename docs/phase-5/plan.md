# Fase 5 — plano técnico (Parte 1)

## 1. Persistência (`infra/database/003_reviews.sql`)

Migração aditiva, transacional e reexecutável protegida por `pg_advisory_xact_lock(hashtext('hazard:infra/database/003_reviews.sql'))`:

- Tabela `human_reviews`:
  - `review_id uuid PRIMARY KEY DEFAULT gen_random_uuid()`
  - `analysis_version uuid NOT NULL REFERENCES analyses(analysis_version)`
  - `decision text NOT NULL CHECK (decision IN ('approved', 'corrected', 'rejected'))`
  - `corrected_label text CHECK (corrected_label IS NULL OR corrected_label IN ('Human Factors', 'Aircraft', 'Procedure', 'Company Policy', 'Documentation', 'Parts and Tools', 'Other Operations'))`
  - `justification text NOT NULL CHECK (length(btrim(justification)) > 0)`
  - `reviewer_id text NOT NULL CHECK (length(btrim(reviewer_id)) > 0)`
  - `created_at timestamptz NOT NULL DEFAULT clock_timestamp()`
  - `CHECK ((decision = 'corrected') = (corrected_label IS NOT NULL))`
- Trigger `human_reviews_immutable` reutilizando `reject_immutable_update()` para garantir histórico auditável sem sobrescrita.
- Índices para consultas da UI:
  - `human_reviews_analysis_created_idx ON human_reviews (analysis_version, created_at DESC, review_id)`
  - `jobs_report_created_idx ON jobs (report_id, created_at DESC, job_id)`
  - `analyses_created_idx ON analyses (created_at DESC, analysis_version)`

## 2. Contratos REST (`contracts/openapi/hazard.v1.json` e `apps/api/`)

Todos os endpoints existentes da Fase 4 permanecem intactos e compatíveis. Novos endpoints da Parte 1:

| Operação | Comportamento |
| --- | --- |
| `GET /v1/analysis-profiles` | Lista os perfis cadastrados em `analysis_profiles` (`profile_id`, `max_attempts`, `lease_seconds`, `retry_delay_seconds`) ordenados por `profile_id`. |
| `GET /v1/incidents` | Lista incidentes com filtros opcionais `q` (busca por `report_id` ou `acn`), `job_state` (`queued`, `running`, `succeeded`, `failed`), `analysis_status` (`completed`, `review_required`, `none`), `review_state` (`pending`, `reviewed`, `all`) e `limit` (1..100, padrão 50). Retorna envelope `{ "items": IncidentSummary[], "total": int }`. |
| `GET /v1/incidents/{report_id}` | Retorna detalhe completo do incidente: `report_id`, `acn`, `narratives` (com `narrative`, `narrative_version`, `narrative_sha256`, `source_revision`, `group_id`), `jobs` (lista de `Job`), `analyses` (lista de `PublishedAnalysisDetail` incluindo `narrative_version`, `profile_id`, `created_at`, `result` e `reviews` vinculados). Retorna 404 se o relato não existir. |
| `GET /v1/review-queue` | Lista análises publicadas para revisão humana com filtro `status` (`pending` padrão, `reviewed`, `all`), `limit` (1..100, padrão 50) e `offset` (padrão 0) para paginação. Por padrão (`pending`) prioriza análises sem revisão humana (`review_required` primeiro, depois `completed` mais recentes). Retorna `{ "items": ReviewQueueItem[], "total": int }`. |
| `POST /v1/reports/{report_id}/analyses/{analysis_version}/reviews` | Registra uma revisão humana imutável para uma análise publicada pertencente ao `report_id`. Valida JSON estrito (`decision`, `corrected_label`, `justification`, `reviewer_id`), obrigatoriedade de `corrected_label` apenas quando `decision == 'corrected'`, retorna `201 Created` com `HumanReview`, `400` em entrada inválida e `404` se relato ou análise não existir. |
| `GET /v1/reports/{report_id}/analyses/{analysis_version}/reviews` | Lista todas as revisões registradas para a análise em ordem cronológica reversa (`{ "items": HumanReview[] }`). Retorna `404` se relato ou análise não existir. |

### Contratos de dados JSON (canônicos entre Go, OpenAPI e Angular)

```json
// AnalysisProfile
{ "profile_id": "deterministic.v1", "max_attempts": 3, "lease_seconds": 30, "retry_delay_seconds": 1 }

// HumanReview
{
  "review_id": "uuid",
  "report_id": "string",
  "analysis_version": "uuid",
  "decision": "approved | corrected | rejected",
  "corrected_label": "Human Factors | ... | null",
  "justification": "string",
  "reviewer_id": "string",
  "created_at": "date-time"
}

// CreateHumanReviewRequest
{
  "decision": "approved | corrected | rejected",
  "corrected_label": "string | null (optional when not corrected)",
  "justification": "string",
  "reviewer_id": "string"
}

// IncidentSummary
{
  "report_id": "string",
  "acn": "string",
  "narrative_count": 1,
  "latest_narrative_version": "string",
  "latest_job_id": "uuid | null",
  "latest_job_state": "queued | running | succeeded | failed | null",
  "latest_profile_id": "string | null",
  "latest_analysis_version": "uuid | null",
  "latest_analysis_status": "completed | review_required | null",
  "latest_classification_label": "string | null",
  "review_count": 0,
  "latest_review_decision": "approved | corrected | rejected | null",
  "updated_at": "date-time | null"
}

// IncidentDetail
{
  "report_id": "string",
  "acn": "string",
  "narratives": [
    {
      "report_id": "string",
      "narrative_version": "string",
      "source_revision": "string",
      "group_id": "string",
      "narrative_sha256": "64-hex",
      "narrative": "string"
    }
  ],
  "jobs": [ /* Job */ ],
  "analyses": [
    {
      "job_id": "uuid",
      "analysis_version": "uuid",
      "narrative_version": "string",
      "profile_id": "string",
      "created_at": "date-time",
      "result": { /* analysis-result.v1 */ },
      "reviews": [ /* HumanReview */ ]
    }
  ]
}

// ReviewQueueItem
{
  "report_id": "string",
  "acn": "string",
  "narrative_version": "string",
  "profile_id": "string",
  "job_id": "uuid",
  "analysis_version": "uuid",
  "analysis_status": "completed | review_required",
  "classification_label": "string | null",
  "review_reasons": ["string"],
  "narrative_excerpt": "string",
  "created_at": "date-time",
  "review_count": 0,
  "latest_review": { /* HumanReview | null */ }
}
```

## 3. Arquitetura do Frontend (`apps/web/`)

Aplicação **Angular standalone** (Signals, `inject()`, controle de fluxo `@if`/`@for`, `ChangeDetectionStrategy.OnPush`, TypeScript strict sem `any`), estilizada exclusivamente com **Tailwind CSS v4** (sem arquivos `.css`/`.scss` em componentes).

```text
apps/web/
├── proxy.conf.json                    # Proxy /v1 e /healthz -> http://127.0.0.1:8080
├── .postcssrc.json                    # @tailwindcss/postcss
└── src/
    ├── styles.css                     # @import "tailwindcss"; + @theme tokens
    ├── index.html
    └── app/
        ├── core/
        │   ├── contracts/             # Tipos TypeScript espelhando OpenAPI + schemas v1
        │   ├── api/                   # HazardApiClient, ApiError, sha256Hex
        │   └── state/                 # HealthFacade (status da API)
        ├── shared/
        │   └── ui/                    # Átomos/moléculas reutilizáveis em Tailwind puro
        │       ├── status-badge/
        │       ├── metric-tile/
        │       ├── empty-state/
        │       ├── error-banner/
        │       ├── page-header/
        │       └── evidence-highlighter/
        ├── layout/
        │   └── app-shell/             # Navegação dos 4 módulos + logo Hazard + /healthz
        └── features/
            ├── incidents/             # Parte 1: lista, importação/agendamento, detalhe e evidências
            ├── review-queue/          # Parte 1: fila, painel de revisão humana e auditoria
            ├── overview/              # Parte 2: rota reservada com resumo do escopo
            └── ai-operations/         # Parte 2: rota reservada com resumo do escopo
```

## 4. Segurança e invariantes

- Nenhum uso de `innerHTML` ou bypass de sanitização no destaque de evidências: a narrativa é segmentada em nós de texto seguros renderizados com `@for` + interpolação Angular (`{{ segment.text }}`), prevenindo XSS mesmo diante de narrativas ASRS arbitrárias.
- API Go mantém bind exclusivo em loopback (`127.0.0.1` / `::1`), decodificação JSON estrita (`decodeStrictJSON`), limites de payload e validação UTF-8/UUID.
- Angular comunica via proxy local `/v1` e `/healthz` em desenvolvimento, sem expor credenciais ou abrir CORS irrestrito.

## 5. Ordem de execução e paralelismo

1. **Coordenador**: Criar especificação/plano/tarefas e inicializar o scaffold Angular + Tailwind v4 em `apps/web/`.
2. **Onda 1 (2 subagentes em paralelo, arquivos disjuntos)**:
   - Subagente Backend: `003_reviews.sql`, `contracts/openapi/hazard.v1.json`, extensão da API Go e testes unitários/HTTP.
   - Subagente Frontend Core: `styles.css`, `core/`, `shared/ui/`, `layout/`, placeholders de `overview` e `ai-operations`, e testes unitários do core/UI.
3. **Onda 2 (2 subagentes em paralelo, arquivos disjuntos)**:
   - Subagente Incidents: `features/incidents/` (listagem, importação ASRS + agendamento, detalhe do incidente + evidências + revisões) e testes.
   - Subagente Review Queue: `features/review-queue/` (fila priorizada, workspace de revisão humana imutável, histórico) e testes.
4. **Coordenador + Subagente Revisor**: Conectar rotas, rodar validações T0–T3 (`go test`, `go vet`, `npm run build`, `npm test`, validação OpenAPI e integração PostgreSQL), executar revisão independente de código/segurança e documentar em `docs/phase-5/execution.md` e `docs/roadmap.md`.

---

## 6. Extensão da Parte 2 — Contratos, ECharts e Telemetria

### 6.1 Persistência e índices (`infra/database/004_operations_indexes.sql`)

Migração aditiva, transacional e idempotente protegida por `pg_advisory_xact_lock(hashtext('hazard:infra/database/004_operations_indexes.sql'))` para apoiar as consultas agregadas de `GET /v1/overview` e `GET /v1/ai-operations`:

- `jobs_created_at_idx ON jobs (created_at DESC, job_id)`
- `jobs_profile_state_idx ON jobs (profile_id, state)`
- `human_reviews_created_at_idx ON human_reviews (created_at DESC, review_id)`
- `inference_calls_profile_status_idx ON inference_calls (profile_id, status)`

### 6.2 Novos endpoints agregados (`contracts/openapi/hazard.v1.json` e `apps/api/`)

Todos os endpoints existentes da Fase 4 e Parte 1 permanecem inalterados e 100% compatíveis.

| Operação | Parâmetros | Comportamento |
| --- | --- | --- |
| `GET /v1/overview` | `days` opcional (`1..365`, padrão `30`; inválido → `400`) | Agrega totais reais de `reports`, `narratives`, `jobs`, `analyses` publicadas (`j.state = 'succeeded' AND j.analysis_version = a.analysis_version`) e `human_reviews`; distribuição completa das 7 classes oficiais da taxonomia (motor × correção humana); decisões humanas (`approved`, `corrected`, `rejected`); e série diária UTC contínua de `days` dias (`YYYY-MM-DD`). |
| `GET /v1/ai-operations` | `profile_id` opcional (UTF-8 sem NUL; vazio = todos; inválido → `400`) | Agrega telemetria real de FinOps e operação do motor a partir de `analysis_profiles`, `inference_budgets`, `inference_calls`, `inference_cache`, `jobs`, `job_attempts` e `analyses` publicadas. Calcula `cost_per_completed_analysis` como `null` quando `completed_analyses == 0` (ADR-0005). |

### 6.3 Contratos JSON canônicos da Parte 2 (Go, OpenAPI 3.1 e Angular)

```json
// OverviewResponse (GET /v1/overview?days=30)
{
  "window_days": 30,
  "totals": {
    "total_reports": 0,
    "total_narratives": 0,
    "total_analyses": 0,
    "completed_analyses": 0,
    "review_required_analyses": 0,
    "pending_review_count": 0,
    "reviewed_analyses_count": 0,
    "active_jobs_count": 0,
    "failed_jobs_count": 0
  },
  "taxonomy_distribution": [
    {
      "label": "Human Factors",
      "engine_count": 0,
      "human_corrected_count": 0
    }
  ],
  "review_decisions": {
    "approved": 0,
    "corrected": 0,
    "rejected": 0
  },
  "daily_series": [
    {
      "date": "2026-12-29",
      "jobs_created": 0,
      "completed_analyses": 0,
      "review_required_analyses": 0,
      "human_reviews": 0
    }
  ]
}

// AiOperationsResponse (GET /v1/ai-operations?profile_id=)
{
  "profile_id": null,
  "available_profiles": ["deterministic.v1"],
  "budgets": [
    {
      "profile_id": "deterministic.v1",
      "currency": "USD",
      "budget_limit": 1.0,
      "per_call_cap": 0.01,
      "spent": 0.0,
      "held": 0.0,
      "remaining": 1.0,
      "overrun": false,
      "rate_card_version": "synthetic.v1",
      "profile_fingerprint": null,
      "updated_at": "2026-12-29T14:00:00Z"
    }
  ],
  "inference_summary": {
    "currency": "USD",
    "settled_calls": 0,
    "in_flight_calls": 0,
    "unknown_calls": 0,
    "total_calls": 0,
    "total_spent": 0.0,
    "total_held": 0.0,
    "cache_entries": 0,
    "completed_analyses": 0,
    "cost_per_completed_analysis": null
  },
  "job_reliability": {
    "total_jobs": 0,
    "total_attempts": 0,
    "retried_jobs": 0,
    "retry_rate": 0.0,
    "states": {
      "queued": 0,
      "running": 0,
      "succeeded": 0,
      "failed": 0
    },
    "outcomes": {
      "completed": 0,
      "review_required": 0,
      "retryable_error": 0,
      "terminal_error": 0,
      "lease_expired": 0
    },
    "top_errors": [
      {
        "error_code": "lease_expired",
        "count": 1
      }
    ]
  },
  "engine_versions": [
    {
      "profile_id": "deterministic.v1",
      "graph_version": "graph.v1",
      "prompt_version": "prompt.v1",
      "completed_count": 1,
      "review_required_count": 0,
      "total_count": 1
    }
  ]
}
```

Regras de contrato da Parte 2:
- Todas as listas (`taxonomy_distribution`, `daily_series`, `available_profiles`, `budgets`, `job_reliability.top_errors`, `engine_versions`) são sempre serializadas como arrays JSON (`[]` quando vazias, nunca `null`).
- `taxonomy_distribution` sempre inclui as 7 classes oficiais em ordem canônica (`Human Factors`, `Aircraft`, `Procedure`, `Company Policy`, `Documentation`, `Parts and Tools`, `Other Operations`).
- `remaining` em cada orçamento é `GREATEST(budget_limit - spent - held, 0)`; `overrun` reflete a coluna booleana persistida em `inference_budgets`.
- `cost_per_completed_analysis` é `null` quando `completed_analyses == 0` (ADR-0005), e `total_spent / completed_analyses` caso contrário.
- `retry_rate` é `0` quando `total_jobs == 0`, e `retried_jobs / total_jobs` (`attempt_count > 1`) caso contrário.

### 6.4 Frontend Parte 2 (`apps/web/`)

- **ECharts modular (`echarts/core`)**: wrapper reutilizável `EChartsPanel` em `apps/web/src/app/shared/ui/echarts-panel/` (standalone, `OnPush`, `input.required<EChartsCoreOption>()`, `ResizeObserver` com desconexão e `chart.dispose()` via `DestroyRef`, tratamento seguro em ambiente sem layout/jsdom, zero `any`, zero `.css`).
- **Módulo Overview (`features/overview/`)**: `OverviewFacade` (escopo de componente via `providers: [OverviewFacade]`) + `OverviewPage` com seletor de janela (`7d`, `30d`, `90d`), `MetricTile`, 3 gráficos ECharts (série temporal diária, taxonomia motor × correção humana, decisões de revisão humana) e estados de carregamento, erro (`ErrorBanner`) e base vazia (`EmptyState` com CTA para `/incidents`).
- **Módulo AI Operations (`features/ai-operations/`)**: `AiOperationsFacade` (escopo de componente via `providers: [AiOperationsFacade]`) + `AiOperationsPage` com filtro por `profile_id`, faixa FinOps com alertas de `overrun`/`unknown` e custo por análise concluída ("Indisponível" quando `null`), 2 gráficos ECharts (consumo de orçamento por perfil; desfechos de tentativas e estados de jobs) e tabelas limpas para top `last_error`, uso de `inference_cache` e inventário de versões (`profile_id`, `graph_version`, `prompt_version`).
- **Navegação (`AppShell` e `app.routes.ts`)**: remoção dos badges `"Parte 2"` e redirecionamento da raiz `/` para `/overview`.

## Semântica final da Parte 2
Days limita somente daily_series UTC; totais e distribuições são históricos. Agregados usam REPEATABLE READ. Currency null impede exibição de somas monetárias heterogêneas; custo por completed fica indisponível. Completed não equivale a aceite humano. Overrun registra custo acima da reserva de chamada.
