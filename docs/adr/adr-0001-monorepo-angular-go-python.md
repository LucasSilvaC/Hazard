---
title: "ADR-0001 — Separar interface, negócio e IA em um monorepo"
status: "Proposed"
date: "2026-12-22"
authors: "Documentação do Hazard"
tags: ["monorepo","stack"]
supersedes: ""
superseded_by: ""
---

# ADR-0001 — Separar interface, negócio e IA em um monorepo

## Status

Proposed

## Contexto

Como separar o ciclo de evolução do motor de IA das regras de negócio e da interface? O projeto busca uma demonstração ponta a ponta e aprendizado em Go, Angular e Python. O custo de integrar três processos precisa caber no MVP.

## Opções consideradas

- Angular, Go e Python em um monorepo. Separa os processos por responsabilidade e permite alterar produtor, consumidor e contrato na mesma mudança.
- Angular com backend e motor em Python. Reduz integração e operação. Entrega as funcionalidades com menor esforço, mas abre mão do objetivo de aplicar Go aos fluxos de ingestão e processamento assíncrono.
- Repositórios separados por aplicação. Permite ciclos de publicação independentes e adiciona coordenação de mudanças nos contratos desde o início.

## Decisão

Propomos um monorepo com Angular para a interface, Go para a API e as regras de negócio e Python para o motor de IA, com contratos versionados entre os componentes.

## Consequências

- Cada aplicação tem uma responsabilidade explícita e pode evoluir na sua própria stack.
- O ambiente local e a CI precisam lidar com três toolchains e testes de integração entre componentes.
- OpenAPI descreve a interface REST e os esquemas da fila definem o intercâmbio entre Go e Python.

## Confirmação e revisão

Demonstrar em ambiente local o fluxo que passa pelas três aplicações e verificar a compatibilidade dos contratos na CI. Reavaliar a separação em Go se o objetivo de aprendizado mudar ou se a manutenção da integração impedir a entrega do fluxo principal.

## Decisões relacionadas

- [ADR-0002](adr-0002-fila-e-busca-no-postgresql.md) detalha a integração assíncrona.
- [ADR-0003](adr-0003-grafo-com-evidencias-e-revisao.md) define o fluxo de análise e revisão.
