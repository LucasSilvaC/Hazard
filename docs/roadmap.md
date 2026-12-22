# Roadmap do Hazard

As fases começam pela base de dados e pela avaliação do motor. Os critérios abaixo descrevem a evidência esperada de cada entrega.

| Fase | Entrega | Critério de saída |
| --- | --- | --- |
| 1. Dados e baseline | Pipeline de preparação do ASRS, taxonomia inicial e baseline TF-IDF com regressão logística | Reproduzir uma versão do conjunto a partir da exportação de origem, documentar exclusões e verificar separação por grupos de registros relacionados |
| 2. Motor de IA | Grafo Python, esquema de resultado, extração de evidências e busca semântica | Processar casos de referência, detectar evidências inválidas e encaminhar casos ambíguos |
| 3. Avaliações e FinOps | Evals de níveis 1 e 2, telemetria, orçamento e benchmark comparativo | Reproduzir métricas de qualidade e custo, verificar bloqueio de novas chamadas quando faltar orçamento e documentar a calibração do juiz |
| 4. API e fila | API Go, OpenAPI, jobs assíncronos e integração com o worker | Demonstrar ingestão idempotente, reserva concorrente, recuperação após falha e publicação identificável por versão |
| 5. Interface e revisão | Overview, Incidents, Review Queue e AI Operations | Completar o caminho da importação à revisão e consultar a análise original e a revisão registrada |
| 6. CI/CD e demonstração | Automação das avaliações, critérios de release, implantação e benchmark final | Executar as verificações em CI e demonstrar o fluxo com dados adequados para a apresentação |

## Pendências que afetam as fases

| Decisão pendente | Evidência necessária |
| --- | --- |
| Recorte e taxonomia ASRS | Distribuição dos rótulos, cobertura da amostra e revisão de exemplos ambíguos |
| Modelos e embeddings | Medidas comparáveis de qualidade, latência e custo |
| Orçamento e critérios de release | Primeiros benchmarks, teto financeiro e tolerância a regressão definidos para o projeto |
| Revisão especializada | Disponibilidade de revisores e rubrica para avaliar decisões e casos ambíguos |
| Ambiente de implantação | Requisitos de acesso, tratamento de dados, custo e operação |

As fases 1 a 3 produzem evidência para avançar com a arquitetura de IA. O benchmark compara as alternativas descritas nos [ADRs](adr/README.md).
