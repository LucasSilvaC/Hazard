# Fase 5 — Interface e revisão

**Escopo dividido em Parte 1 (entregue nesta janela, ~60% da fase) e Parte 2 (próxima janela, ~40%).**

A Fase 5 entrega a interface web em Angular e os contratos REST complementares necessários para o analista percorrer o fluxo operacional completo: importar um relato ASRS, agendar a análise, inspecionar a narrativa original com evidências verificáveis, acompanhar a fila de revisão e registrar decisões humanas preservando a saída original do motor.

## Recorte de entrega (Parte 1 vs. Parte 2)

| Parcela | Peso estimado | Módulos e contratos | Critério de saída atendido |
| --- | --- | --- | --- |
| **Parte 1 (esta janela)** | ~60% | Migração `003_reviews.sql`; contratos OpenAPI e endpoints REST de listagem de incidentes, detalhe do incidente, fila de revisão, registro/consulta de revisões humanas e perfis de análise; fundação Angular + Tailwind CSS v4 + arquitetura em camadas (`core`, `shared/ui`, `layout`); módulos funcionais completos de **Incidents** (incluindo importação, agendamento e inspetor de evidências) e **Review Queue** (revisão humana imutável e comparação com análise original); rotas reservadas de Overview e AI Operations | Completa o caminho da importação à revisão e permite consultar a análise original e a revisão registrada |
| **Parte 2 (próxima janela)** | ~40% | Endpoints agregados de `GET /v1/overview` e `GET /v1/ai-operations`; módulo **Overview** com indicadores e gráficos ECharts; módulo **AI Operations** com telemetria FinOps (orçamento, saldo retido, cache, falhas, versões do motor) e gráficos ECharts; validação E2E em navegador cobrindo os 4 módulos | Fecha o acompanhamento de tendências operacionais e FinOps/LLMOps da Fase 5 |

## Decisão de estilização no frontend

Os cinco ADRs atuais (`adr-0001` a `adr-0005`) não fixam biblioteca de estilização; `docs/architecture/README.md` cita Angular Material e ECharts como bibliotecas de referência. Como **Tailwind CSS v4** tem suporte nativo oficial no Angular CLI (`@tailwindcss/postcss` + `tailwindcss`), adotamos **Tailwind CSS v4** para toda a estilização da aplicação — sem arquivos `.css`/`.scss` manuais por componente — mantendo apenas a entrada global `src/styles.css` com `@import "tailwindcss";` e tokens semânticos em `@theme`. O **ECharts** permanece reservado para os gráficos dos módulos Overview e AI Operations na Parte 2.

## Requisitos da Parte 1

| Requisito | Evidência de aceite |
| --- | --- |
| Separação entre saída do motor e revisão humana | A tabela `analyses` continua imutável. Cada revisão humana é gravada na tabela imutável `human_reviews` vinculada a `analysis_version`, com `decision` (`approved`, `corrected`, `rejected`), `corrected_label` (obrigatório quando `corrected`), `justification` (obrigatório) e `reviewer_id` (obrigatório). |
| Fluxo de importação e agendamento na UI | O analista importa um relato ASRS pela interface (com cálculo automático de SHA-256 sobre UTF-8 exato no navegador), seleciona o perfil disponível em `/v1/analysis-profiles`, agenda o job e acompanha o estado até a conclusão. |
| Inspeção de incidente e evidências | A tela de detalhe exibe o texto original da narrativa, versões da narrativa, histórico de jobs, resultado original do motor (`completed` ou `review_required`, classificação, fatores, motivos de revisão, casos semelhantes e aviso explícito de `evidence_semantics: not_assessed`) e destaque interativo dos trechos citados na narrativa, sinalizando ausência ou incompatibilidade de trecho. |
| Fila de revisão e registro auditável | A fila lista análises pendentes de revisão e análises já revisadas, permite abrir o caso, comparar a análise original com o relato e registrar uma decisão humana com justificativa. Após o registro, tanto a análise original quanto a revisão registrada permanecem consultáveis lado a lado. |
| Qualidade e tipagem estrita | TypeScript em modo estrito sem `any`, camadas bem separadas (`core/contracts`, `core/api`, `shared/ui`, `layout`, `features/*`), zero arquivos CSS de componente, testes Go e Angular passando e build de produção limpo. |

[Roadmap](../roadmap.md) · [Arquitetura](../architecture/README.md) · [ADR 0001](../adr/adr-0001-monorepo-angular-go-python.md) · [ADR 0003](../adr/adr-0003-grafo-com-evidencias-e-revisao.md)
