# Hazard Web (`apps/web`)

Interface Angular standalone estilizada com **Tailwind CSS v4** para operação local do Hazard.

## Escopo implementado (Fase 5 completa)

- **Incidentes (`/incidents` e `/incidents/:reportId`)**: listagem filtrável, importação de relato ASRS com cálculo automático de SHA-256 UTF-8, agendamento de job com polling e inspeção da narrativa original com destaque interativo de evidências, saída original do motor e histórico de revisões humanas.
- **Fila de revisão (`/review-queue`)**: fila priorizada (`pending`, `reviewed`, `all`), comparação lado a lado da narrativa original com a saída imutável do motor e registro auditável de revisões humanas (`approved`, `corrected`, `rejected`).
- **Visão geral (`/overview`)** e **Operações de IA (`/ai-operations`)**: agregados PostgreSQL reais, filtros, FinOps e gráficos ECharts. A raiz abre `/overview`. A janela limita a série diária UTC; totais são históricos. Valores em moedas distintas são apresentados por perfil.

## Comandos

Na raiz do repositório:

```powershell
npm --prefix apps/web ci
npm --prefix apps/web run start
npm --prefix apps/web run build
npm --prefix apps/web run test:ci
```

O servidor de desenvolvimento (`ng serve`) encaminha `/v1` e `/healthz` para `http://127.0.0.1:8080` via `proxy.conf.json`.
