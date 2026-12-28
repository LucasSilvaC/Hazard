# Decisões explícitas do piloto — 27/12/2026

## Fechamento didático autorizado em 28/12/2026

O usuário solicitou fechar a Fase 3 como entregue e preparar o início da Fase 4.
O [registro de fechamento](completion.md) documenta o escopo didático e as
evidências pendentes segundo os critérios originais do piloto.

## Decisão anterior: avaliador técnico de IA para aprendizado

O usuário solicitou um subagente com base científica relevante para validar o
processo, considerando o objetivo de aprendizado e aceitando precisão limitada.
Foi designado `scientific_specialist`; o [escopo específico](ai-validation-learning-v1.md)
registra revisão IA, leitura cega, justificativas e concordância IA–IA. A entrega
didática pode incluir falhas e conclusões desfavoráveis. Os registros humanos
originais e os limiares já aprovados continuam identificados separadamente.

## Decisões anteriores preservadas

O usuário respondeu nesta execução:

- **“Ainda não há especialista disponível”.** O pacote permanece pronto;
  notas humanas, fatores e referências de relevância continuam pendentes.
- **“Aprovo os critérios para o piloto”.** Aprovado o critério de aceite
  (notas2 nas dimensões aplicáveis) e calibração por dimensão (>=10 pares,
  cobertura avaliável >=80%, concordância exata >=80%, kappa >=0,60).

Os valores já estavam no [protocolo registrado](experiment-local-v1.md) antes
das chamadas; não foram alterados em resposta a notas do juiz. A aprovação foi
recebida durante o piloto, antes de qualquer julgamento humano, cálculo pareado
ou uso do juiz para escolher versões. É aprovação para pesquisa piloto, sem
aprovação operacional, exportação externa de dados, gastos ou aceite de ADR.

Os critérios originais do piloto foram mantidos. A ausência de especialista
impede concluir revisão humana, fatores/relevância e calibração confirmada;
os testes de infraestrutura e as notas do modelo não substituem essas evidências.

Na execução do piloto, os lotes locais e o juiz podiam seguir sem revisão humana.
O observador previa reproduzir os relatórios assim que ambos os braços
atingissem 418 resultados e o juiz terminasse. O observador foi removido após
o fechamento didático. Os comandos de reprodução estão no
[registro de continuação](continuation-local-v1.md).
