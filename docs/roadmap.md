# Roadmap do Hazard

**Fase 3 entregue e encerrada para aprendizado em 28/12/2026**, por decisão do usuário.
O [registro de fechamento](phase-3/completion.md) reúne as entregas e as limitações
do piloto. O fluxo da Fase 4 está disponível para [execução local](phase-4/README.md).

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

## Situação em 26/12/2026

**Fase 1 entregue para pesquisa interna.** A [limpeza reproduzível](dataset/limpeza.md) preserva 37.426 relatos e audita exclusões a partir dos 47.723 originais. O [recorte de manutenção](dataset/particoes.md) fixa taxonomia v0, 2.089 relatos e 2.087 grupos, sem grupos compartilhados entre desenvolvimento (1.254), calibração (418) e teste reservado (417). A geração das partições foi repetida com bytes idênticos.

O [baseline executado](dataset/benchmark.md) compara TF-IDF com regressão logística à classe majoritária, com métricas por classe, matriz de confusão, validação cruzada agrupada e incerteza por reamostragem pareada. O [protocolo anterior ao treino](phase-1/plan.md) e a [revisão independente](phase-1/review.md) registram decisões e limites. O teste final não foi usado para predição ou seleção.

**Histórico v1/v2 — fase 2 então em andamento, sem aceite funcional.** O [worker executável](../apps/ai-worker/README.md) implementa contratos, validadores de evidência, embeddings locais, grafo limitado, encaminhamento e lotes retomáveis. O [ensaio legado](phase-2/benchmark-identity-context-v1.md) processou 418 casos com cobertura zero: 347 revisões e 71 falhas técnicas. Esse ensaio expôs metadados de identidade no prompt/schema e fica preservado como desvio do protocolo somente narrativo. A fronteira corrigida v2 mantém metadados de identidade fora do modelo e passa pelos testes HTTP. O [ensaio estrito completo](phase-2/benchmark.md) processou os mesmos 418 casos: **402 revisões, 16 falhas técnicas, zero conclusões publicadas e macro F1 zero**, contra 0,3091 do baseline. Houve menos falhas técnicas nessa execução, mas nenhuma demonstração de classificação ou extração útil. A [revisão independente](phase-2/review.md) distingue controles técnicos de qualidade funcional. Os 417 casos do teste final permanecem reservados. Um novo experimento de modelo/prompt precisa de protocolo explícito; não há orçamento de API autorizado nem conjunto especializado de fatores/evidências ou julgamentos de relevância. A fase permanece aberta.

A conclusão da fase 1 não valida uso operacional. O alvo inicial é problema principal, não tipo de incidente; avaliação especializada, casos ambíguos, fidelidade à fonte oficial e compatibilidade dos termos da cópia continuam pendentes. As decisões sobre modelos, orçamento, juiz e implantação seguem nas fases correspondentes. A classe residual e as demais classes raras têm limitações documentadas no benchmark.

## Início independente da fase 3

A [parte local de avaliações e FinOps](phase-3/README.md) foi iniciada em paralelo
ao fechamento funcional da fase 2: avaliadores determinísticos, telemetria sem
conteúdo livre, estimativas por preços versionados, comparação de coortes,
rubrica/formulários e concordância humano/juiz, além de reserva de orçamento e
cache locais. O pacote separado `hazard_ops` preserva os fontes congelados do v3.

A demonstração e os testes usam provedores sintéticos, sem chamadas pagas ou
leitura dos resultados reais do v3. O benchmark real das alternativas, a calibração
especializada do juiz, o orçamento aprovado e a integração com serviços externos
continuam pendentes. Essa entrega não encerra a fase 2 ou a fase 3 nem aceita ADRs.


## Fechamento de pesquisa da fase 2 — funcional v3

Fase 2 encerrada para pesquisa, com revisão independente favorável com ressalvas.
418/418:18 publicações (4,31%),400 revisões,zero falhas técnicas.
Macro F1 0,017194 e accuracy 7/418, inferiores ao baseline (macro F1 0,309070).
Há demonstração funcional limitada; baixa cobertura, abstenções excessivas e
erros de seleção de fatores permanecem documentados. Sem aprovação operacional.

Preservados fase 1,baseline,ensaios anteriores e417 relatos do teste reservado.
Cinco ADRs Proposed; escolha do Qwen3 4B experimental,fixada no protocolo.
Validação final:229 testes na pasta worker e33 da fase1,Ruff,compileall,pip check
e links passaram. Registro detalhado em docs/phase-2/execution.md.

[Benchmark completo](phase-2/benchmark-functional-v3.md) · [Protocolo](phase-2/experiment-functional-v3.md) · [Exemplos predefinidos](phase-2/examples-functional-v3.md) · [Revisão independente](phase-2/review-functional-v3-final.md).


## Situação da fase 3 antes do fechamento didático — 27/12/2026

O fechamento e a auditoria do v3 estão concluídos para pesquisa, com as ressalvas
acima. Essa dependência da fase 3 está resolvida. A infraestrutura local de
avaliações, telemetria, estimativa de custo, orçamento, cache e comparação foi
entregue; sua validação sintética não representa benchmark real ou juiz calibrado.

O encerramento didático foi autorizado com o benchmark parcial. O benchmark
integral, a revisão humana especializada e a confirmação independente da
calibração seguem como pendências de pesquisa. O
[registro de fechamento](phase-3/completion.md) detalha as evidências.
A integração durável do ledger/cache entre workers pertence à fase 4. LiteLLM e
Langfuse permanecem propostas: sua adoção precisa de decisão explícita, e não é
requisito nominal do critério de saída atual da fase 3.

## Fase 4 — API e fila demonstradas localmente

A API Go importou e agendou relatos idempotentemente. A integração em
PostgreSQL demonstrou reserva concorrente, retomada com limite de tentativas,
rejeição de finalização vencida e consulta por versão. Os testes também
verificaram cache compartilhado e a reserva de custo retida quando uma queda
deixou o consumo indeterminado. A inferência da validação usou um provedor
determinístico. [Registro de execução](phase-4/execution.md)

## Fase 5 — Interface e revisão entregue em 30/12/2026

A Parte 1 entregou a migração imutável de revisões humanas (`003_reviews.sql`),
os novos endpoints REST e OpenAPI 3.1 para perfis, incidentes, fila de revisão
e revisões humanas, além da aplicação Angular 22 + Tailwind CSS v4 com os
módulos funcionais **Incidents** (importação ASRS, agendamento com polling e
inspetor de evidências) e **Review Queue** (revisão humana auditável separada da
saída original do motor). A Parte 2 concluiu **Overview** e **AI Operations**,
com agregados PostgreSQL, gráficos ECharts e validação real em navegador.
A entrada principal agora é `/overview`.
[Especificação](phase-5/spec.md) · [Plano](phase-5/plan.md) · [Registro de execução](phase-5/execution.md)

## Fase 6 — recorte inicial de 40% implementado em 30/12/2026

O [recorte e a hipótese fundamentada em pesquisa](phase-6/README.md) dividem a
fase em cinco blocos de 20 pontos. Esta entrega cobre automação em CI e critérios
técnicos para release da demonstração: workflow de Python, Go, Angular e integração
PostgreSQL, avaliações sintéticas sem inferência externa, artefatos rastreáveis e
gate agregado que bloqueia falhas, cancelamentos e verificações ausentes.

O percentual expressa cobertura de escopo, não esforço ou prontidão operacional.
Implantação, demonstração completa no ambiente de apresentação e benchmark final
compõem os 60% restantes. A execução hospedada do workflow e a proteção de branch
permanecem pendentes; a [validação local](phase-6/execution.md) não as substitui.
O gate sintético não aceita modelos nem altera o teste reservado ou os ADRs.

## Fase 6 — apresentação local e reanálise em 30/12/2026

O usuário definiu o destino atual como **apresentação apenas local**. Foram
acrescentados empacotamento de Angular/API/worker, instalação isolada dos locks,
operação supervisionada, migrações, saúde, volume persistente, logs e procedimento
de backup/recuperação e rollback. O stack foi executado localmente; nenhum recurso
externo foi publicado ou teve seu acesso alterado.

A demonstração usa duas narrativas originais identificadas como sintéticas,
preparação idempotente e perfil determinístico. O fluxo foi exercitado em navegador
real desde importação/agendamento até análise/evidência, encaminhamento por
ambiguidade, registros ilustrativos de revisão separados e atualização de Overview
e AI Operations. Os registros da automação não são avaliações humanas especializadas.

O quinto bloco recebeu protocolo prévio à reanálise de dados históricos já
observados, auditoria de fontes/grupos e comparação reproduzível dos quatro braços.
O braço controlado preservado tem 376 resultados, com 42 ausências mantidas no
denominador 418. A conclusão negativa não sustenta seleção operacional ou vantagem
de qualidade/custo. Revisão científica independente confirmou os cálculos com
ressalvas; semântica, referência especializada e confirmação independente final
continuam pendentes. Os 417 relatos finais não foram usados para predição,
seleção ou calibração; não houve novas inferências ou chamadas pagas.

**80/100 pontos implementados**, pelos mesmos cinco blocos de 20: quatro completos;
o quinto parcial fica sem crédito integral. O percentual é conservador e não mede
prontidão operacional. Não se declara 100% ou encerramento: CI hospedada/proteção
de branch e critérios de avaliação ainda não têm toda a evidência necessária.
[Estado por bloco](phase-6/README.md) · [Operação](phase-6/operations.md) ·
[Demonstração](phase-6/demo.md) · [Benchmark](phase-6/benchmark.md) ·
[Validação e pendências](phase-6/execution.md)
