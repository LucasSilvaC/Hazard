---
title: "ADR-0005 — Aplicar orçamento durante a inferência e medir custo por análise aceita"
status: "Proposed"
date: "2026-12-22"
authors: "Documentação do Hazard"
tags: ["finops","llmops"]
supersedes: ""
superseded_by: ""
---

# ADR-0005 — Aplicar orçamento durante a inferência e medir custo por análise aceita

## Status

Proposed

## Contexto

Uma análise pode fazer múltiplas chamadas externas, escalar de modelo ou ser reexecutada após falha. O benchmark precisa mostrar o que se gasta para atingir o critério de qualidade. Limites, preços e modelos serão calibrados com dados experimentais.

## Opções consideradas

- Modelo fixo com custo observado após a execução. É simples e serve como baseline, com controle de gasto apenas retrospectivo.
- Teto de custo com modelo fixo. Limita novas chamadas e facilita a operação, com pouca flexibilidade diante de diferenças de dificuldade entre relatos.
- Roteamento e orçamento em execução, com medição e cache. Permite usar um modelo de maior custo em condições explícitas e aumenta a complexidade de conciliação e calibração.

## Decisão

Propomos controlar o orçamento antes de cada chamada, usar roteamento condicionado por regras mensuráveis e acompanhar custo por análise aceita.

## Consequências

- LiteLLM SDK é o ponto de integração proposto, com Langfuse para telemetria e experimentos. Registrar uso e custo estimado ou reconciliado por execução, nó, modelo e versão do grafo.
- Etapas paralelas devem reservar saldo de forma coordenada antes de chamar o provedor. Se faltar saldo, registrar a interrupção e encaminhar o caso à revisão quando a análise ficar inconclusiva.
- Reaproveitar resultados somente quando relato e configuração forem equivalentes. Versionar esquema, prompts, modelo e parâmetros pertinentes na chave de cache.
- Medir custo total de inferência no lote, incluindo falhas e novas tentativas atribuíveis ao lote, dividido pelo número de análises que cumprem o critério de aceitação definido para aquele experimento. Com zero aceites, publicar o custo total e marcar a razão como indisponível. Custos adicionais podem ser contabilizados à parte com escopo declarado.

## Confirmação e revisão

Demonstrar o bloqueio de chamadas com saldo insuficiente, inclusive em ramos concorrentes, verificar invalidação de cache por versão e reconciliar estimativas com os dados disponíveis do provedor. Comparar o roteamento com modelo fixo e revisar a política se a economia vier com regressão de qualidade fora da tolerância acordada.

## Decisões relacionadas

- [ADR-0002](adr-0002-fila-e-busca-no-postgresql.md) define reservas e retomadas de jobs.
- [ADR-0003](adr-0003-grafo-com-evidencias-e-revisao.md) define o fluxo de inferência.
- [ADR-0004](adr-0004-corpus-asrs-e-avaliacao.md) define o benchmark de qualidade.
