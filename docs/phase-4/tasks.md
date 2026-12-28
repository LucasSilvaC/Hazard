# Fase 4 — tarefas de implementação

Especificação e plano aprovados para implementação local.

| Ordem | Responsável | Arquivos | Verificação |
| --- | --- | --- | --- |
| 1 | Orquestração | `contracts/openapi/`, `contracts/schemas/analysis-job.v1.json` | REST e fila referenciam entrada e resultado v1 |
| 2A | Persistência | `infra/database/001_queue.sql`, `infra/docker/compose.phase4.yaml` | Migração vazia, reserva concorrente, reexecução até o limite e finalização condicionada |
| 2B | API | `apps/api/` | Importação, agendamento e consultas por HTTP na base migrada |
| 2C | Worker | `apps/ai-worker/hazard_queue/`, dependência psycopg e `infra/database/002_finops.sql` | Grafo existente em execução, cache e orçamento compartilhados e consumo indeterminado |
| 3 | Orquestração | `tests/integration/test_phase4.py`, `docs/phase-4/` | Integração PostgreSQL com API, dois workers e falha entre provedor e persistência |

As tarefas 2A–2C usam o contrato comum da tarefa 1 e podem avançar em paralelo.
A tarefa 3 depende da entrega das três frentes.
