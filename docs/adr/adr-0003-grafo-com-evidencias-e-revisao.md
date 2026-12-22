---
title: "ADR-0003 — Orquestrar análises com evidências verificáveis e revisão humana"
status: "Proposed"
date: "2026-12-22"
authors: "Documentação do Hazard"
tags: ["langgraph","evidencias","revisao"]
supersedes: ""
superseded_by: ""
---

# ADR-0003 — Orquestrar análises com evidências verificáveis e revisão humana

## Status

Proposed

## Contexto

Relatos podem conter lacunas, e uma classificação útil precisa ser auditável. O motor deve combinar inferência, recuperação de casos, checagens e encaminhamento de resultados inconclusivos.

## Opções consideradas

- Uma chamada estruturada a um LLM com validação posterior. É rápida de implementar e fornece um baseline, com menor controle sobre a execução de cada etapa.
- Pipeline sequencial em Python com regras explícitas. Oferece controle e reduz dependências, exigindo implementação própria para coordenar retomadas e ramificações mais elaboradas.
- LangGraph com validação determinística e ciclo limitado de correção. Permite inspecionar cada etapa e modelar ramificação, paralelismo e retomada, com custo maior de implementação e avaliação.

## Decisão

Propomos orquestrar a análise em LangGraph, com validação do esquema e das citações, correção limitada e encaminhamento de resultados inconclusivos à fila de revisão do produto.

## Consequências

- Cada fator relatado precisa referenciar evidência na narrativa. A correspondência textual verifica a existência do trecho. A sustentação da afirmação pelo trecho é avaliada separadamente.
- O trecho original e a versão da análise ficam disponíveis ao revisor. Uma intervenção humana gera registro próprio e pode alimentar futuras avaliações conforme o protocolo de dados.
- A revisão pode levar mais tempo em classes ambíguas. O limite de correções e a política de encaminhamento serão calibrados com casos de referência.

## Confirmação e revisão

Demonstrar o encaminhamento quando houver evidência ausente, resultado ambíguo ou correções esgotadas. Comparar qualidade, custo e resiliência com a chamada única. Simplificar o grafo se o ganho medido ficar abaixo do critério definido no benchmark.

## Decisões relacionadas

- [ADR-0001](adr-0001-monorepo-angular-go-python.md) localiza o grafo no worker Python.
- [ADR-0004](adr-0004-corpus-asrs-e-avaliacao.md) define o protocolo de avaliação.
- [ADR-0005](adr-0005-orcamento-e-custo-da-inferencia.md) limita as chamadas externas do grafo.
