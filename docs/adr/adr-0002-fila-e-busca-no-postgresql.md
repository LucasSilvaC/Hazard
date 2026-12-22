---
title: "ADR-0002 — Concentrar fila e busca semântica no PostgreSQL"
status: "Proposed"
date: "2026-12-22"
authors: "Documentação do Hazard"
tags: ["postgresql","jobs","pgvector"]
supersedes: ""
superseded_by: ""
---

# ADR-0002 — Concentrar fila e busca semântica no PostgreSQL

## Status

Proposed

## Contexto

A ingestão e a análise têm tempos distintos. É preciso agendar trabalho de forma durável, retomar após falhas e buscar casos semelhantes. A primeira amostra planejada é da ordem de 5.000 relatos. A carga concorrente e as metas de latência ainda serão medidas.

## Critérios de decisão

- Reservar jobs com trabalhadores concorrentes e retomar após interrupções.
- Publicar um resultado identificável por execução e manter histórico de tentativas.
- Manter simples o ambiente local e medir a interferência entre fila, consultas operacionais e busca vetorial.

## Opções consideradas

- PostgreSQL para dados e fila, com pgvector para vetores. Concentra a operação e permite associar mudanças de negócio e criação de jobs numa transação, com disputa por recursos entre as cargas.
- PostgreSQL com broker dedicado e pgvector. Isola a fila e aumenta o esforço para coordenar gravação e publicação de jobs de forma confiável.
- Broker e serviço vetorial dedicados. Isola ambas as cargas e introduz mais componentes e rotinas de sincronização para o recorte inicial.

## Decisão

Propomos uma tabela no PostgreSQL para a fila e pgvector para a busca semântica, com reserva transacional e contratos versionados entre API e worker.

## Consequências e riscos

- A política da fila é definida na API. O worker aplica as transições de reserva, execução e finalização previstas pelo contrato.
- O contrato deve definir chave de idempotência do agendamento, reserva com expiração, limite de tentativas, timeout e finalização condicionada à reserva vigente. Assim uma execução que perdeu a reserva fica impedida de sobrescrever o resultado da retomada.
- A chamada ao provedor ocorre fora da transação de reserva. Uma falha entre a chamada e a gravação do resultado pode deixar o consumo indeterminado ou gerar cobrança em duplicidade ao retentar. A estratégia inclui cache, registro da tentativa e uso de idempotência do provedor quando disponível.
- Consultas operacionais, fila e vetores compartilham capacidade. Retenção de jobs e índices devem ser definidos com medições.

## Confirmação

Testar importação repetida, reserva por workers concorrentes, recuperação de reservas expiradas, finalização tardia e falha entre chamada externa e gravação. Medir idade da fila e latência da busca junto das consultas operacionais.

## Hipóteses em aberto e gatilho de revisão

Validar a hipótese de que PostgreSQL suporta a carga do MVP. Retenção, concorrência e metas de latência serão definidas com a primeira carga medida. Reavaliar um broker ou serviço vetorial dedicado se a disputa por recursos persistir após ajustes de consultas e índices.

## Decisões relacionadas

- [ADR-0001](adr-0001-monorepo-angular-go-python.md) define os componentes.
- [ADR-0005](adr-0005-orcamento-e-custo-da-inferencia.md) complementa o tratamento do custo de novas tentativas.
