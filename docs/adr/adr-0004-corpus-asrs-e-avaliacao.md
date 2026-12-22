---
title: "ADR-0004 — Versionar o corpus ASRS e o protocolo de avaliação"
status: "Proposed"
date: "2026-12-22"
authors: "Documentação do Hazard"
tags: ["dados","asrs","evals"]
supersedes: ""
superseded_by: ""
---

# ADR-0004 — Versionar o corpus ASRS e o protocolo de avaliação

## Status

Proposed

## Contexto

O projeto precisa comparar abordagens sob as mesmas condições. O ASRS foi indicado para o recorte inicial por reunir narrativas e classificações históricas. O protocolo de avaliação trata os relatos como declarações voluntárias e usa as classificações históricas como referência para medir concordância, sujeita às limitações da fonte.

## Opções consideradas

- ASRS com recorte por domínio, separação de partições e avaliação humana de uma amostra. Oferece dados históricos e demanda padronização de categorias e controle de vazamento.
- Conjunto sintético revisado manualmente. Facilita cobrir casos raros e testar a infraestrutura, com menor evidência sobre desempenho em narrativas reais.
- Usar toda a exportação desde a primeira fase. Aumenta a variedade de eventos e amplia o trabalho de mapear categorias antes do primeiro benchmark útil.

## Decisão

Propomos um corpus versionado do ASRS, com recorte inicial de manutenção ou comunicação operacional, partições independentes para desenvolvimento, calibração e teste final, e avaliações determinísticas, humanas e por modelo.

## Consequências

- A meta de preparação é de aproximadamente 5.000 relatos. O recorte final depende da cobertura dos rótulos e de exemplos por classe. O manifesto registra origem, filtros, deduplicação, versão da taxonomia e composição das partições.
- Agrupar duplicatas e registros relacionados antes de dividir o corpus. Preservar rótulos históricos e resumos de referência fora das entradas de inferência e do material recuperado para o modelo. O próprio caso e seus duplicados ficam fora da recuperação no benchmark.
- Medir macro F1, precisão e revocação de classificação, precisão e revocação multilabel para fatores, validade estrutural, presença de evidências, falhas operacionais e violações de orçamento. Medir Recall@K quando houver julgamentos de relevância suficientes.
- Avaliar fidelidade, sustentação das afirmações, relevância dos casos recuperados e reconhecimento de incerteza com uma rubrica. Medir concordância entre julgamentos humanos e do modelo antes de usar o juiz para comparar versões.
- Comparar TF-IDF com regressão logística, chamada única a LLM, LangGraph e LangGraph com controle de custo. Fixar partições e registrar configuração e custo de cada execução, incluindo a infraestrutura do baseline quando contabilizada na comparação.
- Incorporar revisões humanas em versões futuras com rastreabilidade. Preservar a independência da partição reservada para teste final.

## Confirmação e revisão

Reconstruir as partições a partir de um manifesto e verificar duplicatas e ausência de campos de referência nas entradas. Reavaliar a taxonomia ou o recorte se houver classes sem cobertura ou concordância humana insuficiente. Revisores disponíveis e limiares de qualidade seguem pendentes.

## Decisões relacionadas

- [ADR-0003](adr-0003-grafo-com-evidencias-e-revisao.md) define o comportamento avaliado.
- [ADR-0005](adr-0005-orcamento-e-custo-da-inferencia.md) define o indicador econômico.

Fonte da proposta de dados. [Base ASRS](https://asrs.arc.nasa.gov/search/database.html)
