# Hazard Web (`apps/web`)

Interface Angular standalone estilizada com **Tailwind CSS v4** para operação local do Hazard.

## Escopo implementado (Fase 5 completa)

- **Incidentes (`/incidents` e `/incidents/:reportId`)**: listagem filtrável, importação de relato ASRS com cálculo automático de SHA-256 UTF-8, agendamento de job com polling e inspeção da narrativa original com destaque interativo de evidências, saída original do motor e histórico de revisões humanas.
- **Fila de revisão (`/review-queue`)**: lista priorizada e paginada no servidor. Filtro, página e tamanho ficam na URL (`status`, `page`, `size`), e "Ler mais" abre o relato na própria lista.
- **Relatório de revisão (`/review-queue/:reportId/:analysisVersion`)**: narrativa original ao lado da saída imutável do motor, registro de revisão humana (`approved`, `corrected`, `rejected`) e histórico. O parâmetro `pos` guarda a posição na fila para oferecer anterior e próximo. Os trechos citados aparecem grifados com o número do item; em análises inconclusivas, os itens vêm da última resposta validada em `result.attempts` e são rotulados como não publicados.
- **Visão geral (`/overview`)** e **Operações de IA (`/ai-operations`)**: agregados PostgreSQL reais, filtros, FinOps e gráficos ECharts. A raiz abre `/overview`. A janela limita a série diária UTC; totais são históricos. Valores em moedas distintas são apresentados por perfil.

## Comandos

Na raiz do repositório:

```powershell
npm --prefix apps/web ci
npm --prefix apps/web run start
npm --prefix apps/web run build
npm --prefix apps/web run test:ci
npm --prefix apps/web run design:build
```

O servidor de desenvolvimento (`ng serve`) encaminha `/v1` e `/healthz` para `http://127.0.0.1:8080` via `proxy.conf.json`.

`design:build` confere a paleta e regenera os arquivos do exemplo em [`design/`](../../design/README.md).
