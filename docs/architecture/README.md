# Arquitetura proposta

O Hazard reúne três aplicações no mesmo repositório. A interface conversa com a API Go. A API coordena o processamento assíncrono e o motor Python executa a análise. O PostgreSQL armazena dados de negócio, fila, análises e vetores com pgvector.

```mermaid
flowchart LR
    Analyst["Analista"] --> Web["Angular"]
    Web -->|REST| API["API Go"]
    ASRS["Exportação ASRS"] --> API
    API --> DB[("PostgreSQL + pgvector")]
    Worker["Worker Python + LangGraph"] -->|Reserva jobs e grava resultados| DB
    Worker --> Gateway["LiteLLM SDK"]
    Gateway --> Models["Modelos de inferência e embeddings"]
    Worker --> Telemetry["Langfuse"]
```

Durante a primeira fase, a preparação do conjunto de referência pode ler os arquivos exportados diretamente. A ingestão pela API entra com o backend Go.

## Limites entre componentes

| Componente | Responsabilidade | Interface prevista |
| --- | --- | --- |
| Angular + TypeScript | Navegação, filtros, painéis, evidências e revisão. Angular Material e ECharts são as bibliotecas de referência. | API REST descrita em OpenAPI |
| Go + `net/http` | Importação, dados de negócio, criação de jobs e política do ciclo de vida, consulta de resultados e registro de revisões | REST e contrato versionado de jobs |
| Python + LangGraph | Reserva e execução de jobs segundo a política da API, inferência, embeddings, experimentos, checkpoints e resultados | Esquemas de payload e resultado, PostgreSQL e LiteLLM SDK |
| PostgreSQL + pgvector | Persistência, histórico, fila inicial e recuperação semântica | Migrações em `infra/database/` e operações explícitas por componente |
| Langfuse | Traces, uso de modelos, custos e execução de experimentos | Telemetria com identificadores correlacionáveis |

A API cria o job. O worker reserva o job e atualiza o estado de execução e o resultado de acordo com o contrato compartilhado. A revisão humana referencia a versão da análise, preservando tanto a saída original como o julgamento humano. As regras de retomada, idempotência e publicação de resultados estão no [ADR da fila](../adr/adr-0002-fila-e-busca-no-postgresql.md).

## Fluxo de uma análise

1. A ingestão identifica o relato na fonte e preserva a versão da narrativa usada na análise.
2. A API agenda o job para o relato e a configuração solicitada.
3. O worker recupera casos semelhantes e executa classificação e extração de fatores. Etapas independentes podem rodar em paralelo.
4. O grafo valida o esquema e a correspondência dos trechos citados com o relato. A análise pode passar por um ciclo limitado de correção.
5. O sistema publica a análise e o motivo de revisão quando houver ambiguidade, evidência insuficiente ou esgotamento do orçamento antes de uma conclusão válida. Falhas técnicas seguem a política de retomada da fila.
6. O analista consulta o relato junto da análise e registra sua revisão. A incorporação de revisões ao conjunto de referência segue os critérios do [ADR de avaliação](../adr/adr-0004-corpus-asrs-e-avaliacao.md).

## Infraestrutura

Docker Compose é a referência para desenvolvimento local. GitHub Actions entra na automação de integração e avaliações. Azure Container Apps é uma opção para estudo na fase de deploy. Kubernetes, mensageria dedicada, banco vetorial separado, Terraform e MLflow ficam para reconsideração quando houver uma necessidade demonstrada.

Os contratos executáveis, as migrações e a configuração de implantação serão definidos nas fases do [roadmap](../roadmap.md). As escolhas desta página são rastreáveis pelo [índice de ADRs](../adr/README.md).
